"""Lightweight export registry and lazy generators for InsightAI PRO."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
from functools import wraps
from io import BytesIO
import re
from typing import Any, Mapping

import pandas as pd
import streamlit as st


EXPORT_SECTIONS = (
    "dataset", "eda", "dashboard", "model_building", "forecasting",
    "customer_analytics", "ai_insights",
)


def _empty_section() -> dict[str, Any]:
    return {"tables": {}, "summaries": {}, "figures": {}, "metadata": {}}


def init_export_registry() -> dict[str, Any]:
    registry = st.session_state.setdefault("export_registry", {})
    for section in EXPORT_SECTIONS:
        current = registry.setdefault(section, _empty_section())
        for bucket in ("tables", "summaries", "figures", "metadata"):
            current.setdefault(bucket, {})
        if section == "model_building":
            current.setdefault("model", None)
    return registry


def get_export_registry() -> dict[str, Any]:
    return init_export_registry()


def _section(section: str) -> dict[str, Any]:
    registry = init_export_registry()
    return registry.setdefault(section, _empty_section())


def register_export_table(section: str, name: str, df: pd.DataFrame) -> None:
    if isinstance(df, pd.DataFrame):
        _section(section)["tables"][str(name)] = df.copy()


def register_export_summary(section: str, name: str, text: Any) -> None:
    if text is not None:
        _section(section)["summaries"][str(name)] = str(text)


def register_export_figure(section: str, name: str, fig: Any) -> None:
    if fig is not None and hasattr(fig, "to_image"):
        _section(section)["figures"][str(name)] = fig


def register_export_metadata(section: str, key: str, value: Any) -> None:
    if value is not None:
        _section(section)["metadata"][str(key)] = value


def register_export_model(section: str, model: Any) -> None:
    _section(section)["model"] = model


@contextmanager
def _capture_page_outputs(section: str):
    """Capture displayed Plotly figures and dataframes without changing page behavior."""
    init_export_registry()
    original_plotly, original_dataframe = st.plotly_chart, st.dataframe
    table_counter = 0

    def captured_plotly(fig, *args, **kwargs):
        title = None
        try:
            title = fig.layout.title.text
        except Exception:
            pass
        register_export_figure(section, kwargs.get("key") or title or "Chart", fig)
        return original_plotly(fig, *args, **kwargs)

    def captured_dataframe(data=None, *args, **kwargs):
        nonlocal table_counter
        if isinstance(data, pd.DataFrame) and not data.empty:
            table_counter += 1
            register_export_table(
                section, kwargs.get("key") or f"Displayed Table {table_counter}", data
            )
        return original_dataframe(data, *args, **kwargs)

    st.plotly_chart, st.dataframe = captured_plotly, captured_dataframe
    try:
        yield
    finally:
        st.plotly_chart, st.dataframe = original_plotly, original_dataframe


def capture_page_exports(section: str):
    def decorator(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            register_export_metadata(
                section, "dataset_name",
                st.session_state.get("uploaded_filename") or "Current dataset",
            )
            with _capture_page_outputs(section):
                return function(*args, **kwargs)
        return wrapped
    return decorator


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def dataframe_to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Data") -> bytes:
    output = BytesIO()
    safe_sheet = re.sub(r"[\[\]:*?/\\]+", " ", sheet_name).strip()[:31] or "Data"
    try:
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name=safe_sheet)
    except (ImportError, ModuleNotFoundError) as exc:
        raise RuntimeError("Install openpyxl to export Excel.") from exc
    return output.getvalue()


def plotly_fig_to_png_bytes(fig: Any, scale: int = 2) -> bytes:
    try:
        return fig.to_image(format="png", scale=scale)
    except Exception as exc:
        raise RuntimeError(
            "Install kaleido to export dashboard chart images: py -3.12 -m pip install kaleido"
        ) from exc


def safe_download_filename(name: Any, ext: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name or "")).strip("._")[:100]
    stem = stem or "insightai_export"
    extension = str(ext or "").lstrip(".")
    if stem.lower().endswith(f".{extension.lower()}"):
        return stem
    return f"{stem}.{extension}" if extension else stem


def _kpi_text(kpis: Any) -> str:
    if isinstance(kpis, pd.DataFrame) and not kpis.empty:
        return kpis.to_string(index=False)
    if isinstance(kpis, Mapping):
        return "\n".join(f"{key}: {value}" for key, value in kpis.items())
    return "No dashboard KPI summary is available."


def create_dashboard_pptx_bytes(
    kpis: Any, figures: Any, metadata: Mapping[str, Any] | None = None
) -> bytes:
    """Create KPI and chart slides. Plotly conversion occurs only inside this call."""
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
    except (ImportError, ModuleNotFoundError) as exc:
        raise RuntimeError("Install python-pptx to export PowerPoint.") from exc

    metadata = dict(metadata or {})
    presentation = Presentation()
    title_slide = presentation.slides.add_slide(presentation.slide_layouts[0])
    title_slide.shapes.title.text = "InsightAI PRO Business Dashboard"
    title_slide.placeholders[1].text = (
        f"{metadata.get('dataset_name', 'Current dataset')}\n"
        f"Generated {datetime.now().astimezone():%Y-%m-%d %H:%M %Z}"
    )

    figure_items = list(figures.items()) if isinstance(figures, Mapping) else list(figures or [])
    kpi_slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    kpi_slide.shapes.title.text = "KPI Summary"
    text_frame = kpi_slide.placeholders[1].text_frame
    text_frame.clear()
    lines = [line for line in _kpi_text(kpis).splitlines() if line.strip()][:20]
    if not figure_items:
        lines.extend(("", "Run Business Dashboard first to include chart visuals."))
    for index, line in enumerate(lines):
        paragraph = text_frame.paragraphs[0] if index == 0 else text_frame.add_paragraph()
        paragraph.text = line[:300]
        paragraph.font.size = Pt(16)

    for name, fig in figure_items:
        try:
            png = plotly_fig_to_png_bytes(fig)
        except RuntimeError:
            continue
        slide = presentation.slides.add_slide(presentation.slide_layouts[5])
        slide.shapes.title.text = str(name)[:80]
        slide.shapes.add_picture(
            BytesIO(png), Inches(.7), Inches(1.25), width=Inches(11.9), height=Inches(5.8)
        )
    output = BytesIO()
    presentation.save(output)
    return output.getvalue()


def _insight_text(value: Any) -> str:
    if isinstance(value, Mapping):
        return "\n".join(f"{key}: {item}" for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return "\n".join(f"• {_insight_text(item)}" for item in value)
    return str(value or "Not available.")


def create_ai_insights_pdf_bytes(insights: Any) -> bytes:
    """Create a compact AI Insights PDF only when invoked by a download request."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from xml.sax.saxutils import escape
    except (ImportError, ModuleNotFoundError) as exc:
        raise RuntimeError("Install reportlab to export PDF.") from exc

    sections = dict(insights) if isinstance(insights, Mapping) else {"AI Insights": insights}
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=42, leftMargin=42)
    styles = getSampleStyleSheet()
    styles["Title"].textColor = colors.HexColor("#f97316")
    story = [
        Paragraph("InsightAI PRO — AI Insights", styles["Title"]),
        Paragraph(f"Generated {datetime.now().astimezone():%Y-%m-%d %H:%M %Z}",
                  styles["BodyText"]),
        Spacer(1, 14),
    ]
    for heading, value in sections.items():
        story.append(Paragraph(escape(str(heading)), styles["Heading2"]))
        story.append(Paragraph(
            escape(_insight_text(value)).replace("\n", "<br/>"), styles["BodyText"]
        ))
        story.append(Spacer(1, 10))
    document.build(story)
    return output.getvalue()


