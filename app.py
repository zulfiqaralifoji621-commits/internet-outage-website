
import streamlit as st
import pandas as pd
import sqlite3
import joblib
import socket
import time
import os
from datetime import datetime
import plotly.express as px

# ==========================================
# NETGUARD AI - PROFESSIONAL EDITION
# ==========================================

st.set_page_config(
    page_title="NetGuard AI | Intelligence Center",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB_PATH = "netguard_history.db"
MODEL_PATH = "internet_outage_model.pkl"

# -------------------- DESIGN --------------------

st.markdown("""
<style>
.stApp {
    background: #f3f6fb;
    color: #172b4d;
}
.block-container {
    max-width: 1450px;
    padding-top: 1.5rem;
    padding-bottom: 3rem;
}
[data-testid="stSidebar"] {
    background: #101d35;
}
[data-testid="stSidebar"] * {
    color: white !important;
}
.hero {
    background: linear-gradient(120deg,#10294d,#1769aa);
    padding: 32px;
    border-radius: 18px;
    color: white;
    margin-bottom: 24px;
}
.hero h1 {
    color: white;
    font-size: 36px;
    font-weight: 800;
}
.hero p {
    color: #d6e8ff;
}
.section-title {
    color: #163b67;
    font-size: 22px;
    font-weight: 750;
    margin-top: 20px;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e2eaf4;
    padding: 18px;
    border-radius: 14px;
    box-shadow: 0 3px 12px rgba(20,50,90,.04);
}
.stButton button, .stDownloadButton button {
    border-radius: 9px;
    font-weight: 600;
}
.footer {
    text-align: center;
    color: #8191a7;
    padding: 25px;
}
</style>
""", unsafe_allow_html=True)

# -------------------- DATABASE --------------------

def get_connection():
    return sqlite3.connect(DB_PATH, timeout=20)

def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                ping REAL,
                signal REAL,
                packet_loss REAL,
                prediction TEXT,
                source TEXT,
                latency REAL,
                connection TEXT
            )
        """)

def save_record(
    ping=None,
    signal=None,
    packet_loss=None,
    prediction="Monitoring",
    source="Manual",
    latency=None,
    connection="Unknown"
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO history
            (timestamp,ping,signal,packet_loss,
             prediction,source,latency,connection)
            VALUES (?,?,?,?,?,?,?,?)
        """, (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ping, signal, packet_loss,
            prediction, source, latency, connection
        ))

def get_history():
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT * FROM history ORDER BY id DESC",
            conn
        )

initialize_database()

# -------------------- LOAD MODEL --------------------

@st.cache_resource
def load_model():
    if os.path.exists(MODEL_PATH):
        return joblib.load(MODEL_PATH)
    return None

try:
    model = load_model()
    model_error = None
except Exception as e:
    model = None
    model_error = str(e)

# -------------------- AUTOMATIC MONITOR --------------------

def check_connection():
    host = "1.1.1.1"
    port = 53
    attempts = 4
    successful = 0
    latencies = []

    for _ in range(attempts):
        start = time.perf_counter()

        try:
            with socket.create_connection(
                (host, port), timeout=2
            ):
                elapsed = (
                    time.perf_counter() - start
                ) * 1000

                latencies.append(elapsed)
                successful += 1

        except OSError:
            pass

    packet_loss = (
        (attempts - successful) / attempts
    ) * 100

    latency = (
        sum(latencies) / len(latencies)
        if latencies else None
    )

    status = (
        "Connected"
        if successful > 0
        else "Disconnected"
    )

    return latency, packet_loss, status

# -------------------- SIDEBAR --------------------

st.sidebar.markdown("## 🌐 NETGUARD AI")
st.sidebar.caption("Internet Intelligence Platform")

page = st.sidebar.radio(
    "MAIN MENU",
    [
        "Dashboard",
        "AI Prediction",
        "Live Monitoring",
        "Prediction History",
        "Network Analytics",
        "About System"
    ]
)

st.sidebar.divider()

st.sidebar.markdown("### 🤖 AI Engine")

if model:
    st.sidebar.success("Random Forest: Loaded")
else:
    st.sidebar.error("Model Not Loaded")

