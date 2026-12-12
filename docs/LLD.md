# Low-level design: MyTelco Self-care

## 1. Overview and main decisions

One Python process (`server.py`, `http.server`) serves a static single-page app and a stateless JSON API. All
business rules live in one pure module (`engine.py`) that works in integer cents; the page only renders what the
API returns.

| Decision | Alternative rejected | Why |
|---|---|---|
| Rules only in Python (`engine.py`); the page calls the API | Duplicate the rules in JavaScript so the page works offline | One implementation means one set of tests; the numbers on screen cannot differ from the API (REQ-10). Cost: the page needs the server (it always has it). |
| Stateless API: every call carries the account JSON; the browser keeps it in localStorage | Server-side sessions or a database | AC-9.1 says the server stores nothing; also free hosting sleeps and loses memory. |
| Mutations (add-on, plan change, import) are API calls that return the changed account | Mutate the account in JavaScript | Rules such as "at most 3 per cycle" and "effective date" stay in tested Python. |
| Money as integer cents internally, strings with 2 decimals at the edge; VAT with `Decimal` | Floats | BR-1: exact, half-up rounding (floats give 6.4516 → wrong ties). |
| Dates as ISO strings (`YYYY-MM-DD`), compared as strings; `datetime.date` only for arithmetic | `datetime` objects everywhere | 10,000 records must be processed in well under 300 ms (NFR-2). |
| Native `<dialog>` with `showModal()` | Hand-made modal with a focus-trap script | The browser traps focus and closes on Esc (AC-11.1) with no extra code to get wrong. |
| Hash routing (`#/overview`) in one HTML page | Several HTML pages | Shared header, switcher, footer and state; back button works. |
| Gherkin steps call `api.dispatch()` directly; scenarios tagged for HTTP use a real server thread | HTTP everywhere | Fast domain scenarios, plus real HTTP for status codes, limits and timing. |

## 2. Components and main request

```mermaid
flowchart LR
  subgraph Browser
    UI[index.html + style.css] --> APP[app.js: state, render, dialogs]
    APP --> LS[(localStorage)]
  end
  APP -- JSON --> SRV[server.py: routing, limits, static files]
  SRV --> API[api.py: dispatch + request shapes]
  API --> VAL[validation.py]
  API --> ENG[engine.py: rules in cents]
  API --> IMP[importer.py: CSV]
  IMP --> VAL
  SRV --> SMP[sample.py: section 8 data]
```

```mermaid
sequenceDiagram
  participant B as Browser (app.js)
  participant S as server.py
  participant A as api.py
  participant V as validation.py
  participant E as engine.py
  B->>S: POST /api/overview {account, line, as_of}
  S->>S: Content-Length <= 1 MiB? else 413
  S->>A: dispatch("/api/overview", json)
  A->>V: check_account, check_line, check_date
  V-->>A: errors[] (empty)
  A->>E: overview(account, line, as_of)
  E-->>A: dict (strings and ints)
  A-->>S: (200, dict)
  S-->>B: JSON
  B->>B: render rings, forecast, alerts
```

## 3. Files

| File | Responsibility |
|---|---|
| `server.py` | `http.server` handler: `GET /healthz`, `GET /api/sample`, static files, `POST /api/*`; body limit 1 MiB (413), JSON parsing, headers, `PORT`. |
| `api.py` | `dispatch(path, body) -> (status, json)`; one function per endpoint; builds the 400 error format. |
| `validation.py` | `check_account`, `check_record`, date/cycle/MSISDN checks; returns lists of `{path, message}`. |
| `engine.py` | Plans, add-ons, rates; cycle maths; usage sums; fee lines; charges; bill; overview; advisor; add-on and plan-change operations; per-record charge list. |
| `importer.py` | CSV parsing, row validation, duplicate detection, preview and import. |
| `sample.py` | The Rivera household (section 8): `sample_payload()`. |
| `static/index.html` | Shell: header (logo, line switcher, as-of, theme toggle), nav, `<main>`, footer, dialog, toast region. |
| `static/style.css` | Design tokens (light/dark), layout, 768 px breakpoint, print rules. |
| `static/app.js` | State and storage, API client, router, the six pages, dialogs, toasts, SVG rings and chart. |
| `tests/gherkin_lite.py`, `tests/steps/*.py` | Runner and step definitions. |
| `tests/test_engine.py` | Unit tests. |
| `features/*.feature` | Acceptance scenarios. |
| `README.md`, `docs/*` | Documentation. |

