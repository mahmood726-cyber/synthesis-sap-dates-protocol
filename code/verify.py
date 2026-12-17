"""Second implementation of the primary count. Shares no code with analyse.py.

Compares ISO date strings instead of date objects. Usage: python verify.py DATADIR RESULTDIR
"""
import gzip
import json
import sys


def main(datadir, resultdir):
    with open(resultdir + "/results.json", encoding="utf-8") as f:
        saved = json.load(f)
    bad = 0
    for group in ("open", "masked"):
        k = n = 0
        with gzip.open("%s/%s.jsonl.gz" % (datadir, group), "rt", encoding="utf-8") as f:
            for line in f:
                s = json.loads(line)
                pc = s["protocolSection"]["statusModule"].get("primaryCompletionDateStruct", {})
                day = pc.get("date", "")
                if len(day) == 7:
                    day += "-31"  # string upper bound of the month
                docs = s.get("documentSection", {}).get("largeDocumentModule", {}).get("largeDocs", [])
                sap = [d.get("date") for d in docs if d.get("hasSap")]
                if pc.get("type") != "ACTUAL" or not "2018" <= day[:4] <= "2025" or not sap or not all(sap):
                    continue
                n += 1
                k += min(sap) > day
        ok = (k, n) == (saved[group]["primary"]["k"], saved[group]["primary"]["n"])
        bad += not ok
        print(group, k, n, "MATCH" if ok else "MISMATCH")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
