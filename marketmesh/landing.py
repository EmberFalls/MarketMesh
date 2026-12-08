"""Single-screen MarketMesh landing page and continuous explainer modal."""

from __future__ import annotations

import base64
import html
import json
from pathlib import Path

import streamlit as st


TOPICS = {
    "network": {
        "title": "The network",
        "sections": [
            ("overview", "A map of market relationships", "MarketMesh turns a selected set of stocks into a network. Each company is a vertex, and an edge connects two companies when their historical daily returns meet the chosen correlation threshold. The result is a visual snapshot of relationships in the selected data."),
            ("vertices", "Vertices: the companies", "Every selected stock is represented by one vertex. A vertex stays in the graph even when it has no qualifying relationships, so isolated companies remain visible and count toward the network's components."),
            ("edges", "Edges: measured relationships", "An edge records that a pair of return series passed the current rule. By default, the rule uses positive correlation at or above the threshold. Strong negative relationships can be included from the analyzer controls."),
            ("correlation", "Correlation is not causation", "Correlation measures how two return series moved together over the chosen period. It does not show that one company caused the other to move, and it can change when the dates, data, or threshold change."),
        ],
    },
    "graph": {
        "title": "Graph theory",
        "sections": [
            ("overview", "A few ways to read a graph", "Graph theory gives us a language for describing connected systems. MarketMesh applies that language to the stock network, with each measure recalculated for the graph you build."),
            ("degree", "Degree and centrality", "A vertex's degree is the number of edges attached to it. Comparing degrees helps identify stocks with many qualifying relationships in this particular network; it is not a measure of company quality or investment value."),
            ("components", "Connected components", "A component is a group in which every vertex can reach every other vertex by following edges. Separate components show that the current threshold divides the selected stocks into disconnected groups."),
            ("paths", "Paths and traversal", "A path is a sequence of adjacent vertices. Breadth-first and depth-first searches explore which vertices are reachable from a chosen starting stock and provide a practical way to inspect the network."),
            ("cycles", "Cycles and Euler properties", "A cycle returns to its starting vertex without repeating the rest of its vertices. Euler analysis asks whether a walk can use every edge once; the answer depends on how many vertices have odd degree."),
            ("matrices", "Adjacency and incidence matrices", "An adjacency matrix records which pairs of vertices share an edge. An incidence matrix records which vertices touch each edge. These representations make graph structure available to matrix-based analysis."),
        ],
    },
    "windows": {
        "title": "Rolling windows",
        "sections": [
            ("overview", "Move the observation window", "A rolling window recalculates returns and correlations over successive slices of historical prices. Comparing the resulting graphs shows how measured connections vary across the selected timeline."),
            ("window", "Choose a window length", "The window length sets how many trading days are used for each calculation. Shorter windows respond to more recent movements; longer windows combine more observations and may change the graph more gradually."),
            ("stride", "Choose the step size", "The step controls how far the window moves before the next graph is calculated. Smaller steps create more overlapping comparisons; larger steps give a broader view with fewer snapshots."),
            ("compare", "Compare graph structure", "MarketMesh summarizes each window with edges, components, cycles, and the highest degree. These measures describe historical variation in the selected sample and do not forecast future relationships."),
        ],
    },
    "math": {
        "title": "Discrete mathematics",
        "sections": [
            ("overview", "Discrete ideas, made visible", "The project brings graph representations, counting, recurrence relations, and modular arithmetic into one interactive setting. Each lab pairs a mathematical idea with a concrete example from a selected stock network or a clearly labeled classroom example."),
            ("graph-analysis", "Graph analysis", "Inspect degree, connected components, paths, cycles, Euler properties, Hamiltonian paths, bipartite structure, and graph matrices. The outputs describe the graph created from the chosen data and threshold."),
            ("walks", "Walks and generating functions", "Powers of the adjacency matrix count walks of a fixed length between vertices. The lab uses a sequence of walk counts to build a truncated ordinary generating polynomial."),
            ("recurrence", "Recurrence relations", "A recurrence defines each term from earlier terms. The recurrence lab demonstrates sequences such as Fibonacci and connects recursive rules to counting structures in graph walks."),
            ("modular", "Modular arithmetic", "Explore divisibility, greatest common divisors, modular inverses, congruences, prime factorization, Euler's totient function, Fermat's Little Theorem, and the Chinese Remainder Theorem."),
            ("stress-test", "Graph stress test", "Remove a vertex or edge and compare components, reachability, and cycles before and after. This is a structural experiment on the selected graph, not a claim about real-world market impact."),
        ],
    },
    "data": {
        "title": "Historical data",
        "sections": [
            ("overview", "Start with historical observations", "MarketMesh includes historical stock-price data for classroom exploration. Choose the extended dataset or the shorter NSE sample, then select stocks and a date range in the analyzer."),
            ("datasets", "Included datasets", "The extended historical dataset supports comparisons over a longer period. The NSE classroom sample provides a smaller starting point. Available companies depend on the CSV files present in the selected dataset."),
            ("uploads", "Upload your own CSV", "You can add CSV files with Date and Close columns. The filename without .csv becomes the stock symbol. An uploaded file replaces a dataset file with the same symbol for the current session."),
            ("limits", "Data and interpretation", "Returns, correlations, and graph edges depend on the available observations and selected dates. MarketMesh is a discrete-mathematics learning tool; its historical analysis is not a forecast or trading recommendation."),
        ],
    },
}

