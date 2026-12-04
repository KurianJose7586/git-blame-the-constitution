"""IndiaAmend-200 (M2.md T21): 100 amending provisions the regex baseline gets wrong (94 exist) and 100 it gets right, from
T20's held-out amending Acts, each with gold operations that reproduce the official text after it (decision 4).

    uv run eval/indiaamend.py               # draw and check; with every drawn item labelled, write the set
    uv run eval/indiaamend.py show ID ...   # what labelling ID takes: its text, the baseline's try, the change
    uv run eval/indiaamend.py pack          # the readers' sheets, from the items written

The Acts are T20's 29, each with a check, and every provision of them is test data, drawn or not: none trains
(decision 5). Gold operations are the baseline's where it matches the check, else drafted
by hand in out/indiaamend-200/labels/*.json, one file per batch (Act text, so local: decision 8):

    {"companies/2017 s.2": {"ops": [...]},
     "constitution/106 s.2": {"ops": [...], "departure": "the check says 'numbers', the Act 'number'"},
     "constitution/100 s.2": {"exclude": "amends nothing: definitions"}}

A departure is a difference from the check that the Act's words win (decision of 21 Nov); readers check each.
The hard half walks the provisions the baseline doesn't match, in one seeded order, until 100 are hard against
their gold, or every usable one is labelled and the hard half is what exists (M2.md's risk table: 94, frozen 4 Dec);
one whose gold the baseline reproduces after all (the check was wrong) is formulaic instead. The
formulaic half is the first 100 baseline-right provisions in the same order. A provision whose law before carries a
placeholder (a silver history's "not quoted in the footnote") is excluded. The items go to
out/indiaamend-200/items.jsonl, which eval/run.py reads (--by stratum); eval/indiaamend-200.json, committed, pins
their IDs, strata and hashes and the commit of engine/baseline.py that drew them.
"""
import contextlib
import csv
import difflib
import hashlib
import io
import json
import random
import re
import subprocess
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "engine"), str(ROOT / "model"), str(ROOT / "eval")]
from baseline import baseline  # noqa: E402
from examples import build, named  # noqa: E402
from ops import FILE_ID, file_id  # noqa: E402
from reconstruct import load  # noqa: E402
from run import regex, score  # noqa: E402

T20, OUT = ROOT / "out" / "t20", ROOT / "out" / "indiaamend-200"
LABELS, MANIFEST = OUT / "labels", ROOT / "eval" / "indiaamend-200.json"
SEED, HALF = 21, 100
PLACEHOLDER = "not quoted in the footnote"
CONSTITUTION = "080 081 083 084 088 089 090 091 092 094 096 097 098 100 101 102 104 105 106".split()
ACTS = {  # name: (law before, the amending Act's text, the check), under out/t20/
    **{f"constitution/{n}": (f"constitution/{n}/before", f"constitution/{n}/act.txt", f"constitution/{n}/after")
       for n in CONSTITUTION},
    **{f"companies/{y}": (f"companies/{y}/before", f"companies/amendment-act-{y}.txt", f"companies/{y}/after")
       for y in (2017, 2019, 2020)},
    "competition": ("competition/law-2017", "competition/amendment-act-2023.txt", "competition/law-2023"),
    "aadhaar": ("aadhaar/check-base", "aadhaar/amendment-act-2019.part2.txt", "aadhaar/after"),
    "ni-act": ("ni-act/before", "ni-act/amendment-act-2015.txt", "ni-act/after"),
    "it-act": ("it-act/check-base", "it-act/amendment-act-2008.txt", "it-act/check-after"),
    "mv-act": ("mv-act/check-base", "mv-act/amendment-act-2019.txt", "mv-act/check-after"),
    "waqf": ("waqf/law-2019", "waqf/amendment-act-2025.txt", "waqf/law-2025"),
    "biodiversity": ("biodiversity/check-base", "biodiversity/amendment-act-2023.txt", "biodiversity/check-after"),
}


def provisions(labels, names=ACTS, plain=None):
    """{id: (provision as replay() keeps it, its record or None)}, each Act replayed with the labels' ops; an Act
    with none is taken from `plain`, the baseline's replay, where given."""
    out = {}
    for name in names:
        (base, act, check), stem, kept = ACTS[name], Path(ACTS[name][1]).stem, []
        mine = {(stem, i.split(" s.")[1]): v["ops"] for i, v in labels.items() if i.startswith(f"{name} s.") and "ops" in v}
        if plain is not None and not mine:
            out |= {i: v for i, v in plain.items() if i.startswith(f"{name} s.")}
            continue
        with contextlib.redirect_stdout(io.StringIO()):
            records = {r["section"]: r for r in build(T20 / base, [str(T20 / act), f"={T20 / check}"], name, mine, kept)[0]}
        out |= {f"{name} s.{k['section']}": (k, records.get(k["section"])) for k in kept}
    return out