## 4. Data model

```text
Account  { name: str, vat_rate: number (0..100, percent), lines: [Line] (1..5), usage: [Usage] }
Line     { msisdn: "0700 555 0101", name: str (1..30), start_date: "YYYY-MM-DD",
           plan_history: [{plan: PlanId, from: "YYYY-MM-DD"}] (ascending, >= 1),
           addons: [{addon: AddonId, cycle: "YYYY-MM"}] }
Usage    { timestamp: "YYYY-MM-DDTHH:MM:SS", line: msisdn, type: "data"|"voice"|"sms",
           zone: "home"|"zone1"|"zone2", quantity: int 1..1e9 }   # MB | seconds | messages
PlanId   "start5" | "plus20" | "max"      AddonId "data_boost" | "talk_500" | "world_pass"
```

Constants (cents, MB): plans `start5 {fee 1000, data 5120, minutes 200, sms 100}`, `plus20 {2000, 20480, 1000, None}`,
`max {3500, None, None, None}`; `None` = unlimited. Add-ons `data_boost {800, +10240 MB}`, `talk_500 {500, +500 min}`,
`world_pass {1500, zone 2: 1024 MB + 30 min}`. Rates (cents): data 20 per 100 MB block, voice 10, SMS 5; zone 2: 100 per block,
150 per minute, 30 per message. Fair use 204,800 MB. Add-on limit 3 per cycle, line and add-on.

Settings (as-of date, currency, theme, selected line) live only in the browser state:
`{account, settings: {as_of, currency, theme}, selected_line}` under the key `mytelco.v1`.

## 5. Interfaces

### 5.1 Python (engine.py)

```text
cycle_of(day) -> "YYYY-MM"                      cycle_bounds(cycle) -> (start, end, days)
add_months(cycle, n) -> cycle                   money(cents) -> "12.34"   (negative: "-1.36")
half_up_div(n, d) -> int                        ceil_div(a, b) -> int
summarize(records) -> {data, minutes, sms, z2_data, z2_minutes, z2_sms}
allowance_for(account, line, cycle, as_of=None) -> {data, minutes, sms, z2_data, z2_minutes}   # None = unlimited
fee_lines(line, cycle) -> [{plan, from, to, days, days_in_cycle, cents}]
loyalty_eligible(line, cycle) -> bool
overage_charges(used, allowance) -> {data: (blocks, cents), minutes: (over, cents), sms: (over, cents)}
zone2_charges(summary, allowance) -> {data: (blocks, cents), voice: (min, cents), sms: (n, cents)}
line_bill(account, line, cycle, as_of=None) -> dict       account_bill(account, cycle, as_of=None) -> dict
overview(account, line, as_of) -> dict                    advisor(account, line, as_of) -> dict
usage_list(account, line, cycle, as_of) -> dict
add_addon(account, line, addon, cycle) -> account         remove_addon(account, line, addon, cycle, as_of) -> account
plan_change(account, line, plan, effective, as_of) -> dict
```

Errors from operations raise `ApiError([{path, message}])`.

### 5.2 HTTP API

All bodies are JSON; money strings with 2 decimals; data in whole MB; minutes/SMS integers; percentages strings with 1 decimal.
Errors: `400 {"errors": [{"path": "cycle", "message": "cycle must look like YYYY-MM"}]}`; `413 {"errors": [{"path": "body", "message": "Request body is larger than 1 MB"}]}`; `404`, `405` use the same shape with path `"url"` / `"method"`.

