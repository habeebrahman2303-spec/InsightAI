"""Reusable generic AutoML helpers for structured tabular datasets."""

from __future__ import annotations

from difflib import SequenceMatcher
import math
import re

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    silhouette_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from utils.helpers import is_sequential_column, normalize_column_name, profile_dataset


REGRESSION_TARGET_PATTERNS = (
    "amount", "sales", "revenue", "profit", "price", "cost", "salary",
    "score", "rating", "balance", "quantity", "duration", "value", "income",
)
CLASSIFICATION_TARGET_PATTERNS = (
    "target", "label", "class", "status", "category", "churn", "fraud",
    "default", "result", "outcome", "approved", "disease", "diagnosis",
    "pass", "fail", "response", "risk",
)
IDENTIFIER_NAME_PATTERNS = (
    "id", "uuid", "guid", "row", "row number", "index", "serial", "serial number",
    "invoice", "invoice number", "order", "order number", "hash", "key", "token",
    "reference", "transaction", "record number",
)
LEAKAGE_NAME_PATTERNS = (
    "target", "label", "prediction", "predicted", "actual", "final", "result",
    "output", "after", "copy", "derived", "encoded", "code",
)


class DateTimeFeatures(BaseEstimator, TransformerMixin):
    """Convert datetime columns into stable calendar features."""

    def fit(self, X, y=None):
        self.columns_ = list(X.columns) if hasattr(X, "columns") else [f"date_{i}" for i in range(np.asarray(X).shape[1])]
        return self

    def transform(self, X):
        frame = pd.DataFrame(X, columns=self.columns_)
        output = []
        for col in self.columns_:
            values = pd.to_datetime(frame[col], errors="coerce")
            output.extend(
                [
                    values.dt.year.fillna(0),
                    values.dt.month.fillna(0),
                    values.dt.day.fillna(0),
                    values.dt.dayofweek.fillna(0),
                    values.dt.quarter.fillna(0),
                    values.dt.dayofweek.isin([5, 6]).astype(int),
                ]
            )
        return np.column_stack(output) if output else np.empty((len(frame), 0))

    def get_feature_names_out(self, input_features=None):
        columns = list(input_features) if input_features is not None else self.columns_
        suffixes = ("year", "month", "day", "day_of_week", "quarter", "is_weekend")
        return np.array([f"{col}_{suffix}" for col in columns for suffix in suffixes], dtype=object)


class BooleanFeatures(BaseEstimator, TransformerMixin):
    """Convert boolean-like columns into numeric 0/1 features."""

    def fit(self, X, y=None):
        self.columns_ = list(X.columns) if hasattr(X, "columns") else [f"bool_{i}" for i in range(np.asarray(X).shape[1])]
        return self

    def transform(self, X):
        frame = pd.DataFrame(X, columns=self.columns_)
        output = pd.DataFrame(index=frame.index)
        truthy = {"true", "yes", "y", "1", "t"}
        for col in self.columns_:
            values = frame[col]
            if pd.api.types.is_bool_dtype(values):
                output[col] = values.fillna(False).astype(int)
            else:
                output[col] = values.astype(str).str.strip().str.lower().isin(truthy).astype(int)
        return output.to_numpy(dtype=float)

    def get_feature_names_out(self, input_features=None):
        return np.array(list(input_features) if input_features is not None else self.columns_, dtype=object)


def _name_has(name: str, patterns: tuple[str, ...]) -> bool:
    normalized = normalize_column_name(name)
    compact = normalized.replace("_", "")
    return any(normalize_column_name(pattern).replace("_", "") in compact for pattern in patterns)


def _is_finite_number(value) -> bool:
    try:
        return bool(np.isfinite(float(value)))
    except (TypeError, ValueError):
        return False


def _safe_metric(value, default=None):
    return float(value) if _is_finite_number(value) else default


def _clean_metric_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    return frame.replace([np.inf, -np.inf], np.nan)


def _normalized_values(series: pd.Series) -> pd.Series:
    values = series.replace([np.inf, -np.inf], np.nan)
    if pd.api.types.is_numeric_dtype(values):
        return pd.to_numeric(values, errors="coerce").round(10)
    return values.astype(str).str.strip().str.lower().where(values.notna(), np.nan)


