"""UK examples from Lex's bulk export (M2.md T22), while legislation.gov.uk's own bulk data waits on access.

    uv run --with pyarrow model/lex.py sources/uk/lex out/examples/uk.jsonl

Contains public sector information licensed under the Open Government Licence v3.0
(https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/): legislation.gov.uk's text and change
records, Crown copyright, as exported by Lex (i.AI, https://lex.lab.i.ai.gov.uk) on 29 Nov 2026.

Lex has every change record (which provision changed which, and how) and every section as it reads now, not as it
read before a change. So an example is built backwards, from a change that is the last on its provision:

- the instruction is one numbered provision of an amending section or Schedule paragraph ("(2) In section 40— (a)
  after subsection (2) insert— ..."), with an opening "(1) The Pensions Act 2004 is amended as follows." if there
  is one; the amended provision is in a section of a revised Act;
- `read()` turns it into operations, which must match the change records one for one: the provision each record
  names, and the kind ("words substituted": SUBSTITUTE_WORDS; "inserted": INSERT_NODE);
- the after-text is the section now; the words or provisions each operation writes must be there, where it writes
  them, laid out as the executor lays them out;
- the before-text is the after-text with the operations undone, which only word changes and insertions allow (an
  omitted or substituted provision's old text is in neither).

So the after-text and the records are official and checked; the before-text is rebuilt, never compared with an
official one. Once legislation.gov.uk's point-in-time versions are available, a sample measures how often it's right.
Lex prints quoted blocks without their quotes (`grouped()` finds where each ends) and a Schedule's paragraphs and
sub-paragraphs at one depth (`paragraphs()` tells them apart). Records are written as model/examples.py writes them,
with "rebuilt": true and "silver": false.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ops import EditError, apply, find, follows, nodes, render, structure  # noqa: E402
from examples import example  # noqa: E402

PRIMARY = ("ukpga", "asp", "anaw", "asc", "nia", "ukcm")  # revised on legislation.gov.uk; secondary legislation isn't
KINDS = {"word substituted": "SUBSTITUTE_WORDS", "words substituted": "SUBSTITUTE_WORDS",  # the change records' kinds
         "word inserted": "INSERT_WORDS", "words inserted": "INSERT_WORDS", "words added": "INSERT_WORDS",
         "inserted": "INSERT_NODE", "added": "INSERT_NODE"}  # that can be undone: the new text is the instruction's
READS = {**{k: {v} for k, v in KINDS.items()}, "sum substituted": {"SUBSTITUTE_WORDS"},  # what read() reads, for
         "substituted": {"SUBSTITUTE_NODE", "SUBSTITUTE_WORDS"},  # model/uk.py, where both versions are official
         "omitted": {"OMIT_NODE", "OMIT_WORDS"}, "repealed": {"OMIT_NODE", "OMIT_WORDS"},
         **dict.fromkeys(("word omitted", "words omitted", "word repealed", "words repealed"), {"OMIT_WORDS"})}
TEXTUAL = re.compile(r"substitut|insert|omit|repeal|replace|add|amend|renumber|revoke|text", re.I)  # changes text
ITEM = re.compile(r"^(\t*)(?:([0-9]+[A-Z]*|[a-z]{1,4}|[A-Z]{1,2}[0-9]*)\)|(-)) (.*)$")
FILES = {"s": "section", "reg": "regulation", "art": "article"}
URI = re.compile(r"gov\.uk/(?:id/)?([a-z]+/\d{4}/\d+)/((?:section|regulation|article)/\d+[A-Z]*|schedule(?:/\d+[A-Z]*)?)$")


def tidy(text):
    """One space between words, none before closing punctuation or after an opening bracket or quote: Lex joins
    every XML text node with a space."""
    return re.sub(r"([(“])\s+", r"\1", re.sub(r"\s+([,.;:)”])", r"\1", " ".join(text.split())))


def rows(text):
    """Lex's lines after the heading as [depth, label, words], label "-" for an unlabelled list item and None for
    plain words: an inline quotation's line breaks joined, and a line an inline element broke ("In section 84(5)",
    then "(information ...), for ...") joined to the one before."""
    text = re.sub(r"“[^”“]*”", lambda m: m[0] if re.search(r"\n\t*\w+\) ", m[0]) else " ".join(m[0].split()), text)
    lines = text.split("\n")
    out = []
    for line in lines[1:] if re.match(r"(?:Section|Article|Regulation|Rule) \S+\)", lines[0]) else lines:
        line = re.sub(r"(?<=\S)\s+\*[^*]+\*\s*$", "", line)  # a cross-heading printed at the end of a line
        if not line.strip():
            continue
        m = ITEM.match(line)
        if m:
            out.append([len(m[1]), m[2] or "-", m[4]])
        elif out and not re.search(r"[.;:—,]\s*$", out[-1][2]):
            out[-1][2] += " " + line.strip()
        else:
            out.append([len(line) - len(line.lstrip("\t")), None, line])
    return out


def section_file(number, title, text):
    """A section's text in contract 2's format ("# 46. Title", "- (1) ...", "  - (a) ..."), or None for a layout
    this doesn't read (a heading inside a section)."""
    return layout(number, title, rows(text))


