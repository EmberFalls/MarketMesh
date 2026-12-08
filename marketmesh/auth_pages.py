"""Editorial login and sign-up previews for MarketMesh."""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st


def _clear_form_values() -> None:
    for key in ("auth_email", "auth_password", "auth_confirm_password"):
        st.session_state.pop(key, None)


def _validate_and_clear_form(is_signup: bool) -> None:
    """Validate inputs transiently, then discard them without authenticating."""
    email = str(st.session_state.get("auth_email", "")).strip()
    password = str(st.session_state.get("auth_password", ""))
    confirmation = str(st.session_state.get("auth_confirm_password", ""))
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        st.session_state["auth_feedback"] = ("error", "Enter a valid email address to continue.")
    elif not password:
        st.session_state["auth_feedback"] = ("error", "Enter a password to continue.")
    elif is_signup and len(password) < 8:
        st.session_state["auth_feedback"] = ("error", "Use at least 8 characters for your password.")
    elif is_signup and password != confirmation:
        st.session_state["auth_feedback"] = ("error", "Those passwords do not match yet.")
    else:
        st.session_state["auth_feedback"] = (
            "info",
            "Authentication is not connected. No account was created and no credentials were saved.",
        )
    _clear_form_values()


def _auth_control_script() -> str:
    """Blend Streamlit's built-in password visibility controls into the inputs."""
    return """
    <script>
    (() => {
      const doc = window.parent.document;
      const stylePasswordControls = () => {
        doc.querySelectorAll('.st-key-auth_panel [aria-label="Show password"]').forEach(control => {
          control.style.setProperty('color', '#1d3d70', 'important');
          control.style.setProperty('background', 'transparent', 'important');
          control.style.setProperty('border', '0', 'important');
          control.style.setProperty('box-shadow', 'none', 'important');
          let node = control;
          for (let depth = 0; node && depth < 4; depth += 1, node = node.parentElement) {
            const rect = node.getBoundingClientRect();
            if (rect.width > 0 && rect.width < 64 && rect.height >= 28 && rect.height < 56) {
              node.style.setProperty('background', 'transparent', 'important');
              node.style.setProperty('border', '0', 'important');
              node.style.setProperty('box-shadow', 'none', 'important');
            }
          }
        });
      };
      window.setTimeout(stylePasswordControls, 80);
    })();
    </script>
    """


