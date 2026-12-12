"""gherkin_lite: run Gherkin .feature files with Python step definitions, standard library only.

Shipped by the platform in the coding harness image (/opt/platform/tools/gherkin_lite.py). Agents copy it into the
project (tests/gherkin_lite.py) so the project's acceptance tests run anywhere with plain Python.

Usage:
    python tests/gherkin_lite.py features tests/steps          # all features, step modules from tests/steps
    python tests/gherkin_lite.py features tests/steps --tags @REQ-1

Supported Gherkin: Feature, Rule, Background, Scenario / Example, Scenario Outline / Scenario Template with Examples
(several tables allowed), Given / When / Then / And / But / *, tags (@x) on features, rules, scenarios and Examples,
doc strings (\"\"\" or ```), data tables, # comments. Not supported: i18n keywords.

Step definitions (any .py file in the steps folder):
    from gherkin_lite import given, when, then, step

    @given('a bill of {amount:f} shared by {people:d} people')
    def _(ctx, amount, people):
        ctx.bill = amount
        ctx.people = people

    @then(r're:^the error is "(?P<message>.+)"$')     # "re:" prefix = a regular expression
    def _(ctx, message): ...

Placeholders: {name} any text, {name:d} integer, {name:f} float, {name:w} one word, {name:q} a "quoted" string.
`ctx` is a fresh object per scenario; `ctx.table` (list of dicts) and `ctx.text` hold the step's data table and doc
string. Hooks: @before_scenario / @after_scenario functions get ctx.
Exit code 0 when every scenario passes; a summary and each failure are printed.
"""
import importlib.util
import re
import sys
import traceback
from pathlib import Path
from types import SimpleNamespace

_STEPS = []           # (kind, regex, func, pattern text)
_HOOKS = {"before": [], "after": []}
_TYPES = {"": (r".+?", str), "d": (r"-?\d+", int), "f": (r"-?\d+(?:\.\d+)?", float), "w": (r"\S+", str),
          "q": (r'"[^"]*"', lambda s: s[1:-1])}


def _compile(pattern: str):
    if pattern.startswith("re:"):
        return re.compile(pattern[3:]), {}
    converters, out, pos = {}, "^", 0
    for m in re.finditer(r"\{(\w+)(?::(\w))?\}", pattern):
        out += re.escape(pattern[pos:m.start()])
        rx, conv = _TYPES[m.group(2) or ""]
        out += f"(?P<{m.group(1)}>{rx})"
        converters[m.group(1)] = conv
        pos = m.end()
    return re.compile(out + re.escape(pattern[pos:]) + "$"), converters


def _register(kind):
    def deco(pattern):
        def wrap(func):
            rx, conv = _compile(pattern)
            _STEPS.append((kind, rx, conv, func, pattern))
            return func
        return wrap
    return deco


given, when, then, step = _register("given"), _register("when"), _register("then"), _register("step")


def before_scenario(func):
    _HOOKS["before"].append(func)
    return func


def after_scenario(func):
    _HOOKS["after"].append(func)
    return func


# ---------------------------------------------------------------- parsing
KEYWORDS = ("Given", "When", "Then", "And", "But", "*")


