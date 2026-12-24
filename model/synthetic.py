"""Synthetic examples (M2.md T23): random edits on real law trees, written as an amending Act would write them,
as model/examples.py's (input, output) records.

    uv run model/synthetic.py OUT.jsonl N SEED FOLDER...     # FOLDER: a parsed law, as engine/constitution.py writes

Each example takes a section or article, one to three operations on it (any of the eight), and words or provisions
from the same Act for what goes in, and renders the provision in the drafting engine/baseline.py reads ("In section
30 of the principal Act, in sub-section (2), for the words “...”, the words “...” shall be substituted."). It is
kept only when the executor applies every operation. `baseline` records whether the baseline reads the text back to
the same law: the template half should, nearly always. The paraphrased half (T26's 70B model) goes to a file of its
own, so E7 can tell them apart. Schedules are left out: their drafting ("in entry 5") is a template of its own.
"""
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from baseline import baseline  # noqa: E402
from examples import example  # noqa: E402
from ops import ROMANS, EditError, apply, apply_one, file_id, nodes  # noqa: E402
from reconstruct import load  # noqa: E402

NTH = {"": "", "2": "second ", "3": "third ", "4": "fourth "}
BAD = re.compile(r"[“”\"'‘’*—–:;()\[\]]")  # quotes, markup and punctuation that would end or confuse a quotation


def body(line):
    """A line's words, without its list marker, label or italic opening."""
    return re.sub(r"^\s*(?:#+ |- )?(?:\(\w+\)\s*|\d+[A-Z]*\.\s*)?(?:\*[^*]*\*[.—\s]*)?", "", line).strip()


def span(rng, text, longest):
    """Some consecutive words of a text that can sit in a quotation, or None."""
    words = text.split()
    if not words:
        return None
    k = rng.randint(1, min(longest, len(words)))
    i = rng.randrange(len(words) - k + 1)
    s = " ".join(words[i:i + k]).strip(" ,.")  # "Nadu ." is "Nadu"
    return s if s.isprintable() and not BAD.search(s) and re.search(r"[A-Za-z0-9]", s) else None  # not "​"


def clause(rng, vocab):
    """A whole provision's words from elsewhere in the Act, to insert or substitute, or None."""
    text = re.sub(r"(?:[\s;:,.—–-]|\b(?:or|and)$)+$", "", body(rng.choice(vocab)))  # "...; or"
    return text if text.isprintable() and not re.search(r"[“”\"'‘’*]", text) and 3 < len(text.split()) <= 60 else None


def cite(suffix, labels, article):
    """ "(2)(a)/proviso" -> "in sub-section (2), in clause (a), in the proviso" (labels: parent -> sibling labels)."""
    out, parent = [], ""
    for seg in re.findall(r"\([^)]+\)|/[a-z]+\d*", suffix):
        if seg.startswith("("):
            out.append(f"in {kind(seg[1:-1], labels[parent], article)} {seg}")
        else:
            name, n = re.fullmatch(r"/([a-z]+)(\d*)", seg).groups()
            out.append(f"in the {NTH[n]}{'Explanation' if name == 'explanation' else name}")
        parent += seg
    return out


def kind(label, siblings, article):
    if label[0].isdigit():
        return "clause" if article else "sub-section"
    if label.isupper():
        return "item"
    if label in ROMANS and any(s in ROMANS[1:] for s in siblings):
        return "sub-clause"
    return "sub-clause" if article else "clause"


