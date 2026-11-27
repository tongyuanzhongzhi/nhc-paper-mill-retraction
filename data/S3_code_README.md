# Supplementary Material S3 — Reproducible analysis code

This document describes the analysis pipeline for "Retraction outcomes and downstream citation burden of paper-mill articles officially sanctioned by China's National Health Commission: a retrospective cohort and bibliometric study."

**Project layout.** The submission package (`投稿包/`) contains the manuscript, figures, cover letter and this supplementary material. All process files — scripts, raw data, intermediate data, and archived drafts — are kept in `工作文件/`:

```
投稿包/         manuscript, cover letter, Figures 1–3, Supplementary S1–S6
工作文件/
  ├── 分析脚本/      reproducible Python scripts
  ├── 原始数据/      source dataset + Retraction Watch database
  ├── 结果/          intermediate data (CSV/JSONL)
  ├── 初稿/          archived first draft
  └── 旧图/          superseded figures
```

All analysis was performed in Python 3 (pandas, numpy, lifelines, scipy, matplotlib).

## Requirements

```
pandas >= 2.0
numpy
lifelines >= 0.27      # Kaplan–Meier survival analysis
scipy                   # exact binomial confidence intervals
matplotlib >= 3.5      # figures
openpyxl                # Excel I/O
```

All scripts use only the Python standard library (`urllib`) for API calls; no third-party HTTP clients are required.

## Data flow

```
工作文件/原始数据/NHC_paper_mill_V2_20261105.xlsx   (source: Zenodo 10.5281/zenodo.23770100, v2 2026-11-05)
        │  analyze.py
        ▼
工作文件/结果/nhc_paper_mill_clean.csv              (94 records, cleaned)
        │  collect_metadata.py                     (Crossref + OpenAlex: pub dates, journals, citations)
        ▼
工作文件/结果/doi_metadata.csv                      (86 published DOIs × metadata)
        │  final_analysis.py                       (retraction-date adjudication, temporality, subspecialty)
        ▼
工作文件/结果/analysis_enriched.csv                 (94 records, fully enriched)
        │
        ├── citation_contamination.py              (Semantic Scholar: review / SR-MA citation screen)
        │        ▼
        │   工作文件/结果/citation_contamination.csv
        │
        ├── make_km.py                             (Kaplan–Meier + log-rank)
        │        ▼
        │   投稿包/Figure2_km.png/.pdf; 工作文件/结果/km_data.csv
        │
        ├── make_fig1.py                           (STROBE cohort flowchart)
        │        ▼
        │   投稿包/Figure1_flowchart.png/.pdf
        │
        ├── make_fig1_fig3.py                      (publisher conversion + citation burden dual panel)
        │        ▼
        │   投稿包/Figure3_dual.png/.pdf
        │
        └── make_supplementary.py                  (S1 full records, S2 retraction-date source)
                 ▼
            投稿包/supplementary/S1_full_records.{xlsx,csv}, S2_retraction_dates.{xlsx,csv,md}
```

Intermediate data (CSV/JSONL) are written to `工作文件/结果/`; figures and supplementary tables are written directly into `投稿包/`.

## Script-by-script notes

**analyze.py** — Reads the raw Zenodo Excel, normalizes columns, categorizes publication status, maps DOI prefixes to publishers, and emits `nhc_paper_mill_clean.csv`.

**collect_metadata.py** — For each published DOI, queries the Crossref REST API (`works/{doi}`) for publication date, journal, citation count, and retraction relations, and the OpenAlex API (`works/doi:{doi}`) for independent citation counts. Emits `doi_metadata.csv` (JSONL checkpoint for resilience).

**final_analysis.py** — Merges metadata with the clean records; applies the retraction-date table (exact dates from the Retraction Watch database and Crossref retraction notices; year-precision otherwise); classifies retraction temporality (pre-notice / post-notice / indeterminate) by comparing each retraction date with its article's notice date; classifies subspecialty from title keywords; computes publication-to-retraction lag; and runs the downstream citation screen (review-type and systematic-review/meta-analysis citations via the Semantic Scholar `citations` endpoint). Emits `analysis_enriched.csv` and `citation_contamination.csv`.

**make_km.py** — Builds time-to-event data (origin = publication date, event = retraction, right-censoring at 2026-11-27) and fits Kaplan–Meier models overall and by publisher group (Hindawi; Wiley/T&F/BMC; other); runs the 3-group log-rank test; emits `Figure2_km.png/.pdf`.

**make_fig1.py / make_fig1_fig3.py** — Render the STROBE cohort flowchart and the dual-panel publisher figure.

**make_supplementary.py** — Emits S1 (full 94-record table) and S2 (retraction-date source and temporality table).

## Retraction-date conventions (transparency note)

- **Exact dates** were taken from the Retraction Watch database (full database archived locally at `工作文件/原始数据/RetractionWatch_database_20261127.csv`, downloaded 27 Nov 2026 from the Crossref Retraction Watch data repository, gitlab.com/crossref/retraction-watch-data), cross-checked against Crossref retraction-notice records.
- **Year-precision** is used where the publisher signals retraction (e.g., a "RETRACTED:" title prefix or an `update-to` relation) but no exact public retraction date is retrievable. In the Kaplan–Meier analysis, year-precision dates were imputed to 15 June of the relevant year (15 December where a mid-year imputation would precede the publication date); one in-place retraction with no recoverable date (Tissue and Cell) was treated as occurring at the observation date (27 November 2026). This is flagged in S2 and does not affect the pre-/post-notice classification, which is exact where dates are exact and otherwise reported as "indeterminate".
- **Publication dates** use the source dataset's publication-year field (consistent across all analyses); exact Crossref publication dates are retained in `doi_metadata.csv` for reference.

## Reproducibility

Run the scripts in the order shown above with the same source files. API-derived fields (citation counts, review-citation counts) are snapshots and may differ slightly on re-run as indexing changes; the retraction-status and temporality determinations are stable.

All scripts are bundled as `analysis_code.zip` in the supplementary materials.
