# MyTelco self-care: usage, bills and plan advisor
Version 1.0 · Status: ready for build · Owner: Product
## 1. Context and goal
Mobile customers call the contact centre to ask three things: "How much of my bundle is left?", "Why is my bill this
amount?" and "Am I on the right plan?". **MyTelco Self-care** answers all three in a web app: a usage dashboard for each
line on the account, an itemised bill that explains every charge, a forecast for the current cycle, add-on bundles,
and a plan advisor based on the last three months.
MyTelco is a fictional operator: all names, numbers and prices in this document are sample data. The app must
not use the name, logo or trademarks of any real operator.
**Success measures**
- "Load sample data" shows a complete account with two lines in one click.
- Every charge on a bill can be traced to a rule and to usage records; totals are exact to the cent.
- Adding an add-on bundle changes the forecast immediately (worked example 8.2: from 86.28 to 37.20).
- The app looks like a polished operator self-care portal on a 1440 × 900 screen and works on a 390 px phone.
## 2. Users
| Persona | Need |
|---|---|
| Account holder (main user) | Sees all lines, bills and charges; buys add-ons; follows the plan advice |
| Line user | Checks how much of the bundle is left and when the cycle resets |
| Contact-centre agent | Explains a bill line by line to a caller (same screens) |
| Integrator | Uses the same calculations through a JSON API |
## 3. Glossary
| Term | Meaning |
|---|---|
| Account | A customer with one or more lines; bills are per line and summed per account |
| Line | A mobile number (MSISDN, written like `0700 555 0101`) with a user name, a plan, a start date and add-ons |
| Plan | Monthly fee and allowances for data, minutes and SMS (section 6.1) |
| Cycle | The billing cycle: one calendar month, written `YYYY-MM` |
| Usage record | One event: timestamp, line, type `data`, `voice`, `sms`), zone `home`, `zone1`, `zone2`) and quantity (MB for data, seconds for voice, number of messages for SMS) |
| Zone | `home` = in the country; `zone1` = roaming in partner countries, counted like home; `zone2` = roaming elsewhere, charged separately |
| Add-on | An extra bundle bought for one cycle (section 6.2) |
| As-of date | The "today" the app uses; the sample data sets it to **2026-11-20** so that all numbers are repeatable |
## 4. Screens and user experience
### 4.1 Visual design (operator style, no real brand)
- **Brand:** the product name "MyTelco" with a simple logo of its own: a red circle with three white signal bars
  drawn in SVG. No real operator's name, logo or speech-mark symbol.
- **Colours:** primary red `#E60000` for the header bar, primary buttons, active navigation and key figures; dark grey
  `#25282B` for text; light grey `#F2F2F2` page background; white cards; turquoise `#007C92` for information; amber
  `#FECB00` (with dark text) for warnings; red for limits reached; green `#008A00` for "on track". All text and
  controls meet WCAG AA contrast in light and dark mode (in dark mode: background `#1A1A1A`, cards `#262626`, red
  `#FF4D4D` for text on dark).
- **Shape and type:** rounded cards (16 px radius), pill-shaped buttons, bold headings, generous white space, a system
  font stack; numbers in tabular figures.
- **Layout:** a red top bar with the logo, the line switcher (name and number, for example "Sam · 0700 555 0101"),
  the as-of date and a light/dark toggle. Navigation tabs: Overview, Usage, Bills, Add-ons, Plans, Settings. Under 768 px
  the tabs become a bottom navigation bar.
- **Footer on every page:** "Sample app with fictional data. Not a real operator service."
- **Feedback:** toasts after every change, confirmation dialogs for purchases and resets, skeleton loaders while the
  API answers, empty states with a call to action.
### 4.2 Overview (per line)
- **Allowance rings:** data, minutes and SMS: used / allowance, percentage, and "Unlimited" when the plan has no limit.
  Data shown in GB with 2 decimals (1 GB = 1024 MB).
- **Cycle card:** cycle dates, "10 days left", and a progress bar of the cycle.
- **Forecast card:** projected use at the end of the cycle and the projected charges (BR-9), the estimated bill (BR-10),
  and suggestions such as "Add Data Boost 10 GB for 8.00 to avoid about 11.40 in extra data charges" with a button
  that opens the purchase dialog.
- **Alerts:** list from REQ-6.
- **Daily usage chart:** data per day in the current cycle as an SVG bar chart, with a visually hidden table.
### 4.3 Usage
- Table of usage records for the selected line and cycle: time, type (icon), zone (chip), quantity in readable units
  (MB/GB, mm:ss, messages), charge if any. Filters by type and zone, search by date, sort, 25 rows per page.
