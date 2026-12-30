"""The verifier (M2.md T25): invariants every output keeps, whatever produced it, checked without a consolidation.

    uv run eval/verify.py out/examples/*.jsonl history/*.yaml

problems(files, text, ops) lists what's wrong with operations for an amending text, op by op, each on the law the
ops before it left:

- only cited provisions change: each target is in a file the text names ("In section 30", or a section beside
  the Chapter or Part it inserts after), and the target's last label is cited ("(d)", "proviso", "S. No. 15")
- nothing outside the target moves: the executor changed only the target's lines, and added files or removed the
  target's own only for a whole-file target
- labels stay in sequence: no file has more siblings out of order or repeated than before
- quotes balance: no file has more unpaired double quotes than before
- the words are the text's: every word an operation writes or looks for (old, new, anchor, text, block, to, label)
  is a run of the amending text's words
- every quotation is used: each quoted run of words in the amending text is in some operation

The CLI runs it on each item's gold operations (the baseline's, for M0's items, which have none) and counts the
items flagged: on checked items, every flag is a false alarm. With --e8 it measures E8 instead: each correct output
(silver, and M0's where the baseline is exact) is corrupted three ways, a wrong target, wrong words and a missing
edit, and the recall is the share flagged. Exact match against a consolidation stays in engine/reconstruct.py and
eval/run.py.
"""
import random
import json
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import items, regex  # noqa: E402  (run.py puts engine/ and model/ on the path)
from baseline import labels  # noqa: E402
from examples import QUOTED, folders, named, unquote  # noqa: E402
from ops import ROMANS, EditError, apply, apply_one, file_id, find, nodes, owned  # noqa: E402
from reconstruct import load, words  # noqa: E402

FIELDS = ("old", "new", "anchor", "text", "block", "to", "label")
INSTRUCTION = re.compile(r"\bshall\s+be\s+(?:omitted|substituted|inserted|added|re-?numbered|re-?lettered)\b", re.I)


def run_of(text):
    """A text's words, spaced so that one run's being inside another is a substring test."""
    return f" {' '.join(words(text))} "

KINDS = {"proviso": "proviso", "explanation": "explanation", "heading": "heading", "para": "paragraph"}


def cited(target, path, text):
    plain = unquote(text)
    if file_id(path) not in named(text) and not any("/" + f in "/" + path for f in folders(text)):
        return False
    steps = re.findall(r"\(([^)]+)\)|/([a-z]+)\d*", target[len(file_id(path)):])
    if not steps:
        return True
    label, kind = steps[-1]
    if kind:
        return KINDS[kind] in plain.lower()
    ranges = " ".join(f"({x})" for m in re.finditer(r"\(\w+\)\s+to\s+\(\w+\)", plain) for x in labels(m[0]) or [])
    x = re.escape(label)  # "(15)", "S. No. 15", "item 15"
    return bool(re.search(rf"\({x}\)|\b(?:No\.|number|item|entry|paragraph)\s*{x}\b", f"{plain} {ranges}", re.I))


def moved(before, after, path, first, end):
    """Changes outside the target: lines first to end of path (a whole file when first is None)."""
    out = [f"{p} changed outside the target" for p in before.keys() | after.keys()
           if p != path and before.get(p) != after.get(p) and (first is not None or p in before)]
    if first is not None and path not in after:
        return out + [f"{path} removed"]
    if first is not None:
        a, b = before[path].split("\n"), after[path].split("\n")
        for tag, i1, i2, _, _ in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if tag != "equal" and not (first <= i1 and i2 <= end if i1 < i2 else first <= i1 <= end):
                out.append(f"{path} lines {i1 + 1}-{max(i1 + 1, i2)} changed outside the target")
    return out


LONG = [t + u for t in ("", "x", "xx", "xxx", "xl", "l") for u in ("", *ROMANS[:9])]  # (xxix): ROMANS stops at xx


def key(label, roman):
    base = max((r for r in LONG if label.startswith(r)), key=len, default="") if roman else ""
    label = re.sub(r"^(\d*)Z(?=[A-Z])|^z(?=[a-z])", lambda m: f"{m[1] or ''}@" if m[0] != "z" else "`", label)
    if m := re.fullmatch(r"(\d+)([A-Z@]*)", label):  # UK numbering: (1ZA) comes before (1A), (za) before (a)
        return int(m[1]), m[2]
    return (LONG.index(base), label[len(base):]) if base else (ord(label[0].lower()), label[1:])


