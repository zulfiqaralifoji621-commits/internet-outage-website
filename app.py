import os
import socket
import sqlite3
import time
from datetime import datetime

import joblib
import pandas as pd
import plotly.express as px
import streamlit as st

# ============================================================
# NETGUARD AI — CLEAN EDITION
# Keeps the existing Random Forest model and SQLite history.
# ============================================================

st.set_page_config(
    page_title="NetGuard AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "netguard_history.db"
MODEL_PATH = "internet_outage_model.pkl"

# ----------------------------- STYLE -----------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #0b1220; color: #e8eef8; }
    [data-testid="stHeader"] { background: rgba(11,18,32,0.92); }
    [data-testid="stSidebar"] {
        background: #101b2d;
        border-right: 1px solid #22324a;
    }
    [data-testid="stSidebar"] * { color: #e8eef8; }
    .block-container { max-width: 1320px; padding-top: 2rem; padding-bottom: 2.5rem; }
    .brand {
        display:flex; align-items:center; gap:12px;
        padding: 8px 0 22px 0; border-bottom:1px solid #26364e;
        margin-bottom:22px;
    }
    .brand-icon {
        width:42px;height:42px;border-radius:13px;
        display:flex;align-items:center;justify-content:center;
        background:linear-gradient(135deg,#2563eb,#06b6d4);
        font-size:22px;
    }
    .brand-name { font-size:19px;font-weight:800;letter-spacing:.5px;color:#fff; }
    .brand-sub { font-size:11px;color:#91a4bf; margin-top:2px; }
    .eyebrow { color:#60a5fa; font-size:12px; font-weight:700; letter-spacing:1.8px; text-transform:uppercase; }
    .page-title { color:#f8fafc; font-size:32px; font-weight:800; margin:4px 0 3px 0; }
    .page-subtitle { color:#91a4bf; font-size:14px; margin-bottom:24px; }
    .hero {
        background:linear-gradient(115deg,#142b4d 0%,#123c62 55%,#075985 100%);
        border:1px solid #285078; border-radius:20px; padding:26px 30px;
        margin-bottom:22px;
    }
    .hero h1 { color:#fff; font-size:29px; margin:0 0 6px 0; font-weight:800; }
    .hero p { color:#c5d8ed; margin:0; font-size:14px; }
    div[data-testid="stMetric"] {
        background:#121f33; border:1px solid #263a56; padding:17px 18px;
        border-radius:15px;
    }
    div[data-testid="stMetricLabel"] { color:#9db0c9; }
    div[data-testid="stMetricValue"] { color:#f8fafc; }
    div[data-testid="stMetricDelta"] { color:#60a5fa; }
    .panel {
        background:#121f33; border:1px solid #263a56; border-radius:16px;
        padding:18px 20px; margin-bottom:14px;
    }
    .panel-label { color:#9db0c9; font-size:12px; text-transform:uppercase; letter-spacing:1px; }
    .panel-value { color:#f8fafc; font-size:24px; font-weight:800; margin-top:5px; }
    .muted { color:#91a4bf; font-size:13px; }
    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
        border-radius:10px; font-weight:700; min-height:42px;
    }
    .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
        background:linear-gradient(90deg,#2563eb,#0891b2); border:0;
    }
    div[data-testid="stDataFrame"] { border:1px solid #263a56; border-radius:12px; overflow:hidden; }
    hr { border-color:#26364e; }
    .footer { color:#647891; text-align:center; font-size:12px; padding-top:28px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------- DATABASE -----------------------------
def get_connection():
    return sqlite3.connect(DB_PATH, timeout=20)

def initialize_database():
    with get_connection() as conn:
        conn.execute(
            """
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
            """
        )

def save_record(
    ping=None,
    signal=None,
    packet_loss=None,
    prediction="Monitoring",
    source="Manual",
    latency=None,
    connection="Unknown",
):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO history
            (timestamp, ping, signal, packet_loss, prediction, source, latency, connection)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ping, signal, packet_loss, prediction, source, latency, connection,
            ),
        )

def get_history():
    with get_connection() as conn:
        return pd.read_sql_query("SELECT * FROM history ORDER BY id DESC", conn)

initialize_database()

# ----------------------------- MODEL -----------------------------
@st.cache_resource
def load_model():
    if os.path.exists(MODEL_PATH):
        return joblib.load(MODEL_PATH)
    return None

try:
    model = load_model()
    model_error = None
except Exception as exc:
    model = None
    model_error = str(exc)

# ----------------------------- CONNECTIVITY CHECK -----------------------------
def check_connection():
    """Checks connectivity from the machine running Streamlit, not the visitor's laptop."""
    host, port, attempts = "1.1.1.1", 53, 4
    successful = 0
    latencies = []

    for _ in range(attempts):
        start = time.perf_counter()
        try:
            with socket.create_connection((host, port), timeout=2):
                latencies.append((time.perf_counter() - start) * 1000)
                successful += 1
        except OSError:
            pass

    loss = ((attempts - successful) / attempts) * 100
    latency = sum(latencies) / len(latencies) if latencies else None
    status = "Connected" if successful else "Disconnected"
    return latency, loss, status

# ----------------------------- SIDEBAR -----------------------------
with st.sidebar:
    st.markdown(
        """
        <div class="brand">
            <div class="brand-icon">🛡️</div>
            <div><div class="brand-name">NETGUARD AI</div>
            <div class="brand-sub">INTERNET OUTAGE EARLY WARNING</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    page = st.radio(
        "WORKSPACE",
        ["Dashboard", "Live Monitor", "AI Prediction", "History"],
        label_visibility="visible",
    )
    st.divider()
    if model is not None:
        st.success("Random Forest model loaded")
    else:
        st.error("Random Forest model unavailable")
    st.caption("Model file: internet_outage_model.pkl")
    st.caption("Storage: local SQLite database")

# ----------------------------- HEADER -----------------------------
st.markdown(
    """
    <div class="hero">
        <div class="eyebrow">NETWORK INTELLIGENCE</div>
        <h1>Internet Outage Early Warning System</h1>
        <p>Monitor connectivity, analyze network measurements, and review Random Forest predictions.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ----------------------------- DASHBOARD -----------------------------
if page == "Dashboard":
    st.markdown('<div class="eyebrow">OVERVIEW</div><div class="page-title">Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">A clear view of your monitoring and prediction activity.</div>', unsafe_allow_html=True)

    history = get_history()
    total = len(history)
    warnings = int((history["prediction"] == "Outage Warning").sum()) if total else 0
    normal = int((history["prediction"] == "Normal Connection").sum()) if total else 0
    latest = history.iloc[0] if total else None
    latest_latency = (
        f"{float(latest['latency']):.1f} ms"
        if latest is not None and pd.notna(latest["latency"])
        else "—"
    )

    a, b, c, d = st.columns(4)
    a.metric("Total Records", f"{total:,}")
    b.metric("Outage Warnings", f"{warnings:,}")
    c.metric("Normal Results", f"{normal:,}")
    d.metric("Latest Latency", latest_latency)

    st.markdown("")
    left, right = st.columns([1.55, 1])
    with left:
        st.markdown("### Network performance")
        chart_data = history[history["latency"].notna()].sort_values("timestamp") if total else pd.DataFrame()
        if not chart_data.empty:
            fig = px.line(chart_data, x="timestamp", y="latency", markers=True)
            fig.update_traces(line=dict(width=3, color="#38bdf8"), marker=dict(size=6))
            fig.update_layout(
                template="plotly_dark", height=320, margin=dict(l=10, r=10, t=15, b=10),
                paper_bgcolor="#121f33", plot_bgcolor="#121f33",
                xaxis_title="", yaxis_title="Latency (ms)",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No monitoring measurements yet. Start Live Monitor to collect connectivity data.")

    with right:
        st.markdown("### Prediction summary")
        if warnings + normal:
            fig = px.pie(
                names=["Normal", "Outage warning"],
                values=[normal, warnings],
                hole=0.68,
                color_discrete_sequence=["#22c55e", "#f97316"],
            )
            fig.update_layout(
                template="plotly_dark", height=320, margin=dict(l=10, r=10, t=15, b=10),
                paper_bgcolor="#121f33", plot_bgcolor="#121f33",
                legend_title_text="",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Your AI prediction results will appear here.")

    st.markdown("### Recent activity")
    if total:
        columns = ["timestamp", "prediction", "source", "latency", "packet_loss", "connection"]
        visible = history[[col for col in columns if col in history.columns]].head(6)
        st.dataframe(visible, use_container_width=True, hide_index=True)
    else:
        st.caption("No records saved yet.")

# ----------------------------- LIVE MONITOR -----------------------------
elif page == "Live Monitor":
    st.markdown('<div class="eyebrow">CONNECTIVITY</div><div class="page-title">Live Monitor</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Check network reachability and collect latency measurements.</div>', unsafe_allow_html=True)
    st.info("Important: On Streamlit Cloud this checks the cloud server's connection, not the Wi-Fi connection of the person visiting this website.")

    if "monitoring_enabled" not in st.session_state:
        st.session_state.monitoring_enabled = False

    start_col, stop_col, _ = st.columns([1, 1, 3])
    with start_col:
        if st.button("▶ Start monitoring", type="primary", use_container_width=True):
            st.session_state.monitoring_enabled = True
    with stop_col:
        if st.button("■ Stop monitoring", use_container_width=True):
            st.session_state.monitoring_enabled = False

    if st.session_state.monitoring_enabled:
        @st.fragment(run_every="10s")
        def live_monitor():
            latency, loss, status = check_connection()
            save_record(
                packet_loss=loss,
                source="Cloud Connectivity",
                latency=latency,
                connection=status,
                prediction="Monitoring",
            )
            x, y, z = st.columns(3)
            x.metric("Connection", status)
            y.metric("Average latency", f"{latency:.1f} ms" if latency is not None else "Unavailable")
            z.metric("Failed checks", f"{loss:.0f}%")
            if status == "Connected":
                st.success("Connectivity check succeeded.")
            else:
                st.error("Connectivity check failed. The server could not reach the test endpoint.")
            st.caption(f"Last checked: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · Next check in about 10 seconds")
        live_monitor()
    else:
        st.warning("Monitoring is stopped. Select Start monitoring to begin.")

# ----------------------------- AI PREDICTION -----------------------------
elif page == "AI Prediction":
    st.markdown('<div class="eyebrow">MACHINE LEARNING</div><div class="page-title">AI Prediction</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Enter network measurements and analyze them with your existing Random Forest model.</div>', unsafe_allow_html=True)

    if model_error:
        st.error(f"Could not load the model: {model_error}")
    elif model is None:
        st.error(f"Model file not found. Add {MODEL_PATH} to the same GitHub repository as app.py.")
    else:
        with st.form("prediction_form"):
            p1, p2, p3 = st.columns(3)
            with p1:
                ping = st.number_input("Ping (ms)", min_value=0.0, max_value=2000.0, value=80.0, step=1.0)
            with p2:
                signal = st.number_input("Signal strength (dBm)", min_value=-120.0, max_value=0.0, value=-60.0, step=1.0)
            with p3:
                packet_loss = st.number_input("Packet loss (%)", min_value=0.0, max_value=100.0, value=5.0, step=0.5)
            submitted = st.form_submit_button("Analyze network", type="primary", use_container_width=True)

        if submitted:
            input_data = pd.DataFrame(
                [[ping, signal, packet_loss]],
                columns=["ping_ms", "signal_dbm", "packet_loss_pct"],
            )
            try:
                prediction = model.predict(input_data)[0]
                result = "Outage Warning" if prediction == 1 else "Normal Connection"
                if prediction == 1:
                    st.error("⚠️ Outage warning predicted")
                else:
                    st.success("✓ Normal connection predicted")

                if hasattr(model, "predict_proba"):
                    probabilities = model.predict_proba(input_data)[0]
                    labels = list(model.classes_)
                    if 1 in labels:
                        risk = float(probabilities[labels.index(1)]) * 100
                        st.metric("Model-estimated outage probability", f"{risk:.1f}%")

                save_record(
                    ping=ping, signal=signal, packet_loss=packet_loss,
                    prediction=result, source="Manual AI Prediction",
                )
                m1, m2, m3 = st.columns(3)
                m1.metric("Ping", f"{ping:g} ms")
                m2.metric("Signal strength", f"{signal:g} dBm")
                m3.metric("Packet loss", f"{packet_loss:g}%")
                st.caption("Prediction saved to history.")
            except Exception as exc:
                st.error(f"Prediction failed. Check that the model expects these three feature columns. Details: {exc}")

# ----------------------------- HISTORY -----------------------------
elif page == "History":
    st.markdown('<div class="eyebrow">RECORDS</div><div class="page-title">History</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Review and export saved predictions and monitoring checks.</div>', unsafe_allow_html=True)
    history = get_history()
    if not history.empty:
        st.caption(f"{len(history):,} records stored")
        st.dataframe(history, use_container_width=True, hide_index=True)
        csv_data = history.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download CSV",
            data=csv_data,
            file_name="netguard_history.csv",
            mime="text/csv",
        )
        with st.expander("Danger zone"):
            st.warning("This permanently clears all records in the local SQLite history database.")
            confirm = st.checkbox("I understand: delete all history records")
            if st.button("Clear history", disabled=not confirm):
                with get_connection() as conn:
                    conn.execute("DELETE FROM history")
                st.success("History cleared.")
                st.rerun()
    else:
        st.info("No history records are available yet.")

st.markdown('<div class="footer">NETGUARD AI · Internet Outage Early Warning System</div>', unsafe_allow_html=True)