def layout(number, title, found, head=None):
    """section_file() from rows as rows() gives them (model/uk.py reads them from legislation.gov.uk's XML, and
    gives a Schedule paragraph's file its own heading line)."""
    out, items = [head or f"# {number}. {tidy(title)}".rstrip(), ""], False
    for depth, label, words in found:
        if label is None and words.lstrip().startswith(("#", "*")):
            return None
        if label or items:  # words after a list: an unlabelled provision at the list's depth
            items = True
            mark = "" if not label or label == "-" else f"{label} " if label.endswith(".") else f"({label}) "  # "7.": a
            out.append(f"{'  ' * depth}- {mark}{tidy(words)}")  # Schedule's paragraph
        else:
            out.append(tidy(words))
    text = "\n".join(out) + "\n"
    ids = [n[0] for n in nodes(text)]
    return text if len(ids) == len(set(ids)) else None  # a provision twice: Lex prints both of its versions


def path_of(number):
    m = re.fullmatch(r"(\d+)([A-Z]*)", str(number))
    return m and f"section-{int(m[1]):03d}{m[2].lower()}.md"


def provision(cited):
    """legislation.gov.uk's provision ("s. 46(6)", "reg. 3(2)(a)") as (kind, number, labels), or None."""
    m = re.fullmatch(r"(s|reg|art)\. (\d+[A-Z]*)((?:\([0-9A-Za-z]+\))*)", cited or "")
    return m and (FILES[m[1]], m[2], re.findall(r"\(([0-9A-Za-z]+)\)", m[3]))


SCHEDULED = re.compile(r"Sch\.(?: (\d+[A-Z]*))? para\. (\d+[A-Z]*)((?:\([0-9A-Za-z]+\))*)")  # "Sch. 1 para. 5(2)": changed


def target(cited):
    """The executor's target for a change record's provision: "s. 46(6)" is s.46(6), "Sch. 1 para. 5(2)" sch.1(5)(2)
    (the Schedule 1 when the Act's one Schedule has no number)."""
    if p := provision(cited):
        return p[0] == "section" and f"s.{p[1]}" + "".join(f"({x})" for x in p[2])
    m = SCHEDULED.fullmatch(cited or "")
    return m and f"sch.{m[1] or 1}({m[2]}){m[3]}"


def overlaps(a, b):
    return a.startswith(b) or b.startswith(a)


def changed(r):
    """(Act, section) a record changes, for a section of a revised Act; else None."""
    if (r["changed_legislation"] or "").split("/")[0] in PRIMARY and (p := provision(r["changed_provision"])) and p[0] == "section":
        return r["changed_legislation"], p[1]


def changed_key(r):
    """changed(), or for a paragraph of a revised Act's Schedule (Act, (Schedule, paragraph)): model/uk.py keeps
    each Schedule paragraph apart, as it keeps each section."""
    if c := changed(r):
        return c
    if (r["changed_legislation"] or "").split("/")[0] in PRIMARY and (m := SCHEDULED.fullmatch(r["changed_provision"] or "")):
        return r["changed_legislation"], (m[1] or "1", m[2])


SCHEDULE = re.compile(r"[Ss]ch\.(?: (\d+[A-Z]*))? para\. (\d+)((?:\([0-9A-Za-z]+\))*)")  # "Sch. 6 para. 6(6)"


