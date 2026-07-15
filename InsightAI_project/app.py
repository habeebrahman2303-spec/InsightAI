"""
InsightAI - AI Retail Intelligence Platform
Main Streamlit application entry point.
"""

import warnings
import base64
from pathlib import Path

import pandas as pd
import streamlit as st

warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="InsightAI",
    page_icon="🟠",
    layout="wide",
    initial_sidebar_state="expanded",
)

from modules.data_loader import render_data_upload
from modules.eda import render_eda
from modules.dashboard import render_dashboard
from modules.model_building import render_model_building
from modules.forecasting import render_forecasting
from modules.customer_analytics import render_customer_analytics
from modules.ai_insights import render_ai_insights
from modules.export_center import render_export_center
from utils.helpers import profile_dataset
from utils.styles import inject_css

inject_css()

APP_DIR = Path(__file__).resolve().parent
LOGO_PATH = APP_DIR / "assets" / "insightai-logo.png"


def image_data_uri(path: Path) -> str:
    if not path.exists():
        return ""
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


LOGO_DATA_URI = image_data_uri(LOGO_PATH)

PAGE_HOME = "🏠 Home"
PAGE_UPLOAD = "📤 Data Upload"
PAGE_EDA = "📊 EDA"
PAGE_DASHBOARD = "📈 Business Dashboard"
PAGE_MODEL_BUILDING = "🤖 Model Building"
PAGE_FORECASTING = "🔮 Forecasting"
PAGE_CUSTOMER_ANALYTICS = "👥 Customer Analytics"
PAGE_AI_INSIGHTS = "🤖 AI Insights"
PAGE_EXPORT_CENTER = "📦 Export Center"

DEFAULT_PAGE = PAGE_HOME
PAGES = [
    PAGE_HOME,
    PAGE_UPLOAD,
    PAGE_EDA,
    PAGE_DASHBOARD,
    PAGE_MODEL_BUILDING,
    PAGE_FORECASTING,
    PAGE_CUSTOMER_ANALYTICS,
    PAGE_AI_INSIGHTS,
    PAGE_EXPORT_CENTER,
]

DEFAULT_STATE = {
    "df": None,
    "df_clean": None,
    "uploaded_filename": None,
    "active_page": DEFAULT_PAGE,
    "dataset_history": [],
    "dataset_profile": None,
    "cleaning_report": None,
    "eda_show_cleaned": False,
    "eda_model": None,
}

for key, value in DEFAULT_STATE.items():
    st.session_state.setdefault(key, value)

pending_page = st.session_state.pop("_pending_page", None)
if pending_page in PAGES:
    st.session_state.active_page = pending_page
    st.session_state.sidebar_navigation = pending_page
elif st.session_state.active_page not in PAGES:
    st.session_state.active_page = DEFAULT_PAGE
    st.session_state.sidebar_navigation = DEFAULT_PAGE
elif st.session_state.get("sidebar_navigation") not in PAGES:
    st.session_state.sidebar_navigation = st.session_state.active_page


def set_page(page_name: str) -> None:
    if page_name not in PAGES:
        page_name = DEFAULT_PAGE
    st.session_state.active_page = page_name
    st.session_state._pending_page = page_name
    st.rerun()


def sync_sidebar_navigation() -> None:
    selected_page = st.session_state.get("sidebar_navigation")
    if selected_page in PAGES:
        st.session_state.active_page = selected_page


def reset_dataset() -> None:
    st.session_state.df = None
    st.session_state.df_clean = None
    st.session_state.dataset_profile = None
    st.session_state.cleaning_report = None
    st.session_state.uploaded_filename = None
    st.session_state.eda_show_cleaned = False
    st.session_state.eda_model = None
    st.rerun()