def one(rng, files, path, vocab, done):
    """(op, instruction) for a random edit of a provision of a file not inside, around or before one already
    edited (done: [(suffix, first line)]), as an Act lists its instructions; or None."""
    text, fid, article = files[path], file_id(path), file_id(path).startswith("art.")
    every = [n for n in nodes(text) if "/para" not in n[0]]
    labels = defaultdict(list)
    for suffix, *_ in every:
        if m := re.fullmatch(r"(.*)(\(([^)]+)\))", suffix):
            labels[m[1]].append(m[3])
    lines = text.split("\n")
    suffix, first, _, _ = rng.choice(every) if every and rng.random() < 0.85 else ("", 0, 0, 0)
    if any(suffix.startswith(s) or s.startswith(suffix) or first <= f for s, f in done):
        return None
    where = cite(suffix, labels, article)
    target = fid + suffix
    words = span(rng, body(lines[first]) if suffix else " ".join(body(l) for l in lines if l.strip()), 4)
    new = span(rng, body(rng.choice(vocab)), 6)
    whole = clause(rng, vocab)
    m = re.fullmatch(r"(.*?)(\(([^)]+)\)|/([a-z]+)(\d*))", suffix) if suffix else None
    choice = rng.choice(["SUBSTITUTE_WORDS"] * 3 + ["INSERT_WORDS", "OMIT_WORDS"] * 2
                        + ["SUBSTITUTE_NODE", "INSERT_NODE", "OMIT_NODE", "ADD_AT_END", "RENUMBER"])
    if choice in ("SUBSTITUTE_WORDS", "INSERT_WORDS", "OMIT_WORDS") and words:
        noun = "figures" if words.isdigit() else "word" if " " not in words else "words"
        if choice == "OMIT_WORDS":
            return {"op": choice, "target": target, "text": words}, where + [f"the {noun} “{words}” shall be omitted"]
        if not new:
            return None
        noun2 = "figures" if new.isdigit() else "word" if " " not in new else "words"
        if choice == "SUBSTITUTE_WORDS":
            return ({"op": choice, "target": target, "old": words, "new": new},
                    where + [f"for the {noun} “{words}”, the {noun2} “{new}” shall be substituted"])
        position = rng.choice(["after", "before"])
        return ({"op": choice, "target": target, "position": position, "anchor": words, "text": new},
                where + [f"{position} the {noun} “{words}”, the {noun2} “{new}” shall be inserted"])
    if not m or not whole:
        return None
    up = cite(m[1], labels, article)
    if m[3]:  # a labelled provision
        label, sib = m[3], labels[m[1]]
        what = kind(label, sib, article)
        if choice == "OMIT_NODE":
            return {"op": choice, "target": target}, up + [f"{what} ({label}) shall be omitted"]
        if choice == "SUBSTITUTE_NODE":
            block = f"({label}) {whole};"
            return ({"op": choice, "target": target, "block": block},
                    up + [f"for {what} ({label}), the following {what} shall be substituted, namely:—\n“{block}”"])
        added = label + ("A" if label.isdigit() else "a" if re.fullmatch(r"[a-hj-uw-z]", label) else "")
        if added == label or added in sib:
            return None
        if choice == "INSERT_NODE":
            block = f"({added}) {whole};"
            return ({"op": choice, "target": target, "position": "after", "block": block},
                    up + [f"after {what} ({label}), the following {what} shall be inserted, namely:—\n“{block}”"])
        if choice == "RENUMBER" and label.isalpha() and len(sib) > 1 and sib[-1] != label:
            return ({"op": choice, "target": target, "label": added},
                    up + [f"{what} ({label}) shall be re-lettered as {what} ({added})"])
    if choice == "ADD_AT_END":
        block = f"Provided that {whole[0].lower() + whole[1:]}."
        return ({"op": choice, "target": target, "block": block},
                where + [f"the following proviso shall be added at the end, namely:—\n“{block}”"])
    if choice == "OMIT_NODE" and m[4]:
        return {"op": choice, "target": target}, up + [f"the {NTH[m[5]]}{'Explanation' if m[4] == 'explanation' else m[4]} shall be omitted"]
    return None


