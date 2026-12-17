"""Synthetic records only. Run: python -m pytest tests"""
import datetime as dt
import gzip
import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "code"))
import analyse  # noqa: E402
import pdf_sample  # noqa: E402
import verify  # noqa: E402


def study(nct="NCT00000001", pcd="2020-06-15", docs=(("2020-07-01", True, False),), kind="ACTUAL"):
    return {
        "protocolSection": {
            "identificationModule": {"nctId": nct},
            "statusModule": {"startDateStruct": {"date": "2019-01"},
                             "completionDateStruct": {"date": "2020-12-31"},
                             "primaryCompletionDateStruct": {"date": pcd, "type": kind}},
        },
        "documentSection": {"largeDocumentModule": {"largeDocs": [
            {"date": d, "hasSap": sap, "hasProtocol": prot, "uploadDate": "2021-01-05T10:00", "filename": "x.pdf"}
            for d, sap, prot in docs]}},
    }


def test_after_and_same_day():
    assert analyse.record(study())[0]["after"] is True
    assert analyse.record(study(docs=(("2020-06-15", True, False),)))[0]["after"] is False


def test_earliest_sap_document_decides_and_non_sap_is_ignored():
    r, _ = analyse.record(study(docs=(("2020-07-01", True, False), ("2020-01-01", True, True))))
    assert r["after"] is False and r["standalone_only"] is False and r["standalone_after"] is True
    r, _ = analyse.record(study(docs=(("2020-07-01", True, False), ("2019-01-01", False, True))))
    assert r["after"] is True and r["protocol_dated_by_pcd"] is True


def test_month_only_completion_date():
    s = study(pcd="2020-07", docs=(("2020-07-15", True, False),))
    assert analyse.record(s)[0]["after"] is False
    assert analyse.record(s, month_end=False)[0]["after"] is True


def test_thresholds_are_strict():
    d = (dt.date(2020, 6, 15) + dt.timedelta(90)).isoformat()
    r, _ = analyse.record(study(docs=((d, True, False),)))
    assert r["after_30"] is True and r["after_90"] is False


@pytest.mark.parametrize("kwargs", [dict(kind="ESTIMATED"), dict(pcd="2017-12-31"), dict(pcd="2026-01"),
                                    dict(docs=(("2020-01-01", False, True),)),
                                    dict(docs=((None, True, False),))])
def test_exclusions(kwargs):
    r, why = analyse.record(study(**kwargs))
    assert r is None and why


def test_verdict_boundaries():
    assert analyse.verdict(0.501) == "often not verifiable"
    assert analyse.verdict(0.50) == analyse.verdict(0.25) == "intermediate"
    assert analyse.verdict(0.249) == "usually verifiable"
    assert analyse.verdict(None) == "no data"


def test_empty_input():
    out, rows = analyse.summarise([])
    assert rows == [] and out["primary"]["p"] is None


def test_second_implementation_agrees(tmp_path):
    studies = [study("NCT00000001"), study("NCT00000002", docs=(("2019-01-01", True, False),)),
               study("NCT00000003", pcd="2020-07", docs=(("2020-07-31", True, False),)),
               study("NCT00000004", kind="ESTIMATED")]
    res = {}
    for g in ("open", "masked"):
        with gzip.open(tmp_path / (g + ".jsonl.gz"), "wt", encoding="utf-8") as f:
            f.writelines(json.dumps(s) + "\n" for s in studies)
        res[g] = analyse.summarise(studies)[0]
    assert (res["open"]["primary"]["k"], res["open"]["primary"]["n"]) == (1, 3)
    (tmp_path / "results.json").write_text(json.dumps(res))
    with pytest.raises(SystemExit) as e:
        verify.main(str(tmp_path), str(tmp_path))
    assert e.value.code == 0


def test_sample_is_reproducible():
    ids = ["NCT%08d" % i for i in range(1000)]
    a = pdf_sample.draw(ids)
    assert a == pdf_sample.draw(reversed(ids)) and len(set(a)) == 150
    assert pdf_sample.draw(ids[:3]) and len(pdf_sample.draw(ids[:3])) == 3


def test_candidate_lines():
    t = "Version history\nV1.0 (16FEB2016)\nnothing\n\nsample size was 100\n27/Feb/2017 visit"
    out = pdf_sample.candidates(t)
    assert any("16FEB2016" in x for x in out) and not any("sample size" == x for x in out)
    assert pdf_sample.DATE.search("27/Feb/2017") and pdf_sample.DATE.search("October 3, 2016")
