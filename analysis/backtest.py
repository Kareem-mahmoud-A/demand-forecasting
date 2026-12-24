"""Rolling-origin backtest: forecast one week ahead, thirteen times, refitting each week.

Every origin uses only weeks before it. Nothing here sees the future, and the
holdout is never used for model selection.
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


def wape(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    denominator = np.abs(actual).sum()
    return float(np.abs(actual - predicted).sum() / denominator) if denominator else float("nan")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    long, returns, info = weekly_panel()
    wide = long.pivot(index="week", columns="sku", values="units").fillna(0).astype("float64")
    descriptions = long.drop_duplicates("sku").set_index("sku")["description"].fillna("unknown")
    family = descriptions.str.split().str[1].fillna("unknown").str.upper()
    family = family.where(family.str.len() > 2, descriptions.str.split().str[0].fillna("unknown").str.upper())
    by_family = wide.T.groupby(family).sum().T

    # Safety stock is deliberately identical for every model: the residual scale
    # comes from the naive one-step error, so a cost difference between models
    # can only come from the point forecast, not from a different sigma.
    naive_residual = (wide - wide.shift(1)).iloc[-26:]
    sigma = naive_residual.std().fillna(0.0)
    lead, z, holding, penalty = 2, 1.65, 0.15, 1.0

    origins = wide.index[-HORIZONS:]
    records = []
    prediction_rows = []
    for origin in origins:
        history = wide.loc[wide.index < origin]
        if len(history) < 30:
            continue
        actual = wide.loc[origin]
        family_actual = by_family.loc[origin]
        predictions = {
            "last_week": models.naive_last(history),
            "moving_average_4": models.moving_average(history, 4),
            "seasonal_52": models.seasonal_naive(history, 52),
            "croston": models.croston(history),
        }
        # family forecast, split down to SKUs by each SKU's share of its family
        # over the last four weeks: the aggregation answer to the same question
        family_history = by_family.loc[by_family.index < origin]
        family_forecast = pd.Series(models.moving_average(family_history, 4),
                                    index=family_history.columns)
        share_window = history.iloc[-4:]
        family_of_sku = family.reindex(share_window.columns)
        family_totals = share_window.T.groupby(family_of_sku).transform("sum").T
        weights = (share_window / family_totals.replace(0, np.nan)).fillna(0)
        family_per_sku = family_of_sku.map(family_forecast).astype(float).fillna(0.0)
        # the latest week's within-family shares carry forward to the forecast
        disaggregated = (weights.iloc[-1] * family_per_sku)
        predictions["family_then_split"] = disaggregated.reindex(wide.columns).fillna(0).to_numpy()

        model = models.fit_boosted(history)
        predictions["boosted"] = models.predict_boosted(model, history)

        for name, predicted in predictions.items():
            predicted = np.clip(np.asarray(predicted, dtype=float), 0, None)
            sku_error = wape(actual.to_numpy(), predicted)
            family_pred = pd.Series(predicted, index=wide.columns).T.groupby(family).sum()
            family_error = wape(family_actual.reindex(family_pred.index).to_numpy(), family_pred.to_numpy())
            order = (predicted * lead + z * sigma.to_numpy() * np.sqrt(lead)).clip(min=0)
            cost = float(holding * np.clip(order - actual.to_numpy(), 0, None).sum()
                         + penalty * np.clip(actual.to_numpy() - order, 0, None).sum())
            prediction_rows.append(pd.DataFrame({
                "origin": origin, "model": name, "sku": wide.columns,
                "actual": actual.to_numpy(), "predicted": predicted}))
            nonzero_actual = actual.to_numpy() > 0
            nonzero_wape = wape(actual.to_numpy()[nonzero_actual], predicted[nonzero_actual])
            records.append({"origin": str(origin.date()), "model": name, "sku_wape": sku_error,
                            "family_wape": family_error, "cost": cost,
                            "nonzero_wape": nonzero_wape,
                            "sku_bias": float(predicted.sum() - actual.sum())})
        truth = actual.to_numpy()
        floor_order = (truth * lead + z * sigma.to_numpy() * np.sqrt(lead)).clip(min=0)
        records.append({"origin": str(origin.date()), "model": "perfect_foresight",
                        "sku_wape": 0.0, "family_wape": 0.0,
                        "cost": float(holding * np.clip(floor_order - truth, 0, None).sum()
                                      + penalty * np.clip(truth - floor_order, 0, None).sum()),
                        "nonzero_wape": 0.0, "sku_bias": 0.0})
        print("origin", str(origin.date()), "done")

    pd.concat(prediction_rows, ignore_index=True).to_parquet(OUT / "predictions.parquet", index=False)
    frame = pd.DataFrame(records)
    summary = (frame.groupby("model")
               .agg(sku_wape=("sku_wape", "mean"), family_wape=("family_wape", "mean"),
                    nonzero_wape=("nonzero_wape", "mean"), cost=("cost", "sum"),
                    bias=("sku_bias", "mean"))
               .sort_values("sku_wape"))
    summary.to_csv(OUT / "backtest_summary.csv")
    frame.to_csv(OUT / "backtest_origins.csv", index=False)
    (OUT / "backtest.json").write_text(json.dumps({
        "horizons": int(frame.origin.nunique()),
        "info": info,
        "summary": summary.reset_index().to_dict(orient="records"),
    }, indent=2))
    print(summary.round(4))


if __name__ == "__main__":
    main()
