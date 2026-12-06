"""Calculate source-backed PhonePe Pulse insights and reconcile inputs to originals."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

LOGGER = logging.getLogger("phonepe_insights")


def _assert_close(label: str, source: float, exported: float) -> None:
    tolerance = max(0.01, abs(source) * 1e-12)
    if abs(source - exported) > tolerance:
        raise ValueError(f"{label} does not match original source within {tolerance}: {source} vs {exported}")


def _source_check(root: Path, original_name: str, export_name: str, source_measures: dict[str, str], export_measures: dict[str, str]) -> dict[str, object]:
    original = pd.read_csv(root / original_name)
    exported = pd.read_csv(root / "data" / "final" / f"{export_name}.csv")
    if len(original) != len(exported):
        raise ValueError(f"Row count mismatch for {original_name}: {len(original)} vs {len(exported)}")
    checks = []
    for source_col, export_col in zip(source_measures, export_measures):
        source_total = float(pd.to_numeric(original[source_col]).sum())
        export_total = float(pd.to_numeric(exported[export_col]).sum())
        _assert_close(f"{original_name}:{source_col}", source_total, export_total)
        checks.append(f"{source_col} total matched")
    coverage = "; ".join(
        f"{year}: Q{','.join(str(q) for q in sorted(group.quarter.unique()))}"
        for year, group in original.groupby("year", sort=True)
    )
    return {"source": original_name, "rows": len(original), "coverage": coverage, "status": "pass", "measure_checks": "; ".join(checks)}


def _fmt_int(value: float | int) -> str:
    return f"{int(round(value)):,}"


def _fmt_amount(value: float) -> str:
    return f"{value:,.2f} source amount units"


def _display_label(value: str) -> str:
    return str(value).replace("-&-", " & ").replace("-", " ").title()


def _pct(numerator: float, denominator: float) -> float:
    return (numerator / denominator * 100.0) if denominator else float("nan")


def calculate_insights(root: Path) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    root = root.resolve()
    source_checks = [
        _source_check(root, "aggregated_transaction.csv", "aggregated_transactions", {"trans_counts": "transaction_count", "amount": "transaction_amount"}, {"transaction_count": "transaction_count", "transaction_amount": "transaction_amount"}),
        _source_check(root, "map_transaction.csv", "map_transactions", {"trans_counts": "transaction_count", "amount": "transaction_amount"}, {"transaction_count": "transaction_count", "transaction_amount": "transaction_amount"}),
        _source_check(root, "map_user.csv", "map_users", {"registered_user_counts": "registered_users"}, {"registered_users": "registered_users"}),
        _source_check(root, "aggregated_user.csv", "aggregated_users", {"user_counts": "brand_user_count"}, {"brand_user_count": "brand_user_count"}),
    ]
    agg = pd.read_csv(root / "data" / "final" / "aggregated_transactions.csv")
    district_tx = pd.read_csv(root / "data" / "final" / "map_transactions.csv")
    district_users = pd.read_csv(root / "data" / "final" / "map_users.csv")
    brands = pd.read_csv(root / "data" / "final" / "aggregated_users.csv")

    for frame in (agg, district_tx, district_users, brands):
        frame["year"] = frame["year"].astype(int)
        frame["quarter"] = frame["quarter"].astype(int)

    annual = agg.groupby("year", as_index=False).agg(
        transactions=("transaction_count", "sum"),
        amount=("transaction_amount", "sum"),
    )
    years = sorted(annual["year"].unique())
    first_year, last_year = years[0], years[-1]
    first = annual.loc[annual.year.eq(first_year)].iloc[0]
    last = annual.loc[annual.year.eq(last_year)].iloc[0]
    interval = last_year - first_year

    insights: list[dict[str, object]] = []

    def add(number: int, title: str, period: str, result: str, calculation: str, source: str, metric_value: float | int | None = None, metric_unit: str = "") -> None:
        insights.append({
            "insight_id": number,
            "title": title,
            "period": period,
            "result": result,
            "metric_value": metric_value,
            "metric_unit": metric_unit,
            "calculation": calculation,
            "source": source,
        })

    count_growth = _pct(last.transactions - first.transactions, first.transactions)
    value_growth = _pct(last.amount - first.amount, first.amount)
    count_cagr = ((last.transactions / first.transactions) ** (1 / interval) - 1) * 100 if interval and first.transactions > 0 else float("nan")
    value_cagr = ((last.amount / first.amount) ** (1 / interval) - 1) * 100 if interval and first.amount > 0 else float("nan")
    add(1, "Transaction volume expanded sharply", f"{first_year}–{last_year}", f"Annual transactions rose from {_fmt_int(first.transactions)} to {_fmt_int(last.transactions)} ({count_growth:.1f}% total growth).", f"(transactions in {last_year} / transactions in {first_year} - 1) × 100", "aggregated_transaction.csv → aggregated_transactions", count_growth, "percent growth")
    add(2, "Transaction value increased over the full period", f"{first_year}–{last_year}", f"Annual source amount rose from {_fmt_amount(first.amount)} to {_fmt_amount(last.amount)} ({value_growth:.1f}% total growth).", f"(amount in {last_year} / amount in {first_year} - 1) × 100", "aggregated_transaction.csv → aggregated_transactions", value_growth, "percent growth")
    add(3, "Transaction count CAGR", f"{first_year}–{last_year}", f"Annual transaction count compound growth was {count_cagr:.1f}% per year over {interval} year intervals.", f"((transactions {last_year} / transactions {first_year}) ^ (1/{interval}) - 1) × 100", "aggregated_transaction.csv → aggregated_transactions", count_cagr, "percent per year")
    add(4, "Transaction value CAGR", f"{first_year}–{last_year}", f"Annual transaction amount compound growth was {value_cagr:.1f}% per year over {interval} year intervals.", f"((amount {last_year} / amount {first_year}) ^ (1/{interval}) - 1) × 100", "aggregated_transaction.csv → aggregated_transactions", value_cagr, "percent per year")

    by_quarter = agg.groupby("quarter").agg(
        transactions_per_year=("transaction_count", "sum"),
        amount_per_year=("transaction_amount", "sum"),
        year_count=("year", "nunique"),
    )
    by_quarter["avg_transactions"] = by_quarter.transactions_per_year / by_quarter.year_count
    best_q = int(by_quarter.avg_transactions.idxmax())
    avg_q_count = float(by_quarter.loc[best_q, "avg_transactions"])
    quarter_total = float(by_quarter.transactions_per_year.sum())
    quarter_share = _pct(float(by_quarter.loc[best_q, "transactions_per_year"]), quarter_total)
    add(5, "Quarter with the highest average transaction volume", f"Average across {first_year}–{last_year}", f"Q{best_q} averaged {_fmt_int(avg_q_count)} transactions across the observed years; Q{best_q} accounted for {quarter_share:.1f}% of five-year transaction volume.", "For each quarter, sum transactions across years / number of observed years; select the highest quarter", "aggregated_transaction.csv → aggregated_transactions", avg_q_count, "transactions per year")

    year_cat = agg.loc[agg.year.eq(last_year)].groupby("transaction_type", as_index=False).agg(
        transactions=("transaction_count", "sum"), amount=("transaction_amount", "sum")
    )
    year_total_count = float(year_cat.transactions.sum())
    year_total_amount = float(year_cat.amount.sum())
    lead_cat = year_cat.sort_values("transactions", ascending=False).iloc[0]
    cat_count_share = _pct(float(lead_cat.transactions), year_total_count)
    cat_amount_share = _pct(float(lead_cat.amount), year_total_amount)
    add(6, "Leading transaction category by count", str(last_year), f"{lead_cat.transaction_type} led with {_fmt_int(lead_cat.transactions)} transactions ({cat_count_share:.1f}% of category-level total).", f"Category transaction count / all category transaction counts in {last_year} × 100", "aggregated_transaction.csv → aggregated_transactions", cat_count_share, "percent of transactions")

    cat_trend = agg.groupby(["year", "transaction_type"], as_index=False).agg(transactions=("transaction_count", "sum"))
    cat_first = cat_trend.loc[cat_trend.year.eq(first_year)].set_index("transaction_type").transactions
    cat_last = cat_trend.loc[cat_trend.year.eq(last_year)].set_index("transaction_type").transactions
    cat_growth = ((cat_last / cat_first) - 1).replace([float("inf"), -float("inf")], pd.NA).dropna() * 100
    fastest_category = str(cat_growth.idxmax())
    fastest_growth = float(cat_growth.max())
    add(7, "Fastest-growing transaction category by count", f"{first_year}–{last_year}", f"{fastest_category} grew fastest among categories with a nonzero {first_year} baseline ({fastest_growth:.1f}% total growth).", f"For each category, (count {last_year} / count {first_year} - 1) × 100; maximum", "aggregated_transaction.csv → aggregated_transactions", fastest_growth, "percent growth")

    latest_state = agg.loc[agg.year.eq(last_year)].groupby("state", as_index=False).agg(
        transactions=("transaction_count", "sum"), amount=("transaction_amount", "sum")
    )
    national_count = float(latest_state.transactions.sum())
    national_amount = float(latest_state.amount.sum())
    lead_state_count = latest_state.sort_values("transactions", ascending=False).iloc[0]
    lead_state_amount = latest_state.sort_values("amount", ascending=False).iloc[0]
    state_count_share = _pct(float(lead_state_count.transactions), national_count)
    state_amount_share = _pct(float(lead_state_amount.amount), national_amount)
    add(8, "State leading transaction count", str(last_year), f"{_display_label(lead_state_count.state)} led state totals with {_fmt_int(lead_state_count.transactions)} transactions ({state_count_share:.1f}% of the national state sum).", f"Sum transaction_count by state across categories/quarters in {last_year}; divide state maximum by national sum", "aggregated_transaction.csv → aggregated_transactions", state_count_share, "percent of transactions")
    add(9, "State leading transaction value", str(last_year), f"{_display_label(lead_state_amount.state)} led state totals with {_fmt_amount(float(lead_state_amount.amount))} ({state_amount_share:.1f}% of national state amount).", f"Sum amount by state across categories/quarters in {last_year}; divide state maximum by national sum", "aggregated_transaction.csv → aggregated_transactions", state_amount_share, "percent of source amount")
    top10_share = _pct(float(latest_state.nlargest(10, "transactions").transactions.sum()), national_count)
    add(10, "Top 10 states account for a large share of activity", str(last_year), f"The ten highest-volume states accounted for {top10_share:.1f}% of state-level transaction counts.", "Sum counts for 10 states ranked highest by transaction_count / national state sum × 100", "aggregated_transaction.csv → aggregated_transactions", top10_share, "percent of transactions")

    q4_tx = district_tx.loc[district_tx.year.eq(last_year) & district_tx.quarter.eq(4)]
    q4_count = float(q4_tx.transaction_count.sum())
    q4_top_district = q4_tx.sort_values("transaction_count", ascending=False).iloc[0]
    q4_district_share = _pct(float(q4_top_district.transaction_count), q4_count)
    add(11, "Largest district transaction contributor in latest Q4", f"{last_year} Q4", f"{_display_label(q4_top_district.district)}, {_display_label(q4_top_district.state)}, recorded {_fmt_int(q4_top_district.transaction_count)} transactions ({q4_district_share:.2f}% of district-level Q4 total).", "Rank map_transaction district rows by transaction_count for latest year Q4; divide leader by sum of district rows", "map_transaction.csv → map_transactions", q4_district_share, "percent of district transactions")

    q4_users = district_users.loc[district_users.quarter.eq(4) & district_users.year.isin([first_year, last_year])]
    user_period = q4_users.groupby("year").registered_users.sum()
    users_start = float(user_period.loc[first_year])
    users_end = float(user_period.loc[last_year])
    user_growth = _pct(users_end - users_start, users_start)
    add(12, "Registered-user footprint grew between Q4 endpoints", f"Q4 {first_year}–Q4 {last_year}", f"Summed district registered-user counts increased from {_fmt_int(users_start)} to {_fmt_int(users_end)} ({user_growth:.1f}%).", f"(sum registered_user_counts in Q4 {last_year} / sum in Q4 {first_year} - 1) × 100", "map_user.csv → map_users", user_growth, "percent growth")
    latest_q4_users = q4_users.loc[q4_users.year.eq(last_year)].groupby("state", as_index=False).registered_users.sum()
    latest_user_total = float(latest_q4_users.registered_users.sum())
    lead_user_state = latest_q4_users.sort_values("registered_users", ascending=False).iloc[0]
    lead_user_share = _pct(float(lead_user_state.registered_users), latest_user_total)
    add(13, "State with the largest Q4 registered-user count", f"{last_year} Q4", f"{_display_label(lead_user_state.state)} had {_fmt_int(lead_user_state.registered_users)} summed district registrations ({lead_user_share:.1f}% of the state sum).", f"Sum registered_user_counts by state for Q4 {last_year}; rank states and calculate leader share", "map_user.csv → map_users", lead_user_share, "percent of registered-user sum")

    latest_brand_period = brands[["year", "quarter"]].drop_duplicates().sort_values(["year", "quarter"]).iloc[-1]
    brand_year, brand_quarter = int(latest_brand_period.year), int(latest_brand_period.quarter)
    latest_brand = brands.loc[brands.year.eq(brand_year) & brands.quarter.eq(brand_quarter)].groupby("brand", as_index=False).brand_user_count.sum()
    brand_total = float(latest_brand.brand_user_count.sum())
    lead_brand = latest_brand.sort_values("brand_user_count", ascending=False).iloc[0]
    brand_share = _pct(float(lead_brand.brand_user_count), brand_total)
    add(14, "Leading device brand by reported brand-associated count", f"{brand_year} Q{brand_quarter}", f"{lead_brand.brand} led the sum of state-reported brand user counts with {_fmt_int(lead_brand.brand_user_count)} ({brand_share:.1f}% of those counts). This is not a deduplicated registered-user total.", f"Sum user_counts by brand for Q{brand_quarter} {brand_year}; divide leading brand total by all brand-associated counts", "aggregated_user.csv → aggregated_users", brand_share, "percent of brand-associated count")

    merchant = year_cat.loc[year_cat.transaction_type.eq("Merchant payments")]
    if not merchant.empty:
        row = merchant.iloc[0]
        merchant_count_share = _pct(float(row.transactions), year_total_count)
        merchant_amount_share = _pct(float(row.amount), year_total_amount)
        add(15, "Merchant payments category share", str(last_year), f"Merchant payments represented {merchant_count_share:.1f}% of transaction counts and {merchant_amount_share:.1f}% of transaction amount in {last_year}; these are category totals, not merchant-level metrics.", "Merchant payments category total / all category totals × 100, separately for count and amount", "aggregated_transaction.csv → aggregated_transactions", merchant_count_share, "percent of transactions; value share also reported")

    if len(insights) < 10:
        raise ValueError(f"Only {len(insights)} insights were calculated; at least 10 are required.")

    # Full aggregation and district reconciliation against originals are separately checked above and in Phase 3.
    return insights, source_checks


def write_reports(root: Path, insights: list[dict[str, object]], source_checks: list[dict[str, object]]) -> None:
    out_dir = root / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(insights).to_csv(out_dir / "business_insights.csv", index=False, encoding="utf-8")
    pd.DataFrame(source_checks).to_csv(out_dir / "business_insights_source_validation.csv", index=False, encoding="utf-8")
    lines = [
        "# Evidence-based PhonePe Pulse business insights",
        "",
        "Calculated from the supplied PhonePe Pulse CSVs. Transaction amounts are reported as source amount units because the supplied files do not include a currency metadata field. Registered-user and brand-user counts retain their distinct source meanings.",
        "",
        "## Source reconciliation",
        "",
        "The analysis exports were checked against the original root CSV row counts and measure sums before insights were calculated.",
        "",
        "| Original source | Rows | Period coverage | Validation | Measures checked |",
        "|---|---:|---|---|---|",
    ]
    for check in source_checks:
        lines.append(f"| `{check['source']}` | {check['rows']:,} | {check['coverage']} | {check['status']} | {check['measure_checks']} |")
    lines.extend(["", "## Insights", ""])
    for insight in insights:
        lines.extend([
            f"### {insight['insight_id']}. {insight['title']}",
            "",
            f"- **Period:** {insight['period']}",
            f"- **Finding:** {insight['result']}",
            f"- **Calculation:** {insight['calculation']}",
            f"- **Source:** `{insight['source']}`",
            "",
        ])
    lines.extend([
        "## Interpretation limits",
        "",
        "- State and district transaction facts are separate views of the same transaction universe; their sums must not be added together.",
        "- District labels are source-specific and were not reconciled across map and top files.",
        "- Registered-user counts are summed at Q4 endpoints to avoid adding the same stock across quarters.",
        "- Brand-associated counts are not deduplicated people and should not be labeled total registered users.",
        "- No merchant entity, app-open, or engagement insights can be calculated from the supplied fields.",
    ])
    (out_dir / "business_insights.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Calculate and document evidence-based PhonePe Pulse insights.")
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s", handlers=[logging.StreamHandler(), logging.FileHandler(args.project_root / "reports" / "business_insights.log", encoding="utf-8")], force=True)
    try:
        insights, checks = calculate_insights(args.project_root)
        write_reports(args.project_root, insights, checks)
        LOGGER.info("Generated %s evidence-based insights; %s source checks passed.", len(insights), len(checks))
        return 0
    except (OSError, ValueError, KeyError, IndexError, ZeroDivisionError) as exc:
        LOGGER.exception("Insight generation failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
