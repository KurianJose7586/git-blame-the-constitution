"""The UK held-out set (M2.md T22 and T24, decision 5): a tenth of the amending instruments, by a hash of their IDs,
never trained on.

    uv run eval/uk_heldout.py out/examples/uk-versions.jsonl out/examples/uk.jsonl

Writes eval/uk-heldout.json (committed: the rule, the instruments it holds out, the items' count and hash) and
out/examples/uk-heldout.jsonl (local: it holds Act text). The items are the held-out instruments' examples from
model/uk.py that make a whole step alone (chain [1, 1]), so both sides are official, each with "kind", the operations
it uses, to score by. Training drops every example of a held-out instrument, from model/uk.py's file or
model/lex.py's, whatever its chain.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def held_out(act):
    """About a tenth of instruments (26 in 256), the same whatever else is in the data."""
    return hashlib.sha256(act.encode()).digest()[0] < 26


def main(versions, rebuilt, out="out/examples/uk-heldout.jsonl"):
    rows = [json.loads(line) for line in Path(versions).read_text(encoding="utf-8").splitlines()]
    acts = {r["act"] for r in rows} | {json.loads(line)["act"] for line in Path(rebuilt).read_text(encoding="utf-8").splitlines()}
    kept = [{**r, "kind": "+".join(sorted({op["op"] for op in json.loads(r["output"])}))}
            for r in rows if held_out(r["act"]) and r["chain"] == [1, 1]]
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept)
    Path(out).write_text(text, encoding="utf-8", newline="\n")
    manifest = {"rule": "sha256(amending instrument's ID)[0] < 26", "instruments": sorted(a for a in acts if held_out(a)),
                "of": len(acts), "items": len(kept), "sha256": hashlib.sha256(text.encode()).hexdigest()}
    (ROOT / "eval" / "uk-heldout.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(manifest['instruments'])} of {len(acts)} instruments held out; {len(kept)} items in {out}")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
