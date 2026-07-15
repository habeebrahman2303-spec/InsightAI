"""Auto Customer Intelligence page."""

from __future__ import annotations

import html

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils.export_helpers import capture_page_exports, register_export_summary, register_export_table

from utils.customer_helpers import (
    build_customer_pareto, build_retention_summary, calculate_rfm,
    detect_customer_fields, generate_customer_insights,
)
from utils.helpers import apply_chart_theme, format_number, no_data_warning, page_header, section_header


COLORS = {"VIP": "#f97316", "Loyal": "#7c3aed", "Growth": "#2563eb",
          "Potential": "#0d9488", "At Risk": "#dc2626", "Lost": "#6b7280",
          "New": "#16a34a", "Standard": "#94a3b8"}
ICONS = {"VIP": "★", "Loyal": "◆", "Growth": "↗", "Potential": "◈",
         "At Risk": "!", "Lost": "○", "New": "+", "Standard": "•"}
STRATEGIES = {"VIP": "Retain, recognize, and upsell", "Loyal": "Reward advocacy and loyalty",
              "Growth": "Increase frequency and basket value", "Potential": "Nurture with relevant offers",
              "At Risk": "Launch a targeted win-back campaign", "Lost": "Test a reactivation offer",
              "New": "Deliver a strong onboarding journey", "Standard": "Build engagement"}


def _card(title: str, value: str, note: str = "") -> str:
    return (f'<div style="background:#fff;border:1px solid #fed7aa;border-radius:16px;'
            f'padding:17px;box-shadow:0 8px 24px rgba(249,115,22,.08);min-height:102px">'
            f'<div style="color:#6b7280;font-size:.78rem;font-weight:700">{html.escape(title)}</div>'
            f'<div style="font-size:1.45rem;font-weight:800;color:#111827;margin:5px 0">{html.escape(value)}</div>'
            f'<div style="color:#9a3412;font-size:.75rem">{html.escape(note)}</div></div>')


def _money(value: float, monetary: bool) -> str:
    return f"{value:,.2f}" if not monetary else f"{value:,.2f}"


def _empty(df: pd.DataFrame) -> None:
    st.warning("No customer/entity column detected.")
    st.info("Customer analytics requires a customer/entity column such as customer, user, patient, employee, account, or member.")
    with st.expander("Available fields"):
        st.dataframe(pd.DataFrame({"Field": df.columns, "Type": [str(df[c].dtype) for c in df]}),
                     hide_index=True, use_container_width=True)


def _detected(fields: dict[str, str | None]) -> None:
    labels = ["Entity", "Value", "Date", "Order", "Category", "Product", "Location"]
    cols = st.columns(7)
    for box, label, value in zip(cols, labels, fields.values()):
        with box:
            st.markdown(_card(label, str(value or "Not detected"), "Auto detected"), unsafe_allow_html=True)


def _kpis(profile: pd.DataFrame, monetary: bool) -> None:
    total = profile["Total_Value"].sum()
    n = len(profile)
    metrics = [
        ("Total Entities", format_number(n), "Distinct entities"),
        ("Total Value" if monetary else "Total Activity", _money(total, monetary), "Across all entities"),
        ("Average Entity Value", _money(total / n if n else 0, monetary), "Mean contribution"),
        ("Repeat Rate", f"{(profile['Frequency'] > 1).mean() * 100:.1f}%", "More than one activity"),
        ("VIP Entities", f"{(profile['Segment'] == 'VIP').sum():,}", "Highest-value group"),
        ("At Risk / Lost", f"{profile['Segment'].isin(['At Risk','Lost']).sum():,}", "Requires attention"),
        ("Top Entity Share", f"{profile.iloc[0]['Total_Value'] / total * 100 if total else 0:.1f}%", "Value concentration"),
        ("Average Activity", f"{profile['Frequency'].mean():,.1f}", "Per entity"),
    ]
    for row in (metrics[:4], metrics[4:]):
        cols = st.columns(4)
        for col, metric in zip(cols, row):
            with col:
                st.markdown(_card(*metric), unsafe_allow_html=True)


