"""The state test's items and long runs (notes/state-test.md), from the files notes/state-test-files.csv lists and the
rebuilt central Acts in silver/. They hold Karnataka's texts, which its site lets nobody republish without asking, so
they stay in out/states/; eval/state-test.json holds their IDs and hashes, nothing of the texts.

    uv run eval/states_items.py          # build, and write the manifest
    uv run eval/states_items.py --check  # build, and compare with the manifest that is committed

An item is one provision of an amending Act, with the law in the copy before the Act and the copy after it. What is
left out is decided by the texts alone, before any system answers, and counted.
"""
import collections
import difflib
import hashlib
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "eval"), str(ROOT / "engine"), str(ROOT / "model")]
import states  # noqa: E402
from examples import example, named  # noqa: E402
from ops import file_id  # noqa: E402

OUT, MANIFEST = ROOT / "out" / "states", ROOT / "eval" / "state-test.json"
KARNATAKA = {  # the title in the state's index: the words that name the law in an amending Act
    "Land Revenue Act, 1964 (K": "Land Revenue", "Municipal Corporations Act": "Municipal Corporations", "Gram Swaraj": "Panchayat Raj",
    "Stamp Act": "Stamp", "Municipalities Act": "Municipalities", "Motor Vehicles Tax": "Motor Vehicles Taxation",
    "Bruhat Bengaluru": "Mahanagara Palike", "Agricultural Produce": "Agricultural Produce", "Town and Country": "Town and Country",
    "Police Act": "Police"}
CENTRAL = [("code-of-criminal-procedure", "criminal-procedure", "Act 25 of 2005"), ("human-rights-act", "human-rights", "Act 43 of 2006"),
           ("electricity-act", "electricity", "Act 26 of 2007"), ("unlawful-activities-act", "unlawful", "Act 35 of 2008"),
           ("drugs-and-cosmetics-act", "drugs", "Act 26 of 2008"), ("money-laundering-act", "money-laundering", "Act 21 of 2009")]
LONG = "Land Revenue", "Municipal Corporations", "Municipalities"  # the laws amended most often whose copies read whole


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def changed(before, after):
    return {p for p in before.keys() | after.keys() if not states.same(before.get(p, ""), after.get(p, ""))}


def unexplained(item, text):
    """Whether the later copy shows a change the provision's words don't account for: another change, a misprint, or
    a page one of the copies lost."""
    said = "".join(words(text))
    replaces = re.search(r"for (?:clause|sub-?section|section|sub-?clause|the (?:proviso|explanation)|item)|omitted|deleted", text, re.I)
    for p in changed(item["before"], item["after"]):
        if p not in item["after"] and not re.search(r"omitted|deleted", text, re.I):
            return True
        a, b = words(item["before"].get(p, "")), words(item["after"].get(p, ""))
        for tag, x, y, u, v in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if tag == "equal" or "".join(a[x:y]) == "".join(b[u:v]) or p not in item["after"]:
                continue
            if any(w not in said for w in b[u:v]) or (not replaces and any(w not in said for w in a[x:y])):
                return True
    return False


def item(state, law, act, number, heading, text, before, after, keep):
    source, _, targets, _, _ = example(before, heading, text, [])
    return {"id": f"{law}/{act} s.{number}", "state": state, "law": law, "act": act, "section": number, "input": source,
            "output": None, "targets": targets, "before": {p: before[p] for p in sorted(keep) if p in before},
            "after": {p: after[p] for p in sorted(keep) if p in after}, "instructions": len(states.INSTRUCTS.findall(text))}


def read_law(path):
    return states.law((ROOT / path).read_text(encoding="utf-8"))


def steps(files):
    """(law, act, the law before, after, its provisions [(number, heading, text)]) for each Karnataka amending Act."""
    index, amending = load("ka_acts.json"), load("ka_amending.json")
    read = lambda url: Path(ROOT / files[url]["text"]).read_text(encoding="utf-8")  # noqa: E731
    copies = [r["text"] for r in files.values() if r["source"] == "Karnataka" and r["role"] != "amending Act"]
    with ProcessPoolExecutor(2) as pool:
        law = dict(zip(copies, pool.map(read_law, copies)))
    for title, name in KARNATAKA.items():
        act = next(a for a in index if title in a["title"] and a["later"])
        base = act["url"] if name != "Land Revenue" else next(
            a["url"] for a in index if a["title"].startswith("Land Revenue Act, 1964, (12"))
        before = law[files[base]["text"]]
        for year, number, url in sorted(a for a in act["later"] if a[0] >= 2021):
            if url == base:
                continue
            after, provisions, current = law[files[url]["text"]], [], False
            for n, heading, text in states.ka_changes(read(amending[f"{number}/{year}"][1])):
                current = states.about(text, name, current)
                if current and states.INSTRUCTS.search(text):
                    provisions += [(n + (f".{i + 1}" if i else ""), h, t) for i, (h, t) in enumerate(states.split(heading, text))]
            yield name, f"{number}/{year}", before, after, provisions
            before = after


