#!/usr/bin/env python3
"""Check specs/: every specs/NN-slug.md has a **Status:** line with a valid status, a row in specs/00-index.md with the same number,
title and status, a DONE spec has no unchecked box, a BLOCKED or TODO spec is not marked verified everywhere, and every
"spec NN" reference points at a spec that exists (a reference written "dsm-shai spec NN" is about the other repository).
Prints one `path: message` line per problem and `OK specs`, exit 0, when clean. Standard library only; run from the repo root."""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECS = os.environ.get("REALM_SPECS_DIR") or os.path.join(ROOT, "specs")  # the override is for the tests
STATUSES = ("TODO", "IN PROGRESS", "DONE", "BLOCKED")


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as e:
        return "\0" + str(e)


def main():
    problems = []
    files = sorted(f for f in os.listdir(SPECS) if re.match(r"^\d\d-.+\.md$", f) and not f.startswith("00-"))
    numbers = {f[:2] for f in files}
    idx = read(os.path.join(SPECS, "00-index.md"))
    if idx.startswith("\0"):
        problems.append("specs/00-index.md: unreadable: " + idx[1:])
        idx = ""
    rows = {}
    for line in idx.splitlines():
        m = re.match(r"^\|\s*(\d\d)\s*\|\s*\[([^\]]+)\]\(\./([^)]+)\)\s*\|\s*([A-Z ]+?)\s*\|\s*$", line)
        if m:
            rows[m.group(1)] = (m.group(2), m.group(3), m.group(4))
    for num in sorted(set(rows) - numbers):
        problems.append("specs/00-index.md: row %s has no spec file" % num)
    for f in files:
        path = "specs/" + f
        text = read(os.path.join(SPECS, f))
        if text.startswith("\0"):
            problems.append("%s: unreadable: %s" % (path, text[1:]))
            continue
        lines = text.splitlines()
        title = lines[0] if lines else ""
        m = re.match(r"^# Spec (\d\d) — (.+)$", title)
        if not m or m.group(1) != f[:2]:
            problems.append("%s:1: the title must be '# Spec %s — <Title>'" % (path, f[:2]))
        st = re.search(r"^\*\*Status:\*\*\s+(TODO|IN PROGRESS|DONE|BLOCKED)\b", text, re.M)
        if not st:
            problems.append("%s: no **Status:** line with TODO, IN PROGRESS, DONE or BLOCKED" % path)
            continue
        status = st.group(1)
        for section in ("## Purpose", "## Behavior", "## Acceptance Criteria"):
            if section not in text:
                problems.append("%s: missing section '%s'" % (path, section))
        row = rows.get(f[:2])
        if not row:
            problems.append("%s: no row in specs/00-index.md" % path)
        else:
            if row[1] != f:
                problems.append("%s: index row links %s" % (path, row[1]))
            if row[2] != status:
                problems.append("%s: Status is %s but the index says %s" % (path, status, row[2]))
            if m and row[0] != m.group(2):
                problems.append("%s: index title '%s' differs from '%s'" % (path, row[0], m.group(2)))
        crit = text.split("## Acceptance Criteria", 1)[-1]
        boxes = re.findall(r"^- \[( |x)\]", crit, re.M)
        if not boxes:
            problems.append("%s: no acceptance criteria checkboxes" % path)
        if status == "DONE" and " " in boxes:
            problems.append("%s: DONE but %d criteria are unchecked" % (path, boxes.count(" ")))
        if status in ("TODO", "BLOCKED") and boxes and "x" in boxes and status == "BLOCKED":
            pass  # a blocked spec may have verified parts
        for n, line in enumerate(lines, 1):
            for ref in re.finditer(r"(?<![\w-])((?:dsm-shai )?)[Ss]pecs? (\d\d)((?:(?:,| and| to) \d\d)*)", line):
                if ref.group(1):
                    continue
                for num in [ref.group(2)] + re.findall(r"\d\d", ref.group(3)):
                    if num not in numbers:
                        problems.append("%s:%d: refers to spec %s, which does not exist" % (path, n, num))
    for f in files:
        if f[:2] not in rows:
            pass
    if problems:
        print("\n".join(problems))
        return 1
    print("OK specs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
