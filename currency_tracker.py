import streamlit as st
import requests
import pandas as pd
from datetime import date, timedelta

st.set_page_config(page_title="Currency Tracker", page_icon="💱", layout="wide")
st.title("💱 Currency Tracker")

BASE_URL = "https://api.frankfurter.app"

@st.cache_data(ttl=3600)
def get_currencies():
    response = requests.get(f"{BASE_URL}/currencies")
    return response.json()

currencies = get_currencies()
currency_codes = list(currencies.keys())

tab1, tab2, tab3 = st.tabs([
    "🔄 Currency Converter",
    "📈 Historical Trends",
    "📊 Side-by-Side Comparison"
])

# 1. Convert between multiple currencies using real-time exchange rates
with tab1:
    st.subheader("Real-Time Currency Converter")
    col1, col2, col3 = st.columns(3)

    with col1:
        amount = st.number_input("Amount", min_value=0.01, value=100.0, step=1.0)
    with col2:
        from_curr = st.selectbox("From Currency", currency_codes, index=currency_codes.index("USD"))
    with col3:
        to_curr = st.selectbox("To Currency", currency_codes, index=currency_codes.index("INR"))

    if st.button("Convert"):
        if from_curr == to_curr:
            st.success(f"{amount:,.2f} {from_curr} = {amount:,.2f} {to_curr}")
        else:
            res = requests.get(f"{BASE_URL}/latest", params={"amount": amount, "from": from_curr, "to": to_curr}).json()
            converted = res["rates"][to_curr]
            st.success(f"**{amount:,.2f} {from_curr}** = **{converted:,.2f} {to_curr}**")
            st.caption(f"Exchange Rate Date: {res['date']}")

# 2. Track historical exchange rate trends using interactive graphs
with tab2:
    st.subheader("Historical Exchange Rate Trends")
    col1, col2, col3 = st.columns(3)

    with col1:
        base_curr = st.selectbox("Base Currency", currency_codes, index=currency_codes.index("USD"), key="hist_base")
    with col2:
        target_curr = st.selectbox("Target Currency", currency_codes, index=currency_codes.index("INR"), key="hist_target")
    with col3:
        days = st.slider("Number of Days", min_value=7, max_value=365, value=30)

    if base_curr != target_curr:
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        hist_url = f"{BASE_URL}/{start_date}..{end_date}"
        hist_res = requests.get(hist_url, params={"from": base_curr, "to": target_curr}).json()

        rates_data = {dt: rate[target_curr] for dt, rate in hist_res["rates"].items()}
        df_hist = pd.DataFrame(list(rates_data.items()), columns=["Date", f"Rate ({target_curr})"])
        df_hist["Date"] = pd.to_datetime(df_hist["Date"])
        df_hist = df_hist.sort_values("Date").set_index("Date")

        st.line_chart(df_hist)
    else:
        st.warning("Please select two different currencies to view trends.")

# 3. Compare multiple currencies side by side
with tab3:
    st.subheader("Compare Multiple Currencies Side by Side")
    col1, col2 = st.columns([1, 2])

    with col1:
        comp_base = st.selectbox("Base Currency", currency_codes, index=currency_codes.index("USD"), key="comp_base")
        comp_amount = st.number_input("Base Amount", min_value=1.0, value=1.0, key="comp_amt")
    with col2:
        default_targets = [c for c in ["INR", "EUR", "GBP", "JPY", "AUD"] if c in currency_codes and c != comp_base]
        selected_targets = st.multiselect("Select Currencies to Compare", currency_codes, default=default_targets)

    if selected_targets:
        targets_str = ",".join([t for t in selected_targets if t != comp_base])
        if targets_str:
            comp_res = requests.get(f"{BASE_URL}/latest", params={"amount": comp_amount, "from": comp_base, "to": targets_str}).json()

            comp_list = [
                {
                    "Currency Code": code,
                    "Currency Name": currencies.get(code, code),
                    f"Value ({comp_amount} {comp_base})": rate
                }
                for code, rate in comp_res["rates"].items()
            ]
            df_comp = pd.DataFrame(comp_list)
            st.dataframe(df_comp, use_container_width=True, hide_index=True)
            st.bar_chart(df_comp.set_index("Currency Code")[f"Value ({comp_amount} {comp_base})"])