- Totals row for the filtered records. CSV import of usage records (REQ-8) with a preview.
### 4.4 Bills
- List of closed cycles for the account with the total per cycle; a cycle opens an itemised bill per line (section 6
  rules): plan fee lines (two lines when the plan changed), add-ons, out-of-bundle charges with quantity × rate,
  roaming zone 2 charges, loyalty discount, subtotal, VAT, total; and the account total.
- Each charge line can be expanded to show the usage records behind it.
- Download the bill as CSV; print-friendly view.
### 4.5 Add-ons
- Cards for each add-on with price and what it gives; "Add to this cycle" opens a confirmation dialog; bought add-ons
  are listed with their cycle. An add-on can be removed only in the same cycle (sample data, no payments).
### 4.6 Plans
- The three plans side by side; the current plan is marked.
- **Plan advisor:** for the selected line, the average monthly cost of each plan for the last three closed cycles
  (BR-11), the recommended plan and the saving per month. "Change plan" opens a dialog with an effective date
  (today or the 1st of next cycle) and shows the pro-rated fee (BR-4) before confirming.
### 4.7 Settings
- As-of date (default 2026-11-20), currency symbol (default "€"), VAT rate (default 20%), theme (light, dark, system),
  "Load sample data", "Reset all data" (confirmation by typing RESET).
## 5. User stories and acceptance criteria
### REQ-1 Account and lines
- AC-1.1 An account has 1 to 5 lines; a line has a unique MSISDN `0700 555 0101` format: 4 digits, space, 3 digits,
  space, 4 digits), a user name (1–30 characters), a plan, a start date and a plan history (plan and first day on it).
- AC-1.2 The line switcher changes every page to the selected line; the account view sums all lines.
### REQ-2 Allowances and usage
- AC-2.1 Usage of a cycle is the sum of the line's usage records with a timestamp in that cycle, per type, for zones
  `home` and `zone1` (BR-2). Voice is counted per call in started minutes (BR-3).
- AC-2.2 The allowance of a cycle is that of the plan in effect at the end of the cycle (or on the as-of date for the
  current cycle) plus the add-ons bought for that cycle (BR-5).
- AC-2.3 Used percentage = used ÷ allowance × 100, rounded half up to 1 decimal; "Unlimited" allowances have no
  percentage (fair use: BR-8).
### REQ-3 Itemised bill
- AC-3.1 A closed cycle's bill for a line has the lines and order of BR-7, computed with the rules of section 6.
- AC-3.2 The account bill is the sum of the line bills, per cycle.
- AC-3.3 Every out-of-bundle and roaming line shows quantity, unit, rate and amount.
### REQ-4 Plan change
- AC-4.1 A plan change has an effective date (first day on the new plan) inside the cycle; the plan fee is pro-rated
  by days (BR-4).
- AC-4.2 The change dialog shows both pro-rated fees and the new allowances before confirming.
### REQ-5 Add-ons
- AC-5.1 Buying an add-on adds its price to the cycle's bill and its allowance to the cycle (BR-5, BR-6).
- AC-5.2 The same add-on can be bought at most 3 times per cycle and line.
### REQ-6 Alerts
- AC-6.1 For each limited allowance: "Data: 85.0% used" style alert at 80% or more, "Minutes: limit reached" at 100% or
  more; sorted by percentage, highest first.
- AC-6.2 A projected overage (BR-9) gives "At this rate you will go over your data by 5.50 GB" (minutes: "by 425
  minutes"; SMS: "by N messages").
- AC-6.3 Any `zone2` usage in the cycle gives "Roaming outside partner countries is charged separately".
- AC-6.4 Unlimited data above the fair-use limit gives "Fair-use limit reached: speed is reduced".
- AC-6.5 Order: usage alerts (AC-6.1), then projection alerts by projected charge, highest first (AC-6.2), then
  roaming (AC-6.3), then fair use (AC-6.4).
### REQ-7 Forecast and advice
- AC-7.1 The forecast follows BR-9 and the estimated bill BR-10.
- AC-7.2 An add-on is suggested when its price is lower than the projected charge it would avoid; the suggestion shows
  both amounts.
- AC-7.3 The plan advisor follows BR-11 and shows the cost of every plan, the recommendation and the saving; when the
  current plan is the cheapest it says "You are on the best plan for your usage".
### REQ-8 Usage import
- AC-8.1 CSV with a header row `timestamp,line,type,zone,quantity` in any column order, UTF-8, comma separated.
- AC-8.2 Each row is validated: timestamp is a real ISO date and time `YYYY-MM-DDTHH:MM:SS`); the line is on the
  account; type is `data`, `voice` or `sms`; zone is `home`, `zone1` or `zone2`; quantity is a whole number greater
  than 0. Errors are reported with the row number (header = row 1) and the row is not imported.
