
"""
SoilCare Portal — Shared Green & White UI Theme
Clean, readable styling and reusable components.
"""

from __future__ import annotations

import html
import streamlit as st
import auth


STATUS_STYLE_MAP: dict[str, tuple[str, str, str]] = {
    "Pending": ("#FEF3C7", "#92400E", "⏳"),
    "Approved": ("#DCFCE7", "#14532D", "✅"),
    "Rejected": ("#FEE2E2", "#991B1B", "❌"),
    "Sample Submitted": ("#E0F2FE", "#075985", "📦"),
    "Testing in Progress": ("#EDE9FE", "#5B21B6", "🧪"),
    "Completed": ("#D1FAE5", "#14532D", "📄"),
}


def apply_custom_styles() -> None:
    """Apply a consistent green-and-white theme."""

    st.markdown(
        """
        <style>
        :root {
            --green: #166534;
            --dark-green: #14532D;
            --text: #1F2937;
            --muted: #374151;
            --background: #F7FBF8;
            --light-green: #F0FDF4;
            --border: #BBF7D0;
        }

        .stApp {
            background-color: var(--background);
            color: var(--text);
            font-family: "Segoe UI", sans-serif;
        }

        .block-container {
            max-width: 1160px;
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }

        /* Headings and normal text */
        .stApp h1,
        .stApp h2,
        .stApp h3,
        .stApp h4,
        .stApp h5,
        .stApp h6 {
            color: var(--dark-green) !important;
        }

        .stApp p,
        .stApp li,
        .stApp label,
        .stApp [data-testid="stCaptionContainer"] {
            color: var(--text);
        }

        .stApp [data-testid="stCaptionContainer"] p {
            color: var(--muted) !important;
        }

        .stApp code {
            background-color: #ECFDF5;
            color: var(--dark-green);
        }

        /* Sidebar */
        section[data-testid="stSidebar"] {
            background-color: var(--light-green);
            border-right: 1px solid var(--border);
        }

        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] a,
        section[data-testid="stSidebar"] span {
            color: var(--text) !important;
        }

        section[data-testid="stSidebar"] a:hover {
            background-color: #DCFCE7;
        }

        /* Buttons */
        .stApp div.stButton > button,
        .stApp div.stDownloadButton > button,
        .stApp [data-testid="stFormSubmitButton"] button {
            border-radius: 10px;
            font-weight: 600;
            padding: 0.6rem 1.1rem;
            border: 1px solid #86EFAC;
        }

        .stApp button[kind="primary"],
        .stApp button[kind="primaryFormSubmit"],
        .stApp button[data-testid="stBaseButton-primary"],
        .stApp button[data-testid="stBaseButton-primaryFormSubmit"] {
            background-color: var(--green) !important;
            color: #FFFFFF !important;
            border: 1px solid var(--dark-green) !important;
        }

        .stApp button[kind="primary"] *,
        .stApp button[kind="primaryFormSubmit"] * {
            color: #FFFFFF !important;
        }

        .stApp button[kind="secondary"],
        .stApp button[kind="secondaryFormSubmit"],
        .stApp button[data-testid="stBaseButton-secondary"],
        .stApp button[data-testid="stBaseButton-secondaryFormSubmit"] {
            background-color: #FFFFFF !important;
            color: var(--dark-green) !important;
            border: 1px solid #86EFAC !important;
        }

        .stApp button[kind="secondary"] *,
        .stApp button[kind="secondaryFormSubmit"] * {
            color: var(--dark-green) !important;
        }

        /* Forms and input fields */
        [data-testid="stForm"] {
            background-color: #FFFFFF;
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 1.2rem;
        }

        .stApp input,
        .stApp textarea {
            background-color: #FFFFFF !important;
            color: var(--text) !important;
            -webkit-text-fill-color: var(--text) !important;
            caret-color: var(--dark-green);
        }

        .stApp input::placeholder,
        .stApp textarea::placeholder {
            color: #6B7280 !important;
            -webkit-text-fill-color: #6B7280 !important;
            opacity: 1;
        }

        [data-baseweb="input"],
        [data-baseweb="base-input"],
        [data-baseweb="textarea"],
        [data-baseweb="select"] > div {
            background-color: #FFFFFF !important;
            color: var(--text) !important;
            border-color: #CBD5E1 !important;
        }

        [data-baseweb="select"] span,
        [data-baseweb="select"] input,
        [data-baseweb="menu"] li,
        li[role="option"] {
            color: var(--text) !important;
        }

        [data-baseweb="popover"],
        [data-baseweb="menu"],
        ul[role="listbox"] {
            background-color: #FFFFFF !important;
            color: var(--text) !important;
        }

        /* Tabs */
        button[data-baseweb="tab"] {
            color: var(--muted) !important;
            font-weight: 600;
        }

        button[data-baseweb="tab"] p,
        button[data-baseweb="tab"] span {
            color: var(--muted) !important;
        }

        button[data-baseweb="tab"][aria-selected="true"],
        button[data-baseweb="tab"][aria-selected="true"] p,
        button[data-baseweb="tab"][aria-selected="true"] span {
            color: var(--dark-green) !important;
            font-weight: 700;
        }

        [data-baseweb="tab-highlight"] {
            background-color: var(--green) !important;
        }

        /* Expanders */
        [data-testid="stExpander"] {
            background-color: #FFFFFF;
            border: 1px solid var(--border);
            border-radius: 12px;
        }

        [data-testid="stExpander"] summary {
            background-color: var(--light-green);
            color: var(--dark-green) !important;
        }

        [data-testid="stExpander"] summary p,
        [data-testid="stExpander"] summary span {
            color: var(--dark-green) !important;
        }

        /* Tables */
        .stApp table {
            background-color: #FFFFFF;
            color: var(--text);
        }

        .stApp thead th {
            background-color: var(--light-green);
            color: var(--dark-green) !important;
        }

        .stApp tbody td {
            color: var(--text) !important;
        }

        /* Alerts */
        [data-testid="stAlert"] {
            border-radius: 12px;
        }

        [data-testid="stAlert"] p,
        [data-testid="stAlert"] strong,
        [data-testid="stAlert"] li {
            color: var(--text) !important;
        }

        /* File uploader */
        [data-testid="stFileUploaderDropzone"] {
            background-color: var(--light-green);
            border: 1px dashed #86EFAC;
            color: var(--text);
        }

        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderDropzone"] small {
            color: var(--text) !important;
        }

        /* Metrics */
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid var(--border);
            border-left: 4px solid var(--green);
            border-radius: 12px;
            padding: 1rem;
        }

        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] p {
            color: var(--muted) !important;
        }

        [data-testid="stMetricValue"] {
            color: var(--dark-green) !important;
        }

        /* Shared cards */
        .hero-card,
        .benefit-card,
        .contact-card,
        .info-card,
        .metric-card,
        .param-card {
            background-color: #FFFFFF;
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 1.2rem;
            color: var(--text);
            box-shadow: 0 4px 14px rgba(20, 83, 45, 0.05);
        }

        .hero-pill,
        .section-tag {
            display: inline-block;
            background-color: #DCFCE7;
            color: var(--dark-green) !important;
            border-radius: 999px;
            padding: 0.3rem 0.8rem;
            font-weight: 700;
        }

        .hero-title,
        .section-title,
        .benefit-title,
        .step-title {
            color: var(--dark-green) !important;
            font-weight: 800;
        }

        .hero-text,
        .section-subtitle,
        .benefit-desc,
        .step-desc,
        .contact-card p {
            color: var(--muted) !important;
        }

        /* Hero highlight panel */
        .highlight-panel {
            background-color: var(--dark-green);
            color: #FFFFFF !important;
            border-radius: 16px;
            padding: 1.5rem;
        }

        .highlight-panel h4,
        .highlight-panel p,
        .highlight-panel span,
        .highlight-panel strong,
        .highlight-item {
            color: #FFFFFF !important;
        }

        /* Dashboard metric cards */
        .metric-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 1rem;
            margin-bottom: 1.5rem;
        }

        .metric-label {
            color: var(--muted) !important;
            font-size: 0.85rem;
        }

        .metric-value {
            color: var(--dark-green) !important;
            font-size: 1.9rem;
            font-weight: 800;
        }

        .metric-sub {
            color: var(--muted) !important;
            font-size: 0.8rem;
        }

        .page-banner {
            background: linear-gradient(135deg, #FFFFFF, #ECFDF5);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 1.4rem;
            margin-bottom: 1.5rem;
        }

        .page-banner h2 {
            color: var(--dark-green) !important;
        }

        .page-banner p {
            color: var(--muted) !important;
        }

        .status-badge {
            display: inline-block;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 700;
        }

        .portal-footer {
            margin-top: 3rem;
            padding: 1.4rem 1rem;
            border-top: 1px solid var(--border);
            text-align: center;
            color: var(--muted) !important;
        }

        @media (max-width: 992px) {
            .metric-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }

        @media (max-width: 640px) {
            .metric-grid {
                grid-template-columns: 1fr;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def status_badge_html(status: str) -> str:
    """Return a styled appointment status badge."""
    bg, fg, icon = STATUS_STYLE_MAP.get(
        status, ("#E5E7EB", "#374151", "•")
    )
    safe_status = html.escape(status)

    return (
        f'<span class="status-badge" '
        f'style="background-color:{bg};color:{fg};">'
        f"{icon} {safe_status}</span>"
    )


def render_page_header(title: str, subtitle: str, tag: str = "") -> None:
    """Render a shared page header."""
    tag_html = (
        f'<span class="hero-pill">{html.escape(tag)}</span>'
        if tag else ""
    )

    st.markdown(
        f"""
        <div class="page-banner">
            {tag_html}
            <h2>{html.escape(title)}</h2>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_cards(
    cards: list[tuple[str, str | int, str]]
) -> None:
    """Render dashboard metric cards."""
    items_html = []

    for label, value, sub in cards:
        items_html.append(
            '<div class="metric-card">'
            f'<p class="metric-label">{html.escape(str(label))}</p>'
            f'<p class="metric-value">{html.escape(str(value))}</p>'
            f'<p class="metric-sub">{html.escape(str(sub))}</p>'
            '</div>'
        )

    st.markdown(
        f'<div class="metric-grid">{"".join(items_html)}</div>',
        unsafe_allow_html=True,
    )


def render_sidebar_account() -> None:
    """Render the logged-in account and logout button."""

    with st.sidebar:
        st.markdown("### 🌱 SoilCare Portal")

       
        if auth.is_farmer_logged_in():
            st.success(
                f"**Farmer:** {st.session_state.get('user_name')}"
            )
            st.caption(
                f"ID: `{st.session_state.get('farmer_code')}`"
            )

            if st.button(
                "🚪 Logout",
                key="sidebar_logout_farmer",
                use_container_width=True,
            ):
                auth.logout_user()
                st.rerun()

        elif auth.is_admin_logged_in():
            st.info(
                f"**Admin:** {st.session_state.get('user_name')}"
            )
            st.caption(
                f"Username: `{st.session_state.get('admin_username')}`"
            )

            if st.button(
                "🚪 Admin Logout",
                key="sidebar_logout_admin",
                use_container_width=True,
            ):
                auth.logout_user()
                st.rerun()

        else:
            st.caption(
                "Sign in as a Farmer or Administrator from the navigation menu."
            )
