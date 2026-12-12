"""Step definitions: checks on the page source and the Python files."""
import ast
import re
import sys
from pathlib import Path

from gherkin_lite import then

ROOT = Path(__file__).resolve().parents[2]
LOCAL = {"api", "engine", "importer", "sample", "server", "validation"}


def read(name):
    path = ROOT / name
    assert path.exists(), f"{name} does not exist"
    return path.read_text(encoding="utf-8")


@then("the file {name:q} contains {snippet:q}")
def _(ctx, name, snippet):
    assert snippet in read(name), f"{name} does not contain {snippet!r}"


@then("the file {name:q} does not contain {snippet:q}")
def _(ctx, name, snippet):
    assert snippet not in read(name), f"{name} contains {snippet!r}"


@then("the static files make no external requests")
def _(ctx):
    for f in sorted((ROOT / "static").glob("*")):
        content = f.read_text(encoding="utf-8").replace("http://www.w3.org/2000/svg", "")
        found = re.findall(r"""(?:https?:)?//[A-Za-z0-9.-]+\.[a-z]{2,}""", content)
        assert not found, f"{f.name} refers to external resources: {found[:3]}"


@then("the Python files import only the standard library")
def _(ctx):
    for f in sorted(ROOT.glob("*.py")):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module] if isinstance(node, ast.ImportFrom) and node.module else []
            for n in names:
                top = n.split(".")[0]
                assert top in sys.stdlib_module_names or top in LOCAL, f"{f.name} imports {n}"
