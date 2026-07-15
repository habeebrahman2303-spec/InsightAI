"""Reusable generic time-series forecasting helpers."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing, Holt, SimpleExpSmoothing

from utils.helpers import profile_dataset, select_default_datetime, select_default_numeric


FREQUENCIES = {
    "Daily": "D",
    "Weekly": "W",
    "Monthly": "ME",
    "Quarterly": "QE",
    "Yearly": "YE",
}
METHODS = (
    "Auto Select",
    "Moving Average",
    "Linear Trend",
    "Exponential Smoothing",
    "Holt Linear Trend",
    "Holt-Winters",
)


def detect_forecast_columns(df: pd.DataFrame) -> dict:
    profile = profile_dataset(df)
    return {
        "date_columns": profile["datetime_columns"],
        "numeric_targets": profile["meaningful_numeric_columns"],
        "default_date": select_default_datetime(df, profile),
        "default_target": select_default_numeric(df, profile),
        "excluded_columns": list(
            dict.fromkeys(
                profile["identifier_columns"]
                + profile["geo_code_columns"]
                + profile["phone_columns"]
            )
        ),
    }


def default_aggregation(target_col: str | None) -> str:
    if target_col is None:
        return "Count"
    name = target_col.lower()
    if any(token in name for token in ("score", "rating", "temperature", "rate", "ratio", "average", "mean")):
        return "Mean"
    if any(token in name for token in ("sales", "revenue", "amount", "quantity", "units", "volume", "income", "cost", "profit")):
        return "Sum"
    return "Mean"


def prepare_time_series(
    df: pd.DataFrame,
    date_col: str,
    target_col: str | None,
    frequency: str,
    aggregation: str,
) -> pd.DataFrame:
    columns = [date_col] + ([target_col] if target_col else [])
    data = df[columns].copy()
    data[date_col] = pd.to_datetime(data[date_col], errors="coerce")
    data = data.dropna(subset=[date_col]).sort_values(date_col)
    if data.empty:
        return pd.DataFrame(columns=["Date", "Actual"])

    frequency_code = FREQUENCIES.get(frequency, frequency)
    indexed = data.set_index(date_col)
    if aggregation == "Count" or target_col is None:
        values = indexed.resample(frequency_code).size().astype(float)
    else:
        indexed[target_col] = pd.to_numeric(indexed[target_col], errors="coerce")
        indexed = indexed.dropna(subset=[target_col])
        if indexed.empty:
            return pd.DataFrame(columns=["Date", "Actual"])
        aggregation_map = {"Sum": "sum", "Mean": "mean", "Median": "median"}
        values = indexed[target_col].resample(frequency_code).agg(aggregation_map[aggregation])

    if aggregation in {"Sum", "Count"}:
        values = values.fillna(0)
    else:
        values = values.interpolate(limit_direction="both")
    return values.rename("Actual").reset_index().rename(columns={date_col: "Date"})


def detect_trend(series: pd.Series) -> dict:
    values = pd.to_numeric(series, errors="coerce").dropna().to_numpy(dtype=float)
    if len(values) < 4 or np.nanstd(values) == 0:
        return {"detected": False, "direction": "stable", "strength": 0.0, "slope": 0.0}
    x = np.arange(len(values), dtype=float)
    slope = float(np.polyfit(x, values, 1)[0])
    correlation = float(abs(np.corrcoef(x, values)[0, 1]))
    scale = max(float(np.nanmean(np.abs(values))), float(np.nanstd(values)), 1e-9)
    normalized_slope = abs(slope) * len(values) / scale
    detected = correlation >= 0.45 and normalized_slope >= 0.15
    if not detected or normalized_slope < 0.05:
        direction = "stable"
    else:
        direction = "increasing" if slope > 0 else "decreasing"
    return {"detected": detected, "direction": direction, "strength": correlation, "slope": slope}


def _seasonal_period(frequency: str) -> int | None:
    return {"Daily": 7, "Weekly": 52, "Monthly": 12, "Quarterly": 4}.get(frequency)


def detect_seasonality(series: pd.Series, frequency: str = "Monthly") -> dict:
    values = pd.to_numeric(series, errors="coerce").dropna()
    period = _seasonal_period(frequency)
    if period is None or len(values) < period * 2 or values.std() == 0:
        return {"detected": False, "period": period, "strength": 0.0}
    autocorrelation = float(values.autocorr(lag=period))
    detected = bool(pd.notna(autocorrelation) and autocorrelation >= 0.45)
    return {"detected": detected, "period": period, "strength": autocorrelation if pd.notna(autocorrelation) else 0.0}


def select_forecast_method(series: pd.Series, frequency: str = "Monthly") -> tuple[str, str]:
    values = pd.to_numeric(series, errors="coerce").dropna()
    if len(values) < 8:
        return "Moving Average", "The history is small, so a moving average is the most stable baseline."
    seasonality = detect_seasonality(values, frequency)
    if seasonality["detected"]:
        return "Holt-Winters", f"Seasonality was detected at a {seasonality['period']}-period cycle."
    trend = detect_trend(values)
    if trend["detected"]:
        return "Holt Linear Trend", f"A {trend['direction']} trend was detected in the historical series."
    variation = float(values.std() / max(abs(values.mean()), 1e-9))
    if variation <= 0.35:
        return "Exponential Smoothing", "The series is relatively stable, so recent observations receive more weight."
    return "Linear Trend", "No reliable seasonal pattern was found, so a linear trend is used as a fallback."


def _fit_and_forecast(values: pd.Series, method: str, periods: int, frequency: str) -> tuple[np.ndarray, np.ndarray]:
    y = pd.to_numeric(values, errors="coerce").interpolate(limit_direction="both").to_numpy(dtype=float)
    fitted = np.full(len(y), np.nan)
    if method == "Moving Average":
        window = max(2, min(6, len(y) // 3 or 2))
        fitted = pd.Series(y).rolling(window, min_periods=1).mean().shift(1).to_numpy()
        forecast = np.repeat(float(np.mean(y[-window:])), periods)
    elif method == "Linear Trend":
        x = np.arange(len(y), dtype=float)
        slope, intercept = np.polyfit(x, y, 1)
        fitted = intercept + slope * x
        forecast = intercept + slope * np.arange(len(y), len(y) + periods, dtype=float)
    elif method == "Exponential Smoothing":
        model = SimpleExpSmoothing(y, initialization_method="estimated").fit(optimized=True)
        fitted, forecast = np.asarray(model.fittedvalues), np.asarray(model.forecast(periods))
    elif method == "Holt Linear Trend":
        model = Holt(y, damped_trend=True, initialization_method="estimated").fit(optimized=True)
        fitted, forecast = np.asarray(model.fittedvalues), np.asarray(model.forecast(periods))
    elif method == "Holt-Winters":
        seasonal_period = _seasonal_period(frequency)
        if seasonal_period is None or len(y) < seasonal_period * 2:
            raise ValueError("Holt-Winters requires at least two complete seasonal cycles.")
        model = ExponentialSmoothing(
            y,
            trend="add",
            seasonal="add",
            seasonal_periods=seasonal_period,
            initialization_method="estimated",
        ).fit(optimized=True)
        fitted, forecast = np.asarray(model.fittedvalues), np.asarray(model.forecast(periods))
    else:
        raise ValueError(f"Unsupported forecast method: {method}")
    return fitted, np.asarray(forecast, dtype=float)


def forecast_with_method(
    series: pd.DataFrame,
    method: str,
    periods: int,
    frequency: str,
) -> dict:
    if series.empty:
        raise ValueError("No historical observations are available.")
    selected_method, reason = select_forecast_method(series["Actual"], frequency) if method == "Auto Select" else (
        method,
        f"{method} was selected manually.",
    )
    try:
        fitted, forecast = _fit_and_forecast(series["Actual"], selected_method, periods, frequency)
    except Exception:
        selected_method = "Linear Trend" if len(series) >= 3 else "Moving Average"
        reason = f"The requested method could not fit this history, so {selected_method} was used safely."
        fitted, forecast = _fit_and_forecast(series["Actual"], selected_method, periods, frequency)

    actual = series["Actual"].to_numpy(dtype=float)
    residuals = actual - fitted
    residuals = residuals[np.isfinite(residuals)]
    estimated_residual = float(np.std(residuals, ddof=1)) if len(residuals) > 1 else 0.0
    residual_std = max(
        estimated_residual,
        float(np.std(actual)) * 0.05,
        abs(float(np.mean(actual))) * 0.02,
        1e-9,
    )
    widening = np.sqrt(np.arange(1, periods + 1, dtype=float))
    margin = 1.96 * residual_std * widening
    nonnegative = bool(np.nanmin(actual) >= 0)
    if nonnegative:
        forecast = np.maximum(forecast, 0)
    low = forecast - margin
    if nonnegative:
        low = np.maximum(low, 0)
        high = low + (2 * margin)
    else:
        high = forecast + margin

    frequency_code = FREQUENCIES.get(frequency, frequency)
    offset = pd.tseries.frequencies.to_offset(frequency_code)
    future_dates = pd.date_range(series["Date"].iloc[-1] + offset, periods=periods, freq=frequency_code)
    output = pd.DataFrame(
        {
            "Future Date": future_dates,
            "Predicted Value": forecast,
            "Possible Low": low,
            "Possible High": high,
            "Method": selected_method,
        }
    )
    return {"forecast": output, "method": selected_method, "reason": reason, "residual_std": residual_std}


def validate_forecast_model(series: pd.DataFrame, method: str, frequency: str) -> dict | None:
    if len(series) < 12:
        return None
    test_periods = max(3, min(12, len(series) // 5))
    train, test = series.iloc[:-test_periods].copy(), series.iloc[-test_periods:].copy()
    if len(train) < 5:
        return None
    result = forecast_with_method(train, method, test_periods, frequency)
    predicted = result["forecast"]["Predicted Value"].to_numpy(dtype=float)
    actual = test["Actual"].to_numpy(dtype=float)
    errors = actual - predicted
    valid = np.abs(actual) > 1e-12
    return {
        "MAE": float(np.mean(np.abs(errors))),
        "RMSE": float(math.sqrt(np.mean(errors**2))),
        "MAPE": float(np.mean(np.abs(errors[valid] / actual[valid])) * 100) if valid.any() else None,
        "Test Periods": test_periods,
        "Validation Method": result["method"],
    }


def create_forecast_summary(
    series: pd.DataFrame,
    forecast_result: dict,
    date_col: str,
    target_label: str,
    frequency: str,
    validation: dict | None,
) -> dict:
    forecast = forecast_result["forecast"]
    trend = detect_trend(pd.concat([series["Actual"], forecast["Predicted Value"]], ignore_index=True))
    return {
        "date_column": date_col,
        "target": target_label,
        "frequency": frequency,
        "method": forecast_result["method"],
        "reason": forecast_result["reason"],
        "direction": trend["direction"],
        "last_actual": float(series["Actual"].iloc[-1]),
        "next_forecast": float(forecast["Predicted Value"].iloc[0]),
        "average_forecast": float(forecast["Predicted Value"].mean()),
        "forecast_total": float(forecast["Predicted Value"].sum()),
        "validation": validation,
    }
