"""Interactive local PhonePe Pulse dashboard (Streamlit)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "data" / "final"
PURPLE = "#5F259F"
PLUM = "#241B2F"
LAVENDER = "#F4EFFA"

st.set_page_config(page_title="PhonePe Pulse Explorer", page_icon="💜", layout="wide", initial_sidebar_state="expanded")

st.markdown(
    f"""
    <style>
      .stApp {{ background: #ffffff; color: {PLUM}; }}
      [data-testid="stSidebar"] {{ background: {LAVENDER}; }}
      h1, h2, h3 {{ color: {PLUM}; }}
      [data-testid="stMetricValue"] {{ color: {PURPLE}; }}
      .hero {{ border-radius: 16px; padding: 18px 24px; margin-bottom: 14px;
        background: linear-gradient(110deg, #5F259F 0%, #7B3FC6 58%, #9B6AD6 100%); color: white; }}
      .hero h1 {{ color: white; margin: 0; }}
      .hero p {{ color: #F4EFFA; margin: 4px 0 0; }}
      .note {{ background: #F4EFFA; border-left: 4px solid #5F259F; padding: 12px 16px; border-radius: 6px; }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading validated PhonePe Pulse tables…")
def load_tables() -> dict[str, pd.DataFrame]:
    names = [
        "aggregated_transactions", "aggregated_users", "map_transactions", "map_users",
        "top_transactions", "top_users",
    ]
    tables = {name: pd.read_csv(FINAL / f"{name}.csv") for name in names}
    for frame in tables.values():
        frame["year"] = frame["year"].astype(int)
        frame["quarter"] = frame["quarter"].astype(int)
    return tables


tables = load_tables()
agg_tx = tables["aggregated_transactions"]
agg_user = tables["aggregated_users"]
map_tx = tables["map_transactions"]
map_user = tables["map_users"]
top_tx = tables["top_transactions"]
top_user = tables["top_users"]


def _reset_filters() -> None:
    defaults = {
        "f_year": "All years", "f_quarter": "All quarters", "f_state": "All states",
        "f_district": "All districts", "f_section": "State Transactions",
        "f_category": "All categories", "f_geo_level": "All levels",
        "f_metric": "Transactions", "f_brand": "All brands",
        "f_user_metric": "Registered Users", "f_growth": "YoY",
    }
    st.session_state.update(defaults)


st.sidebar.markdown("## Explore the data")
st.sidebar.button("↺ Reset filters", use_container_width=True, on_click=_reset_filters)
years = sorted(set().union(*(set(frame.year.unique()) for frame in tables.values())))
states = sorted(agg_tx.state.dropna().unique().tolist())
districts = sorted(set(map_tx.district.dropna()).union(map_user.district.dropna()).union(top_tx.district.dropna()).union(top_user.district.dropna()))
categories = sorted(agg_tx.transaction_type.dropna().unique().tolist())
brands = sorted(agg_user.brand.dropna().unique().tolist())

def display_geo(value: str) -> str:
    return value.replace("-&-", " & ").replace("-", " ").title()


def selectbox(label: str, key: str, choices: list[str], default: str, format_func=None) -> str:
    options = [default] + choices
    formatter = format_func or (lambda value: value)
    return st.sidebar.selectbox(label, options, key=key, index=0, format_func=formatter)


year_choice = selectbox("Year", "f_year", [str(x) for x in years], "All years")
quarter_choice = selectbox("Quarter", "f_quarter", [f"Q{x}" for x in range(1, 5)], "All quarters")
state_choice = selectbox("State", "f_state", states, "All states", display_geo)
district_choice = selectbox("District", "f_district", districts, "All districts", display_geo)
section_choice = selectbox("Data Section", "f_section", ["State Transactions", "District Transactions", "Registered Users", "Device Brands", "Top Records", "Merchant Payments"], "State Transactions")
category_choice = selectbox("Transaction Category", "f_category", categories, "All categories")
geo_level_choice = selectbox("Geography Level", "f_geo_level", ["State", "District"], "All levels")
metric_choice = selectbox("Metric Selection", "f_metric", ["Transactions", "Transaction Value", "Average Transaction Value", "Registered Users", "Brand User Count", "Brand Share"], "Transactions")
brand_choice = selectbox("Device Brand", "f_brand", brands, "All brands")
user_metric_choice = selectbox("User Metric", "f_user_metric", ["Registered Users", "Brand User Count", "Brand Share"], "Registered Users")
growth_choice = selectbox("Growth Period", "f_growth", ["YoY", "CAGR"], "YoY")


def filter_frame(frame: pd.DataFrame, *, district: bool = True, category: bool = True, brand: bool = True, year: bool = True, quarter: bool = True) -> pd.DataFrame:
    result = frame.copy()
    if year and year_choice != "All years" and "year" in result:
        result = result[result.year.eq(int(year_choice))]
    if quarter and quarter_choice != "All quarters" and "quarter" in result:
        result = result[result.quarter.eq(int(quarter_choice[-1]))]
    if state_choice != "All states" and "state" in result:
        result = result[result.state.eq(state_choice)]
    if district and district_choice != "All districts" and "district" in result:
        result = result[result.district.eq(district_choice)]
    if category and category_choice != "All categories" and "transaction_type" in result:
        result = result[result.transaction_type.eq(category_choice)]
    if brand and brand_choice != "All brands" and "brand" in result:
        result = result[result.brand.eq(brand_choice)]
    if geo_level_choice == "State" and "district" in result:
        return result.iloc[0:0]
    if geo_level_choice == "District" and "district" not in result:
        return result.iloc[0:0]
    return result


def total_transactions(frame: pd.DataFrame) -> float:
    return float(frame.transaction_count.sum()) if not frame.empty else 0.0


def total_amount(frame: pd.DataFrame) -> float:
    return float(frame.transaction_amount.sum()) if not frame.empty else 0.0


def money(value: float) -> str:
    return f"{value:,.2f} source units"


def period_label() -> str:
    year = year_choice if year_choice != "All years" else "All years"
    quarter = quarter_choice if quarter_choice != "All quarters" else "All quarters"
    return f"{year} · {quarter}"


def latest_period(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty or not {"year", "quarter"}.issubset(frame.columns):
        return frame
    latest = frame[["year", "quarter"]].drop_duplicates().sort_values(["year", "quarter"]).iloc[-1]
    return frame[frame.year.eq(latest.year) & frame.quarter.eq(latest.quarter)]


def filtered_transactions() -> pd.DataFrame:
    return filter_frame(agg_tx)


def previous_year_growth(frame: pd.DataFrame) -> float | None:
    if frame.empty:
        return None
    if growth_choice == "CAGR":
        base = filter_frame(agg_tx, year=False)
        if state_choice != "All states":
            base = base[base.state.eq(state_choice)]
        if category_choice != "All categories":
            base = base[base.transaction_type.eq(category_choice)]
        annual = base.groupby("year").transaction_count.sum().sort_index()
        if len(annual) < 2 or annual.iloc[0] <= 0:
            return None
        return ((annual.iloc[-1] / annual.iloc[0]) ** (1 / (annual.index[-1] - annual.index[0])) - 1) * 100
    current_year = int(year_choice) if year_choice != "All years" else int(frame.year.max())
    current = filter_frame(agg_tx, year=False)
    current = current[current.year.eq(current_year)]
    previous = current[current.year.eq(current_year - 1)]
    current = current[current.year.eq(current_year)]
    if current.empty or previous.empty or total_transactions(previous) == 0:
        return None
    return (total_transactions(current) / total_transactions(previous) - 1) * 100


def registered_users_value() -> float | None:
    users = filter_frame(map_user)
    if users.empty:
        return None
    latest = users[["year", "quarter"]].drop_duplicates().sort_values(["year", "quarter"]).iloc[-1]
    users = users[users.year.eq(latest.year) & users.quarter.eq(latest.quarter)]
    return float(users.registered_users.sum())


def selected_metric() -> tuple[float | None, str]:
    if section_choice == "State Transactions":
        frame = filtered_transactions()
        if metric_choice == "Transactions": return total_transactions(frame), "transactions"
        if metric_choice == "Transaction Value": return total_amount(frame), "source amount units"
        if metric_choice == "Average Transaction Value": return (total_amount(frame) / total_transactions(frame), "source amount units per transaction") if total_transactions(frame) else (None, "")
    if section_choice == "District Transactions":
        frame = filter_frame(map_tx)
        count, value = total_transactions(frame), total_amount(frame)
        if metric_choice == "Transactions": return count, "transactions"
        if metric_choice == "Transaction Value": return value, "source amount units"
        if metric_choice == "Average Transaction Value": return (value / count, "source amount units per transaction") if count else (None, "")
    if section_choice == "Registered Users" and metric_choice == "Registered Users":
        return registered_users_value(), "registered users · latest visible quarter"
    if section_choice == "Device Brands":
        frame = latest_period(filter_frame(agg_user))
        if frame.empty: return None, ""
        if metric_choice == "Brand User Count": return float(frame.brand_user_count.sum()), "brand-associated counts"
        if metric_choice == "Brand Share": return float(frame.brand_share.mean() * 100), "average reported share (%)"
    if section_choice == "Top Records":
        tx_frame = filter_frame(top_tx)
        user_frame = latest_period(filter_frame(top_user))
        if metric_choice == "Transactions": return total_transactions(tx_frame), "top transaction records"
        if metric_choice == "Transaction Value": return total_amount(tx_frame), "source amount units · top records"
        if metric_choice == "Registered Users": return float(user_frame.registered_users.sum()), "top user records"
    if section_choice == "Merchant Payments":
        frame = filter_frame(agg_tx)
        frame = frame[frame.transaction_type.eq("Merchant payments")]
        count, value = total_transactions(frame), total_amount(frame)
        if metric_choice == "Transactions": return count, "merchant-payment transactions"
        if metric_choice == "Transaction Value": return value, "source amount units"
        if metric_choice == "Average Transaction Value": return (value / count, "source amount units per transaction") if count else (None, "")
    return None, "No value for this section/metric combination"


def chart(data: pd.DataFrame, x: str, y: str, title: str, *, color: str | None = None, horizontal: bool = False, labels: dict[str, str] | None = None):
    if data.empty:
        st.info("No source rows match the selected filters.")
        return
    fig = px.bar(data, x=y if horizontal else x, y=x if horizontal else y, color=color, orientation="h" if horizontal else "v", labels=labels, title=title, color_discrete_sequence=[PURPLE, "#7B3FC6", "#9B6AD6", "#C3A2E8", "#34145C"])
    fig.update_layout(template="plotly_white", title_font_color=PLUM, font_color=PLUM, margin=dict(l=12, r=12, t=54, b=12), legend_title_text="")
    if horizontal:
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)


st.markdown(f'<div class="hero"><h1>PhonePe Pulse Explorer</h1><p>Payments, geography, and user trends · {period_label()}</p></div>', unsafe_allow_html=True)
st.caption("Interactive local dashboard · source amounts shown in source units · original PhonePe Pulse CSVs remain unchanged")

overview_tab, geography_tab, transaction_tab, user_tab = st.tabs(["Executive Overview", "Geographical Analysis", "Transaction Analysis", "User and Merchant Analysis"])

with overview_tab:
    scoped = filtered_transactions()
    tx_count = total_transactions(scoped)
    tx_value = total_amount(scoped)
    atv = tx_value / tx_count if tx_count else 0
    growth = previous_year_growth(scoped)
    metric_value, metric_unit = selected_metric()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Transactions", f"{tx_count:,.0f}")
    c2.metric("Transaction Value", money(tx_value))
    c3.metric("Average Transaction Value", f"{atv:,.2f}")
    c4.metric("YoY Growth" if growth_choice == "YoY" else "Transaction CAGR", "—" if growth is None else f"{growth:.1f}%")
    st.markdown(f"**Selected metric:** {metric_choice} · {section_choice} · {metric_unit or 'not supported for this pairing'}")
    st.metric("Selected Metric Value", "—" if metric_value is None else f"{metric_value:,.2f}" if "amount" in metric_unit or "share" in metric_unit else f"{metric_value:,.0f}")
    left, right = st.columns(2)
    with left:
        st.subheader(f"Transaction trend · {period_label()}")
        trend = filtered_transactions().groupby(["year", "quarter"], as_index=False).agg(transaction_count=("transaction_count", "sum"))
        if not trend.empty:
            trend["period"] = trend.year.astype(str) + " Q" + trend.quarter.astype(str)
            fig = px.line(trend, x="period", y="transaction_count", markers=True, labels={"period": "Period", "transaction_count": "Transactions"}, color_discrete_sequence=[PURPLE])
            fig.update_layout(template="plotly_white", margin=dict(l=8, r=8, t=10, b=10), font_color=PLUM)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No trend rows match the selected filters.")
    with right:
        st.subheader("Top 10 states by transactions")
        state_totals = filter_frame(agg_tx, district=False).groupby("state", as_index=False).transaction_count.sum().nlargest(10, "transaction_count")
        chart(state_totals, "state", "transaction_count", "State transaction count", horizontal=True, labels={"state": "State", "transaction_count": "Transactions"})

with geography_tab:
    st.subheader(f"State and district performance · {period_label()}")
    st.markdown('<div class="note"><b>Map data note:</b> Source CSVs contain state and district labels but no boundary geometry or coordinates. This dashboard avoids drawing guessed map locations; use the ranked views below. The Power BI map design still needs verified boundary/geocoding data.</div>', unsafe_allow_html=True)
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("#### State transactions")
        state_perf = filter_frame(agg_tx, district=False).groupby("state", as_index=False).agg(transaction_count=("transaction_count", "sum"), transaction_amount=("transaction_amount", "sum")).sort_values("transaction_count", ascending=False)
        chart(state_perf.head(15), "state", "transaction_count", "Top state transaction counts", horizontal=True, labels={"state": "State", "transaction_count": "Transactions"})
    with g2:
        st.markdown("#### District transaction drill-down")
        district_perf = filter_frame(map_tx).groupby(["state", "district"], as_index=False).agg(transaction_count=("transaction_count", "sum"), transaction_amount=("transaction_amount", "sum")).sort_values("transaction_count", ascending=False).head(15)
        chart(district_perf, "district", "transaction_count", "Top district transaction counts", horizontal=True, color="state", labels={"district": "District", "transaction_count": "Transactions", "state": "State"})
    st.markdown("#### District detail table")
    detail = filter_frame(map_tx).groupby(["state", "district"], as_index=False).agg(transaction_count=("transaction_count", "sum"), transaction_amount=("transaction_amount", "sum")).sort_values("transaction_count", ascending=False).head(50)
    st.dataframe(detail, use_container_width=True, hide_index=True)

with transaction_tab:
    st.subheader(f"Transaction analysis · {period_label()}")
    tx_scope = filtered_transactions()
    k1, k2, k3 = st.columns(3)
    k1.metric("Transactions", f"{total_transactions(tx_scope):,.0f}")
    k2.metric("Source Amount", money(total_amount(tx_scope)))
    k3.metric("Average Transaction Value", f"{(total_amount(tx_scope) / total_transactions(tx_scope)) if total_transactions(tx_scope) else 0:,.2f}")
    by_category = tx_scope.groupby("transaction_type", as_index=False).agg(transaction_count=("transaction_count", "sum"), transaction_amount=("transaction_amount", "sum")).sort_values("transaction_count", ascending=False)
    a, b = st.columns(2)
    with a:
        chart(by_category, "transaction_type", "transaction_count", "Transactions by category", horizontal=True, labels={"transaction_type": "Category", "transaction_count": "Transactions"})
    with b:
        chart(by_category, "transaction_type", "transaction_amount", "Transaction amount by category", horizontal=True, labels={"transaction_type": "Category", "transaction_amount": "Source amount units"})
    st.markdown("#### State performance")
    states_period = filter_frame(agg_tx, district=False).groupby("state", as_index=False).agg(transaction_count=("transaction_count", "sum"), transaction_amount=("transaction_amount", "sum")).sort_values("transaction_count", ascending=False)
    st.dataframe(states_period, use_container_width=True, hide_index=True)

with user_tab:
    st.subheader(f"User and merchant analysis · {period_label()}")
    st.markdown('<div class="note"><b>Scope:</b> Registered-user counts, device-brand-associated counts, and merchant-payment category totals are available. Merchant entities, app opens, and engagement measures are not present in the source.</div>', unsafe_allow_html=True)
    users_filtered = filter_frame(map_user)
    if not users_filtered.empty:
        latest_users_period = users_filtered[["year", "quarter"]].drop_duplicates().sort_values(["year", "quarter"]).iloc[-1]
        users_latest = latest_period(users_filtered)
        registered = float(users_latest.registered_users.sum())
        latest_label = f"{int(latest_users_period.year)} Q{int(latest_users_period.quarter)}"
    else:
        registered, latest_label = None, "No matching period"
    brands_filtered = latest_period(filter_frame(agg_user))
    user_count = float(brands_filtered.brand_user_count.sum()) if not brands_filtered.empty else None
    brand_share = float(brands_filtered.brand_share.mean() * 100) if not brands_filtered.empty else None
    if user_metric_choice == "Registered Users":
        selected_user_value, selected_user_label = registered, f"Registered Users · {latest_label}"
    elif user_metric_choice == "Brand User Count":
        selected_user_value, selected_user_label = user_count, "Brand-Associated Counts · latest visible period"
    else:
        selected_user_value, selected_user_label = brand_share, "Average Reported Brand Share · latest visible period"
    u1, u2, u3 = st.columns(3)
    selected_user_display = "—" if selected_user_value is None else f"{selected_user_value:.1f}%" if user_metric_choice == "Brand Share" else f"{selected_user_value:,.0f}"
    u1.metric(selected_user_label, selected_user_display)
    u2.metric(f"Registered Users · {latest_label}", "—" if registered is None else f"{registered:,.0f}")
    u3.metric("Brand-Associated Counts · latest visible period", "—" if user_count is None else f"{user_count:,.0f}")
    b1, b2 = st.columns(2)
    with b1:
        brand_by_count = brands_filtered.groupby("brand", as_index=False).brand_user_count.sum().sort_values("brand_user_count", ascending=False)
        chart(brand_by_count, "brand", "brand_user_count", "Device brand-associated counts", horizontal=True, labels={"brand": "Device brand", "brand_user_count": "Reported count"})
    with b2:
        merchant = filter_frame(agg_tx)
        merchant = merchant[merchant.transaction_type.eq("Merchant payments")]
        merchant_trend = merchant.groupby(["year", "quarter"], as_index=False).agg(transaction_count=("transaction_count", "sum"))
        if not merchant_trend.empty:
            merchant_trend["period"] = merchant_trend.year.astype(str) + " Q" + merchant_trend.quarter.astype(str)
            fig = px.line(merchant_trend, x="period", y="transaction_count", markers=True, title="Merchant payments category · transaction count", labels={"period": "Period", "transaction_count": "Transactions"}, color_discrete_sequence=[PURPLE])
            fig.update_layout(template="plotly_white", margin=dict(l=8, r=8, t=54, b=10), font_color=PLUM)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No merchant-payment rows match the current filters.")
    st.caption("Device-brand source coverage ends at 2022 Q1. User and brand counts show the latest visible period to avoid summing stock/count measures across quarters. Later brand periods are absent from the source, not zero.")

st.divider()
st.caption("PhonePe Pulse local dashboard · state/district geography shown as ranked data because boundary files were not supplied · generated from validated project CSVs")
