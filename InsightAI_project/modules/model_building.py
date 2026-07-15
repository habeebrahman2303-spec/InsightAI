"""Generic AutoML model-building page for InsightAI."""

from __future__ import annotations


import pandas as pd
import plotly.express as px
import streamlit as st
from utils.export_helpers import (
    capture_page_exports, register_export_model, register_export_summary, register_export_table,
)

from utils.helpers import apply_chart_theme, no_data_warning, page_header, profile_dataset, section_header
from utils.ml_helpers import (
    classification_subtype,
    detect_ml_task,
    generate_prediction_inputs,
    get_feature_importance,
    inspect_feature_leakage,
    recommend_feature_columns,
    recommend_models,
    recommend_target_columns,
    train_and_compare_models,
    validate_training_data,
)


PAGE_UPLOAD = "📤 Data Upload"
NO_TARGET = "No target - use clustering"


def _go_to_upload() -> None:
    st.session_state.active_page = PAGE_UPLOAD
    st.session_state._pending_page = PAGE_UPLOAD
    st.rerun()


def _task_reason(task: str, target: str | None) -> str:
    if task == "regression":
        return f"Regression detected because `{target}` is a continuous numeric target."
    if task == "classification":
        return f"Classification detected because `{target}` contains a limited set of labels or classes."
    if task == "clustering":
        return "Clustering selected because no supervised target is being used."
    return "The selected target is not suitable for automatic model building."


def _task_badge(task: str) -> str:
    labels = {
        "regression": "Regression",
        "classification": "Classification",
        "clustering": "Clustering",
        "invalid": "Invalid target",
    }
    return labels.get(task, task.title())


def _display_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        return pd.DataFrame()
    return frame.replace([float("inf"), float("-inf")], pd.NA).fillna("N/A")


def _valid_number(value) -> bool:
    try:
        return pd.notna(value) and float(value) not in {float("inf"), float("-inf")}
    except (TypeError, ValueError):
        return False


def _render_removed_features(removed_features: list[dict]) -> None:
    if not removed_features:
        st.success("No target leakage or unsafe identifier features were detected in the selected training features.")
        return
    section_header("Guard", "Removed Features", "These columns were automatically excluded before training.")
    st.dataframe(_display_frame(pd.DataFrame(removed_features)), use_container_width=True, hide_index=True)