# Three text-only columns follow the editorial navigation in the supplied references.
# Every item points to a section in the one continuous modal article.
EXPLORE_COLUMNS = [
    ("Product", [("network", "The network"), ("network", "Vertices: the companies", "vertices"), ("network", "Edges: measured relationships", "edges"), ("network", "Correlation is not causation", "correlation"), ("graph", "Graph theory"), ("graph", "Degree and centrality", "degree"), ("graph", "Connected components", "components"), ("graph", "Paths and traversal", "paths"), ("graph", "Cycles and Euler properties", "cycles"), ("graph", "Adjacency and incidence matrices", "matrices")]),
    ("Analysis", [("windows", "Rolling windows"), ("windows", "Choose a window length", "window"), ("windows", "Choose the step size", "stride"), ("windows", "Compare graph structure", "compare"), ("data", "Historical data"), ("data", "Included datasets", "datasets"), ("data", "Upload your own CSV", "uploads"), ("data", "Data and interpretation", "limits")]),
    ("Resources", [("math", "Discrete mathematics"), ("math", "Graph analysis", "graph-analysis"), ("math", "Walks and generating functions", "walks"), ("math", "Recurrence relations", "recurrence"), ("math", "Modular arithmetic", "modular"), ("math", "Graph stress test", "stress-test")]),
]

# A concise index for the landing page. The full table above remains available
# inside the explainer so none of the teaching material is lost.
LANDING_COLUMNS = [
    ("Product", [
        ("network", "The network", "overview"),
        ("network", "Vertices & edges", "vertices"),
        ("network", "Correlation", "correlation"),
        ("graph", "Graph theory", "overview"),
        ("graph", "Degree & components", "degree"),
        ("graph", "Paths, cycles & Euler properties", "paths"),
        ("graph", "Matrices", "matrices"),
    ]),
    ("Analysis", [
        ("windows", "Rolling windows", "overview"),
        ("windows", "Window length & step", "window"),
        ("windows", "Compare graph structure", "compare"),
        ("data", "Historical data", "overview"),
        ("data", "Datasets & CSV uploads", "datasets"),
        ("data", "Reading the results", "limits"),
    ]),
    ("Resources", [
        ("math", "Discrete mathematics", "overview"),
        ("math", "Graph analysis", "graph-analysis"),
        ("math", "Walks & generating functions", "walks"),
        ("math", "Recurrence relations", "recurrence"),
        ("math", "Modular arithmetic", "modular"),
        ("math", "Graph stress test", "stress-test"),
    ]),
]


def _anchor(topic_key: str, section_key: str = "overview") -> str:
    return f"mm-{topic_key}-{section_key}"


