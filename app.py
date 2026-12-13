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