def _looks_like_hash_or_uuid(series: pd.Series) -> bool:
    sample = series.dropna().astype(str).str.strip()
    if sample.empty:
        return False
    if len(sample) > 1000:
        sample = sample.sample(1000, random_state=42)
    uuid_pattern = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", re.I)
    hash_pattern = re.compile(r"^[0-9a-f]{24,128}$", re.I)
    uuid_ratio = sample.map(lambda value: bool(uuid_pattern.match(value))).mean()
    hash_ratio = sample.map(lambda value: bool(hash_pattern.match(value))).mean()
    return bool(uuid_ratio >= 0.75 or hash_ratio >= 0.75)


def _is_random_unique_identifier(name: str, series: pd.Series) -> bool:
    values = series.dropna()
    if values.empty:
        return False
    unique_ratio = values.nunique(dropna=True) / len(values)
    name_hint = _name_has(name, IDENTIFIER_NAME_PATTERNS)
    return bool(
        _looks_like_hash_or_uuid(series)
        or (name_hint and unique_ratio >= 0.2)
        or (is_sequential_column(series) and not _name_has(name, REGRESSION_TARGET_PATTERNS))
        or (len(values) >= 20 and unique_ratio >= 0.98 and not pd.api.types.is_numeric_dtype(series))
    )


def _should_auto_ignore_identifier(name: str, series: pd.Series) -> bool:
    if _is_random_unique_identifier(name, series):
        return True
    if pd.api.types.is_numeric_dtype(series) and not _name_has(name, IDENTIFIER_NAME_PATTERNS):
        return False
    return _name_has(name, IDENTIFIER_NAME_PATTERNS)


def _classification_cardinality_limit(rows: int) -> int:
    return max(10, min(30, int(math.sqrt(max(rows, 1)))))


def detect_ml_task(df: pd.DataFrame, target_col: str | None) -> str:
    """Detect regression, classification, or clustering for a selected target."""
    if not target_col or target_col not in df.columns:
        return "clustering"
    profile = profile_dataset(df)
    if target_col in set(
        profile["identifier_columns"]
        + profile["geo_code_columns"]
        + profile["datetime_columns"]
        + profile["text_columns"]
    ):
        return "invalid"

    target = df[target_col].dropna()
    if target.empty or target.nunique() < 2:
        return "invalid"
    if pd.api.types.is_bool_dtype(target) or not pd.api.types.is_numeric_dtype(target):
        return "classification"

    unique_count = int(target.nunique())
    classification_limit = _classification_cardinality_limit(len(target))
    if unique_count <= classification_limit and unique_count / len(target) <= 0.2:
        return "classification"
    return "regression"


def classification_subtype(df: pd.DataFrame, target_col: str | None) -> str | None:
    if not target_col or target_col not in df.columns:
        return None
    unique_count = int(df[target_col].dropna().nunique())
    if unique_count == 2:
        return "binary"
    if unique_count > 2:
        return "multi-class"
    return None


def recommend_target_columns(df: pd.DataFrame) -> list[str]:
    """Rank safe supervised-learning targets using semantics and cardinality."""
    profile = profile_dataset(df)
    blocked = set(
        profile["identifier_columns"]
        + profile["geo_code_columns"]
        + profile["datetime_columns"]
        + profile["text_columns"]
        + profile["constant_columns"]
        + profile["email_columns"]
        + profile["phone_columns"]
        + profile["url_columns"]
    )
    candidates = []
    for col in df.columns:
        if col in blocked:
            continue
        values = df[col].dropna()
        unique_count = int(values.nunique())
        if unique_count < 2:
            continue
        if not pd.api.types.is_numeric_dtype(values) and (unique_count > 50 or unique_count / len(values) > 0.5):
            continue
        task = detect_ml_task(df, col)
        if task not in {"regression", "classification"}:
            continue
        score = 0
        if task == "regression" and _name_has(col, REGRESSION_TARGET_PATTERNS):
            score += 10
            regression_priority = (
                (("outcome", "target", "revenue", "sales"), 6),
                (("profit", "amount", "value", "income"), 5),
                (("price", "balance", "salary", "score", "rating"), 4),
                (("cost", "quantity", "duration"), 3),
            )
            score += next((points for patterns, points in regression_priority if _name_has(col, patterns)), 0)
        if task == "classification" and _name_has(col, CLASSIFICATION_TARGET_PATTERNS):
            score += 20
        if task == "classification" and unique_count == 2:
            score += 4
        if col in profile["meaningful_numeric_columns"]:
            score += 3
        candidates.append((score, col))
    return [col for _, col in sorted(candidates, key=lambda item: (-item[0], df.columns.get_loc(item[1])))]


