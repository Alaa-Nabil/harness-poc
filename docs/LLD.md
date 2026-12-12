# Spendwise: low-level design

## 1. Overview and main decisions

Spendwise is one Python process (`server.py`, `http.server`) that serves a single-page app (plain HTML/CSS/JS) and a
stateless JSON API. The browser keeps all user data in `localStorage`; every API call carries the data it needs, and the
server stores nothing (AC-8.1, NFR-6).

| # | Decision | Rejected alternative and why |
|---|---|---|
| D1 | **Business logic lives in Python** (`spendwise/`): report, validation, listing, CSV, rule editing. The page only draws and stores. | Logic in JavaScript: no Node here, so it could not be tested by Gherkin; two copies of the rules would drift. |
| D2 | **Stateless API**: the page sends `{month, transactions, ...}` on each change; the server recomputes. | Server-side storage: out of scope, and a privacy risk. Incremental client updates: more code and more bugs than recomputing (5,000 rows take a few ms). |
| D3 | **Integer cents** everywhere (BR-1): money text is parsed with a regular expression into an `int`, formatted back with `divmod`. Percentages use integer "round half away from zero" division. | `decimal.Decimal`: works, but integers are simpler to prove and to explain; floats are forbidden. |
| D4 | **Recurring transactions are generated, not stored** (AC-2.2, BR-3). Editing from month M splits the rule (A13). | Materialising rows: edits and end-dates would need rewriting stored rows. |
| D5 | **Gherkin steps call the domain functions directly**; only the API features start the real server in a thread. | HTTP for every scenario: slower (95 scenarios, ~1,000 rows with outlines) with no more coverage. |
| D6 | **Charts are inline SVG built by JS**; each has a visually hidden `<table class="sr-only">` (AC-10.2). | A chart library: forbidden (NFR-1). |
| D7 | Transaction list (search, filter, sort, page) is a server function, so BR-9 and the paging label are tested. | Client-side filtering: untestable here. |

## 2. Diagrams

```mermaid
flowchart LR
  subgraph Browser
    UI[index.html + app.js + style.css]
    LS[(localStorage)]
    UI <--> LS
  end
  subgraph Server["server.py (http.server)"]
    R[Router + limits + JSON errors]
    ST[Static files]
    R --> ST
  end
  subgraph Domain["spendwise/"]
    V[validate]
    RC[recurring]
    RP[report]
    LI[listing]
    CS[csvio]
    SA[sample]
    M[money + months]
  end
  UI -- "fetch /api/*" --> R
  R --> V & RP & LI & CS & SA & RC
  RP --> RC & M
  LI --> RC
  CS --> V
  V --> M
```

```mermaid
sequenceDiagram
  participant U as User
  participant P as Page (app.js)
  participant S as server.py
  participant D as spendwise.report
  U->>P: add transaction (modal)
  P->>S: POST /api/transactions/validate
  S-->>P: 200 {transaction} or 400 {errors}
  P->>P: store in state + localStorage
  P->>S: POST /api/report {month, transactions, recurring, budgets, goals, categories}
  S->>S: check size (413), parse JSON (400)
  S->>D: build_report(data)
  D->>D: validate, generate recurring, sum cents, budgets, alerts, goals
  D-->>S: report dict (strings for money)
  S-->>P: 200 JSON
  P->>P: redraw KPIs, SVG charts, lists; toast
```

## 3. Module and file layout

| File | Responsibility |
|---|---|
| `server.py` | HTTP server, routing, body limit (1 MB → 413), JSON parsing, error format, static files, `/healthz`, port from `PORT`. |
| `spendwise/errors.py` | `ValidationError(errors)` carrying `[{path, message}]`. |
| `spendwise/money.py` | `parse_cents(text)`, `fmt_cents(c)`, `pct(num, den, decimals)`, `round_div`. |
| `spendwise/months.py` | `valid_month`, `add_months`, `month_range`, `last_day`, `parse_date`, `month_of`. |
| `spendwise/validate.py` | Validation and normalisation of transactions, rules, goals, budgets, categories, whole datasets. |
| `spendwise/recurring.py` | `generate(rule, month)`, `generate_month(rules, month)`, `edit_rule(rules, id, changes, from_month)`. |
| `spendwise/report.py` | `build_report(data)`: KPIs, changes, spending, series, budget lines, alerts, goals. |
| `spendwise/listing.py` | `list_transactions(data, query)`: search, filter, sort, paging, totals. |
| `spendwise/csvio.py` | `preview_import(csv_text, existing, categories)`, `export_csv(transactions)`. |
| `spendwise/sample.py` | `sample_dataset()` (section 8 of the requirements). |
| `static/index.html`, `static/style.css`, `static/app.js` | The single-page app. |
| `tests/gherkin_lite.py`, `tests/steps/*.py`, `tests/world.py`, `tests/test_units.py` | Gherkin runner, step definitions, shared test helpers, unit tests. |
| `tools/traceability.py`, `tools/jscheck.py` | Generate `docs/traceability.md` from the feature tags; bracket sanity check for `app.js` (no Node available). |

