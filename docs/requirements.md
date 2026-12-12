# Spendwise: household budget dashboard (demo requirements)

Version 1.0 · Status: ready for build · Owner: Product (demo) · Delivered by: the platform's Delivery agent

## 1. Context and goal

Households track spending in spreadsheets that are tedious to keep and hard to read. **Spendwise** is a single-page
web app where a person records income and expenses, sets a monthly budget per category, tracks savings goals, and sees
at a glance where the money went, which budgets are at risk, and when each goal will be reached.

**Success measures for the demo**
- From an empty app, "Load sample data" shows a complete dashboard in one click.
- Adding a transaction updates every number and chart on the dashboard without a page reload.
- Every amount is exact to the cent; the same data always gives the same numbers.
- The app looks professional on a 1440 × 900 screen and stays usable on a 390 px wide phone.

## 2. Users

| Persona | Need |
|---|---|
| Household manager (main user) | Records transactions, sets budgets, reviews the month |
| Partner | Looks at the dashboard and the budget alerts |
| Integrator | Uses the same calculations through a JSON API |

## 3. Glossary

| Term | Meaning |
|---|---|
| Transaction | One income or expense: date, description, category, amount, type (income or expense), optional note |
| Category | A label for transactions. Expense categories: Housing, Food, Transport, Utilities, Health, Entertainment, Shopping, Other. Income categories: Salary, Freelance, Other income. Users can add their own |
| Recurring rule | A template that creates a transaction every month on a given day (for example rent, subscriptions) |
| Budget | A monthly spending limit for one expense category |
| Goal | A savings target with an amount already saved and a planned monthly contribution |
| Month | A calendar month, written `YYYY-MM`; the dashboard always shows one selected month |

## 4. Screens and user experience

### 4.1 Layout and visual design
- **App shell:** a left sidebar (collapsible to icons; becomes a bottom tab bar under 768 px) with the logo
  "Spendwise" and links: Dashboard, Transactions, Budgets, Goals, Import / Export, Settings. A top bar with the month
  picker (previous / next arrows and the month name, for example "November 2026"), a "+ Add transaction" primary
  button, and a light/dark theme toggle.
- **Design system:** cards with 12 px radius and a soft shadow; 8 px spacing grid; a system font stack; colours:
  primary indigo `#4F46E5`, income green `#16A34A`, expense red `#DC2626`, warning amber `#D97706`, neutral greys;
  every colour pair meets WCAG AA contrast in both themes. Amounts use tabular figures and are right-aligned; income is
  shown with "+" in green, expenses with "−" in red.
