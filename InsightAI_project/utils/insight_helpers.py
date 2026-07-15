"""Generic, rule-based narrative intelligence."""
from __future__ import annotations

import re
from typing import Any
import numpy as np
import pandas as pd

from utils.customer_helpers import calculate_rfm, detect_customer_fields
from utils.helpers import detect_dashboard_fields, profile_dataset


def _item(title, description, priority="MEDIUM", icon="◆"):
    return {"title": title, "description": description, "priority": priority, "icon": icon}


PLACEHOLDER_CATEGORIES = {"", "-", "unknown", "missing", "n/a", "na", "none", "null", "blank"}


def is_placeholder_category(value) -> bool:
    """Return True for nulls and common labels used instead of missing values."""
    if pd.isna(value):
        return True
    return str(value).strip().casefold() in PLACEHOLDER_CATEGORIES


def filter_placeholder_categories(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Remove placeholder dimension values without changing the source dataframe."""
    if col not in df:
        return df.copy()
    return df.loc[~df[col].map(is_placeholder_category)].copy()


def format_metric_value(value) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if not np.isfinite(number):
        return "Unavailable"
    absolute = abs(number)
    if absolute >= 1_000_000_000:
        return f"{number / 1_000_000_000:.2f}B"
    if absolute >= 1_000_000:
        return f"{number / 1_000_000:.2f}M"
    if absolute >= 1_000:
        return f"{number / 1_000:.2f}K"
    return f"{number:,.2f}"


def generate_dataset_summary(df: pd.DataFrame) -> dict:
    p, (rows, cols) = profile_dataset(df), df.shape
    numeric = len(df.select_dtypes(include=np.number).columns)
    dates = len(p["datetime_columns"])
    categorical = max(cols - numeric - dates, 0)
    missing, duplicates = int(df.isna().sum().sum()), int(df.duplicated().sum())
    phrase = "excellent overall completeness" if not missing else (
        "some fields requiring quality attention" if missing / max(df.size, 1) > .05 else "strong overall completeness")
    text = (f"This dataset contains {rows:,} records across {cols:,} columns, including {numeric} numeric, "
            f"{categorical} categorical, and {dates} date field{'s' if dates != 1 else ''}. It has "
            f"{missing:,} missing cells and {duplicates:,} duplicate rows, indicating {phrase}.")
    return {"rows": rows, "columns": cols, "numeric": numeric, "categorical": categorical,
            "dates": dates, "missing": missing, "duplicates": duplicates,
            "memory": int(df.memory_usage(deep=True).sum()), "text": text}


def _mixed(df):
    result = []
    for col in df.select_dtypes(include=["object", "string"]):
        values = df[col].dropna().astype(str).head(2000)
        if len(values) >= 4:
            ratio = pd.to_numeric(values.str.replace(r"[$€£₹,%\s,]", "", regex=True),
                                  errors="coerce").notna().mean()
            if .15 < ratio < .85:
                result.append(col)
    return result


def _outliers(df):
    total, columns = 0, []
    for col in df.select_dtypes(include=np.number):
        values = pd.to_numeric(df[col], errors="coerce")
        q1, q3 = values.quantile([.25, .75]); iqr = q3 - q1
        if pd.isna(iqr) or iqr == 0:
            continue
        count = int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum())
        if count:
            total += count; columns.append(col)
    return total, columns


def generate_quality_summary(df: pd.DataFrame) -> dict:
    missing = df.isna().sum().sum() / max(df.size, 1)
    duplicates = df.duplicated().mean() if len(df) else 0
    constants = [c for c in df if df[c].nunique(dropna=False) <= 1]
    high = [c for c in df.select_dtypes(exclude=np.number)
            if len(df) and df[c].nunique(dropna=True) / len(df) > .95]
    mixed, (outlier_count, outlier_cols) = _mixed(df), _outliers(df)
    outlier_rate = outlier_count / max(len(df) * max(len(df.select_dtypes(include=np.number).columns), 1), 1)
    deduction = (min(35, missing * 70) + min(20, duplicates * 50) + min(10, len(constants) * 2) +
                 min(10, len(high)) + min(10, len(mixed) * 2) + min(15, outlier_rate * 35))
    score = max(0, round(100 - deduction))
    label = "Excellent" if score >= 90 else "Good" if score >= 75 else "Average" if score >= 55 else "Poor"
    issues = []
    if missing: issues.append(f"{missing:.1%} missing cells")
    if duplicates: issues.append(f"{duplicates:.1%} duplicate rows")
    if constants: issues.append(f"{len(constants)} constant field(s)")
    if high: issues.append(f"{len(high)} high-cardinality field(s)")
    if mixed: issues.append(f"{len(mixed)} mixed-type field(s)")
    if outlier_count:
        noun = "value" if outlier_count == 1 else "values"
        issues.append(f"{outlier_count:,} {noun} flagged as statistically unusual by the IQR rule")
    explanation = generate_quality_explanation({
        "issues": issues, "outlier_count": outlier_count
    })
    return {"score": score, "label": label, "explanation": explanation, "issues": issues,
            "constants": constants, "high_cardinality": high, "mixed": mixed,
            "outlier_count": outlier_count, "outlier_columns": outlier_cols}


def generate_quality_explanation(profile: dict) -> str:
    issues = profile.get("issues", [])
    if not issues:
        return "No material structural quality issues were detected."
    text = "The score reflects " + ", ".join(issues) + "."
    if profile.get("outlier_count"):
        text += " Statistically unusual values reduce the score slightly; they are not necessarily errors and should be reviewed in context."
    return text


def _performance(df, dimension, measure):
    work = filter_placeholder_categories(df[[dimension, measure]], dimension)
    work[measure] = pd.to_numeric(work[measure], errors="coerce")
    grouped = work.dropna().groupby(dimension)[measure].sum().sort_values(ascending=False)
    if len(grouped) < 2: return None
    total = grouped.sum()
    return grouped, grouped.iloc[0] / total * 100 if total else 0


def generate_business_insights(df: pd.DataFrame) -> list[dict]:
    fields, insights = detect_dashboard_fields(df), []
    measure = fields.get("primary_measure")
    if not measure: return insights
    seen = set()
    for dimension in (fields.get("category"), fields.get("location"), fields.get("product")):
        if not dimension or dimension in seen: continue
        seen.add(dimension); result = _performance(df, dimension, measure)
        if result:
            grouped, share = result
            insights.append(_item(f"Leading group in {dimension}: {grouped.index[0]}",
                f"Within {dimension}, {grouped.index[0]} has the highest detected {measure} "
                f"({format_metric_value(grouped.iloc[0])}); {grouped.index[-1]} has the lowest "
                f"({format_metric_value(grouped.iloc[-1])}). This describes contribution, not causation.",
                "HIGH" if share >= 40 else "MEDIUM", "▲") | {
                    "kind": "dimension", "dimension": dimension, "measure": measure,
                    "top": str(grouped.index[0]), "bottom": str(grouped.index[-1]),
                    "share": float(share)})
    values = pd.to_numeric(df[measure], errors="coerce").dropna()
    if len(values) >= 4:
        q1, q3 = values.quantile([.25, .75]); iqr = q3 - q1
        unusual = int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum())
        if unusual:
            insights.append(_item("Unusual observations detected",
                f"{unusual:,} {measure} values were flagged by the IQR rule as statistically unusual. "
                "These are not necessarily errors and should be reviewed in context.", "MEDIUM", "◉")
                | {"kind": "unusual", "measure": measure, "count": unusual})
    return insights


def classify_trend(series: pd.Series) -> dict:
    """Classify direction using end change, fitted slope, variation, and consistency."""
    values = pd.to_numeric(series, errors="coerce").dropna()
    if len(values) < 3:
        return {"label": "insufficient data", "direction": "unknown", "percent_change": None,
                "coefficient_variation": None, "volatility": "unknown", "max_swing": None}
    start, end = float(values.iloc[0]), float(values.iloc[-1])
    change = ((end - start) / abs(start) * 100) if start != 0 else (np.inf if end > 0 else -np.inf if end < 0 else 0)
    mean = abs(float(values.mean()))
    cv = float(values.std() / mean) if mean > 1e-12 else np.inf
    diffs = values.diff().dropna()
    max_swing = float(diffs.abs().max()) if not diffs.empty else 0
    slope = float(np.polyfit(np.arange(len(values)), values.values, 1)[0])
    direction = "upward" if slope > 0 else "downward" if slope < 0 else "flat"
    changes = np.sign(diffs.replace(0, np.nan).dropna())
    consistency = abs(float(changes.mean())) if len(changes) else 1
    high_volatility = cv >= .35
    if abs(change) < 10 and not high_volatility:
        label = "stable trend"
    elif high_volatility and abs(change) > 50:
        label = f"volatile {'upward' if change > 0 else 'downward'} trend"
    elif high_volatility or consistency < .35:
        label = "fluctuating trend"
    elif change > 10:
        label = "upward trend"
    elif change < -10:
        label = "downward trend"
    else:
        label = f"{direction} trend"
    # A large end-to-end movement can never be described as stable.
    if label == "stable trend" and abs(change) > 20:
        label = f"{'upward' if change > 0 else 'downward'} trend"
    return {"label": label, "direction": direction, "percent_change": change,
            "coefficient_variation": cv, "volatility": "high" if high_volatility else "low",
            "max_swing": max_swing, "start": start, "end": end}


def summarize_trend(series: pd.Series, date_col: str, value_col: str) -> dict:
    classification = classify_trend(series)
    if classification["percent_change"] is None:
        return {**classification, "text": "Not enough information available for this insight."}
    change = classification["percent_change"]
    change_text = "not comparable because the first period is zero" if not np.isfinite(change) else f"{change:+.1f}%"
    text = (f"{value_col} shows a {classification['label']} across the observed {date_col} periods. "
            f"The first-to-latest change is {change_text}; coefficient of variation is "
            f"{classification['coefficient_variation']:.2f}. The largest period-to-period swing was "
            f"{format_metric_value(classification['max_swing'])}.")
    return {**classification, "text": text}


def generate_trend_summary(df: pd.DataFrame) -> dict | None:
    fields = detect_dashboard_fields(df); date, measure = fields.get("date"), fields.get("primary_measure")
    if not date or not measure: return None
    work = df[[date, measure]].copy()
    work[date], work[measure] = pd.to_datetime(work[date], errors="coerce"), pd.to_numeric(work[measure], errors="coerce")
    work = work.dropna()
    if len(work) < 3: return None
    work["period"] = work[date].dt.to_period("M").dt.to_timestamp()
    series = work.groupby("period")[measure].sum().sort_index()
    if len(series) < 3: return None
    result = summarize_trend(series, date, measure)
    result.update({"periods": len(series), "start_period": series.index.min(),
                   "end_period": series.index.max(), "growth": result["percent_change"]})
    return result


def generate_customer_summary(df: pd.DataFrame) -> dict | None:
    fields = detect_customer_fields(df)
    if not fields["entity"]: return None
    customer = calculate_rfm(df, fields)
    if customer.empty: return None
    total = customer["Total_Value"].sum()
    segment = customer.groupby("Segment")["Total_Value"].sum().idxmax()
    risk = int(customer["Segment"].isin(["At Risk", "Lost"]).sum())
    repeat = float((customer["Frequency"] > 1).mean() * 100)
    concentration = float(customer.head(10)["Total_Value"].sum() / total * 100 if total else 0)
    top = str(customer.iloc[0][fields["entity"]])
    return {"total": len(customer), "vip": int((customer["Segment"] == "VIP").sum()),
            "repeat_rate": repeat, "top_segment": segment, "at_risk": risk,
            "top_entity": top, "concentration": concentration,
            "text": f"{len(customer):,} entities were identified. {segment} leads by value, {repeat:.1f}% are repeat entities, "
                    f"and {risk:,} are at risk or lost. The highest-value entity is {top}."}


def generate_model_summary(state: Any) -> dict | None:
    bundle = state.get("eda_model")
    if not isinstance(bundle, dict): return None
    task, metrics = bundle.get("task", "unknown"), bundle.get("metrics", {})
    key = next((k for k in ("R2", "F1", "Accuracy", "Silhouette", "RMSE") if metrics.get(k) is not None), None)
    score = metrics.get(key) if key else None
    weak = ((task == "regression" and metrics.get("R2", 1) < .3) or
            (task == "classification" and metrics.get("F1", 1) < .6) or
            (task == "clustering" and metrics.get("Silhouette", 1) < .25))
    suspicious = detect_suspicious_model_performance(metrics)
    text = f"The {task} workflow selected {bundle.get('best_name', 'the best candidate')}"
    if key: text += f", achieving {key} of {float(score):.3f}"
    if suspicious:
        text += (". The model achieved a very high score. This is promising, but should be checked "
                 "for target leakage, data leakage, duplicate labels, or overfitting using unseen data.")
    elif weak:
        text += ". Results need improvement before operational use."
    else:
        text += ". Performance is suitable for further validation on unseen data."
    return {"task": task, "model": bundle.get("best_name"), "metric": key, "score": score,
            "weak": weak, "suspicious": suspicious, "text": text}


def detect_suspicious_model_performance(metrics: dict) -> bool:
    """Flag near-perfect scores that warrant leakage and overfitting checks."""
    thresholds = {"F1": .98, "Accuracy": .98, "ROC AUC": .98, "R2": .98}
    for metric, threshold in thresholds.items():
        try:
            if metrics.get(metric) is not None and float(metrics[metric]) >= threshold:
                return True
        except (TypeError, ValueError):
            continue
    return False


def generate_forecast_summary(state: Any) -> dict | None:
    summary = state.get("forecast_summary") or state.get("forecast_result_summary")
    if not isinstance(summary, dict): return None
    return {**summary, "text": f"The {summary.get('method', 'selected')} forecast projects a "
            f"{summary.get('direction', 'forward')} trend over {summary.get('horizon', 'the selected')} periods."}


def generate_risk_analysis(df, quality, trend, customer, model, forecast) -> list[dict]:
    risks = []
    if quality["score"] < 75:
        risks.append(_item("Data quality may weaken conclusions", quality["explanation"], "HIGH", "⚠"))
    if trend and ("downward" in trend["label"] or trend["volatility"] == "high"):
        risks.append(_item("Unfavorable or volatile observed trend", trend["text"], "HIGH", "▼"))
    if customer and customer["concentration"] >= 50:
        risks.append(_item("Entity concentration risk",
            f"The top 10 entities generate {customer['concentration']:.1f}% of value.", "HIGH", "◒"))
    if model and model.get("suspicious"):
        risks.append(_item("Suspiciously high model performance",
            "Very high performance may indicate target leakage, data leakage, duplicate labels, or an overly simple target. Validate with unseen data.",
            "HIGH", "⚠"))
    elif model and model["weak"]:
        risks.append(_item("Weak predictive performance",
            "The latest trained model is below the recommended quality threshold.", "HIGH", "⚠"))
    fields = detect_dashboard_fields(df)
    for dimension in {fields.get("category"), fields.get("location"), fields.get("product")} - {None}:
        placeholder_share = float(df[dimension].map(is_placeholder_category).mean()) if len(df) else 0
        if placeholder_share >= .05:
            risks.append(_item("Missing dimension labels",
                f"A noticeable share ({placeholder_share:.1%}) of records contains missing labels in {dimension}.",
                "MEDIUM", "◇"))
    return risks


def generate_action_from_insight(insight: dict) -> dict:
    """Turn a finding into a distinct, action-oriented recommendation."""
    kind = insight.get("kind")
    if kind == "dimension":
        dimension = insight.get("dimension", "group")
        return _item(
            f"Investigate performance drivers across {dimension}",
            f"Compare the operating characteristics of {insight.get('top')} and {insight.get('bottom')} "
            f"to determine whether the leading pattern can be responsibly replicated. Reason: the detected "
            f"{insight.get('measure')} contribution differs materially across groups.",
            "HIGH" if insight.get("share", 0) >= 40 else "MEDIUM")
    if kind == "unusual":
        return _item(
            f"Review unusual {insight.get('measure', 'numeric')} values",
            "Validate flagged records against source context before retaining, correcting, or excluding them. "
            "Reason: the IQR rule identifies statistical rarity, not data errors.", "MEDIUM")
    if kind == "negative":
        return _item(f"Validate negative {insight.get('measure', 'measure')} records",
            "Determine whether negative values represent valid adjustments, reversals, or data issues before analysis. "
            f"Reason: {insight.get('count', 0):,} negative records were detected.", "HIGH")
    if kind == "trend":
        direction = insight.get("direction")
        action = ("Assess capacity and resource implications" if direction == "upward"
                  else "Investigate the factors associated with the decline")
        return _item(action,
            f"Review period-level drivers and prepare scenarios. Reason: the observed measure has a {direction} fitted direction.",
            "MEDIUM")
    return _item("Investigate the supporting evidence",
                 "Review the underlying records and validate the finding before taking operational action.",
                 insight.get("priority", "MEDIUM"))


def generate_recommendations(insight_context: dict, *legacy) -> list[dict]:
    """Generate numbered actions from a complete context (legacy arguments remain accepted)."""
    if legacy:
        insights, risks, trend, customer = insight_context, legacy[0], legacy[1], legacy[2]
    else:
        insights = insight_context.get("insights", [])
        risks = insight_context.get("risks", [])
        trend = insight_context.get("trend")
        customer = insight_context.get("customer")
    result = []
    if risks:
        result.append(_item("Resolve the highest-priority supported risk",
            "Inspect the affected records, quantify their decision impact, and document the chosen treatment. "
            f"Reason: {risks[0]['title'].lower()} is the strongest current risk signal.", "HIGH"))
    if insights:
        result.append(generate_action_from_insight(insights[0]))
    if customer and customer["at_risk"]:
        result.append(_item("Prioritize entity retention",
            f"Review the {customer['at_risk']:,} at-risk or lost entities and identify supported re-engagement options. "
            "Reason: recency and activity patterns place these entities in risk-oriented segments.", "HIGH"))
    if trend and trend["volatility"] == "high":
        result.append(_item("Plan for observed variability",
            "Use scenario ranges and monitor the measure each period. Reason: historical variation is high.",
            "MEDIUM"))
    return result or [_item("Continue monitoring",
        "No material risk signal is currently strong enough for a targeted intervention.", "LOW", "✓")]


def generate_ai_insight_context(df: pd.DataFrame, session_state: Any) -> dict:
    """Build the page's reusable analysis context without assuming a domain."""
    dataset = generate_dataset_summary(df)
    quality = generate_quality_summary(df)
    insights = generate_business_insights(df)
    trend = generate_trend_summary(df)
    fields = detect_dashboard_fields(df)
    measure = fields.get("primary_measure")
    if measure:
        values = pd.to_numeric(df[measure], errors="coerce")
        negative_count = int((values < 0).sum())
        if negative_count:
            insights.append(_item("Negative values require contextual review",
                f"{negative_count:,} records contain negative {measure} values. Their validity and business meaning should be verified.",
                "HIGH", "−") | {"kind": "negative", "measure": measure, "count": negative_count})
    if trend and trend["direction"] in {"upward", "downward"}:
        insights.append(_item(f"{trend['label'].title()} detected",
            trend["text"], "MEDIUM", "↗" if trend["direction"] == "upward" else "↘")
            | {"kind": "trend", "direction": trend["direction"]})
    customer = generate_customer_summary(df)
    model = generate_model_summary(session_state)
    forecast = generate_forecast_summary(session_state)
    risks = generate_risk_analysis(df, quality, trend, customer, model, forecast)
    context = {"dataset": dataset, "quality": quality, "insights": insights, "trend": trend,
               "customer": customer, "model": model, "forecast": forecast, "risks": risks}
    context["recommendations"] = generate_recommendations(context)
    context["executive"] = generate_executive_summary(dataset, quality, insights, risks)
    return context


def generate_executive_summary(dataset, quality, insights, risks) -> str:
    text = f"{dataset['text']} Overall data quality is {quality['label'].lower()} ({quality['score']}/100)."
    if insights: text += f" The clearest finding is: {insights[0]['description']}"
    if risks: text += f" The primary risk is {risks[0]['title'].lower()}."
    return text


def build_insight_report(sections: dict) -> str:
    lines = ["# InsightAI — AI Insight Report", ""]
    for title, content in sections.items():
        if not content: continue
        lines += [f"## {title}", ""]
        if isinstance(content, str): lines += [content, ""]
        elif isinstance(content, list):
            lines += [f"- **{x['title']}** [{x['priority']}]: {x['description']}" for x in content] + [""]
        elif isinstance(content, dict):
            lines += [str(content.get("text") or content.get("explanation") or content), ""]
    return "\n".join(lines)


def markdown_to_pdf(text: str) -> bytes:
    clean = re.sub(r"[#*_`]", "", text).encode("latin-1", "replace").decode("latin-1")
    wrapped = []
    for paragraph in clean.splitlines():
        words, line = paragraph.split(), ""
        for word in words:
            if len(line) + len(word) + 1 > 92: wrapped.append(line); line = word
            else: line = f"{line} {word}".strip()
        wrapped.append(line)
    pages = [wrapped[i:i+48] for i in range(0, len(wrapped), 48)] or [[]]
    objects = [b"", b"<< /Type /Catalog /Pages 2 0 R >>", b"",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    page_ids, content_ids = [], []
    for page in pages:
        page_ids.append(len(objects)); objects.append(b"")
        content_ids.append(len(objects))
        commands = " ".join(f"({line.replace(chr(92),'').replace('(','[').replace(')',']')}) Tj T*" for line in page)
        payload = f"BT /F1 10 Tf 45 790 Td 14 TL {commands} ET".encode("latin-1", "replace")
        objects.append(f"<< /Length {len(payload)} >>\nstream\n".encode() + payload + b"\nendstream")
    objects[2] = f"<< /Type /Pages /Kids [{' '.join(f'{i} 0 R' for i in page_ids)}] /Count {len(page_ids)} >>".encode()
    for pid, cid in zip(page_ids, content_ids):
        objects[pid] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] "
                        f"/Resources << /Font << /F1 4 0 R >> >> /Contents {cid} 0 R >>").encode()
    output, offsets = bytearray(b"%PDF-1.4\n"), [0]
    for i, obj in enumerate(objects[1:], 1):
        offsets.append(len(output)); output += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(output); output += f"xref\n0 {len(objects)}\n0000000000 65535 f \n".encode()
    output += b"".join(f"{x:010d} 00000 n \n".encode() for x in offsets[1:])
    output += f"trailer << /Size {len(objects)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return bytes(output)
