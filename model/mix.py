"""E7's training sets (M2.md T27): each source's examples as model/sanshodhan.py's chat, split train and validation by
amending instrument, with nothing from a held-out instrument or an IndiaAmend-200 Act.

    uv run model/mix.py out/train

Writes OUT/{uk,uk-rebuilt,silver,synthetic}.{train,val}.jsonl, records {"prompt", "completion"} as TRL's SFTTrainer
takes them; a mixture is the files given to model/train.py (E7: UK; UK and silver; all of them).

- uk: model/uk.py's examples, both sides official. uk-rebuilt: model/lex.py's (before-text rebuilt from the law now)
  for the units model/uk.py lacks. Every example of an instrument eval/uk_heldout.py holds out is left out, whatever
  its chain.
- silver: the checked Indian replays (decision 6); none may come from a law IndiaAmend-200 tests (decision 5).
- synthetic: model/synthetic.py's template half; the paraphrase half waits for T26.

A twentieth of the instruments, by a hash other than the held-out set's, is validation; a synthetic example is its
own instrument.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "eval"), str(ROOT / "model")]
from sanshodhan import messages  # noqa: E402
from uk_heldout import held_out  # noqa: E402


def rows(name):
    return [json.loads(line) for line in (ROOT / "out" / "examples" / name).read_text(encoding="utf-8").splitlines()]


def validation(key):
    return hashlib.sha256(f"validation:{key}".encode()).digest()[0] < 13


def sources():
    """{source: [(instrument, example)]}."""
    official = rows("uk-versions.jsonl")
    seen = {(r["act"], r["section"], r["law"]) for r in official}
    rebuilt = [r for r in rows("uk.jsonl") if (r["act"], r["section"], r["law"]) not in seen]
    silver = [r for name in ("ibc", "arbitration", "pocso") for r in rows(f"{name}.jsonl")]
    tested = {a.split("/")[0] for a in json.loads((ROOT / "eval" / "indiaamend-200.json").read_text(encoding="utf-8"))["acts"]}
    if clash := {r["law"] for r in silver} & tested:
        sys.exit(f"silver from {sorted(clash)}, which IndiaAmend-200 tests: keep its amending Acts out first (decision 5)")
    return {"uk": [(r["act"], r) for r in official if not held_out(r["act"])],
            "uk-rebuilt": [(r["act"], r) for r in rebuilt if not held_out(r["act"])],
            "silver": [(f"{r['law']}/{r['act']}", r) for r in silver],
            "synthetic": [(r["input"], r) for r in rows("synthetic.jsonl") if r["half"] == "template"]}


def main(out):
    Path(out).mkdir(parents=True, exist_ok=True)
    for name, items in sources().items():
        split = {"train": [], "val": []}
        for key, r in items:
            split["val" if validation(key) else "train"].append(
                {"prompt": messages(r["input"]), "completion": [{"role": "assistant", "content": r["output"]}]})
        for part, records in split.items():
            text = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in records)
            Path(out, f"{name}.{part}.jsonl").write_text(text, encoding="utf-8", newline="\n")
        n = sorted(len(r["input"]) + len(r["output"]) for _, r in items)
        print(f"{name}: {len(split['train']):,} train, {len(split['val']):,} validation, from {len({k for k, _ in items}):,}"
              f" instruments; characters median {n[len(n) // 2]:,}, 99th percentile {n[int(len(n) * .99)]:,}, most {n[-1]:,}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
