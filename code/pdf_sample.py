"""Draw the document-reading sample and prepare candidate lines for coding.

Usage: python pdf_sample.py DATADIR RESULTDIR TMPDIR
TMPDIR must be outside the repository: the PDFs name people. Delete it after coding.
Only NCT number, codes and dates are kept (RESULTDIR/sample_coding.csv).
Needs pdftotext on PATH.
"""
import csv
import gzip
import json
import pathlib
import random
import re
import subprocess
import sys
import time
import urllib.request

from analyse import ROOT, check_freeze

SEED = 20261217
N = 150
MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
DATE = re.compile(
    r"\b\d{1,2}[\s/\-]*" + MONTH + r"[\s/\-,]*(?:19|20)?\d\d\b|\b" + MONTH +
    r"\s+\d{1,2}(?:st|nd|rd|th)?\s*,?\s*(?:19|20)\d\d\b|\b(?:19|20)\d\d-\d\d-\d\d\b|"
    r"\b\d{1,2}[/.\-]\d{1,2}[/.\-](?:19|20)?\d\d\b", re.I)
KEY = re.compile(r"version|\bv\s?\d|amendment|original|final|history|database lock|data ?base lock|unblind", re.I)


def draw(ids, n=N, seed=SEED):
    ids = sorted(ids)
    return random.Random(seed).sample(ids, min(n, len(ids)))


def candidates(text):
    """Lines that carry a key word and have a date on the same or a neighbouring line."""
    lines = text.splitlines()
    out = []
    for i, line in enumerate(lines):
        if KEY.search(line) and DATE.search(" ".join(lines[max(0, i - 1):i + 2])):
            out.append(" / ".join(x.strip() for x in lines[max(0, i - 1):i + 2] if x.strip()))
    return out


def main(datadir, resultdir, tmpdir):
    check_freeze()
    tmp = pathlib.Path(tmpdir).resolve()
    if ROOT in tmp.parents or tmp == ROOT:
        raise SystemExit("TMPDIR must be outside the study folder")
    tmp.mkdir(parents=True, exist_ok=True)
    with open(resultdir + "/open_trials.csv", encoding="utf-8") as f:
        flagged = {r["nct"]: r for r in csv.DictReader(f) if r["after"] == "True"}
    with gzip.open(datadir + "/open.jsonl.gz", "rt", encoding="utf-8") as f:
        studies = {s["protocolSection"]["identificationModule"]["nctId"]: s for s in map(json.loads, f)}
    rows = []
    for nct in draw(flagged):
        docs = studies[nct]["documentSection"]["largeDocumentModule"]["largeDocs"]
        for d in [d for d in docs if d.get("hasSap")]:
            pdf = tmp / ("%s_%s" % (nct, pathlib.Path(d["filename"]).name))
            url = "https://cdn.clinicaltrials.gov/large-docs/%s/%s/%s" % (nct[-2:], nct, d["filename"])
            status, chars = "ok", 0
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
                pdf.write_bytes(urllib.request.urlopen(req, timeout=120).read())
                txt = pdf.with_suffix(".txt")
                subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)], check=True, timeout=300)
                text = txt.read_text(encoding="utf-8", errors="replace")
                chars = len(text.strip())
                pdf.with_suffix(".lines").write_text("\n".join(candidates(text)), encoding="utf-8")
            except Exception as e:  # recorded, coded from the PDF by hand or as unreadable
                status = type(e).__name__
            rows.append({"nct": nct, "file": d["filename"], "registry_date": d["date"],
                         "pcd": flagged[nct]["pcd"], "fetch": status, "text_chars": chars,
                         "cover_date_matches": "", "earlier_code": "", "earliest_stated_date": "",
                         "states_before_lock": ""})
            time.sleep(0.5)
    with open(resultdir + "/sample_coding.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(draw(flagged)), "trials,", len(rows), "documents")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
