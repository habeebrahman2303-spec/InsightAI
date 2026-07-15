"""Simple, fast, and genuinely lazy Export Center for InsightAI PRO."""
from __future__ import annotations

import html
from io import StringIO
import pandas as pd
import plotly.io as pio
import streamlit as st

from utils.export_helpers import (
    create_ai_insights_pdf_bytes, create_dashboard_pptx_bytes,
    dataframe_to_csv_bytes, dataframe_to_excel_bytes, get_available_export_data,
    safe_download_filename,
)
from utils.helpers import page_header


@st.cache_data(show_spinner=False)
def _excel_bytes(df: pd.DataFrame) -> bytes:
    return dataframe_to_excel_bytes(df, "Cleaned Data")


@st.cache_data(show_spinner=False)
def _csv_bytes(df: pd.DataFrame) -> bytes:
    return dataframe_to_csv_bytes(df)


@st.cache_data(show_spinner=False)
def _ai_pdf_bytes(sections: tuple[tuple[str, str], ...]) -> bytes:
    return create_ai_insights_pdf_bytes(dict(sections))


@st.cache_data(show_spinner=False)
def _dashboard_pptx_bytes(
    kpis_json: str,
    figures_json: tuple[tuple[str, str], ...],
    metadata: tuple[tuple[str, str], ...],
) -> bytes:
    kpis = pd.read_json(StringIO(kpis_json), orient="split") if kpis_json else None
    figures = {name: pio.from_json(payload) for name, payload in figures_json}
    return create_dashboard_pptx_bytes(kpis, figures, dict(metadata))


def _card(title: str, description: str, available: bool) -> None:
    status = "Available" if available else "Not available"
    color = "#15803d" if available else "#b45309"
    st.markdown(
        f"""<div style="background:#fff;border:1px solid #fed7aa;border-radius:16px;
        padding:15px 18px;margin:10px 0 6px;box-shadow:0 6px 18px rgba(249,115,22,.07)">
        <div style="display:flex;justify-content:space-between;gap:12px;align-items:center">
        <strong>{html.escape(title)}</strong>
        <span style="background:#fff7ed;color:{color};padding:3px 9px;border-radius:99px;
        font-size:.72rem;font-weight:800">{status}</span></div>
        <div style="color:#6b7280;margin-top:4px;font-size:.9rem">{html.escape(description)}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def _download(label: str, data, filename: str, mime: str, key: str) -> None:
    st.download_button(
        label, data=data, file_name=filename, mime=mime, key=key,
        use_container_width=True, on_click="ignore",
    )


def render_export_center() -> None:
    page_header("📦", "Export Center",
                "Six practical exports. Files are generated only when you click Download.")
    exports = get_available_export_data(st.session_state)
    dataset = exports["dataset"]
    dataset_name = exports["dataset_name"]

    left, right = st.columns(2)

    with left:
        available = isinstance(dataset, pd.DataFrame)
        _card("Cleaned Dataset", "Complete cleaned dataset as an Excel workbook.", available)
        if available:
            _download(
                "Download Cleaned Dataset Excel",
                lambda: _excel_bytes(dataset),
                safe_download_filename(dataset_name, "xlsx"),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "download_cleaned_excel",
            )
        else:
            st.caption("Upload a dataset first.")

        ai_sections = exports["ai_insights"]
        available = bool(ai_sections)
        _card("AI Insights", "Dataset, quality, executive, risk, and action insights as PDF.", available)
        if available:
            frozen_sections = tuple((str(name), str(text)) for name, text in ai_sections.items())
            _download(
                "Download AI Insights PDF",
                lambda: _ai_pdf_bytes(frozen_sections),
                safe_download_filename("ai_insights", "pdf"),
                "application/pdf",
                "download_ai_pdf",
            )
        else:
            st.caption("Run AI Insights first.")

        customer = exports["customer_table"]
        available = isinstance(customer, pd.DataFrame)
        _card("Customer Analytics", "Customer/entity or segment analytics table as CSV.", available)
        if available:
            _download(
                "Download Customer Analytics CSV",
                lambda: _csv_bytes(customer),
                safe_download_filename("customer_analytics", "csv"),
                "text/csv",
                "download_customer_csv",
            )
        else:
            st.caption("Run Customer Analytics first.")

    with right:
        kpis = exports["dashboard_kpis"]
        figures = exports["dashboard_figures"]
        dashboard_available = isinstance(kpis, pd.DataFrame) or bool(figures)
        _card("Business Dashboard", "KPI summary and captured charts as PowerPoint.",
              dashboard_available)
        if dashboard_available:
            if not figures:
                st.caption("Run Business Dashboard first to include chart visuals.")

            def dashboard_payload() -> bytes:
                kpis_json = kpis.to_json(orient="split", date_format="iso") if isinstance(kpis, pd.DataFrame) else ""
                figures_json = tuple(
                    (str(name), fig.to_json()) for name, fig in figures.items()
                    if hasattr(fig, "to_json")
                )
                metadata = {
                    **{str(k): str(v) for k, v in exports["dashboard_metadata"].items()},
                    "dataset_name": str(dataset_name),
                }
                return _dashboard_pptx_bytes(kpis_json, figures_json, tuple(metadata.items()))

            _download(
                "Download Dashboard PPT",
                dashboard_payload,
                safe_download_filename("business_dashboard", "pptx"),
                "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                "download_dashboard_ppt",
            )
        else:
            st.caption("Run Business Dashboard first.")

        forecast = exports["forecast_table"]
        available = isinstance(forecast, pd.DataFrame)
        _card("Forecast Results", "Latest forecast table as CSV.", available)
        if available:
            _download(
                "Download Forecast CSV",
                lambda: _csv_bytes(forecast),
                safe_download_filename("forecast_results", "csv"),
                "text/csv",
                "download_forecast_csv",
            )
        else:
            st.caption("Run Forecasting first.")

        metrics = exports["model_metrics"]
        available = isinstance(metrics, pd.DataFrame)
        _card("Model Metrics", "Model metrics or comparison results as CSV.", available)
        if available:
            _download(
                "Download Model Metrics CSV",
                lambda: _csv_bytes(metrics),
                safe_download_filename("model_metrics", "csv"),
                "text/csv",
                "download_model_csv",
            )
        else:
            st.caption("Run Model Building first.")
