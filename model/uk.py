"""UK examples from legislation.gov.uk's point-in-time versions (M2.md T22).

    uv run --with pyarrow model/uk.py sources/uk/lex sources/uk/research/revised-all-versions-xml-ukpga.zip out/examples/uk-versions.jsonl

Contains public sector information licensed under the Open Government Licence v3.0
(https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/): legislation.gov.uk's text, Crown
copyright, from research.legislation.gov.uk's "Revised All Versions" CLML of 13 Dec 2026, and its change records and
amending text as exported by Lex (i.AI) on 29 Nov 2026.

model/lex.py rebuilds an example's before-text from the law now; here both sides are official. The zip holds every
UK Public General Act as it stood from each date a change took effect. An amending unit, read as model/lex.py reads
it and matching Lex's change records one for one, is kept where some step from one version of the amended section to
the next is exactly what the executor gives, word for word. legislation.gov.uk makes one version per date, so a
step can carry several units that took effect that day: they're chained, applied one after another, and kept only if
the chain ends exactly on the next version; a step with a change no read unit makes is lost, not guessed at. A
Schedule's paragraph is read as a section is, a file of its own: the Schedule's number and title as its heading, then
the paragraph as a list item ("- 7. ..."), so "paragraph 7(1) of Schedule 2" is sch.2(7)(1). Records
are written as model/examples.py writes them, with "rebuilt": false, "silver": true (the after-text is an official
consolidation), "versions", the two dates, and "chain", the unit's place in its step's chain and the chain's length:
in a chain of more than one, the texts between its units are the executor's, and only its two ends are official.
legislation.gov.uk prints omitted words as "..." and an omitted provision as its number and dots; both are taken out,
as contract 2 prints an omission as nothing, so a section of dots alone is a section omitted. An insertion placed
after an omitted provision ("after subsection (12) insert", (12) being dots) then has nowhere to go, and is lost.
"""
import difflib
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ops import EditError, apply  # noqa: E402
from examples import example  # noqa: E402
import lex  # noqa: E402

NAME = re.compile(r"\d{4}/(ukpga-.+)-historical-(\d{4}-\d{2}-\d{2})\.xml$")
NUMBERED = re.compile(r"P[2-7]")
THROUGH = {"P1para", "P2para", "P3para", "P4para", "P5para", "P6para", "P7para", "Para", "P", "UnorderedList",
           "OrderedList"}  # containers: their children are read as if they were the parent's


class Unread(ValueError):
    pass


def words(el):
    return " ".join("".join(el.itertext()).split())


def undotted(text):
    """Text with legislation.gov.uk's "..." or ". . ." for omitted or repealed words taken out: contract 2 prints an
    omission as nothing, as the executor makes it. "provider...." is "provider" and its full stop; a text of dots
    alone is an omitted provision."""
    return "" if not text.replace(".", "").strip() else " ".join(re.sub(r"\.\s?\.\s?\.", " ", text).split())


def clml_rows(p1):
    """A section's (P1 element's) rows as model/lex.py's rows() gives them, [depth, label, words]: label None for
    words that aren't a list item of their own ("Where—", or "either the employer or ..." after (a) and (b)), "-"
    for an unlabelled list item (a definition). Anything else, a table or formula, isn't read."""
    out = []

    def walk(children, depth, row):
        for c in children:
            if c.tag == "Text":
                if not (text := undotted(words(c))):
                    continue
                if row is not None and not row[2]:
                    row[2] = text  # an item's own words
                else:
                    out.append([depth, None, text])
            elif NUMBERED.fullmatch(c.tag) or c.tag == "ListItem":
                if c.tag != "ListItem" and c.find("Pnumber") is None:
                    raise Unread(f"{c.tag} without its number")
                item = [depth, words(c.find("Pnumber")) if c.tag != "ListItem" else "-", ""]
                out.append(item)
                walk([k for k in c if k.tag != "Pnumber"], depth + 1, item)
                if not item[2] and out[-1] is item:  # "(5) . . .": omitted, so no line, as contract 2 has it
                    out.pop()
            elif c.tag in THROUGH:
                walk(c, depth, row)
            elif c.tag != "CommentaryRef":
                raise Unread(c.tag)

    if p1.get("AltVersionRefs") or p1.find(".//*[@AltVersionRefs]") is not None:
        raise Unread("versions by extent")
    walk([k for k in p1 if k.tag != "Pnumber"], 0, None)
    return out


