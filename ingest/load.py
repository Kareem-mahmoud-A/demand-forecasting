"""Load UCI Online Retail II into tidy parquet.

Two sheets, one per trading year. Invoice numbers that start with C are
cancellations, and they carry negative quantities: that is the only signal in
the file about returns, so it is kept rather than filtered away.

Source: UCI Machine Learning Repository, dataset 502, licensed CC BY 4.0.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
SHEETS = {"2009-2010": "Year 2009-2010", "2010-2011": "Year 2010-2011"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def clean(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame["Invoice"] = frame["Invoice"].astype(str).str.strip()
    frame["StockCode"] = frame["StockCode"].astype(str).str.strip()
    frame["Description"] = frame["Description"].astype("string").str.strip()
    frame["Quantity"] = pd.to_numeric(frame["Quantity"], errors="coerce").astype("Int64")
    frame["Price"] = pd.to_numeric(frame["Price"], errors="coerce").astype("float64")
    frame["Customer ID"] = pd.to_numeric(frame["Customer ID"], errors="coerce").astype("Int64")
    frame["InvoiceDate"] = pd.to_datetime(frame["InvoiceDate"])
    frame["is_cancellation"] = frame["Invoice"].str.startswith("C")
    frame["line_revenue"] = frame["Quantity"].astype("float64") * frame["Price"]
    return frame


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"source": "UCI Machine Learning Repository, dataset 502 (Online Retail II)",
                "licence": "CC BY 4.0", "url": "https://archive.ics.uci.edu/dataset/502/online+retail+ii",
                "file": {}, "sheets": {}}
    source = RAW / "online_retail_II.xlsx"
    manifest["file"] = {"name": source.name, "bytes": source.stat().st_size, "sha256": sha256(source)}

    for label, sheet in SHEETS.items():
        frame = clean(pd.read_excel(source, sheet_name=sheet, engine="openpyxl"))
        frame["sheet"] = label
        frame.to_parquet(OUT / f"retail_{label}.parquet", index=False)
        manifest["sheets"][label] = {
            "rows": int(len(frame)),
            "invoices": int(frame.Invoice.nunique()),
            "stock_codes": int(frame.StockCode.nunique()),
            "cancellation_rows": int(frame.is_cancellation.sum()),
            "negative_quantity_rows": int((frame.Quantity < 0).sum()),
            "first": str(frame.InvoiceDate.min()),
            "last": str(frame.InvoiceDate.max()),
        }
        print(f"{label}: {len(frame):,} rows, {frame.Invoice.nunique():,} invoices, "
              f"{frame.StockCode.nunique():,} stock codes, "
              f"{frame.is_cancellation.sum():,} cancellation lines, "
              f"{frame.InvoiceDate.min().date()} to {frame.InvoiceDate.max().date()}")
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print("wrote", OUT / "manifest.json")


if __name__ == "__main__":
    main()
