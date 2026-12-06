"""Build dimensional CSV tables from the cleaned PhonePe Pulse exports."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

LOGGER = logging.getLogger("phonepe_model")


def _read(folder: Path, name: str) -> pd.DataFrame:
    path = folder / f"{name}.csv"
    if not path.is_file():
        raise FileNotFoundError(f"Required pipeline output is missing: {path}")
    return pd.read_csv(path)


def _period_key(frame: pd.DataFrame) -> pd.Series:
    return frame["year"].astype("int64") * 10 + frame["quarter"].astype("int64")


def _geo_record(source: str, level: str, state: str, name: str) -> tuple[str, str, str, str]:
    # Source namespace is intentional: district labels vary between map and top files.
    return (source, level, state, name)


def _build_geo_dimension(sources: dict[str, tuple[pd.DataFrame, str, str]]) -> tuple[pd.DataFrame, dict[tuple[str, str, str, str], int]]:
    records: set[tuple[str, str, str, str]] = set()
    for source, (frame, level, name_column) in sources.items():
        for state, name in frame[["state", name_column]].drop_duplicates().itertuples(index=False, name=None):
            records.add(_geo_record(source, level, state, name))
    ordered = sorted(records)
    key_map = {record: idx for idx, record in enumerate(ordered, start=1)}
    dimension = pd.DataFrame([
        {
            "GeographyKey": key_map[record],
            "GeographySource": record[0],
            "GeographyLevel": record[1],
            "State": record[2],
            "GeographyName": record[3],
        }
        for record in ordered
    ])
    return dimension, key_map


def _attach_geo(frame: pd.DataFrame, source: str, level: str, name_column: str, key_map: dict) -> pd.Series:
    return pd.Series([
        key_map[_geo_record(source, level, state, name)]
        for state, name in frame[["state", name_column]].itertuples(index=False, name=None)
    ], index=frame.index, dtype="int64")


def _validate_foreign_keys(facts: dict[str, pd.DataFrame], dimensions: dict[str, pd.DataFrame]) -> list[dict[str, object]]:
    relations = {
        "PeriodKey": ("Dim_Date", "PeriodKey"),
        "GeographyKey": ("Dim_Geography", "GeographyKey"),
        "CategoryKey": ("Dim_Category", "CategoryKey"),
        "BrandKey": ("Dim_DeviceBrand", "BrandKey"),
    }
    results = []
    for fact_name, frame in facts.items():
        for fk, (dim_name, pk) in relations.items():
            if fk not in frame.columns:
                continue
            observed = set(frame[fk].dropna().astype(int))
            allowed = set(dimensions[dim_name][pk].astype(int))
            invalid = observed - allowed
            if invalid:
                raise ValueError(f"{fact_name}.{fk} has keys absent from {dim_name}.{pk}: {sorted(invalid)[:5]}")
            results.append({"fact": fact_name, "dimension": dim_name, "foreign_key": fk, "dimension_key": pk, "rows_checked": len(frame), "orphan_keys": len(invalid), "status": "pass"})
    return results


def build_model(project_root: Path) -> dict[str, pd.DataFrame]:
    root = project_root.resolve()
    source_dir = root / "data" / "final"
    model_dir = source_dir / "model"
    report_dir = root / "reports"
    model_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s", handlers=[logging.StreamHandler(), logging.FileHandler(report_dir / "model_build.log", encoding="utf-8")], force=True)

    agg_tx = _read(source_dir, "aggregated_transactions")
    map_tx = _read(source_dir, "map_transactions")
    agg_users = _read(source_dir, "aggregated_users")
    map_users = _read(source_dir, "map_users")
    top_tx = _read(source_dir, "top_transactions")
    top_users = _read(source_dir, "top_users")

    geo_sources = {
        "aggregated_transactions": (agg_tx, "State", "state"),
        "map_transactions": (map_tx, "District", "district"),
        "aggregated_users": (agg_users, "State", "state"),
        "map_users": (map_users, "District", "district"),
        "top_transactions": (top_tx, "District", "district"),
        "top_users": (top_users, "District", "district"),
    }
    dim_geo, geo_keys = _build_geo_dimension(geo_sources)

    period_frames = [agg_tx, map_tx, agg_users, map_users, top_tx, top_users]
    periods = sorted({(int(year), int(quarter)) for frame in period_frames for year, quarter in frame[["year", "quarter"]].drop_duplicates().itertuples(index=False, name=None)})
    dim_date = pd.DataFrame([{"PeriodKey": year * 10 + quarter, "Year": year, "Quarter": quarter, "PeriodLabel": f"{year} Q{quarter}"} for year, quarter in periods])

    categories = sorted(agg_tx["transaction_type"].dropna().unique().tolist())
    dim_category = pd.DataFrame([{"CategoryKey": idx, "TransactionCategory": category} for idx, category in enumerate(categories, start=1)])
    category_keys = dict(zip(dim_category["TransactionCategory"], dim_category["CategoryKey"]))
    brands = sorted(agg_users["brand"].dropna().unique().tolist())
    dim_brand = pd.DataFrame([{"BrandKey": idx, "DeviceBrand": brand} for idx, brand in enumerate(brands, start=1)])
    brand_keys = dict(zip(dim_brand["DeviceBrand"], dim_brand["BrandKey"]))

    def base_fact(frame: pd.DataFrame, source: str, level: str, name_column: str) -> pd.DataFrame:
        return pd.DataFrame({
            "PeriodKey": _period_key(frame),
            "GeographyKey": _attach_geo(frame, source, level, name_column, geo_keys),
        }, index=frame.index)

    fact_transactions = base_fact(agg_tx, "aggregated_transactions", "State", "state")
    fact_transactions["CategoryKey"] = agg_tx["transaction_type"].map(category_keys).astype("int64")
    fact_transactions["TransactionCount"] = agg_tx["transaction_count"].astype("int64")
    fact_transactions["TransactionAmount"] = agg_tx["transaction_amount"]

    fact_tx_geo = base_fact(map_tx, "map_transactions", "District", "district")
    fact_tx_geo["TransactionCount"] = map_tx["transaction_count"].astype("int64")
    fact_tx_geo["TransactionAmount"] = map_tx["transaction_amount"]

    fact_users = base_fact(map_users, "map_users", "District", "district")
    fact_users["RegisteredUsers"] = map_users["registered_users"].astype("int64")

    fact_user_brands = base_fact(agg_users, "aggregated_users", "State", "state")
    fact_user_brands["BrandKey"] = agg_users["brand"].map(brand_keys).astype("int64")
    fact_user_brands["BrandUserCount"] = agg_users["brand_user_count"].astype("int64")
    fact_user_brands["BrandShare"] = agg_users["brand_share"]

    top_tx_fact = base_fact(top_tx, "top_transactions", "District", "district")
    top_tx_fact["TopSection"] = "Transaction"
    top_tx_fact["TransactionCount"] = top_tx["transaction_count"].astype("int64")
    top_tx_fact["TransactionAmount"] = top_tx["transaction_amount"]
    top_tx_fact["RegisteredUsers"] = pd.NA
    top_user_fact = base_fact(top_users, "top_users", "District", "district")
    top_user_fact["TopSection"] = "User"
    top_user_fact["TransactionCount"] = pd.NA
    top_user_fact["TransactionAmount"] = pd.NA
    top_user_fact["RegisteredUsers"] = top_users["registered_users"].astype("int64")
    fact_top = pd.concat([top_tx_fact, top_user_fact], ignore_index=True)
    for col in ("TransactionCount", "RegisteredUsers"):
        fact_top[col] = fact_top[col].astype("Int64")
    fact_top["TransactionAmount"] = fact_top["TransactionAmount"].astype("Float64")

    dimensions = {
        "Dim_Date": dim_date,
        "Dim_Geography": dim_geo,
        "Dim_Category": dim_category,
        "Dim_DeviceBrand": dim_brand,
    }
    facts = {
        "Fact_Transactions": fact_transactions,
        "Fact_TransactionGeography": fact_tx_geo,
        "Fact_Users": fact_users,
        "Fact_UserBrands": fact_user_brands,
        "Fact_Top": fact_top,
    }
    parameters = {
        "Param_DataSection": pd.DataFrame({
            "DataSectionKey": range(1, 7),
            "DataSection": ["State Transactions", "District Transactions", "Registered Users", "Device Brands", "Top Records", "Merchant Payments"],
        }),
        "Param_MetricSelection": pd.DataFrame({
            "MetricKey": range(1, 7),
            "Metric": ["Transactions", "Transaction Value", "Average Transaction Value", "Registered Users", "Brand User Count", "Brand Share"],
        }),
        "Param_UserMetric": pd.DataFrame({
            "UserMetricKey": range(1, 4),
            "UserMetric": ["Registered Users", "Brand User Count", "Brand Share"],
        }),
        "Param_GrowthPeriod": pd.DataFrame({
            "GrowthPeriodKey": range(1, 3),
            "GrowthPeriod": ["YoY", "CAGR"],
        }),
    }
    for name, frame in {**dimensions, **facts}.items():
        frame.to_csv(model_dir / f"{name}.csv", index=False, encoding="utf-8")
        LOGGER.info("Wrote %s (%s rows)", name, len(frame))
    for name, frame in parameters.items():
        frame.to_csv(model_dir / f"{name}.csv", index=False, encoding="utf-8")
        LOGGER.info("Wrote disconnected selector %s (%s options)", name, len(frame))

    checks = _validate_foreign_keys(facts, dimensions)
    pd.DataFrame(checks).to_csv(report_dir / "model_relationship_validation.csv", index=False, encoding="utf-8")
    LOGGER.info("Model dimensions/facts built; all foreign key checks passed.")
    return {**dimensions, **facts}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Power BI star-schema CSV tables from data/final.")
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        build_model(args.project_root)
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        LOGGER.exception("Power BI model build failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
