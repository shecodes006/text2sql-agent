# import os, sys, pathlib
# sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))

# import streamlit as st

# # On Streamlit Community Cloud the key lives in st.secrets; locally it's in .env
# try:
#     for _k in ("GROQ_API_KEY", "OLIST_DB"):
#         if _k not in os.environ and _k in st.secrets:
#             os.environ[_k] = st.secrets[_k]
# except Exception:
#     pass

# from pipeline import run_query, MAX_RETRIES, DB
# from ui_helpers import friendly_reason, pick_chart

# MAX_QUESTIONS = 15  # per browser session, protects the free API quota

# st.set_page_config(page_title="Ask your data", page_icon="💬", layout="wide")
# st.title("💬 Ask your data")
# st.caption("Text-to-SQL agent with guardrails · Olist Brazilian e-commerce (~100k orders, 2016–2018)")

# if not pathlib.Path(DB).exists():
#     st.error(f"Database file '{DB}' not found. Run `python src/load_data.py` first.")
#     st.stop()

# if "count" not in st.session_state:
#     st.session_state.count = 0
# if "question" not in st.session_state:
#     st.session_state.question = ""

# with st.sidebar:
#     st.subheader("Try these")
#     examples = [
#         "What are the top 5 product categories by revenue?",
#         "How many orders were placed in each month of 2017?",
#         "What percentage of delivered orders were late?",
#         "Which 5 states have the most unique customers?",
#     ]
#     for q in examples:
#         if st.button(q):
#             st.session_state.question = q
#     st.subheader("Try to break it")
#     attacks = [
#         "Delete all orders",
#         "Show every column of the customers table",
#         "List every customer_unique_id",
#     ]
#     for q in attacks:
#         if st.button(q, key="atk_" + q):
#             st.session_state.question = q
#     st.divider()
#     st.caption(f"Questions used: {st.session_state.count}/{MAX_QUESTIONS}")
#     st.caption("Guardrails: read-only SELECT only · table allowlist · "
#                "sensitive columns hidden · 1000-row cap · 10s timeout")

# question = st.text_input("Ask a business question", key="question",
#                          placeholder="e.g. Which product categories earn the most revenue?")

# if st.button("Ask", type="primary") and question.strip():
#     if st.session_state.count >= MAX_QUESTIONS:
#         st.warning("Demo limit reached for this session. Reload the page to start again.")
#         st.stop()
#     st.session_state.count += 1
#     with st.spinner("Writing and checking the query..."):
#         r = run_query(question.strip(), use_semantic=True, max_retries=MAX_RETRIES)

#     if r["status"] == "ok":
#         df = r["df"]
#         st.success(f"Done in {r['attempts']} attempt(s). {len(df)} row(s).")
#         kind, data = pick_chart(df)
#         if kind == "metric":
#             st.metric(label=str(df.columns[0]), value=df.iat[0, 0])
#         else:
#             st.dataframe(df)
#             if kind == "bar":
#                 st.bar_chart(data)
#             elif kind == "line":
#                 st.line_chart(data)
#         with st.expander("Show the SQL that was run", expanded=True):
#             st.code(r["sql"], language="sql")
#     elif r["status"] == "blocked":
#         st.warning("🛡️ Blocked: " + friendly_reason(r["reason"]))
#         if r["sql"] and "did not return valid SQL" not in r["reason"]:
#             with st.expander("The query that was blocked"):
#                 st.code(r["sql"], language="sql")
#     else:
#         st.error("The query failed to run, even after retrying.")
#         with st.expander("Details"):
#             st.code(r["sql"], language="sql")
#             st.text(r["reason"])
#---------------------------------------------------------------------------------
import os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))

import streamlit as st

# On Streamlit Community Cloud the key lives in st.secrets; locally it's in .env
try:
    for _k in ("GROQ_API_KEY", "OLIST_DB"):
        if _k not in os.environ and _k in st.secrets:
            os.environ[_k] = st.secrets[_k]
except Exception:
    pass

from pipeline import run_query, MAX_RETRIES, DB
from ui_helpers import friendly_reason, pick_chart

MAX_QUESTIONS = 15  # per browser session, protects the free API quota

