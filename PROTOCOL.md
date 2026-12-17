# Protocol: Can the posted analysis plan of an open-label randomised trial be shown to predate primary completion?

Written 2026-12-17 by an AI assistant for the journal owner. Frozen by PROTOCOL.sha256 before the outcome was computed in the eligible population. Not registered externally; a public timestamp (a pushed commit) is needed before the analysis is run.

## 1. Question

In open-label randomised trials on ClinicalTrials.gov with posted results and a posted statistical analysis plan (SAP), how often is every currently posted SAP-containing document dated after the actual primary completion date?

A later date does **not** mean the plan was written after outcome data were seen. It means the currently posted documents and their dates cannot show that it was written before primary completion. Finalising an SAP after the last visit but before database lock is ordinary practice. ICH E9 asks for finalisation before the blind is broken and for a formal record of that time; an open-label trial has no blind to break.

## 2. Prior work (searched 2026-12-17)

Sources: PubMed (connector), Europe PMC REST, OpenAlex, Consensus (3 results per query), web search. Abstracts, titles and search summaries were read, not full texts. **No study of posted SAP dates against registry completion dates was found.** "Not found" is not proof of absence.

Nearest work:

| Study | What it did | PMID / DOI |
|---|---|---|
| Dal-Ré 2023 | Whether results, protocols and SAPs are posted | 37581640; 10.1007/s00228-023-03550-z |
| Kahan 2020 | 100 published trials: was a prespecified analysis available, and when was it dated (12 available, 2 dated before recruitment) | 32730852; 10.1016/j.jclinepi.2020.07.015 |
| Cro 2020 | 101 trials in six journals: planned versus conducted analyses; notes many documents dated after trial start | 32466758; 10.1186/s12916-020-01590-1 |
| Greenberg 2018 | Completeness of analysis pre-specification in 99 published protocols | 29864539; 10.1016/j.jclinepi.2018.05.023 |
| Chan 2008 | Protocol versus publication discrepancies in analyses | 19056791; 10.1136/bmj.a2299 |
| Kapp 2022 | COVID-19 trials: availability of protocols and SAPs | 36154932; 10.1186/s12916-022-02567-y |

What is new here: the whole registry population rather than a journal sample, and one dated, reproducible comparison. It is descriptive.

## 3. What the fields mean (checked before freezing)