st.sidebar.markdown("### ⚙️ System")
st.sidebar.caption("Automatic monitoring interval: 10 seconds")
st.sidebar.caption("Database: SQLite")

# -------------------- HEADER --------------------

st.markdown("""
<div class="hero">
    <h1>🌐 NetGuard AI</h1>
    <h3>Internet Outage Early Warning System</h3>
    <p>
    Intelligent network analysis, machine learning
    predictions and automated connectivity monitoring.
    </p>
</div>
""", unsafe_allow_html=True)

# -------------------- DASHBOARD --------------------

if page == "Dashboard":

    st.markdown(
        '<div class="section-title">📊 Intelligence Dashboard</div>',
        unsafe_allow_html=True
    )

    history = get_history()

    total = len(history)

    warnings = (
        int((history["prediction"] == "Outage Warning").sum())
        if total else 0
    )

    normal = (
        int((history["prediction"] == "Normal Connection").sum())
        if total else 0
    )

    latest = history.iloc[0] if total else None

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Records", total)
    c2.metric("AI Warnings", warnings)
    c3.metric("Normal Predictions", normal)

    c4.metric(
        "Latest Latency",
        f"{latest['latency']:.1f} ms"
        if latest is not None
        and pd.notna(latest["latency"])
        else "N/A"
    )

    st.divider()

    left, right = st.columns([1.4, 1])

    with left:
        st.subheader("📈 Network Performance")

        if total and history["latency"].notna().any():

            chart_data = history[
                history["latency"].notna()
            ].sort_values("timestamp")

            fig = px.line(
                chart_data,
                x="timestamp",
                y="latency",
                markers=True,
                title="Connection Latency Trend",
                labels={
                    "timestamp": "Time",
                    "latency": "Latency (ms)"
                }
            )

            fig.update_layout(
                template="plotly_white",
                height=350
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No monitoring data available yet.")

    with right:
        st.subheader("🎯 AI Prediction Overview")

        if warnings + normal > 0:

            fig = px.pie(
                names=["Normal", "Warning"],
                values=[normal, warnings],
                hole=0.65
            )

            fig.update_layout(
                template="plotly_white",
                height=350
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("Run your first AI prediction.")

    st.subheader("🕘 Recent Activity")

    if total:
        st.dataframe(
            history.head(8),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("Your prediction history will appear here.")

# -------------------- AI PREDICTION --------------------

elif page == "AI Prediction":

    st.subheader("🧠 AI Prediction Center")

    if model_error:
        st.error(f"Model loading error: {model_error}")

    if model is None:
        st.warning(
            "Please add internet_outage_model.pkl "
            "to your GitHub repository."
        )

    else:

        st.write(
            "Enter network measurements to analyze "
            "the probability of an internet outage."
        )

        with st.form("ai_prediction_form"):

            c1, c2, c3 = st.columns(3)

            with c1:
                ping = st.number_input(
                    "Ping (ms)",
                    0.0, 2000.0, 80.0
                )

            with c2:
                signal = st.number_input(
                    "Signal Strength (dBm)",
                    -120.0, 0.0, -60.0
                )

            with c3:
                packet_loss = st.number_input(
                    "Packet Loss (%)",
                    0.0, 100.0, 5.0
                )

            submitted = st.form_submit_button(
                "🚀 Analyze Network"
            )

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

            result = (
                "Outage Warning"
                if prediction == 1
                else "Normal Connection"
            )

            if prediction == 1:
                st.error("⚠️ Outage Warning Detected")
            else:
                st.success("✅ Normal Connection")

            if hasattr(model, "predict_proba"):
                probabilities = model.predict_proba(
                    input_data
                )[0]

                class_labels = list(model.classes_)

                if 1 in class_labels:
                    risk = float(
                        probabilities[class_labels.index(1)]
                    ) * 100

                    st.metric(
                        "Model Estimated Outage Probability",
                        f"{risk:.1f}%"
                    )

            save_record(
                ping=ping,
                signal=signal,
                packet_loss=packet_loss,
                prediction=result,
                source="Manual AI Prediction"
            )

            st.success("Prediction saved to history.")

            a, b, c = st.columns(3)

            a.metric("Ping", f"{ping:g} ms")
            b.metric("Signal", f"{signal:g} dBm")
            c.metric("Packet Loss", f"{packet_loss:g}%")

# -------------------- LIVE MONITORING --------------------

elif page == "Live Monitoring":

    st.subheader("📡 Automatic Connectivity Monitoring")

    st.info(
        "This monitors the Streamlit Cloud server's "
        "connectivity, not your personal laptop's Wi-Fi."
    )

    if "monitoring_enabled" not in st.session_state:
        st.session_state.monitoring_enabled = False

    col1, col2 = st.columns(2)

    with col1:
        if st.button("▶ Start Monitoring"):
            st.session_state.monitoring_enabled = True

    with col2:
        if st.button("⏹ Stop Monitoring"):
            st.session_state.monitoring_enabled = False

    if st.session_state.monitoring_enabled:

        @st.fragment(run_every="10s")
        def live_monitor():

            latency, loss, status = check_connection()

            save_record(
                packet_loss=loss,
                source="Cloud Connectivity",
                latency=latency,
                connection=status
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Connection",
                status
            )

            c2.metric(
                "Latency",
                f"{latency:.1f} ms"
                if latency is not None else "N/A"
            )

            c3.metric(
                "Packet Loss",
                f"{loss:.1f}%"
            )

            if status == "Connected":
                st.success("Internet connectivity available.")
            else:
                st.error("Connectivity check failed.")

            st.caption(
                "Last updated: " +
                datetime.now().strftime("%H:%M:%S")
            )

        live_monitor()

    else:
        st.warning("Automatic monitoring is currently stopped.")

# -------------------- HISTORY --------------------

elif page == "Prediction History":

    st.subheader("📜 Prediction History")

    history = get_history()

    if not history.empty:

        st.write(f"Total records: {len(history)}")

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

        csv = history.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "📥 Download History CSV",
            csv,
            "netguard_history.csv",
            "text/csv"
        )

        if st.button("🗑️ Clear All History"):

            with get_connection() as conn:
                conn.execute("DELETE FROM history")

            st.success("History cleared.")
            st.rerun()

    else:
        st.info("No history records available.")

# -------------------- ANALYTICS --------------------

elif page == "Network Analytics":

    st.subheader("📊 Network Analytics")

    history = get_history()

    if not history.empty:

        valid = history[
            history["latency"].notna()
        ].copy()

        if not valid.empty:

            avg_latency = valid["latency"].mean()
            max_latency = valid["latency"].max()
            min_latency = valid["latency"].min()

            a, b, c = st.columns(3)

            a.metric("Average Latency", f"{avg_latency:.1f} ms")
            b.metric("Maximum Latency", f"{max_latency:.1f} ms")
            c.metric("Minimum Latency", f"{min_latency:.1f} ms")

            fig = px.line(
                valid.sort_values("timestamp"),
                x="timestamp",
                y="latency",
                title="Latency Analysis",
                markers=True
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            if "packet_loss" in valid.columns:

                fig2 = px.area(
                    valid.sort_values("timestamp"),
                    x="timestamp",
                    y="packet_loss",
                    title="Packet Loss Analysis"
                )

                st.plotly_chart(
                    fig2,
                    use_container_width=True
                )

        else:
            st.info("No automatic monitoring data yet.")

    else:
        st.info("Collect some data to view analytics.")

# -------------------- ABOUT --------------------

elif page == "About System":

    st.subheader("ℹ️ About NetGuard AI")

    st.markdown("""
    NetGuard AI is an academic machine learning
    platform designed to analyze network performance
    and predict possible internet outages.

    ### Core Technologies

    - Python
    - Streamlit
    - Random Forest
    - Scikit-learn
    - Pandas
    - Plotly
    - SQLite

    ### AI Model

    The existing trained Random Forest model is used
    without retraining or replacing it.

    ### Monitoring

    Automatic monitoring checks the cloud server's
    connectivity using TCP connection measurements.

    ### Data Storage

    SQLite stores prediction and monitoring history
    in a local database file.
    """)

# -------------------- FOOTER --------------------

st.markdown("""
<div class="footer">
    <b>NETGUARD AI</b><br>
    Intelligent Internet Outage Early Warning System<br>
    Professional Edition | Academic ML Project
</div>
""", unsafe_allow_html=True)