| Method, path | Request | Response (200) |
|---|---|---|
| `GET /healthz` | – | `{"status": "ok"}` |
| `GET /api/sample` | – | `{"account": Account, "as_of": "2026-11-20", "selected_line": "0700 555 0101", "currency": "€"}` |
| `GET /api/catalog` | – | `{plans: [{id, name, monthly_fee, data_mb, minutes, sms}], addons: [{id, name, price, gives}], max_per_cycle, fair_use_mb}` (the page draws plan and add-on cards from it) |
| `POST /api/bill` | `{account, line?, cycle, as_of?}` | line bill (below) or account bill `{cycle, lines: [bill], subtotal, vat, total}` |
| `POST /api/overview` | `{account, line, as_of}` | overview (below) |
| `POST /api/advisor` | `{account, line, as_of}` | advisor (below) |
| `POST /api/usage` | `{account, line, cycle, as_of}` | `{cycle, cycles: [..], records: [{timestamp,type,zone,quantity,counted,charge}], note}` |
| `POST /api/usage/import/preview` | `{account, csv}` | `{valid, valid_rows, duplicates, duplicate_rows, errors: [{row, message}]}` (the import call re-parses the same CSV, so the preview carries no records) |
| `POST /api/usage/import` | `{account, csv}` | preview fields + `{imported, account}` |
| `POST /api/addon/add` | `{account, line, addon, cycle}` | `{account}` |
| `POST /api/addon/remove` | `{account, line, addon, cycle, as_of}` | `{account}` |
| `POST /api/plan/change` | `{account, line, plan, effective_date, as_of}` | preview `{line, plan, effective_date, cycle, old, new, fee_lines, account}`; the browser stores `account` only after the user confirms |

`line` is the MSISDN string. Line bill:

```json
{"line": "0700 555 0101", "name": "Sam", "cycle": "2026-10",
 "lines": [{"code": "plan_fee", "label": "Start 5, 2026-10-01 to 2026-10-20", "detail": "20 of 31 days at 10.00 a month",
            "quantity": 20, "unit": "days", "rate": null, "amount": "6.45", "records": [], "records_total": 0},
           {"code": "data_over", "label": "Extra data", "detail": "1520 MB over 20480 MB", "quantity": 16,
            "unit": "100 MB blocks", "rate": "0.20", "amount": "3.20", "records": [{"timestamp": "…", "type": "data", "zone": "home", "quantity": 4800}], "records_total": 5}],
 "subtotal": "25.29", "vat_rate": "20", "vat": "5.06", "total": "30.35",
 "allowances": {"data_mb": 20480, "minutes": 1000, "sms": null},
 "usage": {"data_mb": 22000, "minutes": 164, "sms": 85, "zone2_data_mb": 250, "zone2_minutes": 4, "zone2_sms": 3},
 "fair_use_exceeded": false}
```

Codes: `plan_fee, addon, data_over, voice_over, sms_over, z2_data, z2_voice, z2_sms, loyalty`. `records` is capped at 200 (`records_total` is the true count).

Overview:

```json
{"line": {"msisdn": "0700 555 0101", "name": "Sam", "plan": "plus20", "plan_name": "Plus 20"},
 "as_of": "2026-11-20",
 "cycle": {"id": "2026-11", "start": "2026-11-01", "end": "2026-11-30", "days_in_cycle": 30, "days_elapsed": 20, "days_left": 10, "progress_percent": "66.7"},
 "allowances": {"data_mb": 20480, "data_gb": "20.00", "minutes": 1000, "sms": null},
 "used": {"data_mb": 17408, "data_gb": "17.00", "minutes": 950, "sms": 30},
 "percent": {"data": "85.0", "minutes": "95.0", "sms": null},
 "zone2": {"data_mb": 0, "minutes": 0, "sms": 0, "allowance_data_mb": 0, "allowance_minutes": 0, "charge": "0.00"},
 "forecast": {"projected_use": {"data_mb": 26112, "minutes": 1425, "sms": 45},
              "projected_over": {"data_mb": 5632, "data_gb": "5.50", "minutes": 425, "sms": 0},
              "projected_charges": {"data": "11.40", "minutes": "42.50", "sms": "0.00", "total": "53.90"}},
 "estimate": {"plan_fees": "20.00", "addons": "0.00", "projected_overage": "53.90", "zone2": "0.00", "discount": "2.00",
              "subtotal": "71.90", "vat": "14.38", "total": "86.28"},
 "suggestions": [{"addon": "data_boost", "name": "Data Boost 10 GB", "price": "8.00", "avoids": "11.40", "text": "Add Data Boost 10 GB for 8.00 to avoid about 11.40 in extra data charges"}],
 "alerts": [{"kind": "usage", "severity": "warning", "text": "Minutes: 95.0% used"}],
 "addons": [{"addon": "talk_500", "name": "Talk 500", "cycle": "2026-11", "price": "5.00"}],
 "daily_data": [{"date": "2026-11-01", "mb": 0}], "fair_use_exceeded": false}
```

Alert `kind`: `usage | limit | projection | roaming | fair_use`; severity `danger` (limit), `warning`, `info` (roaming).

