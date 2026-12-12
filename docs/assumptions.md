# Assumptions

| # | Open question | Assumption |
|---|---|---|
| A1 | The pasted document had demo-process sections (context, personas, demo script) | Not requirements; condensed in requirements.md. All REQ/AC/BR/NFR text and the worked example are kept. |
| A2 | Fuel 60.00, weights 1,1,1,3 | Shares 12,12,12,36; with the other expenses this reproduces the expected totals. |
| A3 | Amount format on input | API amounts are strings matching `^\d+(\.\d{1,2})?$` (1 or 2 decimals accepted; output always 2). JSON numbers are rejected (AC-7.4). |
| A4 | Exact split participants | Participants are the keys in `split.shares`; each exact share is a valid amount, 0.00 allowed (revised in the LLD); a negative share is invalid. The difference in the error message is amount − sum of shares. |
| A5 | Split JSON shape | `{"type":"equal","participants":[..]}`, `{"type":"weights","weights":{"Ana":2}}`, `{"type":"exact","shares":{"Ana":"20.00"}}`; key order = listing order. |
| A6 | Name matching in expenses | Payer/participants match group names case-insensitively after trimming; the group's spelling is used in the output. |
| A7 | Duplicate participant in one expense | Rejected with an error. |
| A8 | Settlement ties | Among equal amounts the person earlier in the group order wins (debtors and creditors). |
| A9 | Max expenses | At most 500 per request (CPU guard; NFR-2 needs 200). |
| A10 | "Settled" message | `message` is "Everyone is settled" when there are no payments, else "N payment(s) settle the group". |
| A11 | Rounding of weighted split | Exact integer arithmetic: remainder numerator = `cents*weight % total`; compared as integers. |
