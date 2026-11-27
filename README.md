# NHC Paper-Mill Retraction Study

Retraction outcomes and downstream citation burden of paper-mill articles officially sanctioned by China's National Health Commission: a retrospective cohort and bibliometric study.

**Author:** Dai Zhensheng, MD, PhD — Department of Hematology, Shanghai Pudong Hospital, Fudan University Pudong Medical Center, Shanghai, China.

## Key findings

- Of 94 articles named in six NHC notice batches (April–November 2026), 86 were matched to published articles.
- Only **19.8% (17/86)** had been retracted as of 27 November 2026.
- **70.6%** of retractions predated the NHC notices.
- The 69 unretracted articles had accumulated **1,422 citations**; 87.0% were cited by review-type publications and 20.3% by systematic reviews or meta-analyses.

## Repository structure

```
code/       Analysis scripts (Python 3)
data/       Processed data (S1–S6 supplementary tables)
raw_data/   Raw API responses (Crossref, OpenAlex, Semantic Scholar) and the source NHC dataset
```

## Data sources

- NHC public notices — archived at Zenodo (doi:10.5281/zenodo.23770100, Gengyan Tang)
- Crossref REST API — https://api.crossref.org
- Retraction Watch database — https://retractionwatch.com
- OpenAlex API — https://api.openalex.org
- Semantic Scholar API — https://api.semanticscholar.org

## Reproduction

Dependencies: Python 3 with `pandas`, `lifelines`, `requests`, `matplotlib`.

Run the scripts in `code/` in the order documented in `data/S3_code_README.md`. Raw data files are provided in `raw_data/`; the full Retraction Watch database (74,131 records) is available from retractionwatch.com and is also deposited on Zenodo with this study's data.

## Status

Submitted to *BMJ Evidence-Based Medicine*. A citation will be added after publication.
