"""Generic automatic time-series forecasting page for InsightAI."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from utils.export_helpers import capture_page_exports, register_export_summary, register_export_table

from utils.forecast_helpers import (
    FREQUENCIES,
    METHODS,
    create_forecast_summary,
    default_aggregation,
    detect_forecast_columns,
    forecast_with_method,
    prepare_time_series,
    validate_forecast_model,
)
from utils.helpers import apply_chart_theme, no_data_warning, page_header, section_header


PAGE_UPLOAD = "📤 Data Upload"
COUNT_RECORDS = "Count Records"


def _go_to_upload() -> None:
    st.session_state.active_page = PAGE_UPLOAD
    st.session_state._pending_page = PAGE_UPLOAD
    st.rerun()


def _render_forecast_chart(history: pd.DataFrame, forecast: pd.DataFrame, target_label: str, method: str) -> None:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=pd.concat([forecast["Future Date"], forecast["Future Date"].iloc[::-1]]),
            y=pd.concat([forecast["Possible High"], forecast["Possible Low"].iloc[::-1]]),
            fill="toself",
            fillcolor="rgba(37,99,235,.13)",
            line=dict(color="rgba(37,99,235,0)"),
            hoverinfo="skip",
            name="Confidence Range",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=history["Date"],
            y=history["Actual"],
            mode="lines+markers",
            name="Historical",
            line=dict(color="#f97316", width=3),
            marker=dict(size=6, color="#ffffff", line=dict(color="#f97316", width=2)),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=forecast["Future Date"],
            y=forecast["Predicted Value"],
            mode="lines+markers",
            name="Forecast",
            line=dict(color="#2563eb", width=3, dash="dash"),
            marker=dict(size=7, color="#2563eb"),
        )
    )
    fig.update_xaxes(title="Date", tickformat="%b %Y")
    fig.update_yaxes(title=target_label)
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
    )
    st.plotly_chart(
        apply_chart_theme(fig, height=480, title=f"{target_label} Forecast - {method}"),
        use_container_width=True,
        key="forecast_main_chart",
    )


def _render_summary_cards(summary: dict) -> None:
    validation = summary["validation"] or {}
    cards = [
        ("Last Actual", summary["last_actual"], "number"),
        ("Next Forecast", summary["next_forecast"], "number"),
        ("Average Forecast", summary["average_forecast"], "number"),
        ("Forecast Total", summary["forecast_total"], "number"),
        ("Method Used", summary["method"], "text"),
        ("Validation MAPE", validation.get("MAPE"), "percent"),
    ]
    columns = st.columns(3)
    for index, (label, value, kind) in enumerate(cards):
        container = columns[index % 3]
        if value is None or (isinstance(value, float) and pd.isna(value)):
            display = "N/A"
        elif kind == "number":
            display = f"{value:,.2f}"
        elif kind == "percent":
            display = f"{value:.2f}%"
        else:
            display = str(value)
        container.metric(label, display)


def _render_validation(validation: dict | None) -> None:
    section_header("Check", "Forecast Validation", "Historical holdout performance before projecting future periods.")
    if validation is None:
        st.info("Not enough historical periods for validation.")
        return
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("MAE", f"{validation['MAE']:,.3f}")
    c2.metric("RMSE", f"{validation['RMSE']:,.3f}")
    c3.metric("MAPE", f"{validation['MAPE']:.2f}%" if validation["MAPE"] is not None else "N/A")
    c4.metric("Test Periods", f"{validation['Test Periods']:,}")
    st.caption(f"Validation used: {validation['Validation Method']}")


@capture_page_exports("forecasting")
def render_forecasting() -> None:
    page_header("Forecast", "Forecasting", "Automatic statistical forecasting for any dated structured dataset.")
    df = st.session_state.get("df_clean")
    if df is None:
        no_data_warning()
        if st.button("Upload Dataset", key="forecast_upload_btn"):
            _go_to_upload()
        return
    if df.empty:
        st.warning("Forecasting is not available for this dataset.")
        return

    detected = detect_forecast_columns(df)
    date_cols = detected["date_columns"]
    numeric_targets = detected["numeric_targets"]
    if not date_cols or not numeric_targets:
        st.warning("Forecasting is not available for this dataset. A valid date column, numeric target, and enough time periods are required.")
        return

    target_options = numeric_targets
    default_date = detected["default_date"] if detected["default_date"] in date_cols else date_cols[0]
    default_target = detected["default_target"] if detected["default_target"] in numeric_targets else (
        numeric_targets[0]
    )

    section_header("Setup", "Forecast Settings", "Choose the time scale and let Auto Select find a suitable method.")
    with st.container(border=True):
        first = st.columns(4)
        with first[0]:
            date_col = st.selectbox("Date column", date_cols, index=date_cols.index(default_date), key="forecast_date")
        with first[1]:
            target_choice = st.selectbox(
                "Target",
                target_options,
                index=target_options.index(default_target),
                key="forecast_target",
            )
        target_col = None if target_choice == COUNT_RECORDS else target_choice
        aggregation_options = ["Sum", "Mean", "Median", "Count"]
        aggregation_default = default_aggregation(target_col)
        with first[2]:
            aggregation = st.selectbox(
                "Aggregation",
                aggregation_options,
                index=aggregation_options.index(aggregation_default),
                key="forecast_aggregation",
            )
        with first[3]:
            frequency = st.selectbox("Frequency", list(FREQUENCIES), index=2, key="forecast_frequency")

        second = st.columns(2)
        with second[0]:
            method = st.selectbox("Forecast method", METHODS, index=0, key="forecast_method")
        with second[1]:
            horizon = st.slider("Future periods", min_value=1, max_value=36, value=6, key="forecast_horizon")

    target_label = target_choice if aggregation != "Count" else f"{target_choice} Count"
    series = prepare_time_series(df, date_col, target_col, frequency, aggregation)
    if series.empty:
        st.warning("No usable dated observations were found for the selected settings.")
        return
    if len(series) < 3:
        st.warning("Forecasting is not available for this dataset. A valid date column, numeric target, and enough time periods are required.")
        st.dataframe(series, use_container_width=True, hide_index=True)
        return

    try:
        forecast_result = forecast_with_method(series, method, horizon, frequency)
        validation = validate_forecast_model(series, forecast_result["method"], frequency)
    except Exception as exc:
        st.warning(f"Forecasting could not be completed with these settings: {exc}")
        return

    summary = create_forecast_summary(
        series,
        forecast_result,
        date_col,
        target_label,
        frequency,
        validation,
    )
    forecast = forecast_result["forecast"]
    st.session_state.forecast_summary = {**summary, "horizon": horizon}
    st.session_state.forecast_table = forecast.copy()
    register_export_table("forecasting", "Forecast Table", forecast)
    register_export_summary("forecasting", "Forecast Summary", summary)

    section_header("Output", "Forecast Output", "Historical observations, projected values, and expanding uncertainty.")
    _render_summary_cards(summary)
    _render_validation(validation)

    st.markdown(
        f"""
        <div class="insight-card">
            <div class="insight-title">Forecast Explanation</div>
            <div class="insight-body">
                <strong>Date:</strong> {summary["date_column"]}<br>
                <strong>Target:</strong> {summary["target"]}<br>
                <strong>Frequency:</strong> {summary["frequency"]}<br>
                <strong>Method:</strong> {summary["method"]}<br>
                <strong>Why selected:</strong> {summary["reason"]}<br>
                The projected direction is <strong>{summary["direction"]}</strong>.
                This is a statistical estimate based on historical behavior and is not guaranteed.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _render_forecast_chart(series, forecast, target_label, summary["method"])

    section_header("Table", "Future Forecast Table")
    display = forecast.copy()
    display["Future Date"] = display["Future Date"].dt.strftime("%Y-%m-%d")
    st.dataframe(display, use_container_width=True, hide_index=True)