## 4. Data model

All JSON. Money in requests: string or number (parsed as text); in responses: string with 2 decimals (AC-9.5).

```text
Transaction { id: str, date: "YYYY-MM-DD", description: str(1-80), category: str, amount: money (>0, <=1000000.00),
              type: "income"|"expense", note?: str(<=200), recurring?: bool (output only), rule_id?: str (output only) }
Rule        { id: str, description: str(1-80), category: str, amount: money, type: "income"|"expense",
              day: int 1-31, start: "YYYY-MM", end?: "YYYY-MM" | null }
Budgets     { "YYYY-MM": { <expense category>: money (>=0) } }
Goal        { id: str, name: str(1-40), target: money (>0), saved: money (>=0), monthly: money (>=0) }
Categories  { expense: [str], income: [str] }       # default = glossary built-ins
Dataset     { month, transactions, recurring, budgets, goals, categories? }
```

Internal normalised form: the same, with `amount` as integer cents (`cents`) and dates kept as strings.

## 5. Interfaces

### 5.1 Python

```python
parse_cents(text: str|int|float) -> int            # raises ValueError(msg)
fmt_cents(c: int) -> str                           # 150000 -> "1500.00", -1500 -> "-15.00"
round_div(n: int, d: int) -> int                   # half away from zero
pct(num: int, den: int, decimals: int) -> str      # "97.6"
add_months(month: str, n: int) -> str
generate(rule: dict, month: str) -> dict | None
edit_rule(rules: list, rule_id: str, changes: dict, from_month: str) -> list
validate_transaction(tx: dict, categories: dict, path="") -> list[dict]       # [] = valid
normalize_dataset(data: dict, need_month=True) -> dict                        # raises ValidationError
build_report(data: dict) -> dict
list_transactions(data: dict, query: dict) -> dict
preview_import(csv_text: str, existing: list, categories: dict|None) -> dict  # raises ValidationError
export_csv(transactions: list) -> str
sample_dataset() -> dict
```

### 5.2 HTTP API

Errors: `400 {"errors":[{"path":"transactions.0.amount","message":"amount must be greater than 0"}]}`;
`413 {"errors":[{"path":"body","message":"body is larger than 1 MB"}]}`; `404`, `405` use the same shape.

| Method, path | Request | Response |
|---|---|---|
| `GET /healthz` | – | `200 {"status":"ok"}` |
| `GET /api/sample` | – | `200` Dataset of section 8 incl. `month: "2026-11"` and `categories` |
| `POST /api/report` | Dataset | `200` report (below) |
| `POST /api/import/preview` | `{csv, existing, categories?}` | `200 {valid:[Transaction w/o id], duplicates:n, duplicate_rows:[3], errors:[{row,message}], new_categories:[{name,type}]}` |
| `POST /api/transactions/validate` | `{transaction, categories?}` | `200 {transaction}` normalised, or 400 with paths `transaction.<field>` |
| `POST /api/transactions/list` | Dataset + `query:{search,type,category,min,max,sort,dir,page}` | `200 {rows, total, page, pages, from, to, label, totals:{income,expenses,net}}` |
| `POST /api/export/csv` | `{transactions}` | `200 text/csv` |
| `POST /api/recurring/edit` | `{recurring, id, changes, from_month}` | `200 {recurring}` |
| `GET /`, `/style.css`, `/app.js` | – | static files |

Report example (abridged):

