"""
TelecomPulse Morocco — Forecasting evaluation metrics.

All metrics operate on actual arrays — no silent NaN dropping.
Caller must pass clean (non-NaN) arrays.
"""

import numpy as np


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Error."""
    return float(np.mean(np.abs(y_true - y_pred)))


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Root Mean Squared Error."""
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def mape(y_true: np.ndarray, y_pred: np.ndarray, eps: float = 1e-8) -> float:
    """
    Mean Absolute Percentage Error.
    Returns np.inf if any y_true is near zero (to avoid division explosion).
    """
    if np.any(np.abs(y_true) < eps):
        return float("inf")
    return float(np.mean(np.abs((y_true - y_pred) / y_true)) * 100)


def smape(y_true: np.ndarray, y_pred: np.ndarray, eps: float = 1e-8) -> float:
    """
    Symmetric Mean Absolute Percentage Error.
    Scale-independent, handles near-zero values better than MAPE.
    """
    denom = (np.abs(y_true) + np.abs(y_pred)) / 2 + eps
    return float(np.mean(np.abs(y_true - y_pred) / denom) * 100)


def r2(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """R² coefficient of determination."""
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    if ss_tot < 1e-12:
        return 0.0
    return float(1 - ss_res / ss_tot)


def compute_all(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Return all metrics as a dict."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    return {
        "mae":   mae(y_true, y_pred),
        "rmse":  rmse(y_true, y_pred),
        "mape":  mape(y_true, y_pred),
        "smape": smape(y_true, y_pred),
        "r2":    r2(y_true, y_pred),
    }