def amending(r):
    """(Act, "section/25" or "schedule/6/6", labels) of the amending provision a record comes from: a section,
    regulation or article, or a Schedule's paragraph ("schedule/6/6" is paragraph 6 of Schedule 6); else None."""
    cited = r["affecting_provision"] or ""
    if p := provision(cited):
        return r["affecting_legislation"], f"{p[0]}/{p[1]}", tuple(p[2])
    if m := SCHEDULE.fullmatch(cited):
        return (r["affecting_legislation"], f"schedule{'/' + m[1] if m[1] else ''}/{m[2]}",
                tuple(re.findall(r"\((\w+)\)", m[3])))


def paragraphs(text, cited=frozenset()):
    """A Schedule's paragraphs {"6": rows}, a paragraph's sub-paragraphs its depth-0 rows. Lex prints both at one
    depth, "2) " (a paragraph with sub-paragraphs: no words of its own) then "1) ...", "2) ...": paragraph numbers
    run on through the Schedule and sub-paragraph numbers start again, so they tell which is which, except where
    sub-paragraph k + 1 could also be paragraph p + 1. Then it's the sub-paragraph if a change record cites it
    (cited holds ("1", "2") for "para. 1(2)") or if it names no section, Schedule or Act outside its quotations, as
    "In subsection (2), ..." doesn't; a wrong guess fails the checks against the records later, and is lost, not
    kept. A paragraph with a depth-0 label that isn't a number ("2A)") is left out."""
    out, para, sub, bad = {}, None, None, set()
    for (depth, label, words), block in grouped(rows(text), lambda l: para is not None and l == str(int(para) + 1)):
        if label is None and depth == 0 and re.match(r"(?:#|\*|SCHEDULE\b)", words.strip()):
            continue  # a Part's title or a cross-heading
        n = int(label) if depth == 0 and label and label.isdigit() else None
        if n is None:
            if depth == 0 and label not in (None, "-"):
                bad.add(para)
            if para is not None:
                out[para] += [[depth, None if depth == 0 else label, words], *(block or [])]
            continue
        empty, after = not words.strip(), para is not None and n == int(para) + 1
        if para is None or empty and after:  # a paragraph; sub-paragraphs follow when it has no words
            para, sub = str(n), 0 if empty else None
            out[para] = [] if empty else [[0, None, words]]
        elif sub is not None and n == sub + 1 and (not after or (para, label) in cited or not re.search(
                r"\b(?:[Ss]ection|[Ss]chedule|[Aa]rticle|[Rr]egulation|[Rr]ule)s?\s+\d|\bAct\b", unquote(words))):
            sub = n
            out[para].append([0, label, words])
        elif after:
            para, sub = str(n), None
            out[para] = [[0, None, words]]
        else:
            bad |= {para, str(n)}
            para, sub = str(n), None
            out[para] = [[0, None, words]]
        out[para] += block or []
    return {k: v for k, v in out.items() if k not in bad}


OPENS = re.compile(r"(?:insert|substitute|inserted|substituted|add|added)\s*—\s*$")
CLOSES = re.compile(r"\s[;.,](?:\s+(?:and|or))?\s*$")  # where Lex dropped the closing quote: "... notice). ;"


def grouped(found, ends=lambda label: False):
    """Rows as (row, block): block holds the rows a "insert—" or "substitute—" introduces (None for other rows),
    which Lex prints after it without quotes. A block ends at a stray " ;" or " ." where the closing quote was, or
    before a row where the instructions' own labels go on, or one ends() says is next ("3)" after paragraph 2)."""
    i = 0
    while i < len(found):
        (depth, label, words), block = found[i], None
        i += 1
        if OPENS.search(words) and i < len(found):
            block = []
            while i < len(found):
                d, l, w = found[i]
                if block and (d < depth or d == depth and label and l and follows(l, label) or d == 0 and ends(l)):
                    break
                block.append(found[i])
                i += 1
                if CLOSES.search(w):
                    break
        yield (depth, label, words), block


def last_changes(records):
    """The records that are the last textual change of their provision: no other amending section changes it, or
    what holds it, or what it holds, in the same year or later."""
    by_section = defaultdict(list)
    for r in records:
        if changed(r) and TEXTUAL.search(r["type_of_effect"] or ""):
            by_section[changed(r)].append(r)
    last = set()
    for rs in by_section.values():
        for r in rs:
            mine = target(r["changed_provision"])
            if not any((amending(o) or ())[:2] != (amending(r) or ())[:2] and overlaps(target(o["changed_provision"]), mine)
                       and (o["affecting_year"] or 0) >= (r["affecting_year"] or 0) for o in rs):
                last.add(r["id"])
    return last