```json
{ "month": "2026-11",
  "kpis": { "income": "5000.00", "expenses": "2206.54", "net": "2793.46",
            "savings_rate": "55.9", "savings_rate_2dp": "55.87",
            "changes": { "income": "0.0", "expenses": "15.8", "net": "-9.7" },
            "previous": { "month": "2026-10", "income": "5000.00", "expenses": "1905.99", "net": "3094.01", "savings_rate": "61.9" } },
  "spending": [ { "category": "Housing", "amount": "1500.00", "percent": "68.0" } ],
  "series": [ { "month": "2026-06", "income": "5000.00", "expenses": "1855.99" } ],
  "budgets": { "source_month": "2026-11",
               "lines": [ { "category": "Transport", "limit": "150.00", "spent": "165.00", "remaining": "-15.00",
                            "percent": "110.0", "status": "over" } ],
               "total_budget": "2280.00", "total_spent": "2206.54" },
  "alerts": [ "Transport is over budget by 15.00" ],
  "goals": [ { "id": "g1", "name": "Emergency fund", "target": "10000.00", "saved": "6500.00", "monthly": "500.00",
               "progress": "65.0", "months_remaining": 7, "projected_month": "2027-06", "status": "in progress" } ],
  "recurring_transactions": [ { "id": "r1:2026-11", "date": "2026-11-05", "description": "Streaming subscription",
                                "category": "Entertainment", "amount": "15.99", "type": "expense", "note": "",
                                "recurring": true, "rule_id": "r1" } ] }
```

`percent`/`savings_rate` are `null` when undefined (zero limit, zero income). Change values are a 1-decimal string or `"new"`.
Goal `status` is `"Reached"`, `"in progress"` or `"no projection"`; `months_remaining` and `projected_month` are `null` when not applicable.

## 6. Algorithms

```text
round_div(n, d):  q, r = divmod(abs(n), abs(d)); if 2r >= abs(d): q += 1; return sign(n)*sign(d)*q
pct(num, den, k): round_div(num * 100 * 10^k, den) formatted with k decimals           # BR-4, BR-5, BR-7, BR-8

generate(rule, M):   if M < rule.start or (rule.end and M > rule.end): None
                     day = min(rule.day, last_day(M)); return tx dated M-day, recurring=true          # BR-3
edit_rule(rules, id, ch, F):  r = find(id)
                     if r.start >= F: update r in place
                     else: r.end = F-1 (month before); append copy with ch, new id, start=F, end=old end   # A13

report(M):  tx = actual in month(M) + generated(M)                                                  # BR-2
            income, expenses = sums; net = income - expenses
            savings_rate = pct(net, income, 1|2) or null if income == 0                              # BR-4
            change(cur, prev) = "new" if prev == 0 and cur != 0; "0.0" if both 0;
                                else pct((cur-prev)*sign, abs(prev), 1)                              # BR-7, A4, A5
            spending = expenses by category, sorted by (-amount, name); percent = pct(amount, expenses, 1)
            series = for m in M-5..M: income/expenses of m (actual + generated)
            budgets = budgets[M] else budgets[latest key < M] else {}
            line: spent, remaining = limit - spent, percent = null if limit == 0 else pct(spent, limit, 1)
                  status = "over" if spent > limit else "near" if rounded percent >= 80.0 else "under" # BR-5, BR-6, A6
            alerts = over lines (by percent desc, null first, then name) -> "X is over budget by A"
                     + near lines (percent >= 80, not over, by percent desc) -> "X is at P% of its budget"
                     + goals with months > 120 -> "Goal X will not be reached at the current contribution"
            goal: progress = min(100.0, pct(saved, target, 1)); if saved >= target: Reached, 0 months
                  elif monthly == 0: no projection else months = ceil((target-saved)/monthly), projected = M + months   # BR-8
```

Worked example (November 2026): expenses = 1500.00 + 120.40 + 85.10 + 60.00 + 48.00 + 64.50 + 95.25 + 105.00 + 72.30 +
15.99 + 40.00 = 2206.54; net = 2793.46; savings rate = 279346 × 100 × 100 ÷ 500000 = 5587.0 → "55.87".
Transport: 16500 ÷ 15000 → 110.0 %, over, remaining −15.00. Emergency fund: ceil(3500 ÷ 500) = 7 → 2026-11 + 7 = 2027-06.

