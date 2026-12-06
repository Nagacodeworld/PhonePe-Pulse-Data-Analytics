# Phase 4: Power BI dimensional model

## Model files

Run the model builder after the Phase 3 pipeline:

```powershell
python src/phonepe_pipeline.py
python src/build_powerbi_model.py
```

The model builder reads the Power BI-ready CSVs in `data/final/` and writes the tables below to `data/final/model/`. Load each CSV into Power BI Desktop. The script validates each populated foreign key against its dimension and writes `reports/model_relationship_validation.csv`.

## Tables and grain

| Table | Grain / contents |
|---|---|
| `Dim_Date` | One row per observed year-quarter (20 periods across the full model). `PeriodKey = Year * 10 + Quarter`; no day-level dates are invented. `Fact_UserBrands` ends at 2022 Q1 even though other facts continue through 2022 Q4. |
| `Dim_Geography` | One row per source-specific state or district label. Includes `GeographyKey`, `GeographySource`, `GeographyLevel`, `State`, and `GeographyName`. Source is part of identity because map/top district names differ. |
| `Dim_Category` | The five observed transaction categories from aggregated transaction data. |
| `Dim_DeviceBrand` | The 20 observed device brands. |
| `Fact_Transactions` | Aggregated transactions by state, year, quarter, and transaction category. |
| `Fact_TransactionGeography` | Map transactions by district, year, and quarter; category is not present in this source. |
| `Fact_Users` | Registered users by district, year, and quarter from `map_user`. |
| `Fact_UserBrands` | Device-associated user counts and reported share by state, year, quarter, and brand. These counts are distinct from registered users. |
| `Fact_Top` | Appended top transaction and top user records, identified by `TopSection`; transaction/user measures are populated only for their matching section. Top rows are not included in overall fact totals. |

`Fact_Merchants` is not created: the source contains a `Merchant payments` transaction category but no merchant entities or merchant measures. No merchant dimension is supported.

## Relationships to establish in Power BI

Create active, one-to-many, single-direction relationships from each dimension key (one side) to the matching fact foreign key (many side):

| One side | Many side | Cardinality / direction |
|---|---|---|
| `Dim_Date[PeriodKey]` | `[PeriodKey]` in each of the five fact tables | 1:*; single from dimension to fact |
| `Dim_Geography[GeographyKey]` | `[GeographyKey]` in each fact table | 1:*; single from dimension to fact |
| `Dim_Category[CategoryKey]` | `Fact_Transactions[CategoryKey]` | 1:*; single from dimension to fact |
| `Dim_DeviceBrand[BrandKey]` | `Fact_UserBrands[BrandKey]` | 1:*; single from dimension to fact |

Do not relate fact tables directly. Use `Dim_Geography[State]` for state filtering across the model. For geography visuals, include `GeographyLevel` and use `GeographyName`; district labels from different source namespaces must not be treated as matched entities. In particular, `Fact_Top` is an independent ranking view and should be excluded from overall transaction/user totals.

```mermaid
flowchart LR
    Date[Dim_Date] --> Tx[Fact_Transactions]
    Geo[Dim_Geography] --> Tx
    Cat[Dim_Category] --> Tx
    Date --> TxGeo[Fact_TransactionGeography]
    Geo --> TxGeo
    Date --> Users[Fact_Users]
    Geo --> Users
    Date --> Brands[Fact_UserBrands]
    Geo --> Brands
    Device[Dim_DeviceBrand] --> Brands
    Date --> Top[Fact_Top]
    Geo --> Top
```

## Build validation

Built 4 dimensions and 5 fact tables from the supplied source exports. The model report checked all dimension-to-fact foreign keys: zero orphan keys across the 12 relationship checks. Fact row counts are 3,594 transactions, 14,636 geographic transactions, 14,640 registered-user rows, 6,732 brand-user rows, and 11,840 top rows. The 11,840 top rows are the two 5,920-row source tables appended without matching district labels across tables.