def units(found):
    """An amending section's (or Schedule paragraph's) rows as its numbered provisions, (label, lines): the whole,
    labelled None, when it has none. A line is (depth, label, words, block), block the lines it inserts or
    substitutes (grouped()), each "(label) words"."""
    lines = []
    for (depth, label, words), block in grouped([(d, None if l == "-" else l, w) for d, l, w in found]):
        if block is not None:
            block = [f"{f'({l}) ' if l else ''}{tidy(CLOSES.sub('', w))}" for _, l, w in block]
        lines.append((depth, label, tidy(words), block))
    top = [n for n, (d, l, _, _) in enumerate(lines) if d == 0 and l]
    if not top:
        return [(None, lines)]
    return [(lines[a][1], lines[a:b]) for a, b in zip(top, top[1:] + [len(lines)])]


SECTION = re.compile(r"\b[Ss]ection\s+(\d+[A-Z]*)((?:\([0-9A-Za-z]+\))*)")
WHERE = re.compile(r"\b[Ii]n\s+(?:sub-?section|paragraph|sub-paragraph)\s+((?:\([0-9A-Za-z]+\))+)")
EACH = re.compile(r"\b[Ii]n\s+(?:each\s+of\s+)?(?:sub-?sections|paragraphs|sub-paragraphs)\s+"  # "in each of
                  r"(\([0-9A-Za-z]+\)(?:,?\s*(?:and\s+)?\([0-9A-Za-z]+\))+)")  # subsections (6A), (6B) and (7)"
INSERTED = r"(?:insert|there\s+(?:is|are|shall\s+be)\s+inserted)"  # older drafting: "there is inserted"
KIND = r"(?:sub-?section|paragraph|sub-paragraph)"
NODE = re.compile(rf"\b(?P<position>after|before)\s+{KIND}\s+\((?P<label>[0-9A-Za-z]+)\)(?:\s+of\s+that\s+section)?"
                  rf"(?:\s*\([^)]*\))?,?\s+{INSERTED}\s*—$", re.I)  # "after paragraph (b) (and before the “and”) insert—"
AT_END = re.compile(rf"\bat\s+the\s+end(?:\s+of\s+{KIND}\s+(?P<labels>(?:\([0-9A-Za-z]+\))+))?(?:\s*\([^)]*\))?,?\s+"
                    rf"(?:{INSERTED}|add|there\s+(?:is|are|shall\s+be)\s+added)\s*—$", re.I)
INSERT = re.compile(rf"\b(?P<position>after|before)\s+(?:the\s+words?\s+)?“(?P<anchor>[^”]+)”,?\s+{INSERTED}"
                    r"(?:\s+the\s+words?)?\s+“(?P<text>[^”]+)”", re.I)
SCHED = re.compile(r"^(?:[Ii]n\s+)?(?:[Pp]aragraph\s+(?P<para>\d+[A-Z]*)(?P<plabels>(?:\([0-9A-Za-z]+\))*)\s+of\s+)?(?:Schedule\s+(?P<n>\d+[A-Z]*)|"
                   r"the\s+Schedule)\b")  # "In paragraph 5(2) of Schedule 1", "Schedule 1 is amended", "In the Schedule"
BARE = r"paragraph\s+(?P<bare>\d+[A-Z]*(?:\([0-9A-Za-z]+\))*)"  # a Schedule's paragraph: "paragraph 5(2)"
IN_BARE = re.compile(rf"\b(?:[Ii]n\s+{BARE}(?![\w(]|\s+of\s+(?:the\s+)?Schedule)|{BARE.replace('bare', 'amended')}(?:\s*\([^()]*\))?\s+"
                     r"(?:is|shall\s+be)\s+amended\b)")  # "in paragraph 5(2)", "paragraph 2 is amended as follows"
AMENDED = re.compile(r"\b(?:is|shall\s+be)\s+amended\b")  # "In Schedule 4A, paragraph 2 is amended as follows."
FOR_NODE = re.compile(rf"\bfor\s+(?:{KIND}\s+(?P<labels>(?:\([0-9A-Za-z]+\))+)|{BARE}|section\s+\d+[A-Z]*)(?:\s*\([^)]*\))*,?\s+"
                      r"(?:substitute|there\s+(?:is|are|shall\s+be)\s+substituted)\s*—$", re.I)  # "for subsection (4) substitute—"
