import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval"))
import json  # noqa: E402

import long_run  # noqa: E402
import states  # noqa: E402

COPY = """ARRANGEMENT OF SECTIONS
1. Short title.
2. Grant of land.
3. Fees.
4. Rules.
THE MADE-UP LAND ACT
1. Short title.- This Act may be called the Made-up Land Act, 1970, and it extends to the whole of the State of Nowhere, and comes into force at once, in every part of it there is.
2. Grant of land.- (1) The Collector may grant land to 1[any person]1 who asks. (2) xxx
1. Substituted by Act 5 of 1990 w.e.f. 1.4.1990.
1[3. Fees.- The fee shall be ten rupees.]1
4. x x x
""".replace("\n", "\n\n")
ACT = """KARNATAKA ACT NO. 1 OF 2020
Be it enacted by the State Legislature as follows:-
1. Short title.- (1) This Act may be called the Made-up Land (Amendment) Act, 2020.
2. Amendment of section 3.- In section 3 of the Made-up Land Act, 1970, for the words "ten rupees", the words "twenty rupees" shall be substituted.
By Order and in the name of the Governor
""".replace("\n", "\n\n")


def test_reads_a_copy_and_an_amending_act():
    law = states.law(COPY)
    assert sorted(law) == ["section-001.md", "section-002.md", "section-003.md"]  # 4 is omitted
    assert "any person who asks" in law["section-002.md"] and "xxx" not in law["section-002.md"]
    assert "Substituted" not in "".join(law.values())
    (_, _, first), (number, heading, text) = states.ka_changes(ACT)
    assert (number, heading) == ("2", "Amendment of section 3") and states.INSTRUCTS.search(text) and not states.INSTRUCTS.search(first)


def test_long_run_carries_results_on_and_hands_over_rejections():
    law = states.law(COPY)
    after = {**law, "section-003.md": law["section-003.md"].replace("ten", "twenty")}
    later = {**after, "section-003.md": after["section-003.md"].replace("twenty", "thirty")}
    provision = lambda a, b: ["2", "Amendment of section 3", f"In section 3, for the words “{a}”, the words “{b}” shall be substituted."]  # noqa: E731
    acts = {"base": law, "acts": [{"act": "1", "provisions": [provision("ten", "twenty")], "after": after},
                                  {"act": "2", "provisions": [provision("twenty", "thirty")], "after": later}]}
    answer = lambda source: json.dumps([{"op": "SUBSTITUTE_WORDS", "target": "s.3", "old": "twenty", "new": "thirty"}]) if "“thirty”" in source else "no"  # noqa: E731
    out = long_run.run(answer, acts)
    assert [r["outcome"] for r in out["log"]] == ["rejected", "applied"] and out["sections"]["section-003.md"]["same"]