def lists(text):
    """A file's labelled lists, as ([(label, line) ...], whether they are roman), with (None, line) where a list starts
    afresh. One that does so just after a proviso or an Explanation at its depth is that provision's own (ops.owned),
    and one that does so under a heading (a Schedule's next Part) is another list: neither is more of the siblings."""
    found, after_unlabelled = defaultdict(list), set()
    lines, last = text.split("\n"), 0
    for suffix, first, _, depth in nodes(text):
        headed, last = any(line.strip() for line in lines[last:first]), first + 1
        m = re.fullmatch(r"(.*)\(([^)]+)\)", suffix)
        if not m:
            after_unlabelled.add(depth)
            continue
        if (headed or depth in after_unlabelled) and m[2] in ("1", "a", "i", "A"):
            found[m[1], depth].append((None, first))  # where its own list starts
        after_unlabelled.discard(depth)
        found[m[1], depth].append((m[2], first))
    for ls in found.values():
        names = [x for x, _ in ls if x]  # (i), (ii): not (i), (j)
        yield ls, all(re.match(r"[ivx]", x) for x in names) and any(x in ROMANS[1:] for x in names)


def slip(a, b, roman):
    """Whether label b can't come after a. (za) can come after (z), as in Indian Acts, or before (a), as in UK ones."""
    if a[0] == b[0] == "z" and len(b) > 1:
        return a >= b
    return key(a, roman) >= key(b, roman)


def breaks(text):
    """Siblings out of order or repeated, over a file's labelled lists."""
    return sum(slip(a, b, roman) for ls, roman in lists(text) for (a, _), (b, _) in zip(ls, ls[1:]) if a and b)


def unpaired(text):
    return abs(text.count("“") - text.count("”")) + text.count('"') % 2  # ’ is also an apostrophe: not counted


def problems(files, text, ops):
    out, said = [], run_of(text)
    written = [run_of(op[k]) for op in ops if isinstance(op, dict) for k in FIELDS if isinstance(op.get(k), str)]
    for m in QUOTED.finditer(text):  # a missing edit leaves its quotation unused; one that names where isn't an edit
        q = m[0]
        if re.search(r"(?:definitions?|meaning|entry|entries|heading)\s+(?:of|relating\s+to|for)\s*$|\b(?:the|expression)\s*$",
                     text[:m.start()], re.I):  # "in the definition of “the court”", "before the “and”"
            continue
        if words(q) and not any(run_of(q) in w for w in written):
            out.append(f"the quotation {' '.join(q.split())[:50]!r} is in no operation")
    asked = len(INSTRUCTION.findall(unquote(text)))  # each makes one operation or more
    if len(ops) < asked:
        out.append(f"{asked} instructions, {len(ops)} operations")
    for op in ops:
        target = str(op.get("target")) if isinstance(op, dict) else ""
        try:
            path, first, end, depth = find(files, target)
            after = apply_one(files, op)
        except (EditError, AttributeError) as e:
            return out + [f"doesn't apply: {e}"[:300]]
        if not cited(target, path, text):
            out.append(f"{target}: not cited by the amending text")
        if first is not None and op["op"] in ("SUBSTITUTE_NODE", "OMIT_NODE", "INSERT_NODE"):  # its own list
            end = owned(files[path].split("\n"), target, end, depth)
        out += [f"{target}: {m}" for m in moved(files, after, path, first, end)]
        for p in sorted(p for p in after if after[p] != files.get(p)):
            if breaks(after[p]) > breaks(files.get(p, "")):
                out.append(f"{target}: labels out of sequence in {p}")
            if unpaired(after[p]) > unpaired(files.get(p, "")):
                out.append(f"{target}: unpaired quotes in {p}")
        out += [f"{target}: its {k} isn't the amending text's" for k in FIELDS
                if isinstance(op.get(k), str) and words(op[k]) and run_of(op[k]) not in said]
        files = after
    return out


