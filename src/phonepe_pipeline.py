"""Schema-aware ingestion and export for the supplied PhonePe Pulse CSVs."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd

LOGGER = logging.getLogger("phonepe_pipeline")


@dataclass(frozen=True)
class DatasetSpec:
    filename: str
    output_name: str
    columns: tuple[str, ...]
    key: tuple[str, ...]
    numeric: tuple[str, ...]
    integers: tuple[str, ...]


SPECS = (
    DatasetSpec("aggregated_transaction.csv", "aggregated_transactions", ("states", "year", "quarter", "trans_type", "trans_counts", "amount"), ("states", "year", "quarter", "trans_type"), ("year", "quarter", "trans_counts", "amount"), ("year", "quarter", "trans_counts")),
    DatasetSpec("aggregated_user.csv", "aggregated_users", ("states", "year", "quarter", "brand", "user_counts", "percentage"), ("states", "year", "quarter", "brand"), ("year", "quarter", "user_counts", "percentage"), ("year", "quarter", "user_counts")),
    DatasetSpec("map_transaction.csv", "map_transactions", ("states", "year", "quarter", "district", "trans_counts", "amount"), ("states", "year", "quarter", "district"), ("year", "quarter", "trans_counts", "amount"), ("year", "quarter", "trans_counts")),
    DatasetSpec("map_user.csv", "map_users", ("states", "year", "quarter", "district", "registered_user_counts"), ("states", "year", "quarter", "district"), ("year", "quarter", "registered_user_counts"), ("year", "quarter", "registered_user_counts")),
    DatasetSpec("top_transaction.csv", "top_transactions", ("states", "year", "quarter", "district", "trans_counts", "amount"), ("states", "year", "quarter", "district"), ("year", "quarter", "trans_counts", "amount"), ("year", "quarter", "trans_counts")),
    DatasetSpec("top_user.csv", "top_users", ("states", "year", "quarter", "district", "registered_user_counts"), ("states", "year", "quarter", "district"), ("year", "quarter", "registered_user_counts"), ("year", "quarter", "registered_user_counts")),
)

COLUMN_RENAMES = {
    "states": "state",
    "trans_type": "transaction_type",
    "trans_counts": "transaction_count",
    "amount": "transaction_amount",
    "user_counts": "brand_user_count",
    "percentage": "brand_share",
    "registered_user_counts": "registered_users",
}


class PipelineError(RuntimeError):
    """Raised when source data does not meet the inspected schema/quality contract."""


def configure_logging(log_file: Path) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(log_file, encoding="utf-8")],
        force=True,
    )


def read_tabular(path: Path) -> pd.DataFrame:
    """Read CSV or tabular JSON. Nested JSON records are flattened; unsupported JSON fails loudly."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, encoding="utf-8-sig", dtype_backend="numpy_nullable")
    if suffix != ".json":
        raise PipelineError(f"Unsupported input extension for {path.name}; expected CSV or JSON.")
    try:
        with path.open("r", encoding="utf-8-sig") as stream:
            payload = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise PipelineError(f"Could not read JSON {path}: {exc}") from exc
    if isinstance(payload, list) and all(isinstance(item, dict) for item in payload):
        return pd.json_normalize(payload, sep="_")
    if isinstance(payload, dict) and payload and all(isinstance(item, dict) for item in payload.values()):
        return pd.json_normalize(payload, sep="_")
    raise PipelineError(
        f"JSON {path.name} is not a list/object of records. No PhonePe JSON schema was inferred; "
        "inspect it and define an explicit adapter before using it."
    )


def _drop_verified_export_index(frame: pd.DataFrame, source_name: str) -> pd.DataFrame:
    unnamed = [column for column in frame.columns if str(column).lower().startswith("unnamed:")]
    if not unnamed:
        return frame
    if len(unnamed) != 1:
        raise PipelineError(f"{source_name}: expected at most one unnamed export-index column; found {unnamed}.")
    column = unnamed[0]
    parsed = pd.to_numeric(frame[column], errors="coerce")
    expected = pd.Series(range(len(frame)), index=frame.index, dtype="int64")
    if parsed.isna().any() or not parsed.astype("int64").equals(expected):
        raise PipelineError(f"{source_name}: unnamed column {column!r} is not the verified sequential export index.")
    LOGGER.info("%s: dropped verified sequential export index %s", source_name, column)
    return frame.drop(columns=[column])


