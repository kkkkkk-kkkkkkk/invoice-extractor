# invoice-extractor

Batch-convert a folder of PDF invoices into **one audit-ready Excel workbook** - a header summary
(one row per document) plus a line-item sheet (one row per product, tagged with source file and page) -
and prove the numbers are right against a known-good CSV.

![120 invoices parsed, 100% field accuracy](https://raw.githubusercontent.com/kkkkkk-kkkkkkk/invoice-extractor/main/assets/card_invoice.png)

## What it produced on a 120-document run

| Metric | Result |
|---|---|
| PDFs / pages processed | 120 / 120 |
| Open failures | 0 |
| Documents parsed | 120 |
| Line items extracted | 353 |
| Line-item total vs stated subtotals | 15,967.30 vs 15,967.30 (deviation **0.00**) |
| Documents reconciled | **120 / 120** |
| Field accuracy (invoice no / date / vendor / total) | **100% / 100% / 100% / 100%** |
| Wall time | 3.42 s (**28.5 ms per page**) |
| Output workbook | 22.7 KB |

## What it does

1. Walks every `.pdf` in a folder and reads the text layer with PyMuPDF - no OCR, no cloud calls, no API keys.
2. Extracts header fields: invoice number, invoice date, vendor, currency, subtotal, tax, total due.
3. Extracts line items by grouping the `Description -> Qty -> Unit Price -> Amount` blocks, keeping the
   source file name and page number on every row so any number can be traced back to the page it came from.
4. Writes two sheets: `headers` (one row per document) and `line_items` (one row per product).
5. Optional `--truth file.csv` reconciles against a known-good list and writes field-level accuracy plus
   line-sum-vs-subtotal deviation into `stat.json`.

## Run it

```bash
pip install pymupdf openpyxl
python extract_invoices.py sample_data/pdfs out.xlsx --truth sample_data/invoices.csv
```

The `sample_data/` folder ships 12 real invoices and the expected values, so the accuracy claim can be
reproduced in one command on your own machine.

## Design notes

- **Nothing is silently dropped.** A document that fails to open or a field that fails to parse is counted
  and reported in `stat.json`, not skipped quietly.
- **Reconciliation is arithmetic, not trust.** Extracted line amounts are summed and compared with the
  subtotal printed on the document; a non-zero deviation is a hard fail, which is what makes the output
  auditable rather than merely readable.
- **Text layer only.** Scanned/rasterised invoices need OCR first (a separate pipeline); the script says so
  instead of returning empty rows.

## Typical use

Accounts-payable cleanup, expense reconciliation, bookkeeping handovers, migrating years of supplier
invoices out of PDFs into a spreadsheet a human can check.
