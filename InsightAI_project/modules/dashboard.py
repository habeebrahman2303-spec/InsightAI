"""Generic AutoBI business dashboard for InsightAI."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from utils.export_helpers import capture_page_exports, register_export_summary, register_export_table

from utils.helpers import (
    apply_chart_theme,
    detect_dashboard_fields,
    format_currency,
    format_number,
    generate_chart_title,
    insight_card,
    is_monetary_column,
    kpi_card,
    no_data_warning,
    section_header,
)


UNKNOWN_VALUES = {"", "unknown", "missing", "missing/unknown", "none", "null", "nan", "n/a", "na"}
MISSING_CHART_MESSAGE = "Not enough suitable columns detected for this chart."
PLOTLY_CONFIG = {
    "displaylogo": False,
    "responsive": True,
    "scrollZoom": False,
    "toImageButtonOptions": {"format": "png", "filename": "insightai_chart", "scale": 2},
}
FILTER_KEYS = (
    "dashboard_date_filter",
    "dashboard_category_filter",
    "dashboard_location_filter",
    "dashboard_product_filter",
    "dashboard_customer_filter",
    "dashboard_search_filter",
)


def _safe_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _dashboard_chart(fig, height: int, title: str):
    fig = apply_chart_theme(fig, height=height, title=title)
    fig.update_layout(
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(family="Inter, sans-serif", color="#4b5563", size=11),
        title=dict(text=title, font=dict(family="Inter, sans-serif", size=14, color="#111827"), x=0.01),
        colorway=["#ff6a00", "#ff9f1a", "#2563eb", "#22c55e", "#8b5cf6", "#ef3e5b"],
        legend=dict(bgcolor="rgba(255,255,255,.82)", font=dict(color="#4b5563")),
        hoverlabel=dict(
            bgcolor="#111827",
            bordercolor="#ff7a00",
            font=dict(color="#ffffff", family="Inter, sans-serif"),
        ),
        hovermode="closest",
        margin=dict(l=12, r=12, t=44, b=12),
        transition=dict(duration=350, easing="cubic-in-out"),
    )
    fig.update_xaxes(
        gridcolor="#eef2f7",
        linecolor="#d8dee7",
        tickfont=dict(color="#6b7280"),
        title_font=dict(color="#6b7280"),
        zerolinecolor="#d8dee7",
        showspikes=True,
        spikecolor="#ff9f1a",
        spikethickness=1,
    )
    fig.update_yaxes(
        gridcolor="#eef2f7",
        linecolor="#d8dee7",
        tickfont=dict(color="#6b7280"),
        title_font=dict(color="#6b7280"),
        zerolinecolor="#d8dee7",
        showspikes=True,
        spikecolor="#ff9f1a",
        spikethickness=1,
    )
    return fig


def _without_unknown(data: pd.DataFrame, columns: list[str], include_unknown: bool) -> pd.DataFrame:
    if include_unknown:
        return data
    filtered = data.copy()
    for col in columns:
        if col in filtered.columns:
            values = filtered[col].astype(str).str.strip().str.lower()
            filtered = filtered[~values.isin(UNKNOWN_VALUES)]
    return filtered


def _top_sum(
    df: pd.DataFrame,
    group_col: str,
    value_col: str,
    include_unknown: bool,
    limit: int = 12,
) -> pd.DataFrame:
    data = _without_unknown(df[[group_col, value_col]].copy(), [group_col], include_unknown)
    data[value_col] = _safe_numeric(data[value_col])
    data = data.dropna(subset=[group_col, value_col])
    return (
        data.groupby(group_col, dropna=False)[value_col]
        .sum()
        .sort_values(ascending=False)
        .head(limit)
        .reset_index()
    )


def _pareto_data(
    df: pd.DataFrame,
    group_col: str,
    value_col: str,
    include_unknown: bool,
    limit: int = 15,
) -> pd.DataFrame:
    data = _top_sum(df, group_col, value_col, include_unknown, limit)
    if data.empty:
        return data
    total = float(data[value_col].sum())
    data["Cumulative %"] = data[value_col].cumsum() / total * 100 if total else 0.0
    return data


def _render_empty_chart(title: str) -> None:
    body = (
        "<div class='dashboard-empty-state'>"
        "<span aria-hidden='true'>&#128202;</span>"
        f"<p>{MISSING_CHART_MESSAGE}</p>"
        "</div>"
    )
    st.markdown(insight_card(title, body), unsafe_allow_html=True)


def _value_label(col: str, prefix: str = "Total") -> str:
    name = col.lower()
    if "revenue" in name:
        return f"{prefix} Revenue"
    if "sales" in name:
        return f"{prefix} Sales"
    if "amount" in name:
        return f"{prefix} Amount"
    return f"{prefix} Value"


def _order_label(col: str | None) -> str:
    if not col:
        return "Rows"
    name = col.lower()
    if any(word in name for word in ("transaction", "invoice", "receipt", "bill")):
        return "Transactions"
    return "Orders"


def _entity_label(col: str) -> str:
    name = col.lower()
    labels = {
        "patient": "Patients",
        "employee": "Employees",
        "student": "Students",
        "member": "Members",
        "user": "Users",
        "vendor": "Vendors",
        "supplier": "Suppliers",
        "subscriber": "Subscribers",
        "client": "Clients",
        "customer": "Customers",
    }
    return next((label for token, label in labels.items() if token in name), "Entities")


def _format_measure(value: float, col: str, df: pd.DataFrame) -> str:
    return format_currency(value) if is_monetary_column(col, df[col]) else format_number(value)


def _date_badge(df: pd.DataFrame, date_col: str | None) -> str:
    if not date_col:
        return "No date field"
    dates = pd.to_datetime(df[date_col], errors="coerce").dropna()
    if dates.empty:
        return "No valid dates"
    return f"{dates.min():%b %Y} - {dates.max():%b %Y}"


def _dashboard_header(df: pd.DataFrame | None, fields: dict | None = None) -> None:
    left, right = st.columns([1.7, 1])
    with left:
        st.markdown(
            """
            <div class="dashboard-header">
                <div class="dashboard-title-mark">BI</div>
                <div>
                    <h1>Business Dashboard</h1>
                    <p>AI-powered business intelligence generated automatically from your uploaded dataset.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        filename = st.session_state.get("uploaded_filename") or "Current dataset"
        date_text = _date_badge(df, fields.get("date") if fields else None) if df is not None else "No date field"
        st.markdown(
            f"""
            <div class="dashboard-badges">
                <span class="dashboard-badge"><strong>Dataset</strong> {filename}</span>
                <span class="dashboard-badge"><strong>Range</strong> {date_text}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _, refresh_col = st.columns(2)
        with refresh_col:
            if st.button("Refresh", key="dashboard_refresh", use_container_width=True):
                st.rerun()


def _reset_dashboard_filters() -> None:
    for key in FILTER_KEYS:
        st.session_state.pop(key, None)


def _dimension_options(df: pd.DataFrame, col: str | None, limit: int = 100) -> list:
    if not col:
        return []
    values = df[col].dropna()
    values = values[~values.astype(str).str.strip().str.lower().isin(UNKNOWN_VALUES)]
    return values.value_counts().head(limit).index.tolist()


def _dashboard_filters(df: pd.DataFrame, fields: dict) -> pd.DataFrame:
    filtered = df.copy()
    with st.container(key="dashboard_filters"):
        top_left, top_right = st.columns([4, 1])
        with top_left:
            st.markdown("**Dashboard filters**")
        with top_right:
            st.button(
                "Reset",
                key="dashboard_filter_reset",
                on_click=_reset_dashboard_filters,
                use_container_width=True,
            )

        first_row = st.columns(3)
        date_col = fields["date"]
        with first_row[0]:
            if date_col:
                dates = pd.to_datetime(df[date_col], errors="coerce")
                valid_dates = dates.dropna()
                if not valid_dates.empty:
                    selected_dates = st.date_input(
                        "Date range",
                        value=(valid_dates.min().date(), valid_dates.max().date()),
                        key="dashboard_date_filter",
                    )
                    if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
                        start, end = pd.Timestamp(selected_dates[0]), pd.Timestamp(selected_dates[1])
                        filtered_dates = pd.to_datetime(filtered[date_col], errors="coerce")
                        filtered = filtered[(filtered_dates >= start) & (filtered_dates <= end + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1))]
            else:
                st.text_input("Date range", value="Not detected", disabled=True)
        with first_row[1]:
            category = fields["category"]
            selected = st.multiselect(
                category or "Category",
                _dimension_options(df, category),
                key="dashboard_category_filter",
                disabled=not bool(category),
                placeholder="All categories" if category else "Not detected",
            )
            if category and selected:
                filtered = filtered[filtered[category].isin(selected)]
        with first_row[2]:
            location = fields["location"]
            selected = st.multiselect(
                location or "Location",
                _dimension_options(df, location),
                key="dashboard_location_filter",
                disabled=not bool(location),
                placeholder="All locations" if location else "Not detected",
            )
            if location and selected:
                filtered = filtered[filtered[location].isin(selected)]

        second_row = st.columns(3)
        for container, field_key, state_key, fallback in (
            (second_row[0], "product", "dashboard_product_filter", "Product"),
            (second_row[1], "customer", "dashboard_customer_filter", "Entity"),
        ):
            with container:
                col = fields[field_key]
                selected = st.multiselect(
                    col or fallback,
                    _dimension_options(df, col),
                    key=state_key,
                    disabled=not bool(col),
                    placeholder=f"All {fallback.lower()}s" if col else "Not detected",
                )
                if col and selected:
                    filtered = filtered[filtered[col].isin(selected)]
        with second_row[2]:
            search = st.text_input(
                "Search",
                key="dashboard_search_filter",
                placeholder="Search visible records",
            ).strip()
            if search:
                searchable = filtered.astype(str).apply(
                    lambda series: series.str.contains(search, case=False, na=False)
                )
                filtered = filtered[searchable.any(axis=1)]
    return filtered


def _render_insights(df: pd.DataFrame, fields: dict, include_unknown: bool) -> None:
    primary = fields["primary_measure"]
    insights = [f"{len(df):,} records are currently included in this dashboard view."]
    for label, col in (
        ("Leading category", fields["category"]),
        ("Top location", fields["location"]),
        ("Leading product", fields["product"]),
    ):
        if col and primary:
            data = _top_sum(df, col, primary, include_unknown, limit=1)
            if not data.empty:
                insights.append(f"{label}: {data.iloc[0][col]} leads by {primary}.")
    secondary = fields["profit"] or fields["secondary_measure"]
    if secondary:
        average = _safe_numeric(df[secondary]).mean()
        if pd.notna(average):
            insights.append(f"Average {secondary}: {_format_measure(float(average), secondary, df)}.")
    body = "<ul style='margin:.35rem 0 0;padding-left:1.1rem'>" + "".join(
        f"<li style='margin:.32rem 0'>{item}</li>" for item in insights[:5]
    ) + "</ul>"
    st.markdown(insight_card("Key Insights", body), unsafe_allow_html=True)
    register_export_summary("dashboard", "Key Insights", "\n".join(f"- {item}" for item in insights[:5]))


def _field_banner(fields: dict) -> None:
    entries = [
        ("&#36;", "Value", fields["primary_measure"], "Primary numeric measure"),
        ("&#128197;", "Date", fields["date"], "Valid date or timestamp"),
        ("&#127991;", "Category", fields["category"], "Main business dimension"),
        ("&#128205;", "Location", fields["location"], "Geographic dimension"),
        ("&#128230;", "Product", fields["product"], "Product, item, or service"),
        ("&#128100;", "Entity", fields["customer"], "Customer, user, or employee"),
        ("&#129534;", "Order", fields["order"], "Order or transaction ID"),
    ]
    html = "".join(
        f"<div><span class='dashboard-field-icon'>{icon}</span>"
        f"<span class='dashboard-field-content'><strong>{label}</strong>"
        f"<b>{column or 'Not detected'}</b>"
        f"<small>{description}</small></span></div>"
        for icon, label, column, description in entries
    )
    st.markdown(f'<div class="dashboard-strip">{html}</div>', unsafe_allow_html=True)


def _render_kpis(df: pd.DataFrame, fields: dict) -> None:
    primary = fields["primary_measure"]
    profit = fields["profit"]
    quantity = fields["quantity"]
    order = fields["order"]
    customer = fields["customer"]

    values = _safe_numeric(df[primary])
    total_value = float(values.sum())
    record_count = int(df[order].nunique(dropna=True)) if order else int(len(df))
    average_value = float(values.mean()) if values.notna().any() else 0.0

    cards = [
        ("Value", _value_label(primary), _format_measure(total_value, primary, df), True),
        ("Records", _order_label(order), format_number(record_count), True),
        ("Average", _value_label(primary, "Average"), _format_measure(average_value, primary, df), True),
    ]
    if profit and profit != primary:
        total_profit = float(_safe_numeric(df[profit]).sum())
        cards.append(("Profit", "Total Profit", _format_measure(total_profit, profit, df), total_profit >= 0))
    if customer:
        cards.append(("Entity", f"Unique {_entity_label(customer)}", format_number(df[customer].nunique(dropna=True)), True))
    if quantity and quantity not in {primary, profit}:
        total_quantity = float(_safe_numeric(df[quantity]).sum())
        cards.append(("Quantity", "Total Quantity", format_number(total_quantity), True))
    register_export_table(
        "dashboard", "Dashboard KPIs",
        pd.DataFrame([{"KPI": label, "Value": value} for _, label, value, _ in cards]),
    )

    columns = st.columns(len(cards))
    icons = {"Value": "$", "Records": "#", "Average": "AVG", "Profit": "+", "Entity": "@", "Quantity": "QTY"}
    for container, (kind, label, value, positive) in zip(columns, cards):
        with container:
            st.markdown(kpi_card(icons[kind], label, value, delta_positive=positive), unsafe_allow_html=True)


def _render_dashboard_page() -> None:
    df = st.session_state.get("df_clean")
    if df is None:
        _dashboard_header(None)
        no_data_warning()
        if st.button("Upload Dataset", key="dashboard_upload_btn"):
            st.session_state.active_page = "📤 Data Upload"
            st.session_state._pending_page = "📤 Data Upload"
            st.rerun()
        return

    fields = detect_dashboard_fields(df)
    _dashboard_header(df, fields)
    df = _dashboard_filters(df, fields)
    if df.empty:
        st.warning("No records match the current dashboard filters.")
        return

    primary = fields["primary_measure"]
    secondary = fields["secondary_measure"]
    profit = fields["profit"]
    quantity = fields["quantity"]
    date_col = fields["date"]
    category = fields["category"]
    location = fields["location"]
    product = fields["product"]
    customer = fields["customer"]
    pareto_dimension = fields["pareto_dimension"]
    bubble_dimension = fields["bubble_dimension"]

    _field_banner(fields)
    include_unknown = st.toggle(
        "Include unknown values in business charts",
        value=False,
        key="dashboard_include_unknown",
        help="Missing or Unknown labels remain in the dataset viewer but are excluded from charts by default.",
    )

    if not primary:
        st.warning("No meaningful numeric measure was detected. The dataset remains available below.")
        st.dataframe(df.head(100), use_container_width=True)
        return

    _render_kpis(df, fields)
    _render_insights(df, fields, include_unknown)
    st.markdown('<div class="fancy-divider"></div>', unsafe_allow_html=True)

    row1_col1, row1_col2 = st.columns([1.45, 1])
    with row1_col1:
        trend_title = generate_chart_title("trend", value_col=primary, date_col=date_col)
        section_header("", trend_title)
        if date_col:
            trend = df[[date_col, primary]].copy()
            trend[date_col] = pd.to_datetime(trend[date_col], errors="coerce")
            trend[primary] = _safe_numeric(trend[primary])
            trend = trend.dropna().set_index(date_col).sort_index().resample("ME")[primary].sum().reset_index()
            if not trend.empty:
                fig = px.line(trend, x=date_col, y=primary, markers=True)
                fig.update_traces(
                    line=dict(width=3, color="#ff6a00", shape="spline"),
                    marker=dict(size=7, color="#ffffff", line=dict(width=2, color="#ff6a00")),
                    fill="tozeroy",
                    fillcolor="rgba(255,106,0,.10)",
                )
                st.plotly_chart(
                    _dashboard_chart(fig, height=390, title=trend_title),
                    use_container_width=True,
                    key="dashboard_line_trend",
                    config=PLOTLY_CONFIG,
                )
            else:
                _render_empty_chart("Trend")
        else:
            _render_empty_chart("Trend")

    with row1_col2:
        share_title = generate_chart_title("share", value_col=primary, category_col=category)
        section_header("", share_title)
        if category:
            data = _top_sum(df, category, primary, include_unknown, limit=8)
            if not data.empty:
                fig = px.pie(data, names=category, values=primary, hole=0.55)
                fig.update_traces(
                    textposition="inside",
                    textinfo="percent+label",
                    marker=dict(
                        colors=["#ff6a00", "#ff9f1a", "#2563eb", "#22c55e", "#8b5cf6", "#ef3e5b"],
                        line=dict(color="#ffffff", width=2),
                    ),
                    pull=[0.025] + [0] * max(len(data) - 1, 0),
                )
                st.plotly_chart(
                    _dashboard_chart(fig, height=390, title=share_title),
                    use_container_width=True,
                    key="dashboard_donut_category",
                    config=PLOTLY_CONFIG,
                )
            else:
                _render_empty_chart("Category Share")
        else:
            _render_empty_chart("Category Share")

    row2_col1, row2_col2 = st.columns(2)
    with row2_col1:
        category_title = generate_chart_title("category_performance", category_col=category)
        section_header("", category_title)
        if category:
            data = _top_sum(df, category, primary, include_unknown)
            if not data.empty:
                fig = px.bar(data, x=category, y=primary, color=primary, color_continuous_scale="Oranges")
                fig.update_traces(marker_line_color="#ffffff", marker_line_width=1, opacity=.92)
                st.plotly_chart(
                    _dashboard_chart(fig, height=390, title=category_title),
                    use_container_width=True,
                    key="dashboard_bar_category",
                    config=PLOTLY_CONFIG,
                )
            else:
                _render_empty_chart("Category Performance")
        else:
            _render_empty_chart("Category Performance")

    with row2_col2:
        location_title = generate_chart_title("location_performance", location_col=location)
        section_header("", location_title)
        if location:
            data = _top_sum(df, location, primary, include_unknown)
            if not data.empty:
                fig = px.bar(data, x=primary, y=location, orientation="h", color=primary, color_continuous_scale="Oranges")
                fig.update_traces(marker_line_color="#ffffff", marker_line_width=1, opacity=.92)
                fig.update_yaxes(autorange="reversed")
                st.plotly_chart(
                    _dashboard_chart(fig, height=390, title=location_title),
                    use_container_width=True,
                    key="dashboard_location_bar",
                    config=PLOTLY_CONFIG,
                )
            else:
                _render_empty_chart(location_title)
        else:
            _render_empty_chart(location_title)

    row3_col1, row3_col2 = st.columns(2)
    with row3_col1:
        contribution_dimension = product or category
        contribution_title = generate_chart_title(
            "contribution",
            category_col=contribution_dimension,
            product_col=product,
        )
        section_header("", contribution_title)
        if contribution_dimension:
            data = _top_sum(df, contribution_dimension, primary, include_unknown, limit=20)
            if not data.empty:
                fig = px.treemap(data, path=[contribution_dimension], values=primary, color=primary, color_continuous_scale="Oranges")
                fig.update_traces(marker=dict(line=dict(color="#ffffff", width=2)), textfont=dict(size=12))
                st.plotly_chart(
                    _dashboard_chart(fig, height=420, title=contribution_title),
                    use_container_width=True,
                    key="dashboard_contribution_treemap",
                    config=PLOTLY_CONFIG,
                )
            else:
                _render_empty_chart(contribution_title)
        else:
            _render_empty_chart(contribution_title)

    with row3_col2:
        relationship_y = profit or quantity or secondary
        relationship_title = generate_chart_title(
            "relationship",
            value_col=primary,
            secondary_col=relationship_y,
        )
        section_header("", relationship_title)
        if relationship_y and relationship_y != primary:
            color_col = category or location
            plot_cols = list(dict.fromkeys([primary, relationship_y] + ([color_col] if color_col else [])))
            data = _without_unknown(df[plot_cols].copy(), [color_col] if color_col else [], include_unknown)
            data[primary] = _safe_numeric(data[primary])
            data[relationship_y] = _safe_numeric(data[relationship_y])
            data = data.dropna(subset=[primary, relationship_y]).head(2500)
            if not data.empty:
                fig = px.scatter(data, x=primary, y=relationship_y, color=color_col, opacity=0.7)
                fig.update_traces(marker=dict(size=9, line=dict(width=1, color="#ffffff")))
                st.plotly_chart(
                    _dashboard_chart(fig, height=420, title=relationship_title),
                    use_container_width=True,
                    key="dashboard_scatter_relationship",
                    config=PLOTLY_CONFIG,
                )
            else:
                _render_empty_chart("Value Relationship")
        else:
            _render_empty_chart("Value Relationship")

    st.markdown('<div class="fancy-divider"></div>', unsafe_allow_html=True)
    extra_col1, extra_col2 = st.columns(2)
    with extra_col1:
        bubble_group = bubble_dimension
        bubble_y = profit or secondary
        bubble_size = quantity if quantity and quantity not in {primary, bubble_y} else primary
        bubble_title = generate_chart_title("bubble")
        section_header("", bubble_title)
        if bubble_group and bubble_y and bubble_y != primary:
            columns = list(dict.fromkeys([bubble_group, primary, bubble_y, bubble_size]))
            data = _without_unknown(df[columns].copy(), [bubble_group], include_unknown)
            for col in [primary, bubble_y, bubble_size]:
                data[col] = _safe_numeric(data[col])
            data = data.dropna().groupby(bubble_group, dropna=False).agg(
                {primary: "sum", bubble_y: "sum", bubble_size: "sum"}
            ).reset_index().nlargest(35, primary)
            if not data.empty:
                fig = px.scatter(
                    data,
                    x=primary,
                    y=bubble_y,
                    size=bubble_size,
                    color=bubble_group,
                    hover_name=bubble_group,
                    size_max=48,
                    opacity=0.78,
                )
                fig.update_traces(marker=dict(line=dict(width=1, color="#ffffff")))
                st.plotly_chart(
                    _dashboard_chart(fig, height=430, title=bubble_title),
                    use_container_width=True,
                    key="dashboard_bubble_chart",
                    config=PLOTLY_CONFIG,
                )
            else:
                _render_empty_chart("Bubble Analysis")
        else:
            _render_empty_chart("Bubble Analysis")

    with extra_col2:
        pareto_group = pareto_dimension
        pareto_title = generate_chart_title("pareto", category_col=pareto_group)
        section_header("", pareto_title)
        if pareto_group:
            data = _pareto_data(df, pareto_group, primary, include_unknown)
            if not data.empty:
                fig = px.bar(data, x=pareto_group, y=primary, color=primary, color_continuous_scale="Oranges")
                fig.update_traces(marker_line_color="#ffffff", marker_line_width=1, opacity=.92)
                fig.add_scatter(
                    x=data[pareto_group],
                    y=data["Cumulative %"],
                    mode="lines+markers",
                    name="Cumulative %",
                    yaxis="y2",
                    line=dict(color="#2563eb", width=3),
                )
                fig.add_hline(y=80, line_dash="dash", line_color="#64748b", yref="y2")
                fig.update_layout(yaxis2=dict(title="Cumulative %", overlaying="y", side="right", range=[0, 105]))
                st.plotly_chart(
                    _dashboard_chart(fig, height=430, title=pareto_title),
                    use_container_width=True,
                    key="dashboard_pareto_chart",
                    config=PLOTLY_CONFIG,
                )
            else:
                _render_empty_chart("Pareto Analysis")
        else:
            _render_empty_chart("Pareto Analysis")

    st.markdown('<div class="fancy-divider"></div>', unsafe_allow_html=True)
    bottom_col1, bottom_col2 = st.columns([1.1, 1])
    with bottom_col1:
        heatmap_group = category or location or product
        heatmap_title = generate_chart_title("heatmap")
        section_header("", heatmap_title)
        if heatmap_group and date_col:
            data = _without_unknown(df[[date_col, heatmap_group, primary]].copy(), [heatmap_group], include_unknown)
            data[date_col] = pd.to_datetime(data[date_col], errors="coerce")
            data[primary] = _safe_numeric(data[primary])
            data = data.dropna()
            data["Month"] = data[date_col].dt.strftime("%Y-%m")
            top_groups = data.groupby(heatmap_group)[primary].sum().nlargest(10).index
            pivot = data[data[heatmap_group].isin(top_groups)].pivot_table(
                index=heatmap_group,
                columns="Month",
                values=primary,
                aggfunc="sum",
                fill_value=0,
            )
            if not pivot.empty:
                fig = px.imshow(pivot, aspect="auto", color_continuous_scale="Oranges")
                st.plotly_chart(
                    _dashboard_chart(fig, height=380, title=heatmap_title),
                    use_container_width=True,
                    key="dashboard_heatmap",
                    config=PLOTLY_CONFIG,
                )
            else:
                _render_empty_chart("Performance Heatmap")
        else:
            _render_empty_chart("Performance Heatmap")

    with bottom_col2:
        section_header("", generate_chart_title("records"))
        display_cols = [
            col
            for col in [date_col, category, location, product or customer, primary, secondary]
            if col
        ]
        display_cols = list(dict.fromkeys(display_cols))
        preview = df[display_cols].copy() if display_cols else df.copy()
        if primary in preview:
            preview[primary] = _safe_numeric(preview[primary])
            preview = preview.sort_values(primary, ascending=False)
        table_search = st.text_input(
            "Search records",
            key="dashboard_table_search",
            placeholder="Filter this table",
            label_visibility="collapsed",
        ).strip()
        if table_search:
            matches = preview.astype(str).apply(
                lambda series: series.str.contains(table_search, case=False, na=False)
            )
            preview = preview[matches.any(axis=1)]

        page_size = 12
        page_count = max(1, (len(preview) + page_size - 1) // page_size)
        current_page = int(st.session_state.get("dashboard_table_page", 1))
        if current_page < 1 or current_page > page_count:
            st.session_state.dashboard_table_page = 1
        controls_left, controls_right = st.columns([1, 1])
        with controls_left:
            page_number = st.number_input(
                "Page",
                min_value=1,
                max_value=page_count,
                value=1,
                step=1,
                key="dashboard_table_page",
            )
        start = (int(page_number) - 1) * page_size
        st.dataframe(
            preview.iloc[start : start + page_size],
            use_container_width=True,
            hide_index=True,
        )
        st.caption(f"Page {int(page_number)} of {page_count} · {len(preview):,} records")


@capture_page_exports("dashboard")
def render_dashboard() -> None:
    with st.container(key="business_dashboard"):
        _render_dashboard_page()
