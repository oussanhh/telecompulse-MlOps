"""
TelecomPulse Morocco — Baseline forecasting models.

Three baselines, all returning arrays of predictions:
  - NaiveLast      : predict the last seen value
  - NaiveSeasonal  : predict the value from the same quarter one year ago
  - LinearTrend    : fit a linear regression on the numeric time index
"""

import logging
from typing import Protocol

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

logger = logging.getLogger(__name__)


class BaselineModel(Protocol):
    name: str
    def fit(self, X_train: pd.DataFrame, y_train: pd.Series) -> "BaselineModel": ...
    def predict(self, X: pd.DataFrame) -> np.ndarray: ...


class NaiveLast:
    """Predict the last value from training for every future step."""
    name = "naive_last"

    def __init__(self):
        self._last_value: float = np.nan

    def fit(self, X_train: pd.DataFrame, y_train: pd.Series) -> "NaiveLast":
        self._last_value = float(y_train.iloc[-1])
        logger.debug("NaiveLast fitted: last_value=%.4f", self._last_value)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return np.full(len(X), self._last_value)


class NaiveSeasonal:
    """
    Predict using the lag-4 feature (same quarter, one year ago).
    Requires 'y_lag_4' column in the feature set.
    """
    name = "naive_seasonal"

    def fit(self, X_train: pd.DataFrame, y_train: pd.Series) -> "NaiveSeasonal":
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        if "y_lag_4" not in X.columns:
            raise ValueError("NaiveSeasonal requires 'y_lag_4' feature column")
        return X["y_lag_4"].values.astype(float)


class LinearTrend:
    """Linear regression on the numeric time index 't'."""
    name = "linear_trend"

    def __init__(self):
        self._model = LinearRegression()

    def fit(self, X_train: pd.DataFrame, y_train: pd.Series) -> "LinearTrend":
        if "t" not in X_train.columns:
            raise ValueError("LinearTrend requires 't' (numeric time index) feature")
        self._model.fit(X_train[["t"]], y_train)
        logger.debug(
            "LinearTrend fitted: coef=%.4f, intercept=%.4f",
            self._model.coef_[0], self._model.intercept_
        )
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return self._model.predict(X[["t"]])


def get_all_baselines() -> list:
    return [NaiveLast(), NaiveSeasonal(), LinearTrend()]
