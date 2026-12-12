# Assumptions and open questions

IDs: the requirements already carry REQ / AC / BR / NFR IDs; they are kept as they are.

| # | Open question | Assumption taken |
|---|---|---|
| A1 | Does `/api/report` get the list of categories? AC-1.2 needs to know which categories are income or expense. | `/api/report` and validation accept an optional `categories` object `{"expense": [...], "income": [...]}`. When absent, the built-in categories of the glossary are used. The page always sends its categories (built-in plus custom). |
| A2 | Format of `budgets`, `recurring`, `goals` in the API. | `budgets` = `{"YYYY-MM": {"Category": "1500.00"}}` (insertion order is kept and is the display order). `recurring` = list of `{id, description, category, amount, type, day, start, end?}`. `goals` = list of `{id, name, target, saved, monthly}`. Transactions = `{id, date, description, category, amount, type, note?}`. Money input may be a string or a number; it is always parsed as a decimal text, never as a float. |
| A3 | "Half up" for negative numbers (Net change −9.71 %). | Ties round away from zero (−9.75 → −9.8), so rounding is symmetric. |
| A4 | BR-7 when the previous value is negative (Net). | The denominator is the absolute value of the previous value, so a rise is always shown as a rise. Identical to the literal rule for positive values. |
| A5 | BR-7 when previous and current are both 0. | Shown as `"0.0"` (no change). "new" only when the previous value is 0 and the current is not. |
| A6 | Status at the 100 % border (limit 1000.00, spent 1000.01 → 100.0 % after rounding). | Status "over" whenever spent > limit (exact cents); otherwise "near" when the rounded percentage ≥ 80.0, else "under". For all other values this equals BR-6. |
| A7 | Percentage of a budget whose limit is 0. | Percentage is `null` (shown "—"); status "over" if there is spending, else "under". |
| A8 | Savings-rate change vs previous month. | The card shows the change of income, expenses and net only. The savings-rate card shows the previous month's rate instead. |
| A9 | The dashboard shows the savings rate with 2 decimals, the API with 1. | The API returns both: `savings_rate` ("55.9") and `savings_rate_2dp` ("55.87"). |
| A10 | Import error messages when a row has several problems. | One error entry per row; all problems of the row are joined with "; ". Fields are checked in this order: date, description, type, category, amount, note. |
| A11 | Duplicates are compared case-sensitively on (date, description, amount, type, category). An unknown category name matches an existing category case-insensitively (the existing spelling wins). | As stated. |
| A12 | Edit/export/validate logic location. | To keep one source of truth (and testable without a browser), validation, transaction listing (search, filter, sort, paging, totals), CSV export, CSV preview and "edit a recurring rule from month M" are server functions exposed as JSON endpoints (`/api/transactions/validate`, `/api/transactions/list`, `/api/export/csv`, `/api/recurring/edit`). They are stateless: the page sends its data in each call. |
| A13 | AC-2.4: how is "current and future months only" stored? | Editing a rule effective from month M ends the old rule at M−1 and starts a new rule (new id) at M with the changes. If the rule starts at or after M, it is changed in place. |
| A14 | Goal projected month, "selected month + months remaining". | Months remaining are counted from the selected month; projection is `YYYY-MM`. Goals beyond 120 months get the alert (AC-6.2) and still show their projection. |
| A15 | Generated recurring transactions in the Transactions list cannot be edited or deleted one by one. | The row action opens the rule instead ("Edit rule"). Duplicate creates a normal transaction. |
| A16 | Browser features (localStorage, drag-and-drop, focus trap, responsive layout, charts) cannot be run without a browser here. | They are covered by manual checks listed in `docs/traceability.md`. The server serves static files that are checked automatically for external URLs and for the key accessibility markers. |
| A17 | Bulk "Change category". | Applies to selected rows whose type matches the chosen category's type; the toast says how many rows changed. |
| A18 | The transactions page shows the selected month only. | As stated; "All months" is available for export only and contains the stored transactions (recurring rules are in the JSON backup). |
| A19 | "First day of the week" has no calendar to act on. | The setting is stored and saved in backups; the page has no week view, so it has no visible effect yet. |
| A20 | Colour contrast (AC: every colour pair meets WCAG AA). | The brand colours are used for fills and chart marks; text uses darker (light theme) or lighter (dark theme) variants of the same hues so text pairs reach 4.5:1. Contrast was chosen by calculation, not measured in a browser. |
| A21 | Recurring rule "delete". | The page offers "Stop": the rule ends the month before the selected month (removed if it starts in or after it), with an Undo toast. |
| A22 | Rules and goals have no dedicated validation endpoint. | The page validates them by sending the candidate data to `/api/report` and showing the field errors it returns. |
