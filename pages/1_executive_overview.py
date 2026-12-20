
import pandas as pd
import plotly.express as px
import streamlit as st
from src.dashboard_utils import get_data, plot

INCOMPLETE_MONTH = pd.Timestamp("2011-12-01")  # data ends on 9 Dec 2011


def gbp(value):
    return f"£{value:,.0f}"


def describe_filter(key):
    value = st.session_state.get(key)
    if value is None:
        return "All"
    if isinstance(value, str):
        return value if value not in ("", "All") else "All"
    if isinstance(value, (list, tuple, set)):
        return ", ".join(map(str, value)) if len(value) > 0 else "All"
    return str(value)


def kpi_values(df):
    sales = df[df["transaction_status"] == "Sale"]
    gross = sales["total_sales"].sum()
    orders = sales["invoice"].nunique()
    return {
        "net": df["total_sales"].sum(),
        "orders": orders,
        "aov": gross / orders if orders else 0.0,
        "customers": df["customer_id"].nunique(),
    }


st.title("Executive Overview")
data = get_data()
if data.empty:
    st.warning("No data matches the selected filters.")
    st.stop()

# ---- Row 1: applied filters ----
filters = {"Year": "f_year", "Month": "f_month", "Country": "f_country", "Product": "f_product"}
st.caption("Applied filters:  " + "  |  ".join(
    f"**{name}**: {describe_filter(key)}" for name, key in filters.items()))

# ---- Monthly figures used by the cards and charts ----
data = data.assign(month=data["invoice_date"].dt.to_period("M").dt.to_timestamp())
monthly = pd.DataFrame(
    [{"month": m, **kpi_values(g)} for m, g in data.groupby("month")]
).sort_values("month")
complete = monthly[monthly["month"] != INCOMPLETE_MONTH]
total = kpi_values(data)


def change_text(column, fmt):
    if len(complete) < 2:
        return None
    last, prev = complete[column].iloc[-1], complete[column].iloc[-2]
    if not prev:
        return None
    pct = (last / prev - 1) * 100
    return f"Last full month ({complete['month'].iloc[-1]:%b %Y}): {fmt(last)} ({pct:+.1f}% vs previous month)"


# ---- Row 2: KPI cards ----
cards = [
    ("Net Sales", gbp(total["net"]), "net", gbp),
    ("Orders", f"{total['orders']:,}", "orders", lambda v: f"{v:,.0f}"),
    ("Average Order Value", f"£{total['aov']:,.2f}", "aov", lambda v: f"£{v:,.2f}"),
    ("Customers", f"{total['customers']:,}", "customers", lambda v: f"{v:,.0f}"),
]
for col, (label, value_text, column, fmt) in zip(st.columns(4), cards):
    with col, st.container(border=True):
        series = complete[column].tolist()
        try:
            st.metric(label, value_text, chart_data=series if len(series) > 1 else None,
                      chart_type="area")
        except TypeError:
            st.metric(label, value_text)
        note = change_text(column, fmt)
        if note:
            st.caption(note)
st.caption("How to read: the big number covers the filtered period. The small chart shows the "
           "monthly trend. The line below compares the latest full month with the month before.")

# ---- Row 3: trend and country share ----
left, right = st.columns([3, 2])
with left:
    with st.container(border=True):
        plot(px.line(monthly, x="month", y="net", markers=True,
                     title="When do we sell? (Monthly Net Sales)",
                     labels={"month": "Month", "net": "Net Sales (GBP)"}))
        st.caption("How to read: peaks show the busiest months. December 2011 is incomplete.")
with right:
    with st.container(border=True):
        by_country = data.groupby("country")["total_sales"].sum()
        by_country = by_country[by_country > 0].sort_values(ascending=False)
        top_countries = by_country.head(5)
        other = by_country.iloc[5:].sum()
        if other > 0:
            top_countries = pd.concat([top_countries, pd.Series({"Other countries": other})])
        donut = pd.DataFrame({"country": top_countries.index, "net_sales": top_countries.values})
        plot(px.pie(donut, names="country", values="net_sales", hole=0.55,
                    title="Where do we sell? (Net Sales Share)"))
        st.caption("How to read: each slice is a country's share of net sales.")

# ---- Row 4: top products and key takeaways ----
left, right = st.columns([3, 2])
with left:
    with st.container(border=True):
        top = data.groupby("product_name")["total_sales"].sum().nlargest(5).reset_index()
        plot(px.bar(top, x="total_sales", y="product_name", orientation="h",
                    title="What sells most? (Top 5 Products)",
                    labels={"total_sales": "Net Sales (GBP)", "product_name": ""})
             .update_yaxes(autorange="reversed"))
        st.caption("How to read: longer bars mean higher net sales.")
with right:
    with st.container(border=True):
        st.subheader("Key takeaways")
        net = total["net"]
        if net > 0 and len(by_country) > 0:
            st.markdown(f"**Market:** {by_country.index[0]} brings "
                        f"{by_country.iloc[0] / net * 100:.1f}% of net sales.")
        if len(complete) > 0:
            best = complete.loc[complete["net"].idxmax()]
            st.markdown(f"**Best month:** {best['month']:%B %Y} with {gbp(best['net'])}.")
        sales = data[data["transaction_status"] == "Sale"]["total_sales"].sum()
        returns = data[data["transaction_status"] != "Sale"]["total_sales"].sum()
        if sales > 0:
            st.markdown(f"**Returns:** cancellations and returns remove "
                        f"{abs(returns) / sales * 100:.2f}% of gross sales.")

st.caption("Product sales only. Postage, fees and adjustments are excluded. "
           "December 2011 is incomplete.")