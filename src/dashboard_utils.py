"""Shared functions for all dashboard pages."""
from pathlib import Path
import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px

PURPLES = ["#7C3AED", "#A78BFA", "#C4B5FD", "#5B21B6", "#DDD6FE", "#4C1D95"]
px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = PURPLES
px.defaults.color_continuous_scale = px.colors.sequential.Purples


def apply_style():
    """Purple card style shared by all pages (called once from app.py)."""
    st.markdown(
        """
        <style>
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: #FFFFFF;
            border: 1px solid #EDE9FE;
            border-radius: 18px;
            box-shadow: 0 4px 14px rgba(91, 33, 182, 0.08);
        }
        div[data-testid="stMetricValue"] { font-weight: 700; }
        h1 { font-weight: 800; }
        </style>
        """,
        unsafe_allow_html=True,
    )
DB_FILE = Path(__file__).resolve().parent.parent / "database" / "retail.db"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@st.cache_data(show_spinner="Reading SQLite3 database...")
def query(sql):
    """Run a SQL query and return a DataFrame."""
    conn = sqlite3.connect(DB_FILE)
    result = pd.read_sql_query(sql, conn)
    conn.close()
    return result


@st.cache_resource(show_spinner="Loading transactions from SQLite3...")
def load_transactions():
    """Product sales and cancellations/returns (loaded once, then reused)."""
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query(
        """SELECT invoice, stock_code, product_name, quantity, total_sales,
                  invoice_date, year, month, day_of_week, hour,
                  transaction_status, customer_id, country
           FROM v_sales
           WHERE item_type = 'Product'
             AND transaction_status IN ('Sale', 'Cancellation/Return')""",
        conn, parse_dates=["invoice_date"])
    conn.close()
    return df


def sidebar_filters():
    """Draw the filters. An empty filter means 'all'."""
    df = load_transactions()
    st.sidebar.header("Filters")
    st.sidebar.multiselect("Year", sorted(df["year"].unique().tolist()), key="f_year")
    st.sidebar.multiselect("Month", list(range(1, 13)), key="f_month",
                           format_func=lambda m: MONTHS[m - 1])
    st.sidebar.multiselect("Country", sorted(df["country"].unique().tolist()), key="f_country")
    st.sidebar.multiselect("Product", sorted(df["product_name"].unique().tolist()), key="f_product")
    st.sidebar.caption("Data: December 2009 to 9 December 2011. Values in GBP.")


def get_data():
    """Return the transactions that match the selected filters."""
    df = load_transactions()
    mask = pd.Series(True, index=df.index)
    for key, column in [("f_year", "year"), ("f_month", "month"),
                        ("f_country", "country"), ("f_product", "product_name")]:
        selected = st.session_state.get(key)
        if selected:
            mask &= df[column].isin(selected)
    data = df[mask]
    if data.empty:
        st.warning("No data for the selected filters.")
        st.stop()
    return data


def split(data):
    sales = data[data["transaction_status"] == "Sale"]
    returns = data[data["transaction_status"] == "Cancellation/Return"]
    return sales, returns


def kpis(data):
    """One definition of every KPI, used by all pages."""
    sales, returns = split(data)
    gross = sales["total_sales"].sum()
    cancelled = returns["total_sales"].sum()
    orders = sales["invoice"].nunique()
    return {
        "gross": gross,
        "cancelled": cancelled,
        "net": gross + cancelled,
        "orders": orders,
        "customers": sales["customer_id"].nunique(),
        "aov": gross / orders if orders else 0,
    }


def show_kpis(data):
    k = kpis(data)
    row1 = st.columns(3)
    row1[0].metric("Gross Sales", f"£{k['gross']:,.0f}")
    row1[1].metric("Cancellations / Returns", f"-£{abs(k['cancelled']):,.0f}")
    row1[2].metric("Net Sales", f"£{k['net']:,.0f}")
    row2 = st.columns(3)
    row2[0].metric("Total Orders", f"{k['orders']:,}")
    row2[1].metric("Identified Customers", f"{k['customers']:,}")
    row2[2].metric("Average Order Value", f"£{k['aov']:,.2f}")


def monthly_net(data):
    month = data["invoice_date"].dt.strftime("%Y-%m").rename("period")
    return data.groupby(month)["total_sales"].sum().rename("net_sales").reset_index()


def plot(figure):
    st.plotly_chart(figure, width="stretch")


def table(frame):
    st.dataframe(frame, hide_index=True, width="stretch")