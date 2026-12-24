import React from "react";
import { PageShell, DataTable, number, percent } from "@kareem/portfolio-ui";

export default function DataLimits({ data }) {
  const { meta, manifest, returns, intermittency } = data;
  const rows = Object.values(manifest.sheets).reduce((sum, sheet) => sum + sheet.rows, 0);
  const cancels = Object.values(manifest.sheets).reduce((sum, sheet) => sum + sheet.cancellation_rows, 0);
  return (
    <PageShell
      eyebrow="Data and limits"
      title="What the file is, and what it cannot answer"
      subtitle="Two years of a UK online wholesaler, published by the UCI Machine Learning Repository. The gaps matter as much as the rows, because this project's stock policy runs on assumptions the file cannot supply."
      badge={meta.licence}
      footer={`${meta.source}. Licence ${meta.licence}. SHA-256 ${meta.sha256}. Sheet-level counts recorded in data/processed/manifest.json.`}
    >
      <section className="section">
        <h2 className="section-title">The file</h2>
        <DataTable
          columns={[{ key: "item", label: "Field" }, { key: "value", label: "Value" }]}
          rows={[
            { id: "rows", item: "Invoice lines", value: number(rows) },
            { id: "weeks", item: "Weeks in the panel", value: `${meta.weeks} (${meta.firstWeek} to ${meta.lastWeek})` },
            { id: "skus", item: "Products in scope", value: number(meta.skus) },
            { id: "cancels", item: "Cancellation lines", value: number(cancels) },
            { id: "returns", item: "Returned units", value: `${number(Math.round(returns.returned_units))} (${percent(100 * returns.returned_share_of_sales)} of sold units)` },
            { id: "zeros", item: "SKU-weeks with no sale", value: percent(100 * intermittency.share_zero_cells) },
            { id: "licence", item: "Licence", value: meta.licence },
            { id: "hash", item: "SHA-256 of the source file", value: meta.sha256 },
          ]}
        />
      </section>

      <section className="section">
        <h2 className="section-title">What it cannot answer</h2>
        <ul className="list-tight">
          <li><strong>Stock levels, lead times, holding costs, stockout penalties.</strong> None of these are in
            the file. The stock policy on this site is a scenario with every parameter as a labelled control, and
            its output is conditional by construction.</li>
          <li><strong>Why demand moved.</strong> No promotions, no reliable price history, no competitor or
            seasonality metadata. The model sees units and dates.</li>
          <li><strong>Whether a return was a fault or a change of mind.</strong> Cancellation lines carry a
            quantity and a product, nothing else.</li>
          <li><strong>Cost per unit.</strong> Price is selling price, not cost, so no margin can be computed
            from this file.</li>
          <li><strong>A general result.</strong> One wholesaler, two years. The four-week average winning here is
            a finding about this catalogue, and the page says why rather than claiming a rule.</li>
        </ul>
      </section>

      <section className="section">
        <h2 className="section-title">Why this dataset</h2>
        <div className="assumption-note">
          The datasets usually used for this problem, M5, Favorita and Rossmann, are competition data whose terms
          do not allow redistribution in a public repository, and none of them carries stock levels or lead times
          either, so the inventory half would be a scenario regardless. UCI Online Retail II is CC BY 4.0, which
          means the whole pipeline can be published and re-run by a reader.
        </div>
      </section>
    </PageShell>
  );
}