EVERY = (r"(?P<every>\s*\(in\s+(?:both|each|all)\s+(?:the\s+)?places?[^)]*\)|,?\s+(?:in\s+(?:both|each|all)\s+(?:the\s+)?places?"
         r"(?:\s+where\s+(?:it|they)\s+occurs?)?|(?:in\s+each\s+place|wherever)\s+(?:it|they)\s+occurs?),?)?")
SUBSTITUTE = re.compile(r"\bfor\s+(?:the\s+words?\s+)?(?:from\s+“(?P<old>[^”]+)”\s+to\s+“(?P<to>[^”]+)”|“(?P<one>[^”]+)”)" + EVERY
                        + r",?\s+(?:substitute|there\s+(?:is|are|shall\s+be)\s+substituted(?:\s+the\s+words?)?)\s+“(?P<new>[^”]+)”",
                        re.I)  # 'for the words from “A” to “B” substitute “C”', 'for “X” (in both places) substitute “Y”'
OMIT = re.compile(r"\b(?:omit|leave\s+out)\s+(?:the\s+words?\s+)?(?:from\s+“(?P<text>[^”]+)”\s+to\s+“(?P<to>[^”]+)”|"
                  r"(?P<list>“[^”]+”(?:(?:,|,?\s+and|,?\s+or)\s+“[^”]+”)*))" + EVERY, re.I)  # 'omit “X” and “Y”'
OMITTED = re.compile(r"(?:\bthe\s+words?\s+)?(?:from\s+“(?P<text>[^”]+)”\s+to\s+“(?P<to>[^”]+)”|“(?P<list>[^”]+)”)" + EVERY
                     + r",?\s+(?:is|are|shall\s+be)\s+(?:omitted|repealed|left\s+out)\b", re.I)  # '“X” is omitted'
GONE = re.compile(rf"\b(?:(?:omit|repeal)\s+(?:{KIND}\s+(?P<labels>(?:\([0-9A-Za-z]+\))+)|{BARE}|section\s+\d+[A-Z]*(?:\([0-9A-Za-z]+\))*)"
                  rf"|{KIND}\s+(?P<passive>(?:\([0-9A-Za-z]+\))+)\s+(?:is|shall\s+be)\s+(?:omitted|repealed)\b"
                  rf"|{BARE.replace('bare', 'pbare')}\s+(?:is|shall\s+be)\s+(?:omitted|repealed)\b"
                  r"|section\s+\d+[A-Z]*(?:\([0-9A-Za-z]+\))*(?:\s+of\s+(?:the\s+)?[^,()]+?)?(?:\s*\([^)]*\))?\s+(?:is|shall\s+be)\s+"
                  r"(?:omitted|repealed)\b)(?![0-9A-Za-z]|\s*(?:(?:,|and|or|to)\s*)?\([0-9A-Za-z]+\)|\s*(?:,|and|or|to)\s+\d)", re.I)  # "omit subsection (6)", "section 69 is repealed"
DESCRIBED = re.compile(r"\((?:as\s+|which\s+(?:was|were|is|are)\s+)?(?:inserted|substituted|added|amended)\s+by\b[^()]*(?:\([^()]*\)[^()]*)*\)",
                       re.I)  # "(inserted by section 109(2) of LURA 2023)": a description, not an instruction
VERB = re.compile(r"\b(?:substitute|insert|omit|repeal|leave out|add|substituted|inserted|omitted|repealed|added)\b", re.I)


def unquote(text):
    return re.sub(r"“[^”]*”", " ", text)


def cite(bare):
    """A Schedule paragraph as a target's labels: "5(2)" is (5)(2)."""
    return bare and re.sub(r"^(\d+[A-Z]*)", r"(\1)", bare)