Advisor: `{"line", "as_of", "cycles": ["2026-08","2026-09","2026-10"], "current_plan": "plus20", "plans": [{"plan": "start5", "name": "Start 5", "monthly_fee": "10.00", "costs": ["21.80","33.80","43.80"], "average": "33.13"}, …], "recommended": "plus20", "recommended_name": "Plus 20", "saving": "0.00", "message": "You are on the best plan for your usage"}`.
Messages: `Switch to <name> and save <saving> a month` (saving > 0); `You are on the best plan for your usage` (recommended is current); `<name> costs the same as your current plan` (tie, other plan); `Not enough history for advice yet` (no cycles; `recommended` null).

Plan change preview: `old` / `new` = `{plan, name, days, fee_prorated}` (old: the plan the line is on before the change, days in the cycle of the effective date; `0.00` and 0 days if none) and `new.allowances = {data_mb, minutes, sms}`; `fee_lines` = all fee lines of that cycle after the change.

## 6. Algorithms (pseudocode and worked examples)

**Cycle:** `cycle_of(d) = d[:7]`; `days = calendar.monthrange(y, m)[1]`; `start = cycle + "-01"`; `end = cycle + "-" + days`.

**Usage (BR-2, BR-3):** for each record of the line in the cycle (`timestamp[:7] == cycle`):
`voice → ceil_div(seconds, 60)`; zones `home, zone1` → `data, minutes, sms`; `zone2` → `z2_*`.
Example (Oct, Sam, voice home): 1830→31, 2405→41, 600→10, 3599→60, 61→2, 1200→20 = 164.

**Allowance (BR-5):** `ref = as_of if cycle_of(as_of) == cycle else cycle_end`; `plan = last history entry with from <= ref`
(or the first entry); `allowance = plan value (None stays None) + Σ add-on values for the cycle`; World Pass adds `z2_data`, `z2_minutes`.

**Fee lines (BR-4):** for entry *i* of the sorted history: `seg_start = max(from, cycle_start, line.start_date)`,
`seg_end = min(next.from − 1 day, cycle_end)`; `days = seg_end − seg_start + 1` (skip if ≤ 0);
`cents = half_up_div(fee × days, days_in_cycle)`. Example: 1000×20÷31 = 645.16 → 645; 2000×11÷31 = 709.68 → 710.

**Out-of-bundle (BR-6):** `data_over = max(0, used − allowance)`, `blocks = ceil_div(data_over, 100)`, `cents = blocks × 20`;
voice `over × 10`; SMS `over × 5`; unlimited (None) → 0. Zone 2: `data = max(0, z2_data − pass_data)`, `blocks = ceil_div(data, 100)` → 100 each;
`minutes = max(0, z2_minutes − pass_minutes) × 150`; `sms × 30`. Example: Oct data 22,000 − 20,480 = 1,520 → 16 blocks → 320.

**Bill (BR-7, BR-8, BR-12):**
```text
lines = fee lines + add-on lines (per add-on: count, price) + [data_over, voice_over, sms_over, z2_data, z2_voice, z2_sms with cents > 0]
fees = Σ fee cents
discount = half_up_div(fees × 10, 100) if loyalty_eligible else 0         # 1355 → 135.5 → 136
subtotal = Σ lines − discount
vat = round_half_up(subtotal × vat_rate / 100)   # Decimal; 2529 × 20% = 505.8 → 506
total = subtotal + vat
loyalty_eligible: whole months(start_date → cycle_start) >= 24, where months = (y2−y1)×12 + (m2−m1) − (d2 < d1)
```
Example: 645 + 710 + 320 + 300 + 600 + 90 − 136 = 2529; VAT 506; total 3035.
Fair use: `plan.data is None and used_data > 204800` → `fair_use_exceeded = true`, no charge.

**Forecast (BR-9, BR-10):** `elapsed = day(as_of)`, `dim = days_in_cycle`; `projected = ceil_div(used × dim, elapsed)` for data, minutes, SMS
(shown for every plan); `over = max(0, projected − allowance)` (0 when unlimited); charge by BR-6 with the cycle's allowances.
`estimate`: `fees + addons + projected charges + zone 2 charges so far − discount` → VAT → total.
Example: 17,408×30÷20 = 26,112; over 5,632 → 57 blocks → 1140; minutes 950×30÷20 = 1425; over 425 → 4250; 2000 + 1140 + 4250 − 200 = 7190; VAT 1438; total 8628.

