"""Tests for the arithmetic that would otherwise be quietly wrong."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis.backtest_adaptive import cost_of, residuals  # noqa: E402
from demand import models  # noqa: E402


def test_wape_is_zero_for_a_perfect_forecast_and_one_for_zero():
    from analysis.backtest import wape
    assert wape([1, 2, 3], [1, 2, 3]) == 0
    assert wape([1, 2, 3], [0, 0, 0]) == pytest.approx(1.0)
    # a SKU with no demand cannot flatter the score
    assert wape([0, 10], [0, 0]) == pytest.approx(1.0)


def test_moving_average_uses_only_the_window_it_is_given():
    history = pd.DataFrame({"a": [1.0, 2.0, 3.0, 4.0, 5.0], "b": [0.0, 0.0, 0.0, 0.0, 6.0]})
    assert models.moving_average(history, 2).tolist() == [4.5, 3.0]
    assert models.naive_last(history).tolist() == [5.0, 6.0]


def test_croston_stays_zero_when_nothing_sells():
    history = pd.DataFrame({"a": [0.0] * 30, "b": [5.0] + [0.0] * 29})
    forecast = models.croston(history)
    assert forecast[0] == 0.0
    assert forecast[1] > 0.0


def test_policy_accounting():
    # order covers lead-time demand plus a buffer; holding is charged on excess,
    # the stockout penalty on shortfall
    predicted = np.array([10.0, 10.0])
    sigma = np.array([0.0, 0.0])
    actual = np.array([8.0, 14.0])
    cost = cost_of(predicted, sigma, actual)
    # lead 2: order 20 for each SKU. Excess is 12 on the first and 6 on the
    # second, so holding is 0.15 * 18 and there is no shortfall.
    assert cost == pytest.approx(0.15 * 18)
    # one SKU, forecast 14 a week, lead 2: order 28 against demand 14, so 14 units
    # of excess and no shortfall
    assert cost_of(np.array([14.0]), np.array([0.0]), np.array([14.0])) == pytest.approx(0.15 * 14)


def test_residuals_only_use_the_past():
    history = pd.DataFrame({"a": np.arange(1, 30, dtype=float)})
    short = history.iloc[:20]
    full = history.iloc[:25]
    assert len(residuals("last_week", short)) == 1
    assert residuals("last_week", short).iloc[0] == pytest.approx(residuals("last_week", full).iloc[0])