def read(lines):
    """Operations for a unit's lines, or None if any instruction isn't one of the forms read: words substituted or
    inserted ('for “X” substitute “Y”', 'after “A” insert “B”'), and provisions inserted ("after subsection (2)
    insert—"); where, from "In section 40", "in subsection (9)" and the lines leading into it. Also read, for
    model/uk.py only (this file can't undo them): words omitted ('omit “X”', 'omit the words from “A” to “B”', '“X” is
    omitted'), one provision omitted or repealed ("omit subsection (6)", "section 69 is repealed"), and one provision
    substituted ("for subsection (4) substitute—"). More than one provision at once isn't read. Places are sections
    or Schedule paragraphs ("In paragraph 5(2) of Schedule 1", "Schedule 4 is amended as follows", then "in paragraph
    3"); a place in an "is amended as follows" line holds for the lines after it."""
    ops, file, context = [], None, []
    for depth, _, words, block in lines:
        plain = unquote(words)
        m = min(filter(None, (SECTION.search(plain), SCHED.search(plain))), key=lambda m: m.start(),
                default=None)  # a Schedule only where an instruction starts, not "(which introduces Schedule 5)"
        if m and m.re is SECTION:
            file = f"s.{m[1]}"
            here = "".join(f"({x})" for x in re.findall(r"\((\w+)\)", m[2]))
        elif m:  # a Schedule: "In paragraph 5 of Schedule 1", "Schedule 1 is amended as follows"
            file, here = f"sch.{m['n'] or 1}", cite(m["para"] and m["para"] + m["plabels"]) or ""
        else:
            here = ""
        locs = [(m.start(), m[1]) for m in WHERE.finditer(plain)]
        if file and file.startswith("sch."):  # "In paragraph 5, in sub-paragraph (2)": (5)(2)
            locs += [(m.start(), cite(m["bare"] or m["amended"])) for m in IN_BARE.finditer(plain)]
        here += "".join(loc for _, loc in sorted(locs))
        context = [(d, loc) for d, loc in context if d < depth]
        where = f"{file}{''.join(loc for _, loc in context)}{here}"
        found = []
        if block is not None:
            if m := NODE.search(plain):
                found.append({"op": "INSERT_NODE", "target": f"{where}({m['label']})", "position": m["position"].lower(),
                              "block": "\n".join(block)})
            elif m := AT_END.search(plain):
                found.append({"op": "ADD_AT_END", "target": where + (m["labels"] or ""), "block": "\n".join(block)})
            elif m := FOR_NODE.search(plain):
                found.append({"op": "SUBSTITUTE_NODE", "target": where + (m["labels"] or cite(m["bare"]) or ""), "block": "\n".join(block)})
            else:
                return None
            places, extra = [""], 0
        else:
            places = [f"({x})" for x in re.findall(r"\((\w+)\)", m[1])] if (m := EACH.search(plain)) else [""]
            found += [{"op": "SUBSTITUTE_WORDS", "target": where + p, "old": m["old"] or m["one"], "new": m["new"],
                       **({"to": m["to"]} if m["to"] else {}), **({"every": True} if m["every"] else {})}
                      for m in SUBSTITUTE.finditer(words) for p in places]
            found += [{"op": "INSERT_WORDS", "target": where + p, "position": m["position"].lower(),
                       "anchor": m["anchor"], "text": m["text"]} for m in INSERT.finditer(words) for p in places]
            omits = [m for pattern in (OMIT, OMITTED) for m in pattern.finditer(words)]
            texts = [(re.findall(r"“([^”]+)”", m["list"]) or [m["list"]] if m["list"] else [m["text"]], m) for m in omits]
            found += [{"op": "OMIT_WORDS", "target": where + p, "text": x, **({"to": m["to"]} if m["to"] else {}),
                       **({"every": True} if m["every"] else {})} for xs, m in texts for x in xs for p in places]
            extra = sum(len(xs) - 1 for xs, _ in texts)
            gone = [m for m in GONE.finditer(plain)]
            if gone and places != [""]:
                return None
            found += [{"op": "OMIT_NODE", "target": where + (m["labels"] or m["passive"] or cite(m["bare"] or m["pbare"]) or "")} for m in gone]
        if len(found) != (len(VERB.findall(DESCRIBED.sub(" ", plain))) + extra) * len(places) or found and not file:  # not read: no guessing
            return None
        if not found and words.rstrip().endswith("—"):
            context.append((depth, here))
        elif not found and file and AMENDED.search(plain):  # "Section 9(2) is amended as follows": the lines after
            file += here  # are inside s.9(2)
        ops += found
    return ops or None


def effects(op):
    """The provisions a change record may name for an op: an inserted provision's own label ("s.40(2A)"), or
    legislation.gov.uk's run of them ("s.2(4A)(4B)")."""
    if op["op"] not in ("INSERT_NODE", "ADD_AT_END", "SUBSTITUTE_NODE"):
        return {op["target"]}
    parent = op["target"] if op["op"] == "ADD_AT_END" else re.sub(r"\([0-9A-Za-z]+\)$", "", op["target"])
    new = [m[1] for d, line in structure(op["block"]) if d == 0 and (m := re.match(r"\((\w+)\)", line))]
    return {parent + f"({x})" for x in new} | {parent + "".join(f"({x})" for x in new)} | (
        {op["target"]} if op["op"] == "SUBSTITUTE_NODE" else set())  # "s. 5(3)(3A) substituted for s. 5(3)"