def _content_html() -> str:
    toc_columns = []
    article_topics = []
    for group_title, links in EXPLORE_COLUMNS:
        toc_links = "".join(
            f'<a class="mm-toc-link" href="#{_anchor(topic_key, section_key or "overview")}">{html.escape(label)}</a>'
            for topic_key, label, *section in links
            for section_key in [section[0] if section else "overview"]
        )
        toc_columns.append(
            f'<div class="mm-toc-column"><h3>{html.escape(group_title)}</h3>{toc_links}</div>'
        )
    for topic_key, topic in TOPICS.items():
        topic_sections = []
        for section_key, title, body in topic["sections"]:
            topic_sections.append(
                f'<section class="mm-article-section" id="{_anchor(topic_key, section_key)}">'
                f'<h3>{html.escape(title)}</h3><p>{html.escape(body)}</p></section>'
            )
        article_topics.append(
            f'<section class="mm-article-topic"><h2>{html.escape(topic["title"])}</h2>'
            f'{"".join(topic_sections)}</section>'
        )
    return (
        '<div class="mm-dialog-scroll">'
        f'<nav class="mm-dialog-toc" aria-label="Jump to a topic">{"".join(toc_columns)}</nav>'
        f'<article class="mm-dialog-article">{"".join(article_topics)}</article>'
        '</div>'
    )


def _dialog_script(initial_target: str, trigger_key: str) -> str:
    target = json.dumps(initial_target)
    trigger = json.dumps(trigger_key)
    return f"""
    <script>
    (() => {{
      const initialTarget = {target};
      const triggerKey = {trigger};
      const parentWindow = window.parent;
      const attach = () => {{
        try {{
          const doc = parentWindow.document;
          const overlay = doc.querySelector('.mm-modal-backdrop');
          const dialog = overlay?.querySelector('[role="dialog"]');
          if (!dialog) return;
          if (initialTarget && !dialog.dataset.mmInitialScrollDone) {{
            const destination = doc.getElementById(initialTarget);
            const scroller = dialog.querySelector('.mm-dialog-scroll');
            if (destination && scroller) {{
              dialog.dataset.mmInitialScrollDone = 'true';
              requestAnimationFrame(() => {{
                const top = destination.getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop;
                scroller.scrollTo({{top: Math.max(0, top - 8), behavior: 'smooth'}});
              }});
            }}
          }}
          const closeButton = dialog.querySelector('[data-mm-close]');
          const closeWidget = doc.querySelector('[class*="st-key-explore_close"] button');
          const requestClose = () => {{
            if (dialog.classList.contains('mm-dialog-closing')) return;
            dialog.classList.add('mm-dialog-closing');
            doc.body.style.removeProperty('overflow');
            parentWindow.setTimeout(() => {{
              closeWidget?.click();
              parentWindow.setTimeout(() => doc.querySelector(`[class*="st-key-${{triggerKey}}"] button`)?.focus(), 260);
            }}, 160);
          }};
          if (closeButton && !closeButton.dataset.mmBound) {{
            closeButton.dataset.mmBound = 'true';
            closeButton.addEventListener('click', requestClose);
          }}
          if (!overlay.dataset.mmBound) {{
            overlay.dataset.mmBound = 'true';
            overlay.addEventListener('click', event => {{ if (event.target === overlay) requestClose(); }});
            dialog.addEventListener('click', event => {{
              const link = event.target.closest('a[href^="#mm-"]');
              if (!link) return;
              const destination = doc.getElementById(decodeURIComponent(link.hash.slice(1)));
              const scroller = dialog.querySelector('.mm-dialog-scroll');
              if (!destination || !scroller) return;
              event.preventDefault();
              const top = destination.getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop;
              scroller.scrollTo({{top: Math.max(0, top - 8), behavior: 'smooth'}});
            }});
            dialog.addEventListener('keydown', event => {{
              if (event.key !== 'Tab') return;
              const focusable = [...dialog.querySelectorAll('a[href], button:not([disabled])')];
              if (!focusable.length) return;
              const first = focusable[0], last = focusable[focusable.length - 1];
              if (event.shiftKey && doc.activeElement === first) {{ event.preventDefault(); last.focus(); }}
              else if (!event.shiftKey && doc.activeElement === last) {{ event.preventDefault(); first.focus(); }}
            }});
            parentWindow.setTimeout(() => closeButton?.focus(), 30);
          }}
          doc.body.style.setProperty('overflow', 'hidden');
          if (!doc.documentElement.dataset.mmEscapeBound) {{
            doc.documentElement.dataset.mmEscapeBound = 'true';
            doc.addEventListener('keydown', event => {{
              if (event.key !== 'Escape') return;
              const activeDialog = doc.querySelector('.mm-modal-backdrop [role="dialog"]');
              if (!activeDialog || activeDialog.classList.contains('mm-dialog-closing')) return;
              event.preventDefault(); event.stopImmediatePropagation(); activeDialog.querySelector('[data-mm-close]')?.click();
            }}, true);
          }}
        }} catch (error) {{ /* Keep native dialog behavior if the embedded browser isolates frames. */ }}
      }};
      requestAnimationFrame(() => requestAnimationFrame(attach));
    }})();
    </script>
    """


