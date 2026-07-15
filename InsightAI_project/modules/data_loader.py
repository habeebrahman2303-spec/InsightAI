"""Data upload and cleaning module for InsightAI."""

from __future__ import annotations

from datetime import datetime
import pandas as pd
import streamlit as st
from utils.export_helpers import capture_page_exports, register_export_metadata, register_export_summary, register_export_table
from utils.helpers import detect_columns, generate_cleaning_report, profile_dataset, section_header

PAGE_EDA = "📊 EDA"
PAGE_DASHBOARD = "📈 Business Dashboard"


def _read_uploaded_file(uploaded_file) -> pd.DataFrame:
    filename = uploaded_file.name.lower()
    if filename.endswith(".csv"):
        return pd.read_csv(uploaded_file)
    if filename.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded_file)
    raise ValueError("Unsupported file type. Please upload CSV or Excel.")


def _to_datetime(series: pd.Series) -> pd.Series:
    try:
        converted = pd.to_datetime(series, errors="coerce", format="mixed")
    except (TypeError, ValueError):
        converted = pd.to_datetime(series, errors="coerce")
    return converted


def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
    cleaned.columns = [str(c).strip() for c in cleaned.columns]
    cleaned = cleaned.dropna(axis=1, how="all")
    cleaned = cleaned.drop_duplicates()

    for col in cleaned.columns:
        is_text_like = (
            pd.api.types.is_object_dtype(cleaned[col])
            or pd.api.types.is_string_dtype(cleaned[col])
            or pd.api.types.is_categorical_dtype(cleaned[col])
        )
        if not is_text_like:
            continue

        stripped = cleaned[col].where(cleaned[col].isna(), cleaned[col].astype(str).str.strip())
        stripped = stripped.replace(["", "nan", "NaN", "None", "none", "NULL", "null", "NaT"], pd.NA)
        sample = stripped.dropna().astype(str)
        if sample.empty:
            cleaned[col] = stripped
            continue

        lowered_values = set(sample.str.lower().head(200).tolist())
        if lowered_values <= {"yes", "no", "true", "false", "y", "n", "0", "1"}:
            mapped = stripped.astype("string").str.lower().map(
                {"yes": True, "y": True, "true": True, "1": True, "no": False, "n": False, "false": False, "0": False}
            )
            mode = mapped.mode(dropna=True)
            cleaned[col] = mapped.fillna(bool(mode.iloc[0]) if not mode.empty else False).astype(bool)
            continue

        converted_date = _to_datetime(stripped)
        date_ratio = converted_date.notna().sum() / max(int(stripped.notna().sum()), 1)
        lowered_name = col.lower()
        if date_ratio >= 0.75 or (("date" in lowered_name or "time" in lowered_name) and date_ratio > 0):
            cleaned[col] = converted_date
            continue

        numeric_text = sample.str.replace(r"[$₹€£,%\s]", "", regex=True).str.replace(",", "", regex=False)
        converted_num = pd.to_numeric(numeric_text, errors="coerce")
        numeric_ratio = converted_num.notna().sum() / max(len(sample), 1)
        has_numeric_symbol = sample.str.contains(r"[$₹€£,%]", regex=True).mean() >= 0.2
        if numeric_ratio >= 0.9 and has_numeric_symbol:
            cleaned[col] = pd.to_numeric(
                stripped.astype(str).str.replace(r"[$₹€£,%\s]", "", regex=True).str.replace(",", "", regex=False),
                errors="coerce",
            )
            if sample.str.contains("%", regex=False).mean() >= 0.5:
                cleaned[col] = cleaned[col] / 100
            continue

        cleaned[col] = stripped

    for col in cleaned.columns:
        if not cleaned[col].isna().any():
            continue

        if pd.api.types.is_numeric_dtype(cleaned[col]):
            fill_value = cleaned[col].median()
            cleaned[col] = cleaned[col].fillna(fill_value if pd.notna(fill_value) else 0)
        elif pd.api.types.is_bool_dtype(cleaned[col]):
            mode = cleaned[col].mode(dropna=True)
            cleaned[col] = cleaned[col].fillna(bool(mode.iloc[0]) if not mode.empty else False)
        elif pd.api.types.is_datetime64_any_dtype(cleaned[col]):
            cleaned[col] = cleaned[col].ffill().bfill()
            if cleaned[col].isna().any():
                mode = cleaned[col].mode(dropna=True)
                if not mode.empty:
                    cleaned[col] = cleaned[col].fillna(mode.iloc[0])
        else:
            cleaned[col] = cleaned[col].fillna("Unknown")

    return cleaned


