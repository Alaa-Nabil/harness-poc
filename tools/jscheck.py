"""Crude JavaScript sanity check without Node: balanced brackets, no newline inside quotes.

Usage: python tools/jscheck.py static/app.js
It understands strings, template literals, comments and simple regex literals. It is not a parser.
"""
import sys


def check(src: str):
    i, n, line, prev = 0, len(src), 1, ""
    stack, problems = [], []
    pairs = {")": "(", "]": "[", "}": "{"}
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1
        if c == "/" and src[i + 1:i + 2] == "/":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if c == "/" and src[i + 1:i + 2] == "*":
            j = src.index("*/", i + 2)
            line += src[i:j].count("\n")
            i = j + 2
            continue
        if c in "'\"`":
            q, i = c, i + 1
            while src[i] != q:
                if src[i] == "\\":
                    i += 1
                if src[i] == "\n":
                    if q != "`":
                        problems.append(f"newline inside string at line {line}")
                        break
                    line += 1
                i += 1
            i += 1
            prev = "s"
            continue
        if c == "/" and (prev == "" or prev in "(,=:[!&|?{};"):
            i += 1
            in_class = False
            while True:
                ch = src[i]
                if ch == "\\":
                    i += 2
                    continue
                if ch == "[":
                    in_class = True
                elif ch == "]":
                    in_class = False
                elif ch == "/" and not in_class:
                    break
                i += 1
            i += 1
            prev = "s"
            continue
        if c in "([{":
            stack.append((c, line))
        elif c in ")]}":
            if not stack or stack[-1][0] != pairs[c]:
                problems.append(f"mismatched {c!r} at line {line}; open: {stack[-1:]}")
                break
            stack.pop()
        if not c.isspace():
            prev = c
        i += 1
    if stack:
        problems.append(f"unclosed brackets: {stack[:3]}")
    return problems


if __name__ == "__main__":
    bad = check(open(sys.argv[1], encoding="utf-8").read())
    print("\n".join(bad) if bad else "brackets balanced")
    sys.exit(1 if bad else 0)