def _modal_html() -> str:
    return (
        '<div class="mm-modal-backdrop">'
        '<section class="mm-modal-panel" role="dialog" aria-modal="true" aria-labelledby="mm-modal-title" tabindex="-1">'
        '<header class="mm-modal-header"><h2 id="mm-modal-title">Explore the ideas</h2>'
        '<button class="mm-modal-close" type="button" aria-label="Close Explore Ideas" data-mm-close>&times;</button></header>'
        f'{_content_html()}'
        '</section></div>'
    )


@st.cache_data(show_spinner=False)
def _read_background(background_path: str) -> str:
    return base64.b64encode(Path(background_path).read_bytes()).decode("ascii")


def render_landing(background_path: Path) -> None:
    """Render the viewport-sized entry screen and its explainer dialog."""
    image = _read_background(str(background_path))
    styles = f"""
    <style>
      [data-testid="stHeader"], [data-testid="stToolbar"], footer,
      [data-testid="stSidebar"], [data-testid="collapsedControl"] {{ display: none !important; }}
      [data-testid="stAppViewContainer"] {{
        height: 100vh; min-height: 100vh; overflow: hidden;
        background-color: #f7efe4;
        background-image:
          linear-gradient(180deg, rgba(250,244,236,.18) 0%, rgba(247,242,235,.12) 40%, rgba(104,154,219,.10) 66%, rgba(14,57,128,.35) 100%),
          radial-gradient(ellipse at 14% 56%, rgba(246,231,207,.48), transparent 46%),
          radial-gradient(ellipse at 86% 63%, rgba(155,192,232,.34), transparent 45%),
          url("data:image/jpeg;base64,{image}");
        background-size: cover; background-position: center bottom; background-repeat: no-repeat;
      }}
      [data-testid="stMain"] {{ height: 100vh; overflow: hidden; }}
      .main .block-container {{ box-sizing: border-box; height: 100vh; max-width: none; overflow: hidden; padding: 1.05rem 4.2vw 1.2rem; display: flex; flex-direction: column; }}
      .main .block-container > div {{ flex: 0 0 auto; }}
      .landing-brand {{ color: #152b50; font: 600 1.28rem Georgia, 'Times New Roman', serif; letter-spacing: .015em; }}
      .landing-brand-mark {{ display: inline-block; width: 1.1rem; height: 1.1rem; margin-right: .55rem; vertical-align: -.10rem; border: 1.5px solid #183a70; border-radius: 50%; background: radial-gradient(circle at 50% 50%, #183a70 0 2px, transparent 2.5px), radial-gradient(circle at 20% 30%, #183a70 0 1.7px, transparent 2px), radial-gradient(circle at 80% 30%, #183a70 0 1.7px, transparent 2px), radial-gradient(circle at 25% 75%, #183a70 0 1.7px, transparent 2px), radial-gradient(circle at 75% 75%, #183a70 0 1.7px, transparent 2px); }}
      .landing-top-note {{ text-align: right; color: #6c7582; font: 500 .68rem 'Segoe UI', sans-serif; letter-spacing: .16em; padding-top: .45rem; }}
      .landing-auth-actions {{ display: flex; justify-content: flex-end; gap: .55rem; }}
      div[class*="st-key-landing_login"] button, div[class*="st-key-landing_signup"] button {{ min-height: 2.35rem; padding: .4rem 1rem; border-radius: 3px; font: 500 .84rem 'Segoe UI', sans-serif; }}
      div[class*="st-key-landing_login"] button {{ color: #163b70; background: rgba(255,250,242,.34); border: 1px solid rgba(24,57,105,.46); }}
      div[class*="st-key-landing_signup"] button {{ color: #fff8ed; background: #15376a; border: 1px solid #15376a; }}
      div[class*="st-key-landing_login"] button:hover {{ background: rgba(255,250,242,.68); }}
      div[class*="st-key-landing_signup"] button:hover {{ background: #214b82; border-color: #214b82; }}
      .landing-kicker {{ color: #173c72; text-transform: uppercase; letter-spacing: .18em; font: 600 .72rem 'Segoe UI', sans-serif; margin-bottom: 1.1rem; }}
      .landing-title {{ color: #0b2b58 !important; font-family: Georgia, 'Times New Roman', serif !important; font-size: clamp(3.1rem, 5.4vw, 5.5rem) !important; font-weight: 500 !important; line-height: .99 !important; letter-spacing: -.045em !important; margin: 0 0 1.2rem; }}
      .landing-copy {{ color: #394b65; max-width: 39rem; font: 400 clamp(1.04rem, 1.4vw, 1.32rem)/1.62 'Segoe UI', sans-serif; margin: 0; }}
      .landing-section-caption {{ color: #62728a; font: 600 .7rem 'Segoe UI', sans-serif; letter-spacing: .17em; text-transform: uppercase; margin: .1rem 0 .45rem; }}
      .landing-section-title {{ color: #143664; font: 500 clamp(1.55rem, 2vw, 1.95rem) Georgia, 'Times New Roman', serif; margin: 0 0 1.2rem; }}
      .landing-topic-heading {{ color: #132f58; font: 500 clamp(1.12rem, 1.3vw, 1.35rem) Georgia, 'Times New Roman', serif; margin: .1rem 0 .52rem; }}
      .landing-topic-gap {{ height: .72rem; }}
      div[class*="st-key-explore_"] button {{ width: 100%; height: auto; min-height: 1.75rem; padding: .2rem .05rem; border: 0; border-radius: 0; background: transparent; color: #465873; font: 400 clamp(.72rem, .82vw, .88rem)/1.3 'Segoe UI', sans-serif; text-align: left; justify-content: flex-start; box-shadow: none; white-space: normal; }}
      div[class*="st-key-explore_"] button [data-testid="stMarkdownContainer"], div[class*="st-key-explore_"] button [data-testid="stMarkdownContainer"] p {{ white-space: normal; overflow-wrap: anywhere; }}
      div[class*="st-key-explore_"] button:hover {{ color: #0e4ca5; background: transparent; text-decoration: underline; text-underline-offset: .18rem; }}
      div[class*="st-key-landing_open"] button {{ margin-top: 1.45rem; border: 1px solid #15376a; border-radius: 3px; background: #15376a; color: #fff8ed; padding: .75rem 1.3rem; font: 500 .95rem 'Segoe UI', sans-serif; letter-spacing: .025em; box-shadow: 0 8px 24px rgba(20,45,83,.12); }}
      div[class*="st-key-landing_open"] button:hover {{ background: #214b82; border-color: #214b82; color: white; }}
      .mm-modal-backdrop {{ position:fixed; inset:0; z-index:99999; box-sizing:border-box; display:flex; align-items:center; justify-content:center; padding:1rem; background:rgba(18,39,70,.2); -webkit-backdrop-filter:blur(10px); backdrop-filter:blur(10px); animation:marketmesh-fade-in .2s ease both; }}
      .mm-modal-panel {{ box-sizing:border-box; width:min(82vw,76rem); max-width:calc(100vw - 2rem); max-height:84vh; display:flex; flex-direction:column; overflow:hidden; color:#344760; border:1px solid rgba(30,57,94,.15); border-radius:14px; background:linear-gradient(145deg,#fffaf2,#f2e9da); box-shadow:0 28px 100px rgba(13,32,61,.32); animation:marketmesh-pop .3s cubic-bezier(.2,.8,.25,1) both; }}
      .mm-modal-panel.mm-dialog-closing {{ animation:marketmesh-close .16s ease-in both; }}
      .mm-modal-header {{ flex:0 0 auto; display:flex; align-items:center; justify-content:space-between; gap:1rem; padding:1.1rem 1.3rem .55rem; }}
      .mm-modal-header h2 {{ color:#14345f; font:500 1.55rem Georgia,'Times New Roman',serif; margin:0; }}
      .mm-modal-close {{ display:inline-flex; align-items:center; justify-content:center; width:2rem; height:2rem; padding:0; border:0; border-radius:50%; color:#294d79; background:transparent; font:400 1.35rem/1 'Segoe UI',sans-serif; cursor:pointer; }}
      .mm-modal-close:hover {{ background:rgba(26,65,112,.08); }}
      .mm-modal-close:focus-visible {{ outline:2px solid #3b6da5; outline-offset:2px; }}
      .st-key-explore_close {{ display:none !important; }}
      .mm-dialog-scroll {{ box-sizing:border-box; width:100%; min-height:0; max-height:calc(84vh - 4.5rem); overflow-y:auto; overflow-x:hidden; overscroll-behavior:contain; scroll-behavior:smooth; scrollbar-width:thin; scrollbar-color:rgba(38,72,118,.36) transparent; padding:.1rem 1.2rem 1.1rem 1.35rem; }}
      .mm-dialog-scroll::-webkit-scrollbar {{ width:8px; }}
      .mm-dialog-scroll::-webkit-scrollbar-thumb {{ background:rgba(38,72,118,.30); border:2px solid transparent; border-radius:9px; background-clip:padding-box; }}
      .mm-dialog-scroll::-webkit-scrollbar-track {{ background:transparent; }}
      .mm-dialog-toc {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1.6rem; padding: .5rem 0 1.45rem; margin-bottom: 1.3rem; border-bottom: 1px solid rgba(30,57,94,.16); }}
      .mm-toc-column h3 {{ color: #183861; font: 500 1.14rem Georgia, 'Times New Roman', serif; margin: .2rem 0 .65rem; }}
      .mm-toc-link {{ display: block; width: fit-content; color: #66748a !important; font: 400 .86rem/1.5 'Segoe UI', sans-serif; text-decoration: none !important; margin: 0 0 .34rem; }}
      .mm-toc-link:hover {{ color: #174985 !important; text-decoration: underline !important; text-underline-offset: .2rem; }}
      .mm-article-topic {{ padding: .35rem 0 1.35rem; }}
      .mm-article-topic + .mm-article-topic {{ border-top: 1px solid rgba(30,57,94,.16); padding-top: 1.3rem; }}
      .mm-article-topic > h2 {{ color: #14345f; font: 500 1.55rem Georgia, 'Times New Roman', serif; margin: 0 0 .6rem; }}
      .mm-article-section {{ scroll-margin-top: 1rem; padding: .55rem 0 .65rem; }}
      .mm-article-section h3 {{ color: #223b5e; font: 500 1.12rem Georgia, 'Times New Roman', serif; margin: 0 0 .35rem; }}
      .mm-article-section p {{ color: #4e5d70; font: 400 .97rem/1.7 'Segoe UI', sans-serif; max-width: 68rem; margin: 0; }}
      @keyframes marketmesh-fade-in {{ from {{ opacity:0; }} to {{ opacity:1; }} }}
      @keyframes marketmesh-pop {{ from {{ opacity: 0; transform: translateY(10px) scale(.985); }} to {{ opacity: 1; transform: translateY(0) scale(1); }} }}
      @keyframes marketmesh-close {{ to {{ opacity: 0; transform: translateY(8px) scale(.985); }} }}
      @media (max-width: 1100px) {{ .main .block-container {{ padding-left: 3vw; padding-right: 3vw; }} .landing-title {{ font-size: clamp(2.7rem, 5vw, 4.2rem); }} div[class*="st-key-explore_"] button {{ font-size: .75rem; }} .mm-dialog-toc {{ gap: .8rem; }} }}
      @media (max-width: 1000px) {{ [data-testid="stAppViewContainer"] {{ overflow: auto; background-position: center bottom; }} [data-testid="stMain"] {{ height: auto; min-height: 100vh; overflow: visible; }} .main .block-container {{ height: auto; min-height: 100vh; overflow: visible; }} [data-testid="stHorizontalBlock"]:has(.landing-kicker) {{ flex-direction: column !important; }} [data-testid="stHorizontalBlock"]:has(.landing-kicker) > [data-testid="stColumn"] {{ width: 100% !important; max-width: 100% !important; flex: 1 1 100% !important; }} .landing-top-note {{ font-size: .55rem; }} .mm-dialog-toc {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} .mm-modal-panel {{ width:calc(100vw - 1.25rem); max-width:calc(100vw - 1.25rem); max-height:88vh; }} .mm-dialog-scroll {{ max-height:calc(88vh - 4.5rem); }} }}
      @media (max-width: 560px) {{ .main .block-container > div {{ flex: initial; }} .landing-title {{ font-size: clamp(2.6rem, 12vw, 4rem); }} .mm-dialog-toc {{ grid-template-columns: 1fr; gap: .35rem; }} .mm-modal-backdrop {{ padding:.55rem; }} .mm-modal-panel {{ width:calc(100vw - 1.1rem); max-width:calc(100vw - 1.1rem); max-height:90vh; }} .mm-modal-header {{ padding:.8rem .85rem .4rem; }} .mm-dialog-scroll {{ max-height:calc(90vh - 3.8rem); padding:.1rem .7rem .8rem .85rem; }} }}
      @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ animation-duration: .01ms !important; animation-iteration-count: 1 !important; scroll-behavior: auto !important; }} }}
    </style>
    """
    st.markdown(styles, unsafe_allow_html=True)

    brand, actions = st.columns([1, 1])
    with brand:
        st.markdown('<div class="landing-brand"><span class="landing-brand-mark"></span>MarketMesh</div>', unsafe_allow_html=True)
    with actions:
        login, signup = st.columns([1, 1], gap="small")
        with login:
            st.button("Log In", key="landing_login", use_container_width=True, on_click=lambda: st.session_state.update(marketmesh_view="login"))
        with signup:
            st.button("Sign Up", key="landing_signup", type="primary", use_container_width=True, on_click=lambda: st.session_state.update(marketmesh_view="signup"))

    left, right = st.columns([.96, 1.04], gap="large")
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

    with right:
        st.markdown('<div class="landing-section-caption">Inside MarketMesh</div><div class="landing-section-title">Explore the ideas</div>', unsafe_allow_html=True)
        group_columns = st.columns(3, gap="medium")
        for (group_title, links), group_column in zip(LANDING_COLUMNS, group_columns):
            with group_column:
                st.markdown(f'<div class="landing-topic-heading">{html.escape(group_title)}</div>', unsafe_allow_html=True)
                for link in links:
                    topic_key, label, section_key = link
                    trigger_key = f"explore_{topic_key}_{section_key}_{group_title}"
                    if st.button(label, key=trigger_key):
                        st.session_state["marketmesh_explore_open"] = True
                        st.session_state["marketmesh_explore_target"] = _anchor(topic_key, section_key)
                        st.session_state["marketmesh_explore_trigger"] = trigger_key
                        st.rerun()

    if st.session_state.get("marketmesh_explore_open"):
        st.button(
            "Close Explore Ideas",
            key="explore_close",
            on_click=lambda: st.session_state.update(marketmesh_explore_open=False),
        )
        st.markdown(_modal_html(), unsafe_allow_html=True)
        st.components.v1.html(
            _dialog_script(
                st.session_state.get("marketmesh_explore_target", ""),
                st.session_state.get("marketmesh_explore_trigger", ""),
            ),
            height=0,
            scrolling=False,
        )