def _is_leakage_name(feature: str, target: str) -> bool:
    feature_name = normalize_column_name(feature)
    target_name = normalize_column_name(target)
    if feature_name == target_name:
        return True
    similarity = SequenceMatcher(None, feature_name, target_name).ratio()
    target_tokens = {token for token in target_name.split("_") if len(token) > 2}
    feature_tokens = set(feature_name.split("_"))
    leakage_tokens = set(LEAKAGE_NAME_PATTERNS)
    same_outcome_family = (
        _name_has(feature, REGRESSION_TARGET_PATTERNS) and _name_has(target, REGRESSION_TARGET_PATTERNS)
    ) or (
        _name_has(feature, CLASSIFICATION_TARGET_PATTERNS) and _name_has(target, CLASSIFICATION_TARGET_PATTERNS)
    )
    return (
        similarity >= 0.82
        or bool(target_tokens & feature_tokens and leakage_tokens & feature_tokens)
        or bool(same_outcome_family and leakage_tokens & feature_tokens)
    )


def _mapping_accuracy(feature: pd.Series, target: pd.Series) -> float:
    data = pd.DataFrame({"feature": _normalized_values(feature), "target": _normalized_values(target)}).dropna()
    if data.empty:
        return 0.0
    mapping = data.groupby("feature", dropna=False)["target"].agg(lambda values: values.value_counts().index[0])
    predicted = data["feature"].map(mapping)
    return float((predicted == data["target"]).mean())


def _is_one_to_one_mapping(feature: pd.Series, target: pd.Series, task_type: str) -> bool:
    data = pd.DataFrame({"feature": _normalized_values(feature), "target": _normalized_values(target)}).dropna()
    if len(data) < 4:
        return False
    if task_type == "regression":
        return False
    by_feature = data.groupby("feature", dropna=False)["target"].nunique().max()
    by_target = data.groupby("target", dropna=False)["feature"].nunique().max()
    return bool(by_feature == 1 and by_target == 1 and data["feature"].nunique() >= 2)


def _near_perfect_numeric_relation(feature: pd.Series, target: pd.Series, task_type: str) -> bool:
    data = pd.DataFrame(
        {
            "feature": pd.to_numeric(feature.replace([np.inf, -np.inf], np.nan), errors="coerce"),
            "target": pd.to_numeric(target.replace([np.inf, -np.inf], np.nan), errors="coerce"),
        }
    ).dropna()
    if len(data) < 8 or data["feature"].nunique() < 2 or data["target"].nunique() < 2:
        return False
    corr = abs(float(data["feature"].corr(data["target"])))
    if task_type == "regression" and _is_finite_number(corr) and corr >= 0.995:
        return True
    return False


def _can_use_value_mapping_for_leakage(feature: pd.Series, target: pd.Series) -> bool:
    data = pd.DataFrame({"feature": _normalized_values(feature), "target": _normalized_values(target)}).dropna()
    if len(data) < 4:
        return False
    feature_unique = data["feature"].nunique()
    target_unique = data["target"].nunique()
    return bool(feature_unique <= max(50, int(len(data) * 0.5)) or feature_unique <= target_unique * 3)


def _target_generated_name(feature: str, target: str) -> bool:
    feature_name = normalize_column_name(feature)
    target_name = normalize_column_name(target)
    target_tokens = {token for token in target_name.split("_") if len(token) > 2}
    feature_tokens = set(feature_name.split("_"))
    return bool(target_tokens and target_tokens <= feature_tokens and feature_tokens & set(LEAKAGE_NAME_PATTERNS))


