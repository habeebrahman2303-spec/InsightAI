"""
utils/helpers.py
Shared helper functions used across modules.
"""

import re

import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px


# ── Plotly light orange theme ─────────────────────────────────────────────────
CHART_THEME = dict(
    paper_bgcolor="#ffffff",
    plot_bgcolor="#ffffff",
    font=dict(family="DM Sans, sans-serif", color="#111111", size=12),
    xaxis=dict(gridcolor="rgba(226,232,240,0.8)", linecolor="rgba(203,213,225,0.9)", zerolinecolor="rgba(203,213,225,0.9)"),
    yaxis=dict(gridcolor="rgba(226,232,240,0.8)", linecolor="rgba(203,213,225,0.9)", zerolinecolor="rgba(203,213,225,0.9)"),
    colorway=["#f97316", "#fb923c", "#fbbf24", "#f59e0b", "#ea580c", "#facc15", "#fb7185"],
    hoverlabel=dict(
        bgcolor="#ffffff",
        bordercolor="#f97316",
        font_color="#111111",
    ),
    legend=dict(bgcolor="#ffffff", bordercolor="#e5e7eb"),
)


def apply_chart_theme(fig: go.Figure, height: int = 380, title: str = None) -> go.Figure:
    """Apply unified light theme to any Plotly figure."""
    updates = dict(**CHART_THEME, height=height, margin=dict(l=10, r=10, t=40 if title else 20, b=10))
    if title:
        updates["title"] = dict(text=title, font=dict(family="Syne, sans-serif", size=15, color="#111111"), x=0.02)
    fig.update_layout(**updates)
    return fig


def section_header(icon: str, title: str, subtitle: str = ""):
    st.markdown(f"""
    <div class="section-heading">
        <h3>{icon} {title}</h3>
        {f'<p>{subtitle}</p>' if subtitle else ''}
    </div>
    """, unsafe_allow_html=True)


def page_header(icon: str, title: str, subtitle: str = ""):
    st.markdown(f"""
    <div class="page-heading">
        <h2>{icon} {title}</h2>
        {f'<p>{subtitle}</p>' if subtitle else ''}
    </div>
    """, unsafe_allow_html=True)


def kpi_card(icon: str, label: str, value: str, delta: str = "", delta_positive: bool = True):
    delta_cls = "" if delta_positive else "neg"
    delta_html = f'<div class="kpi-delta {delta_cls}">{delta}</div>' if delta else ""
    return f"""
    <div class="kpi-card fade-in">
        <div class="kpi-icon">{icon}</div>
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        {delta_html}
    </div>
    """


def insight_card(title: str, body: str, variant: str = ""):
    return f"""
    <div class="insight-card {variant} fade-in">
        <div class="insight-title">{title}</div>
        <div class="insight-body">{body}</div>
    </div>
    """


def no_data_warning():
    st.markdown("""
    <div class="glass-card" style="text-align:center;padding:3rem;">
        <div style="font-size:3rem;margin-bottom:1rem;">📂</div>
        <div style="font-family:'Syne',sans-serif;font-size:1.2rem;font-weight:700;margin-bottom:.5rem;">No Dataset Loaded</div>
        <div style="color:var(--text-secondary);font-size:.88rem;">
            Please upload a retail dataset from the <strong>Data Upload</strong> page first.
        </div>
    </div>
    """, unsafe_allow_html=True)


def _sample_series(series: pd.Series, limit: int = 1000) -> pd.Series:
    values = series.dropna()
    if len(values) > limit:
        values = values.sample(limit, random_state=7)
    return values


def normalize_column_name(name: str) -> str:
    """Return a stable, token-friendly representation of a column name."""
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


def _normalized_name(name: str) -> str:
    """Backward-compatible internal alias."""
    return normalize_column_name(name)


def _match_name(name: str, patterns: tuple[str, ...]) -> bool:
    normalized = normalize_column_name(name)
    tokens = normalized.split("_")
    padded = f"_{normalized}_"
    for pattern in patterns:
        normalized_pattern = normalize_column_name(pattern)
        if not normalized_pattern:
            continue
        if "_" in normalized_pattern and f"_{normalized_pattern}_" in padded:
            return True
        if normalized_pattern in tokens:
            return True
        if normalized.endswith(f"_{normalized_pattern}"):
            return True
    return False


def _parse_ratio(series: pd.Series, parser) -> float:
    sample = _sample_series(series)
    if sample.empty:
        return 0.0
    try:
        parsed = parser(sample)
        return float(pd.Series(parsed).notna().mean())
    except Exception:
        return 0.0


def _regex_ratio(series: pd.Series, pattern: str) -> float:
    sample = _sample_series(series).astype(str).str.strip()
    if sample.empty:
        return 0.0
    return float(sample.str.match(pattern, na=False).mean())


def _safe_datetime_ratio(series: pd.Series) -> float:
    sample = _sample_series(series)
    if sample.empty:
        return 0.0
    try:
        parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
    except (TypeError, ValueError):
        parsed = pd.to_datetime(sample, errors="coerce")
    return float(parsed.notna().mean())