- **Feedback:** toasts (bottom right, 4 seconds) after add, edit, delete, import and settings changes; an "Undo" link in
  the toast after a delete; empty states with an illustration-free message and a call to action ("No transactions in
  November yet. Add one or load sample data.").
- **Modals:** add/edit transaction, add/edit recurring rule, add/edit goal. They trap focus, close with Esc, and show
  field errors under each field.

### 4.2 Dashboard
- **KPI cards (top row):** Income, Expenses, Net (income − expenses), Savings rate (net ÷ income, as a percentage).
  Each card shows the change against the previous month (for example "▲ 4.2% vs October").
- **Spending by category:** a donut chart with the total in the centre and a legend with amount and percentage; hovering
  or focusing a slice shows a tooltip; clicking a slice opens Transactions filtered to that category.
- **Income vs expenses, last 6 months:** grouped bar chart ending with the selected month.
- **Budget health:** one progress bar per budgeted category with spent / limit and a status colour (BR-6).
- **Alerts:** a list of messages, for example "Transport is over budget by 15.00", "Food is at 97.6% of its budget" (REQ-6).
- **Goals summary:** each goal with a progress ring and its projected completion month (BR-8).
- **Recent transactions:** the last 5 of the month, with a "View all" link.

### 4.3 Transactions
- A table: date, description, category (coloured chip), amount, type, recurring icon when created by a rule.
- Search box (description and note, case-insensitive, updates as you type), filters (type, category, amount range),
  sort by any column (date descending by default), pagination of 20 rows with "Showing 21–40 of 57".
- Row actions: edit, duplicate, delete (with undo). Bulk select with "Delete selected" and "Change category".
- A footer row with the total income, total expenses and net of the **filtered** rows.

### 4.4 Budgets
- One row per expense category: monthly limit (editable inline), spent this month, remaining, a progress bar, status.
- "Copy last month's budgets" button. Total budget and total spent at the bottom.

### 4.5 Goals
- Cards with name, target, saved, monthly contribution, progress ring, projected completion month, and an "Add money"
  action that increases "saved" (and records nothing else).

### 4.6 Import / Export
- Import a CSV file (drag-and-drop area or file picker). Before saving, show a preview: rows to import, rows skipped as
  duplicates, rows with errors and the reason for each (row number + message). "Import N rows" confirms.
- Export the transactions of the selected month, or of all months, as CSV; export everything (transactions, recurring
  rules, budgets, goals, settings) as a JSON backup; restore from a JSON backup (with a confirmation dialog).

### 4.7 Settings
- Currency symbol (default "€"), first day of the week, theme (light, dark, system), manage custom categories (add,
  rename, delete when unused), "Load sample data", "Reset all data" (confirmation dialog that requires typing RESET).

## 5. User stories and acceptance criteria

### REQ-1 Record transactions
- AC-1.1 A transaction has a date (`YYYY-MM-DD`, a real calendar date), a description (1–80 characters), a category
  that exists, an amount greater than 0 and at most 1,000,000.00 with at most 2 decimals, a type (income or expense)
  and an optional note (up to 200 characters).
- AC-1.2 Expense categories can only be used with expenses and income categories only with income.
- AC-1.3 Edit, duplicate and delete work as described in 4.3; delete can be undone for 4 seconds.

### REQ-2 Recurring rules
- AC-2.1 A rule has a description, category, amount, type, day of month (1–31), a start month and an optional end month.
- AC-2.2 For each month from start to end (inclusive), the rule produces one transaction dated on its day, or on the
  last day of the month when the month is shorter (day 31 in November → 30 November) (BR-3).
- AC-2.3 Generated transactions are marked as recurring and appear in all totals, charts and the transaction list.
- AC-2.4 Editing a rule changes the generated transactions of the current and future months only.

### REQ-3 Monthly budgets
- AC-3.1 A budget is a limit (≥ 0.00) for one expense category and one month; a month without its own budgets uses the
  latest earlier month's budgets.
- AC-3.2 Spent, remaining and percentage follow BR-5; status follows BR-6.

### REQ-4 Dashboard figures
- AC-4.1 Income, expenses, net and savings rate follow BR-4 for the selected month.
- AC-4.2 Spending by category lists every expense category with spending in the month, largest first, ties by name.
- AC-4.3 The 6-month series has one entry per month, oldest first, with zeros for months without data.
- AC-4.4 The change against the previous month follows BR-7.

### REQ-5 Savings goals
- AC-5.1 A goal has a name (1–40 characters), a target (> 0), saved (≥ 0) and a monthly contribution (≥ 0).
- AC-5.2 Progress and the projected completion month follow BR-8.

### REQ-6 Alerts
- AC-6.1 One alert per category that is over budget ("X is over budget by A") and per category at 80% or more but not
  over ("X is at P% of its budget"); over-budget alerts first, then by percentage, highest first.
- AC-6.2 A goal that will not be reached within 10 years gets the alert "Goal X will not be reached at the current
  contribution".

### REQ-7 Import and export
- AC-7.1 CSV import accepts a header row `date,description,category,amount,type[,note]` in any column order, comma
  separated, UTF-8, fields quoted with double quotes when needed.
- AC-7.2 Each row is validated like AC-1.1; invalid rows are reported with their row number (the header is row 1) and
  are not imported; valid rows are imported.
- AC-7.3 A row identical to an existing transaction (same date, description, amount, type and category) or to an earlier
  row in the same file is a duplicate and is skipped and counted.
- AC-7.4 An unknown category is created as a custom category of the row's type; the preview lists the new categories.
- AC-7.5 CSV export writes the same columns with a header row; importing an exported file into an empty app gives the
  same transactions (round trip).
- AC-7.6 Files above 1 MB or with more than 5,000 rows are rejected with a clear message.

### REQ-8 Persistence and sample data
- AC-8.1 Data is kept in the browser (localStorage) and survives a page reload; nothing personal is stored on the server.
- AC-8.2 "Load sample data" replaces the data with the dataset in section 8 and selects November 2026.
- AC-8.3 JSON backup and restore round-trip all data exactly.

### REQ-9 API (used by the page and by integrators)
- AC-9.1 `POST /api/report` takes `{month, transactions, recurring, budgets, goals}` and returns the figures for that
  month: KPIs with previous-month changes, spending by category, the 6-month series, budget lines with status, alerts,
  goals with progress and projected month, and the generated recurring transactions of the month.
- AC-9.2 `POST /api/import/preview` takes `{csv, existing}` and returns `{valid: [...], duplicates: n, errors: [{row,
  message}], new_categories: [...]}`.
- AC-9.3 `GET /api/sample` returns the sample dataset of section 8. `GET /healthz` returns `{"status": "ok"}`.
- AC-9.4 Invalid input returns HTTP 400 with `{"errors": [{"path", "message"}]}`; bodies above 1 MB return HTTP 413.
- AC-9.5 Money in the API is a string with exactly 2 decimals (`"1500.00"`); percentages are strings with 1 decimal
  (`"97.6"`).

### REQ-10 Usability and accessibility
- AC-10.1 Every action works with the keyboard; focus is visible; every form field has a label.
- AC-10.2 Every chart has a text alternative: a visually hidden table with the same numbers.
- AC-10.3 The layout adapts at 768 px (bottom tab bar, cards in one column, the table scrolls horizontally).
- AC-10.4 Theme follows the setting; "system" follows the operating system preference.

## 6. Business rules

| ID | Rule |
|---|---|
| BR-1 | All money is computed in whole cents (integers). No floating-point arithmetic on money. |
| BR-2 | Totals for a month include actual transactions dated in that month and the recurring transactions generated for it. |
| BR-3 | A recurring rule generates its transaction on `min(day, last day of the month)`. |
| BR-4 | Income = sum of income; Expenses = sum of expenses; Net = Income − Expenses; Savings rate = Net ÷ Income × 100, rounded half up to 2 decimals for display on the dashboard (1 decimal in the API, AC-9.5); when Income is 0 the savings rate is shown as "—". |
| BR-5 | For a budgeted category: spent = sum of its expenses in the month; remaining = limit − spent (can be negative); percentage = spent ÷ limit × 100 rounded half up to 1 decimal; a limit of 0 with spending is "over". |
| BR-6 | Status: "under" when percentage < 80; "near" when 80 ≤ percentage ≤ 100; "over" when percentage > 100. |
| BR-7 | Change vs previous month = (this − previous) ÷ previous × 100, rounded half up to 1 decimal; shown as "new" when the previous value is 0. |
| BR-8 | Goal progress = saved ÷ target × 100 (1 decimal, at most 100.0). Months remaining = ceil((target − saved) ÷ monthly contribution); projected month = selected month + months remaining; when saved ≥ target the goal is "Reached"; when the contribution is 0 and the goal is not reached, there is no projection. |
| BR-9 | Sorting of equal values is stable and deterministic (by date, then description, then amount). |

## 7. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | Server: Python 3 standard library only. Page: plain HTML, CSS and JavaScript; charts drawn with inline SVG; no external libraries, fonts or CDNs. |
| NFR-2 | `POST /api/report` answers in under 300 ms for 5,000 transactions and 50 recurring rules. |
| NFR-3 | The dashboard updates in under 100 ms after a change for 1,000 transactions in the browser. |
| NFR-4 | Every acceptance criterion and business rule is covered by at least one Gherkin scenario (domain or HTTP level), or is listed in the traceability table with a manual check (visual design, focus trap, responsive layout). All scenarios pass before deploy. |
| NFR-5 | Deployed as a public web service on Render (free plan); the port comes from the `PORT` environment variable. |
| NFR-6 | No cookies, no analytics, no data sent anywhere except the app's own API. |
| NFR-7 | README with how to run, test and call the API, and screenshots described in words (no image files needed). |

## 8. Sample dataset and worked example (November 2026)

**Categories in use:** Housing, Food, Transport, Utilities, Entertainment, Health (expense); Salary (income).

**Transactions in November 2026**

| Date | Description | Category | Type | Amount |
|---|---|---|---|---|
| 2026-11-01 | Salary | Salary | income | 5000.00 |
| 2026-11-01 | Rent | Housing | expense | 1500.00 |
| 2026-11-03 | Supermarket | Food | expense | 120.40 |
| 2026-11-08 | Bakery and market | Food | expense | 85.10 |
| 2026-11-12 | Fuel | Transport | expense | 60.00 |
| 2026-11-14 | Pizza night | Food | expense | 48.00 |
| 2026-11-17 | Supermarket | Food | expense | 64.50 |
| 2026-11-20 | Electricity | Utilities | expense | 95.25 |
| 2026-11-22 | Taxi to airport | Transport | expense | 105.00 |
| 2026-11-27 | Restaurant | Food | expense | 72.30 |

**Recurring rules**

| Description | Category | Type | Amount | Day | From |
|---|---|---|---|---|---|
| Streaming subscription | Entertainment | expense | 15.99 | 5 | 2026-06 |
| Gym membership | Health | expense | 40.00 | 31 | 2026-06 |

**Budgets for November 2026:** Housing 1500.00, Food 400.00, Transport 150.00, Utilities 120.00, Entertainment 50.00,
Health 60.00.

**Goals:** Emergency fund: target 10000.00, saved 6500.00, monthly 500.00. New laptop: target 1800.00, saved
1800.00, monthly 0.00.

**Earlier months (for the 6-month chart and the "vs October" change):** for each of June to October 2026, one Salary
income of 5000.00 on the 1st, Rent 1500.00 on the 1st, and one Supermarket expense on the 10th of 300.00 (June), 320.00
(July), 280.00 (August), 310.00 (September), 350.00 (October). The two recurring rules also apply to these months.

**Expected results for November 2026**

| Figure | Expected |
|---|---|
| Generated recurring transactions | Streaming subscription on 2026-11-05 (15.99); Gym membership on 2026-11-30 (40.00, day 31 clamped) |
| Income | 5000.00 |
| Expenses | 2206.54 |
| Net | 2793.46 |
| Savings rate | 55.87% on the dashboard ("55.9" in the API) |
| Spending by category | Housing 1500.00 (68.0%), Food 390.30 (17.7%), Transport 165.00 (7.5%), Utilities 95.25 (4.3%), Health 40.00 (1.8%), Entertainment 15.99 (0.7%) |
| Budget lines | Housing 1500.00 / 1500.00, 100.0%, near · Food 390.30 / 400.00, 97.6%, near · Transport 165.00 / 150.00, 110.0%, over (remaining −15.00) · Utilities 95.25 / 120.00, 79.4%, under · Entertainment 15.99 / 50.00, 32.0%, under · Health 40.00 / 60.00, 66.7%, under |
| Alerts (in order) | "Transport is over budget by 15.00"; "Housing is at 100.0% of its budget"; "Food is at 97.6% of its budget" |
| October 2026 figures | Income 5000.00; Expenses 1905.99 (1500.00 + 350.00 + 15.99 + 40.00); Net 3094.01 |
| Change vs October | Income 0.0%; Expenses +15.8%; Net −9.7% |
| Goals | Emergency fund 65.0%, 7 months remaining, projected **June 2027**; New laptop 100.0%, "Reached" |

**CSV import example** (header is row 1):

```
date,description,category,amount,type,note
2026-11-28,Cinema,Entertainment,24.00,expense,
2026-11-28,Cinema,Entertainment,24.00,expense,
2026-11-29,Logo design,Consulting,750.00,income,"Logo, 2 rounds"
2026-11-31,Bookshop,Shopping,18.50,expense,
2026-11-30,Pharmacy,Health,-12.00,expense,
```

Expected preview: 2 valid rows (Cinema 24.00, Logo design 750.00 with the note "Logo, 2 rounds"), 1 duplicate (row 3),
2 errors: row 5 "2026-11-31 is not a real date", row 6 "amount must be greater than 0"; new categories: Consulting
(income).

## 9. Out of scope

Accounts and login, bank connections, several currencies in one dataset, shared households across devices, receipts and
photos, server-side storage, notifications by e-mail.

## 10. Demo script (about 7 minutes, for recording)

1. Open WebUI, Delivery agent: paste this document, send "Deliver this: test cases, design, code, deploy."
2. The artifacts: feature files, `docs/LLD.md`, the traceability table.
3. The report: tests passed, coverage, the live URL.
4. The live app: Load sample data; click the Food slice; search "super"; add Cinema 30.00; raise Transport to 200.00;
   import the CSV; dark mode; phone width.
5. Change request (optional): "Add REQ-11: a yearly summary page with a 12-month table and a CSV export".