def inspect_feature_leakage(
    df: pd.DataFrame,
    target_col: str | None,
    feature_cols: list[str],
    task_type: str,
    allow_identifiers: bool = False,
) -> tuple[list[str], list[dict]]:
    """Remove features that are identifiers or leak target information."""
    if not feature_cols:
        return [], []
    profile = profile_dataset(df)
    removed: list[dict] = []
    safe_features: list[str] = []
    blocked = set(profile["constant_columns"])
    if not allow_identifiers:
        blocked.update(
            profile["identifier_columns"]
            + profile["geo_code_columns"]
            + profile["email_columns"]
            + profile["phone_columns"]
            + profile["url_columns"]
            + profile["high_cardinality_columns"]
        )
    for col in feature_cols:
        if col not in df.columns:
            removed.append({"Feature": col, "Reason": "Column is no longer present in the dataset."})
            continue
        if target_col and col == target_col:
            removed.append({"Feature": col, "Reason": "This is the selected target."})
            continue
        if col in blocked:
            if col in profile["constant_columns"]:
                reason = "Constant columns do not provide useful training signal."
            elif col in profile["identifier_columns"] and not _should_auto_ignore_identifier(col, df[col]):
                safe_features.append(col)
                continue
            elif _should_auto_ignore_identifier(col, df[col]) or col in profile["identifier_columns"]:
                reason = "Identifier-like column, such as an ID, UUID, row number, order number, invoice number, hash, or random unique key."
            elif col in profile["high_cardinality_columns"]:
                reason = "High-cardinality column that behaves like a unique identifier."
            else:
                reason = "Sensitive or non-modeling column excluded from automatic training."
            removed.append({"Feature": col, "Reason": reason})
            continue
        if not target_col or task_type == "clustering":
            safe_features.append(col)
            continue
        target = df[target_col]
        feature = df[col]
        reason = None
        if _is_leakage_name(col, target_col) or _target_generated_name(col, target_col):
            reason = f"Column name suggests it was copied, encoded, predicted, or generated from `{target_col}`."
        elif _normalized_values(feature).equals(_normalized_values(target)):
            reason = f"Duplicate target information; values match `{target_col}`."
        elif _is_one_to_one_mapping(feature, target, task_type):
            reason = f"Perfectly maps to `{target_col}` and can reveal the target."
        elif _near_perfect_numeric_relation(feature, target, task_type):
            reason = f"Near-perfect numeric relationship with `{target_col}`."
        elif (
            task_type == "classification"
            and _can_use_value_mapping_for_leakage(feature, target)
            and _mapping_accuracy(feature, target) >= 0.995
        ):
            reason = f"Perfectly predicts `{target_col}` from this feature."
        if reason:
            removed.append({"Feature": col, "Reason": reason})
        else:
            safe_features.append(col)
    deduped = []
    seen = set()
    for item in removed:
        if item["Feature"] in seen:
            continue
        seen.add(item["Feature"])
        deduped.append(item)
    return safe_features, deduped


def recommend_feature_columns(df: pd.DataFrame, target_col: str | None) -> list[str]:
    """Select useful, non-identifying, non-leaking model features."""
    profile = profile_dataset(df)
    blocked = set(
        profile["identifier_columns"]
        + profile["geo_code_columns"]
        + profile["constant_columns"]
        + profile["text_columns"]
        + profile["email_columns"]
        + profile["phone_columns"]
        + profile["url_columns"]
        + profile["high_cardinality_columns"]
    )
    if target_col:
        blocked.add(target_col)

    selected = []
    for col in df.columns:
        if col in blocked or df[col].isna().mean() > 0.7:
            continue
        if target_col and _is_leakage_name(col, target_col):
            continue
        if any(df[col].equals(df[existing]) for existing in selected):
            continue
        selected.append(col)
    task_type = detect_ml_task(df, target_col)
    safe_features, _ = inspect_feature_leakage(df, target_col, selected, task_type)
    return safe_features


def recommend_models(task_type: str, df: pd.DataFrame, target_col: str | None, feature_cols: list[str]) -> dict:
    """Return suitable estimators for dataset size and task type."""
    rows, columns = len(df), len(feature_cols)
    if task_type == "regression":
        models = {
            "Linear Regression": LinearRegression(),
            "Ridge Regression": Ridge(alpha=1.0),
            "Decision Tree Regressor": DecisionTreeRegressor(max_depth=8, random_state=42),
            "Random Forest Regressor": RandomForestRegressor(n_estimators=120, max_depth=12, random_state=42, n_jobs=1),
        }
        if rows <= 50_000:
            models["Gradient Boosting Regressor"] = GradientBoostingRegressor(random_state=42)
        return models
    if task_type == "classification":
        models = {
            "Logistic Regression": LogisticRegression(max_iter=1200, class_weight="balanced"),
            "Decision Tree Classifier": DecisionTreeClassifier(max_depth=8, class_weight="balanced", random_state=42),
            "Random Forest Classifier": RandomForestClassifier(
                n_estimators=120, max_depth=12, class_weight="balanced", random_state=42, n_jobs=1
            ),
        }
        if rows <= 50_000:
            models["Gradient Boosting Classifier"] = GradientBoostingClassifier(random_state=42)
        if rows <= 5_000 and columns <= 20:
            models["KNN Classifier"] = KNeighborsClassifier(n_neighbors=max(3, min(7, int(math.sqrt(max(rows, 9))))))
        return models
    if task_type == "clustering":
        max_clusters = max(2, min(6, int(math.sqrt(max(rows, 4) / 2))))
        return {f"KMeans ({clusters} clusters)": KMeans(n_clusters=clusters, n_init=10, random_state=42) for clusters in range(2, max_clusters + 1)}
    return {}


