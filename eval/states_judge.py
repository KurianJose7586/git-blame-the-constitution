"""The state test's count, and the sheet its judge reads (notes/state-test.md).

    uv run eval/states_judge.py sheet RULES.jsonl MODEL.jsonl   # answers that differ from the official copy, unnamed
    uv run eval/states_judge.py count RULES.jsonl MODEL.jsonl   # with eval/state-test-judged.json: the result

The files are eval/run.py's --save. The sheet goes to out/states/sheet.txt; equal answers from both systems are one
entry, and nothing says which system gave an entry. A judgement is {key: [verdict, reason]}, the verdict "right", "wrong" or "copy".
"""
import difflib
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
import states  # noqa: E402
from run import applied  # noqa: E402
from baseline import baseline  # noqa: E402

JUDGED = ROOT / "eval" / "state-test-judged.json"


def read(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def outcome(item, output, rules):
    """("rejected" | "right" | the judge's key, the law it gives)."""
    if rules and baseline(item["input"].split("\n---\n", 1)[0].split("\n", 1)[1])[1]:
        return "rejected", None  # it says which instructions it couldn't read
    try:
        got, ops = applied(item["before"], output)
    except ValueError:
        return "rejected", None
    if not ops:
        return "rejected", None  # no change proposed: nothing that looks fine
    if got.keys() == item["after"].keys() and all(states.same(got[p], item["after"][p]) for p in got):
        return "right", got
    text = json.dumps([item["id"], {p: states.plain(t) + "".join(filter(str.isdigit, t)) for p, t in sorted(got.items())}])
    return hashlib.sha256(text.encode()).hexdigest()[:8], got


def main(mode, rules, model):
    items = {i["id"]: i for i in read(ROOT / "out" / "states" / "test.jsonl")}
    answers = {"rules": read(rules), "model": read(model)}
    results, sheet = {}, {}
    for name, rows in answers.items():
        for r in rows:
            i = items[r["id"]]
            results[name, r["id"]], got = outcome(i, r["got"], name == "rules")
            if got and results[name, r["id"]] != "right":
                sheet[results[name, r["id"]]] = i, got
    if mode == "sheet":
        out = []
        for key, (i, got) in sorted(sheet.items()):
            out.append(f"\n{'=' * 100}\n{key}  {i['id']}\n{i['input'].split(chr(10) + '---' + chr(10))[0]}\n")
            for p in sorted(got.keys() | i["after"].keys()):
                a, b = got.get(p, "").split(), i["after"].get(p, "").split()
                for tag, x, y, u, v in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
                    if tag != "equal" and not states.same(" ".join(a[x:y]), " ".join(b[u:v])):
                        out.append(f"  {p.split('/')[-1]}: ...{' '.join(a[max(0, x - 6):x])} "
                                   f"[ANSWER {' '.join(a[x:y])[:400]}] [COPY {' '.join(b[u:v])[:400]}] {' '.join(a[y:y + 4])}...")
        (ROOT / "out" / "states" / "sheet.txt").write_text("\n".join(out), encoding="utf-8")
        print(len(sheet), "to judge")
        return
    judged = json.loads(JUDGED.read_text(encoding="utf-8"))
    final = {k: judged[v][0] if v not in ("rejected", "right") else v for k, v in results.items()}
    drop = {i for (_, i), v in final.items() if v == "copy"}
    print(f"copy at fault, left out: {len(drop)}\n\n| system | law | items | right | rejected | wrong but looks fine |\n|---|---|---|---|---|---|")
    for name in answers:
        for state in ("Karnataka", "Central", "all"):
            c = Counter(v for (n, i), v in final.items() if n == name and i not in drop and state in (items[i]["state"], "all"))
            total = sum(c.values())
            print(f"| {name} | {state} | {total} | " + " | ".join(f"{c[k]} ({100 * c[k] / total:.1f}%)" for k in ("right", "rejected", "wrong")) + " |")
    both = [i for i in items if i not in drop and results["rules", i] == results["model", i] != "rejected"]
    agree = Counter(final["model", i] for i in both)
    print("\nboth apply and agree:", len(both), dict(agree))


if __name__ == "__main__":
    main(*sys.argv[1:])
