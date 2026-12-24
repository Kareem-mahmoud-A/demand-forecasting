# Data licence and provenance

**Dataset:** Online Retail II, UCI Machine Learning Repository, dataset 502.

**Licence:** Creative Commons Attribution 4.0 International (CC BY 4.0), as stated on the dataset page
at https://archive.ics.uci.edu/dataset/502/online+retail+ii.

**Source file:** `online_retail_II.xlsx`, 45,622,278 bytes, SHA-256
`bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980`.

**What it contains:** two sheets, one per trading year, 1,067,371 invoice lines from 2009-12-01 to
2011-12-09 for a UK-registered online wholesaler. Columns: invoice, stock code, description, quantity,
invoice date, price, customer ID, country. Cancellation lines carry a C-prefixed invoice and negative
quantities.

**What is derived:** the weekly SKU panel in `data/processed/`, the forecasts, and the exported JSON in
`web/public/data/`. These are adaptations of the data and carry the same licence.

**Code:** MIT. See [LICENSE](LICENSE).

## A note on the missing inventory data

The file has no stock levels, no lead times, no holding costs and no stockout penalties. The stock policy
on the site is therefore a scenario, not a measurement, and every parameter is exposed as a labelled
control. The reasoning for choosing a dataset with this gap, and for building the project anyway, is in
the README.