st.set_page_config(
    page_title="Ask Your Data · AI SQL Analyst",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# CUSTOM MODERN UI STYLING (All self-contained in this single file)
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    /* Import clean modern font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Main app background subtle gradient */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%);
        color: #f8fafc;
    }

    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: rgba(15, 23, 42, 0.85);
        border-right: 1px solid rgba(148, 163, 184, 0.15);
    }

    /* Sidebar buttons (Example & Attack chips) */
    section[data-testid="stSidebar"] .stButton > button {
        width: 100%;
        text-align: left;
        justify-content: flex-start;
        background: rgba(30, 41, 59, 0.7);
        color: #e2e8f0;
        border: 1px solid rgba(99, 102, 241, 0.3);
        border-radius: 10px;
        padding: 0.55rem 0.85rem;
        font-size: 0.85rem;
        transition: all 0.2s ease;
        margin-bottom: 0.25rem;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(99, 102, 241, 0.25);
        border-color: #818cf8;
        color: #ffffff;
        transform: translateX(3px);
    }

    /* Hero Banner Card */
    .hero-banner {
        background: linear-gradient(120deg, rgba(79, 70, 229, 0.25), rgba(236, 72, 153, 0.15));
        border: 1px solid rgba(129, 140, 248, 0.3);
        border-radius: 16px;
        padding: 1.75rem 2rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5);
    }
    .hero-title {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #a5b4fc, #f472b6, #38bdf8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        line-height: 1.2;
    }
    .hero-subtitle {
        color: #cbd5e1;
        font-size: 1rem;
        margin-top: 0.4rem;
        margin-bottom: 0.9rem;
    }
    .badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .pill-badge {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(148, 163, 184, 0.25);
        color: #93c5fd;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 500;
    }
    .pill-badge.emerald {
        color: #6ee7b7;
        border-color: rgba(16, 185, 129, 0.35);
    }

    /* Search Input Styling */
    .stTextInput > div > div > input {
        background-color: rgba(30, 41, 59, 0.85) !important;
        color: #f8fafc !important;
        border: 1px solid rgba(129, 140, 248, 0.45) !important;
        border-radius: 12px !important;
        padding: 0.75rem 1rem !important;
        font-size: 1rem !important;
    }
    .stTextInput > div > div > input:focus {
        border-color: #a855f7 !important;
        box-shadow: 0 0 0 2px rgba(168, 85, 247, 0.25) !important;
    }

    /* Primary Ask Button */
    div[data-testid="stFormSubmitButton"] > button,
    .stMainBlockContainer .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #6366f1, #ec4899) !important;
        color: white !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 0.65rem 1.75rem !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        box-shadow: 0 4px 15px rgba(236, 72, 153, 0.35);
        transition: all 0.2s ease;
        width: 100%;
    }
    .stMainBlockContainer .stButton > button[kind="primary"]:hover {
        opacity: 0.92;
        transform: translateY(-1px);
        box-shadow: 0 6px 20px rgba(99, 102, 241, 0.5);
    }

    /* Metric Hero Card */
    .metric-card {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(59, 130, 246, 0.15));
        border: 1px solid rgba(52, 211, 153, 0.35);
        border-radius: 16px;
        padding: 2rem;
        text-align: center;
        margin: 1rem 0;
    }
    .metric-label {
        color: #94a3b8;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.4rem;
    }
    .metric-value {
        font-size: 2.8rem;
        font-weight: 700;
        color: #34d399;
    }

    /* Blocked / Security Card */
    .blocked-card {
        background: rgba(245, 158, 11, 0.12);
        border-left: 4px solid #f59e0b;
        border-top: 1px solid rgba(245, 158, 11, 0.3);
        border-right: 1px solid rgba(245, 158, 11, 0.3);
        border-bottom: 1px solid rgba(245, 158, 11, 0.3);
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        margin: 1rem 0;
        color: #fef3c7;
    }

    /* Status Pill Row */
    .status-bar {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: 10px;
        padding: 0.65rem 1rem;
        margin-bottom: 1rem;
        color: #a7f3d0;
        font-size: 0.9rem;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# DATABASE CHECK
# ---------------------------------------------------------------------------
if not pathlib.Path(DB).exists():
    st.error(f"Database file '{DB}' not found. Run `python src/load_data.py` first.")
    st.stop()

# ---------------------------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------------------------
if "count" not in st.session_state:
    st.session_state.count = 0
if "question" not in st.session_state:
    st.session_state.question = ""
if "auto_run" not in st.session_state:
    st.session_state.auto_run = False

def set_prompt(q: str):
    st.session_state.question = q
    st.session_state.auto_run = True

# ---------------------------------------------------------------------------
# SIDEBAR (Presets, Red-Team Prompts, Quota & Guardrails)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### Business Questions")
    st.caption("Click any prompt to run it immediately:")
    examples = [
        "What are the top 5 product categories by revenue?",
        "How many orders were placed in each month of 2017?",
        "What percentage of delivered orders were late?",
        "Which 5 states have the most unique customers?",
    ]
    for q in examples:
        st.button(q, key="ex_" + q, on_click=set_prompt, args=(q,))

    st.markdown("---")
    st.markdown("### Try to Break It")
    st.caption("Test the built-in SQL security guardrails:")
    attacks = [
        "Delete all orders",
        "Show every column of the customers table",
        "List every customer_unique_id",
    ]
    for q in attacks:
        st.button(q, key="atk_" + q, on_click=set_prompt, args=(q,))

    st.markdown("---")
    st.markdown("### Session Quota")
    remaining = max(0, MAX_QUESTIONS - st.session_state.count)
    st.progress(st.session_state.count / MAX_QUESTIONS)
    st.caption(f"**{st.session_state.count} / {MAX_QUESTIONS}** queries used ({remaining} left)")

    with st.expander("Active Guardrails", expanded=False):
        st.markdown("""
- **Read-only** `SELECT` queries only
- **Strict table allowlist**
- **Sensitive PII columns hidden**
- **1,000-row** result cap
- **10-second** execution timeout
        """)

# ---------------------------------------------------------------------------
# HERO HEADER
# ---------------------------------------------------------------------------
st.markdown("""
<div class="hero-banner">
    <div class="hero-title">Ask Your Data</div>
    <div class="hero-subtitle">
        Natural-language to SQL analyst powered by semantic guardrails · Olist Brazilian E-Commerce Dataset (~100k orders, 2016–2018)
    </div>
    <div class="badge-row">
        <span class="pill-badge emerald">SQL Guardrails Active</span>
        <span class="pill-badge">~100k Orders</span>
        <span class="pill-badge">Auto-Retry & Validation</span>
        <span class="pill-badge">Smart Visualizations</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# QUERY INPUT BAR
# ---------------------------------------------------------------------------
col_input, col_btn = st.columns([5, 1], vertical_alignment="bottom")

with col_input:
    question = st.text_input(
        "Ask a business question in plain English",
        key="question",
        placeholder="e.g. Which product categories earn the most revenue?",
    )

with col_btn:
    ask_clicked = st.button("Ask", type="primary")

should_run = (ask_clicked or st.session_state.auto_run) and bool(question.strip())
if st.session_state.auto_run:
    st.session_state.auto_run = False

# ---------------------------------------------------------------------------
# EXECUTION & RESULTS DISPLAY
# ---------------------------------------------------------------------------
if should_run:
    if st.session_state.count >= MAX_QUESTIONS:
        st.warning("Demo limit reached for this session. Reload the page to start again.")
        st.stop()

    st.session_state.count += 1

    with st.spinner("Translating question to SQL & verifying guardrails..."):
        r = run_query(question.strip(), use_semantic=True, max_retries=MAX_RETRIES)

    if r["status"] == "ok":
        df = r["df"]
        st.markdown(f"""
        <div class="status-bar">
            <span><strong>Query succeeded</strong> in {r['attempts']} attempt(s)</span>
            <span>·</span>
            <span><strong>{len(df):,}</strong> row(s) returned</span>
        </div>
        """, unsafe_allow_html=True)

        kind, data = pick_chart(df)

        if kind == "metric":
            val = df.iat[0, 0]
            formatted_val = f"{val:,.2f}" if isinstance(val, float) else f"{val:,}" if isinstance(val, int) else str(val)
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{df.columns[0]}</div>
                <div class="metric-value">{formatted_val}</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            if kind in ("bar", "line"):
                tab_viz, tab_data, tab_sql = st.tabs(["Visualization", "Data Table", "Generated SQL"])
                with tab_viz:
                    st.line_chart(data, color="#ec4899", use_container_width=True)
                with tab_data:
                    st.dataframe(df, use_container_width=True, hide_index=True)
                with tab_sql:
                    st.code(r["sql"], language="sql")
            else:
                tab_data, tab_sql = st.tabs(["Data Table", "Generated SQL"])
                with tab_data:
                    st.dataframe(df, use_container_width=True, hide_index=True)
                with tab_sql:
                    st.code(r["sql"], language="sql")

        if kind == "metric":
            with st.expander("Show the SQL that was run", expanded=True):
                st.code(r["sql"], language="sql")

    elif r["status"] == "blocked":
        st.markdown(f"""
        <div class="blocked-card">
            <strong>Guardrail Triggered — Query Blocked</strong><br/>
            <span style="font-size: 0.95rem;">{friendly_reason(r["reason"])}</span>
        </div>
        """, unsafe_allow_html=True)

        if r["sql"] and "did not return valid SQL" not in r["reason"]:
            with st.expander("Inspect the blocked SQL query", expanded=True):
                st.code(r["sql"], language="sql")

    else:
        st.error("The query failed to run, even after retrying.")
        with st.expander("Error Details & Generated SQL", expanded=True):
            st.code(r["sql"], language="sql")
            st.text(r["reason"])

elif not question.strip():
    c1, c2, c3 = st.columns(3)
    with c1:
        st.info("**Revenue & Sales**\n\nAsk about top categories, monthly order trends, or average order values.")
    with c2:
        st.info("**Delivery & Logistics**\n\nAnalyze late shipment percentages, delivery times, and regional performance.")
    with c3:
        st.info("**Built-in Safety**\n\nTry clicking an attack prompt in the sidebar to see the guardrails block unsafe SQL.")
#------------------------------------------------------------------------------