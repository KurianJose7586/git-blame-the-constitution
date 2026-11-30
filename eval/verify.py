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

The CLI runs it on each item's gold operations (the baseline's, for M0's items, which have none) and counts the
items flagged: on checked items, every flag is a false alarm. Exact match against a consolidation stays in
engine/reconstruct.py and eval/run.py.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import items, regex  # noqa: E402  (run.py puts engine/ and model/ on the path)
from baseline import labels  # noqa: E402
from examples import folders, named, unquote  # noqa: E402
from ops import ROMANS, EditError, apply_one, file_id, find, nodes  # noqa: E402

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


def key(label, roman):
    base = max((r for r in ROMANS if label.startswith(r)), key=len, default="") if roman else ""
    if m := re.fullmatch(r"(\d+)([A-Z]*)", label):
        return int(m[1]), m[2]
    return (ROMANS.index(base), label[len(base):]) if base else (ord(label[0].lower()), label[1:])


def breaks(text):
    """Siblings out of order or repeated, over a file's labelled lists."""
    lists = defaultdict(list)
    for suffix, _, _, depth in nodes(text):
        if m := re.fullmatch(r"(.*)\(([^)]+)\)", suffix):
            lists[m[1], depth].append(m[2])
    n = 0
    for ls in lists.values():
        roman = all(re.match(r"[ivx]", x) for x in ls) and any(x in ROMANS[1:] for x in ls)  # (i), (ii): not (i), (j)
        n += sum(key(a, roman) >= key(b, roman) for a, b in zip(ls, ls[1:]))
    return n


def unpaired(text):
    return abs(text.count("“") - text.count("”")) + text.count('"') % 2  # ’ is also an apostrophe: not counted


def problems(files, text, ops):
    out = []
    for op in ops:
        target = str(op.get("target")) if isinstance(op, dict) else ""
        try:
            path, first, end, _ = find(files, target)
            after = apply_one(files, op)
        except (EditError, AttributeError) as e:
            return out + [f"doesn't apply: {e}"[:300]]
        if not cited(target, path, text):
            out.append(f"{target}: not cited by the amending text")
        out += [f"{target}: {m}" for m in moved(files, after, path, first, end)]
        for p in sorted(p for p in after if after[p] != files.get(p)):
            if breaks(after[p]) > breaks(files.get(p, "")):
                out.append(f"{target}: labels out of sequence in {p}")
            if unpaired(after[p]) > unpaired(files.get(p, "")):
                out.append(f"{target}: unpaired quotes in {p}")
        files = after
    return out


if __name__ == "__main__":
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
