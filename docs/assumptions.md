# Assumptions and open questions

| # | Open point | Assumption taken |
|---|---|---|
| A1 | The spec text of BR-11 says `homezone1`. | Typo for `home` + `zone1`. |
| A2 | "1 MB" (AC-8.4, AC-10.6). | 1 MB = 1,048,576 bytes. A request body or CSV file above that is rejected (413 for bodies, 400 with a message for a CSV inside a smaller body). 10,000 compact usage records fit in that limit. |
| A3 | Where the VAT rate lives. | In the account object as `vat_rate` (percent, 0–100, up to 2 decimals), so the stateless API gets it with the account. The Settings screen edits it. |
| A4 | AC-10.5 `valid` type. | `valid` is the number of valid rows; extra keys `valid_rows` (row numbers) and `records` (parsed records) are added. Row errors are `{row, message}`. |
| A5 | The API must be stateless (AC-9.1), but the UI needs plan changes, add-on purchases, usage lists and import. | Extra endpoints take the account and return the changed account: `/api/usage`, `/api/usage/import`, `/api/addon/add`, `/api/addon/remove`, `/api/plan/change`. The browser stores the result. |
| A6 | Alert thresholds (80 %, 100 %). | Compared on the exact ratio, not on the rounded 1-decimal figure. |
| A7 | "Charge if any" per usage record. | Indicative: records are taken in time order; the part of a record beyond the allowance (or beyond the World Pass for zone 2) is priced at the BR-6 unit rate and rounded half up. The bill (block rounding) is authoritative; the page says so. |
| A8 | Daily chart. | Counts data of zones `home` and `zone1` (the counted zones), so the bars add up to "used". |
| A9 | Plan-change effective date. | Only today (the as-of date) or the 1st day of the next month; it must differ from the current plan and from an existing change date. |
| A10 | Add-on cycle. | The UI buys for the as-of cycle only; the API accepts any valid cycle (needed for test data). Removal only when the cycle is the as-of cycle (AC "same cycle"). |
| A11 | Line not yet active in a cycle. | Plan fee is pro-rated from the line's start date; a cycle fully before the start date has an empty bill (total 0.00) and is skipped by the plan advisor. |
| A12 | "Closed cycle". | Any cycle before the month of the as-of date. The bill API also accepts the current cycle (using the plan on the as-of date when `as_of` is given). |
| A13 | "Full months" for loyalty. | Whole calendar months from the start date to the first day of the cycle (a month counts when the day of month has been reached). |
| A14 | No UI to add or remove lines. | REQ-1 limits an account to 1–5 lines, enforced by validation; no screen for line management is specified, the sample account has two lines. |
| A15 | Account view. | The Bills tab sums all lines; the Overview shows an account card summing the estimated bills of all lines. |
| A16 | Quantity upper bound. | Quantity must be 1 to 1,000,000,000 to avoid absurd values. |
| A17 | Overlong CSV rows / extra columns. | A row with a different number of columns than the header gets the error "row has N columns, expected M". Blank lines are skipped (they still count in row numbers). |
| A18 | World Pass allowances stack per purchase (up to 3), and zone 2 voice/data blocks are computed on the cycle total after subtracting them. |
| A19 | Add-ons on an unlimited resource | Data Boost / Talk 500 add nothing when the plan is already unlimited for that resource (no suggestion is made either). |
| A20 | Contrast and layout (REQ-11, section 4.1). | Checked by reading colour values (ratios computed in the LLD) and by a manual check of the page; not Gherkin-testable. |
