# Phase 3: ingestion, cleaning, validation, and export

## Run

From the project root, run:

```powershell
python src/phonepe_pipeline.py
```

The default input directory is the project root, where the six supplied CSVs remain unchanged. To use another directory containing those same six source files:

```powershell
python src/phonepe_pipeline.py --source-dir "C:\path\to\phonepe\csvs"
```

Python 3.10+ and pandas are required. Install pandas with `python -m pip install -r requirements.txt` if needed.

## Pipeline behavior

- `src/phonepe_pipeline.py` contains reusable ingestion, cleaning, validation, merge, and export functions, plus a command-line entry point.
- CSV files are read with UTF-8 BOM support. JSON input supports arrays of records and objects of records, with nested fields flattened. No JSON sources were supplied; unsupported JSON shapes fail with an instruction to inspect and explicitly adapt them.
- The six source schemas are enforced against Phase 2 inspection. The blank source header is dropped only when its values are exactly the verified sequential row index. State and district text is trimmed and case-normalized; district spellings are not mapped across source files.
- Blank/missing and nonnumeric required values fail the run. No imputation is performed because the inspected sources had no missing values and no evidence supports invented replacements.
- Exact duplicate rows are removed. Duplicate business keys with conflicting records fail the run rather than being silently discarded.
- The `top_transaction` and `top_user` tables are merged only if state/year/quarter/district keys match completely and one-to-one. This dataset has 409 keys unique to each table, so the combined table is intentionally skipped and both source tables remain separate.
- Aggregate transaction count and amount are compared between `aggregated_transaction` and `map_transaction`. Numeric comparison tolerance is the greater of 0.01 and 1e-12 times the compared total, to handle floating-point summation at the observed scale. The observed amount difference was about 0.14 on a total near 121.4 trillion.

## Outputs

- `data/processed/`: six cleaned source tables, with source field names standardized, plus any safe combined table (none is produced for the current top tables).
- `data/final/`: six Power BI import CSVs, one per source table.
- `reports/pipeline_quality.csv`: rows read/kept, exact duplicates removed, missing-value result, and merge disposition.
- `reports/pipeline_reconciliation.csv`: measure sums and transaction count/value reconciliation results.
- `reports/pipeline.log`: timestamped execution log and warnings/errors.

The pipeline run completed successfully on the supplied CSVs. All six tables retained their source row counts; no missing values or exact duplicates were found. Transaction count totals reconciled exactly; transaction amount totals passed the stated floating-point tolerance. The original root CSVs were not modified.