From the ClinicalTrials.gov results data element definitions and document review criteria (text read from the site's own page scripts, 2026-12-17):

- **Document Date:** "The date on which the uploaded document was most recently updated and, if needed, approved by a human subjects protection review board." It is the date of the **latest** version, not the first, and it is declared by the sponsor.
- Review criteria: the field must be consistent with the latest version date in the document; the cover page must carry that date (also 42 CFR 11.48(a)(5)); the document type must reflect the content.
- Documents should be the most recent version reviewed by the ethics board, with all approved amendments. New versions may be uploaded.
- **uploadDate** is the date the file was uploaded to the registry. It is not the document date.
- **Type:** `hasProtocol` and `hasSap` flag combined files. A combined file has one date, which may reflect a protocol amendment and not a change to the analysis.

### Pilot

60 trials (61 SAP-containing documents) drawn with seed 63 from open-label randomised trials with primary completion 18 January to 31 December 2017 or from 2026: **outside the eligibility window**, so no pilot trial can enter the main sample (`pilot/`). No comparison of document and completion dates was tabulated.

| Item | Found |
|---|---|
| SAP documents with a date field (full YYYY-MM-DD) | 61 of 61 |
| Combined protocol and SAP (with or without consent form) | 40 of 61 |
| Trials with more than one SAP-containing document | 1 of 60 |
| Document date before upload date / same day / after | 60 / 1 / 0 |
| Readable text (3 files had little or none) | 58 of 61 |
| Registry date found in the readable file (automated, several date formats) | 54 of 58; at least one of the 4 misses is a date format the pattern did not cover |
| Primary completion date given as month only | 14 of 60 |

Seen by reading: some files carry a version table showing an earlier SAP version (for example, a version 1.0 dated a year or more before the version whose date is in the registry field). So the date field alone overstates how often no earlier plan is documented. Section 7 measures this.

## 4. Eligibility

Randomised allocation; masking "NONE"; results posted; at least one posted document with `hasSap` true, all such documents dated; primary completion date of type ACTUAL between 2018-01-01 and 2025-12-31. The full population is taken (no sampling). Count returned by the API on 2026-12-17 before the ACTUAL restriction: 6,838 (count only). Comparison group: the same with masking SINGLE, DOUBLE, TRIPLE or QUADRUPLE (14,476).

## 5. Estimand and decision rule

**Primary estimand:** the proportion of eligible open-label trials in which the earliest date among the currently posted SAP-containing documents is later than the actual primary completion date. A month-only completion date is taken as the last day of the month.

**Rule** (on the proportion itself; the population is complete, so no confidence interval):

- above 50%: "often not verifiable" (for the typical such trial, the posted plan's date cannot show that it came first);
- below 25%: "usually verifiable" (at least three in four can, taking the sponsor's date at face value);
- 25% to 50% inclusive: "intermediate".

There is no external standard for these limits. They are conventions (a majority, and one in four) fixed before looking.

"Verifiable" throughout means only that the sponsor-declared date does not postdate completion.

**Primary completion is a lenient bar.** In an open-label trial outcomes can be seen from the first participant. A plan dated before primary completion may still follow sight of data. Secondary analysis S4 applies the stricter bar.

## 6. Secondary and sensitivity analyses (all descriptive, no tests)

- S1 Masked trials, same measure. Here a date after completion but before unblinding is expected to be acceptable; the group shows how much of the open-label figure is common practice.
- S2 By document form: trials whose SAP documents are all stand-alone versus any combined file; and, where a stand-alone SAP exists, its date alone.
- S3 More than 30, 90 and 365 days after primary completion; after study completion date.
- S4 Every SAP document dated after the study start date.
- S5 A separately posted protocol dated on or before primary completion (it may pre-specify the primary analysis): overall and among flagged trials; and the proportion with neither an SAP nor a protocol so dated.
- S6 A current SAP document uploaded on or before primary completion (a system date; upload dates of replaced versions are not available).
- S7 By lead sponsor class, completion year and phase.
- Sensitivity: month-only completion date as first day, or excluded; excluding documents dated after their upload; excluding 2025 completions (results still arriving). The verdict is reported for each.

## 7. Document-reading sample (key secondary)

A simple random sample of 150 flagged open-label trials (all if fewer), seed 20261217 (`code/pdf_sample.py`). Every SAP-containing document is read, using the script's candidate lines and then the file itself where unclear. Codes, one per trial:

- **A** the file states that an earlier version of the SAP (or of the statistical section, in a combined file) was dated on or before primary completion;
- **B** not A, but it states that an earlier protocol version was so dated, without showing what it said about analysis;
- **C** neither;
- **U** unreadable or not retrieved.

Also recorded: cover date equals registry date (yes/no); earliest stated SAP date; whether the file states that the SAP was fixed before database lock or before access to outcome data (a statement, not verification). Two separate AI reading passes; disagreements and all U go to the human. Reported: proportions with Wilson 95% intervals (half-width at most about 8 points). No investigator names or addresses are stored; downloaded files stay outside the study folder and are deleted after coding.

## 8. Human check (about 30 to 40 minutes)

1. 20 documents drawn at random from the reading sample (seed 20261218): confirm the cover date, the code and the earliest date. Report agreement. If more than 2 of 20 codes are wrong, all 150 are recoded.
2. 10 of those 20: open the trial's record history on the website and note whether an earlier version had posted an SAP dated on or before primary completion. Report the count. If 3 or more of 10 did, the title and conclusion say "currently posted documents" and give this figure beside the primary result.

## 9. Reporting

STROBE items for a cross-sectional registry study. Same question and title whatever the result. The words "after seeing the data", "post hoc plan" and any naming of single trials or sponsors as at fault are not used.

## 10. Limits

- Only the latest documents are read through the API. Earlier uploads may exist in the record history.
- Document dates are sponsor-declared and may reflect ethics approval of an amendment.
- Completion is not database lock, and database lock is not in the registry.
- A date on or before completion is not proof of pre-specification.
- The registered outcome measures have their own history and may pre-specify outcomes (not analyses); not examined.
- Only trials with posted results and an SAP: nothing about trials that post neither. Posting is required only for some trials.
- Masking is as registered.

## 11. Running it

```
python -m pytest tests
python code/fetch.py data
python code/analyse.py data results
python code/verify.py data results
python code/pdf_sample.py data results <folder outside the study>
```

`analyse.py` and `pdf_sample.py` stop if a frozen file has changed. `verify.py` is a second implementation of the primary count by the same author, not an independent one. Record the API data timestamp (`data/fetch_meta.json`). ClinicalTrials.gov data are public; name the source and the access date.
