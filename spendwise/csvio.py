"""CSV import preview and export (REQ-7)."""
import csv
import io

from .errors import ValidationError
from .money import fmt_cents
from .validate import cat_map, check_transaction, default_categories

MAX_BYTES = 1_048_576
MAX_ROWS = 5000
COLUMNS = ["date", "description", "category", "amount", "type", "note"]
REQUIRED = COLUMNS[:5]


def export_csv(transactions: list) -> str:
    """Normalised transactions -> CSV text with the header row (AC-7.5)."""
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\r\n")
    w.writerow(COLUMNS)
    for t in sorted(transactions, key=lambda t: (t["date"], t["description"], t["cents"], str(t.get("id")))):
        w.writerow([t["date"], t["description"], t["category"], fmt_cents(t["cents"]), t["type"], t.get("note", "")])
    return out.getvalue()


def _key(date, description, cents, typ, category):
    return (date, description, cents, typ, category)


def preview_import(csv_text, existing=None, categories=None) -> dict:
    """AC-7.1 to AC-7.4, AC-7.6. `existing` are normalised transactions (with 'cents') used for duplicate detection."""
    if not isinstance(csv_text, str):
        raise ValidationError.one("csv", "csv must be text")
    if len(csv_text.encode("utf-8")) > MAX_BYTES:
        raise ValidationError.one("csv", "file is larger than 1 MB")
    if csv_text.startswith("﻿"):
        csv_text = csv_text[1:]
    csv_text = csv_text.lstrip("﻿")          # byte order mark written by some spreadsheets
    records = list(csv.reader(io.StringIO(csv_text, newline="")))
    while records and not any(c.strip() for c in records[-1]):
        records.pop()
    if not records:
        raise ValidationError.one("csv", "file is empty")
    header = [h.strip().lower() for h in records[0]]
    for col in REQUIRED:
        if col not in header:
            raise ValidationError.one("csv", f"missing column: {col}")
    if len(records) - 1 > MAX_ROWS:
        raise ValidationError.one("csv", "file has more than 5000 rows")
    index = {name: header.index(name) for name in COLUMNS if name in header}

    cmap = dict(cat_map(categories if categories is not None else default_categories()))
    lower = {name.lower(): name for name in cmap}
    seen = {_key(t["date"], t["description"], t["cents"], t["type"], t["category"]) for t in (existing or [])}
    valid, errors, dup_rows, new_cats = [], [], [], []

    for row_no, rec in enumerate(records[1:], start=2):
        if not any(c.strip() for c in rec):
            continue
        if len(rec) > len(header):
            errors.append({"row": row_no, "message": "row has more columns than the header"})
            continue
        raw = {name: (rec[i].strip() if i < len(rec) else "") for name, i in index.items()}
        raw.setdefault("note", "")
        raw["note"] = rec[index["note"]] if "note" in index and index["note"] < len(rec) else ""
        name = raw["category"]
        canonical = lower.get(name.lower())
        is_new = canonical is None and name != "" and raw["type"] in ("income", "expense")
        if canonical:
            raw["category"] = canonical
        elif is_new:
            if len(name) > 40:
                errors.append({"row": row_no, "message": "category must have 1 to 40 characters"})
                continue
            cmap[name] = raw["type"]            # provisional, removed again when the row is invalid
        norm, errs = check_transaction(raw, cmap)
        if errs:
            if is_new:
                del cmap[name]
            errors.append({"row": row_no, "message": "; ".join(e["message"] for e in errs)})
            continue
        if is_new:
            lower[name.lower()] = name
            new_cats.append({"name": name, "type": norm["type"]})
        key = _key(norm["date"], norm["description"], norm["cents"], norm["type"], norm["category"])
        if key in seen:
            dup_rows.append(row_no)
            continue
        seen.add(key)
        valid.append({"date": norm["date"], "description": norm["description"], "category": norm["category"],
                      "amount": fmt_cents(norm["cents"]), "type": norm["type"], "note": norm["note"]})
    return {"valid": valid, "duplicates": len(dup_rows), "duplicate_rows": dup_rows, "errors": errors,
            "new_categories": new_cats}
