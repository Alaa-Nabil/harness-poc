# MyTelco Self-care

A fictional operator's self-care web app: usage dashboard per line, itemised bills, a cycle forecast, add-on bundles
and a plan advisor. Python 3 standard library on the server, plain HTML/CSS/JS in the page. All names and numbers are
sample data; nothing here is a real operator service.

Live URL: https://mytelco-selfcare-aacb0bc3.onrender.com (a free Render service sleeps when idle; the first request can take about a minute).

## Run

```
python server.py            # http://localhost:8000, port from the PORT environment variable
```

Open the page and press **Load sample data** (or Settings → Load sample data). Data stays in the browser
(localStorage); the server stores nothing.

## Test

```
python tests/gherkin_lite.py features tests/steps     # acceptance scenarios (features/*.feature)
python -m unittest discover -s tests                  # unit tests
```

## API (JSON, stateless: the account travels with each request)

| Endpoint | Purpose |
|---|---|
| `GET /healthz` | `{"status": "ok"}` |
| `GET /api/sample` | sample account, as-of date, selected line |
| `GET /api/catalog` | plans and add-ons |
| `POST /api/bill` | `{account, line?, cycle}` line bill, or account bill without `line` |
| `POST /api/overview` | `{account, line, as_of}` usage, forecast, estimate, suggestions, alerts |
| `POST /api/advisor` | `{account, line, as_of}` plan costs and recommendation |
| `POST /api/usage` | records of a cycle with units and indicative charges |
| `POST /api/usage/import/preview`, `/api/usage/import` | `{account, csv}` validate / import CSV |
| `POST /api/addon/add`, `/api/addon/remove` | return the changed account |
| `POST /api/plan/change` | pro-rated preview plus the changed account |

Errors: `400 {"errors": [{"path", "message"}]}`; bodies above 1 MB: `413`.

```
curl -s localhost:8000/api/sample > sample.json
python -c "import json;s=json.load(open('sample.json'));print(json.dumps({'account':s['account'],'line':'0700 555 0101','cycle':'2026-10'}))" > req.json
curl -s -X POST localhost:8000/api/bill -H 'Content-Type: application/json' -d @req.json
```

The October 2026 bill of Sam totals `30.35`.

## Documents

`docs/requirements.md`, `docs/assumptions.md`, `docs/traceability.md`, `docs/LLD.md`, `features/`.
