"""Build the weekly SKU panel the whole project works from.

Decisions that matter, all of them visible on the site:

* Demand is the units sold on non-cancellation lines. Cancellation lines carry
  negative quantities and a C-prefixed invoice; they are counted separately as
  returns, never netted into demand, because a return is a different event from
  a sale and netting them hides both.
* Non-product stock codes (postage, bank charges, discounts, manual entries) are
  excluded by their known codes, not by a price or quantity heuristic.
* A SKU-week with no invoice is a real zero, not a missing value. The panel is
  dense: every SKU in scope gets every week in range.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

NON_PRODUCT = {
    "POST", "DOT", "M", "S", "BANK CHARGES", "B", "CRUK", "PADS", "AMAZONFEE",
    "DCGS0003", "DCGS0005", "DCGS0006", "DCGS0007", "DCGSSBOY", "DCGSSGIRL",
    "GIFT", "SP1002", "C2", "C3", "D", "TEST001", "TEST002", "ADJUST", "ADJUST2",
    "BANK", "BANKCHARGES", "CARRIAGE", "DOTCOM", "SP", "SP1000",
}
MIN_WEEKS = 40
MIN_UNITS_PER_WEEK = 0.5


def load_raw() -> pd.DataFrame:
    frames = [pd.read_parquet(path) for path in sorted(PROCESSED.glob("retail_*.parquet"))]
    return pd.concat(frames, ignore_index=True)


def weekly_panel(min_weeks: int = MIN_WEEKS):
    raw = load_raw()
    raw["week"] = raw["InvoiceDate"].dt.to_period("W-SUN").dt.start_time

    sales = raw[(~raw["is_cancellation"]) & (raw["Quantity"] > 0) & (raw["Price"] > 0)]
    sales = sales[~sales["StockCode"].isin(NON_PRODUCT)]
    product = sales[sales["StockCode"].str.match(r"^\d{5}[A-Za-z]{0,3}$", na=False)]
    product = product[product["Description"].notna()]

    units = (product.groupby(["StockCode", "week"], as_index=False)
             .agg(units=("Quantity", "sum"), revenue=("line_revenue", "sum"),
                  invoices=("Invoice", "nunique")))
    units["units"] = units["units"].astype("float64")
    description = (product.groupby("StockCode")["Description"]
                   .agg(lambda values: values.mode().iat[0] if not values.mode().empty else ""))

    weeks = pd.date_range(units["week"].min(), units["week"].max(), freq="7D")
    panel = (units.pivot_table(index="StockCode", columns="week", values="units",
                               aggfunc="sum", fill_value=0)
             .reindex(columns=weeks, fill_value=0))
    counts = panel.notna().sum(axis=1)
    totals = panel.sum(axis=1)
    keep = panel.index[(counts >= min_weeks) & (totals / len(weeks) >= MIN_UNITS_PER_WEEK)]
    panel = panel.loc[keep]

    long = (panel.reset_index().melt(id_vars="StockCode", var_name="week", value_name="units")
            .rename(columns={"StockCode": "sku"}))
    long["week"] = pd.to_datetime(long["week"])
    long = long.merge(description.rename("description"), left_on="sku", right_index=True, how="left")
    long = long.sort_values(["sku", "week"]).reset_index(drop=True)

    cancels = raw[raw["is_cancellation"] & raw["StockCode"].isin(keep)]
    returns = (cancels.assign(week=cancels["InvoiceDate"].dt.to_period("W-SUN").dt.start_time)
               .groupby(["StockCode", "week"], as_index=False)
               .agg(returned_units=("Quantity", lambda values: -values.sum())))
    returns = returns.rename(columns={"StockCode": "sku"})

    info = {
        "weeks": int(len(weeks)), "first_week": str(weeks[0].date()), "last_week": str(weeks[-1].date()),
        "skus_in_scope": int(len(panel)), "skus_seen": int(units["StockCode"].nunique()),
        "zero_share": float((panel.to_numpy() == 0).mean()), "rows": int(len(long)),
        "cancellation_lines_all": int(raw["is_cancellation"].sum()),
        "cancelled_units_all": float(-raw.loc[raw["is_cancellation"], "Quantity"].sum()),
    }
    return long, returns, info
