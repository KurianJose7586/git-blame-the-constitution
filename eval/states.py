"""The state test (notes/results.md, 2 Jan 2027): amending Acts of Karnataka and Maharashtra, each change checked
against the state's own full copies of the law before and after it.

    law(text)       a full copy's sections as law files, its footnotes, markers and appended Acts taken off
    changes(text)   an amending Act's sections as (number, heading, instructions)
"""
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "engine"), str(ROOT / "model"), str(ROOT / "eval")]
from ops import EditError, section_file  # noqa: E402

DASH = r"[-–—―]"
DID = (r"(?:Sub(?:s|st|sti|stit|stitu|stituted|situted|sttituted|stitued)|Ins(?:erted|eted|etred)?|Omit+ed|Omited|Added|Deleted|Re-?numbered"
       r"|Re-?lettered|Amended|Restored|Re-?inserted|Shall be deemed|Section|Sub-section|Clause|Proviso|Explanation|Chapter"
       r"|The words?|Came into force|Validat\w+|Repealed|Adapted|This Act|These words|Certain words|Item|Entry|Paragraph)")
NOTE = re.compile(rf"^\s*\d{{1,3}}\s?[.)]?\s*{DID}\b[^“”]*?\b(?:by|w\.?\s?e\.?\s?f|vide|Act|ct|Order|dated|force|Mah)\b.*$", re.I)
OPEN = r"(?:\d{1,3}\s?\[+\s?)*\[*"
START = re.compile(rf"^\s*({OPEN})(\d{{1,3}}\s?-?\s?[A-Z]{{0,3}})\s?\.\s*(.*)$", re.S)
ENDED = re.compile(r"^(?:\W|\d)*(?:THE\s+)?(?:(?:FIRST|SECOND|THIRD|[IVX]+)\s*-?\s*)?(?:SCHEDULE|ANNEXURE|APPENDIX)\b(?!\s+(?:to|of|shall|is|in)\b)"
                   r"|^\W*NOTIFICATION\b|^\W*KARNATAKA ACT\b.*\bOF\b|^\W*(?:Extract|Sections? .* of Act)\b", re.I)


def paragraphs(text):
    """The text's paragraphs: page numbers and running heads gone, a paragraph a page break cut rejoined."""
    out = []
    for page in text.split("\f"):
        ps = [" ".join(p.split()) for p in re.split(r"\n\s*\n", page)]
        ps = [p for p in ps if p and not re.fullmatch(r"\W*\d{1,4}\W*", p)
              and not re.fullmatch(r"(?:\d+ ?)?(?:\d{4}\s?: (?:KAR|Mah)\b.*|.{0,80}\[\s?\d{4} ?: ?(?:KAR|Mah)\b.*)", p, re.I)]
        if out and ps and not re.search(r"[.;:\]”\"—–-]$", out[-1]) and re.match(r"[a-z,(]", ps[0]) \
                and not re.match(r"\((?:\w{1,5})\)", ps[0]):
            out[-1] += " " + ps.pop(0)
        out += ps
    return out


def unmark(text):
    """Footnote markers and the brackets they open and close: "12[Provided ...]12"."""
    text = re.sub(r"\[?\s?(?:\*\s?){3,}\]?", " ", text)  # an omission's stars
    while (new := re.sub(r"(?<![\w(])\d{1,3}\s?\[", "[", text)) != text:
        text = new
    text = re.sub(r"\]\s?\d{1,3}(?!\d|\s?(?:per|days?|years?|acres?|%))", "]", text)
    return " ".join(re.sub(r"[\[\]]", "", text).split())


def order(label):
    m = re.match(r"(\d+)([A-Z]*)", label)
    return int(m[1]), len(m[2]), m[2]