def get_available_export_data(session_state: Mapping[str, Any]) -> dict[str, Any]:
    """Read existing session values only. This function never runs analysis."""
    registry = session_state.get("export_registry")
    if not isinstance(registry, dict):
        registry = {}

    def find_table(section: str, terms: tuple[str, ...]) -> pd.DataFrame | None:
        for name, table in registry.get(section, {}).get("tables", {}).items():
            if isinstance(table, pd.DataFrame) and any(term in str(name).lower() for term in terms):
                return table
        return None

    dataset = session_state.get("df_clean")
    if not isinstance(dataset, pd.DataFrame):
        dataset = session_state.get("df")
    dashboard = registry.get("dashboard", {})
    ai_section = registry.get("ai_insights", {})
    forecast = session_state.get("forecast_table")
    if not isinstance(forecast, pd.DataFrame):
        forecast = find_table("forecasting", ("forecast",))
    return {
        "dataset": dataset,
        "dataset_name": session_state.get("uploaded_filename") or "insightai_dataset",
        "dashboard_kpis": find_table("dashboard", ("kpi",)),
        "dashboard_figures": dashboard.get("figures", {}),
        "dashboard_metadata": dashboard.get("metadata", {}),
        "ai_insights": ai_section.get("summaries", {}),
        "forecast_table": forecast,
        "customer_table": find_table(
            "customer_analytics",
            ("customer entity", "customer table", "entity table", "segment summary"),
        ),
        "model_metrics": find_table(
            "model_building", ("model metrics", "model comparison", "metric")
        ),
    }
