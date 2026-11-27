# Supplementary Material S4 — Data availability statement

The primary data for this study are publicly available:

1. **NHC notices.** The six batches of notices issued by the National Health Commission of the People's Republic of China (关于涉"论文工厂"严重学术造假行为调查处理结果的通报, batches 1–6, 9 April to 5 November 2026) are published on the NHC website (www.nhc.gov.cn). The notice URLs are recorded in the full record table (Supplementary S1).

2. **Compiled dataset.** Tang G. *Paper Mill-Related Articles Reported in China's National Health Commission Notices: Publication and Retraction Status (2026)* [dataset]. Zenodo; 2026. doi:10.5281/zenodo.23770100 (version v2, dated 5 November 2026). This dataset compiles the article records from the NHC notices and matches them against publication records.

3. **Verification and citation sources.** Retraction status was independently verified against the Crossref REST API (https://api.crossref.org), the Retraction Watch database, and the Semantic Scholar and OpenAlex APIs. These are public services.

**Raw API responses archived locally.** The complete, unprocessed JSON responses retrieved for all 86 published DOIs from the three APIs are archived locally for verification (in the project's `工作文件/原始数据/` directory):

| Archive file | Content |
|---|---|
| `crossref_works_raw_20261127.jsonl` | Full Crossref `works/{doi}` responses (86 DOIs) — retraction relations (`update-to`, `is-retracted-by`), publication metadata |
| `openalex_works_raw_20261127.jsonl` | Full OpenAlex `works/doi:{doi}` objects (86 DOIs) — citation counts, cited-by links |
| `semanticscholar_citations_raw_20261127.jsonl` | Full Semantic Scholar `citations` responses, limit=1000 (86 DOIs) — citing-paper types and titles used for the review / systematic-review screening |

Each line is a complete JSON object keyed by DOI. These archives preserve the exact source data underlying the retraction-status and citation analyses.

**Processed data and analysis code** are provided as Supplementary Material S1–S6 (full record table; retraction-date source table; analysis code and pipeline documentation; adjudication log) and are available from the corresponding author on request.

**Citation snapshot.** Citation counts reflect the OpenAlex index as accessed on 27 November 2026 and are a point-in-time snapshot; counts may change as indexing updates. The raw archives above were fetched on 27 November 2026 and correspond to the same snapshot used in the analysis.
