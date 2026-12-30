"""Where each section and Chapter of the three criminal laws repealed on 1 July 2024 went, from the laws' own texts.

    uv run ingest/section_table.py sources/criminal-laws/acts eval/repealed.json

The folder holds the six Acts as PDFs (sources in its SOURCES.txt): bns, bnss and bsa from the Ministry of Home
Affairs, ipc, crpc and iea from WIPO Lex. Needs pdftotext. An old section goes where most of its wording is: runs of
letters, the rarer the heavier. Pairs decided by reading both laws are in READ.
Output: {"IPC": {"193": ["229"], "18": [], "ch.XI": ["XIV"]}, "CrPC": ..., "IEA": ...}; an empty list is a
provision the new law leaves out.
"""
import json
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

LAWS = {"IPC": "bns", "CrPC": "bnss", "IEA": "bsa"}
LAST = {"ipc": "511", "crpc": "484", "iea": "167", "bns": "358", "bnss": "531", "bsa": "170"}
ENACTED = re.compile(r"(?i)enacted\s+(?:by Parliament.*?)?as\s+follows")
HEAD = re.compile(r"[^\dA-Za-z]*(?:\d{1,2}\s?\[)?\s*(\d+[- ]?[A-Z]{0,2})(?:\.| (?=“))[^\w(]*(?=\S)")
NOTE = re.compile(r"\d+\. ?(?:Subs\.|Ins\.|Omitted by|Added by|Rep\. by|The (?:words?|original|proviso|brackets|figures)\b.*(?:omitted|rep\.|amended|subs\.)|Now see|See\b|Cf\.|Cl\. )")
# decided by reading both laws, where the wording is too short, too changed or too scattered to say
READ = {
    "IPC": {
        "1": ["1(1)"], "4": ["1(5)"], "10": ["2(19)", "2(35)"], "17": ["2(12)"], "25": ["2(9)"], "31": ["2(34)"], "49": ["2(20)"],
        "29A": ["2(39)"],  # no definition of its own now: the IT Act's words keep that Act's meaning
        "54": ["5"], "55": ["5"], "82": ["20"], "139": ["167"],
        "124A": [],  # section 152 is another offence: it has no disaffection towards the Government
        "230": ["178"], "235": ["181"], "246": ["178"], "247": ["178"], "248": ["178"], "249": ["178"],  # altering coin is counterfeiting it
        **dict.fromkeys(["237", "238", "239", "240", "241", "250", "251", "254", "258", "260"], ["179"]),
        **dict.fromkeys(["242", "243", "252", "253", "259"], ["180"]),
        "331": ["120(2)"],
        "309": [],  # section 226 punishes only an attempt made to compel a public servant
        "228A": ["72", "73"], "376": ["64", "65(1)"], "429": ["325"], "444": [], "498A": ["85", "86"],
    },
    "CrPC": {
        "10": ["8(7)", "8(8)"],  # its sub-sections (2) and (3), without the Assistant Sessions Judges
        "16": [], "17": [], "18": [], "19": [],  # there are no Metropolitan Magistrates now
        "41C": ["37"], "241": ["264"], "484": ["531"], "ch.XXXV": ["XXXVII"], "ch.XXXVI": ["XXXVIII"],
    },
    "IEA": {"8": ["6"], "26": ["23(2)"], "88": [], "127": ["132(3)"]},  # 88 was telegrams; section 90 is the old 88A
}
RUN = 14
ALONE, RIVAL = 0.95, 0.5  # a sub-section is named if it has this much of what its section has, and no other has half
ENOUGH = 0.30  # the share of an old section's wording that puts it in a new one


