"""CSV import of usage records: validation per row, duplicate detection, preview and import."""
import csv
import io

from engine import err
from validation import record_problems

MAX_BYTES = 1024 * 1024
MAX_ROWS = 10000
COLUMNS = ("timestamp", "line", "type", "zone", "quantity")


def _key(r):
    return (r["timestamp"], r["line"], r["type"], r["zone"], r["quantity"])


def preview(account, text):
    """Returns (summary dict, list of valid new records)."""
    if not isinstance(text, str):
        raise err("csv", "csv must be text")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise err("csv", "The file is larger than 1 MB")
    if text.startswith("﻿"):
        text = text[1:]
    if not text.strip():
        raise err("csv", "The file is empty")
    try:
        rows = list(csv.reader(io.StringIO(text, newline="")))
    except csv.Error:
        raise err("csv", "The file is not valid CSV")
    header = [h.strip().lower() for h in rows[0]]
    body = rows[1:]
    if sum(1 for r in body if any(c.strip() for c in r)) > MAX_ROWS:
        raise err("csv", "The file has more than 10,000 rows")
    summary = {"valid": 0, "valid_rows": [], "duplicates": 0, "duplicate_rows": [], "errors": []}
    missing = [c for c in COLUMNS if c not in header]
    if missing:
        summary["errors"] = [{"row": 1, "message": f"missing column: {c}"} for c in missing]
        return summary, []
    idx = {c: header.index(c) for c in COLUMNS}
    known = {ln["msisdn"] for ln in account["lines"]}
    seen = {_key(r) for r in account["usage"]}
    records = []
    for n, row in enumerate(body, start=2):
        if not any(c.strip() for c in row):
            continue
        if len(row) != len(header):
            summary["errors"].append({"row": n, "message": f"row has {len(row)} columns, expected {len(header)}"})
            continue
        ts, line, typ, zone, qty_s = (row[idx[c]].strip() for c in COLUMNS)
        qty = int(qty_s) if qty_s.isascii() and qty_s.isdigit() else None
        problems = record_problems(ts, line, typ, zone, qty, known)
        if problems:
            summary["errors"] += [{"row": n, "message": m} for m in problems]
            continue
        rec = {"timestamp": ts, "line": line, "type": typ, "zone": zone, "quantity": qty}
        if _key(rec) in seen:
            summary["duplicates"] += 1
            summary["duplicate_rows"].append(n)
            continue
        seen.add(_key(rec))
        records.append(rec)
        summary["valid"] += 1
        summary["valid_rows"].append(n)
    return summary, records


def do_import(account, text):
    summary, records = preview(account, text)
    summary["imported"] = len(records)
    summary["account"] = {**account, "usage": list(account["usage"]) + records}
    return summary