CAND = re.compile(rf"(?:^|(?<=\s)|(?<=\]\d)|(?<=\]))({OPEN})(\d{{1,3}}(?:\s?-?\s?[A-Z]{{1,3}})?)\s?\.\s*(?=[\[(“\"‘'\dA-Zx*])", re.M)
GONE = re.compile(r"\W*(?:(?:x\s*){2,}|(?:\*\s*){2,}|Omitted|Repealed|\[?\s?(?:x x|X X))", re.I)
TITLED = re.compile(rf"(.{{3,260}}?)(?:[.:]\s?{DASH}|[—–―]|\(1\))")
AMENDS = re.compile(r"\W*(?:Amendments?|Insertion|Substitution|Omission|Deletion|Repeal) (?:of|to) |\W*" + DID + r"\s+(?:and \w+\s+)?(?:by|vide)\b"
                    r"|\W*(?:Inserted|Substituted|Omitted)\b", re.I)


def plain(text):
    return re.sub(r"[^a-z]", "", text.lower())


def sections(text):
    """[(label, [paragraph])] of a full copy's body, footnotes left out. A section starts where its number is followed
    by its title in the copy's own contents list, or, for one the list lacks, by a title and a dash; of all such
    places, the longest run of rising numbers is the body."""
    text = "\n".join(paragraphs(text))
    short = [m.start() for m in re.finditer(r"(?m)(?:^|(?<=\s))\W*(?:\d+\s?\[)?1\s?\.\s*(?:\([a-z1]\)\s*)?Short title", text, re.I)]
    if not short:
        return []
    body = next((i for i in short if len(re.sub(r"\s+", " ", text[i:i + 700]).split(" 2. ")[0]) > 160
                 and re.search(r"may be called", text[i:i + 400])), short[-1])
    titles = {}
    for m, n in zip(ms := list(CAND.finditer(text, 0, body)), ms[1:] + [None]):
        title = text[m.end():n.start() if n else m.end() + 200].split("\n")[0]
        if not AMENDS.match(title):
            titles.setdefault(re.sub(r"[\s-]", "", m[2]), set()).add(plain(title))
    found = []
    for m in CAND.finditer(text, body):
        label, rest = re.sub(r"[\s-]", "", m[2]), text[m.end():m.end() + 420]
        flat, at_line = plain(rest), m.start() == 0 or text[m.start() - 1] == "\n"
        known = any(len(t) > 5 and (flat.startswith(t[:14]) or SequenceMatcher(None, t[:40], flat[:len(t[:40])]).quick_ratio() > .8
                                     and SequenceMatcher(None, t[:40], flat[:len(t[:40])]).ratio() > .8) for t in titles.get(label, ()))
        if AMENDS.match(rest):
            continue
        if known:
            weight = 3
        elif GONE.match(rest) and at_line:
            weight = 1
        elif at_line and (h := TITLED.match(rest.split("\n")[0])) and len(h[1]) < 260:
            weight = 2 if label not in titles else 1.2
        else:
            continue
        found.append((m.start(), order(label), label, weight))
    best = []  # the heaviest rising run
    for i, (_, n, _, w) in enumerate(found):
        prior = max(((best[j][0], j) for j in range(i) if found[j][1] < n and n[0] - found[j][1][0] <= 40), default=(0, None))
        best.append((prior[0] + w, prior[1]))
    i, run = max(range(len(best)), key=lambda k: best[k][0], default=None), []
    while i is not None:
        run.append(found[i])
        i = best[i][1]
    run.reverse()
    out = []
    for k, (at, _, label, _) in enumerate(run):
        ps = text[at:run[k + 1][0] if k + 1 < len(run) else len(text)].split("\n")
        if k + 1 == len(run):
            ps = ps[:next((i for i, p in enumerate(ps) if i and ENDED.match(p)), len(ps))]
        cut = next((i for i, p in enumerate(ps) if i and re.match(r"\W*(?:\d+\s?\[)?(?:CHAPTER|PART)\W+[IVXL\d]+", p)), len(ps))
        kept = []
        for n, p in enumerate(ps[:cut]):
            if n and NOTE.match(p):
                continue
            p = re.split(rf"(?<=\S)\s+(?=\d{{1,3}}\s?[.)]\s*{DID}\s+(?:and \w+ )?(?:by|vide)\b)", p, flags=re.I)[0]
            p = re.split(r"\s(?=(?:CHAPTER|PART)\W+[IVXL]+\b)", p)[0]
            if p.strip():
                kept.append(p)
        while len(kept) > 1 and not re.search(r"[a-z]{3}", re.sub(r"x x", "", kept[-1])):  # a heading of the next group
            kept.pop()
        out.append((label, kept, titles.get(label, ())))
    return out