- AC-8.3 A row identical to an existing record or an earlier row is a duplicate: skipped and counted.
- AC-8.4 Files above 1 MB or with more than 10,000 rows are rejected with a clear message.
### REQ-9 Persistence and sample data
- AC-9.1 Data is kept in the browser (localStorage) and survives a reload; the server stores nothing.
- AC-9.2 "Load sample data" loads section 8 and selects line Sam.
### REQ-10 API
- AC-10.1 `GET /api/sample` returns the sample account. `GET /healthz` returns `{"status": "ok"}`.
- AC-10.2 `POST /api/bill` with `{account, line, cycle}` returns the itemised bill of a line, or with `line` omitted
  the account bill with each line's bill.
- AC-10.3 `POST /api/overview` with `{account, line, as_of}` returns usage, allowances, percentages, cycle days left,
  forecast, estimated bill, suggestions and alerts.
- AC-10.4 `POST /api/advisor` with `{account, line, as_of}` returns each plan's cost per cycle and average, the
  recommendation and the saving.
- AC-10.5 `POST /api/usage/import/preview` with `{csv, account}` returns `{valid, duplicates, duplicate_rows, errors}`.
- AC-10.6 Money is a string with 2 decimals; data in whole MB; minutes and SMS as integers; percentages as strings
  with 1 decimal. Invalid input: HTTP 400 `{"errors": [{"path", "message"}]}`; bodies above 1 MB: HTTP 413.
