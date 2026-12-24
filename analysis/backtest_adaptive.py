"""The same backtest, with the safety stock scaled to each model's own error.

The first run held the buffer fixed so that any cost difference came from the
point forecast alone. That is a fair test of the point forecast and an unfair
test of the forecast as a whole: a better model also earns a smaller buffer.
This script runs the second version, and the site shows both.

Residual scale for a model at an origin is measured on the 26 weeks before it,
from that model's own one-step errors, so nothing here sees the future either.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from demand import models  # noqa: E402
from demand.data import weekly_panel  # noqa: E402

OUT = ROOT / "analysis" / "results"
HORIZONS = 13
RESIDUAL_WEEKS = 26
LEAD, Z, HOLDING, PENALTY = 2, 1.65, 0.15, 1.0


def forecast(name: str, history: pd.DataFrame) -> np.ndarray:
    if name == "last_week":
        return models.naive_last(history)
    if name == "moving_average_4":
        return models.moving_average(history, 4)
    if name == "seasonal_52":
        return models.seasonal_naive(history, 52)
    if name == "croston":
        return models.croston(history)
    raise ValueError(name)


def residuals(name: str, history: pd.DataFrame, weeks: int = RESIDUAL_WEEKS) -> pd.Series:
    """One-step errors of this model over the recent past, in-sample on purpose:
    in service you would have exactly these numbers, and no more."""
    errors = []
    for position in range(max(1, len(history) - weeks), len(history)):
        past = history.iloc[:position]
        predicted = np.clip(np.asarray(forecast(name, past), dtype=float), 0, None)
        errors.append(history.iloc[position].to_numpy() - predicted)
    return pd.DataFrame(errors).std().fillna(0.0)


def cost_of(predicted: np.ndarray, sigma: np.ndarray, actual: np.ndarray) -> float:
    order = np.clip(predicted * LEAD + Z * sigma * np.sqrt(LEAD), 0, None)
    return float(HOLDING * np.clip(order - actual, 0, None).sum()
                 + PENALTY * np.clip(actual - order, 0, None).sum())


def main() -> None:
    long, _, info = weekly_panel()
    wide = long.pivot(index="week", columns="sku", values="units").fillna(0).astype("float64")
    names = ["last_week", "moving_average_4", "seasonal_52", "croston"]

    fixed_sigma = (wide - wide.shift(1)).iloc[-26:].std().fillna(0.0).to_numpy()
    records = []
    for origin in wide.index[-HORIZONS:]:
        history = wide.loc[wide.index < origin]
        actual = wide.loc[origin].to_numpy()
        for name in names:
            predicted = np.clip(np.asarray(forecast(name, history), dtype=float), 0, None)
            adaptive_sigma = residuals(name, history).to_numpy()
            records.append({
                "origin": str(origin.date()), "model": name,
                "cost_fixed_sigma": cost_of(predicted, fixed_sigma, actual),
                "cost_adaptive_sigma": cost_of(predicted, adaptive_sigma, actual),
                "buffer_units_fixed": float((Z * fixed_sigma * np.sqrt(LEAD)).sum()),
                "buffer_units_adaptive": float((Z * adaptive_sigma * np.sqrt(LEAD)).sum()),
            })
        print("origin", str(origin.date()), "done")

    grid = []
    for origin in wide.index[-HORIZONS:]:
        history = wide.loc[wide.index < origin]
        actual = wide.loc[origin].to_numpy()
        for name in names:
            predicted = np.clip(np.asarray(forecast(name, history), dtype=float), 0, None)
            adaptive_sigma = residuals(name, history).to_numpy()
            for regime, sigma in (("fixed", fixed_sigma), ("adaptive", adaptive_sigma)):
                for lead in (1, 2, 3, 4):
                    for z_value in (1.0, 1.28, 1.65, 2.05):
                        order = np.clip(predicted * lead + z_value * sigma * np.sqrt(lead), 0, None)
                        grid.append({"model": name, "regime": regime, "lead": lead, "z": z_value,
                                     "cost": float(HOLDING * np.clip(order - actual, 0, None).sum()
                                                   + PENALTY * np.clip(actual - order, 0, None).sum())})
    grid_frame = (pd.DataFrame(grid).groupby(["model", "regime", "lead", "z"], as_index=False)["cost"]
                  .sum())
    grid_frame.to_csv(OUT / "sensitivity_grid.csv", index=False)

    frame = pd.DataFrame(records)
    summary = (frame.groupby("model")
               .agg(cost_fixed=("cost_fixed_sigma", "sum"),
                    cost_adaptive=("cost_adaptive_sigma", "sum"),
                    buffer_fixed=("buffer_units_fixed", "mean"),
                    buffer_adaptive=("buffer_units_adaptive", "mean"))
               .sort_values("cost_adaptive"))
    summary.to_csv(OUT / "adaptive_summary.csv")
    frame.to_csv(OUT / "adaptive_origins.csv", index=False)

    def value_of_model(better: str, worse: str, column: str) -> float:
        return float((summary.loc[worse, column] - summary.loc[better, column]) / summary.loc[worse, column])

    report = {
        "assumptions": {"lead_weeks": LEAD, "service_z": Z, "holding_per_unit_week": HOLDING,
                        "stockout_penalty_per_unit": PENALTY, "residual_weeks": RESIDUAL_WEEKS},
        "summary": summary.reset_index().to_dict(orient="records"),
        "value_of_best_over_naive_fixed": value_of_model("moving_average_4", "last_week", "cost_fixed"),
        "value_of_best_over_naive_adaptive": value_of_model("moving_average_4", "last_week", "cost_adaptive"),
        "grid": grid_frame.to_dict(orient="records"),
        "buffer_reduction_share": float(
            (summary.loc["moving_average_4", "buffer_fixed"] - summary.loc["moving_average_4", "buffer_adaptive"])
            / summary.loc["moving_average_4", "buffer_fixed"]) if summary.loc["moving_average_4", "buffer_fixed"] else None,
    }
    (OUT / "adaptive.json").write_text(json.dumps(report, indent=2))
    print(summary.round(1))
    print(json.dumps({k: v for k, v in report.items() if k != "summary"}, indent=2))


if __name__ == "__main__":
    main()