def _numeric_text_ratio(series: pd.Series) -> float:
    sample = _sample_series(series).astype(str).str.strip()
    if sample.empty:
        return 0.0
    cleaned = sample.str.replace(r"[$₹€£,%\s]", "", regex=True).str.replace(",", "", regex=False)
    converted = pd.to_numeric(cleaned, errors="coerce")
    return float(converted.notna().mean())


IDENTIFIER_PATTERNS = (
    "id", "uuid", "guid", "key", "serial", "invoice", "transaction",
    "account", "reference", "ref", "order no", "customer no", "product code",
    "invoice no", "row number", "row no", "record number", "record no",
    "phone", "mobile", "passport", "license", "token", "sku",
)
GEO_CODE_PATTERNS = ("postal", "postal code", "zip", "zip code", "postcode", "pincode", "area code")
TECHNICAL_INDEX_PATTERNS = ("index", "row", "row number", "record number", "unnamed")
MEASURE_PATTERNS = (
    "amount", "price", "cost", "revenue", "sales", "income", "profit", "loss",
    "quantity", "qty", "units", "total", "value", "balance", "budget", "salary",
    "score", "rate", "ratio", "percent", "percentage", "duration", "age",
    "distance", "weight", "height", "temperature", "measure", "metric",
)
DATE_PATTERNS = (
    "date", "time", "datetime", "timestamp", "order date", "invoice date",
    "transaction date", "created", "updated",
)


def is_geo_code_column(name: str, series: pd.Series | None = None) -> bool:
    """Identify postal and geographic codes independently of their dtype."""
    return _match_name(name, GEO_CODE_PATTERNS)


def is_sequential_column(series: pd.Series) -> bool:
    """Return True for integer-like row counters in either direction."""
    values = pd.to_numeric(series.dropna(), errors="coerce").dropna()
    if len(values) < 5 or values.nunique() != len(values):
        return False
    ordered = values.to_numpy()
    differences = pd.Series(ordered).diff().dropna()
    return bool(not differences.empty and differences.abs().eq(1).all())


def is_identifier_column(name: str, series: pd.Series) -> bool:
    """Detect IDs using names, uniqueness, value shape, and sequential values."""
    values = series.dropna()
    non_null = len(values)
    if non_null == 0 or is_geo_code_column(name, series):
        return False
    if pd.api.types.is_datetime64_any_dtype(series):
        return False
    if _match_name(name, DATE_PATTERNS) and _safe_datetime_ratio(series) >= 0.75:
        return False

    unique_count = int(values.nunique())
    unique_ratio = unique_count / non_null
    name_hint = _match_name(name, IDENTIFIER_PATTERNS)
    technical_hint = _match_name(name, TECHNICAL_INDEX_PATTERNS)
    measure_hint = _match_name(name, MEASURE_PATTERNS)
    text = _sample_series(series).astype(str).str.strip()
    mixed_id_ratio = float(
        (text.str.contains(r"[A-Za-z]", regex=True) & text.str.contains(r"\d", regex=True)).mean()
    ) if not text.empty else 0.0

    if technical_hint and (unique_ratio >= 0.5 or is_sequential_column(series)):
        return True
    if name_hint and unique_ratio >= 0.2:
        return True
    if is_sequential_column(series) and not measure_hint:
        return True
    if mixed_id_ratio >= 0.7 and unique_ratio >= 0.8:
        return True
    if unique_ratio >= 0.98 and non_null >= 20 and not measure_hint:
        return True
    return False


