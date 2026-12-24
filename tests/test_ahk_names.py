"""No AHK function may have a variable with the name of a function it calls: AutoHotkey ignores case, so
`turnState := TurnState()` is an error the moment it runs, and /validate does not see it (2026-12-25: every raid
with --turn-aim stopped before the first swing). Files only: python tests/test_ahk_names.py"""
import glob
import os
import re

AHK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ahk", "*.ahk")
DEF = re.compile(r"^([A-Za-z_]\w*)\(.*?\)\s*(\{|=>)")


def functions(text):
    """(name, code without strings and comments) of every function that starts at the left edge."""
    lines = [re.sub(r"(^|\s);.*", "", re.sub(r'"[^"]*"', '""', l)) for l in text.splitlines()]
    for i, line in enumerate(lines):
        if m := DEF.match(line):
            end = i
            if m[2] == "{" and not line.rstrip().endswith("}"):
                end = next(j for j in range(i + 1, len(lines)) if lines[j].startswith("}"))
            yield m[1].lower(), "\n".join([line[m.end(1):]] + lines[i + 1:end + 1])


def clashes(texts):
    found = [f for t in texts for f in functions(t)]
    names = {name for name, _ in found}
    for name, code in found:
        assigned = {a.lower() for a in re.findall(r"(?<![.\w])([A-Za-z_]\w*)\s*:=", code)}
        called = {c.lower() for c in re.findall(r"(?<![.\w])([A-Za-z_]\w*)\(", code)}
        yield from (f"{name}: {x}" for x in sorted(assigned & called & names))


assert list(clashes(["Go() => 1\nFight(n) {\n    go := n ? Go() : 0\n}"])) == ["fight: go"]  # (it does find one)
texts = [open(f, encoding="utf-8-sig").read() for f in glob.glob(AHK)]
assert sum(1 for t in texts for _ in functions(t)) > 150
bad = list(clashes(texts))
assert not bad, "a variable hides the function it calls: " + ", ".join(bad)
print("ok: no variable hides a function")
