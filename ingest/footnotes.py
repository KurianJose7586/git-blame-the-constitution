"""Footnotes of consolidated texts: what changed, by which instrument, from when (KICKOFF.md T15).

    parse("Subs. by the Constitution (Forty-second Amendment) Act, 1976, s.2, for “SOVEREIGN DEMOCRATIC "
          "REPUBLIC” (w.e.f. 3-1-1977).")
    == {"kind": "substituted", "instrument": "The Constitution (Forty-second Amendment) Act, 1976", "section": "2",
        "old": "SOVEREIGN DEMOCRATIC REPUBLIC", "wef": "1977-01-03", "pending": False, ...}

A footnote that names no change near its start ("See the Adaptation of Laws Order, 1950", a judgment, a remark)
gets kind None: it is a note, not an amendment. `parse_all` resolves "ibid." to the instrument before it.
"""
import re
from datetime import date

KINDS = {"subs": "substituted", "ins": "inserted", "rep": "repealed", "am": "amended"}
KIND = re.compile(r"\b(subs|substituted|ins|inserted|added|omitted|rep|repealed|re-?numbered|re-?lettered|am|amended)\b",
                  re.I)
QUOTED = re.compile(r"[“\"][^”\"]*[”\"]")
CONSTITUTION = re.compile(r"^(?:the\s+)?(Constitution\s*\(\s*[^)]*\)\s*Act\s*,?\s*\d{4})", re.I)
ORDER = re.compile(r"^(?:the\s+)?C\.\s*O\.\s*(\d+)")
# "Ins. by 10 of 2009" (WIPO's IT Act), "by Act of 54 of 1994" (India Code's Motor Vehicles Act)
NUMBERED = re.compile(r"^(?:Act,?\s+(?:of\s+)?)?(?:No\.\s*)?(\d+)\s+of\s+(\d{4})", re.I)
NOTIFICATION = re.compile(r"^(?:the\s+)?(?:notification|notifn\.)(?:\s+No\.)?\s*(G\.\s*S\.\s*R\.\s*[\w()]+|S\.\s*O\.\s*[\w()]+)?",
                          re.I)
GAZETTED = re.compile(r"^(?:the\s+)?(S\.\s*O\.|G\.\s*S\.\s*R\.)\s*(\d+(?:\s*\(E\))?)", re.I)  # "Ins. by S.O. 726, dated ..."
# "Subs. by the A.O. 1950": the Orders that fitted older Acts to 1937, to Independence, to the Constitution and to the
# States' reorganisation, with the day each took effect
ADAPTED = re.compile(r"^(?:the\s+)?(?:Act\s+)?A\.\s*O\.?\s*,?\s*(?:\(No\.\s*\d\)\s*,?\s*)?(1937|1948|1950|1956)")
ADAPTATIONS = {"1937": ("The Government of India (Adaptation of Indian Laws) Order, 1937", date(1937, 4, 1)),
               "1948": ("The Indian Independence (Adaptation of Central Acts and Ordinances) Order, 1948", date(1947, 8, 15)),
               "1950": ("The Adaptation of Laws Order, 1950", date(1950, 1, 26)),
               "1956": ("The Adaptation of Laws (No. 2) Order, 1956", date(1956, 11, 1))}
ORDERS = {name for name, _ in ADAPTATIONS.values()}
NAMED = re.compile(r"^(?:the\s+)?([A-Z][^()]*?(?:\([^)]*\)[^()]*?)?\b(?:Act|Order|Ordinance|Regulations?|Rules)\b,?\s*\d{4})")
SECTION = re.compile(r"\b(?:ss?|sec)\.\s*(\d+[A-Z]?(?: ?\(\w+\))*)")  # "s. 3(a)", "sec. 2 (ii)" (IBBI, UIDAI)
WEF = re.compile(r"(?:w\.\s?(?:r\.\s?)?e\.\s?f\.?|with effect from)\s*(\d{1,2})[-.](\d{1,2})[-.](\d{4})", re.I)  # "w.e.f 10-8-1975"
NAMING = r"\bfor\s+(?:the\s+(?:(?:words?|figures?|brackets?|letters?|expression|and)[\s,]+)+)?"
OLD = re.compile(NAMING + r"(?:[“\"]\s*(.+?)\s*[”\"]|‘\s*([^‘’]+?)\s*’)")
# "Clause (d) before substitution stood as under: “(d) has been convicted ...”": the whole provision, to the note's end
STOOD = re.compile(r"\b(?:before|prior to)\s+(?:the\s+)?(?:substitution|omission)\b[^“\"‘]{0,60}[“\"‘]\s*(.+?)\s*[”\"’]\.?\s*[”\"]?\.?$", re.I)
PARTS = re.compile(r"(?:^|[—:;.]\s*(?:and\s+|or\s+)?)\(\w+\)\s")
PENDING = re.compile(r"not notif|to be notified|shall stand", re.I)
# "Ins. by the 38th Amendment ... and omitted by the 44th ...", "... and subsequently cl. (4) renumbered as ...":
# two changes in one note
CHANGE = r"(?:subs|ins|omitted|re-?numbered|re-?lettered|added)\b"
COMPOUND = re.compile(rf"\band\s+(?:further|subsequently|then)\s+(?=(?:\S+\s+){{0,2}}?{CHANGE})"
                      rf"|(?:\band\s+|This amendment was\s+|subsequently\s+)(?={CHANGE})", re.I)


