#!/usr/bin/env python3
"""Check CK3 scripts and localization with the Python standard library.

  python3 tools/check_script.py             # scan the mod
  python3 tools/check_script.py FILE ...    # check only the listed files

This is a structural check. Use CK3 and its error log for gameplay and scopes.
"""
import argparse
import codecs
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = (
    "common", "events", "history", "gui", "localization",
    "gfx/portraits", "map_data/geographical_regions",
)
SUFFIXES = {".txt", ".gui", ".yml"}

# Strip comments and mask quoted values before inspecting script syntax.
# Retain newlines for diagnostics and a placeholder for each quoted value.
IGNORED = re.compile(r'#[^\r\n]*|"(?:[^"\\\r\n]|\\[^\r\n])*"')
TOKEN = re.compile(r"[{}]|=\s*=|(?<![\w'])'[a-zA-Z_][\w.:-]*(?=\s*=)")
# Some inherited definitions have no '=' before the opening brace.
EVENT_TOKEN = re.compile(
    TOKEN.pattern + r"|(?<![\w.:])(?P<event>[\w-]+\.\d+)\s*(?:=\s*)?(?=\{)"
)
LANG_FILE = re.compile(r"_l_([a-zA-Z_]+)\.yml$")


def check_localization(path, text, has_bom):
    if not has_bom:
        yield "1: missing UTF-8 BOM"
    # Accept a comment or empty lines before the header.
    headers = []
    first = None
    for line_no, line in enumerate(text.splitlines(), 1):
        content = line.split("#", 1)[0].strip()
        if not content:
            continue
        if first is None:
            first = line_no
        header = re.fullmatch(r"l_(\w+)\s*:", content)
        if header:
            headers.append((line_no, header[1]))
    if not headers or headers[0][0] != first:
        yield f"{first or 1}: expected l_<language>: as the first entry"
        return
    line_no, language = headers[0]
    for number, _ in headers[1:]:
        yield f"{number}: multiple language headers"
    # Support localization/<language>/replace/ as well as direct children.
    if "localization" in path.parts:
        below = path.parts[path.parts.index("localization") + 1:]
        if len(below) < 2:
            yield f"{line_no}: missing language directory"
        elif below[0] != language:
            yield f"{line_no}: l_{language}: does not match directory {below[0]}"
    suffix = LANG_FILE.search(path.name)
    if not suffix or suffix[1] != language:
        yield f"{line_no}: expected filename ending in _l_{language}.yml"


def check_script(path, text, events):
    code = IGNORED.sub(lambda m: "" if m[0][0] == "#" else '""', text)
    tokens = EVENT_TOKEN if path.parts[0] == "events" else TOKEN
    openings = []

    def line(offset):
        return code.count("\n", 0, offset) + 1

    for match in tokens.finditer(code):
        offset = match.start()
        if match.lastgroup == "event":
            if openings:
                continue
            namespace, number = match["event"].split(".")
            event_id = (namespace, number.lstrip("0") or "0")
            location = f"{path.as_posix()}:{line(offset)}"
            if event_id in events:
                yield (f"{line(offset)}: duplicate event {match['event']} "
                       f"(first defined at {events[event_id]})")
            else:
                events[event_id] = location
        elif match[0] == "{":
            openings.append(offset)
        elif match[0] == "}":
            if openings:
                openings.pop()
            else:
                yield f"{line(offset)}: unexpected '}}'"
        elif match[0].startswith("'"):
            yield f"{line(offset)}: stray apostrophe before {match[0][1:]}"
        else:
            yield f"{line(offset)}: unexpected '= ='"
    for offset in openings:
        yield f"{line(offset)}: unclosed '{{'"


def check(path, root, events):
    try:
        relative = path.relative_to(root)
    except ValueError:
        relative = path
    name = relative.as_posix()
    try:
        raw = path.read_bytes()
    except OSError as error:
        yield f"{name}: {error.strerror}"
        return
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        line = error.object.count(b"\n", 0, error.start) + 1
        yield f"{name}:{line}: invalid UTF-8"
        return
    if path.suffix == ".yml":
        issues = check_localization(relative, text, raw.startswith(codecs.BOM_UTF8))
    else:
        issues = check_script(relative, text, events)
    for problem in issues:
        yield f"{name}:{problem}"


def main(args=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path)
    selected = parser.parse_args(args).files
    files = set()
    problems = []
    if selected:
        for path in selected:
            if not path.is_file():
                problems.append(f"{path}: file not found")
            elif path.suffix not in SUFFIXES:
                problems.append(f"{path}: unsupported file type")
            else:
                files.add(path.resolve())
    else:
        for folder in FOLDERS:
            found = {p for p in (root / folder).rglob("*")
                     if p.suffix in SUFFIXES and p.is_file()}
            if not found:
                problems.append(f"{folder}: missing directory or no scripts found")
            files.update(found)

    events = {}
    for path in sorted(files):
        problems.extend(check(path, root, events))
    for problem in problems:
        print(problem)
    print(f"{len(files)} files checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