def _remember_dataset(uploaded_file, df: pd.DataFrame, df_clean: pd.DataFrame) -> None:
    dataset_history = st.session_state.setdefault("dataset_history", [])
    file_id = f"{uploaded_file.name}:{uploaded_file.size}"

    existing_index = next(
        (index for index, item in enumerate(dataset_history) if item.get("file_id") == file_id),
        None,
    )
    if existing_index is not None:
        dataset_history.pop(existing_index)

    dataset_history.insert(
        0,
        {
            "file_id": file_id,
            "filename": uploaded_file.name,
            "uploaded_at": datetime.now().strftime("%d %b %Y, %I:%M %p"),
            "rows": df_clean.shape[0],
            "columns": df_clean.shape[1],
            "df": df,
            "df_clean": df_clean,
        },
    )
    del dataset_history[5:]


def _go_to_page(page_name: str) -> None:
    st.session_state.active_page = page_name
    st.session_state._pending_page = page_name
    st.rerun()


def _format_bytes(size_bytes: int) -> str:
    if size_bytes >= 1024**2:
        return f"{size_bytes / 1024**2:.2f} MB"
    if size_bytes >= 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes} B"


def _missing_percentage_table(df: pd.DataFrame) -> pd.DataFrame:
    missing = df.isna().mean().mul(100).round(2).reset_index()
    missing.columns = ["Column", "Missing %"]
    missing["Missing Count"] = [int(df[col].isna().sum()) for col in df.columns]
    return missing.sort_values(["Missing %", "Column"], ascending=[False, True])


def _column_type_table(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Column": df.columns,
            "Data Type": [str(df[col].dtype) for col in df.columns],
            "Unique Values": [int(df[col].nunique(dropna=True)) for col in df.columns],
        }
    )