def _normalize_strings(frame: pd.DataFrame) -> pd.DataFrame:
    for column in frame.select_dtypes(include=["object", "string"]).columns:
        values = frame[column].astype("string").str.strip()
        frame[column] = values.mask(values.eq(""), pd.NA)
    if "states" in frame:
        # Existing values are lowercase URL-style slugs; only trim and normalize case.
        frame["states"] = frame["states"].str.lower()
    if "district" in frame:
        # Preserve each source's naming convention; normalize case/whitespace only.
        frame["district"] = frame["district"].str.lower().str.replace(r"\s+", " ", regex=True)
    return frame


def _clean(frame: pd.DataFrame, spec: DatasetSpec) -> tuple[pd.DataFrame, int]:
    frame = _drop_verified_export_index(frame, spec.filename)
    if set(frame.columns) != set(spec.columns):
        missing = sorted(set(spec.columns) - set(frame.columns))
        extra = sorted(set(frame.columns) - set(spec.columns))
        raise PipelineError(f"{spec.filename}: schema mismatch; missing={missing}, extra={extra}.")
    frame = frame.loc[:, list(spec.columns)].copy()
    frame = _normalize_strings(frame)
    null_counts = frame.isna().sum()
    if null_counts.any():
        populated = {key: int(value) for key, value in null_counts[null_counts.gt(0)].items()}
        # No imputation is justified by the inspected source. Reject incomplete records.
        raise PipelineError(f"{spec.filename}: missing/blank values found; no imputation applied: {populated}.")

    for column in spec.numeric:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        if frame[column].isna().any():
            raise PipelineError(f"{spec.filename}: non-numeric values found in {column!r}.")
    for column in spec.integers:
        if not (frame[column] % 1 == 0).all():
            raise PipelineError(f"{spec.filename}: fractional values found in integer field {column!r}.")
        frame[column] = frame[column].astype("int64")
    for column in set(spec.numeric) - set(spec.integers):
        frame[column] = frame[column].astype("float64")
    if (frame[list(spec.numeric)] < 0).any().any():
        raise PipelineError(f"{spec.filename}: negative values found in nonnegative measure fields.")

    before = len(frame)
    frame = frame.drop_duplicates()
    exact_removed = before - len(frame)
    key_duplicates = frame.duplicated(subset=list(spec.key), keep=False)
    if key_duplicates.any():
        sample = frame.loc[key_duplicates, list(spec.key)].head(5).to_dict("records")
        raise PipelineError(
            f"{spec.filename}: repeated business keys have conflicting/ambiguous records; "
            f"refusing to discard them. Sample keys: {sample}"
        )
    return frame.rename(columns=COLUMN_RENAMES), exact_removed


def _sum(series: pd.Series) -> float:
    return float(series.sum())