LINE = re.compile(r"(?<=[:;.—–-])\s+(?=\((?:\d+[A-Z]*|[a-z]{1,4}|[A-Z]|[ivx]{1,5})\)\s)"
                  r"|(?<=; and)\s+(?=\()|(?<=; or)\s+(?=\()|(?<=[:;.—])\s*(?=(?:Provided|Explanation)\b)")


def headed(text, titles):
    """Where a title from the contents list ends in text, for a heading no dash follows; or None."""
    flat = plain(text)
    for t in sorted(titles, key=len, reverse=True):
        if len(t) > 5 and flat.startswith(t):
            n = 0
            for i, c in enumerate(text):
                n += c.lower() in "abcdefghijklmnopqrstuvwxyz"
                if n == len(t):
                    return i + 1
    return None


LEFT = re.compile(r"\s?\b\d{0,2}\s?[.)]?\s?(?:(?:shall be and shall always be deemed to have been|deemed to have been)\s)?(?:Inserted|Substituted|Omitted|Renumbered)\s(?:and \w+ )?by\sAct\s(?:No\.?\s?)?\d+\sof\s\d{4}(?:,?\s?w\.?e\.?f\.?\s?[\d.\s/-]*\d{4}\.?)?", re.I)
CROSSES = re.compile(r"(?<![A-Za-z])[xX*](?:\s?[xX*]){2,}(?![A-Za-z])")


def tidy(md):
    """A section's file without what the copy adds to the law: notes left in a line, and the crosses that stand for
    omitted words, with the label of a provision that is nothing but crosses."""
    lines = []
    for line in md.split("\n"):
        new = re.sub(r"(?<=[a-z”,;])\d{1,2}(?=\s|[a-z])", "", CROSSES.sub("", LEFT.sub("", line)))
        if new != line and CROSSES.search(line) and not re.search(r"[A-Za-z]{2}", re.sub(r"\(\w+\)", "", new)):
            continue
        lines.append(re.sub(r"(?<=\S) {2,}", " ", new).rstrip())
    return "\n".join(lines)


def same(a, b):
    """Whether two texts are the same law: letters and figures only, since copies differ in spaces and points."""
    a, b = (re.sub(r"[^a-z0-9]", "", t.lower()) for t in (a, b))
    return a == b


def block(label, ps, titles=()):
    """A section's text as section_file() reads it: "95. Heading.—(1) ...", a provision a line."""
    text = [unmark(p) for p in ps]
    text[0] = re.sub(r"^\W*\d+\s?-?\s?[A-Z]{0,3}\s?\.\s*", "", text[0])
    m = re.match(rf"(.{{3,400}}?)\s?[.:]?\s?(?:{DASH}+\s?(?=\(1\)|[\[(“\"A-Z]|$)|(?<=\.)\s?(?=\(1\)))", text[0])
    if (at := headed(text[0], titles)) and (not m or m.end() > at + 8):
        text[0] = f"{label}. {text[0][:at].strip()}.—" + re.sub(rf"^[\s.:]*(?:{DASH}\s?)*", "", text[0][at:])
    elif m:
        text[0] = f"{label}. {m[1].strip(' .:')}.—{text[0][m.end():]}"
    else:
        text[0] = f"{label}. {text[0]}"
    lines = []
    for p in text:
        for part in LINE.split(p):
            if not part.strip():
                continue
            new = re.match(r"\((?:\w{1,5})\)\s?|Provided|Explanation|\d+[A-Z]*\.", part) or not lines
            if new or re.search(r"[.;:—]$", lines[-1]):
                lines.append(re.sub(r"^(\(\w{1,5}\))(?=\S)", r"\1 ", part.strip()))
            else:
                lines[-1] += " " + part.strip()
    return "\n".join(lines)