@capture_page_exports("dataset")
def render_data_upload() -> None:
    current_name = st.session_state.get("uploaded_filename")
    upload_status = "Uploaded" if st.session_state.get("df_clean") is not None else "Waiting"
    status_class = "ready" if upload_status == "Uploaded" else "waiting"

    st.markdown(
        f"""
        <div class="upload-hero">
            <div class="upload-hero-main">
                <div class="hero-badge">📤 Data Intake</div>
                <h2>Data Upload</h2>
                <p>
                    Upload your retail dataset to start profiling, cleaning, exploratory analysis,
                    dashboards, forecasting, and customer intelligence.
                </p>
                <div class="hero-chips">
                    <span>CSV</span>
                    <span>XLSX</span>
                    <span>XLS</span>
                    <span>Auto Cleaning</span>
                </div>
            </div>
            <div class="upload-hero-side">
                <div><span>Supported formats</span><strong>CSV, XLSX, XLS</strong></div>
                <div><span>Max file size</span><strong>200 MB</strong></div>
                <div><span>Upload status</span><strong class="{status_class}">{upload_status}</strong></div>
                <div><span>Current dataset</span><strong>{current_name or "No dataset selected"}</strong></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="upload-panel">
            <div class="upload-panel-header">
                <div class="upload-card-icon">⬆</div>
                <div>
                    <h3>Upload Dataset</h3>
                    <p>Select a CSV or Excel file. InsightAI PRO will profile, clean, and prepare it for every analysis page.</p>
                </div>
                <div class="upload-format-chips">
                    <span>CSV</span>
                    <span>XLSX</span>
                    <span>XLS</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "Upload your retail dataset",
        type=["csv", "xlsx", "xls"],
        help="Supported formats: CSV, Excel XLSX/XLS",
    )

    if uploaded_file is None:
        st.markdown(
            """
            <div class="branded-info-card">
                <strong>Waiting for dataset</strong>
                <p>Upload a CSV, XLSX, or XLS file to unlock EDA, dashboards, forecasting, and customer analytics.</p>
            </div>
            <div class="upload-workflow">
                <div><span>01</span>Upload</div>
                <div><span>02</span>Profile</div>
                <div><span>03</span>Clean</div>
                <div><span>04</span>Analyze</div>
                <div><span>05</span>Dashboard</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    st.markdown(
        """
        <div class="upload-workflow">
            <div><span>01</span>Upload</div>
            <div><span>02</span>Profile</div>
            <div><span>03</span>Clean</div>
            <div><span>04</span>Analyze</div>
            <div><span>05</span>Dashboard</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        df = _read_uploaded_file(uploaded_file)
        df_clean = _clean_dataframe(df)
        dataset_profile = profile_dataset(df_clean)
        cleaning_report = generate_cleaning_report(df, df_clean)
    except Exception as exc:
        st.error(f"Failed to read file: {exc}")
        return

    st.session_state.df = df
    st.session_state.df_clean = df_clean
    st.session_state.dataset_profile = dataset_profile
    st.session_state.cleaning_report = cleaning_report
    st.session_state.uploaded_filename = uploaded_file.name
    st.session_state.eda_show_cleaned = False
    st.session_state.eda_model = None
    register_export_table("dataset", "Cleaned Data", df_clean)
    register_export_table("dataset", "Cleaning Report", cleaning_report)
    register_export_metadata("dataset", "dataset_name", uploaded_file.name)
    register_export_summary("dataset", "Dataset Overview",
                            f"{len(df_clean):,} rows and {len(df_clean.columns):,} columns after cleaning.")
    _remember_dataset(uploaded_file, df, df_clean)

    st.success(f"Loaded `{uploaded_file.name}` successfully.")

    numeric_cols = dataset_profile["meaningful_numeric_columns"]
    categorical_cols = dataset_profile["meaningful_categorical_columns"]
    memory_usage = int(df_clean.memory_usage(deep=True).sum())
    duplicate_rows = int(df.duplicated().sum())

    section_header("📌", "Dataset Summary", "A quick profile of the uploaded and cleaned dataset.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", f"{df_clean.shape[0]:,}")
    c2.metric("Columns", f"{df_clean.shape[1]:,}")
    c3.metric("Missing Values", f"{int(df_clean.isna().sum().sum()):,}")
    c4.metric("Duplicate Rows", f"{duplicate_rows:,}")

    c5, c6, c7 = st.columns(3)
    c5.metric("Numeric Columns", f"{len(numeric_cols):,}")
    c6.metric("Categorical Columns", f"{len(categorical_cols):,}")
    c7.metric("Memory Usage", _format_bytes(memory_usage))

    section_header("🧭", "Detected Dataset Structure", "The app detects useful fields and avoids identifier columns as defaults.")
    mapping = detect_columns(df_clean)
    map_df = pd.DataFrame(
        [{"Role": key.title(), "Detected Column": value or "Not detected"} for key, value in mapping.items()]
    )
    st.dataframe(map_df, use_container_width=True, hide_index=True)

    structure_df = pd.DataFrame(
        [
            {"Detected Type": "Identifiers", "Columns": ", ".join(dataset_profile["identifier_columns"]) or "None"},
            {"Detected Type": "Datetime", "Columns": ", ".join(dataset_profile["datetime_columns"]) or "None"},
            {"Detected Type": "Meaningful Numeric", "Columns": ", ".join(dataset_profile["meaningful_numeric_columns"]) or "None"},
            {"Detected Type": "Meaningful Category", "Columns": ", ".join(dataset_profile["meaningful_categorical_columns"]) or "None"},
            {"Detected Type": "Text", "Columns": ", ".join(dataset_profile["text_columns"]) or "None"},
        ]
    )
    st.dataframe(structure_df, use_container_width=True, hide_index=True)

    section_header("🧹", "Cleaning Report")
    st.dataframe(cleaning_report, use_container_width=True, hide_index=True)

    section_header("👀", "Dataset Preview", "First 10 rows after cleaning.")
    st.dataframe(df_clean.head(10), use_container_width=True)

    col_types, missing_pct = st.columns(2)
    with col_types:
        section_header("🧬", "Column Data Types")
        st.dataframe(_column_type_table(df_clean), use_container_width=True, hide_index=True)
    with missing_pct:
        section_header("🧹", "Missing Value Percentage")
        st.dataframe(_missing_percentage_table(df_clean), use_container_width=True, hide_index=True)

    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Go to EDA", key="upload_to_eda", use_container_width=True):
            _go_to_page(PAGE_EDA)
    with col2:
        if st.button("Go to Dashboard", key="upload_to_dashboard", use_container_width=True):
            _go_to_page(PAGE_DASHBOARD)
