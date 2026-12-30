"""The law linter (PLAN.md M3; DELIVERABLES.md 6): references a law makes to provisions it doesn't have, and gaps
or slips in its numbering.

    uv run python -m amend.cli lint LAW

lint(files) gives (kind, path, line, quote, what's wrong). It reads only a law's references to itself: "section 5 of
the Companies Act, 2013" is another law's, and so is a bare "section 5" where the same provision has just named another
law. When it can't tell, it says nothing. A flag isn't always the law's mistake: the provision may have been
omitted on purpose, or lost when the text was parsed.
"""
import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "engine")]
from ops import ORDINALS, file_id, nodes  # noqa: E402
from verify import INSTRUCTION, key, lists, slip  # noqa: E402

JOIN = r"(?:\s*,\s*(?:and|or|to)\s+|\s*,\s*|\s+(?:and|or|to)\s+)"
NUMBER, LETTERED = r"\d+(?:-?[A-Z])*(?:\(\w{1,5}\))*(?![\w.]*\d)", r"\(\w{1,5}\)(?:\(\w{1,5}\))*"
STEP = re.compile(rf"\b(?:(?P<unit>section|article)s?\s+(?P<numbers>{NUMBER}(?:{JOIN}{NUMBER})*)"
                  rf"|(?P<kind>sub-section|sub-clause|clause)s?\s+(?P<labels>{LETTERED}(?:{JOIN}{LETTERED})*))", re.I)
OF = re.compile(r"\s*,?\s+(?:of|to|in)\s+(?:the\s+)?(?:said\s+)?")
AND = re.compile(r"\s*,?\s*(?:(?:and|or|to|read\s+with)\s+)?(?:for\s+the\s+purposes?\s+)?(?:(?:of|in|under|with|by)\s+)?(?:the\s+)?")
ELSEWHERE = re.compile(r"(?:\s*\([^)]*\)(?:,\s*[\dA-Z, ]+(?:and\s+\d+[A-Z]*)?)?)?[\s,)]*(?:thereof|ibid|(?:of|to|in|under)\s+(?:the|that|those|such|said|an?|any|[A-Z]))\b(?!\s+(?:said\s+)?"
                       r"(?:sections?|articles?|sub-sections?|clauses?)\b)|\s+of\s+(?:sub-)?(?:regulation|rule|paragraph|order)s?\b|\s+of\s+ss?\.\s"
                       r"|\s+as\s+(?:amended|originally|it\s+stood)\b")
GONE = re.compile(r"\bomission of\s+$|\[except[^\]]*$")  # a reference to what isn't there on purpose; a commencement note
ANOTHER = re.compile(r"\b(?:Act|Code|Ordinance|Sanhita|Adhiniyam|Regulations?|Rules|Order|Constitution)\b,?\s*(?:\(\w+ of )?\d{4}"
                     r"|\b(?:that|said|principal|those|repealed|Income-tax|Companies|Penal|Procedure) (?:Act|Code)\b")
PLACE = re.compile(rf"\b(?:(?P<nth>(?i:{'|'.join(ORDINALS)}))\s+Schedule|Schedule\s+(?P<roman>[IVX]+)|(?P<folder>Chapter|Part)\s+(?P<number>[IVXL]+[A-Z]?))\b")
VALUES = {"I": 1, "V": 5, "X": 10, "L": 50}


def number(roman):
    values = [VALUES[c] for c in roman.upper()]
    return sum(-a if a < b else a for a, b in zip(values, values[1:] + [0]))


def split(names):
    """"7, 8 and 9(1)(a)" as [("7",), ("8",), ("9", "1", "a")]. Only a range's ends are looked for."""
    return [tuple(re.findall(r"\w+", n.replace("-", ""))) for n in re.findall(rf"{NUMBER}|{LETTERED}", names)]


def chains(line):
    """The references of a line, as (start, end, unit or None, ways): "clause (a) of sub-section (2) of section 7" is
    one, and each of its ways is a label path from the section down. unit is None where no section is named."""
    steps, out = list(STEP.finditer(line)), []
    while steps:
        run = [steps.pop(0)]
        while steps and not run[-1]["unit"] and OF.fullmatch(line[run[-1].end():steps[0].start()]):
            run.append(steps.pop(0))
        ways = [()]
        for m in reversed(run):
            ways = [w + n for w in ways for n in split(m["numbers"] or m["labels"])]
        out.append((run[0].start(), run[-1].end(), run[-1]["unit"] and run[-1]["unit"].lower(), ways))
    return out