### REQ-11 Usability and accessibility
- AC-11.1 Keyboard access everywhere, visible focus, labels on every field, dialogs trap focus and close with Esc.
- AC-11.2 Every chart and ring has a text alternative with the same numbers.
- AC-11.3 Layout adapts at 768 px; theme follows the setting.
## 6. Business rules
### 6.1 Plans (prices before VAT)
| Plan | Monthly fee | Data | Minutes | SMS |
|---|---|---|---|---|
| Start 5 | 10.00 | 5 GB (5,120 MB) | 200 | 100 |
| Plus 20 | 20.00 | 20 GB (20,480 MB) | 1,000 | Unlimited |
| Max Unlimited | 35.00 | Unlimited (fair use 200 GB = 204,800 MB) | Unlimited | Unlimited |
### 6.2 Add-ons (one cycle, before VAT)
| Add-on | Price | Gives |
|---|---|---|
| Data Boost 10 GB | 8.00 | +10,240 MB data |
| Talk 500 | 5.00 | +500 minutes |
| World Pass | 15.00 | Zone 2: 1,024 MB data and 30 minutes, used before zone 2 charges apply |
### 6.3 Rules
| ID | Rule |
|---|---|
| BR-1 | All money is computed in whole cents (integers); rounding is half up, to the cent, at the step where a rule says so. |
| BR-2 | `home` and `zone1` usage counts against the allowance; `zone2` usage never does (it is charged by BR-6, after any World Pass allowance). |
| BR-3 | Voice minutes are counted per call: `ceil(seconds ÷ 60)`. Data is in whole MB; SMS by count. |
| BR-4 | Pro-rated fee: for each plan in effect during the cycle, fee × days on that plan ÷ days in the cycle, rounded half up to the cent separately; days are counted inclusively; the effective date is the first day on the new plan. |
| BR-5 | Allowance of a cycle = allowance of the plan in effect on the last day of the cycle (on the as-of date for the current cycle) + add-ons bought for the cycle. |
| BR-6 | Out-of-bundle rates (before VAT): data 0.20 per started 100 MB over the allowance `ceil(over ÷ 100)` blocks); voice 0.10 per minute over; SMS 0.05 per message over. Zone 2: data 1.00 per started 100 MB; voice 1.50 per minute (minutes per BR-3); SMS 0.30 per message. Zone 2 data and voice blocks are computed on the cycle total for the line. |
| BR-7 | Bill lines in this order: plan fee line(s) with dates; add-ons; out-of-bundle data, voice, SMS; zone 2 data, voice, SMS; loyalty discount; subtotal; VAT; total. Lines with amount 0.00 are not shown (the plan fee always is). |
| BR-8 | Loyalty discount: 10% of the plan fee lines (not add-ons or usage), rounded half up, when the line has been active for 24 full months or more on the first day of the cycle. Fair use: unlimited data above 204,800 MB in a cycle is not charged but triggers AC-6.4. |
| BR-9 | Forecast for the current cycle: days elapsed = day of the as-of date (2026-11-20 → 20); projected use = `ceil(used × days in cycle ÷ days elapsed)` per type; projected over = projected use − allowance (when positive); projected charge per BR-6. Days left = days in cycle − days elapsed. |
| BR-10 | Estimated bill for the current cycle = plan fee(s) per BR-4 + add-ons + projected out-of-bundle charges + zone 2 charges so far − loyalty discount, then VAT; rounded as in BR-1. |
| BR-11 | Plan advisor: for each of the last 3 closed cycles, each plan's cost = monthly fee + out-of-bundle charges for that cycle's `homezone1` usage on that plan's allowances (no add-ons, no zone 2, no discount, before VAT); average of the 3 costs rounded half up; recommend the lowest average (tie: lower monthly fee); saving = average of the current plan − average of the recommended plan. |
| BR-12 | VAT: the VAT rate (default 20%) of the subtotal, rounded half up; subtotal = sum of the lines before VAT after the discount. |
## 7. Non-functional requirements
| ID | Requirement |
|---|---|
| NFR-1 | Server: Python 3 standard library only. Page: plain HTML, CSS and JavaScript; charts and rings in inline SVG; no external libraries, fonts, images or CDNs. |
| NFR-2 | `POST /api/bill` and `/api/overview` answer in under 300 ms for 10,000 usage records. |
| NFR-3 | Every acceptance criterion and business rule is covered by at least one Gherkin scenario, or listed in the traceability table with a manual check (visual design, focus trap, responsive layout). All scenarios pass before deploy. |
| NFR-4 | Deployed as a public web service on Render (free plan); the port comes from `PORT`. |
| NFR-5 | No cookies, no analytics, no data sent anywhere except the app's own API. |
| NFR-6 | README with how to run, test and call the API. |
## 8. Sample account and worked example
**Account:** Rivera household. VAT 20%. As-of date 2026-11-20.
| Line | MSISDN | User | Active since | Plan history |
|---|---|---|---|---|
| A | 0700 555 0101 | Sam | 2023-02-01 | Start 5 from 2023-02-01; Plus 20 from 2026-10-21 |
| B | 0700 555 0102 | Mia | 2025-09-01 | Max Unlimited from 2025-09-01 |
No add-ons are bought in the sample data.
**Usage records, line A**
| Cycle | Data (MB, zone) | Voice calls (seconds, zone) | SMS (count, zone) |
|---|---|---|---|
| 2026-08 | 6000 home (08-15) | 18000 home (08-15) | 90 home (08-15) |
| 2026-09 | 9000 home (09-15) | 21000 home (09-15) | 120 home (09-15) |
| 2026-10 | 4800 home (10-07), 5200 home (10-14), 1200 zone1 (10-16), 4900 home (10-21), 5900 home (10-28); 120 zone2 (10-24), 130 zone2 (10-25) | home: 1830 (10-02), 2405 (10-05), 600 (10-09), 3599 (10-12), 61 (10-18), 1200 (10-27); zone2: 130 (10-24), 45 (10-25) | 40 home (10-10), 45 home (10-20); 3 zone2 (10-24) |
| 2026-11 (to 11-20) | 4096 (11-03), 5120 (11-08), 3072 (11-12), 5120 (11-18), all home | home: 12000 (11-02), 15000 (11-06), 9000 (11-10), 18000 (11-14), 2955 (11-19) | 30 home (11-11) |
**Usage records, line B**
| Cycle | Data | Voice | SMS |
|---|---|---|---|
| 2026-08 | 2000 home (08-15) | 6000 home (08-15) | 20 home (08-15) |
| 2026-09 | 3000 home (09-15) | 9000 home (09-15) | 30 home (09-15) |
| 2026-10 | 4000 home (10-15) | 7200 home (10-15) | 40 home (10-15) |
| 2026-11 (to 11-20) | 1500 home (11-10) | 3000 home (11-10) | 10 home (11-10) |
All records have the time 12:00:00 unless a test needs another.
### 8.1 Expected October 2026 bill
**Line A (Sam):** plan change on 2026-10-21; Plus 20 allowances for the cycle (BR-5); loyalty applies (44 months).
| Line | Calculation | Amount |
|---|---|---|
| Start 5, 1–20 Oct | 10.00 × 20 ÷ 31 = 6.4516 | 6.45 |
| Plus 20, 21–31 Oct | 20.00 × 11 ÷ 31 = 7.0968 | 7.10 |
| Extra data | used 22,000 MB (home + zone1) − 20,480 = 1,520 MB → 16 blocks × 0.20 | 3.20 |
| Zone 2 data | 250 MB → 3 blocks × 1.00 | 3.00 |
| Zone 2 voice | 130 s → 3 min, 45 s → 1 min; 4 × 1.50 | 6.00 |
| Zone 2 SMS | 3 × 0.30 | 0.90 |
| Loyalty discount | 10% of 13.55 = 1.355 | −1.36 |
| Subtotal | | 25.29 |
| VAT 20% | 5.058 | 5.06 |
| **Total** | | **30.35** |
Home voice in October: 164 minutes (per call: 31 + 41 + 10 + 60 + 2 + 20; rounding the plain sum of seconds once would give 162),
within 1,000. SMS 85, unlimited.
**Line B (Mia):** Max Unlimited 35.00; no loyalty (13 months); no usage charges. Subtotal 35.00, VAT 7.00,
**total 42.00**.
**Account total October 2026: 72.35.**
**Earlier bills:** line A August: 10.00 + data 1.80 (880 MB over → 9 blocks) + voice 10.00 (100 min over) − 1.00 =
20.80, VAT 4.16, total **24.96**; line A September: 10.00 + data 7.80 (3,880 MB over → 39 blocks) + voice 15.00 +
SMS 1.00 − 1.00 = 32.80, VAT 6.56, total **39.36**; line B August and September: **42.00** each.
### 8.2 Expected overview for line A on 2026-11-20
| Figure | Expected |
|---|---|
| Plan, allowances | Plus 20: 20,480 MB, 1,000 min, unlimited SMS |
| Used | data 17,408 MB (17.00 GB, 85.0%); minutes 950 (95.0%); SMS 30 (unlimited) |
| Cycle | 2026-11-01 to 2026-11-30, 20 days elapsed, 10 days left |
| Projected use | data 26,112 MB; minutes 1,425 |
| Projected over and charges | data 5,632 MB (5.50 GB) → 57 blocks × 0.20 = 11.40; minutes 425 × 0.10 = 42.50 |
| Estimated bill | 20.00 + 11.40 + 42.50 − loyalty 2.00 = 71.90; VAT 14.38; **total 86.28** |
| Suggestions | "Add Data Boost 10 GB for 8.00 to avoid about 11.40 in extra data charges"; "Add Talk 500 for 5.00 to avoid about 42.50 in extra minute charges" |
| Alerts (in order) | "Minutes: 95.0% used"; "Data: 85.0% used"; "At this rate you will go over your minutes by 425 minutes"; "At this rate you will go over your data by 5.50 GB" |
| After buying Data Boost 10 GB | data allowance 30,720 MB; projected data charge 0.00; estimated bill 20.00 + 8.00 + 42.50 − 2.00 = 68.50, VAT 13.70, **total 82.20** |
| After also buying Talk 500 | minutes allowance 1,500; estimated bill 20.00 + 8.00 + 5.00 − 2.00 = 31.00, VAT 6.20, **total 37.20** |
### 8.3 Expected plan advice (cycles August, September, October 2026)
| Line | Start 5 | Plus 20 | Max Unlimited | Advice |
|---|---|---|---|---|
| A (Sam) | 21.80, 33.80, 43.80 → average **33.13** | 20.00, 20.00, 23.20 → **21.07** | 35.00 each → **35.00** | Plus 20, the current plan: "You are on the best plan for your usage" |
| B (Mia) | 10.00 each → **10.00** | 20.00 each → **20.00** | 35.00 each → **35.00** | **Start 5**, saving **25.00** a month |
### 8.4 Usage import example (header is row 1)
```
timestamp,line,type,zone,quantity
2026-11-19T08:30:00,0700 555 0101,data,home,512
2026-11-19T08:30:00,0700 555 0101,data,home,512
2026-11-19T12:05:10,0700 555 0101,voice,zone2,95
2026-11-19T13:00:00,0700 555 0199,sms,home,1
2026-11-31T09:00:00,0700 555 0102,data,home,100
2026-11-19T18:45:00,0700 555 0102,video,home,10
```
Expected preview: 2 valid rows (rows 2 and 4), 1 duplicate (row 3), 3 errors: row 5 "line 0700 555 0199 is not on
this account", row 6 "2026-11-31T09:00:00 is not a real date and time", row 7 "type must be data, voice or sms".
After importing, line A's data used is 17,920 MB (87.5%) and a zone 2 voice charge of 3.00 (2 minutes) appears.
## 9. Out of scope
Real payments, login and identity checks, number porting, SIM and eSIM management, network coverage maps, contracts
and devices, real-time charging, multiple currencies.