def ids(doc, act):
    """{key: [where its IdURI is]} in one version's XML, one pass over it: a section's key is its number, a Schedule
    paragraph's (Schedule, paragraph), the Schedule "1" where the Act's only Schedule has no number."""
    at = defaultdict(list)
    for m in re.finditer(rf'IdURI="http://www\.legislation\.gov\.uk/id/{re.escape(act)}/(?:section/([^"/]+)|'
                         r'schedule(?:/([^"/]+))?/paragraph/([^"/]+))"', doc):
        at[m[1] or (m[2] or "1", m[3])].append(m.start())
    return at


def path_of(key):
    if isinstance(key, str):
        return lex.path_of(key)
    return re.fullmatch(r"\d+[A-Z]*", key[0]) and f"schedule-{key[0].lower()}.md"


def text_of(key, title, rows):
    """A section's file, or a Schedule paragraph's: the Schedule's heading, then the paragraph as a list item
    ("- 7. ..."), its sub-paragraphs under it; a paragraph of dots leaves the heading alone, as OMIT_NODE does."""
    if isinstance(key, str):
        return lex.layout(key, title, rows)
    own = rows[0][2] if rows and rows[0][:2] == [0, None] else ""
    return lex.layout(None, None, rows and [[0, f"{key[1]}.", own]] + [[d + 1, label, w] for d, label, w in rows[bool(own):]],
                      head=f"# {lex.tidy(title)}")


def section(doc, act, number, at=None):
    """(title, P1 element) of a section, or a Schedule paragraph, in one version's XML, or None if it isn't there; a
    paragraph's title is its Schedule's number and title. at is ids(doc, act), for reading many of one version. Only
    the provision's own XML is parsed: a version of a large Act is megabytes."""
    found = (ids(doc, act) if at is None else at).get(number)
    if not found:
        return None
    if len(found) > 1:
        raise Unread("the section twice")
    i, = found
    start = doc.rfind("<P1 ", 0, i)
    prefixes = " ".join(re.findall(r'xmlns:\w+="[^"]*"', doc[:doc.find(">")]))  # leg:, math:, declared on the root
    try:
        p1 = ET.fromstring(f"<w {prefixes}>{doc[start:doc.find('</P1>', i) + 5]}</w>")[0]
    except ET.ParseError as e:  # a section quoted inside it (a BlockAmendment) ends at the first </P1>
        raise Unread("a section inside the section") from e
    if isinstance(number, tuple):  # the Schedule it's in, by the Act's own ID: not a Schedule quoted before it
        ref = f'IdURI="http://www.legislation.gov.uk/id/{act}/schedule'
        s = doc.rfind(f'{ref}/{number[0]}"', 0, start)
        if s < 0 and number[0] == "1":  # the Act's only Schedule, unnumbered
            s = doc.rfind(f'{ref}"', 0, start)
        head = s >= 0 and re.search(r"<Number>(.*?)</Number>(?:\s*<TitleBlock>\s*<Title>(.*?)</Title>)?", doc[s:start], re.S)
        if not head:
            raise Unread("a paragraph outside its Schedule")
        return " ".join(words(ET.fromstring(f"<w {prefixes}>{g}</w>")) for g in head.groups() if g), p1  # "SCHEDULE 1 Consequential amendments"
    group = doc.rfind("<P1group", 0, start)
    title = re.search(r"<Title>.*?</Title>", doc[group:start], re.S) if group >= 0 and "</P1group>" not in doc[group:start] else None
    return undotted(words(ET.fromstring(f"<w {prefixes}>{title[0]}</w>"))) if title else "", p1


