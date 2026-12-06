# Phase 5: DAX measures

The copy-ready measure definitions are in [phonepe_measures.dax](phonepe_measures.dax). Create each expression as a **measure** in Power BI Desktop after loading the model tables in `data/final/model/` and establishing the Phase 4 relationships.

## Supported measures

| Measure | Source / behavior |
|---|---|
| Total Transactions | Sum of `Fact_Transactions[TransactionCount]` (state/category aggregate). |
| Total Transaction Value | Sum of `Fact_Transactions[TransactionAmount]`. |
| Average Transaction Value | Transaction value divided by transaction count. |
| Previous Year Transactions | Prior year, retaining visible quarter selection; uses the latest visible year if multiple years are selected. |
| YoY Growth | Difference from prior-year transactions divided by prior-year transactions. Blank when prior year is unavailable/zero. |
| Transaction CAGR | Annualized change from the first to last selected year, using full-year totals and selected geography/category filters. Blank for a zero-length interval or invalid starting value. |
| Registered Users | Sum at the latest visible year-quarter from `Fact_Users`, avoiding addition across multiple quarters. |
| Top 10 States | State rank and 1/0 flag based on `Total Transactions`; apply the flag as a visual filter equal to 1. |
| Top 10 Districts | District rank and 1/0 flag based on `District Transactions`; use district-grain visuals and the map transaction geography source. |

Additional measures `District Transactions`, `District Transaction Value`, `Brand User Count`, and `Brand Share` support district and device-brand views. They remain separate from state/category transaction and registered-user measures because their fact grains and meanings differ. Format currency, growth, CAGR, and share measures in Power BI according to report conventions; `BrandShare` is stored as source decimal proportions (for example, 0.25 means 25%).

Phase 7 adds `[Selected Metric Value]`, `[Selected User Metric]`, and `[Selected Growth Metric]` to drive the disconnected Data Section, Metric Selection, User Metric, and Growth Period dropdowns. See [slicer_setup.md](slicer_setup.md) for supported combinations and placement.

Phase 8 adds period-aware page and chart title measures for conditional visual titles. See [interactions_and_tooltips.md](../powerbi/interactions_and_tooltips.md) for the title-to-visual mapping and the remaining Power BI Desktop configuration steps.

## Unsupported measures

- **App Opens:** no app-open field is present in any supplied file.
- **User Engagement:** the data has no engagement numerator/denominator or event measure.

No placeholder measure values are provided for these unsupported metrics.

## Usage notes

- The date dimension is at year-quarter grain, not day grain. Prior-year logic retains quarter selection explicitly; do not use day-based time-intelligence functions such as `SAMEPERIODLASTYEAR` with this dimension.
- `Fact_Transactions` and `Fact_TransactionGeography` contain the same broad transaction totals at different grains. Use the first for category/state reporting and the second for district reporting. Do not add their measures together.
- `Fact_Top` is a subset/ranking source and should not feed overall total cards. Use it only for top-view-specific visuals.
- Registered users are treated as a period-end stock. The measure selects the latest visible quarter rather than summing registrations over time.
- Top 10 flags are designed for visual-level filtering (`= 1`). District ranks respond to the current state and geography source/level filters; use `Dim_Geography[State]` and district-grain rows in the visual.
