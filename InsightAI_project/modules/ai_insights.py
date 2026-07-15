"""Premium, local AI Insights page."""
from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from utils.export_helpers import capture_page_exports, register_export_summary, register_export_table
from utils.helpers import no_data_warning, page_header, section_header
from utils.insight_helpers import build_insight_report, generate_ai_insight_context


def _card(item: dict, tone="#f97316") -> str:
    badges = {"HIGH": "High Priority", "MEDIUM": "Medium Priority", "LOW": "Low Priority",
              "QUALITY": "Data Quality", "EXECUTIVE": "Executive Summary",
              "VALIDATE": "Model Validation", "REVIEW": "Model Review",
              "OBSERVED": "Trend Observation", "SEGMENTATION": "Entity Segmentation",
              "PLANNING": "Forecast Planning"}
    badge = badges.get(item.get("priority"), str(item.get("priority", "Information")).title())
    return f"""<div style="background:white;border:1px solid #fed7aa;border-left:5px solid {tone};
    border-radius:16px;padding:18px;margin:9px 0;box-shadow:0 8px 25px rgba(249,115,22,.08)">
    <div style="display:flex;justify-content:space-between;gap:12px">
    <strong>{html.escape(str(item.get('icon','◆')))} {html.escape(item['title'])}</strong>
    <span style="background:#fff7ed;color:#9a3412;border-radius:99px;padding:3px 9px;
    font-size:.7rem;font-weight:800">{html.escape(badge)}</span></div>
    <div style="color:#4b5563;margin-top:8px;line-height:1.55">{html.escape(item['description'])}</div></div>"""


def _cards(items, numbered=False):
    if not items:
        st.info("Not enough information to generate this insight.")
    for idx, item in enumerate(items, start=1):
        shown = {**item}
        if numbered:
            shown["icon"] = str(idx)
        st.markdown(_card(shown, "#dc2626" if item.get("priority") == "HIGH" else "#f97316"),
                    unsafe_allow_html=True)


@capture_page_exports("ai_insights")
def render_ai_insights() -> None:
    page_header("🤖", "AI Insights",
        "Automatically generated insights, opportunities, risks, and recommendations based on your uploaded dataset.")
    df = st.session_state.get("df_clean")
    if df is None:
        no_data_warning(); return
    if df.empty or df.shape[1] == 0:
        st.warning("AI Insights is not available for this dataset.")
        return
    try:
        context = generate_ai_insight_context(df, st.session_state)
        dataset, quality = context["dataset"], context["quality"]
        insights, trend = context["insights"], context["trend"]
        customer, model = context["customer"], context["model"]
        forecast, risks = context["forecast"], context["risks"]
        actions, executive = context["recommendations"], context["executive"]
        report_sections = {
            "Executive Summary": executive, "Dataset Summary": dataset, "Data Quality": quality,
            "Key Findings": insights, "Risks": risks, "Trend": trend,
            "Customer Summary": customer, "Model Summary": model,
            "Forecast Summary": forecast, "Recommended Actions": actions,
        }
        register_export_summary("ai_insights", "AI Insight Report", build_insight_report(report_sections))
        register_export_table("ai_insights", "Recommendations", pd.DataFrame(actions))

        section_header("▦", "Dataset Summary")
        stats = [("Records", f"{dataset['rows']:,}"), ("Columns", f"{dataset['columns']:,}"),
                 ("Numeric", dataset["numeric"]), ("Categorical", dataset["categorical"]),
                 ("Date Fields", dataset["dates"]), ("Memory", f"{dataset['memory']/1048576:.2f} MB")]
        for col, (label, value) in zip(st.columns(6), stats): col.metric(label, value)
        st.info(dataset["text"])

        section_header("✓", "Data Quality Summary")
        left, right = st.columns([1, 4])
        left.metric("Quality Score", f"{quality['score']}/100", quality["label"])
        right.markdown(_card({"title": f"{quality['label']} data quality",
            "description": quality["explanation"], "priority": "QUALITY", "icon": "✓"}), unsafe_allow_html=True)

        section_header("✦", "Executive Insights")
        st.markdown(_card({"title": "Decision Brief", "description": executive,
                           "priority": "EXECUTIVE", "icon": "✦"}), unsafe_allow_html=True)
        section_header("◆", "Business Opportunities")
        _cards(insights)

        if risks:
            section_header("⚠", "Risk Analysis"); _cards(risks)
        if trend:
            section_header("↗", "Trend Summary")
            st.markdown(_card({"title": f"{trend['direction'].title()} trend",
                "description": trend["text"], "priority": "OBSERVED", "icon": "↗"}), unsafe_allow_html=True)
        if customer:
            section_header("👥", "Customer Summary")
            st.markdown(_card({"title": f"{customer['total']:,} entities analyzed",
                "description": customer["text"], "priority": "SEGMENTATION", "icon": "👥"}), unsafe_allow_html=True)
        if model:
            section_header("◉", "Model Summary")
            st.markdown(_card({"title": str(model["model"] or "Latest model"),
                "description": model["text"],
                "priority": "REVIEW" if model["weak"] or model.get("suspicious") else "VALIDATE",
                "icon": "◉"}), unsafe_allow_html=True)
        if forecast:
            section_header("⌁", "Forecast Summary")
            st.markdown(_card({"title": "Latest forecast", "description": forecast["text"],
                               "priority": "PLANNING", "icon": "⌁"}), unsafe_allow_html=True)

        section_header("→", "Recommended Actions"); _cards(actions, numbered=True)
    except Exception as exc:
        st.error("AI Insights could not safely analyze this dataset.")
        st.caption(f"Details: {exc}")
