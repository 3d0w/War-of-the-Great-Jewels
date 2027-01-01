#!/usr/bin/env python3
"""Cheap checks for CK3 script, run on every pull request. No dependencies.

  python3 tools/check_script.py            # check the whole mod
  python3 tools/check_script.py FILE ...   # check only these files

Catches the mistakes that make the game silently skip script:
  - unbalanced { } in a .txt or .gui file (the rest of the file is usually lost)
  - `key = =` (a value split from its key)
  - a localization .yml without the UTF-8 BOM the game requires, or without a l_<language>: header
It does not know the game's keywords; for that, run ck3-tiger.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_DIRS = ("common", "events", "history", "gui")


def code_only(text):
    return "\n".join(re.sub(r'"[^"\n]*"', '""', line).split("#")[0] for line in text.split("\n"))


def check(path):
    rel = os.path.relpath(path, ROOT)
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8-sig", errors="replace")
    problems = []
    if path.endswith(".yml"):
        if not raw.startswith(b"\xef\xbb\xbf"):
            problems.append("no UTF-8 BOM (the game ignores the file)")
        if not re.search(r"^\s*l_\w+:", text, re.M):
            problems.append("no l_<language>: header")
        return [f"{rel}: {p}" for p in problems]
    code = code_only(text)
    depth = code.count("{") - code.count("}")
    if depth:
        problems.append(f"{abs(depth)} unclosed '{{'" if depth > 0 else f"{abs(depth)} extra '}}'")
    for m in re.finditer(r"=\s*=", code):
        problems.append(f"line {code[:m.start()].count(chr(10)) + 1}: '= ='")
    return [f"{rel}: {p}" for p in problems]


def targets(args):
    if args:
        return [os.path.abspath(a) for a in args if a.endswith((".txt", ".gui", ".yml")) and os.path.isfile(a)]
    out = []
    for top in SCRIPT_DIRS + ("localization",):
        for dp, _, fs in os.walk(os.path.join(ROOT, top)):
            out += [os.path.join(dp, f) for f in fs if f.endswith((".txt", ".gui", ".yml"))]
    return out


def main():
    files = targets(sys.argv[1:])
    problems = [p for f in sorted(files) for p in check(f)]
    for p in problems:
        print(p)
    print(f"{len(files)} files checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
