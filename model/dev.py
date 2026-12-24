"""The Indian development set, for choices that must not be made on IndiaAmend-200 (M2.md T27): provisions no model
trained on, from Acts IndiaAmend-200 does not test.

    uv run model/dev.py out/dev/indian-dev.jsonl    # after model/build-silver.sh

- The IBC's 2026 amending Act, against the Code as the replay leaves it in 2021. No consolidation checks it, so its
  gold is the regex baseline's, where the baseline applied ("2026 applied"); elsewhere ("2026 partly", "2026 failed")
  there is none, and only `valid` means anything.
- The unchecked provisions of the IBC, Arbitration and POCSO replays ("unchecked"), the baseline's gold again.
"""
import contextlib
import io
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "engine"), str(ROOT / "model")]
from examples import build, example, touchable  # noqa: E402

G = ROOT / "out" / "ibc" / "g"
ACTS = ["2018-01-18-amendment-act-2017", "2018-08-17-second-amendment-act-2018", "2019-08-06-amendment-act-2019",
        "2020-03-13-amendment-act-2020", "2020-09-23-second-amendment-act-2020", "2021-08-12-amendment-act-2021",
        "2026-04-06-amendment-act-2026"]


def main(out):
    kept, rows = [], []
    with contextlib.redirect_stdout(io.StringIO()):
        build(str(ROOT / "out" / "ibc" / "code-2016"), [str(G / f"{a}.txt") for a in ACTS], "ibc", kept=kept)
    for k in kept:
        if k["act"] != ACTS[-1]:
            continue
        source, _, targets, _, _ = example(k["before"], k["heading"], k["text"], [])
        before, after = touchable(k["before"], k["after"], targets)
        rows.append({"law": "ibc", "act": k["act"], "section": k["section"], "stratum": f"2026 {k['outcome']}", "input": source,
                     "output": json.dumps(k["ops"], ensure_ascii=False) if k["outcome"] == "applied" else None,
                     "targets": targets, "before": before, "after": after})
    for name in ("ibc", "arbitration", "pocso"):
        text = (ROOT / "out" / "examples" / f"{name}.unchecked.jsonl").read_text(encoding="utf-8")
        rows += [{**json.loads(line), "stratum": "unchecked"} for line in text.splitlines()]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(f"{out}: {len(rows)} provisions, {dict(Counter(r['stratum'] for r in rows))}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