def build_preprocessor(df: pd.DataFrame, feature_cols: list[str]) -> ColumnTransformer:
    profile = profile_dataset(df[feature_cols])
    datetime_cols = [col for col in feature_cols if col in profile["datetime_columns"]]
    boolean_cols = [col for col in feature_cols if pd.api.types.is_bool_dtype(df[col])]
    numeric_cols = [
        col for col in feature_cols
        if pd.api.types.is_numeric_dtype(df[col]) and col not in boolean_cols and col not in datetime_cols
    ]
    categorical_cols = [col for col in feature_cols if col not in set(numeric_cols + boolean_cols + datetime_cols)]

    transformers = []
    if numeric_cols:
        transformers.append(
            ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), numeric_cols)
        )
    if categorical_cols:
        transformers.append(
            (
                "categorical",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False, max_categories=50)),
                    ]
                ),
                categorical_cols,
            )
        )
    if boolean_cols:
        transformers.append(("boolean", BooleanFeatures(), boolean_cols))
    if datetime_cols:
        transformers.append(("datetime", DateTimeFeatures(), datetime_cols))
    return ColumnTransformer(transformers=transformers, remainder="drop", verbose_feature_names_out=False)


def validate_training_data(df: pd.DataFrame, target_col: str | None, feature_cols: list[str], task_type: str) -> list[str]:
    issues = []
    if not feature_cols:
        issues.append("Select at least one useful feature column.")
    missing_features = [col for col in feature_cols if col not in df.columns]
    if missing_features:
        issues.append("Some selected features are no longer available.")
    if task_type != "clustering":
        if not target_col or target_col not in df.columns:
            issues.append("Select a valid target column.")
        elif df[target_col].dropna().nunique() < 2:
            issues.append("The target needs at least two distinct non-missing values.")
    minimum_rows = 8 if task_type != "clustering" else 5
    if len(df) < minimum_rows:
        issues.append(f"At least {minimum_rows} rows are required for this task.")
    return issues


def _prepare_training_frame(df: pd.DataFrame, target_col: str | None, feature_cols: list[str]) -> pd.DataFrame:
    data = df[feature_cols + ([target_col] if target_col else [])].copy()
    data = data.replace([np.inf, -np.inf], np.nan)
    data = data.drop_duplicates()
    if target_col:
        data = data.dropna(subset=[target_col])
    for col in feature_cols:
        if col in data.columns and pd.api.types.is_object_dtype(data[col]):
            data[col] = data[col].where(data[col].notna(), np.nan)
    return data


def _mape(y_true, y_pred) -> float | None:
    y_true = np.asarray(y_true, dtype=float)
    valid = np.abs(y_true) > 1e-12
    if not valid.any():
        return None
    return float(np.mean(np.abs((y_true[valid] - np.asarray(y_pred)[valid]) / y_true[valid])) * 100)


def _safe_train_test_split(X, y, task_type: str, test_size: float):
    if len(X) < 2:
        raise ValueError("At least two usable rows are required after cleaning.")
    test_count = max(1, int(math.ceil(len(X) * test_size)))
    if len(X) - test_count < 1:
        test_count = len(X) - 1
    adjusted_test_size = test_count / len(X)
    stratify = None
    if task_type == "classification":
        counts = y.value_counts()
        if len(counts) > 1 and counts.min() >= 2 and test_count >= len(counts) and len(X) - test_count >= len(counts):
            stratify = y
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=adjusted_test_size, random_state=42, stratify=stratify
    )
    if task_type == "classification":
        unseen = set(y_test.dropna().unique()) - set(y_train.dropna().unique())
        if unseen:
            move_index = y_test[y_test.isin(unseen)].index
            X_train = pd.concat([X_train, X_test.loc[move_index]])
            y_train = pd.concat([y_train, y_test.loc[move_index]])
            X_test = X_test.drop(index=move_index)
            y_test = y_test.drop(index=move_index)
        if X_test.empty and len(X_train) > 1:
            candidate = y_train.value_counts()
            movable_labels = candidate[candidate > 1].index
            if len(movable_labels):
                label = movable_labels[0]
                idx = y_train[y_train == label].index[:1]
                X_test = X_train.loc[idx]
                y_test = y_train.loc[idx]
                X_train = X_train.drop(index=idx)
                y_train = y_train.drop(index=idx)
    return X_train, X_test, y_train, y_test


