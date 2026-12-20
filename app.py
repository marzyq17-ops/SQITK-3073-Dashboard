"""Main file of the dashboard. Run: python -m streamlit run app.py"""
import streamlit as st
from src.dashboard_utils import DB_FILE, sidebar_filters
from src.ensure_db import ensure_db
from src.dashboard_utils import DB_FILE, apply_style, sidebar_filters

st.set_page_config(page_title="Sales Performance Dashboard", layout="wide")
apply_style()
ensure_db()

if not DB_FILE.exists():
    st.error("database/retail.db not found. Run the Phase 4 script first.")
    st.stop()
page = st.navigation([
    st.Page("pages/1_executive_overview.py", title="Executive Overview", default=True),
    st.Page("pages/2_sales_analysis.py", title="Sales Analysis"),
    st.Page("pages/3_product_analysis.py", title="Product Analysis"),
    st.Page("pages/4_customer_analysis.py", title="Customer Analysis"),
    st.Page("pages/5_country_analysis.py", title="Country Analysis"),
    st.Page("pages/6_sales_forecasting.py", title="Sales Forecasting"),
    st.Page("pages/7_data_quality_insights.py", title="Data Quality and Insights"),
    st.Page("pages/8_currency_converter.py", title="Currency Converter"),
])
sidebar_filters()
page.run()