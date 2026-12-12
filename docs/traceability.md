# Traceability

Scenarios are tagged in `features/*.feature` with the IDs below; `python tests/gherkin_lite.py features tests/steps --tags @AC-2.3` runs the ones for an ID.
"Manual" items are checked by hand in a browser (see the checklist at the end).

| ID | Covered by (feature file: scenarios) | Notes |
|---|---|---|
| REQ-1 | req1_group (all) | |
| AC-1.1 | req1_group: Group size limits; A too small group explains the limit | |
| AC-1.2 | req1_group: Names are trimmed; empty name; Names clash ignoring case | |
| AC-1.3 | req1_group: Name length limit; A long name explains the limit | |
| REQ-2 | req2_equal_split (all) | |
| AC-2.1 | req2: valid expense; Description length; missing description; payer in group; participants in group; at least one; listed twice; several errors | |
| AC-2.2 | req2: The payer pays for others only | |
| AC-2.3 | req2: Amount limits; Amount errors are explained; Too many decimals | |
| AC-2.4 | req2: leftover cents (x4 scenarios), valid expense | |
| REQ-3 | req3_weights_exact (all) | |
| AC-3.1 | req3: Weights (x6 scenarios), Weight limits, bad weight explained | |
| AC-3.2 | req3: Exact shares add up / too little / too much / invalid amount / outside the group | |
| REQ-4 | req4_balances (all) | |
| AC-4.1 | req4: Paid, share and balance; People without expenses; no expenses at all | |
| AC-4.2 | req4: worked example balances and shares; awkward cents | |
| REQ-5 | req5_settlement (all) | |
| AC-5.1 | req5: worked example; biggest debtor; person who pays and takes part; many people | |
| AC-5.2 | req5: worked example; two independent pairs; many people | |
| AC-5.3 | req5: not asked to pay themselves; many people | |
| AC-5.4 | req5: Ties broken by group order; two pairs; same input same output | |
| AC-5.5 | req5: Everyone already even; No expenses | |
| REQ-6 | req6_page (all) + manual | Browser behaviour is manual |
| AC-6.1 | req6_page: sections and buttons; three split types. Manual M1–M4 for the behaviour | Page structure automated; interaction manual |
| AC-6.2 | req6_page: error areas exist. Manual M5 for errors showing next to the field | Manual |
| AC-6.3 | req6_page: example matches the worked example. Manual M6 for the button | Manual (button click) |
| AC-6.4 | req6_page: no external libraries; every field has a label. Manual M7 keyboard | Keyboard use manual |
| REQ-7 | req7_api (all) | |
| AC-7.1 | req7_api: Settle the worked example; Unknown paths and wrong methods | |
| AC-7.2 | req7_api: Invalid input; Malformed requests; unknown split type | |
| AC-7.3 | req7_api: Health check | |
| AC-7.4 | req7_api: strings with two decimals; number rejected | |
| BR-1 | req2 valid expense; req4 awkward cents / worked example; unit tests (no floats) | Unit tests assert no float in code path |
| BR-2 | req2: leftover cents scenarios | |
| BR-3 | req3: weights scenarios | |
| BR-4 | req4: Paid, share and balance; total shares | |
| BR-5 | req5: worked example, biggest debtor, ties, pairs | |
| BR-6 | Manual M8 (single currency, 2 decimals shown); API 2-decimal scenarios | Mostly by design: there is no currency feature |
| BR-7 | req7: Settle the worked example (tagged); unit test that the server keeps no state | The server has no storage code; checked by review |
| NFR-1 | req6: no external libraries; stdlib-only checked by review of imports | |
| NFR-2 | req5: same input; req7: A large request is answered quickly | Measured locally, not on the host |
| NFR-3 | req7: body above 100 KB; exactly 100 KB | |
| NFR-4 | This table + the test run before deploy | |
| NFR-5 | Manual: live URL checked after deploy (healthz); `PORT` read in server.py, unit test | Checked in deploy phase |
| NFR-6 | req7: No cookies; req6: no cookie or analytics code | |
| NFR-7 | Manual: README.md exists with run, test and API sections | Checked by review |

## Manual checklist (browser)
- M1 Page shows group, expense form, expense list, "Settle up".
- M2 Add an equal, a weights and an exact expense through the form.
- M3 Remove an expense with its Remove button.
- M4 "Settle up" shows balances and payments.
- M5 Invalid input (empty name, amount 0) shows a plain error next to the field.
- M6 "Load example" fills in section 7; Settle up gives Cy→Ana 113.33, Bo→Ana 83.34, Dee→Ana 53.33.
- M7 Whole flow works with the keyboard only.
- M8 Amounts are shown with 2 decimals.