def matches(record, op):
    kind = "INSERT_NODE" if op["op"] == "ADD_AT_END" else op["op"]  # either is "inserted"
    return kind in READS.get(record["type_of_effect"], ()) and target(record["changed_provision"]) in effects(op)


def undo(files, op):
    """The law before op, given the law after it: what op wrote, found where it writes it, taken out."""
    path, first, end, depth = find(files, op["target"])
    lines = files[path].split("\n")
    if op["op"] in ("INSERT_NODE", "ADD_AT_END"):
        if first is None and op["op"] == "INSERT_NODE":
            raise EditError(f"{op['target']}: a whole section inserted")
        if first is None:  # at the end of the section
            end = len(lines) - (lines[-1] == "")
        block = render(op["block"], depth + (op["op"] == "ADD_AT_END"), False)
        at = end - len(block) if op["op"] == "ADD_AT_END" else end if op["position"] == "after" else first - len(block)
        if lines[at:at + len(block)] != block:
            raise EditError(f"{op['target']}: the inserted provisions aren't there as the executor lays them out")
        return {**files, path: "\n".join(lines[:at] + lines[at + len(block):])}
    if first is None:
        first, end = 1, len(lines)
    region = "\n".join(lines[first:end])
    if op["op"] == "SUBSTITUTE_WORDS":
        written, back = op["new"], op["old"]
    else:
        gap = "" if op["text"][0] in ",;:.)" else " "
        written = f"{op['anchor']}{gap}{op['text']}" if op["position"] == "after" else f"{op['text']} {op['anchor']}"
        back = op["anchor"]
    hits = list(re.finditer((r"(?<!\w)" if re.match(r"\w", written) else "") + re.escape(written)
                            + (r"(?!\w)" if re.search(r"\w$", written) else ""), region))
    if len(hits) != 1:
        raise EditError(f"{op['target']}: {written!r} is there {len(hits)} times, not once")
    region = region[:hits[0].start()] + back + region[hits[0].end():]
    return {**files, path: "\n".join(lines[:first] + region.split("\n") + lines[end:])}


def build(unit, records, law):
    """A record as model/examples.py writes them, for one unit and its change records, or the reason it can't be."""
    heading, lines = unit
    ops = read(lines)
    if ops is None:
        return "not read"
    if any(v.count("“") != v.count("”") for op in ops for v in op.values() if isinstance(v, str)):
        return "a quotation mark lost"  # "“listed building includes": Lex drops one inside a definition
    if not all(any(matches(r, op) for op in ops) for r in records) or not all(any(matches(r, op) for r in records) for op in ops):
        return "operations and records differ"
    after = dict(law)
    before = after
    try:
        for op in reversed(ops):
            before = undo(before, op)
        if apply(before, ops) != after:
            return "doesn't reapply"
    except EditError:
        return "not where the instruction puts it"
    source, output, targets, seen, now = example(before, heading, instruction(lines), ops)
    assert now == after
    return {"input": source, "output": output, "targets": targets, "shown": seen, "before": before, "after": after}


def instruction(lines):
    """A unit's lines as the example's amending text, quoted blocks back in their quotes."""
    return "\n".join(f"{f'({label}) ' if label else ''}{words}"
                     + (f"\n“{chr(10).join(block)}”;" if block else "") for _, label, words, block in lines)


def holder(key):
    """The text a key's provision is in: a Schedule for one of its paragraphs ("schedule/6/6": "schedule/6")."""
    return re.sub(r"^(schedule(?:/\d+[A-Z]*)?)/\d+$", r"\1", key)