def _overfitting_warning(task_type: str, y_train, train_pred, y_test, test_pred) -> str | None:
    try:
        if task_type == "classification":
            train_score = accuracy_score(y_train, train_pred)
            test_score = accuracy_score(y_test, test_pred)
            label = "accuracy"
        else:
            train_score = r2_score(y_train, train_pred)
            test_score = r2_score(y_test, test_pred)
            label = "R2"
        if _is_finite_number(train_score) and _is_finite_number(test_score) and train_score - test_score >= 0.2:
            return f"Possible overfitting: train {label} is {train_score:.3f}, test {label} is {test_score:.3f}."
    except Exception:
        return None
    return None


def train_and_compare_models(
    df: pd.DataFrame,
    target_col: str | None,
    feature_cols: list[str],
    task_type: str,
    test_size: float = 0.2,
    use_cv: bool = True,
    allow_identifiers: bool = False,
    _second_pass: bool = False,
) -> dict:
    """Train suitable pipelines, compare metrics, and return the best fitted model."""
    feature_cols, removed_features = inspect_feature_leakage(df, target_col, feature_cols, task_type, allow_identifiers)
    if not feature_cols:
        raise ValueError("No safe features remain after identifier and leakage checks.")
    data = _prepare_training_frame(df, target_col, feature_cols)
    if len(data) < (5 if task_type == "clustering" else 8):
        raise ValueError("Not enough usable rows remain after cleaning missing targets, infinite values, and duplicates.")
    if len(data) > 50_000:
        data = data.sample(50_000, random_state=42)
    preprocessor = build_preprocessor(data, feature_cols)
    models = recommend_models(task_type, data, target_col, feature_cols)

    if task_type == "clustering":
        X = data[feature_cols]
        rows = []
        fitted = {}
        for name, estimator in models.items():
            pipeline = Pipeline([("preprocessor", preprocessor), ("model", estimator)])
            try:
                labels = pipeline.fit_predict(X)
                transformed = pipeline.named_steps["preprocessor"].transform(X)
                score = silhouette_score(transformed, labels) if len(set(labels)) > 1 and len(X) > len(set(labels)) else None
                rows.append({"Model": name, "Silhouette": _safe_metric(score), "Clusters": len(set(labels))})
                fitted[name] = (pipeline, labels)
            except Exception:
                continue
        if not rows:
            raise ValueError("No clustering model could be trained with the selected data.")
        comparison = pd.DataFrame(rows).sort_values("Silhouette", ascending=False).reset_index(drop=True)
        best_name = comparison.iloc[0]["Model"]
        pipeline, labels = fitted[best_name]
        predictions = pd.DataFrame({"Cluster": labels}, index=data.index)
        return {
            "task": task_type, "comparison": comparison, "best_name": best_name, "pipeline": pipeline,
            "predictions": predictions, "metrics": comparison.iloc[0].to_dict(),
            "train_size": len(data), "test_size": 0, "split_ratio": "Full dataset",
            "feature_cols": feature_cols, "target_col": None, "classes": None,
            "removed_features": removed_features, "warnings": [], "failed_models": [],
        }

    X, y = data[feature_cols], data[target_col]
    if y.nunique(dropna=True) < 2:
        raise ValueError("The target has fewer than two classes or values after cleaning.")
    X_train, X_test, y_train, y_test = _safe_train_test_split(X, y, task_type, test_size)
    rows, fitted, predictions_by_model, failed_models, warnings = [], {}, {}, [], []
    cv_folds = 5 if len(X_train) >= 100 else 3

    for name, estimator in models.items():
        pipeline = Pipeline([("preprocessor", preprocessor), ("model", estimator)])
        try:
            pipeline.fit(X_train, y_train)
            predicted = pipeline.predict(X_test)
            train_predicted = pipeline.predict(X_train)
            row = {"Model": name}
            if task_type == "regression":
                mae = mean_absolute_error(y_test, predicted)
                rmse = mean_squared_error(y_test, predicted) ** 0.5
                r2 = r2_score(y_test, predicted) if len(y_test) >= 2 else None
                row.update(
                    {
                        "MAE": _safe_metric(mae),
                        "RMSE": _safe_metric(rmse),
                        "R2": _safe_metric(r2),
                        "MAPE %": _mape(y_test, predicted),
                    }
                )
                scoring = "r2"
            else:
                average = "binary" if y.nunique() == 2 else "weighted"
                positive_label = sorted(y.dropna().unique(), key=str)[-1] if average == "binary" else None
                metric_args = {"average": average, "zero_division": 0}
                if positive_label is not None:
                    metric_args["pos_label"] = positive_label
                row.update(
                    {
                        "Accuracy": _safe_metric(accuracy_score(y_test, predicted)),
                        "Precision": _safe_metric(precision_score(y_test, predicted, **metric_args)),
                        "Recall": _safe_metric(recall_score(y_test, predicted, **metric_args)),
                        "F1": _safe_metric(f1_score(y_test, predicted, **metric_args)),
                        "ROC AUC": None,
                    }
                )
                if y.nunique() == 2 and hasattr(pipeline, "predict_proba") and y_test.nunique() == 2:
                    probabilities = pipeline.predict_proba(X_test)[:, 1]
                    binary_truth = (y_test == pipeline.classes_[1]).astype(int)
                    row["ROC AUC"] = _safe_metric(roc_auc_score(binary_truth, probabilities))
                scoring = "f1_weighted"
            if use_cv and len(X_train) >= cv_folds * 2:
                try:
                    scores = cross_val_score(pipeline, X_train, y_train, cv=cv_folds, scoring=scoring, n_jobs=1)
                    row["CV Mean"] = _safe_metric(scores.mean())
                    row["CV Std"] = _safe_metric(scores.std())
                except Exception:
                    row["CV Mean"], row["CV Std"] = None, None
            else:
                row["CV Mean"], row["CV Std"] = None, None
            overfit = _overfitting_warning(task_type, y_train, train_predicted, y_test, predicted)
            if overfit:
                row["Warning"] = overfit
                warnings.append(f"{name}: {overfit}")
            rows.append(row)
            fitted[name] = pipeline
            predictions_by_model[name] = predicted
        except Exception as exc:
            failed_models.append({"Model": name, "Reason": str(exc)})
            continue

    if not rows:
        raise ValueError("No recommended model could be trained with the selected data.")
    comparison = _clean_metric_frame(pd.DataFrame(rows))
    if task_type == "regression":
        comparison = comparison.sort_values(["R2", "RMSE"], ascending=[False, True])
    else:
        comparison["_rank"] = comparison["ROC AUC"].fillna(comparison["F1"])
        comparison = comparison.sort_values(["_rank", "F1"], ascending=False).drop(columns="_rank")
        if "ROC AUC" in comparison.columns and comparison["ROC AUC"].isna().all():
            comparison = comparison.drop(columns="ROC AUC")
    comparison = comparison.reset_index(drop=True)
    best_name = comparison.iloc[0]["Model"]
    best_pipeline = fitted[best_name]
    best_predictions = predictions_by_model[best_name]
    predictions = pd.DataFrame({"Actual": y_test, "Predicted": best_predictions}, index=y_test.index)
    if task_type == "regression":
        predictions["Residual"] = predictions["Actual"] - predictions["Predicted"]
    metrics = comparison.iloc[0].to_dict()
    suspicious = (
        task_type == "regression" and metrics.get("R2") is not None and metrics["R2"] >= 0.995
    ) or (
        task_type == "classification" and metrics.get("Accuracy") is not None and metrics["Accuracy"] >= 0.995
    )
    if suspicious:
        second_pass_features, second_pass_removed = inspect_feature_leakage(data, target_col, feature_cols, task_type, allow_identifiers)
        new_removed = [item for item in second_pass_removed if item["Feature"] not in {row["Feature"] for row in removed_features}]
        if new_removed and not _second_pass:
            retrained = train_and_compare_models(
                df,
                target_col,
                second_pass_features,
                task_type,
                test_size=test_size,
                use_cv=use_cv,
                allow_identifiers=allow_identifiers,
                _second_pass=True,
            )
            retrained["removed_features"] = removed_features + [
                item for item in retrained.get("removed_features", []) if item["Feature"] not in {row["Feature"] for row in removed_features}
            ]
            retrained.setdefault("warnings", []).append(
                "Suspiciously high test performance triggered a second leakage scan; newly flagged features were removed and the models were retrained."
            )
            return retrained
        if new_removed:
            removed_features.extend(new_removed)
            warnings.append("Suspiciously high test performance triggered a second leakage scan and newly flagged features were removed.")
        else:
            warnings.append("Test performance is above 99.5%; a second leakage scan found no additional leaking features.")
    result = {
        "task": task_type, "comparison": comparison, "best_name": best_name, "pipeline": best_pipeline,
        "predictions": predictions, "metrics": metrics, "train_size": len(X_train), "test_size": len(X_test),
        "split_ratio": f"{int((1-test_size)*100)}/{int(test_size*100)}", "feature_cols": feature_cols,
        "target_col": target_col, "classes": list(best_pipeline.classes_) if task_type == "classification" else None,
        "classification_type": classification_subtype(data, target_col) if task_type == "classification" else None,
        "removed_features": removed_features, "failed_models": failed_models, "warnings": list(dict.fromkeys(warnings)),
    }
    if task_type == "classification":
        labels = list(best_pipeline.classes_)
        result["confusion_matrix"] = confusion_matrix(y_test, best_predictions, labels=labels)
        result["classification_report"] = _clean_metric_frame(pd.DataFrame(
            classification_report(y_test, best_predictions, output_dict=True, zero_division=0)
        ).transpose())
    return result