def corrupt(rng, before, ops, how):
    """The ops with one mistake of a kind (E8), or None where the kind doesn't fit."""
    i = rng.randrange(len(ops))
    if how == "missing edit":
        return ops[:i] + ops[i + 1:]
    now = apply(before, ops[:i])
    if how == "wrong target":  # another provision of the law shown, where the op still applies and gives another
        ids = [file_id(p) + s for p in now if file_id(p) for s in [""] + [n[0] for n in nodes(now[p])]]  # law, if
        ids = [t for t in ids if t != ops[i]["target"] and "/para" not in t]  # one does: the same words found
        rng.shuffle(ids)  # from the whole section are the same edit, not a mistake
        right = apply_one(now, ops[i])
        for t in ids[:40]:
            try:
                if apply_one(now, {**ops[i], "target": t}) != right:
                    return ops[:i] + [{**ops[i], "target": t}] + ops[i + 1:]
            except EditError:
                continue
        return ops[:i] + [{**ops[i], "target": ids[0]}] + ops[i + 1:] if ids else None
    k = next((k for k in ("new", "text", "block") if k in ops[i] and ops[i]["op"] != "OMIT_WORDS"), None)
    spots = [m for m in re.finditer(r"[A-Za-z]{3,}", ops[i][k])] if k else []
    vocab = sorted({w for t in now.values() for w in re.findall(r"[A-Za-z]{3,}", t)})
    if not spots:
        return None
    m, w = rng.choice(spots), rng.choice(vocab)
    if w.lower() == m[0].lower():
        return None
    return ops[:i] + [{**ops[i], k: ops[i][k][:m.start()] + w + ops[i][k][m.end():]}] + ops[i + 1:]


def e8(paths, limit=None, seed=0):
    """Recall on corrupted correct outputs, by kind of mistake, and how much of it the executor alone gives.
    Synthetic records carry no files: their law is loaded from the folder they name."""
    rng, rows, laws = random.Random(seed), Counter(), {}
    for path in paths:
        for n, item in enumerate(items(path)):
            if limit and n >= limit:
                break
            before = item.get("before") or laws.setdefault(item["law"], load(item["law"]))
            if item["output"] is None:  # M0: the baseline's ops, where they give the law exactly
                ops = json.loads(regex(item["input"]))
                try:
                    if apply(before, ops) != item["after"]:
                        continue
                except EditError:
                    continue
            elif item.get("silver") or item.get("half"):
                ops = json.loads(item["output"])
            else:
                continue
            text = item["input"].split("\n---\n")[0]
            rows["correct"] += 1
            rows["false alarms"] += bool(problems(before, text, ops))
            for how in ("wrong target", "wrong words", "missing edit"):
                bad = corrupt(rng, before, ops, how)
                if bad is None:
                    continue
                found = problems(before, text, bad)
                rows[how, "n"] += 1
                rows[how, "caught"] += bool(found)
                rows[how, "by the executor"] += bool(found) and found[-1].startswith("doesn't apply")
    print(f"| Mistake | Outputs | Caught | By the executor alone |\n|---|---|---|---|")
    for how in ("wrong target", "wrong words", "missing edit"):
        n = rows[how, "n"]
        print(f"| {how} | {n} | {rows[how, 'caught']} ({100 * rows[how, 'caught'] / max(n, 1):.0f}%) | {rows[how, 'by the executor']} |")
    print(f"\nFalse alarms on the {rows['correct']} correct outputs: {rows['false alarms']}")
    return rows


if __name__ == "__main__" and sys.argv[1:2] == ["--e8"]:  # --e8 [--limit N] FILE...: N items per file at most
    limited = sys.argv[2:3] == ["--limit"]
    e8(sys.argv[4:] if limited else sys.argv[2:], int(sys.argv[3]) if limited else None)
elif __name__ == "__main__":
    flagged, total = Counter(), Counter()
    for path in sys.argv[1:]:
        for item in items(path):
            group = f"{item['law']} {'silver' if item.get('silver') else 'M0' if item['output'] is None else 'unchecked'}"
            ops = json.loads(item["output"] if item["output"] is not None else regex(item["input"]))
            found = problems(item["before"], item["input"].split("\n---\n")[0], ops)
            total[group] += 1
            flagged[group] += bool(found)
            if found:
                print(f"{group}: {item['act']} s.{item['section']}: " + "; ".join(found))
    print("\n| items | flagged | of |\n|---|---|---|")
    for group in total:
        print(f"| {group} | {flagged[group]} | {total[group]} |")
