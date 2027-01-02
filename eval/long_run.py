"""One law through all its amending Acts, each provision applied to the law the system itself left (notes/state-test.md):
do errors pile up?

    python eval/long_run.py SYSTEM out/states/long.json "Land Revenue" --save FILE.json     # a system as eval/run.py's

A provision whose answer is rejected goes to a person: the sections it touches are taken from the official copy after
that Act, and later provisions of the same Act on those sections are theirs too. At the end each section any provision
touched is compared with the last official copy, letters and figures only.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import applied, load_system  # noqa: E402  (puts engine/ and model/ on the path)
from baseline import baseline  # noqa: E402
import states  # noqa: E402
from examples import example  # noqa: E402
from ops import file_id  # noqa: E402
from states_items import touched  # noqa: E402


def rules(source):
    """The rules as a person meets them (eval/long_run.py:rules): instructions they report they couldn't read reject
    the answer, where eval/run.py's regex keeps the rest of it."""
    ops, misses = baseline(source.split("\n---\n", 1)[0].split("\n", 1)[1])
    return f"{len(misses)} instructions not read" if misses or not ops else json.dumps(ops, ensure_ascii=False)


def run(system, law):
    now, log, ever = dict(law["base"]), [], set()
    for act in law["acts"]:
        after, by_hand = act["after"], set()
        for number, heading, text in act["provisions"]:
            ids = {file_id(p): p for p in {**now, **after}}
            keep = touched(heading, text, ids)
            ever |= keep
            row = {"act": act["act"], "section": number, "files": sorted(keep)}
            log.append(row)
            if keep and keep <= by_hand:
                row["outcome"] = "by hand with an earlier one"
                continue
            row["got"] = system(example(now, heading, text, [])[0])
            try:
                now, _ = applied(now, row["got"])
                row["outcome"] = "applied"
            except ValueError as e:
                row["outcome"], row["error"] = "rejected", str(e)[:200]
                by_hand |= keep
                for p in keep:
                    now.pop(p, None)
                    if p in after:
                        now[p] = after[p]
    last = law["acts"][-1]["after"]
    return {"log": log, "sections": {p: {"same": states.same(now.get(p, ""), last.get(p, "")), "got": now.get(p), "official": last.get(p)}
                                     for p in sorted(ever)}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("system")
    parser.add_argument("laws")
    parser.add_argument("law")
    parser.add_argument("--save", required=True)
    args = parser.parse_args()
    out = run(load_system(args.system), json.loads(Path(args.laws).read_text(encoding="utf-8"))[args.law])
    Path(args.save).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    outcomes = [r["outcome"] for r in out["log"]]
    print(args.law, {o: outcomes.count(o) for o in sorted(set(outcomes))}, "sections the same at the end:",
          sum(s["same"] for s in out["sections"].values()), "of", len(out["sections"]))