def instrument_of(tail):
    if m := CONSTITUTION.match(tail):
        name = "The C" + re.sub(r"\(\s+", "(", " ".join(m[1].split()))[1:]
        name = re.sub(r"\((.*?) Amendment\)", lambda o: "(" + " ".join(  # "One-hundred and fourth"
            w if w == "and" else w[0].upper() + w[1:] for w in o[1].replace("-hundred", " Hundred").split()) + " Amendment)",
                      name)
    elif m := ORDER.match(tail):
        name = f"C.O. {m[1]}"
    elif m := NUMBERED.match(tail):
        name = f"Act {m[1]} of {m[2]}"
    elif m := NOTIFICATION.match(tail):
        name = "Notification" + (f" {' '.join(m[1].split())}" if m[1] else "")
    elif m := GAZETTED.match(tail):
        name = "Notification " + re.sub(r"\s+", "", m[1]) + " " + m[2]
    elif m := ADAPTED.match(tail):
        name = ADAPTATIONS[m[1]][0]
    elif m := NAMED.match(tail):
        name = ("" if m[1].startswith("The ") else "The ") + " ".join(m[1].split())
    else:
        return None
    name = re.sub(r",(?= to\b)", "", name)  # "the Sixth Schedule, to the Constitution (Amendment) Act" is printed both ways
    return re.sub(r"\s*,\s*(\d{4})$", r", \1", name)  # "Act,1977", "Act , 2003"


def parse(text):
    text = " ".join(text.replace(chr(0xF02A), " ").split())  # the PDF's asterisk glyph
    text = re.sub(r"(?<!\S)((?:\w ){2,}\w)(?!\S)", lambda m: m[1].replace(" ", ""), text)  # "i n s ." -> "ins ."
    first = COMPOUND.split(text, 1)[0]  # of a compound note, the first change: its own date, words and section
    unquoted = QUOTED.sub("“”", first)
    kind = KIND.search(unquoted[:80])
    rest = unquoted[kind.end():] if kind else ""
    # The instrument follows "by", but not every "by": "subs. by articles 230 and 231 by the Constitution (...)".
    tails = [rest[m.end():] for m in re.finditer(r"\bby\s+", rest)] or [rest.lstrip(" .,")]
    # "by s. 3, ibid., for s. 18 which was ins. by the A.O. 1950" is ibid.'s change, not the Order's
    tail, instrument = next(((t, i) for t in tails if (i := instrument_of(t)) or re.search(r"^[^“”]{0,30}\bibid\b", t)),
                            (tails[0], None))
    section, wef, stood = SECTION.search(tail), WEF.search(first), STOOD.search(first)
    try:
        wef = wef and date(int(wef[3]), int(wef[2]), int(wef[1])).isoformat()
    except ValueError:  # "31-11-1956": no such day
        wef = None
    old = (OLD.search(first)  # what a change replaced: "for “X”", "The words “X” omitted", "Cl. (a) re-lettered"
           or re.search(r"[“\"]([^”\"]+)[”\"]\s+(?:\S+\s+){0,2}?(?:omitted\b|rep\.)", first)
           or re.search(r"(\(\w+\))\s+(?:shall stand\s+)?re-?(?:lettered|numbered)\b", first)
           # one provision on one line; of several, the undoing would run their lines together
           or (stood if stood and len(PARTS.findall(stood[1])) < 2 else None))
    k = kind[1].lower().replace("-", "") if kind else None
    if k in ("rep", "repealed") and re.match(r"The (?:words?|brackets?|letters?|figures?)\b", first):
        k = "omitted"  # "The words “or in Burma” rep. by the A.O. 1937": words gone, not the whole provision
    return {
        "kind": KINDS.get(k, k),
        "instrument": instrument,
        "ibid": bool(kind) and not instrument and bool(re.search(r"\bibid\b", tail[:40])),
        "section": section[1].replace(" ", "") if section else None,
        "old": next(filter(None, old.groups()), None) if old else None,
        "wef": wef,
        "retrospective": "retrospective" in first,
        "pending": bool(PENDING.search(first)),
        "text": text,
    }


def parse_all(texts):
    """parse() each footnote in document order, resolving "ibid." to the instrument before it. After a compound
    note ("Ins. by the 88th ... and further subs. by the 101st ..."), that is its later instrument, unless the
    ibid. note is compound too: "Subs. by s. 50, ibid., ... and further subs. by s. 38, ibid." follows its pattern.
    One dated unlike the note before means a recent note with its date: "Ins. by Act 1 of 2018, s. 77 (w.e.f.
    9-2-2018)", then Act 29 of 2020's note, then "... by s. 77, ibid. (w.e.f. 9-2-2018)" (the Companies Act's s. 379)."""
    out, first, last, act = [], None, None, None  # act: the last instrument with sections, as an Adaptation Order has none
    for text in texts:
        r = parse(text)
        if r["ibid"]:
            r["instrument"] = first if COMPOUND.search(r["text"]) else last
            if r["section"] and r["instrument"] in ORDERS:  # "by the A.O. 1950", then "by s. 3, ibid."
                r["instrument"] = act or r["instrument"]
            if r["wef"] and out and out[-1]["wef"] != r["wef"]:
                r["instrument"] = next((o["instrument"] for o in reversed(out[-8:])
                                        if o["wef"] == r["wef"] and o["instrument"]), r["instrument"])
        named = [i for t in re.split(r"\bby\s+", QUOTED.sub("“”", r["text"]))[1:] if (i := instrument_of(t))]
        first = r["instrument"] or first
        last = named[-1] if named else first
        act = next((i for i in [*reversed(named), r["instrument"]] if i and i not in ORDERS), act)
        out.append(r)
    return out
