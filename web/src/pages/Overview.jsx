import React from "react";
import {
  PageShell, KpiCard, ChartFrame, DataTable, Alert, ContextStrip, CHART_MARGIN, axisX, axisY, gridProps, number, percent,
} from "@kareem/portfolio-ui";
import {
  Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

const LABELS = {
  moving_average_4: "Moving Avg (4w)",
  family_then_split: "Family → SKU",
  boosted: "Gradient Boost",
  last_week: "Last Week",
  croston: "Croston",
  seasonal_52: "Seasonal (52w)",
};

const tooltipStyle = {
  background: "var(--surface)",
  border: "1px solid var(--hairline-strong)",
  borderRadius: 8,
  color: "var(--text)",
  fontSize: 12,
};

export default function Overview({ overview }) {
  const { meta, headline, models } = overview;

  const wapeChartData = models.map((m) => ({
    name: LABELS[m.name] || m.name,
    skuWape: Number((m.skuWape * 100).toFixed(1)),
    familyWape: Number((m.familyWape * 100).toFixed(1)),
  }));

  const policyChartData = models
    .filter((m) => m.costAdaptive)
    .map((m) => ({
      name: LABELS[m.name] || m.name,
      fixed: Math.round(m.costFixed),
      adaptive: Math.round(m.costAdaptive),
    }));

  return (
    <PageShell
      eyebrow="UCI Online Retail II · Inventory Intelligence"
      title="What is a better demand forecast actually worth in inventory cost?"
      subtitle="A rolling-origin backtest on a UK wholesaler shows that forecast accuracy only reaches the balance sheet when the replenishment policy uses each model's own error to size safety stock."
      badge={`${number(meta.skus)} SKUs · ${meta.horizons} origins`}
      footer={`Data: ${meta.source}, ${meta.licence}. File SHA-256 ${meta.sha256.slice(0, 16)}… recorded in data/processed/manifest.json. Every figure comes from analysis/results/*.json.`}
    >
      <ContextStrip items={[
        { label: "Data Source & Type", value: "UCI Online Retail II (Real UK Wholesale Transactions · CC BY 4.0)" },
        { label: "Evaluation Design", value: `${meta.horizons} weekly rolling origins · 1-week-ahead refit` },
        { label: "Catalogue Analysed", value: `${number(meta.skus)} SKUs · ${percent(100 * headline.zeroShare)} zero-sale SKU-weeks` },
        { label: "Decision Scope", value: "Compare forecast models & safety-stock sizing (scenario cost parameters)" },
      ]} />

      <div className="kpi-grid">
        <KpiCard
          label="Forecast Value (Fixed Buffer)"
          value={percent(100 * headline.fixedSigmaValue)}
          unit="cost saved"
          formula="Best model vs last-week with identical safety stock"
        />
        <KpiCard
          label="Forecast Value (Adaptive Buffer)"
          value={percent(100 * headline.adaptiveSigmaValue)}
          unit="cost saved"
          formula="Same comparison when model error sets safety stock"
        />
        <KpiCard
          label="Safety Stock Reduction"
          value={percent(100 * headline.bufferReduction)}
          unit="fewer units"
          formula="Buffer removed by 4-week average vs last-week"
        />
        <KpiCard
          label="Zero-Sale SKU-Weeks"
          value={percent(100 * headline.zeroShare)}
          unit="intermittency"
          formula="SKU-weeks with 0 units sold ÷ total SKU-weeks"
        />
      </div>

      <Alert tone="ok" title="Core Decision Insight: Model + Policy Coupling">
        Holding safety stock fixed yields only <strong>{percent(100 * headline.fixedSigmaValue)}</strong> stock-cost
        savings from a better forecast. Coupling safety stock to each model&apos;s own forecast error unlocks{" "}
        <strong>{percent(100 * headline.adaptiveSigmaValue)}</strong> savings while cutting buffer inventory by{" "}
        <strong>{percent(100 * headline.bufferReduction)}</strong>.
      </Alert>

      <div className="grid-2">
        <ChartFrame
          title="Which model has the lowest forecast error at SKU vs family level?"
          note="Weighted Absolute Percentage Error (WAPE = sum|actual − forecast| ÷ sum actual). Lower is better."
          takeaway={`4-week Moving Average wins at SKU level (${(headline.ma4SkuWape * 100).toFixed(1)}% WAPE vs ${(headline.boostedSkuWape * 100).toFixed(1)}% for Gradient Boosting); Croston performs worst (${(headline.crostonSkuWape * 100).toFixed(1)}%) on lumpy wholesale baskets.`}
          height={270}
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={wapeChartData} margin={{ ...CHART_MARGIN, left: 6, bottom: 10 }}>
              <CartesianGrid {...gridProps} />
              <XAxis dataKey="name" {...axisX} />
              <YAxis {...axisY} unit="%" />
              <Tooltip contentStyle={tooltipStyle} formatter={(v) => [`${v}% WAPE`, ""]} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="skuWape" name="SKU-level WAPE" fill="var(--series-1)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="familyWape" name="Family-level WAPE" fill="var(--series-2)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartFrame>

        <ChartFrame
          title="How does adaptive safety stock change total 13-week policy cost?"
          note="Simulated total holding + stockout cost across 13 weekly origins under fixed vs model-adaptive buffers."
          takeaway="Switching from a fixed buffer to an adaptive buffer is what turns lower forecast error into lower holding cost."
          height={270}
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={policyChartData} margin={{ ...CHART_MARGIN, left: 10, bottom: 10 }}>
              <CartesianGrid {...gridProps} />
              <XAxis dataKey="name" {...axisX} />
              <YAxis {...axisY} tickFormatter={(v) => `${Math.round(v / 1000)}k`} />
              <Tooltip contentStyle={tooltipStyle} formatter={(v) => [`${number(v)} cost units`, ""]} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="fixed" name="Fixed buffer" fill="var(--series-3)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="adaptive" name="Adaptive buffer" fill="var(--series-1)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartFrame>
      </div>

      <section className="section">
        <h2 className="section-title">Full Backtest Model Comparison</h2>
        <p className="section-note">
          Rolling origin, thirteen weekly forecasts, one week ahead, refit at every origin. WAPE avoids dividing by zero
          on intermittent SKUs.
        </p>
        <DataTable
          columns={[
            { key: "model", label: "Model" },
            { key: "skuWape", label: "SKU WAPE", align: "right" },
            { key: "familyWape", label: "Family WAPE", align: "right" },
            { key: "nonzeroWape", label: "WAPE on selling weeks", align: "right" },
            { key: "costFixed", label: "Cost, fixed buffer", align: "right" },
            { key: "costAdaptive", label: "Cost, adaptive buffer", align: "right" },
          ]}
          rows={models.map((row) => ({
            id: row.name,
            model: LABELS[row.name] || row.name,
            skuWape: row.skuWape.toFixed(3),
            familyWape: row.familyWape.toFixed(3),
            nonzeroWape: row.nonzeroWape.toFixed(3),
            costFixed: number(Math.round(row.costFixed)),
            costAdaptive: row.costAdaptive ? number(Math.round(row.costAdaptive)) : "—",
          }))}
        />
      </section>

      <Alert tone="warn" title="Honest Data Limits — Not Live Purchase Orders">
        The raw UCI Online Retail II file contains sales invoices only — no on-hand stock levels, supplier lead times,
        or holding/stockout penalties. Policy costs are a transparent scenario model (adjustable in the{" "}
        <strong>Stock policy</strong> tab), not automated purchase recommendations. Returns (
        {percent(100 * headline.returnedShare)} of sold units) are excluded from demand rather than netted.
      </Alert>
    </PageShell>
  );
}