def _validate_totals(tables: dict[str, pd.DataFrame]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for name, df in tables.items():
        measure_columns = [column for column in df.columns if column in {
            "transaction_count", "transaction_amount", "brand_user_count", "brand_share", "registered_users"
        }]
        for measure in measure_columns:
            rows.append({"dataset": name, "check": f"sum:{measure}", "source_value": _sum(df[measure]), "comparison_value": None, "status": "reported"})

    for metric in ("transaction_count", "transaction_amount"):
        left = _sum(tables["aggregated_transactions"][metric])
        right = _sum(tables["map_transactions"][metric])
        difference = abs(left - right)
        tolerance = max(0.01, abs(left) * 1e-12)
        rows.append({
            "dataset": "aggregated_transactions vs map_transactions",
            "check": f"reconcile:{metric}", "source_value": left, "comparison_value": right,
            "tolerance": tolerance, "status": "pass" if difference <= tolerance else "fail",
        })
        if difference > tolerance:
            raise PipelineError(f"Transaction {metric} totals do not reconcile: {left} vs {right}.")
    return rows


def _merge_top_tables(tables: dict[str, pd.DataFrame]) -> pd.DataFrame | None:
    """Combine top transaction/user tables only after asserting complete key compatibility."""
    keys = ["state", "year", "quarter", "district"]
    transactions = tables["top_transactions"]
    users = tables["top_users"]
    tx_keys = set(map(tuple, transactions[keys].itertuples(index=False, name=None)))
    user_keys = set(map(tuple, users[keys].itertuples(index=False, name=None)))
    if tx_keys != user_keys:
        tx_only = tx_keys - user_keys
        user_only = user_keys - tx_keys
        LOGGER.warning(
            "Skipping top table merge: incompatible key coverage (%s transaction-only keys, %s user-only keys).",
            len(tx_only), len(user_only),
        )
        return None
    return transactions.merge(users, on=keys, how="inner", validate="one_to_one")


def run_pipeline(project_root: Path, source_dir: Path | None = None) -> dict[str, object]:
    root = project_root.resolve()
    inputs = (source_dir or root).resolve()
    processed_dir = root / "data" / "processed"
    final_dir = root / "data" / "final"
    report_dir = root / "reports"
    configure_logging(report_dir / "pipeline.log")
    LOGGER.info("Starting PhonePe Pulse pipeline; input=%s", inputs)
    processed_dir.mkdir(parents=True, exist_ok=True)
    final_dir.mkdir(parents=True, exist_ok=True)

    tables: dict[str, pd.DataFrame] = {}
    quality: list[dict[str, object]] = []
    for spec in SPECS:
        path = inputs / spec.filename
        if not path.is_file():
            raise PipelineError(f"Required source file not found: {path}")
        raw = read_tabular(path)
        cleaned, exact_removed = _clean(raw, spec)
        tables[spec.output_name] = cleaned
        quality.append({
            "dataset": spec.output_name, "source_file": spec.filename,
            "rows_read": len(raw), "rows_after_cleaning": len(cleaned),
            "exact_duplicate_rows_removed": exact_removed,
            "business_key": "|".join(COLUMN_RENAMES.get(field, field) for field in spec.key),
            "missing_values": 0,
        })
        cleaned.to_csv(processed_dir / f"{spec.output_name}.csv", index=False, encoding="utf-8")
        LOGGER.info("Cleaned %s: %s rows; exact duplicates removed=%s", spec.filename, len(cleaned), exact_removed)

    top_combined = _merge_top_tables(tables)
    if top_combined is not None:
        tables["top_districts"] = top_combined
        top_combined.to_csv(processed_dir / "top_districts.csv", index=False, encoding="utf-8")
        quality.append({"dataset": "top_districts", "merge_status": "merged_one_to_one", "rows_after_cleaning": len(top_combined)})
    else:
        quality.append({"dataset": "top_districts", "merge_status": "skipped_incompatible_keys", "rows_after_cleaning": 0})

    validations = _validate_totals(tables)
    # Final folder contains stable, explicitly named Power BI imports.
    for name, frame in tables.items():
        frame.to_csv(final_dir / f"{name}.csv", index=False, encoding="utf-8")
    pd.DataFrame(quality).to_csv(report_dir / "pipeline_quality.csv", index=False, encoding="utf-8")
    pd.DataFrame(validations).to_csv(report_dir / "pipeline_reconciliation.csv", index=False, encoding="utf-8")
    LOGGER.info("Pipeline completed successfully; exported %s tables", len(tables))
    return {"tables": tables, "quality": quality, "validations": validations}


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Clean and export the inspected PhonePe Pulse CSV sources.")
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--source-dir", type=Path, default=None, help="Directory holding the six supplied CSV files; defaults to project root.")
    args = parser.parse_args()
    try:
        run_pipeline(args.project_root, args.source_dir)
        return 0
    except (PipelineError, OSError, pd.errors.ParserError, ValueError) as exc:
        logging.getLogger("phonepe_pipeline").exception("Pipeline failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