def unusable(kept):
    """Why the law before can't make gold, or None: a placeholder, a stub or a consolidation's footnote marker
    ("a shareholder 2[or a member]") in a file the provision names."""
    ids = named(f"{kept['heading']}\n{kept['text']}")
    for path, text in kept["before"].items():
        if file_id(path) in ids and PLACEHOLDER in text:
            return "a placeholder in the law before"
        if file_id(path) in ids and re.search(r"\d\[", text):
            return f"a consolidation's footnote marker in {file_id(path)} in the law before"
        if file_id(path) in ids and file_id(path) != "preamble" and not text.partition("\n")[2].strip():
            return f"no text for {file_id(path)} in the law before, only its heading"


def judge(i, label, kept, record):
    """'hard', 'formulaic', or why the item can't be gold."""
    if "exclude" in label:
        return "excluded: " + label["exclude"]
    if record is None:
        return f"not applied: misses {kept['misses']}, errors {kept['errors']}"
    changed = [t for p, t in record["before"].items() if record["after"].get(p) != t]  # neighbours show only headings
    if PLACEHOLDER in record["input"] or any(PLACEHOLDER in t for t in changed):
        return "excluded: a placeholder in the law before"
    if not record["silver"] and "departure" not in label:
        return "differs from the check"
    return "formulaic" if score(record, regex(record["input"]))["exact"] else "hard"


def read_labels():
    labels = {}
    for path in sorted(LABELS.glob("*.json")):
        labels |= json.loads(path.read_text(encoding="utf-8"))
    return labels


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "engine/baseline.py"], cwd=ROOT).returncode:
        sys.exit("engine/baseline.py has uncommitted changes: the set is drawn by a committed baseline")
    labels = read_labels()
    plain = provisions({})
    gold = provisions(labels, plain=plain)
    order = sorted(plain)
    random.Random(SEED).shuffle(order)
    hard, easy, excluded, todo, broken = [], [], {}, [], []
    for i in order:
        right = plain[i][1] is not None and plain[i][1]["silver"]  # the baseline alone matches the check
        if not right and (len(hard) >= HALF or todo):  # past the 100th hard, or behind an unlabelled one
            if len(hard) < HALF and i not in labels and not unusable(gold[i][0]):
                todo.append(i)
            continue
        if not right and i not in labels:
            if reason := unusable(gold[i][0]):
                excluded[i] = reason
            else:
                todo.append(i)
            continue
        verdict = judge(i, labels.get(i, {}), *gold[i])
        if verdict == "hard":
            hard.append(i)
        elif verdict == "formulaic":
            easy.append(i)
        elif verdict.startswith("excluded"):
            excluded[i] = verdict.removeprefix("excluded: ")
        else:
            broken.append(f"{i}: {verdict}")
    print(f"{len(plain)} provisions; hard {len(hard)}, formulaic {len(easy)}, excluded {len(excluded)}")
    for line in broken:
        print("  label to fix:", line)
    if todo:
        print("  to label next, in order:", ", ".join(todo[:25]))
    if todo or broken or len(easy) < HALF:
        sys.exit(1)
    if len(hard) < HALF:  # every usable provision labelled: the hard half is what exists (M2.md's risk table)
        print(f"  the hard half is {len(hard)}, {HALF - len(hard)} short, with nothing left to label")
    strata = {i: "hard" for i in hard} | {i: "formulaic" for i in easy[:HALF]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "items.jsonl").write_text("".join(json.dumps(
        {"id": i, "stratum": s, "departure": labels.get(i, {}).get("departure"), "note": labels.get(i, {}).get("note"),
         **gold[i][1]}, ensure_ascii=False) + "\n"
        for i, s in sorted(strata.items())), encoding="utf-8", newline="\n")
    commit = subprocess.run(["git", "log", "-1", "--format=%H", "--", "engine/baseline.py"], cwd=ROOT,
                            capture_output=True, text=True).stdout.strip()
    MANIFEST.write_text(json.dumps({
        "baseline": commit, "seed": SEED, "acts": list(ACTS),
        "provisions": len(plain), "baseline_matches": sum(r is not None and r["silver"] for _, r in plain.values()),
        "sha256": {"items.jsonl": sha((OUT / "items.jsonl").read_bytes()),
                   "labels": sha(json.dumps(labels, sort_keys=True, ensure_ascii=False).encode())},
        "items": dict(sorted(strata.items())), "excluded": dict(sorted(excluded.items()))}, indent=1, ensure_ascii=False)
        + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT / 'items.jsonl'} and {MANIFEST}")


