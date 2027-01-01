"""A law's history, rebuilt backwards from its consolidated text's footnotes. Silver data: local only.

    uv run engine/rebuild.py out/coi.txt out/constitution-silver.yaml
    uv run publish/build_repo.py out/constitution-silver.yaml out/constitution-silver

Each footnote that records a change is undone, newest first, on the text engine/constitution.py parsed: an
insertion comes out, and a substitution or an omission puts back the words its footnote quotes. Where the footnote
doesn't quote the earlier text ("Subs. ..., for cl. (2)"), a bracketed placeholder stands in for it, so blame is
still right where the old words aren't known. Omitted articles, clauses and Parts come back the same way. The
output is a history file in contract 1, one commit per section of each instrument.

Silver, not gold: the footnotes' quotes are sometimes wrong ("Unity of the Nation"), commits are placed at
in-force dates because the footnotes give no enactment dates, and a placeholder isn't law.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path, PurePosixPath

import yaml

import constitution as C
from footnotes import ADAPTATIONS, COMPOUND, parse as read_note

ROOT = Path(__file__).resolve().parents[1]
CHANGES = {"inserted", "added", "substituted", "omitted", "relettered", "renumbered", "amended"}
# not changes to this text: one not in force ("shall stand substituted"), or one that applies only in some States
# ("Paragraph 4 has been amended in its application to the State of Assam")
ELSEWHERE = re.compile(r"shall stand|amended (?:in|to) its application")
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
ISSUED = re.compile(r"\bdated\s+(?:the\s+|by\s+)?(\d{1,2})(?:-|(?:st|nd|rd|th)?\s+)(\d{1,2}|(?:" + "|".join(MONTHS) + r")[a-z]*)(?:-|,?\s+)(\d{4})", re.I)
LEAD = re.compile(r"^(?:\d+[A-Z]*\.\s|\(\w+\)\s)")  # a number or label a placeholder keeps: "239. ", "(2) "
RELABEL = re.compile("(?:[\x02\x04\x05][^\x03]*\x03|\\s)*(\\(\\w+\\)|\\d+[A-Z]*\\.|\\[before [^\\]]*\\])")  # "(4)", "9."
OMITTED_ARTICLE = re.compile(r"^\W*\[?(\d+)([A-Z]*)\.\s*\[?(.*?)\.?\]?\.?\s*—\s*(.*)$", re.S)


def placeholder(note):
    """Stands in for words no footnote quotes. One that replaced an Explanation or a proviso says so, so an
    amendment's "for the Explanation" still finds it."""
    section = f", s. {note['section']}" if note.get("section") else ""
    kind = re.search(r"\bfor the (Explanation|proviso)\b", note["text"])
    lead = {"Explanation": "Explanation.—", "proviso": "Provided that "}[kind[1]] if kind else ""
    return f"{lead}[before {note['instrument']}{section}: not quoted in the footnote]"


class Text:
    """The law as lines with stable IDs, each with its source (markers as tokens), so changes can be undone."""

    def __init__(self, files, trail):
        self.order = {path: [(path, n) for n in range(1, text.count("\n") + 1)] for path, text in files.items()}
        self.shown = {(path, n): line for path, text in files.items() for n, line in enumerate(text.split("\n")[:-1], 1)}
        self.src = {(path, n): source for path, n, source in trail if path}
        self.pos = {(path, n): i for i, (path, n, _) in enumerate(trail) if path}  # where each line is in the trail
        self.added = 0

    def files(self):
        out = {}
        for path, uids in self.order.items():
            lines = [self.shown[uid] for uid in uids]
            while lines and not lines[-1]:
                lines.pop()
            if any(lines):
                out[path] = "\n".join(lines) + "\n"
        return out

    def alive(self, uid):
        return uid in self.shown and any(uid in uids for uids in self.order.values())

    def set(self, uid, source):
        """A new source for a line, shown in the line's old format ("  - ", "# ", "*Provided that*")."""
        old = self.shown[uid]
        prefix = re.match(r"^(?:# |\s*- )?", old)[0]
        body = C.words(source)
        if old[len(prefix):].startswith("*"):
            body = re.sub(r"^(Provided(?: further| also)? that|Explanation)", r"*\1*", body)
        self.src[uid], self.shown[uid] = source, prefix + body

    def add(self, path, after, prefix, source):
        """A new line after the line `after` (at the end if it isn't in the file)."""
        self.added += 1
        uid = ("+", self.added)
        uids = self.order.setdefault(path, [])
        uids.insert(uids.index(after) + 1 if after in uids else len(uids), uid)
        self.shown[uid] = prefix
        self.set(uid, source)
        return uid

    def drop(self, uid):
        for uids in self.order.values():
            if uid in uids:
                uids.remove(uid)