def sections(text, last):
    """{number: (Chapter, text)}, reading section numbers in their order from the enacting words on. The old laws open
    with a list of their sections, so there a heading has to agree with it; a footnote's number doesn't."""
    start = next(ENACTED.finditer(text)).end()
    key = lambda heading: re.sub(r"\W", "", heading).lower()[:6]
    names = {re.sub("[- ]", "", m[1]): key(line[m.end():]) for line in text[:start].split("\n") if (m := HEAD.match(line)) and not NOTE.match(line)}
    due = list(names) if last in names else [str(n) for n in range(1, int(last) + 1)]
    out, chapter, now = {}, "I", None
    for line in text[start:].split("\n"):
        line = line.strip("\f ")
        if m := re.match(r"(?:\d+\[)?CHAPTER\s*([IVXL]+\s?[A-Z]?)\b", line):
            chapter = m[1].replace(" ", "")
            continue
        if now == last and re.match(r"(?:THE )?(?:FIRST )?SCHEDULE|_{5}|-{5}", line):
            break
        if (m := HEAD.match(line)) and not NOTE.match(line):
            # a heading missed must not hold up the rest: look a few ahead, where the list can vouch for them
            n = re.sub("[- ]", "", m[1])
            if n[1:] in due[:1] and key(line[m.end():]) == names.get(n[1:]):
                n = n[1:]  # "1145. Cross-examination": footnote 1's mark, then section 145
            if n in due[:1] or names.get(n) and n in due[:6] and key(line[m.end():]) == names[n]:
                now, due, line = n, due[due.index(n) + 1:], line[m.end():]
                out[now] = (chapter, [])
        if now and not NOTE.match(line):
            out[now][1].append(line)
    return {n: (c, "\n".join(t)) for n, (c, t) in out.items()}


def runs(text):
    """Its runs of RUN letters: the Ministry's PDFs glue words together ("commitsanaffray"), so words won't do."""
    text = re.split(r"(?i)\bSTATE AMENDMENTS?\b", text)[0]
    letters = re.sub(r"\d+\[|[^a-z]", "", text.lower())
    return {letters[i:i + RUN] for i in range(max(1, len(letters) - RUN + 1))}


def parts(text):
    """A new section's sub-sections, in order: [("2", text)]."""
    out, n = [], 0
    for piece in re.split(r"(?m)^(?=\(\d+\))|(?<=––|.—)(?=\(1\))", text):
        if (m := re.match(r"\((\d+)\)", piece)) and int(m[1]) == n + 1:
            n += 1
            out.append([m[1], piece])
        elif out:
            out[-1][1] += piece
    return out


def match(old, new):
    """{old number: (share, new number, with its sub-section if that has nearly all of it)}, the best for each."""
    grams = {n: runs(t) for n, (_, t) in new.items()}
    subs = {n: [(f"{n}({k})", runs(t)) for k, t in parts(t)] for n, (_, t) in new.items()}
    seen = Counter(g for s in grams.values() for g in s)
    weigh = lambda gs: sum(math.log(1 + len(new) / (1 + seen[g])) for g in gs)
    out = {}
    for number, (_, text) in old.items():
        mine = runs(text)
        best = max(grams, key=lambda n: weigh(mine & grams[n]))
        share = weigh(mine & grams[best])
        ranked = sorted(((weigh(mine & g) / share, k) for k, g in subs[best]), reverse=True) if share else []
        clear = ranked and ranked[0][0] > ALONE and (len(ranked) < 2 or ranked[1][0] < RIVAL)
        out[number] = share / weigh(mine), ranked[0][1] if clear else best
    return out


def table(old, new, read):
    out = {n: [to] if share >= ENOUGH else [] for n, (share, to) in match(old, new).items()} | read
    for c in dict.fromkeys(c for c, _ in old.values()):  # a Chapter goes where a quarter of its sections go
        to = Counter(ch for n in old if old[n][0] == c for ch in {new[t.split("(")[0]][0] for t in out[n]})
        out.setdefault(f"ch.{c}", [t for t, k in to.most_common() if k >= 0.25 * to.total()])
    return out


def load(folder):
    for f, last in LAST.items():
        text = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", f"{folder}/{f}.pdf", "-"], capture_output=True, check=True).stdout.decode()
        yield f, sections(text.replace("\r", ""), last)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    acts = dict(load(sys.argv[1]))
    laws = {law: table(acts[law.lower()], acts[f], READ[law]) for law, f in LAWS.items()}
    Path(sys.argv[2]).write_text(json.dumps(laws).replace("}, ", "},\n") + "\n", encoding="utf-8", newline="\n")
    print({k: (len(v), sum(not t for t in v.values())) for k, v in laws.items()})
