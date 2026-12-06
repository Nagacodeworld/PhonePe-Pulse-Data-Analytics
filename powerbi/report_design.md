# PhonePe Pulse Power BI report design

**Report canvas:** 16:9 widescreen (1280 × 720 reference layout)  
**Theme:** `powerbi/phonepe_pulse_theme.json`  
**Status:** Design specification; no PBIX has been generated.

## Shared design system

- Use a white canvas, PhonePe purple (`#5F259F`) for primary actions and key series, dark plum text, and light lavender section backgrounds. Reserve green/red for favorable/unfavorable comparisons.
- Keep page title and selected reporting period in a consistent top header. Place core slicers below the header and align KPI cards on one row.
- Use concise titles, thousands separators, INR currency formatting for transaction amount, and percentage formatting for growth and share.
- Add report-page tooltip pages for transaction and geography visuals with period, state, district where applicable, transaction count/value, and source section.
- Use a reset-filters bookmark button on each page. Use dynamic titles to show selected year/quarter and state.
- Follow `powerbi/interactions_and_tooltips.md` for the tooltip-page setup, title measures, state drill-through field, and reset-bookmark configuration.
- Keep the state and district transaction facts separate in visuals. They represent the same broad transaction totals at different grains and must not be added together.

## Page 1 — Executive Overview

**Purpose:** Show overall transaction scale, change, and where activity is concentrated.

| Layout zone | Visual | Fields / measures |
|---|---|---|
| Header | Title and dynamic period subtitle | `Dim_Date[Year]`, `Dim_Date[Quarter]` |
| KPI row | Four cards | `[Total Transactions]`, `[Total Transaction Value]`, `[Average Transaction Value]`, `[YoY Growth]` |
| Main left | Quarterly transaction trend | Axis: `Dim_Date[PeriodLabel]`; Values: `[Total Transactions]`; comparison tooltip: `[Previous Year Transactions]` |
| Main right | India state filled map | Location: state-level `Dim_Geography[GeographyName]`; Color: `[Total Transaction Value]`; visual filters: `GeographyLevel = State`, `GeographySource = aggregated_transactions` |
| Bottom | Top 10 states bar chart | Axis: `Dim_Geography[State]`; value: `[Total Transactions]`; visual filter `[Top 10 State Flag] = 1` |

**Interactions:** Selecting a state filters the page. Drill through from the state chart to Page 2 using `Dim_Geography[State]`. The map and chart use state-grain transaction data only.

## Page 2 — Geographical Analysis

**Purpose:** Explore state and district performance and provide a state-to-district drill-through destination.

| Layout zone | Visual | Fields / measures |
|---|---|---|
| Header | Dynamic location title | Selected `Dim_Geography[State]` plus period |
| KPI row | State/district cards | `[Total Transactions]`, `[Total Transaction Value]` for state context; district-specific cards use `[District Transactions]`, `[District Transaction Value]` |
| Main left | India state map | State-grain location and `[Total Transaction Value]`; `GeographyLevel = State`, `GeographySource = aggregated_transactions` |
| Main right | District bubble/filled map | Location: `Dim_Geography[GeographyName]`, with selected State as geographic context; Color/Size: `[District Transactions]`; source `map_transactions`, level `District` |
| Bottom left | District transaction detail table | State, GeographyName, `[District Transactions]`, `[District Transaction Value]`; conditional formatting by count/value |
| Bottom right | Top 10 districts bar chart | `Dim_Geography[GeographyName]`; `[District Transactions]`; `[Top 10 District Flag] = 1` |

**Drill-through:** Configure this page as a drill-through target on `Dim_Geography[State]`. From the Executive Overview state chart, users arrive here with the state filter and see its district breakdown. A clear “Back” button returns to the source page. Validate district geocoding in Power BI Desktop; if labels fail to resolve, retain the map slot for state-level geography and keep the district bar/table as the reliable breakdown.

## Page 3 — Transaction Analysis

**Purpose:** Explain transaction trends, category mix, and state-level regional performance.

| Layout zone | Visual | Fields / measures |
|---|---|---|
| KPI row | Transaction cards | `[Total Transactions]`, `[Total Transaction Value]`, `[Average Transaction Value]`, `[Transaction CAGR]` |
| Main left | Transaction count and value trend | Axis: `Dim_Date[PeriodLabel]`; line/column series: `[Total Transactions]` and `[Total Transaction Value]` (separate scales or two aligned charts) |
| Main right | Transaction category ranking | `Dim_Category[TransactionCategory]`; `[Total Transactions]` and `[Total Transaction Value]`; use bar charts for readability |
| Bottom left | Category mix | Category and `[Total Transactions]`; use a bar/treemap rather than a crowded pie if labels overlap |
| Bottom right | State performance matrix | State, Year, Quarter, `[Total Transactions]`, `[Total Transaction Value]`, `[YoY Growth]`; conditional-format growth |

**Interactions:** Selecting a category cross-filters the trend and state matrix. State rows support drill-through to Page 2. “Merchant payments” can be selected as a transaction category; it does not provide merchant-level counts or performance.

## Page 4 — User and Merchant Analysis

**Purpose:** Review registered-user footprint and device-brand signals, with the available merchant-payment category clearly scoped.

| Layout zone | Visual | Fields / measures |
|---|---|---|
| KPI row | User cards | `[Registered Users]` (latest visible quarter), `[Brand User Count]`, `[Brand Share]` |
| Main left | Registered users by district | `Dim_Geography[GeographyName]`; `Fact_Users[RegisteredUsers]`; source `map_users`, level `District`; latest-quarter measure |
| Main right | Device brand distribution | `Dim_DeviceBrand[DeviceBrand]`; `[Brand User Count]` and `[Brand Share]` |
| Bottom left | Device brand trend | Period and brand with `[Brand User Count]`; allow a single brand selection for legibility |
| Bottom right | Merchant payments activity | Category filter `Merchant payments`; `[Total Transactions]` and `[Total Transaction Value]` by period/state |

**Scope note on page:** Supplied data supports registered users, device-associated user counts/shares, and the `Merchant payments` transaction category. It has no merchant entity records, app opens, or engagement field, so do not label category activity as merchant counts or imply app engagement. Use Page 2 for district transaction drill-through; user district records support registered-user reporting separately.

**Brand coverage:** `aggregated_user.csv` ends at 2022 Q1. Device-brand trend and KPI visuals must respect this coverage; later quarters are missing from the source and must not be shown as zero.

## Geographic visual setup and limits

- Mark the state field used for maps as **State or Province** in Power BI and provide an India country context. Filter state map layers to `GeographyLevel = State` and the appropriate state-grain source.
- Source state names are URL-style slugs. Verify every label resolves to the intended Indian state/territory in Power BI Desktop before publishing; do not accept ambiguous geocoding silently.
- The dataset has no coordinates. District names have suffix and spelling differences across map/top files and source-specific geography keys preserve those variants. Do not join the labels by text or claim matched district identities without an approved mapping.
- Since state and district transaction facts are separate, use the matching measures for each visual. District visuals need `Fact_TransactionGeography`; state/category visuals use `Fact_Transactions`.

## Implementation sequence

1. Import the Phase 4 model CSVs and establish the documented one-to-many relationships.
2. Add the measures from `documentation/phonepe_measures.dax`.
3. Apply `phonepe_pulse_theme.json`, then create the four pages using the layouts above.
4. Configure drill-through, tooltip pages, dynamic titles, and reset bookmarks.
5. Validate map geocoding and each visual total against the source/reconciliation reports before calling a PBIX complete.