def brackets(text, fid, lines):
    """Each of fid's bracket pairs on these lines: (first line, opening token, last line, closing token or None).
    One note can mark two brackets ("7[Puducherry]" twice on a page), so each pair is undone on its own."""
    pairs, open_at = [], None
    for uid in lines:
        for m in C.TOKEN.finditer(text.src[uid]):
            if m[2] == fid and m[1] == C.OPEN:
                open_at = (uid, m)
            elif m[2] == fid and m[1] == C.CLOSE and open_at:
                pairs.append((*open_at, uid, m))
                open_at = None
    if open_at:  # it closes on a line with no file
        pairs.append((*open_at, lines[-1], None))
    return pairs


def between(lines, first, last):
    return lines[lines.index(first) + 1:lines.index(last) + 1] if first != last else []


def undo(text, fid, note, covers, aside):
    """Undo one footnote's change in place; returns what happened, for the report."""
    kind, old = note["kind"], note.get("old")
    lines = [tuple(c) for c in covers if len(c) == 2 and text.alive(tuple(c))]
    labels = [c[0] for c in covers if len(c) == 1]
    if kind in ("inserted", "added"):
        for label in labels:  # inserted, then omitted later: the rebuilt unit goes again
            for path in aside.pop(label, []):
                text.order.pop(path, None)
        lines += [uid for uid in aside.pop(("lines", fid), []) if text.alive(uid)]
        return remove(text, fid, lines) if lines else "removed" if labels else "lost"
    points = [(uid, m) for uid in lines for m in C.TOKEN.finditer(text.src[uid]) if m[2] == fid and m[1] == C.POINT]
    pairs = brackets(text, fid, lines)
    if kind == "omitted" and points:  # "the Governor 2*** of a State": the words go back where the stars are
        for uid, m in reversed(points):
            source = text.src[uid]
            rest = re.sub(r"^\s*(?:\*\s*)+", " ", source[m.end():])
            text.set(uid, f"{source[:m.start()]} {C.OPEN}{fid}{C.END}{old or placeholder(note)}{C.CLOSE}{fid}{C.END}{rest}")
    elif pairs:
        for first, start, last, end in reversed(pairs):
            if not text.alive(first) or not text.alive(last):
                continue
            label = RELABEL.match(text.src[first], start.end())
            if kind in ("renumbered", "relettered") and label:  # only the label changed: "2[(4) The power ...]"
                source = text.src[first]
                text.set(first, source[:label.start(1)] + (old or placeholder(note)) + source[label.end(1):])
                continue
            stop = end.start() if end else len(text.src[last])
            inside = C.flat(text.src[first][start.end():stop if first == last else None])
            keep = "" if old or not LEAD.match(inside) else LEAD.match(inside)[0]
            tail = text.src[last][stop:]  # the closing token stays, for the other half of a compound note
            text.set(first, text.src[first][:start.end()] + keep + (old or placeholder(note)) + tail)
            label = C.LABEL.match(old or "")  # clause (2) back where an Explanation to (1) replaced it: art. 102
            item = re.match(r"^\s*- ", text.shown[first])
            if label and item and not C.LABEL.match(inside) and text.shown[first][item.end():].startswith(label[0]):
                uids = text.order[next(p for p, us in text.order.items() if first in us)]
                text.shown[first] = beside([text.shown[uid] for uid in uids[:uids.index(first)]], label[1]
                                           ) + text.shown[first][item.end():]
            restored = [uid for uid, n in text.pos.items() if uid[0] == "+" and text.pos[first] < n < text.pos[last]]
            for uid in between(lines, first, last) + restored:  # and clauses put back inside it: art. 240's "(f)"
                text.drop(uid)
    elif kind == "omitted" and labels:
        return restore(text, fid, note, labels, aside)
    else:
        return "lost"  # a superscript reference, or a line a later change already rewrote
    return "restored" if old else "placeholder"