def sections(folder, keys):
    """{(Act, "section/40"): (title, text)} for the keys ("schedule/6" for a Schedule), from Lex's
    legislation_section files."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    acts = sorted({k[0] for k in keys})
    out = {}
    for file in sorted(Path(folder, "legislation_section").glob("*.parquet")):
        have = pq.read_schema(file).names  # older files have no provenance_source
        table = pq.read_table(file, columns=[c for c in ("uri", "legislation_id", "title", "text", "provenance_source") if c in have])
        ids = pc.replace_substring_regex(table["legislation_id"], r"^.*gov\.uk/(?:id/)?", "")
        for row in table.filter(pc.is_in(ids, value_set=__import__("pyarrow").array(acts))).to_pylist():
            m = URI.search(row["uri"] or "")
            if m and (m[1], m[2]) in keys and row.get("provenance_source") in (None, "None"):  # XML, not OCR
                out[m[1], m[2]] = (row["title"] or "", row["text"] or "")
    return out


def main(folder, out):
    import pyarrow.parquet as pq
    records = list({r["id"]: r for r in pq.read_table(Path(folder, "amendment.parquet"), columns=[
        "id", "changed_legislation", "changed_provision", "affecting_legislation", "affecting_provision",
        "affecting_year", "type_of_effect"]).to_pylist()}.values())
    last = last_changes(records)
    by_amending = defaultdict(list)
    for r in records:
        if amending(r):
            by_amending[amending(r)[:2]].append(r)
    wanted = {a for a, rs in by_amending.items() if any(r["id"] in last and r["type_of_effect"] in KINDS for r in rs)}
    cited = defaultdict(set)  # ("1", "2") for "Sch. 7 para. 1(2)": paragraph 1 has a sub-paragraph 2
    for r in records:
        if (a := amending(r)) and a[1].startswith("schedule") and a[2]:
            cited[a[0], holder(a[1])].add((a[1].rsplit("/", 1)[1], a[2][0]))
    keys = {(act, holder(key)) for act, key in wanted}
    keys |= {(changed(r)[0], f"section/{changed(r)[1]}") for a in wanted for r in by_amending[a] if changed(r)}
    texts = sections(folder, keys)
    print(f"{len(records):,} records; {len(last):,} the last change of their provision; {len(wanted):,} amending "
          f"sections and Schedule paragraphs with one that can be undone; {len(texts):,} of {len(keys):,} sections "
          "and Schedules in Lex", flush=True)
    kept, why = [], Counter()
    for a in sorted(wanted):
        act_key = (a[0], holder(a[1]))
        if act_key not in texts:
            why["amending section not in Lex"] += 1
            continue
        title, text = texts[act_key]
        found = paragraphs(text, cited[act_key]).get(a[1].rsplit("/", 1)[1]) if a[1].startswith("schedule") else rows(text)
        if not found:
            why["Schedule paragraph not placed"] += 1
            continue
        us = units(found)
        opening = us[0][1][0] if us[0][1] else None  # "(1) The Pensions Act 2004 is amended as follows."
        for label, lines in us:
            mine = [r for r in by_amending[a] if TEXTUAL.search(r["type_of_effect"] or "")
                    and (label is None or (amending(r)[2][:1] or (None,))[0] == label)]
            if not mine:
                continue
            others = [r for r in by_amending[a] if r not in mine and changed(r) and TEXTUAL.search(r["type_of_effect"] or "")]
            sec = {changed(r) for r in mine}
            if any(r["id"] not in last or r["type_of_effect"] not in KINDS for r in mine) or len(sec) != 1 or None in sec:
                why["a change that can't be undone"] += 1
                continue
            (act, number), = sec
            if any(changed(o) == (act, number) and any(overlaps(target(o["changed_provision"]), target(r["changed_provision"]))
                                                        for r in mine) for o in others):
                why["another provision of the section changes the same words"] += 1
                continue
            if (act, f"section/{number}") not in texts or not path_of(number):
                why["amended section not in Lex"] += 1
                continue
            file = section_file(number, *texts[act, f"section/{number}"])
            if file is None:
                why["amended section's layout not read"] += 1
                continue
            lead = [opening] if label and opening and opening is not lines[0] and re.search(r"\bamended as follows", opening[2]) else []
            got = build((tidy(title), lead + lines), mine, {path_of(number): file})
            if isinstance(got, str):
                why[got] += 1
                continue
            why["kept"] += 1
            kept.append({"law": act, "act": a[0], "section": a[1] + (f"({label})" if label else ""), "silver": False,
                         "rebuilt": True, "round_trip": True, **got})
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8", newline="\n")
    for k, n in why.most_common():
        print(f"{n:>7,}  {k}")
    print(f"{out}: {len(kept):,} examples, {sum(len(json.loads(r['output'])) for r in kept):,} operations")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
