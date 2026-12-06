# PhonePe Pulse dataset inspection

**Inspection date:** 2026-12-04  
**Scope:** Six supplied CSV files in the project root. No source files were modified.

## Verified schemas and row counts

| File | Rows | Columns (including the unnamed first header, surfaced as `H1`) | Observed grain |
|---|---:|---|---|
| `aggregated_transaction.csv` | 3,594 | `H1`, `states`, `year`, `quarter`, `trans_type`, `trans_counts`, `amount` | state, year, quarter, transaction type |
| `aggregated_user.csv` | 6,732 | `H1`, `states`, `year`, `quarter`, `brand`, `user_counts`, `percentage` | state, year, quarter, device brand |
| `map_transaction.csv` | 14,636 | `H1`, `states`, `year`, `quarter`, `district`, `trans_counts`, `amount` | state, year, quarter, district |
| `map_user.csv` | 14,640 | `H1`, `states`, `year`, `quarter`, `district`, `registered_user_counts` | state, year, quarter, district |
| `top_transaction.csv` | 5,920 | `H1`, `states`, `year`, `quarter`, `district`, `trans_counts`, `amount` | state, year, quarter, district (ranked/top subset) |
| `top_user.csv` | 5,920 | `H1`, `states`, `year`, `quarter`, `district`, `registered_user_counts` | state, year, quarter, district (ranked/top subset) |

The CSV readers report a missing/unnamed first header. Its values are sequential row identifiers in the inspected files (for example, 0, 1, 2); it is not a documented business field and is called `H1` by the inspection reader. All six files have this field. Confirm its exact treatment from raw header bytes during pipeline implementation before dropping or renaming it.

## Coverage and available dimensions

- Every file contains years 2018–2022 and 36 distinct state/territory labels, but quarter coverage is not uniform: `aggregated_user.csv` contains only Q1 for 2022; the other five files contain Q1–Q4 in each year.
- Transaction categories exist as `trans_type` in `aggregated_transaction.csv`; observed values are `Recharge & bill payments`, `Peer-to-peer payments`, `Merchant payments`, `Financial Services`, and `Others`.
- Device brands exist as `brand` in `aggregated_user.csv` (20 distinct brands observed).
- District labels exist in the map and top files. The map files contain 723 distinct district labels; top files contain fewer, and their district labels omit the `district` suffix found in map files. These should not be joined by raw district text without a reviewed mapping.
- The supplied `top_*` files rank districts; no top-category field or category-level top dataset was found.
- Merchant payment activity is represented as a transaction type, but there is no separate merchant entity/count dataset or merchant dimension in the supplied files.
- `registered_user_counts` is available in map/top user files. `aggregated_user.user_counts` is brand-associated and should not be presumed to be total registered users.
- No app-open field, user engagement field, transaction IDs, coordinates, or explicit geography keys were observed.

## Basic quality observations

- No blank/null values were observed in the loaded columns.
- Composite keys at each observed grain were unique: state/year/quarter/transaction type for aggregated transactions; state/year/quarter/brand for aggregated users; state/year/quarter/district in each map/top file. No genuine duplicate rows were identified by those keys.
- Numeric fields parsed as numbers in this inspection and had no negative values. Transaction counts and amounts were nonnegative; user counts were positive. No transformation or missing-value imputation has been performed.
- State strings are lowercase slug-like labels (for example, `andaman-&-nicobar-islands`). District naming differs between map and top datasets, so standardization requires explicit mapping/validation.

## Reconciliation checks

- `aggregated_transaction` and `map_transaction` have equal source sums: `trans_counts` = 71,723,727,320 and `amount` = 121,405,928,105,736 (the latter displayed rounded to whole currency units here). This is a useful aggregate reconciliation, not proof that every state/period/district maps one-to-one.
- `top_transaction` is a subset view and does not equal the full map totals: its observed sums are 57,262,100,761 transactions and 93,250,868,613,968 amount.
- User tables have different grains/semantics and were not summed together as one user total.

## Field availability decisions for later phases

| Requested concept | Evidence-based status |
|---|---|
| Transactions and transaction value | Supported by `trans_counts` and `amount` in transaction files |
| Transaction category | Supported by `trans_type` in aggregated transactions |
| State, year, quarter | Supported across all six files |
| District | Supported in map/top files, with naming differences to resolve |
| Top category | Not available in supplied files |
| Device brand | Supported in aggregated users |
| Registered users | Supported in map/top user files |
| Merchants as entities/counts | Not available; only the `Merchant payments` transaction category exists |
| App opens / engagement | Not available |

## Quarter coverage correction

An initial summary generalized quarter coverage across all files. Row-level profiling shows `aggregated_user.csv` has 396 rows in each quarter for 2018–2021 and only 396 rows for 2022 Q1 (no 2022 Q2–Q4). All other supplied files include all four quarters through 2022. Brand-user and brand-share analysis must therefore stop at 2022 Q1; do not interpret missing later periods as zero.