def remove(text, fid, lines):
    """Undo an insertion: a file whose heading is inside the brackets goes; so do lines wholly inside them."""
    for path in dict.fromkeys(uid[0] for uid in lines):
        if (path, 1) in lines:
            text.order.pop(path, None)
    inside = {uid for first, _, last, _ in brackets(text, fid, lines) for uid in between(lines, first, last)[:-1]}
    for uid in lines:
        if not text.alive(uid):
            continue
        if uid in inside:
            text.drop(uid)
            continue
        source, kept, at = text.src[uid], "", 0
        marks = [m[1] for m in C.TOKEN.finditer(source) if m[2] == fid and m[1] != C.POINT]
        depth = 0 if marks and marks[0] == C.OPEN else 1  # a line that starts inside a bracket opened above
        for m in C.TOKEN.finditer(source):
            if m[2] != fid or m[1] == C.POINT:
                continue
            if m[1] == C.OPEN:
                kept += source[at:m.start()] if depth == 0 else ""
                depth += 1
            elif depth:
                depth -= 1
            at = m.end()
        kept += source[at:] if depth == 0 else ""
        if C.flat(kept).strip(" .,;:"):
            text.set(uid, kept)
        else:
            text.drop(uid)
    return "removed"


def beside(shown, label):
    """The indent of a clause put back after these lines: that of the nearest one its label can come after, "(5)" after
    "(4)", not after the "(b)" of (4) that ends the list; else the last line's."""
    items = [(m[1], C.LABEL.match(m[2])) for line in shown if (m := re.match(r"^(\s*- )(.*)$", line))]
    return next((p for p, m in reversed(items) if m and C.later(label, m[1])), items[-1][0] if items else "- ")


def restore(text, fid, note, labels, aside):
    """Undo the omission of something with no file: a clause ("(f)* * * * *") or a Part."""
    done = "lost"
    for label in dict.fromkeys(labels):  # a note on two clauses of an article covers the article twice
        for source, path, n in aside.get(("unit", label), []):
            if fid not in {f for _, f in C.TOKEN.findall(source)}:
                continue
            words = note.get("old") or placeholder(note)
            if label.startswith("PART"):  # "PART VII" / "[The States in Part B of the First Schedule]."
                title = re.sub(r"^\W*PART\s+\w+\s*", "", C.flat(source)).strip("[]. ")
                folder = f"part-{label.split()[1].lower()}"
                text.add(f"{folder}/README.md", None, "# ", label)
                text.add(f"{folder}/README.md", None, "", "")
                text.add(f"{folder}/README.md", None, "", title or words)
                aside.setdefault(label, []).append(f"{folder}/README.md")
            elif m := C.LABEL.match(C.flat(source)):  # back before the first line that followed it in the document
                uids = text.order.get(path, [])
                k = next((i for i, uid in enumerate(uids) if text.pos.get(uid, -1) > n), len(uids))
                prefix = beside([text.shown[uid] for uid in uids[:k]], m[1])
                uid = text.add(path, uids[k - 1] if k else None, prefix,
                               f"{C.OPEN}{fid}{C.END}{m[0]} {words}{C.CLOSE}{fid}{C.END}")
                text.pos[uid] = n
                aside.setdefault(("lines", fid), []).append(uid)
            done = "restored" if note.get("old") else "placeholder"
    return done