def _is_datetime_candidate(name: str, series: pd.Series) -> bool:
    """Avoid treating arbitrary labels or numeric-looking strings as dates."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return True
    if pd.api.types.is_numeric_dtype(series) or not _match_name(name, DATE_PATTERNS):
        return False
    return _safe_datetime_ratio(series) >= 0.75


@st.cache_data(show_spinner=False)
def profile_dataset(df: pd.DataFrame) -> dict:
    """Infer dataset structure from values and names without assuming a domain."""
    row_count = int(len(df))
    profile = {
        "rows": row_count,
        "columns": int(df.shape[1]),
        "memory_usage": int(df.memory_usage(deep=True).sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_values": int(df.isna().sum().sum()),
        "column_names": df.columns.tolist(),
        "data_types": {col: str(df[col].dtype) for col in df.columns},
        "numeric_columns": [],
        "categorical_columns": [],
        "boolean_columns": [],
        "datetime_columns": [],
        "text_columns": [],
        "high_cardinality_columns": [],
        "constant_columns": [],
        "identifier_columns": [],
        "geo_code_columns": [],
        "categorical_numeric_columns": [],
        "target_candidates": [],
        "feature_candidates": [],
        "geographical_columns": [],
        "currency_columns": [],
        "percentage_columns": [],
        "email_columns": [],
        "phone_columns": [],
        "url_columns": [],
        "id_columns": [],
        "zipcode_columns": [],
        "latitude_columns": [],
        "longitude_columns": [],
        "timestamp_columns": [],
        "binary_columns": [],
        "ordinal_columns": [],
        "meaningful_numeric_columns": [],
        "meaningful_categorical_columns": [],
        "mixed_type_columns": [],
        "quality_issues": [],
    }

    email_pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    phone_pattern = r"^\+?[\d\s().-]{7,}$"
    url_pattern = r"^(https?://|www\.)\S+$"
    zip_pattern = r"^[A-Za-z0-9][A-Za-z0-9\s-]{2,12}$"

    geo_patterns = ("city", "state", "country", "region", "location", "address", "province", "district")
    currency_patterns = ("amount", "price", "cost", "revenue", "sales", "income", "spend", "budget", "salary", "payment", "fee")
    percent_patterns = ("percent", "percentage", "rate", "ratio", "margin")
    ordinal_patterns = ("rank", "level", "grade", "rating", "score", "stage", "priority")

    for col in df.columns:
        series = df[col]
        non_null = int(series.notna().sum())
        missing_ratio = 1 - (non_null / row_count) if row_count else 0
        unique_count = int(series.nunique(dropna=True))
        unique_ratio = unique_count / non_null if non_null else 0
        name = _normalized_name(col)
        sample_text = _sample_series(series).astype(str).str.strip()
        avg_len = float(sample_text.str.len().mean()) if not sample_text.empty else 0.0
        avg_words = float(sample_text.str.split().str.len().mean()) if not sample_text.empty else 0.0

        is_numeric = pd.api.types.is_numeric_dtype(series)
        is_bool = pd.api.types.is_bool_dtype(series)
        is_datetime = pd.api.types.is_datetime64_any_dtype(series)
        is_object_like = pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series) or pd.api.types.is_categorical_dtype(series)

        if unique_count <= 1:
            profile["constant_columns"].append(col)

        if is_bool:
            profile["boolean_columns"].append(col)
            profile["binary_columns"].append(col)

        if is_datetime:
            profile["datetime_columns"].append(col)
            profile["timestamp_columns"].append(col)
        elif is_object_like and _is_datetime_candidate(col, series):
            profile["datetime_columns"].append(col)
            profile["timestamp_columns"].append(col)

        if is_numeric and not is_bool:
            profile["numeric_columns"].append(col)
        elif is_object_like and _numeric_text_ratio(series) >= 0.85 and not col in profile["datetime_columns"]:
            profile["numeric_columns"].append(col)
            profile["mixed_type_columns"].append(col)

        if is_object_like or is_bool:
            profile["categorical_columns"].append(col)

        lowered_values = set(sample_text.str.lower().head(200).tolist())
        if lowered_values and lowered_values <= {"yes", "no", "true", "false", "y", "n", "0", "1"}:
            profile["boolean_columns"].append(col)
            profile["binary_columns"].append(col)

        if is_object_like:
            if _regex_ratio(series, email_pattern) >= 0.75:
                profile["email_columns"].append(col)
            if _regex_ratio(series, phone_pattern) >= 0.75 and _match_name(col, ("phone", "mobile", "contact", "tel")):
                profile["phone_columns"].append(col)
            if _regex_ratio(series, url_pattern) >= 0.75:
                profile["url_columns"].append(col)
            if _regex_ratio(series, zip_pattern) >= 0.85 and _match_name(col, ("zip", "postal", "postcode", "pin")):
                profile["zipcode_columns"].append(col)
            if avg_len > 35 or avg_words > 5:
                profile["text_columns"].append(col)

        if _match_name(col, geo_patterns):
            profile["geographical_columns"].append(col)
        if _match_name(col, currency_patterns) or (is_object_like and sample_text.str.contains(r"[$₹€£]", regex=True).mean() > 0.4 if not sample_text.empty else False):
            profile["currency_columns"].append(col)
        if _match_name(col, percent_patterns) or (is_object_like and sample_text.str.contains("%", regex=False).mean() > 0.4 if not sample_text.empty else False):
            profile["percentage_columns"].append(col)
        if _match_name(col, ordinal_patterns):
            profile["ordinal_columns"].append(col)
        if _match_name(col, ("lat", "latitude")) and is_numeric:
            profile["latitude_columns"].append(col)
        if _match_name(col, ("lon", "lng", "longitude")) and is_numeric:
            profile["longitude_columns"].append(col)

        if is_geo_code_column(col, series):
            profile["geo_code_columns"].append(col)
            profile["zipcode_columns"].append(col)

        if is_identifier_column(col, series):
            profile["identifier_columns"].append(col)
            profile["id_columns"].append(col)

        low_cardinality_limit = max(10, min(20, int(row_count * 0.05)))
        is_low_cardinality_numeric = unique_count <= 2 or (
            row_count >= 20 and unique_count <= low_cardinality_limit and unique_ratio <= 0.2
        )
        if is_numeric and not is_bool and is_low_cardinality_numeric:
            profile["categorical_numeric_columns"].append(col)

        # Continuous measures are naturally unique; cardinality warnings are
        # useful for dimensions, free text, and identifier-like fields.
        if (
            not is_numeric
            and col not in profile["datetime_columns"]
            and non_null >= 10
            and (unique_count > 50 or unique_ratio > 0.2)
        ):
            profile["high_cardinality_columns"].append(col)

        if missing_ratio > 0.4:
            profile["quality_issues"].append(f"{col}: high missing values ({missing_ratio:.0%})")
        if col in profile["constant_columns"]:
            profile["quality_issues"].append(f"{col}: constant column")

    excluded = set(
        profile["identifier_columns"]
        + profile["geo_code_columns"]
        + profile["categorical_numeric_columns"]
        + profile["constant_columns"]
        + profile["datetime_columns"]
        + profile["email_columns"]
        + profile["phone_columns"]
        + profile["url_columns"]
        + profile["zipcode_columns"]
        + profile["latitude_columns"]
        + profile["longitude_columns"]
    )
    measure_excluded = excluded - set(profile["categorical_numeric_columns"])
    profile["meaningful_numeric_columns"] = [
        col
        for col in profile["numeric_columns"]
        if col not in measure_excluded
        and (
            col not in profile["categorical_numeric_columns"]
            or _match_name(col, MEASURE_PATTERNS)
        )
        and pd.to_numeric(df[col], errors="coerce").nunique(dropna=True) > 1
    ]
    categorical_excluded = set(
        profile["identifier_columns"]
        + profile["constant_columns"]
        + profile["datetime_columns"]
        + profile["text_columns"]
        + profile["email_columns"]
        + profile["phone_columns"]
        + profile["url_columns"]
    )
    profile["meaningful_categorical_columns"] = [
        col
        for col in profile["categorical_columns"] + profile["categorical_numeric_columns"] + profile["geo_code_columns"]
        if col not in categorical_excluded
        and df[col].nunique(dropna=True) <= max(25, min(100, row_count * 0.5))
    ]
    profile["target_candidates"] = profile["meaningful_numeric_columns"][:]
    profile["target_candidates"].extend([col for col in profile["binary_columns"] if col not in excluded])
    profile["feature_candidates"] = [
        col
        for col in df.columns
        if col not in excluded and col not in profile["constant_columns"] and col not in profile["text_columns"]
    ]
    for key, value in profile.items():
        if isinstance(value, list):
            profile[key] = list(dict.fromkeys(value))
    return profile


def detect_identifier_columns(df: pd.DataFrame) -> list[str]:
    return profile_dataset(df)["identifier_columns"]


def detect_datetime_columns(df: pd.DataFrame) -> list[str]:
    return profile_dataset(df)["datetime_columns"]


def infer_semantic_column_types(df: pd.DataFrame) -> dict:
    """Public semantic inference API used by AutoEDA and downstream pages."""
    return profile_dataset(df)


def get_meaningful_numeric_columns(df: pd.DataFrame) -> list[str]:
    return profile_dataset(df)["meaningful_numeric_columns"]


def get_categorical_dimensions(df: pd.DataFrame) -> list[str]:
    return profile_dataset(df)["meaningful_categorical_columns"]


def get_high_cardinality_columns(df: pd.DataFrame) -> list[str]:
    return profile_dataset(df)["high_cardinality_columns"]


def _first_existing(candidates: list[str], columns: list[str]) -> str | None:
    return next((col for col in candidates if col in columns), None)


def select_default_numeric(df: pd.DataFrame, profile: dict | None = None) -> str | None:
    profile = profile or profile_dataset(df)
    candidates = profile["meaningful_numeric_columns"]
    if not candidates:
        return None
    ranked = sorted(
        candidates,
        key=lambda col: (
            _match_name(col, MEASURE_PATTERNS),
            float(pd.to_numeric(df[col], errors="coerce").var() or 0),
        ),
        reverse=True,
    )
    return _first_existing(ranked, df.columns.tolist())


def select_default_category(df: pd.DataFrame, profile: dict | None = None) -> str | None:
    profile = profile or profile_dataset(df)
    candidates = profile["meaningful_categorical_columns"]
    ranked = sorted(candidates, key=lambda col: (df[col].nunique(dropna=True) < 2, df[col].nunique(dropna=True)))
    return _first_existing(ranked, df.columns.tolist())


def select_default_datetime(df: pd.DataFrame, profile: dict | None = None) -> str | None:
    profile = profile or profile_dataset(df)
    return _first_existing(profile["datetime_columns"], df.columns.tolist())


def select_numeric_pair(df: pd.DataFrame, profile: dict | None = None) -> tuple[str | None, str | None]:
    profile = profile or profile_dataset(df)
    candidates = profile["meaningful_numeric_columns"]
    first = candidates[0] if candidates else None
    second = candidates[1] if len(candidates) > 1 else None
    return first, second


def recommend_target(df: pd.DataFrame, profile: dict | None = None) -> str | None:
    profile = profile or profile_dataset(df)
    target_name_patterns = ("target", "label", "outcome", "result", "score", "amount", "value", "price", "revenue", "sales", "cost")
    candidates = profile["target_candidates"] or profile["meaningful_numeric_columns"]
    for col in candidates:
        if _match_name(col, target_name_patterns):
            return col
    return candidates[0] if candidates else None


def recommend_features(df: pd.DataFrame, target: str | None = None, profile: dict | None = None) -> list[str]:
    profile = profile or profile_dataset(df)
    excluded = set(
        profile["identifier_columns"]
        + profile["geo_code_columns"]
        + profile["constant_columns"]
        + profile["text_columns"]
        + profile["high_cardinality_columns"]
    )
    if target:
        excluded.add(target)
    return [col for col in profile["feature_candidates"] if col not in excluded]


def get_default_numeric_measure(df: pd.DataFrame) -> str | None:
    return select_default_numeric(df)


def get_default_second_numeric_measure(df: pd.DataFrame) -> str | None:
    return select_numeric_pair(df)[1]


def get_default_categorical_dimension(df: pd.DataFrame) -> str | None:
    return select_default_category(df)


def get_default_datetime_column(df: pd.DataFrame) -> str | None:
    return select_default_datetime(df)


def get_default_model_target(df: pd.DataFrame) -> str | None:
    return recommend_target(df)


def get_default_model_features(df: pd.DataFrame, target: str | None = None) -> list[str]:
    return recommend_features(df, target)


def choose_default_columns_for_eda(df: pd.DataFrame) -> dict:
    profile = profile_dataset(df)
    first, second = select_numeric_pair(df, profile)
    return {
        "numeric": first,
        "second_numeric": second,
        "categorical": select_default_category(df, profile),
        "datetime": select_default_datetime(df, profile),
    }


def choose_model_defaults(df: pd.DataFrame) -> dict:
    profile = profile_dataset(df)
    target = recommend_target(df, profile)
    return {"target": target, "features": recommend_features(df, target, profile)}


MONETARY_PATTERNS = (
    "revenue", "sales", "amount", "price", "value", "income", "spend",
    "payment", "charge", "fee", "salary", "budget", "balance", "turnover",
)
PROFIT_PATTERNS = ("profit", "margin", "net income", "earnings", "gain")
QUANTITY_PATTERNS = ("quantity", "qty", "units", "volume", "count")
ORDER_PATTERNS = (
    "order", "invoice", "bill", "transaction", "receipt", "booking",
    "ticket", "purchase", "case id", "claim id", "sale id",
)
ENTITY_PATTERNS = (
    "customer", "client", "user", "patient", "employee", "student",
    "member", "account holder", "subscriber", "vendor", "supplier",
)
PRODUCT_PATTERNS = (
    "product", "item", "service", "sku", "material", "asset",
    "description", "offering",
)
LOCATION_PATTERNS = (
    "region", "country", "state", "city", "location", "province",
    "district", "territory", "branch", "market",
)
CATEGORY_PATTERNS = (
    "category", "department", "segment", "type", "class", "group",
    "division", "status", "channel", "mode",
)
STRONG_DIMENSION_PATTERNS = (
    "category", "product category", "service category", "department",
    "product type", "item type", "service type", "class", "group",
    "family", "industry", "sector", "vertical", "division",
)
MEDIUM_DIMENSION_PATTERNS = (
    "segment", "type", "status", "mode", "channel", "source",
    "plan", "tier", "level",
)


def normalize_col_name(col: str) -> str:
    """Public AutoBI alias for normalized column names."""
    return normalize_column_name(col)


def _semantic_name_score(name: str, patterns: tuple[str, ...]) -> float:
    normalized = normalize_column_name(name)
    compact = normalized.replace("_", "")
    score = 0.0
    for pattern in patterns:
        pattern_name = normalize_column_name(pattern)
        pattern_compact = pattern_name.replace("_", "")
        if normalized == pattern_name or compact == pattern_compact:
            score = max(score, 5.0)
        elif _match_name(name, (pattern,)):
            score = max(score, 4.0)
        elif len(pattern_compact) >= 4 and (
            compact.startswith(pattern_compact) or compact.endswith(pattern_compact)
        ):
            score = max(score, 3.0)
    return score


def is_monetary_column(col: str, series: pd.Series) -> bool:
    if not pd.api.types.is_numeric_dtype(series) and _numeric_text_ratio(series) < 0.8:
        return False
    return _semantic_name_score(col, MONETARY_PATTERNS) >= 3


def is_profit_column(col: str, series: pd.Series) -> bool:
    return _semantic_name_score(col, PROFIT_PATTERNS) >= 3 and (
        pd.api.types.is_numeric_dtype(series) or _numeric_text_ratio(series) >= 0.8
    )


def is_quantity_column(col: str, series: pd.Series) -> bool:
    return _semantic_name_score(col, QUANTITY_PATTERNS) >= 3 and (
        pd.api.types.is_numeric_dtype(series) or _numeric_text_ratio(series) >= 0.8
    )


def is_order_column(col: str, series: pd.Series) -> bool:
    values = series.dropna()
    if values.empty or _semantic_name_score(col, ORDER_PATTERNS) < 3:
        return False
    if pd.api.types.is_datetime64_any_dtype(series):
        return False
    if _match_name(col, DATE_PATTERNS) and _safe_datetime_ratio(series) >= 0.75:
        return False
    return values.nunique() >= min(3, len(values))


def is_customer_entity_column(col: str, series: pd.Series) -> bool:
    values = series.dropna()
    if values.empty or _semantic_name_score(col, ENTITY_PATTERNS) < 3:
        return False
    unique_count = int(values.nunique())
    unique_ratio = unique_count / len(values)
    return unique_count >= 3 and (unique_ratio >= 0.05 or unique_count >= 10)


def is_product_column(col: str, series: pd.Series) -> bool:
    values = series.dropna()
    return bool(
        not values.empty
        and values.nunique() >= 2
        and _semantic_name_score(col, PRODUCT_PATTERNS) >= 3
    )


def is_location_column(col: str, series: pd.Series) -> bool:
    values = series.dropna()
    if values.empty or is_geo_code_column(col, series):
        return False
    unique_count = int(values.nunique())
    return _semantic_name_score(col, LOCATION_PATTERNS) >= 3 and 2 <= unique_count <= max(100, len(values) * 0.5)


def is_meaningful_numeric_measure(col: str, series: pd.Series) -> bool:
    frame = pd.DataFrame({col: series})
    return col in profile_dataset(frame)["meaningful_numeric_columns"]


def semantic_score_column(col: str, series: pd.Series) -> dict[str, float]:
    """Score one column for reusable BI roles."""
    values = series.dropna()
    unique_count = int(values.nunique()) if not values.empty else 0
    unique_ratio = unique_count / len(values) if len(values) else 0.0
    numeric = pd.api.types.is_numeric_dtype(series) or _numeric_text_ratio(series) >= 0.8
    return {
        "measure": (2.0 if numeric else 0.0) + _semantic_name_score(col, MEASURE_PATTERNS),
        "monetary": _semantic_name_score(col, MONETARY_PATTERNS) if is_monetary_column(col, series) else 0.0,
        "profit": _semantic_name_score(col, PROFIT_PATTERNS) if is_profit_column(col, series) else 0.0,
        "quantity": _semantic_name_score(col, QUANTITY_PATTERNS) if is_quantity_column(col, series) else 0.0,
        "order": _semantic_name_score(col, ORDER_PATTERNS) + unique_ratio if is_order_column(col, series) else 0.0,
        "customer": _semantic_name_score(col, ENTITY_PATTERNS) + unique_ratio if is_customer_entity_column(col, series) else 0.0,
        "product": _semantic_name_score(col, PRODUCT_PATTERNS) if is_product_column(col, series) else 0.0,
        "location": _semantic_name_score(col, LOCATION_PATTERNS) if is_location_column(col, series) else 0.0,
        "category": _semantic_name_score(col, CATEGORY_PATTERNS) + (1.0 if 2 <= unique_count <= 25 else 0.0),
        "date": _semantic_name_score(col, DATE_PATTERNS) + (_safe_datetime_ratio(series) if not numeric else 0.0),
    }


def _best_scored_column(df: pd.DataFrame, candidates: list[str], role: str) -> str | None:
    if not candidates:
        return None
    ranked = sorted(
        candidates,
        key=lambda col: (semantic_score_column(col, df[col])[role], -df[col].nunique(dropna=True)),
        reverse=True,
    )
    return ranked[0]


def get_primary_measure(df: pd.DataFrame) -> str | None:
    profile = profile_dataset(df)
    candidates = profile["meaningful_numeric_columns"]
    if not candidates:
        return None
    def primary_priority(col: str) -> float:
        priorities = (
            (("revenue", "sales", "turnover"), 6.0),
            (("amount", "value", "payment", "charge"), 5.0),
            (("price", "income", "cost", "salary", "spend"), 4.0),
            (("balance", "budget"), 3.0),
        )
        return next(
            (score for patterns, score in priorities if _semantic_name_score(col, patterns) >= 3),
            0.0,
        )

    return max(
        candidates,
        key=lambda col: (
            primary_priority(col),
            semantic_score_column(col, df[col])["measure"],
            float(pd.to_numeric(df[col], errors="coerce").var() or 0),
        ),
    )


def get_secondary_measure(df: pd.DataFrame) -> str | None:
    primary = get_primary_measure(df)
    candidates = [col for col in profile_dataset(df)["meaningful_numeric_columns"] if col != primary]
    if not candidates:
        return None
    return max(
        candidates,
        key=lambda col: (
            semantic_score_column(col, df[col])["profit"],
            semantic_score_column(col, df[col])["quantity"],
            semantic_score_column(col, df[col])["measure"],
        ),
    )


def get_best_date_column(df: pd.DataFrame) -> str | None:
    return _best_scored_column(df, profile_dataset(df)["datetime_columns"], "date")


def get_best_category_column(df: pd.DataFrame) -> str | None:
    return get_best_business_dimension(df)


def get_best_location_column(df: pd.DataFrame) -> str | None:
    candidates = [col for col in df.columns if is_location_column(col, df[col])]
    return _best_scored_column(df, candidates, "location")


def get_best_product_column(df: pd.DataFrame) -> str | None:
    candidates = [col for col in df.columns if is_product_column(col, df[col])]
    return _best_scored_column(df, candidates, "product")


def get_best_order_column(df: pd.DataFrame) -> str | None:
    candidates = [col for col in df.columns if is_order_column(col, df[col])]
    return _best_scored_column(df, candidates, "order")


def get_best_customer_column(df: pd.DataFrame) -> str | None:
    candidates = [col for col in df.columns if is_customer_entity_column(col, df[col])]
    return _best_scored_column(df, candidates, "customer")


def score_business_dimension(col: str, series: pd.Series) -> float:
    """Rank useful grouping dimensions without relying on a specific domain."""
    values = series.dropna()
    if values.empty or is_identifier_column(col, series) or is_geo_code_column(col, series):
        return float("-inf")
    if pd.api.types.is_datetime64_any_dtype(series) or _safe_datetime_ratio(series) >= 0.75:
        return float("-inf")
    if _regex_ratio(series, r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$") >= 0.5:
        return float("-inf")
    if _regex_ratio(series, r"^(https?://|www\.)\S+$") >= 0.5:
        return float("-inf")

    unique_count = int(values.nunique())
    unique_ratio = unique_count / len(values)
    if unique_count < 2:
        return float("-inf")

    score = 0.0
    if _semantic_name_score(col, STRONG_DIMENSION_PATTERNS) >= 3:
        score += 10.0
    elif _semantic_name_score(col, MEDIUM_DIMENSION_PATTERNS) >= 3:
        score += 6.0
    elif _semantic_name_score(col, LOCATION_PATTERNS) >= 3:
        score += 3.0
    else:
        score += 1.0

    if 3 <= unique_count <= 20:
        score += 3.0
    elif 21 <= unique_count <= 50:
        score += 1.0
    elif unique_count == 2:
        score -= 2.0
    if unique_count > 100 or unique_ratio > 0.6:
        score -= 6.0

    sample = _sample_series(series).astype(str)
    if not sample.empty and (sample.str.len().mean() > 35 or sample.str.split().str.len().mean() > 5):
        score -= 8.0
    return score


def get_best_business_dimension(df: pd.DataFrame) -> str | None:
    profile = profile_dataset(df)
    blocked = set(
        profile["identifier_columns"]
        + profile["geo_code_columns"]
        + profile["datetime_columns"]
        + profile["text_columns"]
        + profile["email_columns"]
        + profile["phone_columns"]
        + profile["url_columns"]
    )
    candidates = [
        col
        for col in profile["meaningful_categorical_columns"]
        if col not in blocked and score_business_dimension(col, df[col]) > 0
    ]
    return max(candidates, key=lambda col: score_business_dimension(col, df[col]), default=None)


def get_best_location_dimension(df: pd.DataFrame) -> str | None:
    return get_best_location_column(df)


def get_best_product_dimension(df: pd.DataFrame) -> str | None:
    return get_best_product_column(df)


def get_best_pareto_dimension(df: pd.DataFrame) -> str | None:
    return get_best_product_dimension(df) or get_best_business_dimension(df)


def get_best_bubble_dimension(df: pd.DataFrame) -> str | None:
    profile = profile_dataset(df)
    preferred = [
        get_best_product_dimension(df),
        get_best_business_dimension(df),
        get_best_location_dimension(df),
    ]
    preferred.extend(profile["meaningful_categorical_columns"])
    candidates = []
    for col in preferred:
        if col and col not in candidates:
            unique_count = int(df[col].nunique(dropna=True))
            if 2 <= unique_count <= 35 and score_business_dimension(col, df[col]) > float("-inf"):
                candidates.append(col)
    return max(candidates, key=lambda col: score_business_dimension(col, df[col]), default=None)


def generate_chart_title(
    chart_type: str,
    value_col: str | None = None,
    category_col: str | None = None,
    date_col: str | None = None,
    location_col: str | None = None,
    product_col: str | None = None,
    secondary_col: str | None = None,
) -> str:
    """Generate one concise dashboard title from the fields actually plotted."""
    titles = {
        "trend": f"{value_col} Trend" if value_col else "Trend",
        "share": f"{value_col} Share by {category_col}" if value_col and category_col else "Category Share",
        "category_performance": f"{category_col} Performance" if category_col else "Category Performance",
        "location_performance": (
            "Regional Performance"
            if location_col and _semantic_name_score(location_col, ("region",)) >= 3
            else f"{location_col} Performance" if location_col else "Location Performance"
        ),
        "contribution": "Product Contribution" if product_col else (
            f"Contribution by {category_col}" if category_col else "Contribution"
        ),
        "relationship": (
            f"{value_col} vs {secondary_col} Relationship"
            if value_col and secondary_col else "Value Relationship"
        ),
        "bubble": "Bubble Analysis",
        "pareto": f"Pareto Analysis by {category_col}" if category_col else "Pareto Analysis",
        "heatmap": "Performance Heatmap",
        "records": "Top Records",
    }
    title = titles.get(chart_type, chart_type.replace("_", " ").title())
    words = title.split()
    return " ".join(word for index, word in enumerate(words) if index == 0 or word.lower() != words[index - 1].lower())


def detect_dashboard_fields(df: pd.DataFrame) -> dict:
    """Return a single, consistent set of fields for the AutoBI dashboard."""
    profile = profile_dataset(df)
    primary = get_primary_measure(df)
    secondary = get_secondary_measure(df)
    profit_candidates = [col for col in profile["meaningful_numeric_columns"] if is_profit_column(col, df[col])]
    quantity_candidates = [col for col in profile["meaningful_numeric_columns"] if is_quantity_column(col, df[col])]
    return {
        "primary_measure": primary,
        "secondary_measure": secondary,
        "profit": _best_scored_column(df, profit_candidates, "profit"),
        "quantity": _best_scored_column(df, quantity_candidates, "quantity"),
        "date": get_best_date_column(df),
        "category": get_best_business_dimension(df),
        "location": get_best_location_dimension(df),
        "product": get_best_product_dimension(df),
        "pareto_dimension": get_best_pareto_dimension(df),
        "bubble_dimension": get_best_bubble_dimension(df),
        "order": get_best_order_column(df),
        "customer": get_best_customer_column(df),
        "numeric_measures": profile["meaningful_numeric_columns"],
        "categorical_dimensions": profile["meaningful_categorical_columns"],
    }


def generate_cleaning_report(raw_df: pd.DataFrame, clean_df: pd.DataFrame) -> pd.DataFrame:
    raw_profile = profile_dataset(raw_df)
    clean_profile = profile_dataset(clean_df)
    rows_removed = raw_profile["rows"] - clean_profile["rows"]
    cols_removed = raw_profile["columns"] - clean_profile["columns"]
    missing_filled = max(raw_profile["missing_values"] - clean_profile["missing_values"], 0)
    converted_dates = [col for col in clean_profile["datetime_columns"] if col in raw_df.columns and not pd.api.types.is_datetime64_any_dtype(raw_df[col])]
    return pd.DataFrame(
        [
            {"Cleaning Step": "Duplicate rows removed", "Result": f"{max(rows_removed, 0):,}"},
            {"Cleaning Step": "Empty columns removed", "Result": f"{max(cols_removed, 0):,}"},
            {"Cleaning Step": "Missing cells before", "Result": f"{raw_profile['missing_values']:,}"},
            {"Cleaning Step": "Missing cells filled", "Result": f"{missing_filled:,}"},
            {"Cleaning Step": "Missing cells after", "Result": f"{clean_profile['missing_values']:,}"},
            {"Cleaning Step": "Missing value strategy", "Result": "Numeric: median | Category/Text: Unknown | Boolean: mode | Datetime: forward/back fill"},
            {"Cleaning Step": "Datetime columns inferred", "Result": ", ".join(converted_dates) if converted_dates else "None"},
            {"Cleaning Step": "Identifier columns excluded from defaults", "Result": ", ".join(clean_profile["identifier_columns"]) if clean_profile["identifier_columns"] else "None"},
            {"Cleaning Step": "Geo code columns detected", "Result": ", ".join(clean_profile["geo_code_columns"]) if clean_profile["geo_code_columns"] else "None"},
            {"Cleaning Step": "Meaningful numeric columns", "Result": ", ".join(clean_profile["meaningful_numeric_columns"]) if clean_profile["meaningful_numeric_columns"] else "None"},
            {"Cleaning Step": "Categorical dimensions", "Result": ", ".join(clean_profile["meaningful_categorical_columns"]) if clean_profile["meaningful_categorical_columns"] else "None"},
            {"Cleaning Step": "High-cardinality columns", "Result": ", ".join(clean_profile["high_cardinality_columns"]) if clean_profile["high_cardinality_columns"] else "None"},
        ]
    )


def detect_columns(df: pd.DataFrame) -> dict:
    """
    Heuristically map dataset columns to semantic roles while staying generic.
    Returns a dict with keys: date, sales, profit, quantity, customer, product, category, region, order_id
    """
    mapping = {}
    profile = profile_dataset(df)

    def _find(*patterns):
        candidates = [col for col in df.columns if _match_name(col, tuple(patterns))]
        return candidates[0] if candidates else None

    mapping["date"] = _find("date", "order date", "invoice date", "transaction date", "timestamp") or select_default_datetime(df, profile)
    mapping["sales"] = _find("sales", "revenue", "amount", "total", "price", "value") or select_default_numeric(df, profile)
    mapping["profit"] = _find("profit", "margin", "earnings", "net profit")
    mapping["quantity"] = _find("quantity", "qty", "units", "count")
    mapping["customer"] = _find("customer", "customer id", "client", "buyer", "user", "member", "account", "patient", "employee")
    mapping["product"] = _find("product", "item", "sku", "service")
    mapping["category"] = _find("category", "type", "segment", "class") or select_default_category(df, profile)
    mapping["region"] = _find("region", "location", "city", "state", "country", "zone")
    mapping["order_id"] = _find("order id", "invoice no", "transaction id", "reference no")

    return mapping


def format_currency(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"${v/1_000_000:.2f}M"
    if abs(v) >= 1_000:
        return f"${v/1_000:.1f}K"
    return f"${v:,.2f}"


def format_number(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"{v/1_000_000:.2f}M"
    if abs(v) >= 1_000:
        return f"{v/1_000:.1f}K"
    return f"{v:,.0f}"