def states(z, names, numbers, act):
    """{key: [(date, file text or None)]} across an Act's versions, a new entry only where it changed; or the reason
    it can't be read. Each version is unpacked once, for all the sections and paragraphs."""
    out = {n: [] for n in numbers}
    for date, name in names:
        doc = z.read(name).decode("utf-8")
        at = ids(doc, act)
        for n, got in out.items():
            if isinstance(got, str):
                continue
            try:
                found = section(doc, act, n, at)
                rows = found and clml_rows(found[1])
                text = text_of(n, found[0], rows) if rows or found and isinstance(n, tuple) else None  # a section of
                if text is None and rows:  # dots is gone, as if omitted
                    raise Unread("a provision twice, or a heading inside")
            except Unread as e:
                out[n] = f"layout not read: {e}"
                continue
            if not got or got[-1][1] != text:
                got.append((date, text))
    return out


def distance(a, b):
    """Words deleted and inserted to turn text a into text b."""
    a, b = a.split(), b.split()
    n = len(os.path.commonprefix([a, b]))
    m = len(os.path.commonprefix([a[n:][::-1], b[n:][::-1]]))
    a, b = a[n:len(a) - m], b[n:len(b) - m]
    return len(a) + len(b) - 2 * sum(x.size for x in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())


def chain(path, before, after, us):
    """[(unit, its before-text, its after-text)]: units that, applied one after another, turn one version of a section
    into the next exactly, each time the one that leaves the fewest words different; [] if they don't get there. An
    after-text of None is the section gone (omitted)."""
    # ponytail: greedy, no backtracking; a wrong first pick loses the step, search orders if that shows up
    out, now, pool = [], before, list(us)
    while now != after:
        best, gap = None, distance(now or "", after or "")
        for u in pool if now is not None else ():
            try:
                then = apply({path: now}, u["ops"])
            except EditError:
                continue
            if set(then) <= {path} and (d := distance(then.get(path, ""), after or "")) < gap and (best is None or d < best[0]):
                best = d, u, then.get(path)
        if best is None:
            return []
        _, u, then = best
        out.append((u, now, then))
        now, pool = then, [x for x in pool if x is not u]
    return out


def applies(path, text, ops):
    try:
        apply({path: text}, ops)
        return True
    except EditError:
        return False


def pair(job):
    """The examples and reasons for one amended Act's units."""
    zpath, act, names, units = job
    kept, why = [], Counter()
    with zipfile.ZipFile(zpath) as z:
        by_section = defaultdict(list)
        for u in units:
            by_section[u["number"]].append(u)
        every = states(z, names, by_section, act)
        for number, us in by_section.items():
            got = every[number]
            if isinstance(got, str):
                why[got] += len(us)
                continue
            path = path_of(number)
            steps = [(a, b) for a, b in zip(got, got[1:]) if a[1]]  # b[1] None: the section omitted
            left = list(us)
            for (d0, before), (d1, after) in steps:
                done = chain(path, before, after, left)
                for k, (u, b, a) in enumerate(done, 1):
                    source, output, targets, seen, now = example({path: b}, u["heading"], u["text"], u["ops"])
                    assert now == ({path: a} if a else {})
                    why["kept" if len(done) == 1 else "kept, in a chain"] += 1
                    kept.append({"law": act, "act": u["act"], "section": u["section"], "silver": True, "rebuilt": False,
                                 "round_trip": True, "versions": [d0, d1], "chain": [k, len(done)], "input": source,
                                 "output": output, "targets": targets, "shown": seen, "before": {path: b},
                                 "after": {path: a} if a else {}})
                left = [u for u in left if not any(u is x for x, _, _ in done)]
            for u in left:
                why["applies, but its step has a change no read unit makes" if any(applies(path, b, u["ops"]) for (_, b), _ in steps)
                    else "applies to no version" if steps else "not in two versions"] += 1
    return kept, why