def unit_file(label, source, path, kind):
    """An omitted article or section, rebuilt as a file next to the one before it: (path, heading source, its note)."""
    m = OMITTED_ARTICLE.match(C.flat(source))
    if not m or not path:
        return None
    number, letters, heading, body = m.groups()
    return (str(PurePosixPath(path).parent / f"{kind}-{int(number):03d}{letters.lower()}.md"),
            f"{number}{letters}. {heading.strip('[] ')}.", body)


# --- The history ------------------------------------------------------------------------------------------

def events(provenance, trail):
    """Every change to undo: (id, note, covers, document position, nesting depth), and each footnote's enclosing
    footnotes: a change inside another's brackets was made after it, whatever the dates say. Not when both brackets
    open at the same place ("3[4[15.]": which came first can't be told), or the outer one only renumbered."""
    depth, position, stack, parents = {}, {}, [], {}
    for n, (_, _, source) in enumerate(trail):
        together, at = set(), None  # brackets opened right before this marker, with nothing between
        for m in C.TOKEN.finditer(source):
            kind, fid = m[1], m[2]
            together = together if m.start() == at else set()
            position.setdefault(fid, n)
            if kind != C.CLOSE:
                parents.setdefault(fid, set()).update(f for f in stack if f != fid and f not in together
                                                       and provenance.get(f, {}).get("kind") not in ("renumbered", "relettered"))
            if kind == C.OPEN:
                depth[fid] = len(stack)
                stack.append(fid)
                together.add(fid)
            elif kind == C.CLOSE and fid in stack:
                stack.remove(fid)
            at = m.end()
    out, last_second = [], None
    for fid, note in provenance.items():
        if note["kind"] in CHANGES and note["instrument"] and not ELSEWHERE.search(note["text"]):
            out.append((fid, note, note["covers"], position.get(fid, 0), depth.get(fid, 0)))
            then = COMPOUND.split(note["text"], 1)
            second = read_note(then[1]) if len(then) > 1 else None
            if second and second["ibid"]:  # "and further subs. by s. 43, ibid.": the later instrument on this page
                second["instrument"] = last_second or note["instrument"]
            if second and second["kind"] in CHANGES and second["instrument"]:
                last_second = second["instrument"]
                out.append((f"{fid}/2", second, note["covers"], position.get(fid, 0), depth.get(fid, 0)))
    for n, (path, label, source) in enumerate(trail):  # omitted articles say so in their own text
        if path is None and label.startswith("art.") and OMITTED_ARTICLE.match(C.flat(source)):
            note = read_note(OMITTED_ARTICLE.match(C.flat(source))[4])
            if note["kind"] and note["instrument"]:
                out.append((f"text:{label}", note, [[label]], n, -1))
    return out, parents


def when(group, notes):
    """Where a group of changes goes in time: its in-force date, else its instrument's earliest, else the date it
    was issued ("Subs. by Notification No. S.O. 475(E) dated 1-7-1989"), else its year."""
    dated = [n["wef"] for n in notes if n["wef"]]
    if dated:
        return date.fromisoformat(min(dated))
    issued = [m for n in notes if (m := ISSUED.search(n["text"]))]
    if issued:
        return min(date(int(m[3]), int(m[2]) if m[2].isdigit() else MONTHS.index(m[2][:3].lower()) + 1, int(m[1])) for m in issued)
    for name, day in ADAPTATIONS.values():
        if group[0] == name:
            return day
    year = re.search(r"\b(1[89]\d\d|20\d\d)\b", group[0])
    return date(int(year[1]) if year else 1950, 1, 1)