@lru_cache(maxsize=None)
def paths(text):
    """The label path of each of a file's provisions, and last the labels it prints outside its references: a list
    the parser left inside a line."""
    label = re.compile(r"\((\w+)\)")
    return [*{tuple(label.findall(n[0])) for n in nodes(text)}, tuple(label.findall(STEP.sub("", text)))]


def has(text, labels):
    """Whether a file has a provision with these labels, in this order: other levels may lie between."""
    def within(path):
        rest = iter(path)
        return all(x in rest for x in labels)
    return any(map(within, paths(text)))


def references(files):
    own = {file_id(p): p for p in files if file_id(p)}
    unit = "article" if any(i.startswith("art.") for i in own) else "section"
    short = {"article": "art.", "section": "s."}[unit]
    folders = {f for p in files for f in p.split("/")[:-1]}
    for path in files:
        if INSTRUCTION.search(files[path]):  # it amends another law: its references are to that one
            continue
        for n, line in enumerate(files[path].split("\n"), 1):
            found = sorted([*chains(line), *((m.start(), m.end(), "place", m) for m in PLACE.finditer(line))], key=lambda f: f[0])
            elsewhere = [False] * len(found)
            for i in reversed(range(len(found))):  # "section 3 or section 4 of that Act": both are that Act's
                joined = i + 1 < len(found) and AND.fullmatch(line[found[i][1]:found[i + 1][0]])
                elsewhere[i] = bool(ELSEWHERE.match(line, found[i][1])) or bool(joined and elsewhere[i + 1])
            named = {own.get(short + w[0]) for _, _, u, ways in found if u == unit for w in ways} - {None}
            for (start, end, u, ways), other in zip(found, elsewhere):
                if other or u not in (unit, None, "place") or ANOTHER.search(line, 0, start) or GONE.search(line, 0, start):
                    continue
                wrong = []
                if u == "place":
                    if not placed(ways, own, folders, path):
                        wrong = [f"there is no {ways[0]}"]
                    ways = []
                for way in ways:
                    if u:
                        target = own.get(short + way[0])
                        if not target:
                            wrong.append(f"there is no {unit} {way[0]}")
                        elif not has(files[target], way[1:]):
                            wrong.append(f"{unit} {way[0]} has no ({')('.join(way[1:])})")
                    elif not (file_id(path) or "sch.").startswith("sch.") and not any(has(files[p], way) for p in named | {path}):
                        wrong.append(f"no ({')('.join(way)}) here")
                if wrong:
                    yield "reference", path, n, line[start:end], "; ".join(dict.fromkeys(wrong))


def placed(m, own, folders, path):
    """Whether a Schedule, Chapter or Part is there, or can't be missed: a law parsed without any has lost them all."""
    if m["folder"]:
        kind = m["folder"].lower()
        return (f"{kind}-{m['number'].lower()}" in folders or not any(f.startswith(kind) for f in folders)
                or (file_id(path) or "").startswith("sch."))
    n = ORDINALS.index(m["nth"].lower()) + 1 if m["nth"] else number(m["roman"])
    return f"sch.{n}" in own or not any(i.startswith("sch.") for i in own)


def numbering(files):
    seen = sorted((int(m[1]), m[2]) for p in files if (m := re.fullmatch(r"(?:s|art)\.(\d+)(\w*)", file_id(p) or "")))
    have = {n for n, _ in seen}
    if gone := [n for n in range(1, max(have, default=0)) if n not in have]:
        yield "gap", "", 0, ", ".join(map(str, gone)), "numbers with no section or article"
    for path, text in files.items():
        if INSTRUCTION.search(text):  # it quotes other laws' numbers
            continue
        lines = text.split("\n")
        for labels, roman in lists(text):
            for (a, _), (b, at) in zip(labels, labels[1:]):
                if not a or not b:
                    continue
                if slip(a, b, roman):
                    yield "order", path, at + 1, lines[at].strip()[:60], f"({b}) after ({a})"
                elif key(b, roman)[0] - key(a, roman)[0] > 1:
                    yield "gap", path, at + 1, lines[at].strip()[:60], f"({b}) after ({a})"


def lint(files):
    return list(dict.fromkeys([*references(files), *numbering(files)]))