def restore_dataset(history_item: dict) -> None:
    st.session_state.df = history_item["df"]
    st.session_state.df_clean = history_item["df_clean"]
    st.session_state.dataset_profile = profile_dataset(history_item["df_clean"])
    st.session_state.cleaning_report = None
    st.session_state.uploaded_filename = history_item["filename"]
    st.session_state.eda_show_cleaned = False
    st.session_state.eda_model = None
    st.rerun()


def has_forecast_inputs() -> bool:
    df = st.session_state.get("df_clean")
    if df is None:
        return False

    profile = profile_dataset(df)
    numeric_cols = profile["meaningful_numeric_columns"]
    if not numeric_cols:
        return False

    date_cols = profile["datetime_columns"] or df.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]"]).columns.tolist()
    if date_cols:
        return True

    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            continue
        converted = pd.to_datetime(df[col], errors="coerce")
        if converted.notna().sum() >= max(3, int(len(df) * 0.2)):
            return True
    return False


def render_home() -> None:
    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-badge">InsightAI PRO v1.0</div>
            <h1>AI-Powered Retail Intelligence Workspace</h1>
            <p>
                Clean data, explore patterns, build baseline models, forecast future trends,
                and turn retail datasets into decision-ready dashboards.
            </p>
            <div class="hero-chips">
                <span>Data Cleaning</span>
                <span>EDA</span>
                <span>AutoML</span>
                <span>Forecasting</span>
                <span>Dashboard</span>
                <span>Reports</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Quick Statistics")
    quick_stats = st.columns(4)
    for column, (label, value) in zip(
        quick_stats,
        [("Analysis stages", "06"), ("Core tools", "09"), ("Dataset formats", "02"), ("Workspace status", "Ready")],
    ):
        with column:
            st.markdown(
                f'<div class="home-stat-card"><span>{label}</span><strong>{value}</strong></div>',
                unsafe_allow_html=True,
            )

    hero_c1, hero_c2, _ = st.columns([1, 1, 3])
    with hero_c1:
        if st.button("Get Started", key="hero_get_started", use_container_width=True):
            set_page(PAGE_UPLOAD)
    with hero_c2:
        if st.button("View Dashboard", key="hero_view_dashboard", use_container_width=True):
            set_page(PAGE_DASHBOARD)

    st.markdown("### Core Modules")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            f"""
            <div class="feature-card">
                <div class="feature-icon">📤</div>
                <h3>Data Upload</h3>
                <p>Upload CSV or Excel files and preview your retail dataset.</p>
                <ul>
                    <li>CSV</li>
                    <li>Excel</li>
                    <li>Data Profiling</li>
                    <li>Missing Values</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Data Upload", key="home_upload", use_container_width=True):
            set_page(PAGE_UPLOAD)

    with col2:
        st.markdown(
            f"""
            <div class="feature-card">
                <div class="feature-icon">📊</div>
                <h3>EDA</h3>
                <p>Explore summaries, missing values, distributions, and correlations.</p>
                <ul>
                    <li>Summary Stats</li>
                    <li>Distributions</li>
                    <li>Correlations</li>
                    <li>Outliers</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open EDA", key="home_eda", use_container_width=True):
            set_page(PAGE_EDA)

    with col3:
        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-icon">📈</div>
                <h3>Business Dashboard</h3>
                <p>View KPI cards, sales trends, category performance, and regional analysis.</p>
                <ul>
                    <li>KPIs</li>
                    <li>Revenue Trends</li>
                    <li>Category Analysis</li>
                    <li>Regional Analysis</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Dashboard", key="home_dashboard", use_container_width=True):
            set_page(PAGE_DASHBOARD)

    st.markdown("### Advanced Analytics")
    col4, col5, col6 = st.columns(3)
    with col4:
        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-icon">🤖</div>
                <h3>Model Building</h3>
                <p>Build a baseline model and predict values from selected features.</p>
                <ul>
                    <li>Auto Target</li>
                    <li>Smart Features</li>
                    <li>Model Metrics</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Model Building", key="home_model_building", use_container_width=True):
            set_page(PAGE_MODEL_BUILDING)

    with col5:
        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-icon">🔮</div>
                <h3>Forecasting</h3>
                <p>Forecast future sales, revenue, or quantity using trend and moving-average models.</p>
                <ul>
                    <li>Future Trends</li>
                    <li>Daily / Weekly / Monthly</li>
                    <li>Validation Metrics</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Forecasting", key="home_forecasting", use_container_width=True):
            set_page(PAGE_FORECASTING)

    with col6:
        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-icon">👥</div>
                <h3>Customer Analytics</h3>
                <p>Segment customers, find VIP buyers, and measure revenue concentration.</p>
                <ul>
                    <li>Segmentation</li>
                    <li>VIP Customers</li>
                    <li>Retention Insights</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Customer Analytics", key="home_customer_analytics", use_container_width=True):
            set_page(PAGE_CUSTOMER_ANALYTICS)

    st.markdown('<div class="fancy-divider"></div>', unsafe_allow_html=True)

    st.markdown("### Workflow")
    st.markdown(
        """
        <div class="workflow-strip">
            <div><span>01</span>Upload</div>
            <div><span>02</span>Clean</div>
            <div><span>03</span>Analyze</div>
            <div><span>04</span>Model</div>
            <div><span>05</span>Forecast</div>
            <div><span>06</span>Export</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="fancy-divider"></div>', unsafe_allow_html=True)

    st.markdown("### Recent Activity")
    if st.session_state.df_clean is not None:
        df = st.session_state.df_clean
        st.success(f"Dataset loaded: {df.shape[0]:,} rows and {df.shape[1]:,} columns.")
    else:
        st.info("Start by opening Data Upload from the sidebar.")

    render_about_section()

    st.markdown(
        """
        <div class="home-footer">
            <div>InsightAI v1.0</div>
            <div>Developed by Habeeb Rahman</div>
            <div>© 2026 All Rights Reserved</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_about_section() -> None:
    """Render the About content as the final, non-interactive Home-page section."""
    def section_heading(title: str, description: str) -> None:
        st.markdown(
            f'<div class="home-about-heading"><h2>{title}</h2><p>{description}</p></div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="home-about-anchor"></div>', unsafe_allow_html=True)
    section_heading("About InsightAI", "An AI-powered workspace that turns structured data into clear, decision-ready insight.")

    with st.container():
        overview, details = st.columns([1, 2], gap="medium")
        with overview:
            st.markdown('<div class="home-about-card home-about-intro"><b>&diams;</b><h3>InsightAI</h3><p>AI-Powered Automated Data Analysis, Machine Learning &amp; Forecasting Platform.</p></div>', unsafe_allow_html=True)
        with details:
            facts = [("Version", "1.0"), ("Category", "Data Science Web Application"), ("Project Type", "Final Year B.Sc Computer Science Project"), ("Platform", "Web Application"), ("Language", "Python"), ("Framework", "Streamlit")]
            fact_html = "".join(f'<div><span>{label}</span><strong>{value}</strong></div>' for label, value in facts)
            st.markdown(f'<div class="home-about-card home-about-facts">{fact_html}</div>', unsafe_allow_html=True)

    section_heading("Technology Stack", "A focused Python stack for fast, dependable data work.")
    technologies = ["Python", "Streamlit", "Pandas", "NumPy", "Scikit-Learn", "Plotly"]
    tech_html = "".join(f'<div class="home-about-card home-about-small-card"><b>&diams;</b><span>{technology}</span></div>' for technology in technologies)
    st.markdown(f'<div class="home-about-grid home-about-tech-grid">{tech_html}</div>', unsafe_allow_html=True)

    section_heading("Core Features", "Everything needed to explore, model, and share your findings.")
    features = [("Smart Dataset Upload", "Import structured data with a clear starting point."), ("Automatic Data Cleaning", "Identify missing values, duplicates, and outliers."), ("Exploratory Data Analysis", "Understand trends and relationships visually."), ("Interactive Dashboards", "Make key performance indicators easy to explore."), ("Machine Learning", "Build classification and regression baselines."), ("Forecasting", "Project future patterns from time-based data."), ("AI Insights", "Convert analytical findings into useful narratives."), ("Customer Analytics", "Discover valuable segments and behaviour patterns."), ("Export Center", "Prepare outcomes for reporting and sharing.")]
    feature_html = "".join(f'<div class="home-about-card home-about-feature"><b>&diams;</b><div><h3>{title}</h3><p>{description}</p></div></div>' for title, description in features)
    st.markdown(f'<div class="home-about-grid home-about-feature-grid">{feature_html}</div>', unsafe_allow_html=True)

    section_heading("Workflow Timeline", "A clear path from raw dataset to usable result.")
    steps = ["Upload Dataset", "Data Cleaning", "EDA", "Business Dashboard", "Machine Learning", "Forecasting", "AI Insights", "Export Results"]
    step_html = "".join(f'<div class="home-about-card home-about-step"><b>&diams;</b><span>{step}</span></div>' for step in steps)
    st.markdown(f'<div class="home-about-workflow">{step_html}</div>', unsafe_allow_html=True)

    section_heading("Supported Dataset Types", "InsightAI automatically adapts to different structured datasets.")
    datasets = ["Sales Data", "Finance Data", "Healthcare Data", "Education Data", "Retail Data", "HR Data", "Marketing Data", "Customer Data", "Manufacturing Data", "Inventory Data", "Business Analytics Data"]
    dataset_html = "".join(f'<div class="home-about-card home-about-small-card"><b>&diams;</b><span>{dataset}</span></div>' for dataset in datasets)
    st.markdown(f'<div class="home-about-grid home-about-dataset-grid">{dataset_html}</div>', unsafe_allow_html=True)

    section_heading("Performance Highlights", "Designed to make sophisticated analysis accessible.")
    highlights = ["Automatic Column Detection", "AutoML", "Interactive Charts", "Cross Validation", "Forecasting", "AI Insights", "Responsive UI", "Export Support"]
    highlight_html = "".join(f'<div class="home-about-card home-about-highlight"><b>&diams;</b><span>{highlight}</span></div>' for highlight in highlights)
    st.markdown(f'<div class="home-about-grid home-about-highlight-grid">{highlight_html}</div>', unsafe_allow_html=True)

    developer = st.container()
    with developer:
        section_heading("Developer", "")
        st.markdown('<div class="home-about-card home-about-developer"><div class="home-about-avatar">HR</div><h3>Habeeb Rahman</h3></div>', unsafe_allow_html=True)
def render_about() -> None:
    """Render product information only; workspace data and session state remain untouched."""
    st.markdown("""
    <section class="about-hero"><div class="about-hero-content"><div class="about-eyebrow">✦ INTELLIGENT ANALYTICS, MADE APPROACHABLE</div><h1>InsightAI</h1><h2>AI-Powered Automated Data Analysis, Machine Learning &amp; Forecasting Platform</h2><p>InsightAI enables users to upload structured datasets and automatically perform data cleaning, exploratory data analysis, business intelligence, machine learning, forecasting, and AI-generated insights through an easy-to-use interface.</p><div class="about-hero-tags"><span>Data Science</span><span>Machine Learning</span><span>Business Intelligence</span></div></div><div class="about-ai-glass"><div>✦</div><strong>◈</strong><span>AI</span></div></section>
    """, unsafe_allow_html=True)

    def heading(number: str, title: str, subtitle: str) -> None:
        st.markdown(f'<div class="about-section-heading"><span>{number}</span><div><h2>{title}</h2><p>{subtitle}</p></div></div>', unsafe_allow_html=True)

    heading("01", "Project overview", "A focused workspace for practical, end-to-end data intelligence.")
    st.markdown("""<div class="about-overview-card"><div class="about-overview-intro"><div>◌</div><h3>Built for insight</h3><p>One polished interface for the core stages of a modern analytics workflow.</p></div><div class="about-spec-grid"><div><span>Project name</span><strong>InsightAI</strong></div><div><span>Version</span><strong>1.0</strong></div><div><span>Category</span><strong>Data Science Web Application</strong></div><div><span>Project type</span><strong>Final Year B.Sc Computer Science Project</strong></div><div><span>Platform</span><strong>Web Application</strong></div><div><span>Language &amp; framework</span><strong>Python · Streamlit</strong></div></div></div>""", unsafe_allow_html=True)

    heading("02", "Technology stack", "Reliable Python tools powering every analytical layer.")
    technologies = [("🐍", "Python", "Core language"), ("⚡", "Streamlit", "Web interface"), ("▦", "Pandas", "Data preparation"), ("∑", "NumPy", "Numerical computing"), ("◫", "Scikit-Learn", "Machine learning"), ("◉", "Plotly", "Interactive charts"), ("▤", "Matplotlib", "Data visualisation"), ("⌁", "Statsmodels", "Forecasting"), ("⬡", "Joblib", "Model persistence")]
    cards = "".join(f'<div class="about-tech-card"><b>{icon}</b><div><strong>{name}</strong><span>{role}</span></div></div>' for icon, name, role in technologies)
    st.markdown(f'<div class="about-tech-grid">{cards}</div>', unsafe_allow_html=True)

    heading("03", "Core features", "Purpose-built capabilities that turn data into action.")
    features = [("↑", "Smart Dataset Upload", "Bring CSV and Excel data into one workspace."), ("✧", "Automatic Data Cleaning", "Prepare data with guided cleaning tools."), ("◌", "Missing Value Detection", "Spot incomplete records at a glance."), ("⧉", "Duplicate Detection", "Identify repeated records before analysis."), ("⌁", "Outlier Detection", "Surface unusual values worth investigating."), ("◉", "Exploratory Data Analysis", "Discover distributions, trends, and patterns."), ("▦", "Interactive Dashboards", "Explore key metrics through visual dashboards."), ("◈", "Business Analytics", "Translate data into business-ready views."), ("⚙", "Machine Learning", "Build practical predictive models from data."), ("✦", "Automatic Model Selection", "Start with suitable baseline model choices."), ("⊞", "Classification", "Predict categories and discrete outcomes."), ("↗", "Regression", "Estimate continuous values with confidence."), ("✓", "Cross Validation", "Evaluate models across multiple data splits."), ("⌘", "Leakage Detection", "Help recognise features that may leak targets."), ("⌁", "Forecasting", "Project future trends from time-based data."), ("✧", "AI Insights", "Turn findings into clear, actionable narratives."), ("◎", "Customer Analytics", "Understand segments, value, and behaviour."), ("↓", "Export Center", "Package results for sharing and reporting.")]
    cards = "".join(f'<article class="about-feature-card"><b>{icon}</b><div><h3>{title}</h3><p>{description}</p></div></article>' for icon, title, description in features)
    st.markdown(f'<div class="about-feature-grid">{cards}</div>', unsafe_allow_html=True)

    heading("04", "From upload to outcome", "A connected workflow, designed to keep analysis moving.")
    workflow = [("↑", "Upload Dataset"), ("✧", "Data Cleaning"), ("◉", "EDA"), ("▦", "Business Dashboard"), ("⚙", "Machine Learning"), ("⌁", "Forecasting"), ("✦", "AI Insights"), ("↓", "Export Results")]
    steps = "".join(f'<div class="about-flow-step"><b>{icon}</b><span>{name}</span></div>' for icon, name in workflow)
    st.markdown(f'<div class="about-workflow">{steps}</div>', unsafe_allow_html=True)

    heading("05", "Designed for your data", "InsightAI automatically adapts to different structured datasets.")
    datasets = [("↗", "Sales Data"), ("₹", "Finance Data"), ("✚", "Healthcare Data"), ("▣", "Education Data"), ("▤", "Retail Data"), ("♙", "HR Data"), ("◎", "Marketing Data"), ("☺", "Customer Data"), ("⚙", "Manufacturing Data"), ("▥", "Inventory Data"), ("◈", "Business Analytics Data")]
    cards = "".join(f'<div class="about-dataset-card"><b>{icon}</b>{name}</div>' for icon, name in datasets)
    st.markdown(f'<div class="about-dataset-grid">{cards}</div>', unsafe_allow_html=True)

    heading("06", "Performance highlights", "Capabilities that make serious analysis feel effortless.")
    highlights = ["Automatic Column Detection", "AutoML", "Interactive Charts", "Cross Validation", "Forecasting", "AI Insights", "Responsive UI", "Export Support"]
    cards = "".join(f'<div class="about-kpi-card"><b>{index:02}</b><span>{label}</span><i>●</i></div>' for index, label in enumerate(highlights, 1))
    st.markdown(f'<div class="about-kpi-grid">{cards}</div>', unsafe_allow_html=True)

    developer_col, future_col = st.columns([1, 1.35], gap="large")
    with developer_col:
        heading("07", "Developer", "The person behind InsightAI.")
        st.markdown("""<div class="about-developer-card"><div class="about-avatar">HR</div><small>DEVELOPER</small><h3>Habeeb Rahman</h3><p>B.Sc Computer Science Graduate</p><div><span>Data Science Enthusiast</span><span>Python Developer</span><span>Machine Learning Enthusiast</span></div></div>""", unsafe_allow_html=True)
    with future_col:
        heading("08", "Future enhancements", "The next horizon for the platform.")
        future = ["Cloud Deployment", "Deep Learning", "Explainable AI", "LLM Integration", "Real-time Analytics", "Database Connectivity", "User Authentication", "PDF Reports", "Voice Assistant"]
        items = "".join(f'<div class="about-timeline-item"><b></b>{item}</div>' for item in future)
        st.markdown(f'<div class="about-timeline">{items}</div>', unsafe_allow_html=True)
    st.markdown('<footer class="about-footer"><span>InsightAI v1.0</span><span>Developed by Habeeb Rahman</span><span>© 2026 All Rights Reserved</span></footer>', unsafe_allow_html=True)


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-logo">
                <img class="logo-image" src="{LOGO_DATA_URI}" alt="InsightAI logo" />
                <div class="logo-mark">🟠</div>
                <div>
                    <div class="logo-title">InsightAI</div>
                    <div class="logo-sub">AI Retail Intelligence</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.radio(
            "Navigation",
            PAGES,
            key="sidebar_navigation",
            on_change=sync_sidebar_navigation,
        )

        st.markdown("---")
        dataset_loaded = st.session_state.df_clean is not None
        forecast_ready = has_forecast_inputs()
        workflow_progress = 0
        if dataset_loaded:
            workflow_progress += 70
        if forecast_ready:
            workflow_progress += 30

        if dataset_loaded:
            df = st.session_state.df_clean
            dataset_name = st.session_state.uploaded_filename or "Active dataset"
            dataset_meta = f"{df.shape[0]:,} rows | {df.shape[1]:,} columns"
            unlocked_tools = "EDA, Dashboard, ML, Insights"
            next_action = "Explore patterns in EDA or open the dashboard."
        else:
            dataset_name = "No dataset yet"
            dataset_meta = "Upload CSV or Excel to start"
            unlocked_tools = "Waiting for data"
            next_action = "Open Data Upload and add your file."

        if forecast_ready:
            next_action = "Forecasting is ready for time-based analysis."

        st.markdown("### Workspace Pulse")
        st.markdown(
            f"""
            <div class="workspace-pulse" style="--pulse-progress: {workflow_progress}%;">
                <div class="pulse-orbit">
                    <div class="pulse-core">{workflow_progress}%</div>
                </div>
                <div class="pulse-copy">
                    <div class="pulse-eyebrow">Live readiness</div>
                    <div class="pulse-title">{dataset_name}</div>
                    <div class="pulse-meta">{dataset_meta}</div>
                </div>
                <div class="pulse-progress">
                    <span></span>
                </div>
                <div class="pulse-grid">
                    <div>
                        <span>Unlocked</span>
                        <strong>{unlocked_tools}</strong>
                    </div>
                    <div>
                        <span>Forecast</span>
                        <strong>{"Ready" if forecast_ready else "Needs date + value"}</strong>
                    </div>
                </div>
                <div class="pulse-next">
                    <span>Next</span>
                    <strong>{next_action}</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="project-status">
                <div><span>Dataset Loaded</span><strong>{"✅" if dataset_loaded else "❌"}</strong></div>
                <div><span>EDA Ready</span><strong>{"✅" if dataset_loaded else "❌"}</strong></div>
                <div><span>Dashboard Ready</span><strong>{"✅" if dataset_loaded else "❌"}</strong></div>
                <div><span>Forecast Ready</span><strong>{"✅" if forecast_ready else "❌"}</strong></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("---")
        st.markdown("### Dataset History")
        dataset_history = st.session_state.dataset_history
        if dataset_history:
            for index, item in enumerate(dataset_history[:5]):
                is_current = item["filename"] == st.session_state.uploaded_filename
                label = f"{item['filename']}  |  {item['rows']:,} x {item['columns']}"
                if is_current:
                    st.caption(f"Active: {label}")
                elif st.button(label, key=f"dataset_history_{index}", use_container_width=True):
                    restore_dataset(item)
        else:
            st.caption("Uploaded datasets will appear here.")

        with st.expander("Advanced"):
            if st.button("Clear Dataset History", key="clear_dataset_history", use_container_width=True):
                st.session_state.dataset_history = []
                st.rerun()
            if st.session_state.df_clean is not None:
                if st.button("Reset Dataset", key="reset_dataset", use_container_width=True):
                    reset_dataset()
            else:
                st.caption("Load a dataset to unlock dataset actions.")

        st.markdown("---")
        if st.session_state.df_clean is not None:
            df = st.session_state.df_clean
            st.markdown(
                f"""
                <div class="dataset-status">
                    <div class="status-dot"></div>
                    <div>
                        <div class="status-title">Dataset Loaded</div>
                        <div class="status-meta">{df.shape[0]:,} rows · {df.shape[1]} columns</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.warning("No dataset loaded")

        st.markdown("---")
        st.caption("Use the sidebar to move between pages.")


def render_branding() -> None:
    st.markdown(
        f"""
        <div class="app-branding">
            <img class="app-branding-logo" src="{LOGO_DATA_URI}" alt="InsightAI logo" />
            <div class="app-branding-copy">
                <div class="app-branding-title">InsightAI</div>
                <div class="app-branding-subtitle">
                    Retail analytics dashboard for data upload, EDA, and business reporting
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


render_sidebar()
page = st.session_state.active_page

if page != PAGE_HOME:
    render_branding()

if page == PAGE_HOME:
    render_home()
elif page == PAGE_UPLOAD:
    render_data_upload()
elif page == PAGE_EDA:
    render_eda()
elif page == PAGE_DASHBOARD:
    render_dashboard()
elif page == PAGE_MODEL_BUILDING:
    render_model_building()
elif page == PAGE_FORECASTING:
    render_forecasting()
elif page == PAGE_CUSTOMER_ANALYTICS:
    render_customer_analytics()
elif page == PAGE_AI_INSIGHTS:
    render_ai_insights()
elif page == PAGE_EXPORT_CENTER:
    render_export_center()
else:
    st.error("Page not found. Returning to Home.")
    st.session_state.active_page = DEFAULT_PAGE
    st.rerun()