def units(folder):
    """{amended Act: [unit]} for every amending unit read as model/lex.py reads it, its operations matching its
    change records one for one, and the reasons for the rest."""
    import pyarrow.parquet as pq
    records = list({r["id"]: r for r in pq.read_table(Path(folder, "amendment.parquet"), columns=[
        "id", "changed_legislation", "changed_provision", "affecting_legislation", "affecting_provision",
        "affecting_year", "type_of_effect"]).to_pylist()}.values())
    by_amending = defaultdict(list)
    for r in records:
        if lex.amending(r):
            by_amending[lex.amending(r)[:2]].append(r)
    wanted = {a for a, rs in by_amending.items() if any(r["type_of_effect"] in lex.READS and lex.changed_key(r) for r in rs)}
    cited = defaultdict(set)
    for r in records:
        if (a := lex.amending(r)) and a[1].startswith("schedule") and a[2]:
            cited[a[0], lex.holder(a[1])].add((a[1].rsplit("/", 1)[1], a[2][0]))
    texts = lex.sections(folder, {(act, lex.holder(key)) for act, key in wanted})
    out, why = defaultdict(list), Counter()
    for a in sorted(wanted):
        if (a[0], lex.holder(a[1])) not in texts:
            why["amending section not in Lex"] += 1
            continue
        title, text = texts[a[0], lex.holder(a[1])]
        found = lex.paragraphs(text, cited[a[0], lex.holder(a[1])]).get(a[1].rsplit("/", 1)[1]) if a[1].startswith("schedule") else lex.rows(text)
        if not found:
            why["Schedule paragraph not placed"] += 1
            continue
        us = lex.units(found)
        opening = us[0][1][0] if us[0][1] else None  # "(1) The Pensions Act 2004 is amended as follows."
        for label, lines in us:
            mine = [r for r in by_amending[a] if lex.TEXTUAL.search(r["type_of_effect"] or "")
                    and (label is None or (lex.amending(r)[2][:1] or (None,))[0] == label)]
            if not mine:
                continue
            sec = {lex.changed_key(r) for r in mine}
            if any(r["type_of_effect"] not in lex.READS for r in mine) or len(sec) != 1 or None in sec:
                why["a change the reader doesn't read, or more than one provision"] += 1
                continue
            (act, number), = sec
            lead = [opening] if label and opening and opening is not lines[0] and re.search(r"\bamended as follows", opening[2]) else []
            lines = lead + lines
            ops = lex.read(lines)
            if ops is None:
                why["not read"] += 1
            elif any(v.count("“") != v.count("”") for op in ops for v in op.values() if isinstance(v, str)):
                why["a quotation mark lost"] += 1
            elif not all(any(lex.matches(r, op) for op in ops) for r in mine) or not all(any(lex.matches(r, op) for r in mine) for op in ops):
                why["operations and records differ"] += 1
            elif not path_of(number):
                why["amended section's number not read"] += 1
            else:
                out[act].append({"act": a[0], "section": a[1] + (f"({label})" if label else ""), "number": number,
                                 "heading": lex.tidy(title), "text": lex.instruction(lines), "ops": ops})
    return out, why


def main(folder, zpath, out):
    jobs, why = units(folder)
    index = defaultdict(list)
    for name in zipfile.ZipFile(zpath).namelist():
        if m := NAME.match(name):
            index[m[1]].append((m[2], name))
    print(f"{sum(map(len, jobs.values())):,} units read, in {len(jobs):,} amended Acts", flush=True)
    work = []
    for act, us in sorted(jobs.items()):
        names = sorted(index.get(act.replace("/", "-"), []))
        if names:
            work.append((zpath, act, names, us))
        else:
            why["amended Act not in the versions (not a UK Public General Act)"] += len(us)
    kept = []
    with ProcessPoolExecutor() as pool:
        for k, w in pool.map(pair, work):
            kept += k
            why += w
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8", newline="\n")
    for k, n in why.most_common():
        print(f"{n:>7,}  {k}")
    print(f"{out}: {len(kept):,} examples, {sum(len(json.loads(r['output'])) for r in kept):,} operations")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