**Suggestions (AC-7.2):** for `data_boost, talk_500, world_pass` with count < 3 in the cycle:
`avoids = base_total − total_with_one_more_addon` (projected charges + zone 2 so far); suggest if `price < avoids`.
Text: `Add {name} for {price} to avoid about {avoids} in extra {data|minute|roaming} charges`. Order: data_boost, talk_500, world_pass.

**Alerts (REQ-6):** (1) for data, minutes, SMS with a limit: `pct_exact = used / allowance`; ≥ 100 % → `"{Label}: limit reached"` (kind `limit`), else ≥ 80 % →
`"{Label}: {pct:.1f}% used"` (pct half up); sorted by exact ratio, highest first (stable: data, minutes, SMS). (2) projected over > 0 with a limit: sorted by projected charge, highest first:
data `"At this rate you will go over your data by 5.50 GB"`, minutes `"… your minutes by 425 minutes"`, SMS `"… your SMS by N messages"`. (3) any zone 2 record in the cycle → roaming text.
(4) unlimited data and `used > 204800` → fair-use text. Labels: `Data`, `Minutes`, `SMS`.

**Advisor (BR-11):** `cycles = last 3 cycles before cycle_of(as_of) whose end >= line.start_date` (oldest first);
for each plan: `cost(c) = fee + overage_charges(summary(home+zone1 of c), plan allowances).cents`; `average = half_up_div(Σ cost, n)`;
`recommended = min(average, fee)`; `saving = avg(current) − avg(recommended)`.
Example Sam, Start 5, Aug: 1000 + 9 blocks (180) + 100 min (1000) = 2180; averages (2180+3380+4380)/3 = 3313.3 → 33.13.

**Plan change:** valid `effective_date ∈ {as_of, first day of next month}`; `plan` differs from the plan on `effective_date`;
new history = old + `{plan, from: effective_date}` (a same-date entry is replaced); preview = `fee_lines(new_line, cycle_of(effective_date))`.
Example: Sam → Max Unlimited on 2026-11-20: Plus 20 19 days → 1267; Max 11 days → 1283.

**Add-ons:** `add`: count of `(line, addon, cycle)` must be < 3. `remove`: `cycle == cycle_of(as_of)` and at least one purchase; removes one.

**Usage list (indicative charges, A7):** records of the cycle in time order; running counters per counted type and zone 2; the part of a record above the allowance
(or World Pass) is priced `data: part × 20 ÷ 100`, `voice: minutes × 10`, `sms × 5` (zone 2: 100 ÷ 100 MB, 150, 30), rounded half up per record.

**Import (REQ-8):** see §7; duplicate key = `(timestamp, line, type, zone, quantity)` against existing records and earlier valid rows.

## 7. Validation and error handling

| Where | Check | Message (path) |
|---|---|---|
| server | Content-Length missing/invalid → 400 `body`; > 1,048,576 → 413 | `Request body is larger than 1 MB` |
| server | invalid JSON or not an object | `Request body must be valid JSON` (`body`) |
| api | `account` missing / not an object | `account is required` (`account`) |
| validation | lines 1–5 | `An account has 1 to 5 lines` (`account.lines`) |
| validation | MSISDN `^\d{4} \d{3} \d{4}$`, unique | `MSISDN must look like 0700 555 0101`; `MSISDN … is used by more than one line` (`account.lines[i].msisdn`) |
| validation | name 1–30 characters | `name must have 1 to 30 characters` |
| validation | `start_date` real date | `start_date must be a real date YYYY-MM-DD` |
| validation | `plan_history` non-empty, plan known, dates real and ascending | `plan_history needs at least one entry`; `plan must be one of start5, plus20, max`; `from must be a real date YYYY-MM-DD`; `plan_history dates must be in ascending order` |
| validation | `addons` entries known, cycle valid, ≤ 3 per cycle | `addon must be one of data_boost, talk_500, world_pass`; `cycle must look like YYYY-MM` |
| validation | `vat_rate` number 0–100 | `vat_rate must be a number from 0 to 100` |
| validation | usage record fields (same rules as import) | `account.usage[i].<field>` |
| api | `cycle` required / `YYYY-MM` real month; `as_of` required / real date; `line` required for overview, advisor, usage, add-ons, plan change and known | messages in the Gherkin scenarios |
| engine | add-on and plan-change rules | `Data Boost 10 GB can be bought at most 3 times per cycle and line`, `Talk 500 was not bought for this cycle`, `An add-on can only be removed in the current cycle`, `Effective date must be today (D) or the first day of the next cycle (D2)`, `The line is already on Plus 20` |
| importer | file > 1 MiB → `The file is larger than 1 MB`; empty → `The file is empty`; > 10,000 data rows → `The file has more than 10,000 rows` (all 400, path `csv`) | |
| importer | missing columns → row 1 `missing column: zone`; row width → `row has N columns, expected M`; timestamp, line, type, zone, quantity messages as in the requirements | `{row, message}` |

