
import streamlit as st
import pandas as pd
import joblib

st.set_page_config(page_title="Internet Outage Warning", page_icon="🌐")

st.title("🌐 Internet Outage Early Warning System")
st.write("Check whether your internet connection may face an outage.")

ping = st.number_input("Ping (ms)", min_value=0.0, value=80.0)
signal = st.number_input("Signal Strength (dBm)", min_value=-120.0, max_value=0.0, value=-60.0)
packet_loss = st.number_input("Packet Loss (%)", min_value=0.0, max_value=100.0, value=5.0)

if st.button("Predict"):
    try:
        model = joblib.load("internet_outage_model.pkl")

        new_data = pd.DataFrame({
            "ping_ms": [ping],
            "signal_dbm": [signal],
            "packet_loss_pct": [packet_loss]
        })

        prediction = model.predict(new_data)

        if prediction[0] == 1:
            st.error("⚠️ Warning! Internet Outage may happen.")
        else:
            st.success("✅ Internet Connection is Normal.")

    except FileNotFoundError:
        st.error("Model file not found. Please upload internet_outage_model.pkl.")
