# SplitFair: Low-level design

## 1. Overview and decisions
SplitFair is one Python process (`server.py`, `http.server`) that serves a static page and a stateless JSON API. All
logic is in one pure module `splitfair.py` (no I/O), so the same code is reached by domain tests, HTTP tests and the API.

| Decision | Rejected alternative | Why |
|---|---|---|
| Money as integer cents; amounts parsed from strings with a regex, never `float` | `decimal.Decimal` | Integers are simplest and make BR-1 provable; the format is tightly constrained (≤2 decimals) |
| Server validates everything; the page only shows server errors next to fields | Duplicating rules in JS | One source of truth; the page stays small |
| Page calls `POST /api/settle` with the whole state each time; state lives in the browser memory only | Server sessions | BR-7, NFR-6: nothing stored, no cookies |
| Validation collects all errors, then computes only if there are none | Fail on first error | AC-7.2 asks for a list; "nothing partly computed" |
| `ThreadingHTTPServer` | async framework | stdlib only (NFR-1) |
| Greedy settlement exactly as BR-5 | Optimal subset-sum minimisation | Required by BR-5; guarantees ≤ n−1 payments |

## 2. Diagrams
```mermaid
flowchart LR
  Browser[index.html + app.js] -- POST /api/settle --> Server[server.py handler]
  Browser -- GET / --> Server
  Server --> Core[splitfair.py: validate, split, balances, settle]
  Tests[tests/steps + unittest] --> Core
  Tests -- HTTP on free port --> Server
  Render[Render health check] -- GET /healthz --> Server
```
```mermaid
sequenceDiagram
  participant B as Browser
  participant S as server.py
  participant C as splitfair.py
  B->>S: POST /api/settle {group, expenses}
  S->>S: check Content-Length <= 102400 (else 413), parse JSON (else 400)
  S->>C: settle(data)
  C->>C: validate -> errors?
  alt errors
    C-->>S: ValidationFailed(errors)
    S-->>B: 400 {"errors":[{path,message}]}
  else ok
    C->>C: shares per expense, balances, greedy payments
    C-->>S: result dict
    S-->>B: 200 {people, expenses, balances, payments, message}
  end
```

## 3. Files
| File | Responsibility |
|---|---|
| `splitfair.py` | Pure logic: parsing money, validation, splits, balances, settlement, formatting |
| `server.py` | HTTP server, routing, size limit, JSON errors, static files, `PORT` |
| `static/index.html` | The single page (structure, labels, error areas) |
| `static/app.js` | State in memory, form handling, example loader, calls the API, renders results |
| `static/style.css` | Layout and focus styles |
| `tests/gherkin_lite.py` | Copy of the platform runner |
| `tests/steps/common.py`, `tests/steps/http_steps.py` | Step definitions (domain-level, HTTP-level) |
| `tests/test_splitfair.py` | Unit tests |
| `features/*.feature`, `docs/*` | Test cases and documents |
| `README.md`, `.render-service.json` | Usage, hosting |

## 4. Data model
Request (JSON): 
```
Request  { group: [str], expenses: [Expense] }
Expense  { description: str, amount: str "12.50", payer: str, split: Split }
Split    = {type:"equal", participants:[str]}
         | {type:"weights", weights:{name: int 1..100}}      # key order = listing order
         | {type:"exact", shares:{name: str "20.00"}}
```
Response 200:
```
Result { message: str,
         people: [str],
         expenses: [{index:int, description:str, shares:{name: str}}],   # per-expense shares, listing order
         balances: [{name:str, paid:str, share:str, balance:str}],       # group order
         payments: [{from:str, to:str, amount:str}] }
```
Error 400: `{"errors":[{"path":"expenses[0].amount","message":"..."}]}`.
Internal: money = `int` cents; group = list of canonical names; `key = name.strip().lower()` for lookup.

## 5. Interfaces
`splitfair.py`:
```python
class ValidationFailed(Exception): errors: list[dict]
def parse_cents(text) -> int                  # raises ValueError(message); "12.5"->1250
def format_cents(cents: int) -> str           # 1250 -> "12.50", -5 -> "-5.00"
def split_equal(cents: int, n: int) -> list[int]
def split_weighted(cents: int, weights: list[int]) -> list[int]
def compute_balances(group, paid, shares) -> list[int]
def settle_payments(group, balances) -> list[tuple[int,int,int]]   # (debtor idx, creditor idx, cents)
def validate(data) -> tuple[parsed | None, errors]
def settle(data) -> dict                       # raises ValidationFailed
```
HTTP: `GET /` and `/static/*` pages (`/app.js`, `/style.css`); `GET /healthz` → 200 `{"status":"ok"}`;
`POST /api/settle` → 200 / 400 / 413; other path 404 `{"errors":[{"path":"","message":"Not found"}]}`; wrong method on a known path 405 with `Allow` header.
`curl -X POST $URL/api/settle -H 'Content-Type: application/json' -d '{"group":["Ana","Bo"],"expenses":[{"description":"Lunch","amount":"20.00","payer":"Ana","split":{"type":"equal","participants":["Ana","Bo"]}}]}'`
→ `{"message":"1 payment settles the group","people":["Ana","Bo"],...,"payments":[{"from":"Bo","to":"Ana","amount":"10.00"}]}`

## 6. Algorithms
**Money parse** `^\d+(\.\d{1,2})?$` → `int(whole)*100 + int(frac.ljust(2,"0"))`. Else error: not text → "Amount must be given as text like 12.50"; more than 2 decimals ("\d+\.\d{3,}") → "Amount can have at most 2 decimal places"; otherwise "Amount must be a number like 12.50". Then `> 0` else "Amount must be greater than 0"; `<= 100000000` else "Amount must be at most 1,000,000.00".

