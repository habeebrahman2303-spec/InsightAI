"""Exploratory data analysis module for InsightAI."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils.export_helpers import capture_page_exports, register_export_summary
from utils.helpers import (
    apply_chart_theme,
    detect_columns,
    generate_cleaning_report,
    no_data_warning,
    page_header,
    profile_dataset,
    section_header,
    select_default_datetime,
    select_default_numeric,
)


def _safe_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _missing_table(df: pd.DataFrame) -> pd.DataFrame:
    missing = df.isna().sum().reset_index()
    missing.columns = ["Column", "Missing Count"]
    missing["Missing %"] = (missing["Missing Count"] / len(df) * 100).round(2) if len(df) else 0
    return missing.sort_values(["Missing Count", "Column"], ascending=[False, True])


def _column_profile(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in df.columns:
        series = df[col]
        rows.append(
            {
                "Column": col,
                "Type": str(series.dtype),
                "Missing": int(series.isna().sum()),
                "Missing %": round(float(series.isna().mean() * 100), 2) if len(series) else 0,
                "Unique": int(series.nunique(dropna=True)),
                "Unique %": round(float(series.nunique(dropna=True) / len(series) * 100), 2) if len(series) else 0,
                "Example": "" if series.dropna().empty else str(series.dropna().iloc[0])[:80],
            }
        )
    return pd.DataFrame(rows)


def _outlier_table(df: pd.DataFrame, numeric_cols: list[str]) -> pd.DataFrame:
    rows = []
    for col in numeric_cols:
        values = _safe_numeric(df[col]).dropna()
        if values.empty:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = values[(values < lower) | (values > upper)]
        rows.append(
            {
                "Column": col,
                "Min": float(values.min()),
                "Q1": float(q1),
                "Median": float(values.median()),
                "Q3": float(q3),
                "Max": float(values.max()),
                "Outliers": int(outliers.shape[0]),
                "Outlier %": round(float(outliers.shape[0] / values.shape[0] * 100), 2),
            }
        )
    return pd.DataFrame(rows).sort_values("Outliers", ascending=False) if rows else pd.DataFrame()


def _date_columns(df: pd.DataFrame) -> list[str]:
    date_cols = df.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]"]).columns.tolist()
    if date_cols:
        return date_cols

    candidates = []
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            continue
        converted = pd.to_datetime(df[col], errors="coerce")
        if converted.notna().sum() >= max(3, int(len(df) * 0.2)):
            candidates.append(col)
    return candidates


def _cleaning_steps(raw_df: pd.DataFrame | None, clean_df: pd.DataFrame) -> pd.DataFrame:
    raw_rows = raw_df.shape[0] if raw_df is not None else clean_df.shape[0]
    raw_cols = raw_df.shape[1] if raw_df is not None else clean_df.shape[1]
    duplicate_rows_removed = max(raw_rows - clean_df.shape[0], 0)
    stripped_columns = sum(1 for col in clean_df.columns if str(col) == str(col).strip())
    date_cols = clean_df.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]"]).columns.tolist()

    return pd.DataFrame(
        [
            {"Cleaning Step": "Original rows", "Result": f"{raw_rows:,}"},
            {"Cleaning Step": "Rows after cleaning", "Result": f"{clean_df.shape[0]:,}"},
            {"Cleaning Step": "Duplicate rows removed", "Result": f"{duplicate_rows_removed:,}"},
            {"Cleaning Step": "Original columns", "Result": f"{raw_cols:,}"},
            {"Cleaning Step": "Columns after cleaning", "Result": f"{clean_df.shape[1]:,}"},
            {"Cleaning Step": "Column names normalized", "Result": f"{stripped_columns:,} columns checked"},
            {"Cleaning Step": "Date/time columns detected", "Result": ", ".join(date_cols) if date_cols else "None"},
            {"Cleaning Step": "Remaining missing values", "Result": f"{int(clean_df.isna().sum().sum()):,}"},
        ]
    )


def _numeric_summary(df: pd.DataFrame, numeric_cols: list[str]) -> pd.DataFrame:
    if not numeric_cols:
        return pd.DataFrame()

    summary = df[numeric_cols].describe().transpose().reset_index()
    summary = summary.rename(columns={"index": "Column"})
    summary["Skewness"] = [df[col].skew() for col in numeric_cols]
    summary["Kurtosis"] = [df[col].kurtosis() for col in numeric_cols]
    return summary


def _categorical_summary(df: pd.DataFrame, categorical_cols: list[str]) -> pd.DataFrame:
    rows = []
    for col in categorical_cols:
        values = df[col].astype(str)
        top_value = values.value_counts(dropna=False).index[0] if not values.empty else ""
        top_count = int(values.value_counts(dropna=False).iloc[0]) if not values.empty else 0
        rows.append(
            {
                "Column": col,
                "Unique": int(values.nunique(dropna=True)),
                "Top Value": top_value,
                "Top Count": top_count,
                "Top %": round(top_count / len(values) * 100, 2) if len(values) else 0,
            }
        )
    return pd.DataFrame(rows)


def _fit_linear_model(df: pd.DataFrame, target_col: str, feature_cols: list[str]) -> tuple[pd.DataFrame, dict, dict]:
    model_df = df[[target_col] + feature_cols].copy()
    model_df[target_col] = _safe_numeric(model_df[target_col])
    model_df = model_df.dropna(subset=[target_col])

    features = pd.get_dummies(model_df[feature_cols], drop_first=True, dummy_na=True)
    features = features.apply(pd.to_numeric, errors="coerce")
    features = features.fillna(features.median(numeric_only=True)).fillna(0)

    if features.empty or model_df.shape[0] < 5:
        return pd.DataFrame(), {}, {}

    target = model_df[target_col].astype(float)
    dataset = pd.concat([target.rename("Actual"), features], axis=1).dropna()
    if dataset.shape[0] < 5 or dataset.shape[1] < 2:
        return pd.DataFrame(), {}, {}

    train = dataset.sample(frac=0.8, random_state=42)
    test = dataset.drop(train.index)
    if test.empty:
        test = train.copy()

    x_train = np.column_stack([np.ones(train.shape[0]), train.drop(columns=["Actual"]).to_numpy(dtype=float)])
    y_train = train["Actual"].to_numpy(dtype=float)
    x_test = np.column_stack([np.ones(test.shape[0]), test.drop(columns=["Actual"]).to_numpy(dtype=float)])
    y_test = test["Actual"].to_numpy(dtype=float)

    coefficients, *_ = np.linalg.lstsq(x_train, y_train, rcond=None)
    predictions = x_test @ coefficients
    residuals = y_test - predictions

    mae = float(np.mean(np.abs(residuals)))
    rmse = float(np.sqrt(np.mean(residuals**2)))
    denominator = float(np.sum((y_test - np.mean(y_test)) ** 2))
    r2 = 1 - float(np.sum(residuals**2)) / denominator if denominator else 0.0

    result = pd.DataFrame({"Actual": y_test, "Predicted": predictions, "Residual": residuals})
    metrics = {"Rows Used": dataset.shape[0], "Features Used": dataset.shape[1] - 1, "MAE": mae, "RMSE": rmse, "R2": r2}
    model = {
        "coefficients": coefficients,
        "feature_columns": train.drop(columns=["Actual"]).columns.tolist(),
        "feature_cols": feature_cols,
    }
    return result, metrics, model


def _build_linear_model(df: pd.DataFrame, target_col: str, feature_cols: list[str]) -> tuple[pd.DataFrame, dict]:
    predictions, metrics, _ = _fit_linear_model(df, target_col, feature_cols)
    return predictions, metrics


def _predict_with_model(input_row: dict, model: dict) -> float:
    encoded = pd.Series(0.0, index=model["feature_columns"])
    for feature, value in input_row.items():
        if feature in encoded.index:
            encoded[feature] = float(value)
            continue

        dummy_name = f"{feature}_{value}"
        if dummy_name in encoded.index:
            encoded[dummy_name] = 1.0

    values = np.concatenate([[1.0], encoded.to_numpy(dtype=float)])
    return float(values @ model["coefficients"])


def _build_anomaly_series(df: pd.DataFrame, date_col: str, target_col: str, frequency: str) -> pd.DataFrame:
    data = df[[date_col, target_col]].dropna().copy()
    data[date_col] = pd.to_datetime(data[date_col], errors="coerce")
    data[target_col] = _safe_numeric(data[target_col])
    data = data.dropna()

    if data.empty:
        return pd.DataFrame(columns=["Date", "Value"])

    return (
        data.set_index(date_col)
        .sort_index()
        .resample(frequency)[target_col]
        .sum()
        .reset_index()
        .rename(columns={date_col: "Date", target_col: "Value"})
    )


def _detect_anomalies(series: pd.DataFrame, window: int, threshold: float) -> pd.DataFrame:
    result = series.copy()
    result["Rolling Average"] = result["Value"].rolling(window=window, min_periods=2).mean()
    result["Rolling Std"] = result["Value"].rolling(window=window, min_periods=2).std().fillna(0)
    result["Z Score"] = ((result["Value"] - result["Rolling Average"]) / result["Rolling Std"].replace(0, pd.NA)).fillna(0)
    result["Status"] = "Normal"
    result.loc[result["Z Score"] >= threshold, "Status"] = "Spike"
    result.loc[result["Z Score"] <= -threshold, "Status"] = "Drop"
    return result


@capture_page_exports("eda")
def render_eda() -> None:
    page_header("📊", "Exploratory Data Analysis", "Review the uploaded dataset first, then clean it when you are ready.")

    raw_df = st.session_state.get("df")
    clean_df = st.session_state.get("df_clean")
    if raw_df is None:
        no_data_warning()
        if st.button("Upload Dataset", key="eda_upload_btn"):
            st.session_state.active_page = "📤 Data Upload"
            st.session_state._pending_page = "📤 Data Upload"
            st.rerun()
        return
    if raw_df.empty or raw_df.shape[1] == 0:
        st.warning("The uploaded dataset is empty. Please upload a dataset with rows and columns.")
        return

    st.session_state.setdefault("eda_show_cleaned", False)

    if not st.session_state.eda_show_cleaned:
        raw_auto_profile = profile_dataset(raw_df)
        raw_numeric_cols = raw_auto_profile["meaningful_numeric_columns"]
        raw_categorical_cols = raw_auto_profile["meaningful_categorical_columns"]
        raw_missing = _missing_table(raw_df)
        raw_profile = _column_profile(raw_df)

        section_header("📥", "Normal Uploaded Dataset", "This is your original dataset before EDA cleaning is applied.")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Rows", f"{raw_df.shape[0]:,}")
        c2.metric("Columns", f"{raw_df.shape[1]:,}")
        c3.metric("Missing Cells", f"{int(raw_df.isna().sum().sum()):,}")
        c4.metric("Duplicate Rows", f"{int(raw_df.duplicated().sum()):,}")

        st.dataframe(raw_df.head(100), use_container_width=True)

        col1, col2 = st.columns([1, 2])
        with col1:
            if st.button("Clean Dataset", key="eda_clean_dataset", use_container_width=True):
                st.session_state.eda_show_cleaned = True
                st.rerun()
        with col2:
            st.info("Press Clean Dataset to remove duplicates, normalize column names, trim text, detect date columns, and open the full EDA workspace.")

        tabs = st.tabs(["Raw Data Quality", "Raw Column Profile", "Raw Distributions"])
        with tabs[0]:
            section_header("✅", "Raw Data Quality")
            st.dataframe(raw_missing, use_container_width=True, hide_index=True)
            if raw_missing["Missing Count"].sum() > 0:
                fig = px.bar(raw_missing[raw_missing["Missing Count"] > 0], x="Column", y="Missing Count", color="Missing %")
                st.plotly_chart(apply_chart_theme(fig, title="Raw Missing Values by Column"), use_container_width=True, key="eda_raw_missing_chart")
            else:
                st.success("No missing values detected in the uploaded data.")

        with tabs[1]:
            section_header("📋", "Raw Column Profile")
            st.dataframe(raw_profile, use_container_width=True, hide_index=True)

        with tabs[2]:
            col1, col2 = st.columns(2)
            with col1:
                if raw_numeric_cols:
                    selected_num = st.selectbox("Raw numeric column", raw_numeric_cols, key="raw_numeric_select")
                    fig = px.histogram(raw_df, x=selected_num, nbins=35, marginal="box")
                    st.plotly_chart(apply_chart_theme(fig, title=f"Raw Distribution of {selected_num}"), use_container_width=True, key="eda_raw_numeric_dist_chart")
                else:
                    st.info("No numeric columns available.")
            with col2:
                if raw_categorical_cols:
                    selected_cat = st.selectbox("Raw categorical column", raw_categorical_cols, key="raw_cat_select")
                    counts = raw_df[selected_cat].astype(str).value_counts().head(20).reset_index()
                    counts.columns = [selected_cat, "Count"]
                    fig = px.bar(counts, x="Count", y=selected_cat, orientation="h")
                    fig.update_yaxes(autorange="reversed")
                    st.plotly_chart(apply_chart_theme(fig, title=f"Raw Top Values in {selected_cat}"), use_container_width=True, key="eda_raw_cat_values_chart")
                else:
                    st.info("No categorical columns available.")
        return

    if clean_df is None:
        st.warning("Cleaned data is not available. Please upload the dataset again.")
        return

    df = clean_df
    register_export_summary("eda", "EDA Overview",
                            f"Exploratory analysis of {len(df):,} rows and {len(df.columns):,} columns.")
    if st.button("Back to Normal Dataset", key="eda_back_to_raw"):
        st.session_state.eda_show_cleaned = False
        st.rerun()

    auto_profile = profile_dataset(df)
    numeric_cols = auto_profile["meaningful_numeric_columns"]
    categorical_cols = auto_profile["meaningful_categorical_columns"]
    date_cols = auto_profile["datetime_columns"] or _date_columns(df)
    missing = _missing_table(df)
    profile = _column_profile(df)
    outliers = _outlier_table(df, numeric_cols)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Clean Rows", f"{df.shape[0]:,}")
    c2.metric("Columns", f"{df.shape[1]:,}")
    c3.metric("Missing Cells", f"{int(df.isna().sum().sum()):,}")
    c4.metric("Duplicates Left", f"{int(df.duplicated().sum()):,}")
    c5.metric("Date Columns", f"{len(date_cols):,}")

    section_header("👀", "Cleaned Dataset", "This is the cleaned dataset after pressing Clean Dataset.")
    st.dataframe(df.head(100), use_container_width=True)

    tabs = st.tabs(
        [
            "Cleaning Report",
            "Data Quality",
            "Column Profile",
            "Distributions",
            "Relationships",
            "Time Analysis",
            "Univariate",
            "Bivariate",
            "Multivariate",
            "Anomaly Detection",
            "Data Viewer",
        ]
    )

    with tabs[0]:
        section_header("🧹", "After Cleaning Summary", "What changed after upload cleaning.")
        st.dataframe(generate_cleaning_report(raw_df, df) if raw_df is not None else _cleaning_steps(raw_df, df), use_container_width=True, hide_index=True)

        mapping = detect_columns(df)
        mapping_df = pd.DataFrame(
            [{"Business Role": key.title(), "Detected Column": value or "Not detected"} for key, value in mapping.items()]
        )
        section_header("🧭", "Detected Business Fields")
        st.dataframe(mapping_df, use_container_width=True, hide_index=True)

        if raw_df is not None:
            col1, col2 = st.columns(2)
            with col1:
                section_header("📥", "Before Cleaning Preview")
                st.dataframe(raw_df.head(25), use_container_width=True)
            with col2:
                section_header("📤", "After Cleaning Preview")
                st.dataframe(df.head(25), use_container_width=True)

    with tabs[1]:
        section_header("✅", "Data Quality Checks")
        q1, q2, q3, q4 = st.columns(4)
        q1.metric("Complete Columns", f"{int((missing['Missing Count'] == 0).sum()):,}")
        q2.metric("Columns With Missing", f"{int((missing['Missing Count'] > 0).sum()):,}")
        q3.metric("Duplicate Rows", f"{int(df.duplicated().sum()):,}")
        q4.metric("High Cardinality Columns", f"{len(auto_profile['high_cardinality_columns']):,}")

        st.dataframe(missing, use_container_width=True, hide_index=True)
        if missing["Missing Count"].sum() > 0:
            fig = px.bar(missing[missing["Missing Count"] > 0], x="Column", y="Missing Count", color="Missing %")
            st.plotly_chart(apply_chart_theme(fig, title="Missing Values by Column"), use_container_width=True, key="eda_clean_missing_chart")
        else:
            st.success("No missing values detected after cleaning.")

        if not outliers.empty:
            section_header("⚠️", "Numeric Outlier Scan", "IQR-based outlier counts for numeric columns.")
            st.dataframe(outliers, use_container_width=True, hide_index=True)

    with tabs[2]:
        section_header("📋", "Column Profile")
        st.dataframe(profile, use_container_width=True, hide_index=True)

        col1, col2 = st.columns(2)
        with col1:
            if categorical_cols:
                selected_cat = st.selectbox("Inspect categorical column", categorical_cols, key="profile_cat")
                values = df[selected_cat].astype(str).value_counts(dropna=False).head(25).reset_index()
                values.columns = [selected_cat, "Count"]
                fig = px.bar(values, x=selected_cat, y="Count")
                st.plotly_chart(apply_chart_theme(fig, title=f"Top Values in {selected_cat}"), use_container_width=True, key="eda_profile_cat_values_chart")
        with col2:
            if numeric_cols:
                selected_num = st.selectbox("Inspect numeric column", numeric_cols, key="profile_num")
                stats = df[selected_num].describe().reset_index()
                stats.columns = ["Metric", "Value"]
                st.dataframe(stats, use_container_width=True, hide_index=True)

    with tabs[3]:
        section_header("📈", "Distributions")
        col1, col2 = st.columns(2)
        with col1:
            if numeric_cols:
                selected_num = st.selectbox("Numeric distribution", numeric_cols, key="eda_numeric_select")
                fig = px.histogram(df, x=selected_num, nbins=35, marginal="box")
                st.plotly_chart(apply_chart_theme(fig, title=f"Distribution of {selected_num}"), use_container_width=True, key="eda_distribution_numeric_chart")
            else:
                st.info("No numeric columns available.")
        with col2:
            if categorical_cols:
                selected_cat = st.selectbox("Categorical distribution", categorical_cols, key="eda_cat_select")
                counts = df[selected_cat].astype(str).value_counts().head(20).reset_index()
                counts.columns = [selected_cat, "Count"]
                fig = px.bar(counts, x="Count", y=selected_cat, orientation="h")
                fig.update_yaxes(autorange="reversed")
                st.plotly_chart(apply_chart_theme(fig, title=f"Top Values in {selected_cat}"), use_container_width=True, key="eda_distribution_cat_chart")
            else:
                st.info("No categorical columns available.")

    with tabs[4]:
        section_header("🔗", "Relationships")
        if len(numeric_cols) >= 2:
            corr = df[numeric_cols].corr(numeric_only=True)
            fig = px.imshow(corr, text_auto=True, aspect="auto", color_continuous_scale="Oranges")
            st.plotly_chart(apply_chart_theme(fig, height=520, title="Numeric Correlation Matrix"), use_container_width=True, key="eda_relationship_corr_chart")

            x_col = st.selectbox("Scatter X", numeric_cols, key="scatter_x")
            y_options = [col for col in numeric_cols if col != x_col] or numeric_cols
            y_col = st.selectbox("Scatter Y", y_options, key="scatter_y")
            color_col = st.selectbox("Optional color", [None] + categorical_cols, key="scatter_color")
            fig = px.scatter(df, x=x_col, y=y_col, color=color_col, opacity=0.7)
            st.plotly_chart(apply_chart_theme(fig, title=f"{x_col} vs {y_col}"), use_container_width=True, key="eda_relationship_scatter_chart")
        else:
            st.info("Relationship analysis requires at least two meaningful numeric measures.")

    with tabs[5]:
        section_header("📅", "Time Analysis")
        if date_cols and numeric_cols:
            default_date = select_default_datetime(df, auto_profile)
            default_date = default_date if default_date in date_cols else date_cols[0]
            date_col = st.selectbox("Date column", date_cols, index=date_cols.index(default_date), key="time_date")
            default_value = select_default_numeric(df, auto_profile)
            value_index = numeric_cols.index(default_value) if default_value in numeric_cols else 0
            value_col = st.selectbox("Value column", numeric_cols, index=value_index, key="time_value")
            frequency = st.selectbox("Group by", ["Daily", "Weekly", "Monthly", "Quarterly"], index=2)
            freq_map = {"Daily": "D", "Weekly": "W", "Monthly": "ME", "Quarterly": "QE"}

            try:
                trend = df[[date_col, value_col]].copy()
                trend[date_col] = pd.to_datetime(trend[date_col], errors="coerce")
                trend[value_col] = _safe_numeric(trend[value_col])
                trend = trend.dropna().set_index(date_col).sort_index().resample(freq_map[frequency])[value_col].sum().reset_index()
                if trend.empty:
                    st.warning("Time analysis is not available for this dataset.")
                else:
                    fig = px.line(trend, x=date_col, y=value_col, markers=True)
                    st.plotly_chart(apply_chart_theme(fig, title=f"{value_col} Over Time"), use_container_width=True, key="eda_time_trend_chart")
                    st.dataframe(trend, use_container_width=True, hide_index=True)
            except Exception:
                st.warning("This chart could not be generated for the selected columns.")
        else:
            st.warning("Time analysis is not available for this dataset.")

    with tabs[6]:
        section_header("🔎", "Univariate Analysis", "Analyze one variable at a time, like manual EDA in a notebook.")
        uni_col = st.selectbox("Select column", df.columns.tolist(), key="manual_uni_col")

        if uni_col in date_cols:
            dates = pd.to_datetime(df[uni_col], errors="coerce").dropna()
            c1, c2, c3 = st.columns(3)
            c1.metric("Min Date", dates.min().strftime("%Y-%m-%d") if not dates.empty else "N/A")
            c2.metric("Max Date", dates.max().strftime("%Y-%m-%d") if not dates.empty else "N/A")
            c3.metric("Unique Dates", f"{dates.nunique():,}")
            if dates.empty:
                st.warning("No valid dates are available in this column.")
            else:
                date_frame = dates.rename("Date").to_frame()
                monthly = date_frame.set_index("Date").resample("ME").size().rename("Count").reset_index()
                yearly = date_frame.assign(Year=date_frame["Date"].dt.year).groupby("Year").size().rename("Count").reset_index()
                left, right = st.columns(2)
                with left:
                    try:
                        fig = px.line(monthly, x="Date", y="Count", markers=True)
                        st.plotly_chart(apply_chart_theme(fig, title=f"Monthly Count Trend: {uni_col}"), use_container_width=True, key="eda_uni_date_month")
                    except Exception:
                        st.warning("This chart could not be generated for the selected columns.")
                with right:
                    try:
                        fig = px.bar(yearly, x="Year", y="Count")
                        st.plotly_chart(apply_chart_theme(fig, title=f"Yearly Count: {uni_col}"), use_container_width=True, key="eda_uni_date_year")
                    except Exception:
                        st.warning("This chart could not be generated for the selected columns.")
        elif uni_col in numeric_cols:
            values = _safe_numeric(df[uni_col]).dropna()
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("Mean", f"{values.mean():,.2f}" if not values.empty else "N/A")
            c2.metric("Median", f"{values.median():,.2f}" if not values.empty else "N/A")
            c3.metric("Std Dev", f"{values.std():,.2f}" if not values.empty else "N/A")
            c4.metric("Min", f"{values.min():,.2f}" if not values.empty else "N/A")
            c5.metric("Max", f"{values.max():,.2f}" if not values.empty else "N/A")

            col1, col2 = st.columns(2)
            with col1:
                fig = px.histogram(df, x=uni_col, nbins=40, marginal="box")
                st.plotly_chart(apply_chart_theme(fig, title=f"Histogram: {uni_col}"), use_container_width=True, key="eda_uni_hist_chart")
            with col2:
                fig = px.box(df, y=uni_col, points="outliers")
                st.plotly_chart(apply_chart_theme(fig, title=f"Box Plot: {uni_col}"), use_container_width=True, key="eda_uni_box_chart")

            st.dataframe(values.describe().reset_index().rename(columns={"index": "Metric", uni_col: "Value"}), use_container_width=True, hide_index=True)
        else:
            unique_count = df[uni_col].nunique(dropna=True)
            if unique_count > 10:
                st.warning("This column has many unique values, showing top 10 only.")
            counts = df[uni_col].astype(str).value_counts(dropna=False).head(10).reset_index()
            counts.columns = [uni_col, "Count"]
            c1, c2, c3 = st.columns(3)
            c1.metric("Unique Values", f"{df[uni_col].nunique(dropna=True):,}")
            c2.metric("Missing", f"{df[uni_col].isna().sum():,}")
            c3.metric("Top Value", str(counts.iloc[0][uni_col]) if not counts.empty else "N/A")

            fig = px.bar(counts, x="Count", y=uni_col, orientation="h")
            fig.update_yaxes(autorange="reversed")
            st.plotly_chart(apply_chart_theme(fig, title=f"Value Counts: {uni_col}"), use_container_width=True, key="eda_uni_value_counts_chart")
            st.dataframe(counts, use_container_width=True, hide_index=True)

        section_header("📊", "All Column Summaries")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Numeric Summary**")
            st.dataframe(_numeric_summary(df, numeric_cols), use_container_width=True, hide_index=True)
        with col2:
            st.markdown("**Categorical Summary**")
            st.dataframe(_categorical_summary(df, categorical_cols), use_container_width=True, hide_index=True)

    with tabs[7]:
        section_header("↔️", "Bivariate Analysis", "Compare two variables and inspect their relationship.")
        analysis_type = st.selectbox(
            "Analysis type",
            ["Numeric vs Numeric", "Categorical vs Numeric", "Datetime vs Numeric", "Categorical vs Categorical"],
            key="manual_bi_type",
        )

        if analysis_type == "Numeric vs Numeric":
            if len(numeric_cols) >= 2:
                x_col = st.selectbox("X numeric column", numeric_cols, key="bi_num_x")
                y_col = st.selectbox("Y numeric column", [col for col in numeric_cols if col != x_col] or numeric_cols, key="bi_num_y")
                fig = px.scatter(df, x=x_col, y=y_col, opacity=0.7)
                st.plotly_chart(apply_chart_theme(fig, title=f"{x_col} vs {y_col}"), use_container_width=True, key="eda_bi_num_scatter_chart")
                corr_value = df[[x_col, y_col]].corr(numeric_only=True).iloc[0, 1]
                st.metric("Correlation", f"{corr_value:.3f}")
            else:
                st.info("Need at least two numeric columns.")

        elif analysis_type == "Categorical vs Numeric":
            if categorical_cols and numeric_cols:
                cat_col = st.selectbox("Categorical column", categorical_cols, key="bi_cat")
                num_col = st.selectbox("Numeric column", numeric_cols, key="bi_num")
                top_categories = df[cat_col].astype(str).value_counts().head(20).index
                filtered = df[df[cat_col].astype(str).isin(top_categories)].copy()
                fig = px.box(filtered, x=cat_col, y=num_col, points="outliers")
                st.plotly_chart(apply_chart_theme(fig, height=460, title=f"{num_col} by {cat_col}"), use_container_width=True, key="eda_bi_cat_num_box_chart")
                grouped = filtered.groupby(cat_col, dropna=False)[num_col].agg(["count", "mean", "median", "sum"]).reset_index()
                st.dataframe(grouped.sort_values("sum", ascending=False), use_container_width=True, hide_index=True)
            else:
                st.info("Need at least one categorical and one numeric column.")

        elif analysis_type == "Datetime vs Numeric":
            if date_cols and numeric_cols:
                date_col = st.selectbox("Datetime column", date_cols, key="bi_date")
                num_col = st.selectbox("Numeric column", numeric_cols, key="bi_date_num")
                try:
                    trend = df[[date_col, num_col]].copy()
                    trend[date_col] = pd.to_datetime(trend[date_col], errors="coerce")
                    trend[num_col] = _safe_numeric(trend[num_col])
                    trend = trend.dropna().set_index(date_col).sort_index().resample("ME")[num_col].mean().reset_index()
                    if trend.empty:
                        st.info("The selected columns do not contain enough valid values.")
                    else:
                        fig = px.line(trend, x=date_col, y=num_col, markers=True)
                        st.plotly_chart(apply_chart_theme(fig, title=f"{num_col} over {date_col}"), use_container_width=True, key="eda_bi_date_num_chart")
                except Exception:
                    st.warning("This chart could not be generated for the selected columns.")
            else:
                st.info("Need at least one datetime and one numeric column.")
        else:
            if len(categorical_cols) >= 2:
                row_col = st.selectbox("Rows", categorical_cols, key="bi_cat_row")
                col_col = st.selectbox("Columns", [col for col in categorical_cols if col != row_col] or categorical_cols, key="bi_cat_col")
                crosstab = pd.crosstab(df[row_col].astype(str), df[col_col].astype(str)).head(30)
                fig = px.imshow(crosstab, aspect="auto", color_continuous_scale="Oranges")
                st.plotly_chart(apply_chart_theme(fig, height=520, title=f"{row_col} x {col_col}"), use_container_width=True, key="eda_bi_cat_cat_heatmap")
                st.dataframe(crosstab, use_container_width=True)
            else:
                st.info("Need at least two categorical columns.")

    with tabs[8]:
        section_header("🧠", "Multivariate Analysis", "Study multiple variables together.")
        if len(numeric_cols) >= 2:
            selected_numeric = st.multiselect(
                "Select numeric columns",
                numeric_cols,
                default=numeric_cols[: min(5, len(numeric_cols))],
                key="multi_numeric_cols",
            )
            color_col = st.selectbox("Color by category", [None] + categorical_cols, key="multi_color")

            if len(selected_numeric) >= 2:
                corr = df[selected_numeric].corr(numeric_only=True)
                fig = px.imshow(corr, text_auto=True, aspect="auto", color_continuous_scale="Oranges")
                st.plotly_chart(apply_chart_theme(fig, height=520, title="Selected Correlation Heatmap"), use_container_width=True, key="eda_multi_corr_chart")

                pair_cols = selected_numeric[:4]
                complete_rows = df.dropna(subset=pair_cols)
                if len(pair_cols) >= 2 and not complete_rows.empty:
                    sample_cols = pair_cols + ([color_col] if color_col else [])
                    sample = complete_rows[sample_cols].sample(min(500, complete_rows.shape[0]), random_state=42)
                    fig = px.scatter_matrix(sample, dimensions=pair_cols, color=color_col)
                    st.plotly_chart(apply_chart_theme(fig, height=650, title="Scatter Matrix"), use_container_width=True, key="eda_multi_scatter_matrix")
            else:
                st.info("Select at least two numeric columns.")
        else:
            st.info("Need at least two numeric columns for multivariate analysis.")

        if categorical_cols and numeric_cols:
            section_header("🏷️", "Grouped Multivariate Summary")
            group_col = st.selectbox("Group by", categorical_cols, key="multi_group")
            value_cols = st.multiselect(
                "Aggregate numeric columns",
                numeric_cols,
                default=numeric_cols[: min(3, len(numeric_cols))],
                key="multi_value_cols",
            )
            if value_cols:
                grouped = df.groupby(group_col, dropna=False)[value_cols].agg(["count", "mean", "sum"]).head(30)
                st.dataframe(grouped, use_container_width=True)

    with tabs[9]:
        section_header("🚨", "Anomaly Detection", "Check whether anomalies exist before and after cleaning.")
        raw_date_cols = _date_columns(raw_df) if raw_df is not None else []
        raw_numeric_cols = []
        if raw_df is not None:
            raw_anomaly_profile = profile_dataset(raw_df)
            raw_numeric_cols = raw_anomaly_profile["meaningful_numeric_columns"]

        if numeric_cols:
            frequency_options = {"Daily": "D", "Weekly": "W", "Monthly": "ME"}
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                default_date = select_default_datetime(df, auto_profile)
                default_date = default_date if default_date in date_cols else (date_cols[0] if date_cols else None)
                anomaly_date_col = st.selectbox("Date column", date_cols, index=date_cols.index(default_date), key="eda_anomaly_date") if date_cols else None
            with c2:
                default_target = select_default_numeric(df, auto_profile)
                default_target = default_target if default_target in numeric_cols else numeric_cols[0]
                anomaly_target_col = st.selectbox("Value column", numeric_cols, index=numeric_cols.index(default_target), key="eda_anomaly_target")
            with c3:
                anomaly_frequency = st.selectbox("Time interval", list(frequency_options.keys()), index=2, key="eda_anomaly_frequency")
            with c4:
                anomaly_threshold = st.slider("Sensitivity", min_value=1.0, max_value=4.0, value=2.0, step=0.25, key="eda_anomaly_threshold")

            anomaly_window = st.slider("Comparison window", min_value=3, max_value=12, value=4, key="eda_anomaly_window")

            def render_anomaly_result(label: str, source_df: pd.DataFrame, date_col_name: str, target_col_name: str, chart_key: str) -> None:
                if date_col_name:
                    series = _build_anomaly_series(source_df, date_col_name, target_col_name, frequency_options[anomaly_frequency])
                else:
                    values = _safe_numeric(source_df[target_col_name]).dropna().reset_index(drop=True)
                    series = pd.DataFrame({"Date": values.index + 1, "Value": values})
                if len(series) < 4:
                    st.warning("Not enough data for anomaly detection.")
                    st.caption(f"Method used: rolling z-score | Sensitivity: {anomaly_threshold:.2f} | Periods checked: {len(series):,} | Anomaly count: 0")
                    st.dataframe(series, use_container_width=True, hide_index=True)
                    return

                result = _detect_anomalies(series, window=anomaly_window, threshold=anomaly_threshold)
                anomalies = result[result["Status"] != "Normal"].copy()
                if anomalies.empty:
                    st.success(f"{label}: No anomaly detected.")
                else:
                    st.error(f"{label}: {len(anomalies):,} anomaly point(s) detected.")

                m1, m2, m3 = st.columns(3)
                m1.metric("Time Periods", f"{len(result):,}")
                m2.metric("Anomalies", f"{len(anomalies):,}")
                m3.metric("Latest Value", f"{result['Value'].iloc[-1]:,.2f}")
                st.caption(f"Method used: rolling z-score | Sensitivity: {anomaly_threshold:.2f} | Periods checked: {len(result):,} | Anomaly count: {len(anomalies):,}")

                fig = go.Figure()
                fig.add_trace(go.Scatter(x=result["Date"], y=result["Value"], mode="lines+markers", name=target_col_name))
                if not anomalies.empty:
                    fig.add_trace(
                        go.Scatter(
                            x=anomalies["Date"],
                            y=anomalies["Value"],
                            mode="markers",
                            name="Anomaly",
                            marker=dict(color="#dc2626", size=12, symbol="x"),
                        )
                    )
                st.plotly_chart(
                    apply_chart_theme(fig, height=320, title=f"{label} Anomaly Check"),
                    use_container_width=True,
                    key=chart_key,
                )

                if not anomalies.empty:
                    details = anomalies[["Date", "Value", "Z Score", "Status"]].copy()
                    details["Date"] = details["Date"].dt.strftime("%Y-%m-%d")
                    st.dataframe(details, use_container_width=True, hide_index=True)

            before_col, after_col = st.columns(2)
            with before_col:
                section_header("📥", "Before Cleaning")
                raw_date_col = anomaly_date_col if raw_df is not None and anomaly_date_col in raw_df.columns else (raw_date_cols[0] if raw_date_cols else None)
                raw_target_col = anomaly_target_col if raw_df is not None and anomaly_target_col in raw_df.columns else (raw_numeric_cols[0] if raw_numeric_cols else None)
                if raw_df is not None and raw_date_col and raw_target_col:
                    render_anomaly_result("Before cleaning", raw_df, raw_date_col, raw_target_col, "eda_anomaly_before")
                else:
                    st.info("Before-cleaning anomaly check needs a date column and numeric column in the original data.")

            with after_col:
                section_header("📤", "After Cleaning")
                render_anomaly_result("After cleaning", df, anomaly_date_col, anomaly_target_col, "eda_anomaly_after")
        else:
            st.warning("Not enough data for anomaly detection.")

    with tabs[10]:
        section_header("👀", "Cleaned Dataset")
        search = st.text_input("Search cleaned data", key="eda_search")
        view = df.copy()
        if search:
            mask = view.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)
            view = view[mask]

        st.dataframe(view, use_container_width=True)