def get_feature_importance(model_bundle: dict, limit: int = 10) -> pd.DataFrame:
    pipeline = model_bundle["pipeline"]
    model = pipeline.named_steps["model"]
    try:
        names = pipeline.named_steps["preprocessor"].get_feature_names_out()
    except Exception:
        return pd.DataFrame()
    if hasattr(model, "feature_importances_"):
        importance = np.asarray(model.feature_importances_)
    elif hasattr(model, "coef_"):
        coefficients = np.asarray(model.coef_)
        importance = np.mean(np.abs(coefficients), axis=0) if coefficients.ndim > 1 else np.abs(coefficients)
    else:
        return pd.DataFrame()
    if len(names) != len(importance):
        return pd.DataFrame()
    return (
        pd.DataFrame({"Feature": names, "Importance": importance})
        .sort_values("Importance", ascending=False)
        .head(limit)
        .reset_index(drop=True)
    )


def generate_prediction_inputs(df: pd.DataFrame, feature_cols: list[str]) -> list[dict]:
    """Describe widgets needed for a dynamic prediction form."""
    profile = profile_dataset(df[feature_cols])
    specs = []
    for col in feature_cols:
        series = df[col]
        if col in profile["datetime_columns"]:
            values = pd.to_datetime(series, errors="coerce").dropna()
            specs.append({"column": col, "kind": "date", "default": values.median().date() if not values.empty else pd.Timestamp.today().date()})
        elif pd.api.types.is_bool_dtype(series):
            specs.append({"column": col, "kind": "boolean", "default": bool(series.mode().iloc[0]) if not series.mode().empty else False})
        elif pd.api.types.is_numeric_dtype(series):
            values = pd.to_numeric(series, errors="coerce").dropna()
            specs.append(
                {
                    "column": col, "kind": "numeric", "default": float(values.median()) if not values.empty else 0.0,
                    "min": float(values.min()) if not values.empty else None, "max": float(values.max()) if not values.empty else None,
                }
            )
        else:
            options = series.dropna().astype(str).value_counts().head(100).index.tolist() or ["Unknown"]
            specs.append({"column": col, "kind": "categorical", "default": options[0], "options": options})
    return specs


def create_model_report(model_bundle: dict) -> pd.DataFrame:
    report = model_bundle["comparison"].copy()
    report.insert(0, "Selected Best", report["Model"].eq(model_bundle["best_name"]))
    report["Task"] = model_bundle["task"].title()
    report["Train Rows"] = model_bundle["train_size"]
    report["Test Rows"] = model_bundle["test_size"]
    return report