def render_auth_page(view: str, background_path: Path) -> None:
    """Render a branded auth page without pretending to authenticate users."""
    image = base64.b64encode(background_path.read_bytes()).decode("ascii")
    is_signup = view == "signup"
    title = "Create your account" if is_signup else "Welcome back"
    intro = (
        "Save your place in the exploration and return to the networks you study."
        if is_signup
        else "Pick up where your curiosity left off. Your market network is waiting."
    )
    st.markdown(
        f"""
        <style>
          [data-testid="stHeader"], [data-testid="stToolbar"], footer,
          [data-testid="stSidebar"], [data-testid="collapsedControl"] {{ display:none !important; }}
          [data-testid="stAppViewContainer"] {{
            min-height:100vh; overflow:auto; color:#fff8ed;
            background-color:#0b347b;
            background-image:
              radial-gradient(ellipse at 78% 20%, rgba(109,166,235,.24), transparent 43%),
              radial-gradient(ellipse at 13% 12%, rgba(10,35,91,.40), transparent 48%),
              linear-gradient(115deg, rgba(5,38,105,.78) 0%, rgba(9,59,141,.70) 51%, rgba(15,75,157,.56) 100%),
              repeating-linear-gradient(0deg, rgba(255,255,255,.012) 0 1px, transparent 1px 3px),
              url("data:image/jpeg;base64,{image}");
            background-size:cover; background-position:center; background-attachment:fixed;
          }}
          [data-testid="stMain"] {{ min-height:100vh; }}
          [data-testid="stMainBlockContainer"], .main .block-container {{ box-sizing:border-box; width:100%; max-width:1480px; min-height:100vh; padding:.45rem 5vw .8rem !important; display:flex; flex-direction:column; justify-content:center; }}
          .st-key-auth_brand {{ align-self:center; }}
          .auth-brand {{ color:#fff8ed; font:500 1.34rem Georgia,serif; letter-spacing:.01em; white-space:nowrap; }}
          .auth-brand-mark {{ display:inline-block; width:1rem; height:1rem; margin-right:.5rem; vertical-align:-.06rem; border:1px solid #f3dfbd; border-radius:50%; background:radial-gradient(circle at 50% 50%,#fff0d4 0 2px,transparent 2.5px),radial-gradient(circle at 25% 30%,#fff0d4 0 1.3px,transparent 1.7px),radial-gradient(circle at 75% 70%,#fff0d4 0 1.3px,transparent 1.7px); }}
          div[class*="st-key-auth_home"] {{ display:flex; justify-content:flex-end; }}
          div[class*="st-key-auth_home"] button {{ width:auto; min-height:2.25rem; padding:.35rem .8rem; color:#fff8ed !important; background:rgba(255,250,242,.08) !important; border:1px solid rgba(255,250,242,.32) !important; border-radius:5px !important; font-size:.82rem; }}
          div[class*="st-key-auth_home"] button:hover {{ background:rgba(255,250,242,.16) !important; border-color:rgba(255,250,242,.62) !important; }}
          .st-key-auth_brand, .st-key-auth_home {{ margin-bottom:0; }}
          div[data-testid="stHorizontalBlock"]:has(.auth-brand) {{ align-items:center; margin-bottom:clamp(.45rem,1.2vh,.8rem); }}
          .auth-art {{ padding:0 1rem 0 0; }}
          .auth-art-kicker {{ color:#f3d9ad; font:600 .69rem 'Segoe UI',sans-serif; letter-spacing:.19em; text-transform:uppercase; margin:0 0 1rem; }}
          .auth-art-title {{ color:#fff8ed !important; font-family:Georgia,'Times New Roman',serif !important; font-size:clamp(2.65rem,5.1vw,4.8rem) !important; font-weight:500 !important; line-height:1.02 !important; letter-spacing:-.045em; max-width:15ch; margin:0 0 1rem; }}
          .auth-art-copy {{ color:rgba(255,248,237,.82); font:400 1rem/1.68 'Segoe UI',sans-serif; max-width:32rem; }}
          .st-key-auth_panel {{ box-sizing:border-box; width:100%; max-width:450px; margin-left:auto; padding:clamp(1rem,2vw,1.4rem); border:1px solid rgba(255,249,239,.38); border-radius:12px; background:linear-gradient(145deg,rgba(247,244,236,.20),rgba(208,225,246,.12)); backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px); box-shadow:0 24px 76px rgba(0,17,52,.27), inset 0 1px 0 rgba(255,255,255,.14); }}
          .st-key-auth_panel [data-testid="stVerticalBlock"] {{ gap:.55rem; }}
          .st-key-auth_panel [data-testid="stMarkdownContainer"] {{ color:#fff8ed; }}
          .st-key-auth_panel [data-testid="stWidgetLabel"] p {{ color:rgba(255,249,239,.91) !important; font-size:.83rem; margin-bottom:.32rem; }}
          .auth-eyebrow {{ color:#f3d9ad; font:600 .66rem 'Segoe UI',sans-serif; letter-spacing:.17em; text-transform:uppercase; margin-bottom:.55rem; }}
          .auth-title {{ color:#fff8ed !important; font-family:Georgia,'Times New Roman',serif !important; font-size:clamp(1.75rem,2.8vw,2.15rem) !important; font-weight:500 !important; line-height:1.1 !important; margin:0 0 .35rem; }}
          .auth-copy {{ color:rgba(255,249,239,.82); font:400 .86rem/1.45 'Segoe UI',sans-serif; margin:0 0 .45rem; }}
          .auth-notice {{ padding:.44rem .62rem; border-left:2px solid #e8c68e; color:rgba(255,249,239,.9); background:rgba(4,31,78,.16); font:.7rem/1.38 'Segoe UI',sans-serif; margin:.05rem 0 .48rem; }}
          .st-key-auth_panel [data-testid="stTextInput"] {{ margin-bottom:.12rem; }}
          .st-key-auth_panel [data-testid="stTextInput"] [data-baseweb="base-input"], .st-key-auth_panel [data-baseweb="input"] {{ min-height:46px; background:rgba(255,249,238,.96) !important; border:1px solid rgba(255,246,225,.62) !important; border-radius:7px !important; box-shadow:none !important; }}
          .st-key-auth_panel [data-testid="stTextInput"] [data-baseweb="base-input"]:focus-within, .st-key-auth_panel [data-baseweb="input"]:focus-within {{ border-color:#efd29d !important; box-shadow:0 0 0 3px rgba(239,210,157,.20) !important; }}
          .st-key-auth_panel input {{ height:44px; color:#17345f !important; background:rgba(255,249,238,.96) !important; border:1px solid rgba(255,246,225,.62) !important; border-radius:7px !important; outline:0 !important; box-shadow:none !important; }}
          .st-key-auth_panel [data-testid="stTextInput"] [data-baseweb="input"] * {{ color:#1d3d70 !important; background:transparent !important; border:0 !important; box-shadow:none !important; }}
          .st-key-auth_panel [data-testid="stTextInput"] [data-baseweb="input"] input {{ height:44px; color:#17345f !important; background:rgba(255,249,238,.96) !important; border:1px solid rgba(255,246,225,.62) !important; border-radius:7px !important; outline:0 !important; box-shadow:none !important; }}
          .st-key-auth_panel input::placeholder {{ color:#718096 !important; opacity:1 !important; }}
          .st-key-auth_panel [data-testid="stTextInput"] button, .st-key-auth_panel [data-testid="stTextInput"] [role="checkbox"], .st-key-auth_panel [data-testid="stTextInput"] [aria-label="Show password"], .st-key-auth_panel [data-testid="stCheckbox"] {{ color:#1d3d70 !important; background:transparent !important; border:0 !important; box-shadow:none !important; }}
          .st-key-auth_panel [data-testid="stTextInput"] [data-baseweb="base-input"] > div:last-child,
          .st-key-auth_panel [data-testid="stTextInput"] [data-baseweb="base-input"] > div:last-child *,
          .st-key-auth_panel [data-testid="stTextInput"] [data-baseweb="base-input"] button,
          .st-key-auth_panel [data-testid="stTextInput"] [data-baseweb="base-input"] button * {{ color:#1d3d70 !important; background:transparent !important; border:0 !important; box-shadow:none !important; }}
          .st-key-auth_password [data-testid="stTextInput"] div:has(> button),
          .st-key-auth_password [data-testid="stTextInput"] div:has(> [role="checkbox"]),
          .st-key-auth_confirm_password [data-testid="stTextInput"] div:has(> button),
          .st-key-auth_confirm_password [data-testid="stTextInput"] div:has(> [role="checkbox"]) {{ background:transparent !important; border:0 !important; box-shadow:none !important; }}
          .st-key-auth_password [data-testid="stTextInput"] [data-baseweb="base-input"],
          .st-key-auth_confirm_password [data-testid="stTextInput"] [data-baseweb="base-input"] {{ background:rgba(255,249,238,.96) !important; border:1px solid rgba(255,246,225,.62) !important; }}
          .st-key-auth_panel [data-testid="stCheckbox"]:has([aria-label="Show password"]), .st-key-auth_panel [data-testid="stCheckbox"]:has([role="checkbox"]) {{ padding:0 !important; margin:0 !important; }}
          .st-key-auth_panel [data-testid="stCheckbox"] label, .st-key-auth_panel [data-testid="stCheckbox"] label > div, .st-key-auth_panel [data-testid="stCheckbox"] [role="checkbox"] {{ color:#1d3d70 !important; background:transparent !important; border:0 !important; box-shadow:none !important; }}
          .st-key-auth_panel [aria-label="Show password"], .st-key-auth_panel [aria-label="Show password"]::before,
          .st-key-auth_panel [aria-label="Show password"]::after, .st-key-auth_panel [aria-label="Show password"] *,
          .st-key-auth_panel label:has([aria-label="Show password"]),
          .st-key-auth_panel div:has(> label [aria-label="Show password"]),
          .st-key-auth_panel div:has(> [aria-label="Show password"]) {{ color:#1d3d70 !important; background:transparent !important; border:0 !important; box-shadow:none !important; filter:none !important; }}
          .st-key-auth_panel [data-testid="stTextInput"] button:hover, .st-key-auth_panel [data-testid="stTextInput"] [role="checkbox"]:hover {{ background:rgba(21,55,106,.08) !important; }}
          .st-key-auth_panel button[kind="primary"], .st-key-auth_panel [data-testid="stBaseButton-primary"], .st-key-auth_panel [data-testid="baseButton-primary"], div[class*="st-key-auth_submit"] button {{ width:100% !important; min-height:2.75rem; color:#143664 !important; background:#fff4df !important; border:1px solid #fff4df !important; border-radius:7px !important; font-weight:600; box-shadow:0 6px 18px rgba(6,32,82,.12); }}
          div[class*="st-key-auth_submit"] button [data-testid="stMarkdownContainer"], div[class*="st-key-auth_submit"] button [data-testid="stMarkdownContainer"] * {{ color:#143664 !important; background:transparent !important; }}
          .st-key-auth_panel button[kind="primary"]:hover, .st-key-auth_panel [data-testid="stBaseButton-primary"]:hover, .st-key-auth_panel [data-testid="baseButton-primary"]:hover, div[class*="st-key-auth_submit"] button:hover {{ color:#102e5a !important; background:#f2dcba !important; border-color:#f2dcba !important; }}
          .st-key-auth_switch {{ margin-top:.5rem; }}
          .st-key-auth_switch button {{ width:auto; min-height:1.8rem; padding:.2rem 0; color:#fff3dc !important; background:transparent !important; border:0 !important; box-shadow:none !important; font-size:.82rem; }}
          .st-key-auth_switch button:hover {{ color:white !important; background:transparent !important; text-decoration:underline; text-underline-offset:.2rem; }}
          .st-key-auth_panel [data-testid="stAlert"] {{ margin:.8rem 0 0; }}
          @media(max-width:850px) {{ [data-testid="stAppViewContainer"] {{ background-attachment:scroll; }} .main .block-container {{ padding:1rem 6vw 2.4rem !important; justify-content:flex-start; }} div[data-testid="stHorizontalBlock"]:has(.auth-brand) {{ margin-bottom:1.8rem; }} .auth-art {{ padding:0; margin-bottom:1.5rem; }} .auth-art-title {{ font-size:clamp(2.65rem,9vw,4rem) !important; max-width:13ch; }} .st-key-auth_panel {{ max-width:none; margin:0 auto; }} }}
          @media(max-height:680px) and (min-width:851px) {{ .main .block-container {{ justify-content:flex-start; }} }}
          @media(prefers-reduced-motion:reduce) {{ *,*::before,*::after {{ scroll-behavior:auto !important; animation:none !important; transition:none !important; }} }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    brand, spacer, home = st.columns([1.2, 4, 1.2], vertical_alignment="center")
    with brand:
        st.markdown('<div class="auth-brand"><span class="auth-brand-mark"></span>MarketMesh</div>', unsafe_allow_html=True)
    with home:
        if st.button("← Back to home", key="auth_home"):
            st.session_state["marketmesh_view"] = "landing"
            st.rerun()

    art, form_col = st.columns([1.12, .88], gap="large", vertical_alignment="center")
    with art:
        st.markdown(
            '<div class="auth-art">'
            '<div class="auth-art-kicker">MarketMesh · Learn through connection</div>'
            '<h1 class="auth-art-title">Markets are made of relationships.</h1>'
            '<p class="auth-art-copy">Explore the patterns between companies with graph theory, historical data, and a little mathematical curiosity.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
    with form_col:
        with st.container(key="auth_panel", border=False):
            st.markdown(
                f'<div class="auth-eyebrow">{("Join the exploration" if is_signup else "Your workspace")}</div>'
                f'<h2 class="auth-title">{title}</h2>'
                f'<p class="auth-copy">{intro}</p>'
                '<div class="auth-notice">Preview only · Authentication is not connected. Please do not enter a real password.</div>',
                unsafe_allow_html=True,
            )
            st.text_input("Email address", placeholder="you@example.com", key="auth_email")
            st.text_input("Password", type="password", placeholder="At least 8 characters", key="auth_password")
            if is_signup:
                st.text_input("Confirm password", type="password", placeholder="Repeat your password", key="auth_confirm_password")
            st.button(
                "Create account" if is_signup else "Log In",
                key="auth_submit",
                type="primary",
                use_container_width=True,
                on_click=_validate_and_clear_form,
                args=(is_signup,),
            )
            if feedback := st.session_state.get("auth_feedback"):
                feedback_type, feedback_text = feedback
                (st.error if feedback_type == "error" else st.info)(feedback_text)
            alternate_view = "login" if is_signup else "signup"
            alternate_label = "Already have an account? Log in" if is_signup else "New to MarketMesh? Sign up"
            st.button(
                alternate_label,
                key="auth_switch",
                on_click=lambda: st.session_state.update(marketmesh_view=alternate_view),
            )
    st.components.v1.html(_auth_control_script(), height=0, scrolling=False)
