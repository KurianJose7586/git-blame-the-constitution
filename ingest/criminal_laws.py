"""The official answer to where each section and Chapter of the three criminal laws repealed on 1 July 2024 went, to
check our own table (ingest/section_table.py) against; it prints where the two differ.

    uv run ingest/criminal_laws.py sources/criminal-laws sources/criminal-laws/repealed.json

Reads the National Crime Records Bureau's tables, SectionTableBNS.html, SectionTableBNSS.html and SectionTableBSA.html,
from https://www.ncrb.mha.gov.in/uploads/SankalanPortal/. Its copyright statement allows downloading them and nothing
else without permission, so they and the output stay in sources/, which isn't committed.
Output: {"IPC": {"193": ["229"], "18": [], "ch.XI": ["XIV"]}, "CrPC": ..., "IEA": ...}; an empty
list is a provision the new law leaves out.
"""
import html
import json
import re
import sys
from pathlib import Path

# sections the Bureau's table leaves out, from the BPR&D's ("COMPARISON SUMMARY BNS to IPC .pdf")
MISSED = {"IPC": {"142": ["189"], "232": ["178"], "249": ["178"]}}
LAWS = {"IPC": "BNS", "CrPC": "BNSS", "IEA": "BSA"}
SECTION = re.compile(r"(?:^(\d+(?:-?[A-Z]{1,2})?)(?=[\s.(\-]|$)|(?<=\s)(\d+[A-Z]{0,2})\.(?=\s[A-Z“―]))")
PART = re.compile(r"\d+[A-Z]*\s?(?:\(\w{1,5}\)\s?)+")


def rows(page):
    """The table's (left, right) cells, as text; the page prints it twice, and the second starts with the old law."""
    old = re.split(r"(?i)<table", page)[2]
    for row in re.split(r"(?i)<tr\b[^>]*>", old)[1:]:
        cells = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.split(r"(?i)<t[dh]\b[^>]*>", row)[1:]]
        if len(cells) == 2:
            yield cells


def counterparts(cell):
    """"229. Punishment for false evidence." is 229; "61(2)", with no heading, is that sub-section."""
    if PART.match(cell):
        return [re.sub(r"\s", "", p) for p in PART.findall(cell)]
    if m := re.match(r"(\d+[A-Z]*)\.?\s", cell):
        return [m[1]]
    return [re.sub(r"\s", "", p) for p in PART.findall(cell)]  # "Cheating by personation 319(1)"


def table(page):
    out = {}
    for old, new in rows(page):
        gone = new.lower().startswith("deleted")
        a, b = (re.search(r"CHAPTER[- ]([IVXL]+[A-Z]?)\b", c) for c in (old, new))
        if a and (b or gone):
            out.setdefault(f"ch.{a[1]}", []).extend([b[1]] if b else [])
        for m in SECTION.finditer("" if a and old.startswith("CHAPTER") else old):
            number = (m[1] or m[2]).replace("-", "")
            to = counterparts(new)
            if not to and not gone:
                continue
            if m.start() == 0 and PART.match(old):  # "41(2)" went to "35(2)": of section 41, say only 35
                to = [t.split("(")[0] for t in to]
            out.setdefault(number, []).extend(to)
    return {k: [t for t in dict.fromkeys(v) if "(" not in t or t.split("(")[0] not in v] for k, v in out.items()}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    laws = {old: table((Path(sys.argv[1]) / f"SectionTable{new}.html").read_text(encoding="utf-8-sig")) | MISSED.get(old, {}) for old, new in LAWS.items()}
    Path(sys.argv[2]).write_text(json.dumps(laws).replace("}, ", "},\n") + "\n", encoding="utf-8", newline="\n")
    ours = json.loads((Path(__file__).resolve().parents[1] / "eval" / "repealed.json").read_text(encoding="utf-8"))
    whole = lambda to: {t.split("(")[0] for t in to}
    for law, went in laws.items():
        print(law, len(went), "differ:", {k: (ours[law].get(k), v) for k, v in went.items() if k not in ours[law] or whole(ours[law][k]) != whole(v)})
