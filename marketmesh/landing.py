"""One-screen landing page and topic dialogs for MarketMesh."""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st


@st.dialog("The network", width="small")
def _network_dialog() -> None:
    st.markdown(
        "Each selected company is a **vertex**. A line connects two companies "
        "when their historical daily returns meet the chosen correlation "
        "threshold. The result is a compact map of relationships in the data."
    )
    st.caption("A relationship in this graph does not imply that one company causes another to move.")


@st.dialog("Graph theory", width="medium")
def _graph_dialog() -> None:
    st.markdown(
        "MarketMesh uses graph theory to describe the network: **degree** counts "
        "a company's connections, **components** show separate groups, and "
        "**cycles** reveal closed paths. You can also inspect paths, matrices, "
        "Euler properties, and what changes when a vertex or edge is removed."
    )


@st.dialog("Rolling windows", width="medium")
def _windows_dialog() -> None:
    st.markdown(
        "A rolling window recalculates returns and correlations over a moving "
        "slice of the historical data. Comparing the resulting graphs shows "
        "how the network structure changes across periods. It is a historical "
        "comparison, not a forecast."
    )


@st.dialog("Discrete mathematics", width="large")
def _math_dialog() -> None:
    st.markdown(
        "The analyzer brings several discrete-math ideas together: graph "
        "representations and traversals, adjacency-matrix powers for walk "
        "counts, generating functions, recurrence relations, and modular "
        "arithmetic. Each lab includes examples so you can connect the math "
        "to the selected network."
    )
    st.markdown("**Explore:** Graph Analysis · Walks & Generating Functions · Recurrence Lab · Modular Cycle Analyzer · Stress Test")


@st.dialog("Historical data", width="medium")
def _data_dialog() -> None:
    st.markdown(
        "Start with the included historical dataset or choose the shorter NSE "
        "classroom sample. You can also upload CSV files containing `Date` and "
        "`Close` columns. MarketMesh demonstrates historical mathematical "
        "analysis; it does not provide stock forecasts or recommendations."
    )
    st.caption("Uploaded files override a dataset file when their filename matches the stock symbol.")


