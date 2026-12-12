# SplitFair

Shared-expense settlement: enter a group and expenses (equal, weighted or exact splits) and get each person's balance
and the shortest list of payments that settles everyone, exact to the cent. Python 3 standard library only; plain
HTML/CSS/JS page; nothing is stored.

**Live URL:** https://splitfair-demo-2.onrender.com (free plan: sleeps when idle, the first load can take about a minute)

## Run
```
python server.py            # listens on $PORT, default 8000; open http://localhost:8000
```

## Test
```
python tests/gherkin_lite.py features tests/steps     # 94 acceptance scenarios (domain + HTTP level)
python -m unittest tests.test_splitfair               # unit tests
```

## API
`GET /healthz` → `{"status":"ok"}`. `POST /api/settle` (body up to 100 KB, amounts are strings):
```
curl -X POST http://localhost:8000/api/settle -H 'Content-Type: application/json' -d '{
  "group": ["Ana", "Bo"],
  "expenses": [{"description": "Lunch", "amount": "20.00", "payer": "Ana",
                "split": {"type": "equal", "participants": ["Ana", "Bo"]}}]}'
```
Other split types: `{"type":"weights","weights":{"Ana":2,"Bo":1}}` and `{"type":"exact","shares":{"Ana":"5.00","Bo":"15.00"}}`.
Response 200: `message`, `people`, `expenses[].shares`, `balances[] {name, paid, share, balance}`, `payments[] {from, to, amount}`.
Invalid input: 400 `{"errors":[{"path":"expenses[0].amount","message":"..."}]}`; body over 100 KB: 413.

## Documents
`docs/requirements.md`, `docs/assumptions.md`, `features/` (Gherkin), `docs/traceability.md`, `docs/LLD.md`.
