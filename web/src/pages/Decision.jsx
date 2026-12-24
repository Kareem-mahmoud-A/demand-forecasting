import React, { useState } from "react";
import { PageShell, ChartFrame, DataTable, KpiCard, BarList, percent } from "@kareem/portfolio-ui";
import { gbp } from "../lib/money.js";

const LABELS = {
  moving_average_4: "Moving average, 4 weeks",
  last_week: "Last week",
  croston: "Croston",
  seasonal_52: "Seasonal naive, 52 weeks",
};
const Z_LABELS = { 1: "84%", 1.28: "90%", 1.65: "95%", 2.05: "98%" };

export default function Decision({ decision }) {
  const [regime, setRegime] = useState("fixed");
  const [lead, setLead] = useState(2);
  const [z, setZ] = useState(1.65);

  const lookup = (name, regimeName, leadWeeks, zValue) => {
    const row = decision.grid.find((item) => item.model === name && item.regime === regimeName
      && item.lead === leadWeeks && Math.abs(item.z - zValue) < 1e-9);
    return row ? row.cost : null;
  };

  const models = ["moving_average_4", "last_week", "croston", "seasonal_52"];
  const rows = models.map((name) => ({ id: name, label: LABELS[name], cost: lookup(name, regime, lead, z) }))
    .filter((row) => row.cost !== null)
    .sort((a, b) => a.cost - b.cost);

  const best = rows[0];
  const worst = rows[rows.length - 1];
  const average = lookup("moving_average_4", regime, lead, z);
  const lastWeek = lookup("last_week", regime, lead, z);
  const value = lastWeek ? (lastWeek - average) / lastWeek : 0;

  const other = regime === "fixed" ? "adaptive" : "fixed";
  const otherLast = lookup("last_week", other, lead, z);
  const otherAverage = lookup("moving_average_4", other, lead, z);
  const otherValue = otherLast ? (otherLast - otherAverage) / otherLast : 0;

  return (
    <PageShell
      eyebrow="Stock policy"
      title="The forecast is only worth what the policy lets it be worth"
      subtitle="A weekly order-up-to policy on the same forecasts. The buffer can be held identical across models, which tests the point forecast alone, or set from each model's own error, which is what a planner would actually do. The gap between the two is the finding, so it is a control rather than a paragraph."
      badge={`${decision.assumptions.residual_weeks}-week residual window`}
      filters={
        <div className="control-row">
          <div className="field">
            <label>Safety stock</label>
            <div className="segmented">
              <button type="button" aria-pressed={regime === "fixed"} onClick={() => setRegime("fixed")}>Held identical</button>
              <button type="button" aria-pressed={regime === "adaptive"} onClick={() => setRegime("adaptive")}>From each model's error</button>
            </div>
          </div>
          <div className="field">
            <label>Lead time</label>
            <div className="segmented">
              {[1, 2, 3, 4].map((weeks) => (
                <button key={weeks} type="button" aria-pressed={lead === weeks} onClick={() => setLead(weeks)}>{weeks}w</button>
              ))}
            </div>
          </div>
          <div className="field">
            <label>Service level</label>
            <div className="segmented">
              {[1, 1.28, 1.65, 2.05].map((option) => (
                <button key={option} type="button" aria-pressed={Math.abs(z - option) < 1e-9} onClick={() => setZ(option)}>{Z_LABELS[option]}</button>
              ))}
            </div>
          </div>
        </div>
      }
    >
      <p className="assumption-note">
        Policy: order up to forecast demand over the lead time plus a safety buffer of z standard deviations of
        the model's error, reviewed weekly. Holding cost {gbp(decision.assumptions.holding_per_unit_week)} per
        unit per week and stockout penalty {gbp(decision.assumptions.stockout_penalty_per_unit)} per unit are
        both assumed. The two regimes differ only in whose error sets the buffer: one naive residual scale shared
        by every model, or each model's own one-step errors over the {decision.assumptions.residual_weeks} weeks
        before each origin.
      </p>

      <div className="kpi-grid">
        <KpiCard label="Value of the better forecast" value={percent(100 * value)}
                 hint={`Moving average over last week, buffer ${regime === "fixed" ? "held identical" : "from each model's error"}`} />
        <KpiCard label="Same gap, other regime" value={percent(100 * otherValue)}
                 hint={`If the buffer were ${other === "fixed" ? "held identical" : "set from each model's error"}`} />
        <KpiCard label="Best model here" value={LABELS[best.id]} hint="Lowest cost at these settings" />
        <KpiCard label="Spread across models" value={percent(100 * (worst.cost - best.cost) / worst.cost)}
                 hint="Between the best and the worst at these settings" />
      </div>

      <section className="section">
        <ChartFrame title="Cost by model at these settings"
                    note="Summed across the thirteen weekly origins. The ordering moves with the regime, which is the coupling this page is about."
                    height="auto">
          <BarList rows={rows.map((row) => ({ label: row.label, value: row.cost }))}
                   valueFormat={(value) => gbp(value)} />
        </ChartFrame>
      </section>

      <div className="grid-2">
        <ChartFrame title="Every setting, both regimes" note="Moving average against last week at each lead time and service level. The columns are the value of the better forecast, and they are not the same size." height="auto">
          <DataTable
            columns={[
              { key: "setting", label: "Lead · service" },
              { key: "fixed", label: "Buffer fixed", align: "right" },
              { key: "adaptive", label: "Buffer adaptive", align: "right" },
            ]}
            rows={[1, 2, 3, 4].flatMap((weeks) => [1, 1.28, 1.65, 2.05].map((option) => {
              const fixedLast = lookup("last_week", "fixed", weeks, option);
              const fixedAverage = lookup("moving_average_4", "fixed", weeks, option);
              const adaptiveLast = lookup("last_week", "adaptive", weeks, option);
              const adaptiveAverage = lookup("moving_average_4", "adaptive", weeks, option);
              return {
                id: `${weeks}-${option}`,
                setting: `${weeks}w · ${Z_LABELS[option]}`,
                fixed: percent(100 * (fixedLast - fixedAverage) / fixedLast),
                adaptive: percent(100 * (adaptiveLast - adaptiveAverage) / adaptiveLast),
              };
            }))}
          />
        </ChartFrame>
        <ChartFrame title="What the exported default says" note="The same policy in Python with the assumptions written in analysis/backtest_adaptive.py, as a check that the browser and the report agree." height="auto">
          <DataTable
            columns={[
              { key: "item", label: "Run" },
              { key: "value", label: "Value of the forecast", align: "right" },
            ]}
            rows={[
              { id: "fixed", item: "Python, buffer held identical", value: percent(100 * decision.fixedSigmaValue) },
              { id: "adaptive", item: "Python, buffer from each model's error", value: percent(100 * decision.adaptiveSigmaValue) },
              { id: "buffer", item: "Buffer removed by the better model", value: percent(100 * decision.bufferReduction) },
            ]}
          />
        </ChartFrame>
      </div>
    </PageShell>
  );
}
