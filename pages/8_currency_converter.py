from datetime import date

import requests
import streamlit as st

API_URL = "https://api.frankfurter.dev/v1"


@st.cache_data(ttl=3600, show_spinner="Fetching exchange rate...")
def get_rate(rate_date):
    """Return (rate, actual_date) for 1 EUR in MYR. rate_date is 'latest' or YYYY-MM-DD."""
    response = requests.get(f"{API_URL}/{rate_date}",
                            params={"base": "EUR", "symbols": "MYR"}, timeout=15)
    response.raise_for_status()
    payload = response.json()
    return payload["rates"]["MYR"], payload["date"]


st.title("Currency Converter: EUR to MYR")
st.write("Convert euro (EUR) to Malaysian ringgit (RM) using European Central Bank "
         "reference rates from the Frankfurter API.")

with st.container(border=True):
    amount = st.number_input("Amount in euro (EUR)", min_value=0.0, value=100.0,
                             step=10.0, format="%.2f")
    mode = st.radio("Exchange rate", ["Latest rate", "Historical date"], horizontal=True)
    if mode == "Latest rate":
        rate_key = "latest"
    else:
        chosen = st.date_input("Date", value=date(2011, 12, 9),
                               min_value=date(1999, 1, 4), max_value=date.today())
        rate_key = chosen.isoformat()

    try:
        rate, rate_date = get_rate(rate_key)
    except (requests.RequestException, KeyError, ValueError) as error:
        st.error(f"Could not get the exchange rate. Check your internet connection. ({error})")
        st.stop()

    st.metric("Converted amount", f"RM {amount * rate:,.2f}")
    st.caption(f"1 EUR = {rate:.4f} MYR  |  Rate date: {rate_date}  |  "
               "Source: ECB reference rates via Frankfurter")

st.caption("Reference rates only. Banks and money changers apply their own rates and fees. "
           "On weekends and holidays the API returns the last available business day.")