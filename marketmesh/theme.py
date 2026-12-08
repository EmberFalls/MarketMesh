"""Shared MarketMesh styling for the interactive analyzer."""

from __future__ import annotations

import streamlit as st


def apply_analyzer_theme() -> None:
    """Carry the landing page's warm paper and blue ink into the analyzer."""
    st.markdown(
        """
        <style>
          [data-testid="stAppViewContainer"] {
            background-color:#f5f1e8;
            background-image:
              radial-gradient(ellipse at 8% 0%, rgba(255,251,242,.94), transparent 48%),
              radial-gradient(ellipse at 92% 12%, rgba(195,218,244,.55), transparent 38%),
              radial-gradient(ellipse at 76% 78%, rgba(63,119,193,.12), transparent 45%),
              linear-gradient(145deg,#f6f0e4 0%,#e9f0f7 56%,#c8dcf1 100%);
          }
          [data-testid="stMain"] { background:transparent; }
          .stApp { color:#334b68 !important; }
          .main .block-container { max-width:1540px; padding-top:1.35rem; padding-bottom:3rem; }
          [data-testid="stSidebar"] > div:first-child {
            background:linear-gradient(165deg,rgba(255,251,243,.90),rgba(226,237,249,.86));
            border-right:1px solid rgba(29,63,108,.12);
          }
          [data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,
          [data-testid="stSidebar"] h3,.main h1,.main h2,.main h3 {
            color:#173762 !important;
          }
          .main h1,.main h2,.main h3 { font-family:Georgia,'Times New Roman',serif !important; }
          .main [data-testid="stMarkdownContainer"],
          .main [data-testid="stMarkdownContainer"] p,
          .main [data-testid="stCaptionContainer"],
          .main label,
          [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
          [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
          [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
          [data-testid="stSidebar"] label {
            color:#3d536e !important;
          }
          div[data-testid="stMetric"] {
            padding:.75rem .9rem; border:1px solid rgba(39,79,130,.13);
            background:linear-gradient(140deg,rgba(255,252,245,.75),rgba(235,243,252,.55));
            border-radius:4px; box-shadow:0 5px 18px rgba(24,57,99,.045);
          }
          div[data-testid="stMetric"] [data-testid="stMetricLabel"],
          div[data-testid="stMetric"] [data-testid="stMetricLabel"] *,
          div[data-testid="stMetric"] [data-testid="stMetricValue"],
          div[data-testid="stMetric"] [data-testid="stMetricValue"] *,
          div[data-testid="stMetric"] [data-testid="stMetricDelta"],
          div[data-testid="stMetric"] [data-testid="stMetricDelta"] * {
            color:#28466b !important;
          }
          .main [data-testid="stExpander"] {
            border-color:rgba(39,79,130,.17); background:rgba(255,252,245,.45);
            border-radius:4px;
          }
          [data-testid="stSidebar"] input,[data-testid="stSidebar"] textarea,
          [data-testid="stSidebar"] [data-baseweb="select"] div,
          [data-testid="stSidebar"] [data-baseweb="input"] > div {
            background-color:rgba(255,253,248,.93) !important;
            color:#213b60 !important;
            border-color:rgba(39,79,130,.24) !important;
          }
          [data-testid="stSidebar"] input::placeholder { color:#73819a !important; }
          [data-testid="stSidebar"] [data-baseweb="tag"],
          [data-testid="stSidebar"] [data-baseweb="tag"] * { color:#fffaf0 !important; background:#285999 !important; }
          [data-testid="stSidebar"] [data-testid="stFileUploader"] section {
            background:rgba(255,251,243,.82); border:1px solid rgba(39,79,130,.2);
          }
          [data-testid="stSidebar"] button:not([kind="primary"]) {
            color:#183a6a; background:rgba(255,251,243,.55); border:1px solid rgba(39,79,130,.25);
          }
          [data-testid="stSidebar"] button[kind="primary"],
          .main button[kind="primary"] {
            background:#17427e; border-color:#17427e; color:#fff9ef;
          }
          [data-testid="stSidebar"] button[kind="primary"]:hover,
          .main button[kind="primary"]:hover {
            background:#245995; border-color:#245995;
          }
          [data-testid="stDataFrame"], [data-testid="stTable"] {
            border:1px solid rgba(39,79,130,.14); border-radius:4px; overflow:hidden;
          }
          .main [data-testid="stAlert"] { border-radius:4px; }
          @media(max-width:700px) {
            .main .block-container { padding:1rem 1rem 2.2rem; }
            .main [data-testid="stMetric"] { padding:.55rem .65rem; }
          }
        </style>
        """,
        unsafe_allow_html=True,
    )