def law(text, bad=None):
    """{path: text} of a full copy; `bad`, a list, gets the sections section_file() refuses."""
    out = {}
    for label, ps, titles in sections(text):
        if GONE.match(re.sub(r"^\W*(?:\d+\s?\[)?\d+[A-Z]*\s?\.", "", ps[0])):
            continue  # omitted: no file
        try:
            path, md = section_file(block(label, ps, titles), "x.md")
            out[path] = tidy(md)
        except EditError as e:
            if bad is not None:
                bad.append((label, str(e)[:160]))
    return out


INSTRUCTS = re.compile(r"shall (?:\w+ ){0,6}?(?:be|stand)\b (?:\w+ ){0,6}?(?:substituted|inserted|omitted|added|deleted|re-?numbered|re-?lettered)", re.I)
KA_HEAD = re.compile(rf"(?:^|(?<=[\s:]))(\d{{1,3}})\s?\.\s*((?:Amendments?|Insertions?|Substitutions?|Omissions?|Deletions?|Replacement|Additions?|Repeal"
                     rf"|Re-?numbering|Short|Title|Validat\w+|Saving|Power|Transitional|Special)\b.{{0,260}}?)\s?(?:[.:]\s?{DASH}+|{DASH}{{1,2}}(?=\s?(?:In|After|For|\(1\)))|[—–―])", re.S)


def ka_changes(text):
    """A Karnataka amending Act's sections: [(number, heading, text)], the text in lines as baseline() reads them."""
    text = "\n".join(paragraphs(text))
    start = re.search(r"Be it enacted", text, re.I)
    text = text[start.end() if start else 0:]
    end = re.search(r"By Order and in the name of|The above translation|\nKARNATAKA ACT NO|STATEMENT OF OBJECTS", text, re.I)
    text = text[:end.start() if end else len(text)]
    heads, last = [], 0
    for m in KA_HEAD.finditer(text):
        before = text[:m.start()]
        if int(m[1]) == last + 1 and before.count("“") <= before.count("”") + 1:
            heads.append(m)
            last += 1
    out = []
    for m, n in zip(heads, heads[1:] + [None]):
        body = " ".join(text[m.end():n.start() if n else len(text)].split())
        body = LINE.sub("\n", body)
        body = re.sub(r"(?<=namely)\s?[:;]?\s?[-–—]+\s*(?=[“\"'‘(])", ":—\n", body)
        body = re.sub(r"(?<=[.;:—”\"'’])\s+(?=\d+-?[A-Z]+\.\s*[A-Z(])", "\n", body)
        out.append((m[1], " ".join(m[2].split()), body.strip()))
    return out


CLAUSE = re.compile(r"\n(?=\((?:\d+|[a-z]|[ivx]+)\)\s(?:In|After|Before|For|Section|The)\b[^“”\n]{0,40}?\bsections?\s\d)", re.I)


def split(heading, text):
    """A provision that changes several sections clause by clause ("(1) in section 5,- ...; (2) after section 6, ..."),
    as one provision a clause, each under the words that introduce them all; else itself."""
    parts = CLAUSE.split(text)
    if len(parts) < 3 and not (len(parts) == 2 and not re.search(r"\bsections?\s\d", parts[0])):
        return [(heading, text)]
    intro, clauses, kind = parts[0], [], None
    for p in parts[1:]:
        label = re.match(r"\((\w+)\)", p)[1]
        k = "num" if label.isdigit() else "word"
        kind = kind or k
        if k == kind and not re.search(r"\bsections?\s\d+[^“”]*[-–—,]\s*$", intro):
            clauses.append(p)
        elif clauses:
            clauses[-1] += "\n" + p
    return [(heading, f"{intro}\n{c}") for c in clauses] or [(heading, text)]


def about(text, law_words, current):
    """Whether a provision changes the law named law_words ("Land Revenue"), given whether the one before did."""
    said = re.sub(r"“.*?”|\"[^\"]*\"", " ", text[:700], flags=re.S)
    acts = re.findall(r"\b(?:In|of|to)\s+the\s+((?:[A-Z][\w’'-]*,?\s+|and\s+|of\s+|in\s+|\([^)]{3,80}\)\s*){1,14}?)Act\b", said)
    acts = [a for a in acts if "rincipal" not in a and "said" not in a.lower()]
    return plain(law_words) in plain(acts[0]) if acts else current
