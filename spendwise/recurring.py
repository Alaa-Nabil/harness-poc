"""Recurring rules (REQ-2): generated on the fly, never stored."""
import copy

from .errors import ValidationError
from .months import add_months, last_day, valid_month
from .validate import cat_map, check_rule


def generate(rule: dict, month: str):
    """The transaction a normalised rule produces in `month`, or None (AC-2.2, BR-3)."""
    if month < rule["start"] or (rule["end"] and month > rule["end"]):
        return None
    day = min(rule["day"], last_day(month))                       # BR-3
    return {"id": f"{rule['id']}:{month}", "date": f"{month}-{day:02d}", "description": rule["description"],
            "category": rule["category"], "cents": rule["cents"], "type": rule["type"], "note": "",
            "recurring": True, "rule_id": rule["id"]}


def generate_month(rules: list, month: str) -> list:
    out = [t for t in (generate(r, month) for r in rules) if t]
    out.sort(key=lambda t: (t["date"], t["description"], t["id"]))
    return out


def edit_rule(rules: list, rule_id: str, changes: dict, from_month: str, categories=None) -> list:
    """Return the new list of raw rules after editing `rule_id` from `from_month` on (AC-2.4, A13).

    A rule that started before `from_month` is ended the month before and a changed copy starts at `from_month`;
    a rule that has not started yet is changed in place.
    """
    if not valid_month(from_month):
        raise ValidationError.one("from_month", "from_month must be a month written YYYY-MM")
    rules = copy.deepcopy(rules)
    target = next((r for r in rules if str(r.get("id")) == str(rule_id)), None)
    if target is None:
        raise ValidationError.one("id", f"rule {rule_id} does not exist")
    changes = {k: v for k, v in (changes or {}).items() if k in
               ("description", "category", "amount", "type", "day", "end")}
    if target["start"] >= from_month:
        target.update(changes)
        result = target
    else:
        new = copy.deepcopy(target)
        new.update(changes)
        new["id"] = f"{rule_id}-{from_month}"
        new["start"] = from_month
        target["end"] = add_months(from_month, -1)
        rules.append(new)
        result = new
    _, errors = check_rule(result, cat_map(categories))
    if errors:
        raise ValidationError([dict(e, path=f"changes.{e['path']}") for e in errors])
    return rules