**Equal (BR-2):** `q, r = divmod(c, n)`; share[i] = q + (1 if i < r else 0). 10.00/3 → q=333, r=1 → 334,333,333.

**Weighted (BR-3):** `T = sum(w)`; `base[i] = c*w[i] // T`; `rem[i] = c*w[i] % T`; `left = c - sum(base)`; order indices by `(-rem[i], i)`; first `left` get +1. Example 100.00, weights 1,6,6: T=13, base 769,4615,4615 (sum 9999), rem 3,5,5 → left 1 → index 1 (Bo) → 7.69, 46.16, 46.15.

**Exact:** parse each share as a money string (0.00 allowed, see §7); `diff = amount - sum`; if `diff != 0` error "Shares add up to X but the amount is Y (difference D)" with D = `format_cents(diff)`.

**Balances (BR-4):** `balance[p] = paid[p] - share[p]` over all expenses; sum is 0 because each expense's shares sum to its amount.

**Settlement (BR-5):**
```
debt   = [(-b, i) for i, b in balances if b < 0]; credit = [(b, i) ... if b > 0]
loop while debt and credit:
   d = debtor with max amount, tie -> lowest group index; c = same for creditors
   x = min(d.amt, c.amt); emit (d.i, c.i, x); d.amt -= x; c.amt -= x; drop whichever is 0
```
Each step zeroes at least one person, the last step zeroes two → ≤ k−1 payments (k = non-zero balances). Worked example: debts Bo 8334, Cy 11333, Dee 5333; credit Ana 25000 → Cy→Ana 113.33, Bo→Ana 83.34, Dee→Ana 53.33.
Message: no payments → "Everyone is settled"; 1 → "1 payment settles the group"; n → "n payments settle the group".

## 7. Validation and errors (all in `splitfair.validate`)
| Path | Check | Message |
|---|---|---|
| (body) | JSON object | `""`: "Request body must be a JSON object" (400) |
| `group` | list of strings, 2–20 | "A group needs between 2 and 20 people" (also "group must be a list of names") |
| `group[i]` | non-string / empty after trim | "Name must be text" / "Name must not be empty" |
| `group[i]` | >30 chars | "Name must be at most 30 characters" |
| `group[i]` | case-insensitive duplicate | "Name "x" is already used (names are not case sensitive)" |
| `expenses` | list, ≤500 | "expenses must be a list" / "At most 500 expenses" |
| `expenses[i]` | object | "Expense must be an object" |
| `.description` | trimmed 1–60 | "Description must be 1 to 60 characters" |
| `.amount` | see §6 | see §6 |
| `.payer` | in group | "Payer "x" is not in the group" |
| `.split.type` | equal/weights/exact | "Split type must be equal, weights or exact" |
| `.split.participants` | list ≥1 | "Choose at least one participant" |
| `.split.participants[j]` | in group / not repeated | ""x" is not in the group" / ""x" is listed twice" |
| `.split.weights` | object ≥1 entry | "Choose at least one participant" |
| `.split.weights.NAME` | int (not bool) 1–100 | "Weight must be a whole number from 1 to 100" |
| `.split.shares` | object ≥1; sum = amount | "Choose at least one participant"; difference message of §6 |
| `.split.shares.NAME` | text matching the money regex (0.00 allowed; no max check, the sum check covers it); name in group, not repeated | "Share can have at most 2 decimal places" / "Share must be a number like 12.50" |

A negative share does not match the regex, so it gets "Share must be a number like 12.50". (Assumption A4 revised: zero exact shares are allowed.)
Errors for names in `weights`/`shares` objects use the path `...weights.NAME` with the name as the person typed it; unknown name → ""NAME" is not in the group". If group is invalid, name-based checks for expenses are skipped (no cascade of "not in the group").
Server: invalid JSON → 400 `path ""` "Body is not valid JSON"; body > 102400 bytes → 413 (decided from `Content-Length`; at most 1 MB is drained and discarded so the client reliably receives the answer, then the connection is closed); missing/invalid Content-Length → 411/400.

## 8. Non-functional design
- Performance: O(E·P + P²) pure Python; 20×200 runs in a few ms. `ThreadingHTTPServer` so slow clients don't block.
- Limits: 100 KB body, 500 expenses, 20 people, 30/60 char strings. JSON depth is bounded by the size limit.
- Security: the page inserts text with `textContent` only (no `innerHTML` with user data); no secrets; no cookies; static files are served from a fixed whitelist (no path traversal); headers `X-Content-Type-Options: nosniff`, `Cache-Control: no-store` for API.
- Accessibility: every input has a `<label>`; errors in `role="alert"` areas tied with `aria-describedby`; all controls are native elements (keyboard); visible focus style.

## 9. Test design
- `tests/steps/common.py`: domain-level steps call `splitfair.settle(...)` directly, build requests from the step text (`ctx.group`, `ctx.expenses`), and keep `ctx.result` or `ctx.errors`.
- `tests/steps/http_steps.py`: starts `server.make_server(0)` in a thread (before_scenario if the Background step is used), uses `http.client`; checks status, JSON, headers, page HTML (parsed with `html.parser`).
- Step vocabulary is in the features; a generated big group uses a fixed seed.
- Unit tests (`tests/test_splitfair.py`): `parse_cents`/`format_cents` round trips, split invariants over random inputs (sum equals amount, remainders ≤ 1 cent), settlement invariants over random balances (≤ k−1 payments, all zero), no `float` in `splitfair.py` (source scan), `PORT` handling.

## 10. Deployment
Render web service, runtime python, plan free, region frankfurt, build `echo no build`, start `python server.py`, port from `PORT` (default 8000, bind 0.0.0.0), health check path `/healthz`, autoDeploy on.
