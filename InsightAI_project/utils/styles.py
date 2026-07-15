"""
utils/styles.py
Safe InsightAI orange-white Streamlit styling.
This version keeps the native Streamlit sidebar visible.
"""

import streamlit as st


def inject_css():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=Outfit:wght@500;600;700;800;900&display=swap');

        :root {
            --bg-main: #ffffff;
            --bg-soft: #fff7ed;
            --bg-panel: #ffffff;
            --orange: #f97316;
            --orange-light: #fb923c;
            --orange-soft: #ffedd5;
            --orange-dark: #c2410c;
            --text-main: #111827;
            --text-muted: #6b7280;
            --text-secondary: #4b5563;
            --border: #e5e7eb;
            --shadow: 0 10px 30px rgba(249, 115, 22, 0.10);
            --radius: 18px;
        }

        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif !important;
            color: var(--text-main) !important;
        }

        .stApp {
            background:
                radial-gradient(circle at top left, rgba(249,115,22,.14), transparent 30%),
                radial-gradient(circle at bottom right, rgba(251,146,60,.12), transparent 35%),
                linear-gradient(180deg, #ffffff 0%, #fffaf5 100%) !important;
        }

        /* Hide Streamlit's deploy/menu controls without hiding the sidebar open arrow. */
        [data-testid="stDeployButton"],
        .stDeployButton,
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        #MainMenu {
            display: none !important;
            visibility: hidden !important;
        }

        header[data-testid="stHeader"] {
            height: 3rem !important;
            background: transparent !important;
        }

        [data-testid="stToolbar"] {
            display: flex !important;
            visibility: visible !important;
            opacity: 1 !important;
            pointer-events: auto !important;
        }

        [data-testid="collapsedControl"],
        [data-testid="baseButton-header"],
        button[kind="header"],
        button[title="Open sidebar"],
        button[title="Close sidebar"] {
            display: inline-flex !important;
            visibility: visible !important;
            opacity: 1 !important;
            pointer-events: auto !important;
            z-index: 999999 !important;
        }

        [data-testid="collapsedControl"] {
            position: fixed !important;
            top: .7rem !important;
            left: .7rem !important;
        }

        /* Keep sidebar visible. Do NOT hide sidebar/toggle. */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #ffffff 0%, #fff7ed 100%) !important;
            border-right: 1px solid rgba(249,115,22,.18) !important;
            box-shadow: 8px 0 30px rgba(249,115,22,.06) !important;
            color: var(--text-main) !important;
        }

        section[data-testid="stSidebar"] * {
            color: var(--text-main) !important;
        }

        section[data-testid="stSidebar"] > div {
            padding: 1.4rem 1rem !important;
        }

        html, body, .stApp, .block-container, .stMarkdown, .stTextInput, .stSelectbox, .stMultiSelect, .stTextArea,
        .stButton > button, .stCheckbox, .stRadio, .streamlit-expanderHeader, .stMetricValue, .stMetricLabel,
        .css-1b0v0im, .css-1v0mbdj, .css-1x0x8po, .css-1p8fsvm {
            color: var(--text-main) !important;
        }

        .stMarkdown p, .stMarkdown div, .stMarkdown span, .stMarkdown li, .stMarkdown a, .stMarkdown strong,
        .stMarkdown em, .stTextInput label, .stCheckbox label, .stRadio label {
            color: var(--text-main) !important;
        }

        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 3rem !important;
            max-width: 1400px !important;
        }

        .sidebar-logo {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: .45rem;
            padding: .75rem;
            border-radius: 18px;
            background: #ffffff;
            border: 1px solid rgba(249,115,22,.20);
            box-shadow: var(--shadow);
            margin-bottom: 1rem;
        }

        .sidebar-logo .logo-image {
            width: 100%;
            height: 92px;
            border-radius: 14px;
            object-fit: cover;
            object-position: center;
            box-shadow: 0 10px 24px rgba(249,115,22,.20);
        }

        .logo-mark {
            display: none !important;
        }

        .logo-title {
            display: none !important;
        }

        .logo-sub {
            margin-top: 2px;
            font-size: .72rem;
            font-weight: 700;
            letter-spacing: .08em;
            color: var(--text-muted);
            text-transform: uppercase;
            text-align: center;
        }

        .hero-card {
            position: relative;
            overflow: hidden;
            padding: 3.2rem 2.4rem;
            border-radius: 24px;
            background:
                radial-gradient(circle at 20% 10%, rgba(255,255,255,.9), transparent 28%),
                linear-gradient(135deg, #fff7ed 0%, #ffedd5 45%, #fb923c 100%);
            border: 1px solid rgba(249,115,22,.22);
            box-shadow: var(--shadow);
            margin-bottom: 2rem;
            animation: fadeSlideUp .55s ease both;
        }

        .hero-card::after {
            content: "";
            position: absolute;
            width: 260px;
            height: 260px;
            border-radius: 50%;
            right: -70px;
            top: -90px;
            background: rgba(255,255,255,.35);
            animation: floatOrb 6s ease-in-out infinite;
        }

        .hero-badge {
            display: inline-flex;
            padding: .4rem .8rem;
            border-radius: 99px;
            background: rgba(255,255,255,.75);
            color: var(--orange-dark);
            font-weight: 800;
            border: 1px solid rgba(249,115,22,.20);
            margin-bottom: 1rem;
        }

        .hero-card h1 {
            font-family: 'Outfit', sans-serif !important;
            font-size: clamp(2rem, 5vw, 4rem);
            font-weight: 900;
            line-height: 1.05;
            color: #7c2d12;
            margin: 0 0 .9rem 0;
            max-width: 820px;
        }

        .hero-card p {
            max-width: 720px;
            font-size: 1.08rem;
            color: #7c2d12;
            line-height: 1.7;
            margin: 0;
        }

        .hero-chips {
            display: flex;
            flex-wrap: wrap;
            gap: .55rem;
            margin-top: 1.25rem;
            max-width: 820px;
        }

        .hero-chips span {
            display: inline-flex;
            align-items: center;
            min-height: 32px;
            padding: .4rem .7rem;
            border-radius: 999px;
            background: rgba(255,255,255,.76);
            border: 1px solid rgba(249,115,22,.22);
            color: #7c2d12 !important;
            font-size: .83rem;
            font-weight: 800;
            box-shadow: 0 6px 16px rgba(124,45,18,.06);
        }

        .feature-card {
            min-height: 255px;
            padding: 1.4rem;
            border-radius: 16px;
            background: #ffffff;
            border: 1px solid rgba(249,115,22,.18);
            box-shadow: var(--shadow);
            transition: all .25s ease;
            animation: fadeSlideUp .55s ease both;
        }

        .feature-card:hover {
            transform: translateY(-4px);
            border-color: var(--orange-light);
            box-shadow: 0 14px 36px rgba(249,115,22,.16);
        }

        .feature-icon {
            font-size: 2rem;
            margin-bottom: .5rem;
        }

        .feature-card h3 {
            font-family: 'Outfit', sans-serif !important;
            color: var(--orange-dark);
            font-weight: 900;
            margin: .25rem 0 .5rem;
        }

        .feature-card p {
            color: var(--text-muted);
            line-height: 1.55;
            margin: 0;
            font-size: .95rem;
        }

        .feature-card ul {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: .45rem .6rem;
            list-style: none;
            padding: 0;
            margin: 1rem 0 0;
        }

        .feature-card li {
            padding: .38rem .5rem;
            border-radius: 10px;
            background: var(--orange-soft);
            color: #7c2d12 !important;
            font-size: .78rem;
            font-weight: 800;
            line-height: 1.25;
        }

        .workflow-strip {
            display: grid;
            grid-template-columns: repeat(6, minmax(0, 1fr));
            gap: .75rem;
            margin: 1rem 0 1.4rem;
        }

        .workflow-strip > div {
            min-height: 84px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            gap: .35rem;
            padding: .9rem;
            border-radius: 14px;
            background: #ffffff;
            border: 1px solid rgba(249,115,22,.18);
            box-shadow: 0 8px 24px rgba(249,115,22,.08);
            color: var(--orange-dark) !important;
            font-weight: 900;
            text-align: center;
        }

        .workflow-strip span {
            color: var(--text-muted) !important;
            font-size: .72rem;
            font-weight: 900;
        }

        .home-footer {
            display: flex;
            justify-content: space-between;
            gap: 1rem;
            margin-top: 1.5rem;
            padding: 1rem 0 .25rem;
            border-top: 1px solid rgba(249,115,22,.22);
            color: var(--text-muted) !important;
            font-size: .9rem;
            font-weight: 700;
        }

        .upload-hero {
            display: grid;
            grid-template-columns: minmax(0, 1.45fr) minmax(280px, .75fr);
            gap: .75rem;
            align-items: stretch;
            margin-bottom: .65rem;
        }

        .upload-hero-main,
        .upload-hero-side,
        .upload-panel,
        .branded-info-card {
            background: #ffffff;
            border: 1px solid rgba(249,115,22,.18);
            box-shadow: var(--shadow);
        }

        .upload-hero-main {
            padding: 1.25rem 1.45rem;
            border-radius: 16px;
            background:
                radial-gradient(circle at 95% 0%, rgba(251,146,60,.20), transparent 30%),
                linear-gradient(135deg, #ffffff 0%, #fff7ed 100%);
        }

        .upload-hero-main h2 {
            font-family: 'Outfit', sans-serif !important;
            font-size: clamp(1.7rem, 3vw, 2.55rem);
            font-weight: 900;
            line-height: 1;
            margin: .35rem 0 .45rem;
            color: #7c2d12 !important;
        }

        .upload-hero-main p {
            max-width: 760px;
            margin: 0;
            color: var(--text-secondary) !important;
            line-height: 1.45;
            font-size: .94rem;
        }

        .upload-hero-side {
            display: grid;
            gap: .45rem;
            padding: .65rem;
            border-radius: 16px;
        }

        .upload-hero-side > div {
            display: flex;
            flex-direction: column;
            gap: .18rem;
            padding: .52rem .65rem;
            border-radius: 12px;
            background: var(--bg-soft);
            border: 1px solid rgba(249,115,22,.16);
        }

        .upload-hero-side span {
            color: var(--text-muted) !important;
            font-size: .68rem;
            font-weight: 800;
            text-transform: uppercase;
        }

        .upload-hero-side strong {
            color: var(--orange-dark) !important;
            font-size: .86rem;
            overflow-wrap: anywhere;
        }

        .upload-hero-side strong.ready {
            color: #15803d !important;
        }

        .upload-hero-side strong.waiting {
            color: #b45309 !important;
        }

        .upload-panel {
            padding: .85rem .95rem .65rem;
            border-radius: 16px;
            margin: .6rem 0 .35rem;
        }

        .upload-panel-header {
            display: flex;
            gap: .75rem;
            align-items: center;
        }

        .upload-card-icon {
            width: 38px;
            height: 38px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            border-radius: 12px;
            background: linear-gradient(135deg, var(--orange), var(--orange-light));
            color: #ffffff !important;
            font-size: 1.05rem;
            font-weight: 900;
        }

        .upload-panel h3 {
            font-family: 'Outfit', sans-serif !important;
            margin: 0 0 .2rem;
            color: var(--orange-dark) !important;
            font-size: 1.12rem;
            font-weight: 900;
        }

        .upload-panel p {
            margin: 0;
            color: var(--text-secondary) !important;
            line-height: 1.35;
            font-size: .88rem;
        }

        .upload-format-chips {
            display: flex;
            flex-wrap: wrap;
            gap: .35rem;
            margin-left: auto;
        }

        .upload-format-chips span {
            padding: .25rem .5rem;
            border-radius: 999px;
            background: var(--orange-soft);
            color: #7c2d12 !important;
            font-size: .72rem;
            font-weight: 900;
        }

        .upload-workflow {
            display: grid;
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: .45rem;
            margin: .55rem 0 .75rem;
        }

        .upload-workflow > div {
            min-height: 48px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            gap: .15rem;
            text-align: center;
            padding: .45rem;
            border-radius: 10px;
            background: #ffffff;
            border: 1px solid rgba(249,115,22,.16);
            box-shadow: 0 6px 18px rgba(249,115,22,.07);
            color: var(--orange-dark) !important;
            font-weight: 900;
        }

        .upload-workflow span {
            color: var(--text-muted) !important;
            font-size: .64rem;
            font-weight: 900;
        }

        .branded-info-card {
            padding: .75rem .9rem;
            border-radius: 12px;
            margin: .5rem 0 .3rem;
            background: linear-gradient(135deg, #ffffff 0%, #fff7ed 100%);
        }

        .branded-info-card strong {
            color: var(--orange-dark) !important;
            font-size: .92rem;
            font-weight: 900;
        }

        .branded-info-card p {
            margin: .2rem 0 0;
            color: var(--text-secondary) !important;
            line-height: 1.4;
            font-size: .86rem;
        }

        [data-testid="stFileUploader"] {
            padding: .15rem 0 0;
        }

        [data-testid="stFileUploader"] section {
            border-color: rgba(249,115,22,.28) !important;
            background: #ffffff !important;
            border-radius: 14px !important;
        }

        .app-branding {
            display: flex;
            align-items: center;
            gap: 1rem;
            background: linear-gradient(135deg, rgba(255,237,213,.95), rgba(255,255,255,.95));
            border: 1px solid rgba(249,115,22,.20);
            border-radius: 22px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1.4rem;
            box-shadow: var(--shadow);
        }

        .app-branding-logo {
            width: min(230px, 38vw);
            height: 72px;
            flex-shrink: 0;
            border-radius: 16px;
            object-fit: cover;
            object-position: 36% center;
            box-shadow: 0 14px 34px rgba(249,115,22,.16);
        }

        .app-branding-copy {
            min-width: 0;
        }

        .app-branding-title {
            font-family: 'Outfit', sans-serif !important;
            font-size: 2.1rem;
            font-weight: 900;
            color: var(--orange-dark);
            line-height: 1;
        }

        .app-branding-subtitle {
            margin-top: .45rem;
            font-size: .98rem;
            color: var(--text-muted);
        }

        .dataset-status {
            display: flex;
            gap: 10px;
            align-items: center;
            padding: .8rem;
            border-radius: 16px;
            background: #ffffff;
            border: 1px solid rgba(249,115,22,.20);
            box-shadow: var(--shadow);
        }

        .project-status {
            display: none !important;
        }

        .workspace-pulse {
            position: relative;
            display: grid;
            grid-template-columns: 72px minmax(0, 1fr);
            gap: .8rem;
            padding: .9rem;
            border-radius: 18px;
            background:
                radial-gradient(circle at 12% 15%, rgba(255,255,255,.95), transparent 34%),
                linear-gradient(135deg, #ffffff 0%, #fff7ed 54%, #ffedd5 100%);
            border: 1px solid rgba(249,115,22,.22);
            box-shadow: 0 14px 34px rgba(249,115,22,.12);
            overflow: hidden;
            animation: pulsePanelIn .45s ease both;
        }

        .workspace-pulse::before {
            content: "";
            position: absolute;
            inset: 0;
            background: linear-gradient(110deg, transparent 0%, rgba(255,255,255,.65) 42%, transparent 72%);
            transform: translateX(-110%);
            animation: pulseSweep 4.5s ease-in-out infinite;
            pointer-events: none;
        }

        .pulse-orbit {
            position: relative;
            width: 64px;
            height: 64px;
            display: grid;
            place-items: center;
            border-radius: 50%;
            background: conic-gradient(var(--orange) var(--pulse-progress, 0%), rgba(249,115,22,.15) 0);
            box-shadow: inset 0 0 0 1px rgba(249,115,22,.10);
            animation: pulseBreathe 2.6s ease-in-out infinite;
        }

        .pulse-orbit::after {
            content: "";
            position: absolute;
            inset: -5px;
            border-radius: 50%;
            border: 1px solid rgba(249,115,22,.25);
            animation: pulseRing 2.6s ease-out infinite;
        }

        .pulse-core {
            width: 48px;
            height: 48px;
            display: grid;
            place-items: center;
            border-radius: 50%;
            background: #ffffff;
            color: var(--orange-dark) !important;
            font-size: .82rem;
            font-weight: 900;
        }

        .pulse-copy {
            min-width: 0;
            align-self: center;
        }

        .pulse-eyebrow,
        .pulse-grid span,
        .pulse-next span {
            color: var(--text-muted) !important;
            font-size: .66rem;
            font-weight: 900;
            letter-spacing: .06em;
            text-transform: uppercase;
        }

        .pulse-title {
            margin-top: .16rem;
            color: var(--text-main) !important;
            font-size: .95rem;
            font-weight: 900;
            line-height: 1.2;
            overflow-wrap: anywhere;
        }

        .pulse-meta {
            margin-top: .18rem;
            color: var(--text-secondary) !important;
            font-size: .76rem;
            font-weight: 700;
            line-height: 1.25;
        }

        .pulse-progress {
            grid-column: 1 / -1;
            height: 8px;
            border-radius: 999px;
            background: rgba(249,115,22,.13);
            overflow: hidden;
        }

        .pulse-progress span {
            display: block;
            width: var(--pulse-progress, 0%);
            height: 100%;
            border-radius: inherit;
            background: linear-gradient(90deg, var(--orange), #22c55e);
            box-shadow: 0 0 14px rgba(249,115,22,.38);
            animation: progressGlow 1.8s ease-in-out infinite;
        }

        .pulse-grid {
            grid-column: 1 / -1;
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: .5rem;
        }

        .pulse-grid > div,
        .pulse-next {
            border-radius: 12px;
            background: rgba(255,255,255,.78);
            border: 1px solid rgba(249,115,22,.14);
            padding: .58rem .62rem;
        }

        .pulse-grid strong,
        .pulse-next strong {
            display: block;
            margin-top: .18rem;
            color: var(--text-main) !important;
            font-size: .76rem;
            font-weight: 900;
            line-height: 1.25;
            overflow-wrap: anywhere;
        }

        .pulse-next {
            grid-column: 1 / -1;
        }

        .dashboard-strip {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: .75rem;
            margin: 1rem 0 1.1rem;
        }

        .dashboard-strip > div {
            min-height: 48px;
            display: flex;
            align-items: center;
            padding: .75rem .9rem;
            border-radius: 12px;
            background: #ffffff;
            border: 1px solid rgba(249,115,22,.18);
            box-shadow: 0 8px 22px rgba(249,115,22,.08);
            color: var(--text-secondary) !important;
            font-size: .84rem;
            font-weight: 700;
            overflow-wrap: anywhere;
        }

        .dashboard-strip strong {
            color: var(--orange-dark) !important;
        }

        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #22c55e;
            box-shadow: 0 0 0 5px rgba(34,197,94,.12);
            flex-shrink: 0;
        }

        .status-title {
            color: #166534;
            font-weight: 800;
            font-size: .86rem;
        }

        .status-meta {
            color: var(--text-muted);
            font-size: .78rem;
            margin-top: 2px;
        }

        .fancy-divider {
            height: 1px;
            background: linear-gradient(90deg, transparent, rgba(249,115,22,.45), transparent);
            margin: 1.5rem 0;
        }

        .stButton > button {
            border-radius: 14px !important;
            border: 1px solid rgba(249,115,22,.25) !important;
            background: #ffffff !important;
            color: var(--orange-dark) !important;
            font-weight: 800 !important;
            transition: all .2s ease !important;
        }

        .stButton > button:hover {
            background: var(--orange-soft) !important;
            border-color: var(--orange) !important;
            color: var(--orange-dark) !important;
            transform: translateY(-1px);
        }

        div[data-testid="stRadio"] label {
            font-weight: 700 !important;
            color: var(--text-main) !important;
        }

        section[data-testid="stSidebar"] div[data-testid="stRadio"] > label {
            font-size: 1.05rem !important;
            font-weight: 900 !important;
            margin-bottom: .45rem !important;
        }

        section[data-testid="stSidebar"] div[data-testid="stRadio"] [role="radiogroup"] label,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] [role="radiogroup"] label p {
            font-size: 1.08rem !important;
            font-weight: 800 !important;
            line-height: 1.35 !important;
        }

        [data-testid="stAlert"] {
            border-radius: 16px !important;
        }

        .stDataFrame {
            border-radius: 16px !important;
            overflow: hidden !important;
        }

        @keyframes fadeSlideUp {
            from {
                opacity: 0;
                transform: translateY(18px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @keyframes floatOrb {
            0%, 100% {
                transform: translateY(0px);
            }
            50% {
                transform: translateY(22px);
            }
        }

        @keyframes pulsePanelIn {
            from {
                opacity: 0;
                transform: translateY(10px) scale(.98);
            }
            to {
                opacity: 1;
                transform: translateY(0) scale(1);
            }
        }

        @keyframes pulseSweep {
            0%, 56% {
                transform: translateX(-115%);
            }
            78%, 100% {
                transform: translateX(115%);
            }
        }

        @keyframes pulseBreathe {
            0%, 100% {
                transform: scale(1);
            }
            50% {
                transform: scale(1.04);
            }
        }

        @keyframes pulseRing {
            0% {
                opacity: .65;
                transform: scale(.92);
            }
            100% {
                opacity: 0;
                transform: scale(1.22);
            }
        }

        @keyframes progressGlow {
            0%, 100% {
                filter: brightness(1);
            }
            50% {
                filter: brightness(1.16);
            }
        }

        /* Heading Styles - Fix white text visibility */
        h1, h2, h3, h4, h5, h6 {
            color: var(--text-main) !important;
        }

        .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4, .stMarkdown h5, .stMarkdown h6 {
            color: var(--text-main) !important;
        }

        .page-heading h2 {
            font-family: 'Outfit', sans-serif !important;
            color: var(--orange-dark) !important;
            font-size: 2rem !important;
            font-weight: 900 !important;
            margin: 0 0 0.5rem 0 !important;
            line-height: 1.2 !important;
        }

        .page-heading p {
            color: var(--text-muted) !important;
            font-size: 1rem !important;
            margin: 0 !important;
            line-height: 1.5 !important;
        }

        .section-heading h3 {
            font-family: 'Outfit', sans-serif !important;
            color: var(--orange) !important;
            font-size: 1.5rem !important;
            font-weight: 800 !important;
            margin: 1.5rem 0 0.75rem 0 !important;
            line-height: 1.2 !important;
        }

        .section-heading p {
            color: var(--text-muted) !important;
            font-size: 0.95rem !important;
            margin: 0 !important;
            line-height: 1.5 !important;
        }

        .kpi-card {
            padding: 1.2rem;
            border-radius: 16px;
            background: #ffffff;
            border: 1px solid rgba(249,115,22,.18);
            box-shadow: var(--shadow);
            text-align: center;
            transition: all .2s ease;
        }

        .kpi-card:hover {
            transform: translateY(-2px);
            border-color: var(--orange);
            box-shadow: 0 8px 24px rgba(249,115,22,.15);
        }

        .kpi-icon {
            font-size: 2rem;
            margin-bottom: 0.5rem;
        }

        .kpi-label {
            color: var(--text-muted);
            font-size: 0.85rem;
            font-weight: 600;
            margin-bottom: 0.5rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        .kpi-value {
            color: var(--text-main);
            font-size: 1.8rem;
            font-weight: 900;
            margin-bottom: 0.5rem;
        }

        .kpi-delta {
            color: #16a34a;
            font-size: 0.85rem;
            font-weight: 700;
        }

        .kpi-delta.neg {
            color: #dc2626;
        }

        .insight-card {
            padding: 1.2rem;
            border-radius: 16px;
            background: #ffffff;
            border: 1px solid rgba(249,115,22,.18);
            box-shadow: var(--shadow);
        }

        .insight-title {
            color: var(--orange-dark);
            font-weight: 800;
            font-size: 1rem;
            margin-bottom: 0.5rem;
        }

        .insight-body {
            color: var(--text-muted);
            font-size: 0.9rem;
            line-height: 1.6;
        }

        .glass-card {
            background: rgba(255,255,255,.7);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(249,115,22,.1);
            border-radius: 16px;
        }

        .fade-in {
            animation: fadeSlideUp .4s ease both;
        }

        /* Business Dashboard: scoped so other application pages stay unchanged. */
        .st-key-business_dashboard {
            --dash-bg: #fafbfc;
            --dash-card: #ffffff;
            --dash-border: #e8edf3;
            --dash-orange: #ff7a00;
            --dash-amber: #ffb347;
            --dash-ink: #111827;
            --dash-muted: #6b7280;
            margin: -.35rem -.7rem 0;
            padding: 1rem;
            border-radius: 8px;
            background: var(--dash-bg);
        }

        .st-key-business_dashboard .dashboard-header {
            display: flex;
            align-items: flex-start;
            gap: 1rem;
            padding: .35rem 0 .9rem;
        }

        .st-key-business_dashboard .dashboard-title-mark {
            width: 42px;
            height: 42px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex: 0 0 42px;
            border-radius: 8px;
            background: linear-gradient(145deg, #ff7a00, #9a3e00);
            color: #ffffff !important;
            font-size: .78rem;
            font-weight: 900;
            box-shadow: 0 8px 18px rgba(255,106,0,.24);
        }

        .st-key-business_dashboard .dashboard-header h1 {
            margin: 0 !important;
            color: var(--dash-ink) !important;
            font-family: 'Outfit', sans-serif !important;
            font-size: 2rem !important;
            line-height: 1.15 !important;
            letter-spacing: 0 !important;
        }

        .st-key-business_dashboard .dashboard-header p {
            margin: .45rem 0 0 !important;
            color: var(--dash-muted) !important;
            font-size: .92rem !important;
        }

        .st-key-business_dashboard .dashboard-badges {
            display: flex;
            flex-wrap: wrap;
            justify-content: flex-end;
            gap: .5rem;
            margin-bottom: .55rem;
        }

        .st-key-business_dashboard .dashboard-badge {
            display: inline-flex;
            align-items: center;
            gap: .4rem;
            min-height: 32px;
            padding: .4rem .65rem;
            border: 1px solid var(--dash-border);
            border-radius: 999px;
            background: var(--dash-card);
            color: var(--dash-muted) !important;
            box-shadow: 0 4px 14px rgba(17,24,39,.05);
            font-size: .76rem;
            font-weight: 700;
        }

        .st-key-business_dashboard .dashboard-badge strong {
            color: var(--dash-ink) !important;
        }

        .st-key-business_dashboard .dashboard-strip {
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: .65rem;
            margin: .65rem 0 .9rem;
        }

        .st-key-business_dashboard .dashboard-strip > div {
            min-height: 82px;
            display: block;
            padding: .8rem;
            border-radius: 8px;
            border: 1px solid var(--dash-border);
            background: var(--dash-card);
            box-shadow: 0 5px 18px rgba(17,24,39,.05);
            transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease;
        }

        .st-key-business_dashboard .dashboard-strip > div:hover {
            transform: translateY(-2px);
            border-color: rgba(255,122,0,.42);
            box-shadow: 0 10px 24px rgba(17,24,39,.08);
        }

        .st-key-business_dashboard .dashboard-strip strong {
            display: block;
            margin-bottom: .2rem;
            color: var(--dash-orange) !important;
            font-size: .72rem;
            text-transform: uppercase;
        }

        .st-key-business_dashboard .dashboard-strip small {
            margin-top: .35rem;
            color: var(--dash-muted) !important;
            line-height: 1.35;
        }

        .st-key-business_dashboard .kpi-card {
            min-height: 174px;
            padding: 1rem;
            border-radius: 8px;
            border: 1px solid var(--dash-border);
            background: linear-gradient(145deg, #ffffff 55%, #fff7ed 100%);
            box-shadow: 0 7px 22px rgba(17,24,39,.06);
            text-align: left;
            position: relative;
            overflow: hidden;
            animation: fadeSlideUp .35s ease both;
        }

        .st-key-business_dashboard .kpi-card::after {
            content: "";
            position: absolute;
            left: 1rem;
            right: 1rem;
            bottom: .8rem;
            height: 18px;
            opacity: .7;
            background:
                linear-gradient(165deg, transparent 0 12%, #ffb347 13% 17%, transparent 18% 31%, #ff7a00 32% 36%, transparent 37% 49%, #ffb347 50% 54%, transparent 55% 68%, #ff7a00 69% 73%, transparent 74%);
        }

        .st-key-business_dashboard .kpi-card:hover {
            transform: translateY(-3px);
            border-color: rgba(255,122,0,.42);
            box-shadow: 0 12px 28px rgba(17,24,39,.09);
        }

        .st-key-business_dashboard .kpi-icon {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 34px;
            height: 34px;
            padding: 0 .5rem;
            border-radius: 7px;
            background: #fff1e6;
            color: var(--dash-orange) !important;
            font-size: .72rem;
            font-weight: 900;
        }

        .st-key-business_dashboard .kpi-label {
            margin: .65rem 0 .2rem;
            color: var(--dash-muted) !important;
            font-size: .72rem;
            letter-spacing: 0 !important;
        }

        .st-key-business_dashboard .kpi-value {
            color: var(--dash-ink) !important;
            font-size: 1.65rem;
            letter-spacing: 0 !important;
        }

        .st-key-business_dashboard .section-heading h3 {
            margin: 1rem 0 .15rem !important;
            color: var(--dash-ink) !important;
            font-size: 1.02rem !important;
            letter-spacing: 0 !important;
        }

        .st-key-business_dashboard div[data-testid="stPlotlyChart"],
        .st-key-business_dashboard .stDataFrame,
        .st-key-business_dashboard .insight-card {
            padding: .55rem;
            border: 1px solid var(--dash-border);
            border-radius: 8px !important;
            background: var(--dash-card);
            box-shadow: 0 7px 22px rgba(17,24,39,.05);
            animation: fadeSlideUp .35s ease both;
        }

        .st-key-business_dashboard .insight-card {
            padding: 1rem;
        }

        .st-key-business_dashboard .insight-title {
            color: var(--dash-ink) !important;
        }

        .st-key-business_dashboard .insight-body {
            color: var(--dash-muted) !important;
        }

        .st-key-dashboard_filters {
            position: sticky;
            top: 2.8rem;
            z-index: 20;
            padding: .65rem .75rem .2rem;
            margin: .35rem 0 .8rem;
            border: 1px solid var(--dash-border);
            border-radius: 8px;
            background: rgba(255,255,255,.94);
            backdrop-filter: blur(12px);
            box-shadow: 0 8px 24px rgba(17,24,39,.07);
        }

        .st-key-business_dashboard .stButton > button,
        .st-key-business_dashboard .stDownloadButton > button {
            min-height: 38px;
            border-radius: 8px !important;
            border-color: var(--dash-border) !important;
            color: var(--dash-ink) !important;
            box-shadow: 0 4px 12px rgba(17,24,39,.04);
        }

        .st-key-business_dashboard div[data-baseweb="select"] > div,
        .st-key-business_dashboard input {
            border-radius: 8px !important;
            border-color: var(--dash-border) !important;
            background: #ffffff !important;
        }

        .st-key-business_dashboard [data-testid="stAlert"] {
            border: 1px dashed #fdba74;
            border-radius: 8px !important;
            background: #fffaf5;
        }

        /* Commercial BI workspace, active only while the dashboard exists. */
        .stApp:has(.st-key-business_dashboard) {
            background: #f7f9fc !important;
        }

        .stApp:has(.st-key-business_dashboard) .block-container {
            max-width: 1600px !important;
            padding-top: 1rem !important;
        }

        .stApp:has(.st-key-business_dashboard) section[data-testid="stSidebar"] {
            background: #ffffff !important;
            border-right: 1px solid #e5eaf0 !important;
            box-shadow: 8px 0 28px rgba(17,24,39,.04) !important;
        }

        .stApp:has(.st-key-business_dashboard) section[data-testid="stSidebar"] * {
            color: #374151 !important;
        }

        .stApp:has(.st-key-business_dashboard) section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(90deg, #e95100, #ff7a00) !important;
            border-radius: 7px !important;
        }

        .stApp:has(.st-key-business_dashboard) section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) * {
            color: #ffffff !important;
        }

        .stApp:has(.st-key-business_dashboard) section[data-testid="stSidebar"] .sidebar-logo,
        .stApp:has(.st-key-business_dashboard) section[data-testid="stSidebar"] .project-status > div {
            background: #ffffff !important;
            border-color: #e5eaf0 !important;
            box-shadow: 0 5px 16px rgba(17,24,39,.05) !important;
        }

        .st-key-business_dashboard {
            --dash-bg: #f7f9fc;
            --dash-card: #ffffff;
            --dash-border: #e5eaf0;
            --dash-orange: #ff6a00;
            --dash-amber: #ff9f1a;
            --dash-ink: #111827;
            --dash-muted: #6b7280;
            background: var(--dash-bg);
            color: var(--dash-ink) !important;
        }

        .st-key-business_dashboard .dashboard-header h1,
        .st-key-business_dashboard .section-heading h3,
        .st-key-business_dashboard .insight-title,
        .st-key-business_dashboard .kpi-value {
            color: var(--dash-ink) !important;
        }

        .st-key-business_dashboard .dashboard-header p,
        .st-key-business_dashboard .insight-body,
        .st-key-business_dashboard .kpi-label {
            color: var(--dash-muted) !important;
        }

        .st-key-business_dashboard .dashboard-badge,
        .st-key-business_dashboard .dashboard-strip > div,
        .st-key-business_dashboard .kpi-card,
        .st-key-business_dashboard div[data-testid="stPlotlyChart"],
        .st-key-business_dashboard .stDataFrame,
        .st-key-business_dashboard .insight-card {
            background: #ffffff !important;
            border-color: var(--dash-border) !important;
            box-shadow: 0 9px 26px rgba(17,24,39,.07) !important;
        }

        .st-key-business_dashboard .dashboard-strip {
            grid-template-columns: repeat(7, minmax(0, 1fr));
        }

        .st-key-business_dashboard .dashboard-strip > div {
            min-height: 76px;
            display: flex;
            align-items: center;
            gap: .65rem;
        }

        .st-key-business_dashboard .dashboard-field-icon {
            width: 34px;
            height: 34px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex: 0 0 34px;
            border-radius: 8px;
            background: #fff1e6;
            color: #ff6a00 !important;
            font-size: 1rem;
        }

        .st-key-business_dashboard .dashboard-field-content {
            min-width: 0;
            display: block;
        }

        .st-key-business_dashboard .dashboard-field-content b {
            display: block;
            overflow: hidden;
            color: #111827 !important;
            font-size: .82rem;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .st-key-business_dashboard .dashboard-field-content small {
            display: block;
            overflow: hidden;
            margin-top: .18rem;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .st-key-business_dashboard .dashboard-badge strong,
        .st-key-business_dashboard .dashboard-strip > div,
        .st-key-business_dashboard .dashboard-strip small {
            color: #4b5563 !important;
        }

        .st-key-business_dashboard .kpi-card {
            min-height: 150px;
            background: linear-gradient(145deg, #ffffff 58%, #fff7ed 100%) !important;
        }

        .st-key-business_dashboard .kpi-card::after {
            filter: saturate(1.4);
            opacity: .85;
        }

        .st-key-business_dashboard .stButton > button,
        .st-key-business_dashboard .stDownloadButton > button,
        .st-key-business_dashboard div[data-baseweb="select"] > div,
        .st-key-business_dashboard input {
            background: #ffffff !important;
            border-color: var(--dash-border) !important;
            color: #111827 !important;
        }

        .st-key-business_dashboard label,
        .st-key-business_dashboard label p,
        .st-key-business_dashboard .stCaption,
        .st-key-business_dashboard [data-testid="stCaptionContainer"] p {
            color: #6b7280 !important;
        }

        .st-key-dashboard_filters {
            position: sticky;
            top: 2.7rem;
            z-index: 20;
            background: #ffffff;
            border-color: var(--dash-border);
            box-shadow: 0 10px 28px rgba(17,24,39,.09);
            box-shadow: none;
        }

        .st-key-business_dashboard [data-testid="stExpander"] {
            border: 1px solid var(--dash-border) !important;
            border-radius: 8px !important;
            background: #ffffff !important;
        }

        .st-key-business_dashboard [data-testid="stAlert"] {
            background: #fffaf5 !important;
            border-color: #fed7aa !important;
            color: #374151 !important;
        }

        .st-key-business_dashboard .dashboard-empty-state {
            min-height: 180px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: .55rem;
            text-align: center;
        }

        .st-key-business_dashboard .dashboard-empty-state span {
            width: 44px;
            height: 44px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 8px;
            background: #fff1e6;
            color: #ff6a00 !important;
            font-size: 1.25rem;
        }

        .st-key-business_dashboard .dashboard-empty-state p {
            max-width: 260px;
            margin: 0 !important;
            color: #6b7280 !important;
            font-size: .86rem;
        }

        .st-key-business_dashboard .fancy-divider {
            background: linear-gradient(90deg, transparent, #d8dee7, transparent);
        }

        @supports (animation-timeline: view()) {
            .st-key-business_dashboard .dashboard-strip > div,
            .st-key-business_dashboard .kpi-card,
            .st-key-business_dashboard div[data-testid="stPlotlyChart"],
            .st-key-business_dashboard .stDataFrame,
            .st-key-business_dashboard .insight-card {
                animation-name: dashboardReveal;
                animation-duration: 1ms;
                animation-fill-mode: both;
                animation-timeline: view();
                animation-range: entry 5% cover 24%;
            }
        }

        @keyframes dashboardReveal {
            from {
                opacity: 0;
                transform: translateY(14px) scale(.99);
            }
            to {
                opacity: 1;
                transform: translateY(0) scale(1);
            }
        }

        /* Home-page About section: a consistent three-tier type scale and card system. */
        .home-stat-card,.home-about-card { box-sizing:border-box; border:1px solid rgba(249,115,22,.26); border-radius:16px; background:#fff; box-shadow:0 8px 22px rgba(249,115,22,.08); }
        .home-stat-card { min-height:92px; padding:20px; }.home-stat-card span { display:block; color:var(--text-muted)!important; font-size:.82rem; }.home-stat-card strong { display:block; margin-top:.35rem; color:var(--orange-dark)!important; font-family:'Outfit',sans-serif!important; font-size:1.55rem; line-height:1; }
        .home-about-anchor { height:1px; margin-top:2.5rem; }.home-about-heading { margin:0 0 1rem; text-align:left; }.home-about-heading h2 { margin:0; color:var(--text-main)!important; font-family:'Outfit',sans-serif!important; font-size:1.45rem; line-height:1.25; }.home-about-heading p { margin:.3rem 0 0; color:var(--text-muted)!important; font-size:.9rem; line-height:1.5; }
        .home-about-card { padding:22px; transition:transform .2s ease,box-shadow .2s ease,border-color .2s ease; }.home-about-card:hover { transform:translateY(-3px); border-color:var(--orange-light); box-shadow:0 14px 28px rgba(249,115,22,.15); }.home-about-card b { display:grid; place-items:center; width:28px; height:28px; flex:0 0 28px; border-radius:8px; background:var(--orange-soft); color:var(--orange-dark)!important; font-size:.75rem; line-height:1; }
        .home-about-intro { min-height:184px; display:flex; flex-direction:column; align-items:flex-start; justify-content:center; background:linear-gradient(145deg,#fff,#fff7ed); }.home-about-intro h3,.home-about-feature h3,.home-about-developer h3 { margin:.75rem 0 .3rem; color:var(--text-main)!important; font-family:'Outfit',sans-serif!important; font-size:1rem; }.home-about-intro p,.home-about-feature p,.home-about-developer p { margin:0; color:var(--text-muted)!important; font-size:.88rem; line-height:1.55; }
        .home-about-facts { min-height:184px; display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); align-content:center; gap:0; padding:10px; }.home-about-facts>div { min-width:0; padding:12px; }.home-about-facts span { display:block; overflow:hidden; color:var(--text-muted)!important; font-size:.75rem; text-overflow:ellipsis; white-space:nowrap; }.home-about-facts strong { display:block; overflow:hidden; margin-top:.22rem; color:var(--text-main)!important; font-size:.86rem; text-overflow:ellipsis; white-space:nowrap; }
        .home-about-grid { display:grid; gap:14px; }.home-about-tech-grid { grid-template-columns:repeat(6,minmax(0,1fr)); }.home-about-dataset-grid { grid-template-columns:repeat(4,minmax(0,1fr)); }.home-about-small-card { min-height:74px; display:flex; align-items:center; gap:10px; padding:18px; }.home-about-small-card span,.home-about-highlight span,.home-about-step span { overflow:hidden; color:var(--text-secondary)!important; font-size:.86rem; font-weight:700; text-overflow:ellipsis; white-space:nowrap; }
        .home-about-feature-grid { grid-template-columns:repeat(3,minmax(0,1fr)); }.home-about-feature { min-height:128px; display:flex; align-items:center; gap:12px; }.home-about-feature h3 { margin:0 0 .25rem; }.home-about-feature p { font-size:.82rem; }
        .home-about-workflow { display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:10px; }.home-about-step { min-height:92px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; padding:15px 8px; text-align:center; }.home-about-step span { font-size:.76rem; }
        .home-about-highlight-grid { grid-template-columns:repeat(4,minmax(0,1fr)); }.home-about-highlight { min-height:84px; display:flex; align-items:center; gap:10px; padding:18px; }.home-about-highlight span { white-space:normal; line-height:1.35; }
        .home-about-developer { min-height:214px; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; }.home-about-avatar { display:grid; place-items:center; width:58px; height:58px; border-radius:50%; background:linear-gradient(135deg,var(--orange),var(--orange-dark)); color:#fff!important; font-family:'Outfit',sans-serif!important; font-size:1rem; font-weight:900; }.home-about-developer h3 { margin:.7rem 0 .2rem; }.home-about-developer>span { margin-top:.8rem; color:var(--orange-dark)!important; font-size:.75rem; font-weight:700; line-height:1.45; }
        .home-about-developer { min-height:150px; }.home-about-developer p,.home-about-developer>span { display:none; }
        .home-about-future { min-height:214px; display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); align-content:center; gap:8px 14px; }.home-about-future-item { display:flex; align-items:center; gap:8px; min-width:0; color:var(--text-secondary)!important; font-size:.82rem; font-weight:700; white-space:nowrap; }.home-about-future-item b { width:18px; height:18px; flex-basis:18px; border-radius:6px; font-size:.55rem; }
        .home-footer { justify-content:center; flex-wrap:wrap; margin-top:2.5rem; color:#9ca3af!important; font-size:.78rem; font-weight:600; text-align:center; }

        /* Legacy standalone About page styles retained only for backward-compatible code paths. */
        .about-hero { position:relative; display:grid; grid-template-columns:minmax(0,1fr) 210px; gap:2rem; align-items:center; overflow:hidden; padding:clamp(2rem,5vw,4rem); border-radius:26px; background:linear-gradient(135deg,#9a3412 0%,#ea580c 48%,#fb923c 100%); box-shadow:0 20px 45px rgba(194,65,12,.25); }
        .about-hero:before,.about-hero:after { content:""; position:absolute; border-radius:50%; background:rgba(255,255,255,.12); pointer-events:none; }
        .about-hero:before { width:400px; height:400px; right:-180px; top:-190px; }.about-hero:after { width:250px; height:250px; left:35%; bottom:-180px; }
        .about-hero-content,.about-ai-glass { position:relative; z-index:1; }.about-eyebrow { color:#ffedd5!important; font-size:.72rem; font-weight:900; letter-spacing:.11em; }.about-hero h1 { margin:.55rem 0 .2rem; color:#fff!important; font-family:'Outfit',sans-serif!important; font-size:clamp(3rem,7vw,5.5rem); line-height:.95; }.about-hero h2 { max-width:800px; margin:0; color:#fff!important; font-size:clamp(1.1rem,2.3vw,1.65rem); line-height:1.3; }.about-hero p { max-width:760px; margin:1rem 0 0; color:#fff7ed!important; font-size:1rem; line-height:1.7; }.about-hero-tags { display:flex; flex-wrap:wrap; gap:.5rem; margin-top:1.25rem; }.about-hero-tags span { padding:.4rem .72rem; border:1px solid rgba(255,255,255,.30); border-radius:999px; background:rgba(255,255,255,.14); color:#fff!important; font-size:.78rem; font-weight:800; }.about-ai-glass { display:flex; flex-direction:column; align-items:center; justify-content:center; width:190px; height:190px; border:1px solid rgba(255,255,255,.4); border-radius:30px; background:rgba(255,255,255,.18); box-shadow:inset 0 1px rgba(255,255,255,.5),0 18px 35px rgba(124,45,18,.20); backdrop-filter:blur(10px); color:#fff!important; }.about-ai-glass div { align-self:flex-end; margin:0 22px -10px 0; font-size:1.25rem; }.about-ai-glass strong { font-size:4.5rem; line-height:.85; color:#fff!important; }.about-ai-glass span { margin-top:10px; font-weight:900; letter-spacing:.18em; }
        .about-section-heading { display:flex; align-items:center; gap:.85rem; margin:2.6rem 0 1rem; }.about-section-heading>span { display:grid; place-items:center; width:34px; height:34px; flex:0 0 34px; border-radius:10px; background:var(--orange-soft); color:var(--orange-dark)!important; font-size:.7rem; font-weight:900; }.about-section-heading h2 { margin:0; font-family:'Outfit',sans-serif!important; color:var(--text-main)!important; font-size:1.45rem; }.about-section-heading p { margin:.16rem 0 0; color:var(--text-muted)!important; font-size:.88rem; }
        .about-overview-card { display:grid; grid-template-columns:minmax(200px,.65fr) minmax(0,1.35fr); overflow:hidden; border:1px solid rgba(249,115,22,.18); border-radius:20px; background:#fff; box-shadow:var(--shadow); }.about-overview-intro { padding:1.8rem; background:linear-gradient(145deg,#fff7ed,#ffedd5); }.about-overview-intro>div { width:42px; height:42px; display:grid; place-items:center; border-radius:12px; background:#fff; color:var(--orange)!important; font-size:1.6rem; }.about-overview-intro h3 { margin:.8rem 0 .35rem; color:var(--orange-dark)!important; }.about-overview-intro p { margin:0; color:var(--text-secondary)!important; line-height:1.55; font-size:.9rem; }.about-spec-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); }.about-spec-grid>div { padding:1.1rem 1.35rem; border-bottom:1px solid #f3f4f6; }.about-spec-grid>div:nth-child(odd) { border-right:1px solid #f3f4f6; }.about-spec-grid span,.about-tech-card span { display:block; color:var(--text-muted)!important; font-size:.75rem; }.about-spec-grid strong { display:block; margin-top:.2rem; color:var(--text-main)!important; font-size:.9rem; }
        .about-tech-grid,.about-feature-grid,.about-dataset-grid,.about-kpi-grid { display:grid; gap:.8rem; }.about-tech-grid { grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); }.about-tech-card { display:flex; align-items:center; gap:.8rem; padding:1rem; border:1px solid rgba(249,115,22,.16); border-radius:15px; background:#fff; box-shadow:0 8px 20px rgba(249,115,22,.06); transition:transform .2s,box-shadow .2s; }.about-tech-card:hover,.about-feature-card:hover,.about-dataset-card:hover { transform:translateY(-3px); box-shadow:0 14px 26px rgba(249,115,22,.14); }.about-tech-card>b,.about-feature-card>b,.about-dataset-card>b { display:grid; place-items:center; width:38px; height:38px; flex:0 0 38px; border-radius:11px; background:var(--orange-soft); color:var(--orange-dark)!important; font-size:1.1rem; }.about-tech-card strong { display:block; color:var(--text-main)!important; font-size:.9rem; }
        .about-feature-grid { grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); }.about-feature-card { display:flex; gap:.8rem; padding:1rem; min-height:104px; border:1px solid #f0f1f3; border-radius:15px; background:#fff; box-shadow:0 8px 20px rgba(17,24,39,.04); transition:transform .2s,box-shadow .2s; }.about-feature-card h3 { margin:.05rem 0 .3rem; color:var(--text-main)!important; font-size:.92rem; }.about-feature-card p { margin:0; color:var(--text-muted)!important; font-size:.8rem; line-height:1.45; }
        .about-workflow { display:flex; gap:.45rem; align-items:stretch; overflow-x:auto; padding:.25rem 0 .6rem; }.about-flow-step { position:relative; min-width:120px; flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:.45rem; padding:1rem .65rem; border:1px solid rgba(249,115,22,.18); border-radius:14px; background:#fff; text-align:center; box-shadow:0 8px 18px rgba(249,115,22,.06); }.about-flow-step:not(:last-child):after { content:'→'; position:absolute; right:-.67rem; z-index:2; color:var(--orange)!important; font-weight:900; }.about-flow-step b { color:var(--orange-dark)!important; font-size:1.4rem; }.about-flow-step span { color:var(--text-main)!important; font-size:.77rem; font-weight:800; }
        .about-dataset-grid { grid-template-columns:repeat(auto-fit,minmax(175px,1fr)); }.about-dataset-card { display:flex; align-items:center; gap:.6rem; padding:.8rem; border:1px solid rgba(249,115,22,.15); border-radius:13px; background:#fffaf5; color:var(--text-secondary)!important; font-size:.84rem; font-weight:800; transition:transform .2s,box-shadow .2s; }.about-dataset-card>b { width:31px; height:31px; flex-basis:31px; border-radius:9px; font-size:.9rem; }
        .about-kpi-grid { grid-template-columns:repeat(4,minmax(0,1fr)); }.about-kpi-card { position:relative; min-height:104px; padding:1rem; overflow:hidden; border-radius:15px; background:linear-gradient(145deg,#fff,#fff7ed); border:1px solid rgba(249,115,22,.18); }.about-kpi-card>b { display:block; color:var(--orange)!important; font-size:.78rem; }.about-kpi-card span { display:block; max-width:120px; margin-top:.6rem; color:var(--text-main)!important; font-size:.84rem; font-weight:800; line-height:1.3; }.about-kpi-card i { position:absolute; right:13px; bottom:10px; color:#fed7aa!important; font-style:normal; }
        .about-developer-card { padding:1.7rem; border:1px solid rgba(249,115,22,.18); border-radius:20px; background:linear-gradient(150deg,#fff,#fff7ed); box-shadow:var(--shadow); text-align:center; }.about-avatar { width:78px; height:78px; display:grid; place-items:center; margin:auto; border:4px solid #fff; border-radius:50%; background:linear-gradient(135deg,#f97316,#c2410c); box-shadow:0 8px 20px rgba(194,65,12,.23); color:#fff!important; font-family:'Outfit',sans-serif!important; font-size:1.45rem; font-weight:900; }.about-developer-card small { display:block; margin-top:.9rem; color:var(--orange-dark)!important; font-size:.65rem; font-weight:900; letter-spacing:.1em; }.about-developer-card h3 { margin:.3rem 0; color:var(--text-main)!important; }.about-developer-card p { margin:0; color:var(--text-muted)!important; font-size:.85rem; }.about-developer-card>div:last-child { display:flex; flex-wrap:wrap; justify-content:center; gap:.4rem; margin-top:1rem; }.about-developer-card>div:last-child span { padding:.33rem .5rem; border-radius:99px; background:#fff; border:1px solid #fed7aa; color:var(--orange-dark)!important; font-size:.68rem; font-weight:800; }
        .about-timeline { padding:1rem 1.25rem; border-left:2px solid #fed7aa; background:#fff; border-radius:0 16px 16px 0; box-shadow:0 8px 20px rgba(17,24,39,.04); }.about-timeline-item { display:flex; align-items:center; gap:.7rem; min-height:29px; color:var(--text-secondary)!important; font-size:.86rem; font-weight:700; }.about-timeline-item b { width:8px; height:8px; flex:0 0 8px; border-radius:50%; background:var(--orange); box-shadow:0 0 0 4px var(--orange-soft); }.about-footer { display:flex; justify-content:center; flex-wrap:wrap; gap:.6rem 1.4rem; margin-top:3rem; padding-top:1.25rem; border-top:1px solid rgba(249,115,22,.16); color:#9ca3af!important; font-size:.77rem; }

        @media (max-width: 1200px) {
            .st-key-business_dashboard .dashboard-strip {
                grid-template-columns: repeat(4, minmax(0, 1fr));
            }
        }

        @media (max-width: 900px) {
            .home-about-tech-grid { grid-template-columns:repeat(3,minmax(0,1fr)); }.home-about-dataset-grid,.home-about-highlight-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }.home-about-feature-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }.home-about-workflow { grid-template-columns:repeat(4,minmax(0,1fr)); }
            .about-hero { grid-template-columns:1fr; }.about-ai-glass { display:none; }.about-kpi-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
            .about-overview-card { grid-template-columns:1fr; }
            .workflow-strip,
            .dashboard-strip,
            .upload-workflow {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }

            .upload-hero {
                grid-template-columns: 1fr;
            }

            .home-footer {
                flex-direction: column;
            }

            .st-key-business_dashboard .dashboard-strip {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }

        @media (max-width: 640px) {
            .home-stat-card { min-height:76px; padding:16px; }.home-about-card { padding:18px; }.home-about-facts { grid-template-columns:repeat(2,minmax(0,1fr)); }.home-about-tech-grid,.home-about-feature-grid,.home-about-dataset-grid,.home-about-highlight-grid { grid-template-columns:1fr; }.home-about-workflow { grid-template-columns:repeat(2,minmax(0,1fr)); }.home-about-future { grid-template-columns:1fr; }.home-about-heading { margin-bottom:.8rem; }
            .about-hero { padding:2rem 1.35rem; border-radius:19px; }.about-hero h1 { font-size:3.1rem; }.about-spec-grid { grid-template-columns:1fr; }.about-spec-grid>div:nth-child(odd) { border-right:0; }.about-tech-grid,.about-feature-grid,.about-dataset-grid { grid-template-columns:1fr; }.about-kpi-grid { grid-template-columns:1fr 1fr; }.about-section-heading { margin-top:2rem; }.about-workflow { margin-right:-.4rem; }.about-flow-step { min-width:112px; }.about-footer { flex-direction:column; align-items:center; gap:.3rem; }
            .hero-card {
                padding: 2.2rem 1.25rem;
                border-radius: 18px;
            }

            .feature-card ul {
                grid-template-columns: 1fr;
            }

            .workflow-strip,
            .dashboard-strip,
            .upload-workflow {
                grid-template-columns: 1fr;
            }

            .upload-panel-header {
                flex-direction: column;
                align-items: flex-start;
            }

            .upload-format-chips {
                margin-left: 0;
            }

            .st-key-business_dashboard {
                margin: 0;
                padding: .65rem;
            }

            .st-key-business_dashboard .dashboard-header {
                flex-direction: column;
            }

            .st-key-business_dashboard .dashboard-badges {
                justify-content: flex-start;
            }

            .st-key-business_dashboard .dashboard-strip {
                grid-template-columns: 1fr;
            }

            .st-key-dashboard_filters {
                position: static;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
