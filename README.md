# PhonePe Pulse Data Visualization and Exploration

An end-to-end fintech analytics project built from the PhonePe Pulse files supplied in this workspace. The project includes a logged Python ingestion/cleaning pipeline, Power BI-ready exports, a dimensional CSV model, DAX measures, report design assets, and source-backed business insights.

## Data coverage and limits

The six original CSVs are in the project root and remain unchanged. Transaction, map, and top files cover 2018 Q1 through 2022 Q4. `aggregated_user.csv` covers 2018 Q1 through 2022 Q1 only. Device-brand visuals and insights must not treat later periods as zero.

The data supports transaction counts/value, transaction categories, state/district rollups, registered-user counts, and device-brand-associated counts. It does not contain merchant entities, top-category rankings, app opens, or engagement fields. “Merchant payments” is a transaction category, not a merchant-level dataset. Amounts are labeled in source units because currency metadata was not supplied.

## Repository layout

```text
data/
  raw/                 # reserved; original source CSVs remain in project root
  processed/           # standardized source tables
  final/               # Power BI-ready source tables
    model/             # dimensions, facts, and disconnected selector tables
src/                   # pipeline, model, insights, and validation scripts
documentation/         # dataset inspection, DAX, slicer setup, completion report
powerbi/               # theme and four-page report/interactions design
reports/               # quality, reconciliation, insights, and validation outputs
```

## Setup

Python 3.10+ and pandas are required.

```powershell
python -m pip install -r requirements.txt
```

## Run the workflow

Run from the project root. The original root CSVs are read but not modified.

```powershell
python src/phonepe_pipeline.py
python src/build_powerbi_model.py
python src/generate_business_insights.py
python src/validate_project.py
```

Launch the interactive four-view local dashboard with:

```powershell
python -m streamlit run src/dashboard_app.py
```

Streamlit prints the local URL (normally `http://localhost:8501`). The dashboard uses the validated CSV outputs and includes 11 available dropdown filters. It shows state/district ranked views rather than a map because no coordinates or boundary geometry were supplied.

`phonepe_pipeline.py` also accepts `--source-dir "C:\path\to\csvs"` when the six files are stored elsewhere.

### Pipeline outputs

- `data/processed/`: standardized individual source tables.
- `data/final/`: Power BI-ready source tables.
- `data/final/model/`: `Dim_Date`, `Dim_Geography`, `Dim_Category`, `Dim_DeviceBrand`, `Fact_Transactions`, `Fact_TransactionGeography`, `Fact_Users`, `Fact_UserBrands`, `Fact_Top`, and disconnected `Param_*` selector tables.
- `reports/pipeline_quality.csv`, `reports/pipeline_reconciliation.csv`, and `reports/pipeline.log`.

The top transaction and top user tables are not merged because each contains 409 state/year/quarter/district keys missing from the other. `Fact_Merchants` is omitted because no merchant entities or measures are supplied.

## Power BI

Use `documentation/powerbi_data_model.md` to create one-to-many, single-direction dimension-to-fact relationships. Add measures from `documentation/phonepe_measures.dax`, import `powerbi/phonepe_pulse_theme.json`, and use `documentation/slicer_setup.md` and `powerbi/interactions_and_tooltips.md` to configure slicers, titles, tooltips, drill-through, and reset bookmarks.

The four report pages are specified in `powerbi/report_design.md`: Executive Overview, Geographical Analysis, Transaction Analysis, and User and Merchant Analysis. District geocoding must be checked in Power BI Desktop because the sources contain no coordinates and district naming varies. A PBIX has not been generated or validated.

## Key documentation and reports

- Dataset schemas and coverage: `documentation/dataset_inspection.md`
- Pipeline behavior and commands: `documentation/data_pipeline.md`
- DAX measures and constraints: `documentation/dax_measures.md`
- Business insights: `reports/business_insights.md` and `reports/business_insights.csv`
- Data quality report: `reports/data_quality_report.md`
- Final audit results: `reports/final_validation.csv`
- Completion report: `documentation/project_completion_report.md`

All generated insight metrics are checked against independent calculations from the original source CSVs by `src/validate_project.py`.
