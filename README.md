# Demand forecasting and stock policy

**Live: https://kareem-mahmoud-a.github.io/demand-forecasting/**

What a better demand forecast is actually worth. Two years of a UK online wholesaler, 3,983 products, a
rolling-origin backtest, and a stock policy that decides whether any forecast improvement reaches the
balance sheet.

## The question

Forecast projects usually stop at "the model improved WAPE by four points". A buyer does not buy WAPE.
Three questions, and only the first is a forecasting question:

1. How well can weekly SKU demand be forecast on data the model has not seen?
2. Does the choice of model survive being scored at a different grain?
3. What is a better forecast worth once it has to drive an order quantity?

## The finding

**A better forecast is worth 2.4% of stock cost if the policy ignores it, and 10.6% if the policy uses
it.** The lever is neither the model nor the policy on its own, it is the coupling between them: a
better model earns a smaller safety buffer as well as a better point estimate, and a policy that keeps
its buffer fixed throws that half of the improvement away.

| Model | SKU WAPE | Family WAPE | Cost, buffer fixed | Cost, buffer from its own error |
| --- | ---: | ---: | ---: | ---: |
| Moving average, 4 weeks | 0.671 | 0.460 | £1,176,003 | £1,093,840 |
| Last week | 0.772 | 0.541 | £1,205,397 | £1,223,516 |
| Croston | 1.115 | 0.782 | £1,409,725 | £1,410,019 |
| Seasonal naive, 52 weeks | 1.231 | 0.843 | £1,350,269 | £1,663,486 |

The seasonal-naive row is the same point from the other direction: its residuals are large, so an
adaptive policy buys a bigger buffer to cover them, and the model's badness is charged twice.

Three supporting findings, all measured:

- **More model is not more forecast.** A four-week moving average beats gradient boosting at SKU level
  (0.671 against 0.712) on a catalogue where 54.7% of product-weeks are zero.
- **Croston loses here.** The textbook method for intermittent demand scores 1.115, worse than simply
  repeating last week (0.772). The catalogue is lumpy wholesale baskets rather than sparse demand, and
  smoothing the size and interval of each sale throws away exactly the baskets that matter.
- **Grain is a product decision.** Family-level error is 0.460 against 0.671 at SKU level, but the model
  that wins at family level (a family forecast split down to SKUs) does not win at SKU level. "Most
  accurate" means nothing without naming the grain.

Returns are 4.2% of sold units (481,311 against 11,385,792). They are counted and kept out of demand
rather than netted into it: a return is a different event from a sale, and netting them hides both.

## Method

- **Rolling origin, thirteen weekly forecasts, one week ahead, refit at every origin.** Every origin
  uses only the weeks before it. Nothing sees the future.
- **WAPE, not MAPE.** WAPE is absolute error over absolute demand, so a product with no sales cannot
  flatter the score. The site also reports WAPE over selling weeks only, because the gap between the two
  is the size of the flattery that ignoring zeros buys.
- **A dense panel.** Every product in scope gets every week, and a week with no invoice is a real zero,
  not a missing value.
- **The policy is stated, not implied.** Order up to forecast lead-time demand plus a safety buffer of z
  standard deviations of the model's error, reviewed weekly. Lead time, service level, holding cost and
  stockout penalty are controls the reader moves, all labelled assumed.

## Why this dataset, and the reversal it required

UCI Online Retail II, CC BY 4.0, published by the UCI Machine Learning Repository. The datasets usually
used for this problem (M5, Favorita, Rossmann) are competition data whose terms do not allow
redistribution in a public repository, and none of them carries stock levels or lead times either, so the
inventory half would be a scenario regardless. CC BY 4.0 means the whole pipeline can be published and
re-run.

**The reversal.** Earlier in this portfolio's planning I argued that demand forecasting should be built
last, because without stock, lead times and costs the optimisation half becomes a scenario with invented
parameters, which collides with the rule against invented data. That reasoning has not changed, and this
file has no inventory and no lead times either. What changed is that the previous project proved the
stated-assumption pattern works when every parameter is a labelled control and every conclusion is
conditional. So the inventory half is a scenario, it is labelled as one on every page that uses it, and
the project's value is the forecast evidence plus the demonstration that the forecast is the smaller
lever. Anyone who reads both projects will see the contradiction, so it is written down here rather than
left to be noticed.

## Reproduce it

```bash
python3 ingest/load.py                # xlsx to parquet, hash recorded      (~60 s)
python3 analysis/diagnostics.py       # intermittency, returns, aggregation, first cost pass
python3 analysis/backtest.py          # rolling-origin backtest, fixed buffer  (~20 s)
python3 analysis/backtest_adaptive.py # same backtest, buffer from each model's error
python3 analysis/export_json.py       # write web/public/data/*.json
cd web && npm install && npm run build
```

Python 3.10 with pandas, numpy, scikit-learn, openpyxl, pyarrow.

## What is tested

`pytest` covers the arithmetic that would otherwise be quietly wrong: WAPE is zero for a perfect
forecast and one for a zero forecast, a product with no demand cannot flatter the score, the moving
average uses only the window it is given, Croston stays at zero when nothing sells, the policy charges
holding on excess and the penalty on shortfall, and a model's residual scale at an origin depends only on
weeks before it.

Two of those tests failed the first time, and both times the test was right and I was wrong: my expected
policy costs forgot that an order covers lead-time demand, so a two-week lead means ordering twice the
weekly forecast. The tests caught the author, not the code, which is the more useful thing for a reader
to know.

## Layout

```
ingest/        xlsx to parquet, hash and sheet counts in a manifest
demand/        panel construction, forecasters, policy arithmetic
analysis/      diagnostics, backtest, adaptive backtest, JSON export
web/           React site, five pages, consumes @kareem/portfolio-ui
docs/          decisions
```

The interface uses [portfolio-ui](https://github.com/Kareem-mahmoud-A/portfolio-ui), the shared design
system across the portfolio, pinned at v1.0.2. Currency here is GBP, formatted locally because the shared
helper is Brazilian.

## Licence

Code: MIT. Data: CC BY 4.0, UCI Machine Learning Repository, dataset 502. See [DATA_LICENCE.md](DATA_LICENCE.md).
