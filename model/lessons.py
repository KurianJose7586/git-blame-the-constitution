"""What E7's full mix left out (notes/results.md, 24 Dec), as training records for a finished adapter to go on with
(model/train.py --adapter):

    uv run model/lessons.py out/train/lessons.train.jsonl    # after model/mix.py; about two minutes

- heading: synthetic provisions that edit a section's marginal heading (E7's mix had 1 in 65,557).
- quote: an example whose provision quotes the law slightly wrong (a capital, a comma, a plural); the answer has the
  law's words, as IndiaAmend-200's gold rule does.
- correction: a wrong answer, the engine's error, then the right answer: model/sanshodhan.py's retry.
- old: a sample of the training sets, so the adapter keeps what it knows.

It reads only training files (held-out instruments and validation are already out of them), and draws its provisions
from no law IndiaAmend-200 tests: the Constitution is left out here.
"""
import json
import random
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "engine"), str(ROOT / "model")]
from examples import example  # noqa: E402
from reconstruct import load  # noqa: E402
from sanshodhan import again, ids, messages, rejected  # noqa: E402
from synthetic import body, provision  # noqa: E402

LAWS = ["ibc/code-2016", "pocso/current", "arbitration/current-2021", "rti-act-current"]
QUOTED = {"SUBSTITUTE_WORDS": "old", "INSERT_WORDS": "anchor", "OMIT_WORDS": "text"}
N = {"heading": 3000, "quote": 1500, "correction": 3000}
OLD = {"uk": 2000, "uk-rebuilt": 500, "synthetic": 1500, "silver": 74}


def dump(ops):
    return json.dumps(ops, ensure_ascii=False)


def headings(rng, files, n):
    """(input, output) of n provisions that edit a heading."""
    vocab = [l for t in files.values() for l in t.split("\n") if len(body(l).split()) > 3]
    out = {}
    while len(out) < n:
        if made := provision(rng, files, vocab, heading=True):
            heading, text, ops, now = made
            source, output, _, shown, after = example(files, heading, text, ops)
            if shown and after == now and rejected(source, output) is None:
                out[source] = output
    return list(out.items())


def slip(rng, words):
    """Words as an amending Act might misquote them, or the same if this slip doesn't fit."""
    how, parts = rng.randrange(4), words.split(" ")
    if how == 0:
        i = rng.randrange(len(parts))
        parts[i] = parts[i][:1].swapcase() + parts[i][1:]
    elif how == 1:
        return words[:-1] if words[-1] in ",.;" else words + ","
    elif how == 2:
        return words.replace(",", "", 1) if "," in words else words
    else:
        i = rng.randrange(len(parts))
        if re.fullmatch(r"[A-Za-z]{4,}", parts[i]):
            parts[i] = parts[i][:-1] if parts[i][-1] == "s" else parts[i] + "s"
    return " ".join(parts)


def misquote(rng, source, output):
    """(input that misquotes the law, the answer that copies the misquotation), or None."""
    ops = json.loads(output)
    k = rng.choice([i for i, op in enumerate(ops) if op["op"] in QUOTED] or [None])
    if k is None:
        return None
    field = QUOTED[ops[k]["op"]]
    words, (text, rule, shown) = ops[k][field], source.partition("\n---\n")
    wrong = slip(rng, words)
    if wrong == words or text.count(f"“{words}”") != 1:
        return None
    source = text.replace(f"“{words}”", f"“{wrong}”") + rule + shown
    ops[k] = {**ops[k], field: wrong}
    return source, dump(ops)


def misplace(rng, source, output):
    """The answer with one target wrong: the heading's section, the provision around it, or another of the file's."""
    ops = json.loads(output)
    k = rng.randrange(len(ops))
    target = ops[k]["target"]
    file = re.match(r"[a-z]+\.?\w*", target)[0]
    if target.endswith("/heading"):
        wrong = file
    elif rng.random() < 0.6:
        wrong = re.sub(r"(\([^)]+\)|/[a-z]+\d*)$", "", target)
    else:
        wrong = rng.choice([i for i in ids(source) if re.match(r"[a-z]+\.?\w*", i)[0] == file] or [target])
    ops[k] = {**ops[k], "target": wrong}
    return dump(ops)


def lessons(seed, law, pool, n):
    """{kind: records}, the headings from one law; pool is old (input, output) pairs to spoil."""
    record = lambda chat, output: {"prompt": chat, "completion": [{"role": "assistant", "content": output}]}
    rng = random.Random(seed)
    new = headings(rng, load(ROOT / "out" / law), n["heading"])
    out = {"heading": [record(messages(s), o) for s, o in new], "quote": [], "correction": []}
    while len(out["quote"]) < n["quote"] or len(out["correction"]) < n["correction"]:
        source, output = rng.choice(new if rng.random() < 0.3 else pool)
        if rejected(source, output):  # an older example whose law isn't all shown
            continue
        if quote := rng.random() < 0.6:
            if not (made := misquote(rng, source, output)):
                continue
            source, wrong = made
        else:
            wrong = misplace(rng, source, output)
        if not (error := rejected(source, wrong)):  # it still applies: nothing for the engine to say
            continue
        if quote and rng.random() < 0.5 and len(out["quote"]) < n["quote"]:
            out["quote"].append(record(messages(source), output))
        elif len(out["correction"]) < n["correction"]:
            out["correction"].append(record(messages(source) + again(wrong, error), output))
    return out


def main(out):
    rng, train = random.Random(24), ROOT / "out" / "train"
    old = {name: [json.loads(line) for line in (train / f"{name}.train.jsonl").read_text(encoding="utf-8").splitlines()] for name in OLD}
    pair = lambda r: (r["prompt"][-1]["content"], r["completion"][0]["content"])
    pool = [p for name in ("uk", "synthetic") for p in map(pair, rng.sample(old[name], 6000))
            if "\nart." not in p[0]]  # the Constitution's
    share, k = {name: n // len(LAWS) for name, n in N.items()}, len(pool) // len(LAWS)
    with ProcessPoolExecutor(len(LAWS)) as run:  # a law each, with a part of the pool of its own
        parts = list(run.map(lessons, range(len(LAWS)), LAWS, [pool[i * k:(i + 1) * k] for i in range(len(LAWS))], [share] * len(LAWS)))
    made = {name: [r for part in parts for r in part[name]] for name in N}
    made |= {f"old {name}": rng.sample(old[name], k) for name, k in OLD.items()}
    records = [r for rs in made.values() for r in rs]
    rng.shuffle(records)
    Path(out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8", newline="\n")
    print(f"{out}: {len(records):,} examples, {({k: len(v) for k, v in made.items()})}")
    print("corrections by error:", Counter(re.sub(r"'.*?'|\S*\d\S*", "_", r["prompt"][-1]["content"].split(": ", 1)[1])[:38]
                                           for r in made["correction"]).most_common(8))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