def after_enclosing(order, groups, parents):
    """`order` (sorted by date) rearranged so a group comes after every group whose brackets enclose its changes.
    The 70th Amendment changed art. 239AA from 21 Dec 1991; the 69th, which inserted it, came in on 1 Feb 1992."""
    group_of = {e[0]: g for g, es in groups.items() for e in es}
    needs = {g: {group_of[p] for e in es for p in parents.get(e[0], ()) if p in group_of} - {g} for g, es in groups.items()}
    done, out, waiting = set(), [], list(order)
    while waiting:
        ready = next((w for w in waiting if needs[w[1]] <= done), waiting[0])  # a cycle: fall back to the date
        waiting.remove(ready)
        out.append(ready)
        done.add(ready[1])
    return out


def rebuild(files, provenance, trail, official, act="The Constitution of India", enacted=date(1949, 11, 26),
            in_force=date(1950, 1, 26)):
    """(amendments, report): the history of `act`, whose first entry is its text as enacted, rebuilt."""
    text = Text(files, trail)
    aside = {}  # ("unit", label) -> [(source, path of the line before, its place in the trail)]; label -> rebuilt paths
    last_path = None
    for n, (path, number, source) in enumerate(trail):
        if path:
            last_path = path
        else:
            aside.setdefault(("unit", number), []).append((source, last_path, n))
    kind = "section" if any(re.search(r"(?:^|/)section-", p) for p in files) else "article"

    groups, (changes, parents) = {}, events(provenance, trail)
    first = {}  # one section can start on several days: a group for each, its undated notes with the earliest
    for _, note, *_ in changes:
        if note["wef"]:
            key = note["instrument"], note["section"]
            first[key] = min(first.get(key, note["wef"]), note["wef"])
    for event in changes:
        key = event[1]["instrument"], event[1]["section"]
        groups.setdefault((*key, event[1]["wef"] or first.get(key)), []).append(event)
    placed = {}
    for instrument in {g[0] for g in groups}:
        all_notes = [e[1] for g, es in groups.items() if g[0] == instrument for e in es]
        placed[instrument] = when((instrument,), all_notes)
    order = []
    for group, es in groups.items():
        notes = [e[1] for e in es]
        own = any(n["wef"] for n in notes)
        day = max(when(group, notes) if own else placed[group[0]], enacted)  # an undated note can't come before the law
        section = group[1] or ""
        year = re.search(r"\b(1[89]\d\d|20\d\d)\b", group[0])  # same day: the later Act, each Act's sections together,
        deepest = max(e[4] for e in es)                              # then the inner change
        order.append(((day, int(year[1]) if year else 0, group[0], deepest, int(re.match(r"\d*", section)[0] or 0),
                       section), group, not own))
    order = after_enclosing(sorted(order), groups, parents)

    lost = [f"{fid}: {n['text'][:120]}" for fid, n in provenance.items()  # "Rep. by", or an instrument not understood
            if n["kind"] and (n["kind"] not in CHANGES or not n["instrument"]) and not ELSEWHERE.search(n["text"])]
    report = {"undone": {}, "lost": lost, "no_change": []}
    commits, latest = [], {}
    for n, ((day, *_), group, _) in enumerate(order):  # placed in order, never before the commit before it
        latest[group] = max(day, latest[order[n - 1][1]]) if n else day
    for (day, *_), group, guessed in reversed(order):
        before = text.files()
        for fid, note, covers, _, _ in sorted(groups[group], key=lambda e: (-e[4], -e[3])):
            if fid.startswith("text:"):
                label = fid[5:]
                source, path, _ = aside[("unit", label)][0]
                rebuilt = unit_file(label, source, path, kind)
                if rebuilt:
                    new_path, heading, _ = rebuilt
                    text.add(new_path, None, "# ", heading)
                    text.add(new_path, None, "", "")
                    text.add(new_path, None, "", placeholder(note))
                    aside.setdefault(label, []).append(new_path)
                result = "placeholder" if rebuilt else "lost"
            else:
                result = undo(text, fid.split("/")[0], note, covers, aside)
            report["undone"][result] = report["undone"].get(result, 0) + 1
            if result == "lost":
                report["lost"].append(f"{fid}: {note['text'][:120]}")
        after = text.files()
        changed = {path: before.get(path) for path in sorted(set(before) | set(after)) if before.get(path) != after.get(path)}
        if not changed:
            report["no_change"].append(f"{group[0]}, s. {group[1]}")
            continue
        notes = [e[1] for e in groups[group]]
        commits.append({"act": group[0], "placed": latest[group], "section": group[1],
                        "in_force": None if guessed else day,
                        "retrospective": any(n["retrospective"] for n in notes) or None,
                        "footnotes": [n["text"] for n in notes], "files": changed})
    commits.reverse()
    for path, new, instrument, day, words in C.declared(files, provenance):  # art. 370: undone above as printed
        at = next((i for i, c in enumerate(commits) if c["placed"] > day), len(commits))
        assert not any(path in c["files"] for c in commits[at:]), f"{path} changed after {instrument}"
        commits.insert(at, {"act": instrument, "placed": day, "section": None, "in_force": day, "retrospective": None,
                            "footnotes": [words], "files": {path: new}})

    amendments = [{"act": act, "enacted": enacted, "source": official,
                   "sections": [{"section": None, "in_force": in_force, "files": text.files()}]}]
    for c in commits:
        sec = {k: c[k] for k in ("section", "in_force", "retrospective", "footnotes", "files") if c[k] is not None}
        sec.setdefault("section", None)
        if amendments[-1]["act"] == c["act"] and amendments[-1].get("placed") == c["placed"]:
            amendments[-1]["sections"].append(sec)
        else:
            amendments.append({"act": c["act"], "enacted": None, "placed": c["placed"], "source": official,
                               "sections": [sec]})
    report["commits"] = len(commits)
    return amendments, report


