# Phase 7: dropdown slicers and parameter tables

`python src/build_powerbi_model.py` now writes four disconnected selector tables into `data/final/model/`. In Power BI Desktop, add the listed field to a Slicer visual and set **Slicer settings → Options → Style = Dropdown**. Keep the disconnected parameter tables unrelated to facts/dimensions; their selector measures read the selected value.

## Implemented slicer fields

| # | Dropdown | Field | Table / use |
|---:|---|---|---|
| 1 | Year | `Year` | `Dim_Date`; filters all facts through `PeriodKey` |
| 2 | Quarter | `Quarter` | `Dim_Date`; filters all facts through `PeriodKey` |
| 3 | State | `State` | `Dim_Geography`; filters facts through source-specific geography keys |
| 4 | District | `GeographyName` | `Dim_Geography`; set slicer visual filter `GeographyLevel = District`; use district-source context and do not assume cross-source name matches |
| 5 | Data Section | `DataSection` | Disconnected `Param_DataSection`; consumed by `[Selected Metric Value]` |
| 6 | Transaction Category | `TransactionCategory` | `Dim_Category`; filters `Fact_Transactions` |
| 7 | Geography Level | `GeographyLevel` | `Dim_Geography`; values State and District; apply source-specific context for map/top/user visuals |
| 8 | Metric Selection | `Metric` | Disconnected `Param_MetricSelection`; consumed with Data Section by `[Selected Metric Value]` |
| 9 | Device Brand | `DeviceBrand` | `Dim_DeviceBrand`; filters `Fact_UserBrands` |
| 10 | User Metric | `UserMetric` | Disconnected `Param_UserMetric`; consumed by `[Selected User Metric]` |
| 11 | Growth Period | `GrowthPeriod` | Disconnected `Param_GrowthPeriod`; consumed by `[Selected Growth Metric]` |

Use single-select for Data Section, Metric Selection, User Metric, and Growth Period. Multi-select can make the dynamic measures return blank because `SELECTEDVALUE` requires one choice. Year, Quarter, State, District, Category, Geography Level, and Device Brand can allow single- or multi-select as report design requires.

## Disconnected table options

- `Param_DataSection[DataSection]`: State Transactions, District Transactions, Registered Users, Device Brands, Top Records, Merchant Payments.
- `Param_MetricSelection[Metric]`: Transactions, Transaction Value, Average Transaction Value, Registered Users, Brand User Count, Brand Share.
- `Param_UserMetric[UserMetric]`: Registered Users, Brand User Count, Brand Share.
- `Param_GrowthPeriod[GrowthPeriod]`: YoY, CAGR.

Use `[Selected Metric Value]` in a visual that should respond to both Data Section and Metric Selection. Unsupported section/metric pairs return blank. For example, Brand Share only applies to Device Brands; Registered Users applies to the Registered Users or Top Records section. Use `[Selected User Metric]` for user-focused visuals and `[Selected Growth Metric]` for growth visuals. The disconnected fields do not filter other visuals by themselves.

## Placement across the four pages

To keep the report readable while implementing all 11 dropdown slicers, place shared period/state selectors across pages and add relevant detail selectors per page:

- **Executive Overview:** Year, Quarter, State, Data Section, Metric Selection, Growth Period.
- **Geographical Analysis:** Year, Quarter, State, District, Geography Level, Data Section, Metric Selection.
- **Transaction Analysis:** Year, Quarter, State, Transaction Category, Data Section, Metric Selection, Growth Period.
- **User and Merchant Analysis:** Year, Quarter, State, District, Device Brand, User Metric, Data Section, Metric Selection.

Configure slicer sync only for slicers that should carry across pages. District and Geography Level should be scoped to the source/visual context to avoid confusing similarly named source variants. The Transaction Category slicer does not filter `Fact_Top`, which has no category field.

## Requested option not supported by source

No **Top Category** slicer is created. The supplied top tables contain district rankings, and `Dim_Category` contains transaction categories but no top-category flag/rank. Reusing those categories under a “Top Category” label would claim a ranking the source does not provide. The existing Transaction Category slicer remains available.

The 11 supported slicer fields exceed the requested minimum of 10. `App Opens` and engagement remain unsupported and are not selectable metrics.