def _cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def parse(path: Path) -> list:
    """Return scenarios: dicts with feature, name, tags, steps [(keyword, text, table, docstring)], line."""
    lines = path.read_text(encoding="utf-8").splitlines()
    feature, rule_tags, feature_tags, pending_tags = "", [], [], []
    background, rule_background, scenarios, current, i = [], [], [], None, 0
    in_rule = False

    def finish():
        nonlocal current
        if current is None:
            return
        if current["outline"]:
            for ex in current["examples"]:
                if not ex["rows"]:
                    continue
                header = ex["rows"][0]
                for n, row in enumerate(ex["rows"][1:], 1):
                    values = dict(zip(header, row))
                    sub = lambda s: re.sub(r"<(\w[\w ]*)>", lambda m: values.get(m.group(1), m.group(0)), s)  # noqa
                    steps = [(k, sub(t), [[sub(c) for c in r] for r in tb] if tb else None,
                              sub(ds) if ds else None) for k, t, tb, ds in current["steps"]]
                    scenarios.append({**current, "name": f"{current['name']} [{n}: " +
                                      ", ".join(f"{h}={v}" for h, v in values.items()) + "]",
                                      "tags": current["tags"] + ex["tags"], "steps": steps})
        else:
            scenarios.append(current)
        current = None

    target = None  # list receiving steps
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        i += 1
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            pending_tags += [t for t in line.split() if t.startswith("@")]
            continue
        head, _, rest = line.partition(":")
        head = head.strip()
        if head == "Feature":
            feature, feature_tags, pending_tags = rest.strip(), pending_tags, []
            continue
        if head == "Rule":
            finish()
            in_rule, rule_tags, pending_tags, rule_background = True, pending_tags, [], []
            target = None
            continue
        if head == "Background":
            finish()
            target = rule_background if in_rule else background
            continue
        if head in ("Scenario", "Example", "Scenario Outline", "Scenario Template"):
            finish()
            current = {"feature": feature, "name": rest.strip(), "file": str(path), "line": i,
                       "tags": feature_tags + rule_tags + pending_tags,
                       "outline": head in ("Scenario Outline", "Scenario Template"),
                       "examples": [], "background": list(background) + list(rule_background), "steps": []}
            pending_tags = []
            target = current["steps"]
            continue
        if head in ("Examples", "Scenarios") and current is not None:
            current["examples"].append({"tags": pending_tags, "rows": []})
            pending_tags = []
            target = "examples"
            continue
        if line.startswith("|"):
            if target == "examples":
                current["examples"][-1]["rows"].append(_cells(line))
            elif target:
                k, t, tb, ds = target[-1]
                rows = tb or []
                rows.append(_cells(line))
                target[-1] = (k, t, rows, ds)
            continue
        if line.startswith('"""') or line.startswith("```"):
            fence, indent, doc = line[:3], len(raw) - len(raw.lstrip()), []
            while i < len(lines) and not lines[i].strip().startswith(fence):
                doc.append(lines[i][indent:] if lines[i][:indent].strip() == "" else lines[i].strip())
                i += 1
            i += 1
            if target and target != "examples":
                k, t, tb, _ = target[-1]
                target[-1] = (k, t, tb, "\n".join(doc))
            continue
        word = line.split(" ", 1)[0]
        if word in KEYWORDS and target is not None and target != "examples":
            target.append((word, line[len(word):].strip(), None, None))
    finish()
    for s in scenarios:  # data tables: first row is the header
        s["steps"] = [(k, t, _table(tb), ds) for k, t, tb, ds in s["background"] + s["steps"]]
    return scenarios


def _table(rows):
    if not rows:
        return None
    if isinstance(rows[0], dict):
        return rows
    return [dict(zip(rows[0], r)) for r in rows[1:]]


# ---------------------------------------------------------------- running
def load_steps(folder: Path):
    sys.modules.setdefault("gherkin_lite", sys.modules[__name__])
    sys.path.insert(0, str(folder.resolve().parent))
    sys.path.insert(0, str(Path.cwd()))
    for f in sorted(folder.glob("*.py")):
        spec = importlib.util.spec_from_file_location(f"steps_{f.stem}", f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)


def find(kind: str, text: str):
    matches = []
    for k, rx, conv, func, pattern in _STEPS:
        if k in (kind, "step"):
            m = rx.match(text)
            if m:
                matches.append((func, {n: conv.get(n, str)(v) for n, v in m.groupdict().items()}, pattern))
    if len(matches) > 1:
        raise LookupError(f"ambiguous step '{text}': " + " | ".join(p for _, _, p in matches))
    return matches[0] if matches else None


def run_scenario(sc) -> tuple:
    ctx, kind = SimpleNamespace(), "given"
    try:
        for hook in _HOOKS["before"]:
            hook(ctx)
        for keyword, text, table, doc in sc["steps"]:
            kind = {"Given": "given", "When": "when", "Then": "then"}.get(keyword, kind)
            found = find(kind, text)
            if not found:
                return "undefined", f"{keyword} {text}  (no step definition matches)"
            func, args, _ = found
            ctx.table, ctx.text = table, doc
            try:
                func(ctx, **args)
            except Exception:
                return "failed", f"{keyword} {text}\n" + traceback.format_exc(limit=3)
        return "passed", ""
    finally:
        for hook in _HOOKS["after"]:
            try:
                hook(ctx)
            except Exception:
                pass


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    tags = []
    if "--tags" in argv:
        n = argv.index("--tags")
        tags = argv[n + 1].split(",")
        del argv[n:n + 2]
    features = Path(argv[0] if argv else "features")
    steps = Path(argv[1] if len(argv) > 1 else "tests/steps")
    load_steps(steps)
    files = sorted(features.rglob("*.feature")) if features.is_dir() else [features]
    counts = {"passed": 0, "failed": 0, "undefined": 0}
    failures = []
    for f in files:
        for sc in parse(f):
            if tags and not set(tags) & set(sc["tags"]):
                continue
            status, detail = run_scenario(sc)
            counts[status] += 1
            mark = {"passed": "PASS", "failed": "FAIL", "undefined": "UNDEF"}[status]
            print(f"{mark:5} {sc['feature']} :: {sc['name']}")
            if status != "passed":
                failures.append(f"{f}:{sc['line']} {sc['name']}\n    {detail}")
    print("\n" + "\n".join(failures) if failures else "")
    total = sum(counts.values())
    print(f"{total} scenarios: {counts['passed']} passed, {counts['failed']} failed, {counts['undefined']} undefined")
    return 0 if total and counts["passed"] == total else 1


if __name__ == "__main__":
    sys.exit(main())
