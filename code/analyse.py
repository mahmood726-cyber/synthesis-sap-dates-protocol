"""Frozen analysis. Usage: python analyse.py DATADIR RESULTDIR

Refuses to run unless every file listed in PROTOCOL.sha256 is unchanged.
"""
import calendar
import collections
import csv
import datetime as dt
import gzip
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIRST, LAST = dt.date(2018, 1, 1), dt.date(2025, 12, 31)


def check_freeze():
    for line in (ROOT / "PROTOCOL.sha256").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        data = (ROOT / name.lstrip("*")).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit("frozen file changed: " + name)


def parse(text, month_end=True):
    """'YYYY-MM-DD' or 'YYYY-MM' to a date; None if absent."""
    if not text:
        return None
    parts = [int(x) for x in text[:10].split("-")]
    if len(parts) == 2:
        y, m = parts
        return dt.date(y, m, calendar.monthrange(y, m)[1] if month_end else 1)
    return dt.date(*parts)


def record(study, month_end=True):
    """One row per trial, or (None, reason) for an exclusion."""
    p = study["protocolSection"]
    status = p.get("statusModule", {})
    pc = status.get("primaryCompletionDateStruct", {})
    if pc.get("type") != "ACTUAL":
        return None, "primary completion date not ACTUAL"
    pcd = parse(pc.get("date"), month_end)
    if pcd is None:
        return None, "no primary completion date"
    if not FIRST <= parse(pc["date"]) <= LAST:
        return None, "primary completion outside window"
    docs = study.get("documentSection", {}).get("largeDocumentModule", {}).get("largeDocs", [])
    sap = [d for d in docs if d.get("hasSap")]
    if not sap:
        return None, "no SAP-containing document"
    if any(not d.get("date") for d in sap):
        return None, "SAP-containing document without a date"
    dates = [parse(d["date"]) for d in sap]
    earliest = min(dates)
    gap = (earliest - pcd).days
    start = parse(status.get("startDateStruct", {}).get("date"))
    comp = parse(status.get("completionDateStruct", {}).get("date"))
    uploads = [parse(d.get("uploadDate")) for d in sap]
    protocol = [parse(d.get("date")) for d in docs if d.get("hasProtocol") and d.get("date")]
    alone = [d for d in sap if not d.get("hasProtocol")]
    phases = p.get("designModule", {}).get("phases", [])
    return {
        "nct": p["identificationModule"]["nctId"],
        "pcd": pcd.isoformat(),
        "pcd_year": pcd.year,
        "earliest_sap_date": earliest.isoformat(),
        "gap_days": gap,
        "after": gap > 0,
        "after_30": gap > 30,
        "after_90": gap > 90,
        "after_365": gap > 365,
        "after_study_completion": None if comp is None else earliest > comp,
        "after_start": None if start is None else earliest > start,
        "standalone_only": len(alone) == len(sap),
        "has_standalone": bool(alone),
        "standalone_after": min(parse(d["date"]) for d in alone) > pcd if alone else None,
        "protocol_dated_by_pcd": any(x <= pcd for x in protocol),
        "sap_uploaded_by_pcd": any(u is not None and u <= pcd for u in uploads),
        "date_after_upload": any(u is not None and x > u for x, u in zip(dates, uploads)),
        "sponsor_class": p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("class", "UNKNOWN"),
        "phase": "/".join(phases) if phases else "NONE",
    }, None


def prop(rows, key):
    vals = [r[key] for r in rows if r[key] is not None]
    k, n = sum(bool(v) for v in vals), len(vals)
    return {"k": k, "n": n, "p": k / n if n else None}


def verdict(p):
    if p is None:
        return "no data"
    if p > 0.50:
        return "often not verifiable"
    if p < 0.25:
        return "usually verifiable"
    return "intermediate"


def summarise(studies):
    rows, excluded = [], collections.Counter()
    for s in studies:
        r, why = record(s)
        if r:
            rows.append(r)
        else:
            excluded[why] += 1
    out = {"retrieved": len(studies), "excluded": dict(excluded), "analysed": len(rows)}
    primary = prop(rows, "after")
    primary["verdict"] = verdict(primary["p"])
    out["primary"] = primary
    out["secondary"] = {k: prop(rows, k) for k in (
        "after_30", "after_90", "after_365", "after_study_completion", "after_start",
        "standalone_after", "protocol_dated_by_pcd", "sap_uploaded_by_pcd", "date_after_upload")}
    flagged = [r for r in rows if r["after"]]
    out["secondary"]["protocol_dated_by_pcd_among_flagged"] = prop(flagged, "protocol_dated_by_pcd")
    out["secondary"]["no_posted_sap_or_protocol_dated_by_pcd"] = prop(
        [dict(r, v=r["after"] and not r["protocol_dated_by_pcd"]) for r in rows], "v")
    out["by_document_form"] = {
        "standalone_only": prop([r for r in rows if r["standalone_only"]], "after"),
        "any_combined": prop([r for r in rows if not r["standalone_only"]], "after"),
    }
    for field in ("sponsor_class", "pcd_year", "phase"):
        out["by_" + field] = {str(v): prop([r for r in rows if r[field] == v], "after")
                              for v in sorted({r[field] for r in rows})}
    first_day = [r for r, _ in (record(s, month_end=False) for s in studies) if r]
    sens = {
        "month_only_pcd_as_first_day": prop(first_day, "after"),
        "drop_month_only_pcd": prop([r for r, s in ((record(s)[0], s) for s in studies)
                                     if r and len(s["protocolSection"]["statusModule"]
                                                  ["primaryCompletionDateStruct"]["date"]) == 10], "after"),
        "drop_date_after_upload": prop([r for r in rows if not r["date_after_upload"]], "after"),
        "drop_2025": prop([r for r in rows if r["pcd_year"] != 2025], "after"),
    }
    for v in sens.values():
        v["verdict"] = verdict(v["p"])
    out["sensitivity"] = sens
    return out, rows


def load(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def main(datadir, resultdir):
    check_freeze()
    results = {}
    pathlib.Path(resultdir).mkdir(parents=True, exist_ok=True)
    for name in ("open", "masked"):
        results[name], rows = summarise(load("%s/%s.jsonl.gz" % (datadir, name)))
        with open("%s/%s_trials.csv" % (resultdir, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    with open(resultdir + "/results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    print(json.dumps(results["open"]["primary"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