def _segments(profile: pd.DataFrame, monetary: bool) -> pd.DataFrame:
    summary = profile.groupby("Segment", as_index=False).agg(
        Entities=("Segment", "size"), Total_Value=("Total_Value", "sum"),
        Avg_Order_Value=("Avg_Order_Value", "mean"))
    summary["Share"] = summary["Entities"] / len(profile) * 100
    section_header("◎", "Segmentation")
    boxes = st.columns(min(4, len(summary)))
    for idx, row in summary.sort_values("Total_Value", ascending=False).iterrows():
        with boxes[idx % len(boxes)]:
            note = f"{row.Share:.1f}% · Value {_money(row.Total_Value, monetary)}"
            st.markdown(_card(f"{ICONS.get(row.Segment, '•')} {row.Segment}",
                              f"{int(row.Entities):,}", note), unsafe_allow_html=True)
    left, right = st.columns(2)
    with left:
        fig = px.pie(summary, names="Segment", values="Total_Value", hole=.58,
                     color="Segment", color_discrete_map=COLORS)
        st.plotly_chart(apply_chart_theme(fig, height=390, title="Value share by segment"),
                        use_container_width=True)
    with right:
        fig = px.bar(summary.sort_values("Entities"), x="Entities", y="Segment",
                     orientation="h", color="Segment", color_discrete_map=COLORS)
        st.plotly_chart(apply_chart_theme(fig, height=390, title="Entity count by segment"),
                        use_container_width=True)
    strategy_cols = st.columns(4)
    for i, segment in enumerate(summary["Segment"]):
        with strategy_cols[i % 4]:
            st.markdown(_card(segment, STRATEGIES.get(segment, "Build engagement"), "Recommended strategy"),
                        unsafe_allow_html=True)
    return summary


def _top_entities(profile: pd.DataFrame, entity: str, monetary: bool) -> None:
    section_header("🏆", "Top Entities")
    top = profile.head(10).copy()
    fig = px.bar(top.sort_values("Total_Value"), x="Total_Value", y=entity, orientation="h",
                 color="Segment", color_discrete_map=COLORS, hover_data=["Frequency", "Avg_Order_Value"])
    st.plotly_chart(apply_chart_theme(fig, height=420, title="Top 10 entities by value"),
                    use_container_width=True)
    table = profile.head(25).copy()
    table.insert(0, "Rank", range(1, len(table) + 1))
    table["Rank"] = table["Rank"].map(lambda x: {1: "🥇 1", 2: "🥈 2", 3: "🥉 3"}.get(x, str(x)))
    display = ["Rank", entity, "Total_Value", "Frequency", "Avg_Order_Value"]
    display += [c for c in ["Last_Activity", "Recency_Days", "Segment", "Top_Category",
                            "Top_Product", "Preferred_Location"] if c in table]
    st.dataframe(table[display], hide_index=True, use_container_width=True)


def _value_analysis(profile: pd.DataFrame) -> None:
    section_header("↗", "Value & Frequency Analysis")
    left, right = st.columns(2)
    with left:
        fig = px.scatter(profile.head(1000), x="Frequency", y="Total_Value",
                         size="Avg_Order_Value", color="Segment", color_discrete_map=COLORS,
                         hover_name=profile.columns[0], size_max=45)
        st.plotly_chart(apply_chart_theme(fig, height=400, title="Frequency vs value"),
                        use_container_width=True)
    with right:
        means = profile.groupby("Segment", as_index=False)["Avg_Order_Value"].mean()
        fig = px.bar(means, x="Segment", y="Avg_Order_Value", color="Segment",
                     color_discrete_map=COLORS)
        st.plotly_chart(apply_chart_theme(fig, height=400, title="Average order value by segment"),
                        use_container_width=True)
    if "Recency_Days" in profile:
        fig = px.scatter(profile.head(1000), x="Recency_Days", y="Total_Value",
                         color="Segment", size="Frequency", color_discrete_map=COLORS,
                         hover_name=profile.columns[0])
        st.plotly_chart(apply_chart_theme(fig, height=400, title="Recency vs value"),
                        use_container_width=True)


def _pareto(profile: pd.DataFrame, entity: str) -> None:
    section_header("◔", "Pareto Analysis")
    pareto, count80 = build_customer_pareto(profile)
    chart = pareto.copy()
    chart["Label"] = chart[entity].astype(str).str.slice(0, 18)
    fig = go.Figure()
    fig.add_bar(x=chart["Label"], y=chart["Total_Value"], name="Value",
                marker_color="#fb923c", customdata=chart[[entity]], hovertemplate="%{customdata[0]}<br>%{y:,.2f}")
    fig.add_scatter(x=chart["Label"], y=chart["Cumulative_Pct"], yaxis="y2",
                    name="Cumulative %", line={"color": "#2563eb", "width": 3})
    fig.add_hline(y=80, line_dash="dash", line_color="#dc2626", yref="y2")
    fig.update_layout(yaxis2={"overlaying": "y", "side": "right", "range": [0, 105],
                              "title": "Cumulative %"})
    st.plotly_chart(apply_chart_theme(fig, height=430, title="Top 20 entity contribution"),
                    use_container_width=True)
    st.caption(f"{count80:,} of {len(profile):,} entities generate approximately 80% of total value.")


