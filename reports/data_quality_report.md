# PhonePe Pulse data quality report

## Scope and method

This report profiles the six original CSVs in the project root, checks the cleaned Power BI exports in `data/final/`, and validates the dimensional model and business-insight calculations. Original source files are not modified. The first unnamed CSV column is accepted only when it is a sequential export row index.

## Source quality profile

| Source | Rows | Coverage | Blank values | Duplicate business-key rows | Exact duplicate rows | Numeric issues | Negative values | Dimension cardinalities | Status |
|---|---:|---|---:|---:|---:|---:|---:|---|---|
| `aggregated_transaction.csv` | 3,594 | 2018:Q1,2,3,4; 2019:Q1,2,3,4; 2020:Q1,2,3,4; 2021:Q1,2,3,4; 2022:Q1,2,3,4 | 0 | 0 | 0 | 0 | 0 | states=36; trans_type=5 | pass |
| `aggregated_user.csv` | 6,732 | 2018:Q1,2,3,4; 2019:Q1,2,3,4; 2020:Q1,2,3,4; 2021:Q1,2,3,4; 2022:Q1 | 0 | 0 | 0 | 0 | 0 | states=36; brand=20 | pass |
| `map_transaction.csv` | 14,636 | 2018:Q1,2,3,4; 2019:Q1,2,3,4; 2020:Q1,2,3,4; 2021:Q1,2,3,4; 2022:Q1,2,3,4 | 0 | 0 | 0 | 0 | 0 | states=36; district=723 | pass |
| `map_user.csv` | 14,640 | 2018:Q1,2,3,4; 2019:Q1,2,3,4; 2020:Q1,2,3,4; 2021:Q1,2,3,4; 2022:Q1,2,3,4 | 0 | 0 | 0 | 0 | 0 | states=36; district=723 | pass |
| `top_transaction.csv` | 5,920 | 2018:Q1,2,3,4; 2019:Q1,2,3,4; 2020:Q1,2,3,4; 2021:Q1,2,3,4; 2022:Q1,2,3,4 | 0 | 0 | 0 | 0 | 0 | states=36; district=364 | pass |
| `top_user.csv` | 5,920 | 2018:Q1,2,3,4; 2019:Q1,2,3,4; 2020:Q1,2,3,4; 2021:Q1,2,3,4; 2022:Q1,2,3,4 | 0 | 0 | 0 | 0 | 0 | states=36; district=309 | pass |

## Findings and handling

- All six sources have the same blank first header, loaded by pandas as `Unnamed: 0`; each column was verified as sequential and removed from Power BI exports.
- No missing/blank values, duplicate business keys, exact duplicate records, numeric parse failures, or negative measure values were found.
- State labels are URL-style lowercase strings. District labels differ across map and top files, so they remain source-specific and are not text-joined.
- `aggregated_user.csv` has only 2022 Q1 data; the other five sources cover Q1–Q4 through 2022. Missing later brand periods are not treated as zero.
- `top_transaction` and `top_user` have 409 unique keys each that are absent from the other table; the pipeline correctly leaves them unmerged.
- There is no merchant entity, top-category, app-open, or user-engagement field in the supplied files.

## Reconciliation and final checks

- Aggregated and map transaction counts and amounts were compared with a scale-aware tolerance; see `pipeline_reconciliation.csv`.
- Every cleaned table retained the original source row count and measure sums; relationship checks and all 15 insight metrics were independently validated against original CSVs.
- Amount precision comparison uses `max(0.01, abs(source total) × 1e-12)` due floating-point representation at these totals.

Detailed machine-readable results: `data_quality_summary.csv`, `final_validation.csv`, `business_insights_source_validation.csv`, and `model_relationship_validation.csv`.
