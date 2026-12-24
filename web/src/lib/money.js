/* Prices in this file are pounds: the wholesaler is UK-registered and invoice
   values are GBP. The shared package's money() is Brazilian, so this site
   formats its own. */
export const gbp = (value) => {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  if (Math.abs(value) >= 1_000_000) return `£${(value / 1_000_000).toFixed(2)}m`;
  if (Math.abs(value) >= 1_000) return `£${(value / 1_000).toFixed(1)}k`;
  return `£${value.toFixed(2)}`;
};
