import React from "react";
import { PageShell, ChartFrame, KpiCard, BarList, DataTable, percent, number } from "@kareem/portfolio-ui";

export default function Demand({ overview, data }) {
  const { intermittency, returns } = overview;
  const skus = intermittency.skus_in_scope;

  return (
    <PageShell
      eyebrow="Demand shape"
      title="Most of the catalogue does not sell most weeks"
      subtitle="Intermittency is the reason the forecasts look the way they do, and the reason a method built for sparse demand still loses here. The shape of the zeros is the first thing to look at before choosing a model."
      badge={`${percent(100 * intermittency.share_zero_cells)} zero cells`}
    >
      <div className="kpi-grid">
        <KpiCard label="SKU-weeks with no sale" value={percent(100 * intermittency.share_zero_cells)}
                 hint={`${number(skus)} products over ${data.meta.weeks} weeks`} />
        <KpiCard label="Products selling under half the weeks" value={number(intermittency.skus_zero_more_than_half)}
                 hint={`of ${number(skus)} in scope`} />
        <KpiCard label="Median share of weeks with a sale" value={percent(100 * intermittency.median_nonzero_weeks)}
                 hint="Half the catalogue sells less often than this" />
        <KpiCard label="Returned units" value={percent(100 * returns.returned_share_of_sales)}
                 hint="Of sold units, kept separate from demand rather than netted" />
      </div>

      <section className="section">
        <h2 className="section-title">What the zeros mean</h2>
        <div className="assumption-note">
          A zero is not missing data. It is a product that was on the site and did not sell that week. That
          matters twice: a forecast has to predict whether as well as how much, and error metrics that ignore
          zeros flatter every model. The table reports WAPE over all weeks and over selling weeks, because the
          gap between them is the size of that flattery.
        </div>
        <DataTable
          columns={[
            { key: "model", label: "Model" },
            { key: "all", label: "WAPE, all weeks", align: "right" },
            { key: "selling", label: "WAPE, selling weeks", align: "right" },
            { key: "gap", label: "Flattery", align: "right" },
          ]}
          rows={overview.models.map((row) => ({
            id: row.name,
            model: row.name.replace(/_/g, " "),
            all: row.skuWape.toFixed(3),
            selling: row.nonzeroWape.toFixed(3),
            gap: (row.skuWape - row.nonzeroWape).toFixed(3),
          }))}
        />
      </section>

      <div className="grid-2">
        <ChartFrame title="Returns against sales" note="Cancellation lines carry negative quantities and a C-prefixed invoice. They are counted here and kept out of demand, because a return is a different event from a sale." height="auto">
          <BarList rows={[
            { label: "Units sold", value: returns.sales_units },
            { label: "Units returned", value: returns.returned_units },
          ]} valueFormat={(value) => number(Math.round(value))} />
        </ChartFrame>
        <ChartFrame title="Why the textbook method struggles" note="Croston assumes demand arrives as isolated events. Here the non-zero weeks carry wholesale baskets, so smoothing the basket size destroys the signal." height="auto">
          <BarList rows={[
            { label: "Weeks with no sale", value: 100 * intermittency.share_zero_cells },
            { label: "Median weeks selling", value: 100 * intermittency.median_nonzero_weeks },
          ]} valueFormat={(value) => `${value.toFixed(1)}%`} />
        </ChartFrame>
      </div>
    </PageShell>
  );
}
