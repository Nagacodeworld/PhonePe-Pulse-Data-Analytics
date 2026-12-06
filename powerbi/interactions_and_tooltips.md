# Power BI interactions, tooltips, dynamic titles, and reset filters

This configuration supplements the four-page layout in `report_design.md`. It is intended for implementation in Power BI Desktop after loading `data/final/model/` and creating the model relationships. No PBIX is included.

## Theme

Import `phonepe_pulse_theme.json` from **View → Themes → Browse for themes**. It defines a white canvas, purple primary series, plum text, accessible contrasting series colors, and Segoe UI text classes. Use purple for the selected/highlighted series and reserve green/red for favorable/unfavorable growth. Do not rely on color alone to communicate positive versus negative change; show the value and sign as labels/tooltips too.

## Dynamic chart titles

Create the title measures in `documentation/phonepe_measures.dax`. For each visual, open **Format visual → General → Title → fx**, select **Format style = Field value**, then select the corresponding title measure:

| Page / visual | Title measure |
|---|---|
| Executive Overview page title or main trend | `[Executive Overview Title]` |
| Geographical Analysis page/map | `[Geographical Analysis Title]` |
| District performance bar/map | `[District Analysis Title]` |
| Transaction category visual | `[Transaction Analysis Title]` |
| User and Merchant Analysis page title | `[User and Merchant Analysis Title]` |
| Reusable metric-driven visual | `[Selected Metric Chart Title]` |

The title measures display selected year, quarter, state, category, section, metric, or user metric where those filters apply; otherwise they show a clear all-selection label.

## Report-page tooltips

Create these report pages, set **Page information → Allow use as tooltip = On**, and set **Canvas settings → Page size = Tooltip**. Add the page to each matching visual under **Format visual → General → Tooltips → Type = Report page**.

| Tooltip page | Suggested contents | Attach to |
|---|---|---|
| `Tooltip - Transactions` | Period label, state, transaction category, `[Total Transactions]`, `[Total Transaction Value]`, `[Average Transaction Value]`, `[YoY Growth]` | Executive and transaction trend/category visuals |
| `Tooltip - Geography` | Period label, state, geography level/name, `[District Transactions]`, `[District Transaction Value]` | State/district maps, bars, and geography table |
| `Tooltip - Users` | Period label, state, district where applicable, device brand, `[Registered Users]`, `[Brand User Count]`, `[Brand Share]` | Registered-user and device-brand visuals |

Do not place registered users in transaction tooltips or category fields in district transaction tooltips; those source grains do not contain those attributes.

## State drill-through

1. On **Geographical Analysis**, add `Dim_Geography[State]` to the **Drill-through** field well. Keep **Keep all filters = On** so period/category context follows the user.
2. Add the state map, state-focused KPIs, district map, district table, and `[Top 10 District Flag]` bar as specified in `report_design.md`. Ensure the district visuals use `Fact_TransactionGeography` measures and `GeographyLevel = District`, `GeographySource = map_transactions`.
3. Add a **Back** button with Action = Back on the destination page.
4. On the Executive Overview and Transaction Analysis state visuals, users can right-click a state and choose **Drill through → Geographical Analysis**. Test the state and quarter context after navigation.

District labels from map/top sources are not cross-mapped. Keep drill-through keyed by state; do not use a top-table district label as a map district identity.

## Reset filters

Create one reset bookmark per report page after setting that page's intended default slicer state (recommended: all years/quarters/states/categories, no district, default Data Section = State Transactions, Metric = Transactions, User Metric = Registered Users, Growth Period = YoY).

For each page:

1. Clear selections in the Selection pane only if needed; establish the intended defaults in all relevant slicers.
2. Add a bookmark named `Reset - Executive`, `Reset - Geography`, `Reset - Transactions`, or `Reset - Users`.
3. In bookmark options, keep **Data = On**, **Display = On**, and **Current page = On**. Choose **Selected visuals** and select that page's slicers if the bookmark must leave other visual states untouched; otherwise capture all page visuals.
4. Add a button labelled **Reset filters**, set Action = Bookmark, and assign the page's reset bookmark.
5. After changing slicer defaults or layout, update the bookmark and verify that the button resets each dropdown and disconnected parameter selector.

Keep each reset bookmark scoped to its page. Sync only Year/Quarter/State slicers where cross-page continuity is intended; do not sync a district or disconnected metric choice globally without a clear user need.

## Validation before release

- Confirm the theme loads in Power BI Desktop and the text classes render with readable contrast.
- Verify each dynamic title changes with its relevant slicers and does not show ambiguous blanks.
- Confirm report tooltip pages appear on hover and show the right fact-specific measures.
- Drill through for multiple states and confirm district context, then use Back.
- Exercise each reset button with standard and disconnected slicers changed.
- Confirm district maps geocode in India context; if locations are ambiguous, use the district table/bar without presenting incorrect map placements.
