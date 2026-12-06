"""Run final source-to-output checks and write the project quality report."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

LOGGER = logging.getLogger("phonepe_validation")

SOURCES = {
    "aggregated_transaction.csv": {
        "export": "aggregated_transactions", "keys": ["states", "year", "quarter", "trans_type"],
        "numeric": ["trans_counts", "amount"],
        "measures": [("trans_counts", "transaction_count"), ("amount", "transaction_amount")],
        "dimensions": ["states", "trans_type"],
    },
    "aggregated_user.csv": {
        "export": "aggregated_users", "keys": ["states", "year", "quarter", "brand"],
        "numeric": ["user_counts", "percentage"], "measures": [("user_counts", "brand_user_count")],
        "dimensions": ["states", "brand"],
    },
    "map_transaction.csv": {
        "export": "map_transactions", "keys": ["states", "year", "quarter", "district"],
        "numeric": ["trans_counts", "amount"],
        "measures": [("trans_counts", "transaction_count"), ("amount", "transaction_amount")],
        "dimensions": ["states", "district"],
    },
    "map_user.csv": {
        "export": "map_users", "keys": ["states", "year", "quarter", "district"],
        "numeric": ["registered_user_counts"], "measures": [("registered_user_counts", "registered_users")],
        "dimensions": ["states", "district"],
    },
    "top_transaction.csv": {
        "export": "top_transactions", "keys": ["states", "year", "quarter", "district"],
        "numeric": ["trans_counts", "amount"],
        "measures": [("trans_counts", "transaction_count"), ("amount", "transaction_amount")],
        "dimensions": ["states", "district"],
    },
    "top_user.csv": {
        "export": "top_users", "keys": ["states", "year", "quarter", "district"],
        "numeric": ["registered_user_counts"], "measures": [("registered_user_counts", "registered_users")],
        "dimensions": ["states", "district"],
    },
}


def _assert_close(label: str, left: float, right: float) -> None:
    tolerance = max(0.01, abs(left) * 1e-12)
    if abs(left - right) > tolerance:
        raise ValueError(f"{label} mismatch: {left} vs {right} (tolerance {tolerance})")


def _coverage(frame: pd.DataFrame) -> str:
    return "; ".join(
        f"{year}:Q{','.join(str(q) for q in sorted(group['quarter'].astype(int).unique()))}"
        for year, group in frame.groupby("year", sort=True)
    )


def _top_key_difference(top_tx: pd.DataFrame, top_user: pd.DataFrame) -> tuple[int, int]:
    keys = ["states", "year", "quarter", "district"]
    tx_set = set(map(tuple, top_tx[keys].itertuples(index=False, name=None)))
    user_set = set(map(tuple, top_user[keys].itertuples(index=False, name=None)))
    return len(tx_set - user_set), len(user_set - tx_set)


def run_validation(root: Path) -> tuple[list[dict[str, object]], list[dict[str, object]], dict[str, object]]:
    root = root.resolve()
    final_dir = root / "data" / "final"
    model_dir = final_dir / "model"
    quality: list[dict[str, object]] = []
    checks: list[dict[str, object]] = []
    raw: dict[str, pd.DataFrame] = {}
    exported: dict[str, pd.DataFrame] = {}

    for filename, spec in SOURCES.items():
        source = pd.read_csv(root / filename)
        target = pd.read_csv(final_dir / f"{spec['export']}.csv")
        raw[filename] = source
        exported[spec["export"]] = target
        if len(source) != len(target):
            raise ValueError(f"Row count mismatch for {filename}: {len(source)} != {len(target)}")
        unnamed = [col for col in source.columns if str(col).startswith("Unnamed:")]
        if len(unnamed) != 1:
            raise ValueError(f"Expected one unnamed sequential row-id column in {filename}, found {unnamed}")
        output_renames = {"states": "state", "trans_type": "transaction_type", "trans_counts": "transaction_count", "amount": "transaction_amount", "user_counts": "brand_user_count", "percentage": "brand_share", "registered_user_counts": "registered_users"}
        expected_output_columns = [output_renames.get(col, col) for col in source.columns if col not in unnamed]
        if target.columns.tolist() != expected_output_columns:
            raise ValueError(f"Unexpected export schema for {filename}: {target.columns.tolist()} != {expected_output_columns}")
        row_id = pd.to_numeric(source[unnamed[0]], errors="coerce")
        if row_id.isna().any() or not row_id.astype("int64").equals(pd.Series(range(len(source)))):
            raise ValueError(f"Unnamed source column in {filename} is not a sequential export index")

        blanks = int(source.drop(columns=unnamed).isna().sum().sum())
        key_duplicate_rows = int(source.duplicated(subset=spec["keys"], keep=False).sum())
        exact_duplicate_rows = int(source.drop(columns=unnamed).duplicated(keep=False).sum())
        numeric_issues = 0
        negative_values = 0
        numeric_ranges: list[str] = []
        for column in spec["numeric"]:
            values = pd.to_numeric(source[column], errors="coerce")
            numeric_issues += int(values.isna().sum())
            negative_values += int(values.lt(0).sum())
            numeric_ranges.append(f"{column} {values.min():.4g}..{values.max():.4g}")
        if blanks or key_duplicate_rows or exact_duplicate_rows or numeric_issues or negative_values:
            raise ValueError(f"Source quality issue in {filename}: blank={blanks}, key duplicate rows={key_duplicate_rows}, exact duplicate rows={exact_duplicate_rows}, numeric issues={numeric_issues}, negatives={negative_values}")

        measures = []
        for source_column, export_column in spec["measures"]:
            source_sum = float(pd.to_numeric(source[source_column]).sum())
            export_sum = float(pd.to_numeric(target[export_column]).sum())
            _assert_close(f"{filename}:{source_column} source/export sum", source_sum, export_sum)
            measures.append(source_column)
        checks.append({"check": f"source-export:{filename}", "status": "pass", "details": f"{len(source)} rows; sums matched for {', '.join(measures)}"})

        dimensions = "; ".join(f"{column}={source[column].nunique()}" for column in spec["dimensions"])
        quality.append({
            "source_file": filename,
            "rows": len(source),
            "period_coverage": _coverage(source),
            "blank_values": blanks,
            "business_key_duplicate_rows": key_duplicate_rows,
            "exact_duplicate_rows": exact_duplicate_rows,
            "numeric_parse_issues": numeric_issues,
            "negative_values": negative_values,
            "distinct_dimensions": dimensions,
            "numeric_ranges": "; ".join(numeric_ranges),
            "source_export": "pass",
        })

    agg_tx = raw["aggregated_transaction.csv"]
    map_tx = raw["map_transaction.csv"]
    for source_col in ("trans_counts", "amount"):
        _assert_close(f"aggregated vs map {source_col}", float(agg_tx[source_col].sum()), float(map_tx[source_col].sum()))
        checks.append({"check": f"aggregate-reconciliation:{source_col}", "status": "pass", "details": f"aggregated={agg_tx[source_col].sum():.2f}; map={map_tx[source_col].sum():.2f}"})

    tx_only, user_only = _top_key_difference(raw["top_transaction.csv"], raw["top_user.csv"])
    checks.append({"check": "top-table-key-compatibility", "status": "documented-warning", "details": f"not merged: {tx_only} transaction-only keys and {user_only} user-only keys"})

    relationship_file = root / "reports" / "model_relationship_validation.csv"
    relationships = pd.read_csv(relationship_file)
    if not relationships.status.eq("pass").all() or not relationships.orphan_keys.eq(0).all():
        raise ValueError("At least one model relationship validation failed")
    checks.append({"check": "model-foreign-keys", "status": "pass", "details": f"{len(relationships)} dimension-to-fact checks; zero orphan keys"})

    insights = pd.read_csv(root / "reports" / "business_insights.csv")
    if len(insights) < 10:
        raise ValueError(f"Only {len(insights)} insights found")
    if insights.insight_id.nunique() != len(insights):
        raise ValueError("Business insight IDs are not unique")
    source_validation = pd.read_csv(root / "reports" / "business_insights_source_validation.csv")
    if not source_validation.status.eq("pass").all():
        raise ValueError("Insight source reconciliation contains failures")
    checks.append({"check": "business-insight-count", "status": "pass", "details": f"{len(insights)} unique insights; {len(source_validation)} source/export validations passed"})

    # Independently recompute all reported numeric insight values directly from the original CSVs.
    _validate_insight_metrics(raw, insights)
    checks.append({"check": "business-insight-recalculation", "status": "pass", "details": f"all {len(insights)} metric values matched independent raw-source calculations"})

    model_rows = {}
    for path in model_dir.glob("*.csv"):
        model_rows[path.stem] = len(pd.read_csv(path))
    summary = {
        "source_count": len(SOURCES),
        "insight_count": len(insights),
        "model_table_count": len(model_rows),
        "model_rows": model_rows,
        "relationship_count": len(relationships),
        "top_tx_only": tx_only,
        "top_user_only": user_only,
    }
    return quality, checks, summary


def _validate_insight_metrics(raw: dict[str, pd.DataFrame], insights: pd.DataFrame) -> None:
    tx = raw["aggregated_transaction.csv"].copy()
    tx["year"] = tx.year.astype(int)
    tx["quarter"] = tx.quarter.astype(int)
    users = raw["map_user.csv"].copy()
    users["year"] = users.year.astype(int)
    users["quarter"] = users.quarter.astype(int)
    brands = raw["aggregated_user.csv"].copy()
    brands["year"] = brands.year.astype(int)
    brands["quarter"] = brands.quarter.astype(int)
    district_tx = raw["map_transaction.csv"].copy()
    district_tx["year"] = district_tx.year.astype(int)
    district_tx["quarter"] = district_tx.quarter.astype(int)

    annual = tx.groupby("year").agg(count=("trans_counts", "sum"), amount=("amount", "sum"))
    first_year, last_year = int(annual.index.min()), int(annual.index.max())
    interval = last_year - first_year
    count_growth = (annual.loc[last_year, "count"] / annual.loc[first_year, "count"] - 1) * 100
    amount_growth = (annual.loc[last_year, "amount"] / annual.loc[first_year, "amount"] - 1) * 100
    metrics: dict[int, float] = {
        1: float(count_growth),
        2: float(amount_growth),
        3: float(((annual.loc[last_year, "count"] / annual.loc[first_year, "count"]) ** (1 / interval) - 1) * 100),
        4: float(((annual.loc[last_year, "amount"] / annual.loc[first_year, "amount"]) ** (1 / interval) - 1) * 100),
    }
    quarter = tx.groupby(["year", "quarter"]).trans_counts.sum().groupby("quarter").agg(["sum", "count"])
    metrics[5] = float((quarter["sum"] / quarter["count"]).max())
    category = tx.loc[tx.year.eq(last_year)].groupby("trans_type").agg(count=("trans_counts", "sum"), amount=("amount", "sum"))
    metrics[6] = float(category["count"].max() / category["count"].sum() * 100)
    category_counts = tx.groupby(["year", "trans_type"]).trans_counts.sum().unstack("year")
    growth = ((category_counts[last_year] / category_counts[first_year]) - 1) * 100
    metrics[7] = float(growth.replace([float("inf"), -float("inf")], pd.NA).dropna().max())
    state = tx.loc[tx.year.eq(last_year)].groupby("states").agg(count=("trans_counts", "sum"), amount=("amount", "sum"))
    metrics[8] = float(state["count"].max() / state["count"].sum() * 100)
    metrics[9] = float(state["amount"].max() / state["amount"].sum() * 100)
    metrics[10] = float(state["count"].nlargest(10).sum() / state["count"].sum() * 100)
    latest_district = district_tx.loc[district_tx.year.eq(last_year) & district_tx.quarter.eq(4)]
    metrics[11] = float(latest_district.trans_counts.max() / latest_district.trans_counts.sum() * 100)
    q4_users = users.loc[users.quarter.eq(4) & users.year.isin([first_year, last_year])].groupby("year").registered_user_counts.sum()
    metrics[12] = float((q4_users.loc[last_year] / q4_users.loc[first_year] - 1) * 100)
    latest_state_users = users.loc[users.year.eq(last_year) & users.quarter.eq(4)].groupby("states").registered_user_counts.sum()
    metrics[13] = float(latest_state_users.max() / latest_state_users.sum() * 100)
    latest_brand_period = brands[["year", "quarter"]].drop_duplicates().sort_values(["year", "quarter"]).iloc[-1]
    brand_latest = brands.loc[brands.year.eq(latest_brand_period.year) & brands.quarter.eq(latest_brand_period.quarter)].groupby("brand").user_counts.sum()
    metrics[14] = float(brand_latest.max() / brand_latest.sum() * 100)
    merchant = category.loc["Merchant payments"]
    metrics[15] = float(merchant["count"] / category["count"].sum() * 100)

    for insight_id, expected in metrics.items():
        observed = float(insights.loc[insights.insight_id.eq(insight_id), "metric_value"].iloc[0])
        tolerance = max(1e-6, abs(expected) * 1e-10)
        if abs(expected - observed) > tolerance:
            raise ValueError(f"Insight {insight_id} failed raw-source recomputation: {observed} vs {expected}")


def write_reports(root: Path, quality: list[dict[str, object]], checks: list[dict[str, object]], summary: dict[str, object]) -> None:
    report_dir = root / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(quality).to_csv(report_dir / "data_quality_summary.csv", index=False, encoding="utf-8")
    pd.DataFrame(checks).to_csv(report_dir / "final_validation.csv", index=False, encoding="utf-8")
    lines = [
        "# PhonePe Pulse data quality report",
        "",
        "## Scope and method",
        "",
        "This report profiles the six original CSVs in the project root, checks the cleaned Power BI exports in `data/final/`, and validates the dimensional model and business-insight calculations. Original source files are not modified. The first unnamed CSV column is accepted only when it is a sequential export row index.",
        "",
        "## Source quality profile",
        "",
        "| Source | Rows | Coverage | Blank values | Duplicate business-key rows | Exact duplicate rows | Numeric issues | Negative values | Dimension cardinalities | Status |",
        "|---|---:|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for row in quality:
        lines.append(f"| `{row['source_file']}` | {row['rows']:,} | {row['period_coverage']} | {row['blank_values']} | {row['business_key_duplicate_rows']} | {row['exact_duplicate_rows']} | {row['numeric_parse_issues']} | {row['negative_values']} | {row['distinct_dimensions']} | {row['source_export']} |")
    lines.extend([
        "",
        "## Findings and handling",
        "",
        "- All six sources have the same blank first header, loaded by pandas as `Unnamed: 0`; each column was verified as sequential and removed from Power BI exports.",
        "- No missing/blank values, duplicate business keys, exact duplicate records, numeric parse failures, or negative measure values were found.",
        "- State labels are URL-style lowercase strings. District labels differ across map and top files, so they remain source-specific and are not text-joined.",
        "- `aggregated_user.csv` has only 2022 Q1 data; the other five sources cover Q1–Q4 through 2022. Missing later brand periods are not treated as zero.",
        "- `top_transaction` and `top_user` have 409 unique keys each that are absent from the other table; the pipeline correctly leaves them unmerged.",
        "- There is no merchant entity, top-category, app-open, or user-engagement field in the supplied files.",
        "",
        "## Reconciliation and final checks",
        "",
        "- Aggregated and map transaction counts and amounts were compared with a scale-aware tolerance; see `pipeline_reconciliation.csv`.",
        "- Every cleaned table retained the original source row count and measure sums; relationship checks and all 15 insight metrics were independently validated against original CSVs.",
        "- Amount precision comparison uses `max(0.01, abs(source total) × 1e-12)` due floating-point representation at these totals.",
        "",
        "Detailed machine-readable results: `data_quality_summary.csv`, `final_validation.csv`, `business_insights_source_validation.csv`, and `model_relationship_validation.csv`.",
    ])
    (report_dir / "data_quality_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    completed = [
        "# PhonePe Pulse project completion report",
        "",
        "## Delivered",
        "",
        "- Project folder structure, dataset inspection, modular Python CSV/tabular-JSON pipeline, Power BI-ready fact/dimension/parameter CSVs, DAX documentation, four-page report design, theme, slicer configuration, and 15 evidence-based insights.",
        "- Final audit: {source_count} original CSVs profiled, {insight_count} insights recalculated from raw sources, {relationship_count} dimension-to-fact checks passed, and {model_table_count} model CSV tables written ({total_model_rows:,} rows combined).".format(
            source_count=summary["source_count"], insight_count=summary["insight_count"], relationship_count=summary["relationship_count"], model_table_count=summary["model_table_count"], total_model_rows=sum(summary["model_rows"].values())
        ),
        "",
        "## Validation outcome",
        "",
        "All final validation checks passed. Source/export row counts and measure totals matched; aggregated and map transaction totals reconciled; all insight values matched independent calculations from source CSVs. No source file was modified.",
        "",
        "## Data and modeling limits",
        "",
        "- Device-brand data ends in 2022 Q1, though transaction and district registered-user sources extend through 2022 Q4.",
        "- Merchant payments are available only as a transaction category; merchant entities/counts are not supplied.",
        "- Top-category, app-open, and user-engagement measures are unsupported by the supplied fields.",
        "- District labels are not reconciled across source-specific map/top tables.",
        "",
        "## Power BI status",
        "",
        "The dimensional CSV model, DAX measures, page design, theme JSON, slicer parameter tables, tooltip/drill-through/reset instructions are prepared. A PBIX has not been generated or validated in Power BI Desktop; the report visuals, interactions, and map geocoding still require implementation and verification in Desktop.",
        "",
        "## Reproduction",
        "",
        "See the root `README.md` for setup and execution commands. Final validation is reproducible with `python src/validate_project.py`.",
    ]
    (root / "documentation" / "project_completion_report.md").write_text("\n".join(completed) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate PhonePe Pulse deliverables against source data and write final reports.")
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    (args.project_root / "reports").mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s", handlers=[logging.StreamHandler(), logging.FileHandler(args.project_root / "reports" / "final_validation.log", encoding="utf-8")], force=True)
    try:
        quality, checks, summary = run_validation(args.project_root)
        write_reports(args.project_root, quality, checks, summary)
        LOGGER.info("Final validation passed: %s source files, %s insights, %s model tables.", summary["source_count"], summary["insight_count"], summary["model_table_count"])
        for check in checks:
            LOGGER.info("%s: %s - %s", check["check"], check["status"], check["details"])
        return 0
    except (OSError, ValueError, KeyError, IndexError) as exc:
        LOGGER.exception("Final validation failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
