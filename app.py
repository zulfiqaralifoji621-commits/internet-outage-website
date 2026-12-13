
import streamlit as st
import pandas as pd
import joblib

st.set_page_config(
    page_title="NetGuard AI",
    page_icon="🌐",
    layout="wide"
)

# Load ML Model
@st.cache_resource
def load_model():
    return joblib.load("internet_outage_model.pkl")

model = load_model()

# Initialize Prediction History
if "prediction_history" not in st.session_state:
    st.session_state.prediction_history = []

# CSS Design
st.markdown("""
<style>
.stApp {
    background-color: #f4f8fc;
}
.block-container {
    max-width: 1150px;
    padding-top: 2rem;
}
.hero {
    background: linear-gradient(120deg, #e5f1ff, #ffffff);
    padding: 30px;
    border-radius: 18px;
    border: 1px solid #d8e8fa;
}
.hero h1 {
    color: #123d70;
    font-size: 38px;
}
.info-card {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #e0eaf5;
    min-height: 115px;
}
.info-card h3 {
    color: #52677f;
    font-size: 14px;
}
.info-card p {
    color: #123d70;
    font-size: 23px;
    font-weight: bold;
}
.stButton > button {
    background: #1769aa;
    color: white;
    border-radius: 9px;
    width: 100%;
}
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="hero">
<h1>🌐 NetGuard AI</h1>
<h3>Internet Outage Early Warning System</h3>
<p>An intelligent machine learning system for predicting possible internet outages.</p>
</div>
""", unsafe_allow_html=True)

# System Overview
st.subheader("📊 System Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="info-card">
    <h3>🤖 Machine Learning</h3>
    <p>Random Forest</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="info-card">
    <h3>📡 Input Parameters</h3>
    <p>3 Features</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="info-card">
    <h3>🎯 Main Purpose</h3>
    <p>Outage Prediction</p>
    </div>
    """, unsafe_allow_html=True)

# Internet Test
st.write("")
st.subheader("🛠️ Internet Connection Test")

with st.form("prediction_form"):

    col1, col2, col3 = st.columns(3)

    with col1:
        ping = st.number_input(
            "Ping (ms)",
            min_value=0.0,
            max_value=2000.0,
            value=80.0
        )

    with col2:
        signal = st.number_input(
            "Signal Strength (dBm)",
            min_value=-120.0,
            max_value=0.0,
            value=-60.0
        )

    with col3:
        packet_loss = st.number_input(
            "Packet Loss (%)",
            min_value=0.0,
            max_value=100.0,
            value=5.0
        )

    submitted = st.form_submit_button(
        "🔍 Predict Internet Status"
    )

# Prediction
if submitted:

    input_data = pd.DataFrame(
        [[ping, signal, packet_loss]],
        columns=[
            "ping_ms",
            "signal_dbm",
            "packet_loss_pct"
        ]
    )

    prediction = model.predict(input_data)[0]

    if prediction == 1:
        result = "Outage Warning"
        st.error("⚠️ Warning! Internet Outage may happen.")
    else:
        result = "Normal Connection"
        st.success("✅ Internet connection appears normal.")

    # Save History
    history_record = {
        "Time": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Ping (ms)": ping,
        "Signal (dBm)": signal,
        "Packet Loss (%)": packet_loss,
        "Prediction": result
    }

    st.session_state.prediction_history.append(history_record)

    st.subheader("📋 Your Entered Test Values")

    c1, c2, c3 = st.columns(3)

    c1.metric("Ping", f"{ping:g} ms")
    c2.metric("Signal", f"{signal:g} dBm")
    c3.metric("Packet Loss", f"{packet_loss:g}%")

# Prediction History
st.divider()

st.subheader("📜 Prediction History")

if st.session_state.prediction_history:

    history_df = pd.DataFrame(
        st.session_state.prediction_history
    )

    st.dataframe(
        history_df,
        use_container_width=True,
        hide_index=True
    )

    # Download History
    csv_data = history_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="📥 Download History (CSV)",
        data=csv_data,
        file_name="netguard_prediction_history.csv",
        mime="text/csv"
    )

    # Clear History
    if st.button("🗑️ Clear History"):
        st.session_state.prediction_history = []
        st.rerun()

else:
    st.info(
        "No prediction history available yet. "
        "Run your first prediction!"
    )

# How It Works
st.divider()

st.subheader("💡 How Does It Work?")

st.markdown("""
1. Enter your internet connection measurements.
2. The system receives Ping, Signal Strength and Packet Loss.
3. The trained Random Forest model analyzes these values.
4. The website displays the prediction result.
5. Every prediction is added to the History section.
""")

# About Project
with st.expander("ℹ️ About This Project"):
    st.write("""
    NetGuard AI is an academic machine learning project
    designed to predict possible internet outages.

    The model was trained using a synthetic sample dataset.
    This website uses manually entered test values and
    does not directly monitor a real router.
    """)

# Technologies
with st.expander("⚙️ Technologies Used"):
    st.write("""
    - Python
    - Streamlit
    - Pandas
    - Scikit-learn
    - Random Forest
    - Joblib
    """)

st.divider()

st.markdown("""
<center>
<b>NetGuard AI</b><br>
Internet Outage Early Warning System<br>
Academic Machine Learning Project
</center>
""", unsafe_allow_html=True)
