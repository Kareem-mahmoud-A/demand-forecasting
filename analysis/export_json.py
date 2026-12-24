"""Write the JSON the site renders. One file per page, no server at runtime."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "analysis" / "results"
OUT = ROOT / "web" / "public" / "data"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "data" / "processed" / "manifest.json").read_text())
    diagnostics = json.loads((RESULTS / "diagnostics.json").read_text())
    backtest = json.loads((RESULTS / "backtest.json").read_text())
    adaptive = json.loads((RESULTS / "adaptive.json").read_text())
    origins = pd.read_csv(RESULTS / "backtest_origins.csv")
    adaptive_origins = pd.read_csv(RESULTS / "adaptive_origins.csv")

    fixed = {row["model"]: row for row in backtest["summary"]}
    adaptive_rows = {row["model"]: row for row in adaptive["summary"]}

    overview = {
        "meta": {
            "title": "Demand forecasting and stock policy on Online Retail II",
            "source": manifest["source"],
            "licence": manifest["licence"],
            "url": manifest["url"],
            "sha256": manifest["file"]["sha256"],
            "weeks": diagnostics["info"]["weeks"],
            "firstWeek": diagnostics["info"]["first_week"],
            "lastWeek": diagnostics["info"]["last_week"],
            "skus": diagnostics["info"]["skus_in_scope"],
            "horizons": backtest["horizons"],
        },
        "headline": {
            "fixedSigmaValue": adaptive["value_of_best_over_naive_fixed"],
            "adaptiveSigmaValue": adaptive["value_of_best_over_naive_adaptive"],
            "bufferReduction": adaptive["buffer_reduction_share"],
            "ma4SkuWape": fixed["moving_average_4"]["sku_wape"],
            "boostedSkuWape": fixed["boosted"]["sku_wape"],
            "crostonSkuWape": fixed["croston"]["sku_wape"],
            "lastWeekSkuWape": fixed["last_week"]["sku_wape"],
            "familyWape": fixed["moving_average_4"]["family_wape"],
            "zeroShare": diagnostics["intermittency"]["share_zero_cells"],
            "returnedShare": diagnostics["returns"]["returned_share_of_sales"],
        },
        "models": [
            {"name": name, "skuWape": fixed[name]["sku_wape"], "familyWape": fixed[name]["family_wape"],
             "nonzeroWape": fixed[name]["nonzero_wape"], "costFixed": fixed[name]["cost"],
             "costAdaptive": adaptive_rows[name]["cost_adaptive"] if name in adaptive_rows else None,
             "bufferAdaptive": adaptive_rows[name]["buffer_adaptive"] if name in adaptive_rows else None}
            for name in ["moving_average_4", "family_then_split", "boosted", "last_week", "croston", "seasonal_52"]
        ],
        "returns": diagnostics["returns"],
        "intermittency": diagnostics["intermittency"],
    }

    series = {}
    for model in ["last_week", "moving_average_4", "boosted", "family_then_split", "croston", "seasonal_52"]:
        rows = origins[origins.model == model]
        series[model] = {
            "origin": [str(value) for value in rows.origin],
            "skuWape": [round(float(value), 4) for value in rows.sku_wape],
            "cost": [round(float(value)) for value in rows.cost],
        }
    for model in ["last_week", "moving_average_4", "croston", "seasonal_52"]:
        rows = adaptive_origins[adaptive_origins.model == model]
        series[model]["costAdaptive"] = [round(float(value)) for value in rows.cost_adaptive_sigma]
        series[model]["costFixed"] = [round(float(value)) for value in rows.cost_fixed_sigma]

    (OUT / "overview.json").write_text(json.dumps(overview, indent=1))
    (OUT / "backtest.json").write_text(json.dumps({
        "summary": backtest["summary"], "series": series,
        "horizons": backtest["horizons"],
    }, indent=1))
    (OUT / "decision.json").write_text(json.dumps({
        "assumptions": adaptive["assumptions"],
        "fixedSigmaValue": adaptive["value_of_best_over_naive_fixed"],
        "adaptiveSigmaValue": adaptive["value_of_best_over_naive_adaptive"],
        "bufferReduction": adaptive["buffer_reduction_share"],
        "grid": adaptive["grid"],
        "models": overview["models"],
    }, indent=1))
    (OUT / "data.json").write_text(json.dumps({
        "meta": overview["meta"], "intermittency": overview["intermittency"],
        "returns": overview["returns"], "manifest": manifest,
    }, indent=1))
    print("wrote", ", ".join(sorted(path.name for path in OUT.glob("*.json"))))
    print(json.dumps(overview["headline"], indent=1))


if __name__ == "__main__":
    main()