def title(rng, files, path, vocab):
    """(op, instruction) for a random edit of a section's marginal heading, or None."""
    name = lambda p: re.sub(r"^# \S+\s*", "", files[p].split("\n")[0])
    target, old = file_id(path) + "/heading", name(path)
    called = rng.choice(["marginal heading"] * 4 + ["section heading", "heading"])
    if rng.random() < 0.5:
        new = name(rng.choice([p for p in files if (file_id(p) or "").startswith(("s.", "art."))]))
        if not new or new == old or re.search(r"[“”\"*\[\]]", new):
            return None
        return ({"op": "SUBSTITUTE_NODE", "target": target, "block": new}, [rng.choice([
            f"for the {called}, the following {called} shall be substituted, namely:—\n“{new}”",
            f"for the {called}, the {called} “{new}” shall be substituted"])])
    words, new = span(rng, old, 4), span(rng, body(rng.choice(vocab)), 4)
    if not words or not new:
        return None
    noun, noun2 = ("word" if " " not in w else "words" for w in (words, new))
    where = f"in the {called}"
    return rng.choice([
        ({"op": "SUBSTITUTE_WORDS", "target": target, "old": words, "new": new},
         [where, f"for the {noun} “{words}”, the {noun2} “{new}” shall be substituted"]),
        ({"op": "INSERT_WORDS", "target": target, "position": "after", "anchor": words, "text": new},
         [where, f"after the {noun} “{words}”, the {noun2} “{new}” shall be inserted"]),
        ({"op": "OMIT_WORDS", "target": target, "text": words}, [where, f"the {noun} “{words}” shall be omitted"])])


def provision(rng, files, vocab, heading=False):
    """(heading, text, ops, after) of a random amending provision, or None; heading: its first instruction edits the
    section's marginal heading (model/lessons.py)."""
    path = rng.choice([p for p in files if (file_id(p) or "").startswith(("s.", "art."))])
    fid = file_id(path)
    name = ("section " if fid.startswith("s.") else "article ") + fid.split(".", 1)[1]
    ops, said, now, done = [], [], files, []
    if heading:
        got = title(rng, files, path, vocab)
        try:
            now = apply_one(files, got[0]) if got else None
        except EditError:  # the words occur twice in it
            now = None
        if now is None:
            return None
        ops, said = [got[0]], [", ".join(got[1])]
    for _ in range(rng.choice([0, 1, 1, 2]) if heading else rng.choice([1, 1, 1, 2, 3])):
        for _ in range(20):
            got = one(rng, now, path, vocab, done)
            if not got:
                continue
            try:
                after = apply_one(now, got[0])
            except EditError:
                continue
            ops.append(got[0])
            suffix = got[0]["target"][len(fid):]
            done.append((suffix, next((f for s, f, _, _ in nodes(now[path]) if s == suffix), 0)))
            said.append(", ".join(got[1]))
            now = after
            break
    if not ops:
        return None
    of = "the Constitution" if fid.startswith("art.") else "the principal Act"
    if len(said) == 1:
        text = f"In {name} of {of}, {said[0]}."
    else:
        items = [f"({chr(97 + i)}) {s}" + (";" if i < len(said) - 1 else ".") for i, s in enumerate(said)]
        text = f"In {name} of {of},—\n" + "\n".join(items)
    return f"Amendment of {name}.", text, ops, now


def main(out, n, seed, folders):
    rng, records, seen = random.Random(seed), [], set()
    laws = [(f, load(f)) for f in folders]
    vocab = {f: [l for t in files.values() for l in t.split("\n") if len(body(l).split()) > 3] for f, files in laws}
    while len(records) < n:
        folder, files = rng.choice(laws)
        made = provision(rng, files, vocab[folder])
        if not made:
            continue
        heading, text, ops, now = made
        source, output, targets, shown, after = example(files, heading, text, ops)
        assert after == now and shown, (heading, text)
        if source in seen:  # the same short edit drawn twice
            continue
        seen.add(source)
        got, misses = baseline(text)
        try:
            same = not misses and apply(files, got) == after
        except EditError:
            same = False
        records.append({"law": folder, "half": "template", "ops": [op["op"] for op in ops], "baseline": same,
                        "input": source, "output": output, "targets": targets})
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8", newline="\n")
    print(f"{out}: {len(records)} examples, every one applied by the executor; the baseline reads "
          f"{sum(r['baseline'] for r in records)} back to the same law")
    return records


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
