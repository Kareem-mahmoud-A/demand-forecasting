"""Forecasters, from the dumbest baseline to a boosted model.

They are deliberately of different families, because the question this project
asks is not "which model wins" but "does the winner still win once the forecast
has to drive a stock decision".
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor


def naive_last(history: pd.DataFrame, horizon: int = 1) -> np.ndarray:
    return history.iloc[-1].to_numpy()


def moving_average(history: pd.DataFrame, window: int = 4) -> np.ndarray:
    return history.iloc[-window:].mean().to_numpy()


def seasonal_naive(history: pd.DataFrame, lag: int = 52) -> np.ndarray:
    if len(history) < lag:
        return history.mean().to_numpy()
    return history.iloc[-lag].to_numpy()


def croston(history: pd.DataFrame, alpha: float = 0.1) -> np.ndarray:
    """Croston's method: smooth the size of a sale and the gap between sales
    separately, then divide. Built for series that are mostly zero."""
    values = history.to_numpy(dtype=float)
    n_skus = values.shape[1]
    size = np.zeros(n_skus)
    interval = np.ones(n_skus)
    started = np.zeros(n_skus, dtype=bool)
    for row in values:
        nonzero = row > 0
        first = nonzero & ~started
        size[first] = row[first]
        started |= first
        update = nonzero & started & ~first
        size[update] = alpha * row[update] + (1 - alpha) * size[update]
        interval[update] = alpha * 1 + (1 - alpha) * interval[update]
        interval[~nonzero & started] = alpha * 1 + (1 - alpha) * interval[~nonzero & started] + 0
    interval[interval < 1] = 1
    return np.where(started, size / interval, 0.0)


def lag_features(wide: pd.DataFrame, lags=(1, 2, 3, 4, 8, 52)):
    """Supervised frame: every SKU-week row with its own lags, no future values."""
    columns = {f"lag_{lag}": wide.shift(lag).stack() for lag in lags}
    frame = pd.DataFrame(columns)
    frame["mean_4"] = wide.shift(1).rolling(4).mean().stack()
    frame["mean_13"] = wide.shift(1).rolling(13).mean().stack()
    frame["std_13"] = wide.shift(1).rolling(13).std().stack()
    frame["nonzero_13"] = (wide.shift(1) > 0).rolling(13).mean().stack()
    weeks = frame.index.get_level_values(0)
    week_of_year = weeks.isocalendar().week.to_numpy()
    frame["sin"] = np.sin(2 * np.pi * week_of_year / 52)
    frame["cos"] = np.cos(2 * np.pi * week_of_year / 52)
    target = wide.stack().rename("units")
    joined = frame.join(target).dropna()
    return joined.drop(columns=["units"]), joined["units"]


def fit_boosted(train_wide: pd.DataFrame, seed: int = 0) -> HistGradientBoostingRegressor:
    features, target = lag_features(train_wide)
    model = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, max_leaf_nodes=31,
                                          min_samples_leaf=20, random_state=seed)
    model.fit(features.to_numpy(), target.to_numpy())
    return model


def predict_boosted(model, history: pd.DataFrame) -> np.ndarray:
    features, _ = lag_features(history)
    latest = history.index[-1]
    rows = features.xs(latest, level=0)
    return np.clip(model.predict(rows.to_numpy()), 0, None)