def _render_setup_strip(df: pd.DataFrame, profile: dict, task: str, target: str | None, features: list[str], models: dict) -> None:
    task_label = _task_badge(task)
    subtype = classification_subtype(df, target) if task == "classification" else None
    if subtype:
        task_label = f"{subtype.title()} Classification"
    st.markdown(
        f"""
        <div class="dashboard-strip">
            <div><strong>Task</strong><br>{task_label}</div>
            <div><strong>Target</strong><br>{target or "Not selected"}</div>
            <div><strong>Features</strong><br>{len(features):,} selected</div>
            <div><strong>Models</strong><br>{len(models):,} recommended</div>
            <div><strong>Rows</strong><br>{len(df):,} available</div>
            <div><strong>Excluded IDs</strong><br>{len(profile["identifier_columns"]):,}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_metrics(bundle: dict) -> None:
    task, metrics = bundle["task"], bundle["metrics"]
    if task == "regression":
        values = [
            ("MAE", metrics.get("MAE")),
            ("RMSE", metrics.get("RMSE")),
            ("R2", metrics.get("R2")),
            ("MAPE", metrics.get("MAPE %")),
            ("CV Mean", metrics.get("CV Mean")),
        ]
    elif task == "classification":
        values = [
            ("Accuracy", metrics.get("Accuracy")),
            ("Precision", metrics.get("Precision")),
            ("Recall", metrics.get("Recall")),
            ("F1", metrics.get("F1")),
        ]
        if _valid_number(metrics.get("ROC AUC")):
            values.append(("ROC AUC", metrics.get("ROC AUC")))
    else:
        values = [
            ("Silhouette", metrics.get("Silhouette")),
            ("Clusters", metrics.get("Clusters")),
            ("Rows Used", bundle["train_size"]),
        ]
    columns = st.columns(len(values))
    for container, (label, value) in zip(columns, values):
        if not _valid_number(value):
            display = "N/A"
        elif label in {"Clusters", "Rows Used"}:
            display = f"{int(value):,}"
        elif label == "MAPE":
            display = f"{value:.2f}%"
        else:
            display = f"{value:.3f}"
        container.metric(label, display)


def _render_diagnostics(bundle: dict) -> None:
    task = bundle["task"]
    predictions = bundle["predictions"]
    if task == "regression":
        required = {"Actual", "Predicted", "Residual"}
        if not required <= set(predictions.columns) or predictions[list(required)].dropna().empty:
            st.info("Regression diagnostics cannot be displayed for this result.")
            return
        left, right = st.columns(2)
        with left:
            try:
                fig = px.scatter(predictions, x="Actual", y="Predicted", opacity=0.75)
                fig.add_shape(type="line", x0=predictions["Actual"].min(), y0=predictions["Actual"].min(), x1=predictions["Actual"].max(), y1=predictions["Actual"].max(), line=dict(color="#f97316", dash="dash"))
                st.plotly_chart(apply_chart_theme(fig, title="Actual vs Predicted"), use_container_width=True, key="automl_actual_predicted")
            except Exception:
                st.info("Actual vs predicted chart cannot be displayed for this result.")
        with right:
            try:
                fig = px.histogram(predictions, x="Residual", nbins=35)
                st.plotly_chart(apply_chart_theme(fig, title="Residual Distribution"), use_container_width=True, key="automl_residuals")
            except Exception:
                st.info("Residual chart cannot be displayed for this result.")
    elif task == "classification":
        if "confusion_matrix" not in bundle or "classes" not in bundle:
            st.info("Classification diagnostics cannot be displayed for this result.")
            return
        left, right = st.columns([1, 1.3])
        with left:
            try:
                matrix = bundle["confusion_matrix"]
                labels = [str(value) for value in bundle["classes"]]
                fig = px.imshow(matrix, x=labels, y=labels, text_auto=True, color_continuous_scale="Oranges")
                fig.update_xaxes(title="Predicted")
                fig.update_yaxes(title="Actual")
                st.plotly_chart(apply_chart_theme(fig, title="Confusion Matrix"), use_container_width=True, key="automl_confusion")
            except Exception:
                st.info("Confusion matrix cannot be displayed for this result.")
        with right:
            st.dataframe(_display_frame(bundle.get("classification_report", pd.DataFrame())), use_container_width=True)
    else:
        try:
            counts = predictions["Cluster"].value_counts().sort_index().rename_axis("Cluster").reset_index(name="Rows")
            fig = px.bar(counts, x="Cluster", y="Rows", color="Cluster", color_continuous_scale="Oranges")
            st.plotly_chart(apply_chart_theme(fig, title="Cluster Size Distribution"), use_container_width=True, key="automl_clusters")
        except Exception:
            st.info("Cluster chart cannot be displayed for this result.")


def _render_importance(bundle: dict) -> None:
    section_header("Rank", "Feature Importance", "Top transformed features used by the selected model.")
    importance = get_feature_importance(bundle)
    if importance.empty:
        st.info("Feature importance is not available for this model.")
        return
    left, right = st.columns([1.5, 1])
    with left:
        chart_data = importance.sort_values("Importance")
        try:
            fig = px.bar(chart_data, x="Importance", y="Feature", orientation="h", color="Importance", color_continuous_scale="Oranges")
            st.plotly_chart(apply_chart_theme(fig, height=420, title="Top Feature Importance"), use_container_width=True, key="automl_importance")
        except Exception:
            st.info("Feature importance chart cannot be displayed for this model.")
    with right:
        st.dataframe(_display_frame(importance), use_container_width=True, hide_index=True)


def _render_weak_warning(bundle: dict) -> None:
    task, metrics = bundle["task"], bundle["metrics"]
    if task == "regression" and metrics.get("R2", 1) < 0.3:
        st.warning("Model performance is weak. Try adding better features or choosing a different target.")
    elif task == "classification" and metrics.get("F1", 1) < 0.6:
        st.warning("Model performance is weak. Check class imbalance or feature quality.")
    elif task == "clustering" and metrics.get("Silhouette", 1) < 0.25:
        st.warning("Clusters may not be well separated.")
    suspicious = (
        task == "regression" and metrics.get("R2") is not None and metrics["R2"] >= 0.98
    ) or (
        task == "classification" and metrics.get("Accuracy") is not None and metrics["Accuracy"] >= 0.98
    )
    if suspicious:
        st.warning("The model score is suspiciously high. Review the selected features for target leakage or duplicate target information.")
    for warning in bundle.get("warnings", []):
        st.warning(warning)


def _render_prediction(df: pd.DataFrame, bundle: dict) -> None:
    section_header("Predict", "Dynamic Prediction", "Inputs use the same preprocessing pipeline as model training.")
    specs = generate_prediction_inputs(df, bundle["feature_cols"])
    input_row, outside_range = {}, []
    with st.form("automl_prediction_form"):
        columns = st.columns(2)
        for index, spec in enumerate(specs):
            with columns[index % 2]:
                key = f"automl_input_{index}_{spec['column']}"
                if spec["kind"] == "numeric":
                    value = st.number_input(spec["column"], value=spec["default"], key=key)
                    if spec["min"] is not None and (value < spec["min"] or value > spec["max"]):
                        outside_range.append(spec["column"])
                elif spec["kind"] == "categorical":
                    value = st.selectbox(spec["column"], spec["options"], key=key)
                elif spec["kind"] == "date":
                    value = st.date_input(spec["column"], value=spec["default"], key=key)
                else:
                    value = st.checkbox(spec["column"], value=spec["default"], key=key)
                input_row[spec["column"]] = value
        submitted = st.form_submit_button("Generate Prediction", use_container_width=True)

    if not submitted:
        return
    input_df = pd.DataFrame([input_row])
    pipeline = bundle["pipeline"]
    try:
        prediction = pipeline.predict(input_df)[0]
    except Exception as exc:
        st.warning(f"Prediction cannot be produced for these inputs: {exc}")
        return
    if bundle["task"] == "regression":
        st.metric(f"Predicted {bundle['target_col']}", f"{float(prediction):,.3f}")
    elif bundle["task"] == "classification":
        st.metric("Predicted Class", str(prediction))
        if hasattr(pipeline, "predict_proba"):
            try:
                probabilities = pipeline.predict_proba(input_df)[0]
                probability_df = pd.DataFrame({"Class": pipeline.classes_, "Probability": probabilities})
                confidence = float(probabilities.max())
                st.success(f"Prediction confidence: {confidence:.1%}")
                st.dataframe(_display_frame(probability_df), use_container_width=True, hide_index=True)
            except Exception:
                st.info("Class probabilities are not available for this prediction.")
    else:
        st.metric("Assigned Cluster", str(prediction))
    if outside_range:
        st.warning("Some numeric inputs are outside the training range: " + ", ".join(outside_range))
    st.dataframe(_display_frame(input_df), use_container_width=True, hide_index=True)


@capture_page_exports("model_building")
def render_model_building() -> None:
    page_header("ML", "Model Building", "Generic AutoML baselines for regression, classification, and clustering.")
    df = st.session_state.get("df_clean")
    if df is None:
        no_data_warning()
        if st.button("Upload Dataset", key="model_upload_btn"):
            _go_to_upload()
        return
    if df.empty or df.shape[1] < 2:
        st.warning("Not enough valid features to build a model.")
        return

    profile = profile_dataset(df)
    target_candidates = recommend_target_columns(df)
    target_options = target_candidates + [NO_TARGET]

    section_header("Setup", "Model Setup", "Choose a safe target or use unsupervised clustering.")
    target_choice = st.selectbox(
        "Target column",
        target_options,
        index=0 if target_candidates else len(target_options) - 1,
        key="automl_target",
    )
    target_col = None if target_choice == NO_TARGET else target_choice
    task = detect_ml_task(df, target_col)
    recommended_features = recommend_feature_columns(df, target_col)
    allow_identifiers = st.toggle(
        "Allow identifier and high-cardinality fields",
        value=False,
        help="Use only when these columns are genuine predictive attributes. Leakage checks still run before training.",
        key=f"automl_allow_ids_{target_col or 'clustering'}",
    )
    if allow_identifiers:
        safe_feature_options = [col for col in df.columns if col != target_col]
    else:
        safe_feature_options = recommended_features

    feature_cols = st.multiselect(
        "Feature columns",
        safe_feature_options,
        default=[col for col in recommended_features if col in safe_feature_options],
        key=f"automl_features_{target_col or 'clustering'}",
    )
    audited_features, removed_features = inspect_feature_leakage(df, target_col, feature_cols, task, allow_identifiers)
    model_options = recommend_models(task, df, target_col, audited_features)
    _render_setup_strip(df, profile, task, target_col, audited_features, model_options)

    st.info(_task_reason(task, target_col))
    if profile["datetime_columns"] and profile["meaningful_numeric_columns"]:
        st.caption("Forecasting is also recommended for this dataset. Use the dedicated Forecasting page for time-series prediction.")
    if not target_candidates:
        st.warning("No strong target column detected. Please choose a target manually or use clustering.")
    if task == "invalid":
        st.warning("This target is not suitable for automatic modeling. Choose another target or use clustering.")
        return
    _render_removed_features(removed_features)

    split_col, cv_col = st.columns(2)
    with split_col:
        test_percent = st.slider("Test set", min_value=15, max_value=35, value=20, step=5, disabled=task == "clustering")
    with cv_col:
        use_cv = st.toggle("Cross-validation", value=True, disabled=task == "clustering")

    issues = validate_training_data(df, target_col, audited_features, task)
    if issues:
        if not audited_features:
            st.warning("Not enough valid features to build a model.")
        for issue in issues:
            st.warning(issue)
        return

    if st.button("Train and Compare Models", key="automl_train", use_container_width=True, type="primary"):
        with st.spinner("Training and comparing recommended models..."):
            try:
                bundle = train_and_compare_models(
                    df, target_col, feature_cols, task, test_size=test_percent / 100, use_cv=use_cv,
                    allow_identifiers=allow_identifiers,
                )
                st.session_state.eda_model = bundle
            except Exception as exc:
                st.error(f"Model training could not be completed: {exc}")
                return

    bundle = st.session_state.get("eda_model")
    if not bundle:
        st.info("Configure the model and click Train and Compare Models.")
        return
    register_export_model("model_building", bundle.get("pipeline"))
    register_export_summary("model_building", "Best Model",
                            f"{bundle.get('best_name', 'Model')} — {bundle.get('metrics', {})}")
    register_export_table("model_building", "Model Metrics",
                          _display_frame(pd.DataFrame([bundle.get("metrics", {})])))
    if isinstance(bundle.get("comparison"), pd.DataFrame):
        register_export_table("model_building", "Model Comparison", _display_frame(bundle["comparison"]))
    if bundle.get("target_col") != target_col or bundle.get("feature_cols") != audited_features:
        st.info("The setup changed. Train again to compare models with the current selection.")
        return

    section_header("Compare", "Model Comparison", "The strongest model is selected automatically from test performance.")
    st.dataframe(_display_frame(bundle["comparison"]), use_container_width=True, hide_index=True)
    _render_removed_features(bundle.get("removed_features", []))
    if bundle.get("failed_models"):
        st.info("Some models could not train and were skipped.")
        st.dataframe(_display_frame(pd.DataFrame(bundle["failed_models"])), use_container_width=True, hide_index=True)
    st.success(f"Best model: {bundle['best_name']}")

    split1, split2, split3, split4 = st.columns(4)
    split1.metric("Train Rows", f"{bundle['train_size']:,}")
    split2.metric("Test Rows", f"{bundle['test_size']:,}")
    split3.metric("Split", bundle["split_ratio"])
    split4.metric("Best Model", bundle["best_name"])
    _render_metrics(bundle)
    _render_weak_warning(bundle)
    _render_diagnostics(bundle)
    _render_importance(bundle)

    excluded_count = len(profile["identifier_columns"] + profile["geo_code_columns"] + profile["text_columns"])
    st.markdown(
        f"""
        <div class="insight-card">
            <div class="insight-title">Model Explanation</div>
            <div class="insight-body">
                {_task_reason(task, target_col)}
                <strong>{bundle["best_name"]}</strong> achieved the best comparison score.
                {excluded_count} identifier, geo-code, or long-text fields were excluded from automatic defaults.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _render_prediction(df, bundle)
