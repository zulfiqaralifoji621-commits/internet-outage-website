import os
import re
import sys
import time
import sqlite3
import platform
import subprocess
from datetime import datetime

import joblib
import pandas as pd
import streamlit as st
import plotly.express as px

APP_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(APP_DIR, "internet_outage_model.pkl")
DB_PATH = os.path.join(APP_DIR, "netguard_history.db")
LOGO_PATH = os.path.join(APP_DIR, "netguard_logo.png")
PING_HOST = "1.1.1.1"
FEATURES = ["ping_ms", "signal_dbm", "packet_loss_pct"]

st.set_page_config(
    page_title="NetGuard AI | Internet Outage Early Warning",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Light, colorful visual system
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: Inter, sans-serif; }
.stApp {
  background:
    radial-gradient(circle at 5% 0%, rgba(191,219,254,.55), transparent 28%),
    radial-gradient(circle at 95% 8%, rgba(204,251,241,.55), transparent 26%),
    linear-gradient(135deg, #f8fbff 0%, #f0f7ff 48%, #f4fbfa 100%);
  color: #17345c;
}
[data-testid="stHeader"] { background: rgba(248,251,255,.82); }
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #ffffff 0%, #edf6ff 100%);
  border-right: 1px solid #dce9f6;
}
.block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1440px; }
h1,h2,h3 { color: #15365f !important; letter-spacing: -.03em; }
p, label, .stMarkdown { color: #425b78; }
.ng-hero {
  padding: 24px 28px; border-radius: 24px;
  background: linear-gradient(115deg, #ffffff 0%, #eaf4ff 55%, #e8fbf7 100%);
  border: 1px solid #d8e8f7; box-shadow: 0 12px 35px rgba(38,91,145,.08);
  margin-bottom: 18px;
}
.ng-eyebrow { color:#168a9a; font-size: .78rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase; }
.ng-title { font-size: clamp(1.7rem, 3vw, 2.55rem); font-weight:800; color:#12345b; line-height:1.1; margin:.35rem 0; }
.ng-sub { color:#59718e; font-size: .98rem; }
.metric-card {
  background: rgba(255,255,255,.92); border:1px solid #dce9f6; border-radius:18px;
  padding:18px 19px; box-shadow:0 8px 24px rgba(37,83,128,.06); min-height:112px;
}
.metric-label { color:#71839a; font-size:.82rem; font-weight:700; }
.metric-value { color:#15365f; font-size:1.8rem; font-weight:800; margin-top:6px; }
.metric-note { color:#7b8da2; font-size:.78rem; margin-top:2px; }
.section-card {
  background:rgba(255,255,255,.9); border:1px solid #dce9f6; border-radius:20px;
  padding:18px 20px; box-shadow:0 8px 24px rgba(37,83,128,.05); margin-bottom:14px;
}
div.stButton > button, div.stDownloadButton > button {
  border-radius:12px; border:0; font-weight:700; min-height:2.7rem;
  background:linear-gradient(100deg,#1769d2,#13a6a0); color:white;
  box-shadow:0 7px 18px rgba(23,105,210,.17);
}
div.stButton > button:hover, div.stDownloadButton > button:hover {
  color:white; border:0; filter:brightness(1.04); transform:translateY(-1px);
}
.stTextInput input, .stNumberInput input, [data-baseweb="select"] > div {
  border-radius:11px !important; background:#fff !important;
}
[data-testid="stMetric"] {
  background:white; border:1px solid #dce9f6; padding:14px 16px;
  border-radius:16px; box-shadow:0 6px 18px rgba(37,83,128,.05);
}
hr { border-color:#deebf6; }
footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)

def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                checked_at TEXT NOT NULL,
                ping_ms REAL,
                signal_dbm REAL,