def diff(a, b):
    return "\n".join(difflib.unified_diff(a.split("\n"), b.split("\n"), lineterm="", n=1))


def show(ids):
    labels = read_labels()
    gold = provisions(labels, {i.split(" s.")[0] for i in ids})
    for i in ids:
        (k, r), label = gold[i], labels.get(i, {})
        after = load(T20 / ACTS[i.split(" s.")[0]][2])
        ops, misses = baseline(k["text"])
        verdict = judge(i, label, k, r) if label or (r and r["silver"]) else unusable(k) or "unlabelled"
        want = named(f"{k['heading']}\n{k['text']}") | {m[1] for op in ops + label.get("ops", [])
                                                         if (m := FILE_ID.match(str(op["target"])))}  # "throughout": None
        print(f"=== {i}: {k['heading']}\n{k['text']}\n--- the baseline's ops (misses: {misses})\n"
              f"{json.dumps(ops, ensure_ascii=False, indent=1)}\n--- replayed: {k['outcome']}, errors {k['errors']}"
              f"\n--- verdict: {verdict}")
        for p in sorted(p for p in k["before"].keys() | after.keys() if file_id(p) in want):
            a, b = k["before"].get(p, ""), after.get(p, "")
            print(f"--- {p}: " + (f"unchanged by the check\n{a}" if a == b else f"before -> the check\n{diff(a, b)}"))
            if r and r["after"].get(p, "") != b:
                print(f"--- {p}: the replay -> the check\n{diff(r['after'].get(p, ''), b)}")


def pack(items=OUT / "items.jsonl", out=OUT / "readers"):
    """The two readers' sheets (decisions 3 and 4). blind.csv: every provision's text alone, for each reader to mark
    its drafting formulaic or not, before seeing anything else. review.html and review.csv: each item's law before
    and after its gold, for one reader to confirm it is what the Act says; a seeded 10% goes to both, for agreement.
    No stratum, and no system's output, appears in either."""
    rows = [json.loads(line) for line in Path(items).read_text(encoding="utf-8").splitlines()]
    both = set(random.Random(SEED).sample([r["id"] for r in rows], max(1, len(rows) // 10)))
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "blind.csv", "w", encoding="utf-8-sig", newline="") as f:  # -sig: Excel reads it as UTF-8
        w = csv.writer(f)
        w.writerow(["id", "provision", "formulaic (y/n)", "note"])
        w.writerows([r["id"], r["input"].split("\n---\n")[0], "", ""] for r in rows)
    with open(out / "review.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "reader", "the law after is what the Act says (y/n)", "note"])
        w.writerows([r["id"], "A and B" if r["id"] in both else "AB"[n % 2], "", ""] for n, r in enumerate(rows))
    html = difflib.HtmlDiff(wrapcolumn=90)
    parts = [f"<h2 id='{escape(r['id'])}'>{escape(r['id'])}</h2><pre>{escape(r['input'].split(chr(10) + '---' + chr(10))[0])}</pre>"
             + "".join(f"<p><b>Note:</b> {escape(r[k])}</p>" for k in ("departure", "note") if r.get(k))
             + "".join(f"<h3>{escape(p)}</h3>" + html.make_table(r["before"].get(p, "").split("\n"), r["after"].get(p, "").split("\n"),
                                                                "before", "after", context=True, numlines=2)
                       for p in sorted(r["before"].keys() | r["after"].keys()) if r["before"].get(p) != r["after"].get(p))
             for r in rows]
    (out / "review.html").write_text(
        "<!DOCTYPE html><meta charset='utf-8'><title>IndiaAmend-200: review</title><style>"
        "body{font:15px/1.5 Georgia,serif;max-width:70em;margin:2em auto}pre{white-space:pre-wrap}"
        "table.diff{font:13px monospace;border-collapse:collapse}td{vertical-align:top}.diff_add{background:#cfc}"
        ".diff_chg{background:#ffa}.diff_sub{background:#fcc}</style><h1>IndiaAmend-200: is the law after what the "
        "Act says?</h1><p>For each item: read the amending provision, then the law before and after it. Mark "
        "review.csv y if the after-text is exactly what the provision's words do to the law, n with a note if not. "
        "A note on an item says where the Act's words and the official text disagree; the Act's words win.</p>"
        + "".join(parts), encoding="utf-8", newline="\n")
    print(f"wrote {out}: {len(rows)} items, {len(both)} read by both")


if __name__ == "__main__":
    {"show": lambda: show(sys.argv[2:]), "pack": pack}.get(sys.argv[1] if sys.argv[1:] else "", main)()
