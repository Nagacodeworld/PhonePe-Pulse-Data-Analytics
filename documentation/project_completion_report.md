# PhonePe Pulse project completion report

## Delivered

- Project folder structure, dataset inspection, modular Python CSV/tabular-JSON pipeline, Power BI-ready fact/dimension/parameter CSVs, DAX documentation, four-page report design, theme, slicer configuration, an interactive local Streamlit dashboard, and 15 evidence-based insights.
- Final audit: 6 original CSVs profiled, 15 insights recalculated from raw sources, 12 dimension-to-fact checks passed, and 13 model CSV tables written (53,723 rows combined).

## Validation outcome

All final validation checks passed. Source/export row counts and measure totals matched; aggregated and map transaction totals reconciled; all insight values matched independent calculations from source CSVs. No source file was modified.

## Data and modeling limits

- Device-brand data ends in 2022 Q1, though transaction and district registered-user sources extend through 2022 Q4.
- Merchant payments are available only as a transaction category; merchant entities/counts are not supplied.
- Top-category, app-open, and user-engagement measures are unsupported by the supplied fields.
- District labels are not reconciled across source-specific map/top tables.

## Power BI status

The dimensional CSV model, DAX measures, page design, theme JSON, slicer parameter tables, tooltip/drill-through/reset instructions, and interactive Streamlit dashboard are prepared. A PBIX has not been generated or validated in Power BI Desktop. The Streamlit dashboard uses state/district ranked visuals; geographic maps still require verified boundary geometry or geocoding.

The local Streamlit dashboard was started at `http://localhost:8501`; its health endpoint returned HTTP 200.

## Reproduction

See the root `README.md` for setup and execution commands. Final validation is reproducible with `python src/validate_project.py`.