Listing: filter (search in description+note, case-insensitive; type; category; min ≤ amount ≤ max) → totals of the filtered rows →
sort by the chosen key, ties by date descending, description ascending (case-insensitive), amount ascending, id (BR-9) →
page of 20 (page clamped to 1..pages) → label `Showing {from}–{to} of {total}` or `Showing 0 of 0`.

Import: decode (reject > 1,048,576 bytes), strip BOM, `csv.reader` (handles quotes, commas, line breaks); header names lower-cased
and trimmed; required `date, description, category, amount, type` else `missing column: X`; > 5000 data rows → rejected.
Each data row N (header = row 1): validate as a transaction; unknown category → added to `new_categories` with the row's type
(only when the row is otherwise valid); duplicate key `(date, description, cents, type, category)` against `existing` and earlier valid rows.

## 7. Validation and error handling

| Check | Where | Message (examples) |
|---|---|---|
| Body > 1 MB | `server.py` before reading | 413 `body is larger than 1 MB` |
| Not JSON / not an object | `server.py` | 400 path `body`: `body must be valid JSON` |
| `month` | `normalize_dataset` | `month is required`, `month must be written YYYY-MM` |
| Transaction fields | `validate_transaction` | `2026-02-30 is not a real date`, `amount must be greater than 0`, `description must have 1 to 80 characters`, `category X does not exist`, `Food is an expense category and cannot be used for income` |
| Rule, goal, budget | `validate.py` | `day must be between 1 and 31`, `name must have 1 to 40 characters`, `limit must be 0.00 or more` |
| CSV | `csvio.py` | `file is larger than 1 MB`, `file has more than 5000 rows`, `missing column: type` |
| Unknown path / method | `server.py` | 404 `not found`, 405 `method not allowed` |
| Unexpected exception | `server.py` | 500 `{"errors":[{"path":"server","message":"internal error"}]}`; details only in the log |

Dataset validation collects all errors (path = JSON path with list indices) and raises one `ValidationError`.

## 8. Non-functional design

- **Performance (NFR-2):** one pass over the transactions builds a `{month: [income, expense]}` and a per-month category map; the 6-month series and
  previous month are lookups. Rules generate at most one row per month. 5,000 rows + 50 rules: a few tens of ms.
- **Limits:** body ≤ 1 MB, CSV ≤ 1 MB and 5,000 rows, `Content-Length` checked before reading, malformed `Content-Length` → 400.
- **Security:** no secrets, no cookies, no storage on the server; static files served from an allow-list (`/`, `/style.css`, `/app.js`) so
  there is no path traversal; the page builds DOM with `textContent` (never `innerHTML` with user text); responses carry
  `X-Content-Type-Options: nosniff` and `Cache-Control: no-store` for the API.
- **Accessibility:** labelled fields, `:focus-visible` ring, modals with `role="dialog"`, `aria-modal`, focus trap and Esc, toasts in an
  `aria-live` region, each chart with a `sr-only` table, colour is never the only signal (status text next to bars), AA contrast in both themes.
- **Responsive:** `@media (max-width: 767px)` moves the sidebar to a bottom tab bar, cards to one column, tables scroll horizontally.

## 9. Test design

- **Acceptance (Gherkin):** `python tests/gherkin_lite.py features tests/steps`. Steps in `tests/steps/`:
  `common_steps.py` (world: empty app / sample data, report assertions, validation, rules, sample), `import_list_steps.py` (CSV and
  transaction list), `http_steps.py` (real server on a free port in a thread; GET/POST helpers, JSON path assertions, timing).
  Domain-level steps import `spendwise.*` directly. HTTP-level steps use `urllib`.
- **Unit tests:** `python -m unittest discover tests` (`tests/test_units.py`): `round_div` ties and signs, `parse_cents` edge cases,
  `add_months`, `last_day` leap years, `fmt_cents` negatives, CSV quoting, rule split, no `float` in the money modules.
- **Manual:** the browser checks M-1 … M-16 in `docs/traceability.md`.

## 10. Deployment

Render web service, runtime `python`, plan `free`, region `frankfurt`, build command `echo no build`, start command
`python server.py`, port from `PORT` (default 8000), health check path `/healthz`, auto-deploy on the published branch.
No environment variables and no dependencies.
