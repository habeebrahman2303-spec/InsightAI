"""Generic, dataset-agnostic customer/entity intelligence helpers."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd


ENTITY_WORDS = ("customer", "client", "user", "member", "subscriber", "patient", "employee",
                "student", "account", "vendor", "supplier", "buyer", "lead", "contact",
                "applicant", "policy holder", "policyholder", "card holder", "cardholder")
VALUE_WORDS = ("sales", "revenue", "amount", "price", "profit", "spend", "purchase value",
               "transaction value", "salary", "cost", "balance", "premium", "payment",
               "score", "points", "fee", "charge", "income")
DATE_WORDS = ("date", "order date", "invoice date", "purchase date", "signup date", "visit date",
              "admission date", "transaction date", "created at", "timestamp", "time")
EVENT_WORDS = ("order", "invoice", "transaction", "booking", "ticket", "receipt", "case",
               "claim", "visit", "session", "event")
CATEGORY_WORDS = ("category", "department", "class", "group", "segment", "type", "plan",
                  "tier", "specialty", "industry")
PRODUCT_WORDS = ("product", "item", "service", "sku", "offering", "course", "procedure")
LOCATION_WORDS = ("region", "location", "country", "state", "city", "branch", "territory",
                  "province", "district", "market")
ENTITY_EXCLUDES = ("segment", "category", "status", "region", "gender", "type", "mode",
                   "product", "date", "postal", "zip", "phone", "email")
TECHNICAL = ("row", "index", "postal", "zip", "phone", "code", "latitude", "longitude")


def _name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def _semantic_score(name: str, words: tuple[str, ...]) -> float:
    n = _name(name)
    score = 0.0
    for word in words:
        w = _name(word)
        if n == w:
            score = max(score, 10)
        elif re.search(rf"\b{re.escape(w)}\b", n):
            score = max(score, 8)
        elif len(w) >= 4 and w in n:
            score = max(score, 5)
    return score


def _numeric(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    cleaned = series.astype("string").str.replace(r"[$€£₹,%\s,]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce")


def _date_ratio(series: pd.Series) -> tuple[float, pd.Series]:
    if pd.api.types.is_datetime64_any_dtype(series):
        parsed = pd.to_datetime(series, errors="coerce")
        return float(parsed.notna().mean()), parsed
    if pd.api.types.is_numeric_dtype(series):
        return 0.0, pd.Series(pd.NaT, index=series.index)
    parsed = pd.to_datetime(series, errors="coerce")
    return float(parsed.notna().mean()), parsed


def detect_customer_entity_column(df: pd.DataFrame) -> str | None:
    """Find a repeatable grouping entity using semantics and cardinality."""
    ranked: list[tuple[float, str]] = []
    n_rows = max(len(df), 1)
    for col in df.columns:
        s = df[col].dropna()
        semantic = _semantic_score(col, ENTITY_WORDS)
        if s.empty or semantic == 0 or any(x in _name(col) for x in ENTITY_EXCLUDES):
            continue
        if pd.api.types.is_datetime64_any_dtype(s):
            continue
        unique = s.nunique()
        ratio = unique / len(s)
        if unique < 2 or (ratio >= .995 and semantic < 8):
            continue
        cardinality = 2.5 if .02 <= ratio <= .85 else (1 if unique >= min(5, n_rows) else 0)
        repeat = 1.5 if ratio < .95 else 0
        # Numeric entity IDs are allowed only with strong naming evidence.
        if pd.api.types.is_numeric_dtype(s) and semantic < 8:
            continue
        ranked.append((semantic + cardinality + repeat, col))
    return max(ranked, default=(0, None))[1]


def detect_customer_value_column(df: pd.DataFrame) -> str | None:
    ranked: list[tuple[float, str]] = []
    for col in df.columns:
        n = _name(col)
        if any(x in n for x in TECHNICAL) or n.endswith(" id") or n == "id":
            continue
        values = _numeric(df[col])
        ratio = values.notna().mean()
        if ratio < .65 or values.nunique(dropna=True) < 2:
            continue
        semantic = _semantic_score(col, VALUE_WORDS)
        if semantic:
            ranked.append((semantic + min(float(values.var(skipna=True) > 0), 1), col))
    return max(ranked, default=(0, None))[1]


def detect_customer_date_column(df: pd.DataFrame) -> str | None:
    ranked = []
    for col in df.columns:
        semantic = _semantic_score(col, DATE_WORDS)
        if not semantic and not pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        ratio, _ = _date_ratio(df[col])
        if ratio >= .65 and (semantic or pd.api.types.is_datetime64_any_dtype(df[col])):
            ranked.append((semantic + ratio, col))
    return max(ranked, default=(0, None))[1]


def detect_order_event_column(df: pd.DataFrame) -> str | None:
    ranked = []
    for col in df.columns:
        s = df[col].dropna()
        semantic = _semantic_score(col, EVENT_WORDS)
        if not s.empty and semantic and _semantic_score(col, DATE_WORDS) < 8 and s.nunique() >= 2:
            ranked.append((semantic + s.nunique() / len(s), col))
    return max(ranked, default=(0, None))[1]


def _detect_dimension(df: pd.DataFrame, words: tuple[str, ...], exclude: set[str] | None = None) -> str | None:
    ranked = []
    for col in df.columns:
        if exclude and col in exclude:
            continue
        s = df[col].dropna()
        score = _semantic_score(col, words)
        if score and not s.empty and 2 <= s.nunique() <= max(100, len(s) * .7):
            ranked.append((score, col))
    return max(ranked, default=(0, None))[1]


def detect_customer_category_column(df: pd.DataFrame) -> str | None:
    return _detect_dimension(df, CATEGORY_WORDS)


def detect_customer_product_column(df: pd.DataFrame) -> str | None:
    return _detect_dimension(df, PRODUCT_WORDS)


def detect_customer_location_column(df: pd.DataFrame) -> str | None:
    return _detect_dimension(df, LOCATION_WORDS)


def detect_customer_fields(df: pd.DataFrame) -> dict[str, str | None]:
    entity = detect_customer_entity_column(df)
    exclude = {c for c in (entity,) if c}
    category = _detect_dimension(df, CATEGORY_WORDS, exclude)
    product = _detect_dimension(df, PRODUCT_WORDS, exclude | {category})
    location = _detect_dimension(df, LOCATION_WORDS, exclude | {category, product})
    return {
        "entity": entity,
        "value": detect_customer_value_column(df),
        "date": detect_customer_date_column(df),
        "order": detect_order_event_column(df),
        "category": category,
        "product": product,
        "location": location,
    }


def _top_preference(work: pd.DataFrame, entity: str, dimension: str, value: str | None) -> pd.DataFrame:
    group = [entity, dimension]
    if value:
        result = work.groupby(group, dropna=False)["_value"].sum().reset_index(name="_weight")
    else:
        result = work.groupby(group, dropna=False).size().reset_index(name="_weight")
    return (result.sort_values([entity, "_weight"], ascending=[True, False])
            .drop_duplicates(entity)[[entity, dimension]])


def build_customer_profile(df: pd.DataFrame, fields: dict[str, str | None]) -> pd.DataFrame:
    entity = fields["entity"]
    if not entity:
        return pd.DataFrame()
    cols = list(dict.fromkeys(c for c in fields.values() if c))
    work = df[cols].copy().dropna(subset=[entity])
    work[entity] = work[entity].astype(str)
    value = fields.get("value")
    work["_value"] = _numeric(work[value]) if value else 1.0
    work["_value"] = work["_value"].fillna(0)
    grouped = work.groupby(entity, dropna=False)
    profile = grouped["_value"].agg(Total_Value="sum", Records="size").reset_index()
    order = fields.get("order")
    profile["Frequency"] = (grouped[order].nunique().values if order else profile["Records"])
    profile["Avg_Order_Value"] = np.where(profile["Frequency"] > 0,
                                           profile["Total_Value"] / profile["Frequency"], 0)
    date = fields.get("date")
    if date:
        work["_date"] = pd.to_datetime(work[date], errors="coerce")
        maximum = work["_date"].max()
        last = work.groupby(entity)["_date"].max().reset_index(name="Last_Activity")
        profile = profile.merge(last, on=entity, how="left")
        profile["Recency_Days"] = (maximum - profile["Last_Activity"]).dt.days
    for key, label in (("category", "Top_Category"), ("product", "Top_Product"),
                       ("location", "Preferred_Location")):
        dimension = fields.get(key)
        if dimension:
            top = _top_preference(work, entity, dimension, value).rename(columns={dimension: label})
            profile = profile.merge(top, on=entity, how="left")
    return profile


def _quantile_score(series: pd.Series, reverse: bool = False) -> pd.Series:
    clean = pd.to_numeric(series, errors="coerce")
    if clean.nunique(dropna=True) <= 1:
        return pd.Series(3, index=series.index, dtype=int)
    ranks = clean.rank(method="average", pct=True).fillna(.5)
    scores = np.ceil(ranks * 5).clip(1, 5).astype(int)
    return 6 - scores if reverse else scores


def calculate_rfm(df: pd.DataFrame, fields: dict[str, str | None]) -> pd.DataFrame:
    profile = build_customer_profile(df, fields)
    if profile.empty:
        return profile
    profile["F_Score"] = _quantile_score(profile["Frequency"])
    profile["M_Score"] = _quantile_score(profile["Total_Value"])
    if "Recency_Days" in profile:
        profile["R_Score"] = _quantile_score(profile["Recency_Days"], reverse=True)
    return assign_customer_segments(profile)


def assign_customer_segments(customer_df: pd.DataFrame) -> pd.DataFrame:
    result = customer_df.copy()
    f, m = result["F_Score"], result["M_Score"]
    r = result.get("R_Score", pd.Series(3, index=result.index))
    if "Recency_Days" in result:
        rec = result["Recency_Days"]
        at_risk, lost = rec.quantile(.75), rec.quantile(.90)
        conditions = [
            rec >= lost, rec >= at_risk,
            (r >= 4) & (f >= 4) & (m >= 4),
            (r >= 3) & (f >= 4),
            (r >= 4) & (f <= 2),
            (r >= 3) & ((f >= 3) | (m >= 3)),
            (r <= 2) & (f >= 3),
        ]
        labels = ["Lost", "At Risk", "VIP", "Loyal", "New", "Growth", "Potential"]
    else:
        conditions = [(f >= 4) & (m >= 4), f >= 4, m >= 4, (f >= 3) & (m >= 3)]
        labels = ["VIP", "Loyal", "Growth", "Potential"]
    result["Segment"] = np.select(conditions, labels, default="Standard")
    return result.sort_values("Total_Value", ascending=False).reset_index(drop=True)


def generate_customer_insights(customer_df: pd.DataFrame) -> list[str]:
    if customer_df.empty:
        return []
    entity = customer_df.columns[0]
    total = customer_df["Total_Value"].sum()
    segment = customer_df.groupby("Segment")["Total_Value"].sum().idxmax()
    repeat = (customer_df["Frequency"] > 1).mean() * 100
    top10 = customer_df.head(10)["Total_Value"].sum() / total * 100 if total else 0
    insights = [
        f"{segment} is the leading segment by total value.",
        f"{customer_df.iloc[0][entity]} is the highest-value entity.",
        f"{repeat:.1f}% of entities have more than one recorded activity.",
    ]
    if "At Risk" in customer_df["Segment"].values:
        insights.append(f"{(customer_df['Segment'] == 'At Risk').sum():,} entities are currently at risk.")
    if top10 >= 50:
        insights.append(f"Concentration warning: the top 10 entities contribute {top10:.1f}% of value.")
    return insights


def build_customer_pareto(customer_df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    pareto = customer_df.sort_values("Total_Value", ascending=False).copy()
    total = pareto["Total_Value"].sum()
    pareto["Cumulative_Pct"] = pareto["Total_Value"].cumsum() / total * 100 if total else 0
    count80 = int((pareto["Cumulative_Pct"] < 80).sum() + 1) if total else 0
    return pareto.head(20), min(count80, len(pareto))


def build_retention_summary(df: pd.DataFrame, fields: dict[str, str | None]) -> dict[str, pd.DataFrame]:
    entity, date = fields.get("entity"), fields.get("date")
    if not entity or not date:
        return {}
    work = df[[entity, date]].dropna().copy()
    work["_date"] = pd.to_datetime(work[date], errors="coerce")
    work = work.dropna(subset=["_date"])
    if work.empty:
        return {}
    work["Period"] = work["_date"].dt.to_period("M").dt.to_timestamp()
    first = work.groupby(entity)["Period"].min().rename("Cohort")
    work = work.join(first, on=entity)
    active = work.groupby("Period")[entity].nunique().reset_index(name="Active")
    acquired = first.value_counts().sort_index().rename_axis("Period").reset_index(name="New")
    trend = active.merge(acquired, on="Period", how="left").fillna({"New": 0})
    trend["Returning"] = (trend["Active"] - trend["New"]).clip(lower=0)
    work["Age"] = ((work["Period"].dt.year - work["Cohort"].dt.year) * 12 +
                   work["Period"].dt.month - work["Cohort"].dt.month)
    cohort = work.groupby(["Cohort", "Age"])[entity].nunique().unstack(fill_value=0)
    if not cohort.empty:
        cohort = cohort.div(cohort.iloc[:, 0].replace(0, np.nan), axis=0) * 100
    return {"trend": trend, "cohort": cohort}


def prepare_customer_exports(customer_df: pd.DataFrame) -> dict[str, bytes]:
    segment = customer_df.groupby("Segment", as_index=False).agg(
        Entities=("Segment", "size"), Total_Value=("Total_Value", "sum"),
        Avg_Value=("Total_Value", "mean"))
    return {
        "customer": customer_df.to_csv(index=False).encode("utf-8"),
        "segment": segment.to_csv(index=False).encode("utf-8"),
        "at_risk": customer_df[customer_df["Segment"].isin(["At Risk", "Lost"])]
        .to_csv(index=False).encode("utf-8"),
    }