def touched(heading, text, ids):
    """The files a provision names or quotes as new, of those in ids."""
    new = {"s." + re.sub(r"[\s-]", "", n) for n in re.findall(r"[“\"]\s*(\d{1,3}\s?-?\s?[A-Z]{1,3})\s?\.", text)
           + re.findall(r"\n(\d{1,3}-?[A-Z]{1,3})\.\s", text)}
    return {ids[i] for i in (named(text) or named(heading)) | new if i in ids}


def karnataka(files, out, why, long):
    for name, act, before, after, provisions in steps(files):
        if name in LONG:
            run = long.setdefault(name, {"base": before, "acts": []})
            run["acts"].append({"act": act, "provisions": provisions, "after": after})
        ids, diff = {file_id(p): p for p in {**before, **after}}, changed(before, after)
        found = [(n, h, t, touched(h, t, ids)) for n, h, t in provisions]
        count = collections.Counter(p for *_, keep in found for p in keep & diff)
        for n, h, t, keep in found:
            if not keep:
                why["names no section we read (Schedules, mostly)"] += 1
            elif not keep & diff:
                why["the later copy doesn't show the change"] += 1
            elif any(count[p] > 1 for p in keep & diff):
                why["two provisions of the Act change one section"] += 1
            else:
                out.append((item("Karnataka", name, act, n, h, t, before, after, keep), t))


def central(files, out, why):
    for law, title, act in CENTRAL:
        silver = json.loads((ROOT / "silver" / f"{law}.json").read_text(encoding="utf-8"))

        def at(commit):
            last = {f["path"]: [v for v in f["versions"] if v["commit"] <= commit][-1:] for f in silver["files"]}
            return {p: v[0]["text"] for p, v in last.items() if v and v[0]["text"]}
        text = next(r["text"] for r in files.values() if r["source"].startswith("Central") and title in r["title"])
        for n, h, t in states.ka_changes(Path(ROOT / text).read_text(encoding="utf-8")):
            t = re.sub(r"\s(?:\d+\.\s)?[@%!]\s.*$", "", t, flags=re.S)  # PRS's stray marks, and the next heading after them
            if not states.INSTRUCTS.search(t):
                continue
            commits = [i for i, c in enumerate(silver["commits"]) if c["act"] == act and re.match(rf"{n}\b", str(c["section"] or ""))]
            if not commits:
                why["central: our history credits it with nothing"] += 1
                continue
            before, after = at(min(commits) - 1), at(max(commits))
            ids, diff = {file_id(p): p for p in {**before, **after}}, {p for p in changed(before, after) if "README" not in p}
            if not diff or len(commits) != max(commits) - min(commits) + 1:
                why["central: no change, or mixed with others"] += 1
            elif any("not recorded" in before.get(p, "") for p in diff):
                why["central: the old words aren't recorded"] += 1
            else:
                keep = diff | {ids[i] for i in named(t) | named(h) if i in ids}
                out.append((item("Central", law, act[4:].replace(" of ", "/"), n, h, t, before, after, keep), t))


def main():
    files = {r["url"]: r for r in load("survey.json")}
    for r in files.values():
        r["text"] = (r.get("text") or "").replace("\\", "/")
    found, why, long = [], collections.Counter(), {}
    karnataka(files, found, why, long)
    central(files, found, why)
    items = [i for i, text in found if not unexplained(i, text)]
    why["the later copy shows something the provision doesn't explain"] = len(found) - len(items)
    assert len({i["id"] for i in items}) == len(items)
    lines = [json.dumps(i, ensure_ascii=False) for i in items]
    (OUT / "test.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (OUT / "long.json").write_text(json.dumps(long, ensure_ascii=False), encoding="utf-8", newline="\n")
    digest = lambda text: hashlib.sha256(text.encode()).hexdigest()[:16]  # noqa: E731
    manifest = {"items": {i["id"]: digest(line) for i, line in zip(items, lines)},
                "instructions": sum(i["instructions"] for i in items), "left_out": dict(sorted(why.items())),
                "long": {n: {"acts": [a["act"] for a in r["acts"]], "provisions": sum(len(a["provisions"]) for a in r["acts"]),
                             "sha256": digest(json.dumps(r, ensure_ascii=False))} for n, r in long.items()}}
    if "--check" in sys.argv:
        assert manifest == json.loads(MANIFEST.read_text(encoding="utf-8")), "not the committed test"
        print("the same test")
    else:
        MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(len(items), "items,", manifest["instructions"], "instructions", dict(collections.Counter(i["state"] for i in items)))
    print(manifest["left_out"], manifest["long"], sep="\n")


if __name__ == "__main__":
    main()