def render_landing(background_path: Path) -> None:
    """Render the viewport-sized entry screen and its explainer dialogs."""
    image = base64.b64encode(background_path.read_bytes()).decode("ascii")
    styles = f"""
    <style>
      [data-testid="stHeader"], [data-testid="stToolbar"], footer,
      [data-testid="stSidebar"], [data-testid="collapsedControl"] {{ display: none !important; }}
      [data-testid="stAppViewContainer"] {{
        height: 100vh; min-height: 100vh; overflow: hidden;
        background-color: #f7efe4;
        background-image: linear-gradient(180deg, rgba(250,244,236,.20), rgba(250,244,236,.03) 62%),
          url("data:image/jpeg;base64,{image}");
        background-size: cover; background-position: center bottom; background-repeat: no-repeat;
      }}
      [data-testid="stMain"] {{ height: 100vh; overflow: hidden; }}
      .main .block-container {{
        box-sizing: border-box; height: 100vh; max-width: none; overflow: hidden;
        padding: 2.3rem 5.2vw 1.2rem; display: flex; flex-direction: column;
      }}
      .main .block-container > div {{ flex: 1; }}
      .landing-brand {{ color: #152b50; font: 600 1.28rem Georgia, 'Times New Roman', serif; letter-spacing: .015em; }}
      .landing-brand-mark {{
        display: inline-block; width: 1.1rem; height: 1.1rem; margin-right: .55rem;
        vertical-align: -.10rem; border: 1.5px solid #183a70; border-radius: 50%;
        background: radial-gradient(circle at 50% 50%, #183a70 0 2px, transparent 2.5px),
          radial-gradient(circle at 20% 30%, #183a70 0 1.7px, transparent 2px),
          radial-gradient(circle at 80% 30%, #183a70 0 1.7px, transparent 2px),
          radial-gradient(circle at 25% 75%, #183a70 0 1.7px, transparent 2px),
          radial-gradient(circle at 75% 75%, #183a70 0 1.7px, transparent 2px);
      }}
      .landing-top-note {{ text-align: right; color: #6c7582; font: 500 .68rem 'Segoe UI', sans-serif; letter-spacing: .16em; padding-top: .45rem; }}
      .landing-kicker {{ color: #738096; text-transform: uppercase; letter-spacing: .18em; font: 600 .68rem 'Segoe UI', sans-serif; margin-bottom: 1.15rem; }}
      .landing-title {{ color: #10294f; font: 500 clamp(3rem, 5.2vw, 5.3rem)/.99 Georgia, 'Times New Roman', serif; letter-spacing: -.045em; margin: 0 0 1.2rem; }}
      .landing-copy {{ color: #505c6d; max-width: 39rem; font: 400 clamp(1rem, 1.35vw, 1.28rem)/1.62 'Segoe UI', sans-serif; margin: 0; }}
      .landing-section-title {{ color: #18335d; font: 500 1.35rem Georgia, 'Times New Roman', serif; margin: .25rem 0 .9rem; }}
      .landing-section-caption {{ color: #858b91; font: 500 .65rem 'Segoe UI', sans-serif; letter-spacing: .16em; text-transform: uppercase; margin: 0 0 .45rem; }}
      div[class*="st-key-landing_open"] button {{
        margin-top: 1.45rem; border: 1px solid #15376a; border-radius: 3px;
        background: #15376a; color: #fff8ed; padding: .75rem 1.3rem;
        font: 500 .9rem 'Segoe UI', sans-serif; letter-spacing: .025em;
        box-shadow: 0 8px 24px rgba(20,45,83,.12);
      }}
      div[class*="st-key-landing_open"] button:hover {{ background: #214b82; border-color: #214b82; color: white; }}
      div[class*="st-key-topic_"] button {{
        width: 100%; text-align: left; justify-content: space-between;
        min-height: 2.8rem; padding: .62rem .2rem; border: 0; border-bottom: 1px solid rgba(34,59,93,.18);
        border-radius: 0; background: transparent; color: #31435b;
        font: 400 1rem 'Segoe UI', sans-serif;
      }}
      div[class*="st-key-topic_"] button:hover {{ color: #0e4ca5; border-bottom-color: #1a55ad; background: rgba(255,255,255,.12); }}
      .landing-footnote {{ color: #667286; font: 400 .75rem/1.5 'Segoe UI', sans-serif; margin-top: auto; padding-top: .6rem; }}
      [data-testid="stDialog"] {{ border: 1px solid rgba(26,52,89,.14); border-radius: 8px; background: #fbf5ec; box-shadow: 0 20px 80px rgba(18,37,67,.22); }}
      [data-testid="stDialog"] [data-testid="stMarkdownContainer"] {{ color: #4e5d70; line-height: 1.7; }}
      [data-testid="stDialog"] h2 {{ font-family: Georgia, 'Times New Roman', serif; color: #142e54; }}
      @media (max-width: 900px) {{
        .main .block-container {{ padding: 1.6rem 4vw .9rem; }}
        .landing-title {{ font-size: clamp(2.5rem, 8vw, 4rem); }}
        .landing-section-title {{ font-size: 1.15rem; }}
        div[class*="st-key-topic_"] button {{ min-height: 2.4rem; font-size: .9rem; }}
      }}
      @media (max-height: 760px) {{
        .main .block-container {{ padding-top: 1.3rem; padding-bottom: .5rem; }}
        .landing-kicker {{ margin-bottom: .6rem; }}
        .landing-title {{ margin-bottom: .7rem; }}
        .landing-copy {{ line-height: 1.45; }}
        div[class*="st-key-landing_open"] button {{ margin-top: .8rem; padding: .55rem 1.1rem; }}
        div[class*="st-key-topic_"] button {{ min-height: 2.4rem; padding: .4rem .15rem; }}
      }}
      @media (max-width: 700px) {{
        [data-testid="stAppViewContainer"] {{ overflow: auto; background-position: center bottom; }}
        [data-testid="stMain"] {{ height: auto; min-height: 100vh; overflow: visible; }}
        .main .block-container {{ height: auto; min-height: 100vh; overflow: visible; }}
        .landing-top-note {{ font-size: .55rem; }}
        .landing-footnote {{ margin-top: 2rem; }}
      }}
    </style>
    """
    st.markdown(styles, unsafe_allow_html=True)

    brand, note = st.columns([1, 1])
    with brand:
        st.markdown('<div class="landing-brand"><span class="landing-brand-mark"></span>MarketMesh</div>', unsafe_allow_html=True)
    with note:
        st.markdown('<div class="landing-top-note">HISTORICAL MARKET NETWORKS · DISCRETE MATHEMATICS</div>', unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([1.32, .68], gap="large")
    with left:
        st.markdown(
            '<div class="landing-kicker">A visual guide to connected markets</div>'
            '<h1 class="landing-title">See the market<br>as a network.</h1>'
            '<p class="landing-copy">Explore how historical stock returns form relationships. '
            'Follow the connections with graph theory and discrete mathematics—'
            'clear patterns, careful context, no forecasts.</p>',
            unsafe_allow_html=True,
        )
        if st.button("Open the analyzer  →", type="primary", key="landing_open"):
            st.session_state["marketmesh_view"] = "analyzer"
            st.rerun()
        st.markdown('<div class="landing-footnote">An educational project using historical data. Relationships show correlation, not causation.</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="landing-section-caption">Inside MarketMesh</div><div class="landing-section-title">Explore the ideas</div>', unsafe_allow_html=True)
        topics = [
            ("The network", "topic_network", _network_dialog),
            ("Graph theory", "topic_graph", _graph_dialog),
            ("Rolling windows", "topic_windows", _windows_dialog),
            ("Discrete mathematics", "topic_math", _math_dialog),
            ("Historical data", "topic_data", _data_dialog),
        ]
        for label, key, dialog in topics:
            if st.button(f"{label}   ↗", key=key):
                dialog()

