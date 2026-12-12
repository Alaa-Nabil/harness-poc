# Traceability

Features are in `features/`; every scenario carries the IDs it covers as tags. `python tests/gherkin_lite.py features tests/steps --tags @AC-3.1` runs the scenarios of one ID.
"Manual" items need a real browser; the checklist is at the end.

| ID | Subject | Automated scenarios (feature file) | Manual check |
|---|---|---|---|
| REQ-1 | Account and lines | 01 | – |
| AC-1.1 | 1–5 lines, MSISDN format, unique MSISDN, name 1–30, plan history | 01 (outlines for format, name, line count) | – |
| AC-1.2 | Switcher changes every page; account view sums lines | 01 (per-line figures, account bill) | M1 line switcher in the page |
| REQ-2 | Allowances and usage | 02 | – |
| AC-2.1 | Usage per cycle, per type, zones, voice per call | 02 | – |
| AC-2.2 | Allowance = plan in effect + add-ons | 02, 05 | – |
| AC-2.3 | Percent half up, 1 decimal; unlimited has none | 02 | – |
| REQ-3 | Itemised bill | 03 | – |
| AC-3.1 | Lines and order of BR-7 | 03 | – |
| AC-3.2 | Account bill = sum | 01, 03, 09 | – |
| AC-3.3 | Quantity, unit, rate, amount; records behind a line | 03 | M5 expand a charge line in the page |
| REQ-4 | Plan change | 04 | – |
| AC-4.1 | Effective date, pro-rating | 04, 03 | – |
| AC-4.2 | Dialog shows both fees and new allowances | 04 (data the dialog shows) | M6 dialog layout |
| REQ-5 | Add-ons | 05 | – |
| AC-5.1 | Price on bill, allowance on cycle; removal rule | 05, 03 | M7 purchase dialog |
| AC-5.2 | At most 3 per cycle and line | 05 | – |
| REQ-6 | Alerts | 06 | – |
| AC-6.1 | 80 % / 100 % alerts sorted | 06 | – |
| AC-6.2 | Projection alerts | 06 | – |
| AC-6.3 | Roaming alert | 06 | – |
| AC-6.4 | Fair-use alert | 06, 03 | – |
| AC-6.5 | Alert order | 06 | – |
| REQ-7 | Forecast and advice | 07 | – |
| AC-7.1 | Forecast and estimate | 07, 05 | – |
| AC-7.2 | Add-on suggestions | 07 | M8 button opens purchase dialog |
| AC-7.3 | Plan advisor | 07 | – |
| REQ-8 | Usage import | 08 | – |
| AC-8.1 | CSV header, any column order | 08 | – |
| AC-8.2 | Row validation with row numbers | 08 | – |
| AC-8.3 | Duplicates | 08 | – |
| AC-8.4 | 1 MB / 10,000 rows | 08, 09 (413) | – |
| REQ-9 | Persistence and sample data | 10, 09 | M2 reload keeps data |
| AC-9.1 | localStorage, server stores nothing | 09 (stateless), 10 (source), 04, 08 | M2 |
| AC-9.2 | Load sample data selects Sam | 09, 10 | M2 one-click load |
| REQ-10 | API | 09 | – |
| AC-10.1 | `/api/sample`, `/healthz` (also `/api/catalog`) | 09 | – |
| AC-10.2 | `/api/bill` | 09 | – |
| AC-10.3 | `/api/overview` | 09 | – |
| AC-10.4 | `/api/advisor` | 09 | – |
| AC-10.5 | `/api/usage/import/preview` | 08, 09 | – |
| AC-10.6 | Formats, 400, 413 | 09 | – |
| REQ-11 | Usability and accessibility | 10 (page source) | M3, M4 |
| AC-11.1 | Keyboard, focus, labels, dialogs | 10 (`<dialog>` + `showModal`, labels, `:focus-visible`) | M3 tab through every page; Esc closes dialogs; focus stays in the dialog |
| AC-11.2 | Text alternatives for charts and rings | 10 (source) | M4 screen-reader / hidden table check |
| AC-11.3 | 768 px layout; theme | 10 (CSS rules) | M9 resize to 390 px and 1440 px; switch themes |
| BR-1 | Whole cents, half up | 03 (VAT, loyalty, pro-rating) | – |
| BR-2 | Zones | 02, 03 | – |
| BR-3 | Voice per call | 02 | – |
| BR-4 | Pro-rating | 03, 04, 07 | – |
| BR-5 | Allowance of a cycle | 02, 05 | – |
| BR-6 | Out-of-bundle and zone 2 rates | 03, 05 | – |
| BR-7 | Bill line order, zero lines hidden | 03 | – |
| BR-8 | Loyalty discount, fair use | 03, 06 | – |
| BR-9 | Forecast | 07 | – |
| BR-10 | Estimated bill | 05, 07 | – |
| BR-11 | Plan advisor | 07 | – |
| BR-12 | VAT | 03 | – |
| NFR-1 | Standard library only, no external resources | 10 | – |
| NFR-2 | < 300 ms with 10,000 records | 09 | – |
| NFR-3 | Every AC/BR covered | this table; all scenarios pass before deploy | – |
| NFR-4 | Render web service, `PORT` | 09 (port) | Deploy check: live `/healthz` |
| NFR-5 | No cookies, no analytics | 09, 10 | – |
| NFR-6 | README | 10 | – |
| 4.1 | Visual design (colours, shape, layout, footer, logo) | 10 (colour values, radius, footer, logo in source) | M3, M9, M10 look and feel at 1440×900 and 390 px; contrast ratios in LLD §8 |
| 4.1 | Feedback: toasts, confirmation dialogs, skeleton loaders, empty states | – | M11 trigger each |
| 4.2 | Overview cards, rings, chart | 07, 06 (data) | M12 |
| 4.3 | Usage table: filters, search, sort, paging, totals | `/api/usage` unit tests (`tests/test_engine.py`) for charges and units | M13 |
| 4.4 | Bills: CSV download, print view | – | M14 |
| 4.5–4.7 | Add-ons, plans, settings screens | 04, 05, 07 (data) | M15 Reset needs typing RESET |

## Manual checklist (browser)
- M1 Line switcher: switch Sam ↔ Mia on every tab; figures change.
- M2 "Load sample data" in Settings (or the empty-state button) loads the account in one click, selects Sam; reload keeps the data; "Reset all data" asks for RESET.
- M3 Keyboard: Tab reaches every control in order, focus ring visible, Esc closes dialogs, focus stays inside an open dialog.
- M4 Rings and chart: the text alternative gives the same numbers as the picture.
- M5 Bills: opening a charge line shows its usage records.
- M6–M8 Dialogs: plan change (both fees, new allowances), purchase, suggestion buttons.
- M9 Layout: 1440×900 top tabs; under 768 px bottom navigation; 390 px has no horizontal scrolling.
- M10 Light, dark and system theme.
- M11 Toasts after every change, skeleton while loading, empty states with a button.
- M12–M15 Screens as described in section 4.