if __name__ == "__main__":
    # An Act's (M2.md T20): uv run engine/rebuild.py --act "The Competition Act, 2002" 2003-01-13 law.txt out.yaml URL
    act = sys.argv[1] == "--act" and sys.argv[2:4]
    args = sys.argv[4:] if act else sys.argv[1:]
    if len(args) != (3 if act else 2):
        sys.exit(__doc__)
    pages = re.split(r"\f|\n?=====PAGE \d+=====\n", Path(args[0]).read_text(encoding="utf-8"))
    files, provenance, _, trail = C.parse(pages, act=bool(act))
    if act:
        official, day = args[2], date.fromisoformat(act[1])
        amendments, report = rebuild(files, provenance, trail, official, act[0], day, day)
    else:
        official = yaml.safe_load((ROOT / "history" / "constitution.yaml").read_text(encoding="utf-8"))["official"]
        amendments, report = rebuild(files, provenance, trail, official)
    history = {"law": Path(args[1]).stem if act else "constitution", "title": act[0] if act else
               "The Constitution of India", "official": official,
               "note": "Silver: rebuilt from the consolidated text's footnotes by engine/rebuild.py. Commits are "
                       "placed at in-force dates; text in square brackets stands in for words no footnote quotes.",
               "amendments": amendments}
    yaml.add_representer(str, lambda d, v: d.represent_scalar(  # files as readable blocks
        "tag:yaml.org,2002:str", v, style="|" if "\n" in v else None), Dumper=yaml.SafeDumper)
    out = Path(args[1])
    out.write_text(yaml.safe_dump(history, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8", newline="\n")
    out.with_suffix(".report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8",
                                               newline="\n")
    print(f"{report['commits']} commits; undone: {report['undone']}; no change: {len(report['no_change'])}")
