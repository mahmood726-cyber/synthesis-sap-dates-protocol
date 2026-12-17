"""Download the eligible records from the ClinicalTrials.gov API v2.

Only dates, design flags, sponsor class, phase and document metadata are requested.
No contact, official or location fields are requested.
Usage: python fetch.py OUTDIR
"""
import datetime
import gzip
import json
import sys
import urllib.parse
import urllib.request

API = "https://clinicaltrials.gov/api/v2/"
FIELDS = ",".join([
    "NCTId", "StartDate", "PrimaryCompletionDate", "PrimaryCompletionDateType",
    "CompletionDate", "ResultsFirstSubmitDate", "LeadSponsorClass", "Phase",
    "DesignAllocation", "DesignMasking", "LargeDocumentModule",
])
MASKED = " OR ".join("AREA[DesignMasking]%s" % m for m in ("SINGLE", "DOUBLE", "TRIPLE", "QUADRUPLE"))
WINDOW = "AREA[PrimaryCompletionDate]RANGE[2018-01-01,2025-12-31]"
BASE = "AREA[DesignAllocation]RANDOMIZED AND AREA[LargeDocHasSAP]true AND " + WINDOW
QUERIES = {
    "open": BASE + " AND AREA[DesignMasking]NONE",
    "masked": BASE + " AND (" + MASKED + ")",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def fetch(advanced):
    studies, token, total = [], None, None
    while True:
        p = {"filter.advanced": advanced, "aggFilters": "results:with",
             "fields": FIELDS, "pageSize": 1000, "countTotal": "true"}
        if token:
            p["pageToken"] = token
        d = get(API + "studies?" + urllib.parse.urlencode(p))
        total = d.get("totalCount", total)
        studies += d["studies"]
        token = d.get("nextPageToken")
        if not token:
            break
    ids = {s["protocolSection"]["identificationModule"]["nctId"] for s in studies}
    if total is None or len(ids) != total or len(studies) != total:
        raise RuntimeError("incomplete download: %s of %s" % (len(ids), total))
    return studies


def main(outdir):
    meta = {"fetched_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "version": get(API + "version"), "queries": QUERIES, "counts": {}}
    for name, q in QUERIES.items():
        studies = fetch(q)
        meta["counts"][name] = len(studies)
        with gzip.open("%s/%s.jsonl.gz" % (outdir, name), "wt", encoding="utf-8") as f:
            for s in sorted(studies, key=lambda s: s["protocolSection"]["identificationModule"]["nctId"]):
                f.write(json.dumps(s, sort_keys=True) + "\n")
    with open(outdir + "/fetch_meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    print(meta["counts"])


if __name__ == "__main__":
    main(sys.argv[1])
