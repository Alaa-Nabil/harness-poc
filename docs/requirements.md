# SplitFair: shared expenses settlement (demo requirements)

Version 1.0 · Status: ready for build

**Goal:** a small public web app where a user enters a group, the expenses and how each expense is shared, and gets
(a) each person's balance and (b) the **shortest list of payments** that settles everyone, exact to the cent.

Success: a group of 4 with 5 expenses settled in under a minute; every amount exact to the cent and payments sum to
zero; same input always gives same output.

Glossary: Group (2 to 20 names); Expense (one payment by one person: description, amount, payer, split); Share (part of
an expense a participant is responsible for); Balance (paid minus shares; positive = is owed); Settlement (list of
payments "A pays B amount" bringing every balance to zero).

## User stories and acceptance criteria

### REQ-1 Define the group
- AC-1.1 A group has 2 to 20 people.
- AC-1.2 Names are trimmed; empty names are rejected; names are unique ignoring case ("Ana" and "ana" clash).
- AC-1.3 A name is at most 30 characters.

### REQ-2 Record expenses split equally
- AC-2.1 An expense has a description (1 to 60 characters), an amount, a payer who is in the group, and one or more participants who are in the group.
- AC-2.2 The payer does not have to be a participant.
- AC-2.3 The amount is greater than 0 and at most 1,000,000.00, with at most 2 decimal places.
- AC-2.4 An equal split divides the amount between the participants in cents (see BR-2).

### REQ-3 Record expenses split by weights or exact amounts
- AC-3.1 Weights: each participant has a whole-number weight from 1 to 100; the amount is divided in proportion to the weights (BR-3).
- AC-3.2 Exact amounts: shares must add up to the expense amount exactly, otherwise the expense is rejected with the difference in the message.

### REQ-4 See balances
- AC-4.1 Balances are listed for every person in the group, including people with no expenses (balance 0.00).
- AC-4.2 The balances always add up to exactly 0.00.

### REQ-5 Get the settlement
- AC-5.1 After applying the payments, every balance is 0.00.
- AC-5.2 The number of payments is at most (number of people with a non-zero balance − 1).
- AC-5.3 Nobody pays themselves; no payment is 0.00.
- AC-5.4 The result is deterministic (BR-5).
- AC-5.5 If everyone is already even, the result says "Everyone is settled" and has no payments.

### REQ-6 Use it in the browser
- AC-6.1 One page: a group section, an expense form (equal, weights or exact), a list of expenses with a remove button, and a "Settle up" button that shows balances and payments.
- AC-6.2 Errors are shown next to the field or expense they belong to, in plain words.
- AC-6.3 A "Load example" button fills in the example in section 7.
- AC-6.4 The page works without any external library or CDN, and is usable by keyboard (labels on every field).

### REQ-7 Use it as an API
- AC-7.1 `POST /api/settle` takes the group and the expenses as JSON and returns balances and payments as JSON.
- AC-7.2 Invalid input returns HTTP 400 with a list of errors, each with a field path and a message; nothing is partly computed.
- AC-7.3 `GET /healthz` returns HTTP 200 with `{"status": "ok"}`.
- AC-7.4 Amounts in the API are strings with exactly 2 decimals (for example `"12.50"`), never floats.

## Business rules
- BR-1 All money is computed in whole cents (integers). No floating-point arithmetic on money.
- BR-2 Equal split: each participant gets `amount // n` cents; the remaining cents go one each to participants in the order listed in the expense. Example: 10.00 between Ana, Bo, Cy → 3.34, 3.33, 3.33.
- BR-3 Weighted split: each share is `floor(amount × weight / total weight)` cents; remaining cents go one each to the participants with the largest fractional remainders, ties broken by listing order. Example: 10.00 with weights Ana 2, Bo 1 → 6.67, 3.33.
- BR-4 Balance = total paid − total shares, per person, in cents.
- BR-5 Settlement: repeatedly take the person who owes the most and the person who is owed the most; the debtor pays the creditor the smaller of the two amounts. Ties are broken by the order of names in the group.
- BR-6 Single unnamed currency shown with 2 decimals; no conversion.
- BR-7 The app stores nothing on the server. Each request is computed from its input only.

## Non-functional requirements
- NFR-1 Python 3 standard library only on the server; plain HTML, CSS and JavaScript in the page.
- NFR-2 `POST /api/settle` answers in under 200 ms for 20 people and 200 expenses.
- NFR-3 Request bodies above 100 KB are rejected with HTTP 413.
- NFR-4 Every acceptance criterion is covered by at least one Gherkin scenario, and all scenarios pass before deploy.
- NFR-5 Deployed as a public web service on Render (free plan); reads its port from `PORT`.
- NFR-6 No personal data is collected; no cookies; no analytics.
- NFR-7 The repository has a README with how to run, test and call the API.

## Worked example (section 7)
Group: Ana, Bo, Cy, Dee.

| # | Description | Amount | Payer | Split |
|---|---|---|---|---|
| 1 | Cabin | 400.00 | Ana | equal: Ana, Bo, Cy, Dee |
| 2 | Groceries | 90.00 | Bo | equal: Ana, Bo, Cy |
| 3 | Fuel | 60.00 | Cy | weights: Ana 1, Bo 1, Cy 1, Dee 3 |
| 4 | Dinner | 120.00 | Dee | exact: Ana 20.00, Bo 30.00, Cy 30.00, Dee 40.00 |
| 5 | Museum | 10.00 | Ana | equal: Bo, Cy, Dee |

Expected shares: Ana 160.00, Bo 173.34, Cy 173.33, Dee 173.33.
Expected balances: Ana +250.00, Bo −83.34, Cy −113.33, Dee −53.33 (sum 0.00).
Expected payments: Cy pays Ana 113.33; Bo pays Ana 83.34; Dee pays Ana 53.33.

## Out of scope
Accounts and logins, saving groups, several currencies, receipts and photos, sending payment requests, editing an expense in place.