def _retention(df: pd.DataFrame, fields: dict[str, str | None]) -> None:
    section_header("▦", "Retention & Cohorts")
    retention = build_retention_summary(df, fields)
    if not retention or len(retention["trend"]) < 2:
        st.info("Not enough records for cohort analysis.")
        return
    trend = retention["trend"].melt("Period", value_vars=["New", "Returning"],
                                     var_name="Entity Type", value_name="Entities")
    fig = px.bar(trend, x="Period", y="Entities", color="Entity Type", barmode="stack",
                 color_discrete_map={"New": "#f97316", "Returning": "#2563eb"})
    st.plotly_chart(apply_chart_theme(fig, height=380, title="New vs returning entities"),
                    use_container_width=True)
    cohort = retention["cohort"]
    if cohort.shape[0] >= 2 and cohort.shape[1] >= 2:
        fig = px.imshow(cohort, text_auto=".0f", aspect="auto", color_continuous_scale="Oranges",
                        labels={"x": "Months since acquisition", "y": "Cohort", "color": "Retention %"})
        st.plotly_chart(apply_chart_theme(fig, height=420, title="Monthly cohort retention (%)"),
                        use_container_width=True)
    else:
        st.info("Not enough repeated monthly activity for a cohort heatmap.")


def _preferences(profile: pd.DataFrame) -> None:
    dimensions = [c for c in ("Top_Category", "Top_Product", "Preferred_Location") if c in profile]
    if not dimensions:
        return
    section_header("◇", "Preferences")
    cols = st.columns(len(dimensions))
    high = profile[profile["Segment"].isin(["VIP", "Loyal", "Growth"])]
    if high.empty:
        high = profile.head(max(1, len(profile) // 5))
    for col, dimension in zip(cols, dimensions):
        with col:
            data = high.groupby(dimension, as_index=False)["Total_Value"].sum().nlargest(10, "Total_Value")
            fig = px.bar(data.sort_values("Total_Value"), x="Total_Value", y=dimension,
                         orientation="h", color_discrete_sequence=["#f97316"])
            st.plotly_chart(apply_chart_theme(fig, height=360, title=dimension.replace("_", " ")),
                            use_container_width=True)


@capture_page_exports("customer_analytics")
def render_customer_analytics() -> None:
    page_header("👥", "Customer Intelligence",
                "Automatically detect entities, segment behavior, and identify high-value or at-risk groups.")
    df = st.session_state.get("df_clean")
    if df is None:
        no_data_warning()
        return
    if df.empty:
        st.warning("Customer Analytics is not available because no customer/entity column was detected.")
        return
    try:
        fields = detect_customer_fields(df)
        if not fields["entity"]:
            st.warning("Customer Analytics is not available because no customer/entity column was detected.")
            return
        _detected(fields)
        if not fields["value"]:
            st.info("No monetary column detected. Customer activity is measured by record count.")
        if not fields["date"]:
            st.info("No date column detected; recency and retention are disabled. Showing frequency-value segmentation.")
        profile = calculate_rfm(df, fields)
        register_export_table("customer_analytics", "Customer Entity Table", profile)
        segment_export = profile.groupby("Segment", as_index=False).agg(
            Entities=("Segment", "size"), Total_Value=("Total_Value", "sum"))
        register_export_table("customer_analytics", "Segment Summary", segment_export)
        register_export_summary("customer_analytics", "Overview",
                                f"{len(profile):,} entities across {profile['Segment'].nunique():,} segments.")
        if profile.empty:
            st.warning("No usable entity records were found after cleaning.")
            return
        monetary = fields["value"] is not None
        _kpis(profile, monetary)
        insights = generate_customer_insights(profile)
        st.markdown("#### Smart Insights")
        st.info("  \n".join(f"• {item}" for item in insights))
        summary = _segments(profile, monetary)
        entity = fields["entity"]
        _top_entities(profile, entity, monetary)
        _value_analysis(profile)
        _pareto(profile, entity)
        if fields["date"]:
            _retention(df, fields)
        _preferences(profile)
        if "Recency_Days" in profile:
            section_header("!", "At-Risk Intelligence")
            risk = profile[profile["Segment"].isin(["At Risk", "Lost"])]
            st.caption("Thresholds use the dataset's 75th and 90th percentile recency—not fixed day windows.")
            st.dataframe(risk.head(100), hide_index=True, use_container_width=True)
        section_header("▤", "Entity Table")
        st.dataframe(profile, hide_index=True, use_container_width=True)
    except Exception as exc:
        st.error("Customer Intelligence could not process this dataset safely.")
        st.caption(f"Details: {exc}")
