"""Domain-level steps: CSV import / export and the transaction list."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from world import data, same as _same  # noqa: E402
from gherkin_lite import step  # noqa: E402
from spendwise import validate as V  # noqa: E402
from spendwise.csvio import export_csv, preview_import  # noqa: E402
from spendwise.errors import ValidationError  # noqa: E402
from spendwise.listing import list_transactions  # noqa: E402

HEADER = "date,description,category,amount,type,note"


# ---------------------------------------------------------------- CSV set-up
@step("the CSV file:")
def _(ctx):
    ctx.csv = ctx.text + "\n"


@step('the CSV row {row:q}')
def _(ctx, row):
    ctx.csv = f"{HEADER}\n{row}\n"


@step("a CSV file with a quoted note")
def _(ctx):
    ctx.csv = HEADER + '\n2026-11-03,Lunch,Food,5.00,expense,"He said ""hi"", then left\nbye"\n'


@step("a CSV file written with a byte order mark and Windows line endings")
def _(ctx):
    ctx.csv = "﻿" + HEADER + "\r\n2026-11-03,Lunch,Food,5.00,expense,\r\n"


@step('a CSV file with the header {header:q}')
def _(ctx, header):
    ctx.csv = header + "\n2026-11-03,Lunch,Food,5.00,expense\n"


@step('a CSV file of {n:d} bytes')
def _(ctx, n):
    ctx.csv = HEADER + "\n" + "x" * (n - len(HEADER) - 1)


@step('a CSV file with {n:d} distinct rows')
def _(ctx, n):
    rows = [f"2026-01-{1 + i % 28:02d},Item {i},Food,{1 + i % 100}.00,expense," for i in range(n)]
    ctx.csv = HEADER + "\n" + "\n".join(rows) + "\n"


# ---------------------------------------------------------------- preview
@step("I preview the import")
def _(ctx):
    d = data(ctx)
    norm = V.normalize_dataset({"transactions": d["transactions"], "categories": d.get("categories")}, need_month=False)
    ctx.preview, ctx.rejected = None, None
    try:
        ctx.preview = preview_import(ctx.csv, norm["transactions"], d.get("categories"))
    except ValidationError as e:
        ctx.rejected = e.errors[0]["message"]


@step('the preview has {valid:d} valid rows, {dups:d} duplicates and {errs:d} errors')
def _(ctx, valid, dups, errs):
    assert ctx.rejected is None, ctx.rejected
    p = ctx.preview
    _same((len(p["valid"]), p["duplicates"], len(p["errors"])), (valid, dups, errs), "preview counts")


@step("the valid rows are:")
def _(ctx):
    cols = ("date", "description", "category", "amount", "type", "note")
    _same([tuple(r[c] for c in cols) for r in ctx.preview["valid"]],
          [tuple(r[c] for c in cols) for r in ctx.table], "valid rows")


@step('the duplicate rows are {rows:q}')
def _(ctx, rows):
    _same(ctx.preview["duplicate_rows"], [int(x) for x in rows.split(", ")], "duplicate rows")


@step("the errors are:")
def _(ctx):
    _same([(e["row"], e["message"]) for e in ctx.preview["errors"]], [(int(r["row"]), r["message"]) for r in ctx.table],
          "import errors")


@step('the new categories are {text:q}')
def _(ctx, text):
    got = [f"{c['name']} ({c['type']})" for c in ctx.preview["new_categories"]]
    _same(got, [] if text == "none" else text.split(", "), "new categories")


@step('the valid rows use the categories {text:q}')
def _(ctx, text):
    _same([r["category"] for r in ctx.preview["valid"]], text.split(", "), "categories")


@step('the import is rejected with {message:q}')
def _(ctx, message):
    assert ctx.rejected == message, ctx.rejected


@step("re:^the first valid note is '(?P<first>.*)' followed by a line break and \"(?P<second>.*)\"$")
def _(ctx, first, second):
    _same(ctx.preview["valid"][0]["note"], first + "\n" + second, "note")


# ---------------------------------------------------------------- export
@step("I export the transactions as CSV")
def _(ctx):
    d = V.normalize_dataset({"transactions": data(ctx)["transactions"]}, need_month=False)
    ctx.exported = export_csv(d["transactions"])


@step('the CSV starts with the header {header:q}')
def _(ctx, header):
    assert ctx.exported.splitlines()[0] == header


@step("I preview importing that CSV into an empty app")
def _(ctx):
    ctx.preview = preview_import(ctx.exported, [], None)


@step("the previewed transactions equal the original ones")
def _(ctx):
    cols = ("date", "description", "category", "amount", "type")

    def key(t):
        return tuple(t[c] for c in cols) + (t.get("note") or "",)
    assert not ctx.preview["errors"], ctx.preview["errors"]
    _same(sorted(key(t) for t in ctx.preview["valid"]), sorted(key(t) for t in data(ctx)["transactions"]), "round trip")


# ---------------------------------------------------------------- transaction list
@step('I list the transactions of {month:q} with:')
def _(ctx, month):
    query = {r["key"]: r["value"] for r in ctx.table}
    ctx.listing = list_transactions({**data(ctx), "month": month}, query)


@step('I list the transactions of {month:q} searching {term:q}')
def _(ctx, month, term):
    ctx.listing = list_transactions({**data(ctx), "month": month}, {"search": term})


@step(r're:^the list shows (?P<n>\d+) rows? of (?P<total>\d+)$')
def _(ctx, n, total):
    _same((len(ctx.listing["rows"]), ctx.listing["total"]), (int(n), int(total)), "list size")


@step("the first row is recurring")
def _(ctx):
    assert ctx.listing["rows"][0].get("recurring") is True


@step('the descriptions are {text:q}')
def _(ctx, text):
    _same([r["description"] for r in ctx.listing["rows"]], text.split(", "), "descriptions")


@step('the amounts are {text:q}')
def _(ctx, text):
    _same([r["amount"] for r in ctx.listing["rows"]], text.split(", "), "amounts")


@step('the first description is {text:q}')
def _(ctx, text):
    _same(ctx.listing["rows"][0]["description"], text, "first description")


@step('the range label is {label:q}')
def _(ctx, label):
    _same(ctx.listing["label"], label, "label")


@step('the footer shows income {i:q} expenses {e:q} and net {n:q}')
def _(ctx, i, e, n):
    t = ctx.listing["totals"]
    _same((t["income"], t["expenses"], t["net"]), (i, e, n), "footer")