The page shows API errors in a toast (and inside dialogs); unexpected server errors give 500 `{"errors": [{"path": "server", "message": "Unexpected error"}]}` without details.

## 8. Non-functional design

- **Performance:** one pass groups records by line and cycle (`timestamp[:7]`); per call the cost is O(records). Timestamp validation uses a regex plus `datetime.fromisoformat`. 10,000 records ≈ tens of ms.
- **Limits:** body ≤ 1 MiB (10,000 compact records fit), CSV ≤ 1 MiB and ≤ 10,000 rows, quantity ≤ 1e9, ≤ 5 lines, bill `records` capped at 200. `ThreadingHTTPServer` with a socket timeout of 10 s.
- **Security:** no secrets or files written; static files served only from `static/` by exact allow-list names (no path traversal); response headers `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Content-Security-Policy: default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:`; no cookies; the page escapes all text it inserts (`esc()`), no `eval`; CSV cells are never interpreted as formulas because the bill CSV export prefixes cells starting with `= + - @` with `'` only for text, not numbers.
- **Accessibility:** native `<dialog>`, visible `:focus-visible` outline (3 px), every input has a `<label>`, rings and chart have `role="img"` with `aria-label` and a visually hidden table, status messages in an `aria-live` region, `lang="en"`, buttons are `<button>`, tabs are links in a `<nav aria-label>` with `aria-current="page"`, reduced-motion respected.
- **Contrast (WCAG AA, computed):** light: text `#25282B` on white 14.8, on `#F2F2F2` 13.2; red `#E60000` on white 4.81 (red text only on white cards); white on red 4.81 (header, primary buttons); turquoise `#007C92` on white 4.89; green `#008A00` on white 4.53; amber `#FECB00` with `#25282B` 9.7; muted text `#595F66` on white 6.45, on `#F2F2F2` 5.77. Dark: text `#F2F2F2` on `#1A1A1A` 15.6, on `#262626` 13.5; red text `#FF4D4D` on `#262626` 4.63, on `#1A1A1A` 5.32; info `#4DC3D9` on `#262626` 7.3; green `#5CD65C` on `#262626` 8.1; amber with dark text `#1A1A1A` 11.4. Text on the page background (not on a card) is always the main or muted grey.
- **Layout:** CSS grid of cards; 16 px radius; pill buttons; `font-variant-numeric: tabular-nums`; below 768 px (`max-width: 767px`) the tabs move to a fixed bottom bar and cards stack in one column.

## 9. Test design

- **Gherkin** (`features/`), runner `tests/gherkin_lite.py`, steps in `tests/steps/`:
  - `common.py`: context helpers: `ctx.account`, `ctx.as_of`, `ctx.result`, `ctx.status`; `post(ctx, path, body)` calls `api.dispatch` directly, or HTTP when `ctx.http` is set (`Given requests go over HTTP`) using a server started once in a background thread on a free port.
  - Given steps build data: the sample account, a one-line test account, usage records, plan changes, bought add-ons, generated records. When steps call endpoints. Then steps read the JSON with a path syntax (`a.b[0].c`, `list[*].x`) and compare as text (`null`, `true`, `false`, ints, strings).
  - `ui.py`: static-file checks (source contains/does not contain a text, no external URLs, standard-library imports only).
- **Unit tests** (`tests/test_engine.py`, `python -m unittest`): rounding helpers, cycle maths (leap year), month counting, per-record charge allocation, CSV edge cases (quotes, BOM, CRLF), validation messages, plan-change history replacement, performance guard.
- **Manual** items M1–M15 in `docs/traceability.md`.

## 10. Deployment

Render web service, runtime `python`, plan `free`, region `frankfurt`, build command `echo no build`, start command `python server.py`,
port from `PORT` (default 8000; the server binds `0.0.0.0`), health check path `/healthz`, auto deploy on the published branch. No environment variables, no persistent disk.
