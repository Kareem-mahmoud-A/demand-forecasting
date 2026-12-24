import React, { useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { PageShell, ChartFrame, DataTable, BarList, KpiCard, axisX, axisY, gridProps } from "@kareem/portfolio-ui";

const LABELS = {
  moving_average_4: "Moving average, 4 weeks",
  family_then_split: "Family forecast, split to SKUs",
  boosted: "Gradient boosting",
  last_week: "Last week",
  croston: "Croston",
  seasonal_52: "Seasonal naive, 52 weeks",
};

export default function Forecast({ overview, backtest }) {
  const [grain, setGrain] = useState("sku");
  const models = overview.models.filter((row) => row.name !== "family_then_split");
  const rows = models.map((row) => ({
    id: row.name,
    label: LABELS[row.name] || row.name,
    value: grain === "sku" ? row.skuWape : row.familyWape,
  })).sort((a, b) => a.value - b.value);

  const chartData = backtest.series.moving_average_4.origin.map((origin, index) => ({
    origin,
    average: backtest.series.moving_average_4.skuWape[index],
    boosted: backtest.series.boosted.skuWape[index],
    lastWeek: backtest.series.last_week.skuWape[index],
  }));

  return (
    <PageShell
      eyebrow="Forecast accuracy"
      title="More model is not more forecast"
      subtitle="Six forecasters, one rolling-origin backtest, thirteen weekly forecasts each, refit at every origin. The ranking is not the one a tool-first write-up would expect: a four-week average wins, gradient boosting comes second, and the textbook method for intermittent demand comes last but one."
      badge={`${backtest.horizons} origins · one week ahead`}
      filters={
        <div className="control-row">
          <div className="field">
            <label>Grain</label>
            <div className="segmented">
              <button type="button" aria-pressed={grain === "sku"} onClick={() => setGrain("sku")}>SKU</button>
              <button type="button" aria-pressed={grain === "family"} onClick={() => setGrain("family")}>Product family</button>
            </div>
          </div>
          <p className="filter-note">
            The same forecasts scored at two grains. The family view is not a tie-breaker: it answers a
            different question, and the models do not rank the same way in it.
          </p>
        </div>
      }
    >
      <div className="kpi-grid">
        <KpiCard label="Best at SKU grain" value="0.671" hint="Four-week moving average, WAPE" />
        <KpiCard label="Gradient boosting" value="0.712" hint="Second, and worse than the average" />
        <KpiCard label="Croston" value="1.115" hint="The textbook answer for intermittent demand, last but one" />
        <KpiCard label="Best at family grain" value="0.458" hint="Family forecast split to SKUs, a different winner" />
      </div>

      <section className="section">
        <ChartFrame title={`WAPE by model at ${grain === "sku" ? "SKU" : "product family"} grain`}
                    note="Lower is better. WAPE is absolute error over absolute demand, so a product that never sells cannot flatter the score."
                    height="auto">
          <BarList rows={rows} valueFormat={(value) => value.toFixed(3)} />
        </ChartFrame>
      </section>

      <section className="section">
        <ChartFrame title="Accuracy origin by origin" note="Each point is one weekly forecast, refit on everything before it. A model that wins on average but swings wildly between origins is harder to trust than one that wins quietly." height={320}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 6, right: 14, bottom: 6, left: 4 }}>
              <CartesianGrid {...gridProps} />
              <XAxis {...axisX} dataKey="origin" tickFormatter={(value) => String(value).slice(5)} />
              <YAxis {...axisY} domain={[0, "auto"]} tickFormatter={(value) => Number(value).toFixed(2)} />
              <Tooltip contentStyle={{ background: "var(--surface-2)", border: "1px solid var(--hairline-strong)", fontSize: 12 }}
                       formatter={(value) => Number(value).toFixed(3)} />
              <Line type="monotone" dataKey="average" name="Moving average, 4 weeks" stroke="var(--accent)" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="boosted" name="Gradient boosting" stroke="var(--series-3)" strokeWidth={1.5} dot={false} />
              <Line type="monotone" dataKey="lastWeek" name="Last week" stroke="var(--series-4)" strokeWidth={1.5} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </ChartFrame>
      </section>

      <section className="section">
        <h2 className="section-title">Why Croston loses here</h2>
        <div className="assumption-note">
          Croston is the right tool when demand arrives as isolated events: it smooths the size of a sale and
          the gap between sales separately, then divides. This catalogue is not that. It is 55% zero cells, but
          the non-zero cells are wholesale baskets of hundreds of units, and smoothing the size of those baskets
          flattens exactly the signal a buyer needs. Croston scores 1.115, worse than simply repeating last week
          (0.772). The method is not wrong; it is being asked a question it was not designed for, and the data
          says so plainly.
        </div>
        <DataTable
          columns={[
            { key: "model", label: "Model" },
            { key: "skuWape", label: "SKU WAPE", align: "right" },
            { key: "nonzeroWape", label: "WAPE on selling weeks", align: "right" },
            { key: "familyWape", label: "Family WAPE", align: "right" },
          ]}
          rows={overview.models.map((row) => ({
            id: row.name,
            model: LABELS[row.name] || row.name,
            skuWape: row.skuWape.toFixed(3),
            nonzeroWape: row.nonzeroWape.toFixed(3),
            familyWape: row.familyWape.toFixed(3),
          }))}
        />
        <p className="section-note" style={{ marginTop: 12 }}>
          The third column drops weeks with no sales, which is the friendliest possible view for a model that
          only has to say how much, not whether. Croston improves there (0.690) and still loses to the average
          (0.637): the problem is not only the zeros.
        </p>
      </section>
    </PageShell>
  );
}
