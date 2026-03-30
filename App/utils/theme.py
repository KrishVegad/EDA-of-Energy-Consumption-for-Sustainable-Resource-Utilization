import streamlit as st

def apply_global_theme():
    """
    Call this at the TOP of every page (before any other st.* calls).
    Injects the full dark-blue theme used across the Energy AI Dashboard.
    """
    st.markdown("""
    <style>
    /* ── ROOT & BACKGROUND ─────────────────────────────────── */
    html, body, [data-testid="stAppViewContainer"],
    [data-testid="stApp"] {
        background: linear-gradient(135deg, #0f2027 0%, #203a43 50%, #2c5364 100%) !important;
        color: #e0e0e0 !important;
        min-height: 100vh;
    }

    /* ── MAIN CONTENT AREA ──────────────────────────────────── */
    [data-testid="stMain"] > div,
    .main .block-container {
        background: transparent !important;
        padding-top: 1.5rem;
    }

    /* ── SIDEBAR ────────────────────────────────────────────── */
    [data-testid="stSidebar"] {
        background: #0d1b26 !important;
        border-right: 1px solid #2e3d4d !important;
    }
    [data-testid="stSidebar"] * {
        color: #e0e0e0 !important;
    }
    [data-testid="stSidebarNav"] {
        background: #0d1b26 !important;
    }

    /* ── HEADINGS ───────────────────────────────────────────── */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    p, label, span, div {
        color: #d0d0d0;
    }

    /* ── METRIC CARDS ───────────────────────────────────────── */
    [data-testid="metric-container"] {
        background: #1e2a35 !important;
        border: 1px solid #2e3d4d !important;
        border-radius: 12px !important;
        padding: 14px !important;
    }
    [data-testid="metric-container"] label {
        color: #90a8bb !important;
        font-size: 12px !important;
    }
    [data-testid="metric-container"] [data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-size: 22px !important;
        font-weight: 700 !important;
    }

    /* ── BUTTONS ────────────────────────────────────────────── */
    .stButton > button {
        background: linear-gradient(135deg, #185FA5, #1D9E75) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        transition: opacity 0.2s ease !important;
    }
    .stButton > button:hover {
        opacity: 0.85 !important;
        color: #ffffff !important;
    }

    /* ── INPUT FIELDS ───────────────────────────────────────── */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div,
    .stMultiSelect > div > div {
        background: #1e2a35 !important;
        border: 1px solid #2e3d4d !important;
        border-radius: 8px !important;
        color: #ffffff !important;
    }
    .stTextInput > div > div > input::placeholder {
        color: #888 !important;
    }
    /* Selectbox dropdown */
    [data-baseweb="select"] > div {
        background: #1e2a35 !important;
        border-color: #2e3d4d !important;
        color: #ffffff !important;
    }
    [data-baseweb="popover"] ul {
        background: #1e2a35 !important;
    }
    [data-baseweb="popover"] li {
        color: #e0e0e0 !important;
    }
    [data-baseweb="popover"] li:hover {
        background: #243547 !important;
    }

    /* ── DATAFRAME / TABLE ──────────────────────────────────── */
    [data-testid="stDataFrame"] {
        background: #1e2a35 !important;
        border-radius: 12px !important;
        border: 1px solid #2e3d4d !important;
    }
    [data-testid="stDataFrame"] th {
        background: #243547 !important;
        color: #90caf9 !important;
        font-weight: 600 !important;
    }
    [data-testid="stDataFrame"] td {
        color: #e0e0e0 !important;
        border-color: #2e3d4d !important;
    }

    /* ── ALERTS / MESSAGES ──────────────────────────────────── */
    .stAlert {
        border-radius: 10px !important;
    }
    [data-testid="stNotification"] {
        background: #1e2a35 !important;
        border: 1px solid #2e3d4d !important;
    }
    div[data-baseweb="notification"] {
        background: #1e3a2f !important;
        border-left: 4px solid #1D9E75 !important;
        color: #e0e0e0 !important;
        border-radius: 8px !important;
    }

    /* ── TABS ───────────────────────────────────────────────── */
    [data-baseweb="tab-list"] {
        background: #1e2a35 !important;
        border-radius: 10px 10px 0 0 !important;
        gap: 4px !important;
    }
    [data-baseweb="tab"] {
        background: transparent !important;
        color: #90a8bb !important;
        border-radius: 8px 8px 0 0 !important;
        font-weight: 500 !important;
    }
    [aria-selected="true"][data-baseweb="tab"] {
        background: #185FA5 !important;
        color: #ffffff !important;
    }

    /* ── EXPANDER ───────────────────────────────────────────── */
    [data-testid="stExpander"] {
        background: #1e2a35 !important;
        border: 1px solid #2e3d4d !important;
        border-radius: 10px !important;
    }

    /* ── PLOTLY CHART BACKGROUND ────────────────────────────── */
    .js-plotly-plot .plotly,
    .js-plotly-plot .plotly .bg {
        background: #1e2a35 !important;
    }

    /* ── SCROLLBAR ──────────────────────────────────────────── */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: #0d1b26; }
    ::-webkit-scrollbar-thumb { background: #2e3d4d; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #185FA5; }

    /* ── DIVIDER ────────────────────────────────────────────── */
    hr {
        border-color: #2e3d4d !important;
        margin: 1rem 0 !important;
    }

    /* ── HIDE DEFAULT STREAMLIT FOOTER ──────────────────────── */
    footer { visibility: hidden; }
    #MainMenu { visibility: hidden; }
    </style>
    """, unsafe_allow_html=True)
