# Spendwise: household budget dashboard

A single-page web app to record income and expenses, set monthly budgets, track savings goals and see where the money
went. Python 3 standard library on the server, plain HTML/CSS/JavaScript in the browser (charts are inline SVG, no
external libraries, fonts or CDNs). Your data stays in the browser (`localStorage`); the server is stateless and stores nothing.

**Live URL:** _(filled in after deployment, see the delivery report; a free Render service sleeps when idle and needs
about a minute to wake up)_

## Run

```bash
python server.py              # http://localhost:8000   (port from the PORT environment variable)
```

Open the page, go to **Settings → Load sample data** (or use the button on the empty dashboard).

## Test

```bash
python tests/gherkin_lite.py features tests/steps   # 211 acceptance scenarios (Gherkin)
python -m unittest discover tests                    # unit tests
python tools/traceability.py                         # regenerate docs/traceability.md
python tools/jscheck.py static/app.js                # bracket sanity check of the page script (no Node here)
```

## What the page looks like (described in words)

- **Shell:** left sidebar with the Spendwise logo and Dashboard, Transactions, Budgets, Goals, Import / Export, Settings
  (collapses to icons; becomes a bottom tab bar under 768 px). Top bar: month picker with arrows ("November 2026"),
  indigo "+ Add transaction" button, light/dark toggle.
- **Dashboard:** four KPI cards (Income, Expenses, Net, Savings rate with "▲ 15.8% vs October"), a donut chart of spending
  by category with a legend (click a slice to open the filtered list), grouped bars for the last 6 months, budget bars
  (Transport in red when over), an alerts list, goal progress rings with projected month, and the last 5 transactions.
- **Transactions:** searchable, filterable, sortable table with 20 rows per page, row actions (edit, duplicate, delete
  with an Undo toast), bulk delete / change category, totals of the filtered rows, and the recurring rules below.
- **Budgets, Goals, Import / Export, Settings:** inline limit editing, goal cards with "Add money", CSV import with a
  preview (valid, duplicates, errors per row), CSV and JSON export, restore, categories, theme, reset (type RESET).

## API

All bodies are JSON. Errors: `400 {"errors":[{"path","message"}]}`, `413` above 1 MB, `404`, `405`.
Money is a string with 2 decimals, percentages a string with 1 decimal.

| Method, path | Purpose |
|---|---|
| `GET /healthz` | `{"status":"ok"}` |
| `GET /api/sample` | The sample dataset (November 2026) |
| `POST /api/report` | Figures for a month: KPIs and changes, spending, 6-month series, budget lines, alerts, goals, recurring transactions |
| `POST /api/import/preview` | `{csv, existing}` → `{valid, duplicates, duplicate_rows, errors, new_categories}` |
| `POST /api/transactions/validate` | Validate one transaction |
| `POST /api/transactions/list` | Search, filter, sort and page the transactions of a month |
| `POST /api/export/csv` | Transactions → CSV |
| `POST /api/recurring/edit` | Edit a rule from a month on (splits the rule) |

```bash
curl -s localhost:8000/api/sample > sample.json
curl -s -X POST localhost:8000/api/report -H 'Content-Type: application/json' -d @sample.json | python -m json.tool | head -30

curl -s -X POST localhost:8000/api/report -H 'Content-Type: application/json' -d '{
  "month": "2026-11",
  "transactions": [{"id":"1","date":"2026-11-03","description":"Supermarket","category":"Food","amount":"120.40","type":"expense"}],
  "recurring": [], "budgets": {"2026-11": {"Food": "400.00"}}, "goals": []
}'
```

## Project layout

`server.py` (HTTP), `spendwise/` (domain: money, months, validate, recurring, report, listing, csvio, sample),
`static/` (page), `features/` (Gherkin), `tests/`, `docs/` (requirements, assumptions, LLD, traceability), `tools/`.

## Known limitations

- Visual behaviour (modals, focus trap, charts, responsive layout, localStorage) is verified by the manual checklist in
  `docs/traceability.md`, not by automated browser tests.
- "First day of the week" is stored but has no visible effect yet (assumption A19). See `docs/assumptions.md`.
