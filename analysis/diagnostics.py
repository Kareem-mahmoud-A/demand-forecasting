"""Evidence for what this project should lead with.

Four candidate headlines, measured rather than assumed:
  1. intermittency: how often a SKU-week is zero
  2. returns: how much of demand is cancelled afterwards
  3. aggregation: SKU-level against family-level accuracy
  4. accuracy to cost: does a better forecast move the stock decision
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from demand.data import weekly_panel  # noqa: E402

OUT = ROOT / "analysis" / "results"


def wape(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    denominator = np.abs(actual).sum()
    return float(np.abs(actual - predicted).sum() / denominator) if denominator else float("nan")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    long, returns, info = weekly_panel()
    weeks = np.sort(long.week.unique())
    holdout = weeks[-13:]

    wide = long.pivot(index="week", columns="sku", values="units").fillna(0).astype("float64")
    train = wide.loc[wide.index < holdout[0]]
    test = wide.loc[wide.index.isin(holdout)]

    report = {"info": info}

    nonzero = (wide > 0).mean()
    report["intermittency"] = {
        "share_zero_cells": float((wide == 0).to_numpy().mean()),
        "median_nonzero_weeks": float(nonzero.median()),
        "skus_zero_more_than_half": int((nonzero < 0.5).sum()),
        "skus_in_scope": int(wide.shape[1]),
    }

    report["returns"] = {
        "sales_units": float(wide.sum().sum()),
        "returned_units": float(returns.returned_units.sum()),
        "returned_share_of_sales": float(returns.returned_units.sum() / wide.sum().sum()),
    }

    sku_naive = wide.shift(1).fillna(0).loc[holdout]
    sku_seasonal = wide.shift(52).fillna(wide.mean()).loc[holdout]
    sku_rows = {
        "last_week": wape(test.to_numpy().ravel(), sku_naive.to_numpy().ravel()),
        "same_week_last_year": wape(test.to_numpy().ravel(), sku_seasonal.to_numpy().ravel()),
    }

    descriptions = long.drop_duplicates("sku").set_index("sku")["description"].fillna("unknown")
    family = descriptions.str.split().str[0].str.upper()
    by_family = wide.T.groupby(family).sum().T
    family_test = by_family.loc[by_family.index.isin(holdout)]
    family_rows = {
        "last_week": wape(family_test.to_numpy().ravel(), by_family.shift(1).fillna(0).loc[holdout].to_numpy().ravel()),
        "same_week_last_year": wape(family_test.to_numpy().ravel(), by_family.shift(52).fillna(by_family.mean()).loc[holdout].to_numpy().ravel()),
    }
    report["aggregation"] = {"sku": sku_rows, "family": family_rows,
                             "families": int(by_family.shape[1]), "sku_count": int(wide.shape[1])}

    lead, z, holding, penalty = 2, 1.65, 0.15, 1.0
    def policy_cost(forecast_frame):
        total = 0.0
        for week in holdout:
            if week not in forecast_frame.index:
                continue
            demand = test.loc[week]
            forecast = forecast_frame.loc[week].clip(lower=0)
            residual = train.sub(forecast, axis=1).iloc[-26:]
            sigma = residual.std().fillna(0)
            order = (forecast * lead + z * sigma * np.sqrt(lead)).clip(lower=0)
            total += float(holding * (order - demand).clip(lower=0).sum()
                           + penalty * (demand - order).clip(lower=0).sum())
        return total

    naive_cost = policy_cost(wide.shift(1).fillna(0))
    seasonal_cost = policy_cost(wide.shift(52).fillna(wide.mean()))
    perfect = policy_cost(test)
    report["cost"] = {
        "assumptions": {"lead_weeks": lead, "service_z": z, "holding_per_unit_week": holding,
                        "stockout_penalty_per_unit": penalty},
        "naive_cost": naive_cost, "seasonal_cost": seasonal_cost, "perfect_foresight_cost": perfect,
        "naive_vs_seasonal": (naive_cost - seasonal_cost) / naive_cost if naive_cost else None,
        "headroom_used": (naive_cost - seasonal_cost) / (naive_cost - perfect) if naive_cost > perfect else None,
    }

    (OUT / "diagnostics.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "info"}, indent=2))
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
