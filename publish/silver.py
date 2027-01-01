"""Export rebuilt (silver) histories to the reader's JSON, with what the reader must be told about them.

    uv run publish/silver.py reader/data out/constitution-silver.yaml out/acts/*.yaml
    uv run publish/silver.py reader/data   (only lists the laws already there)

These come from a consolidated copy's footnotes (engine/rebuild.py), so beside contract 4 each law says so:
`rebuilt`, `upto` (the newest change in the copy: anything later is missing), `gaps` (passages whose earlier words no
footnote quotes) and `ended`, if the whole Act has been repealed, and `warn`, a fault we know of. Each version has `from`, the day to read it from:
its in-force date, or the day its change was placed at when the footnote gives none. In a file these never run
backwards. A change that wasn't in force when the copy was made has no `from`.
"""
import json
import re
import sys
from pathlib import Path

import yaml

from export import list_laws

GAP = re.compile(r"\[before [^\]\n]*: not quoted in the footnote\]")
PENDING = re.compile(r"(?:yet )?to be notified", re.I)
ORDER = re.compile(r"^(?:ORDER ([IVXL]+)(?:-?([A-Z]))?|APPENDIX ([A-H]))\b(.*)$")
BNS = {"on": "2024-07-01", "by": "the Bharatiya Nyaya Sanhita, 2023"}
# Whole Acts that have been repealed. Sources: notes/results.md, "Every law in the reader".
ENDED = {
    "penal-code": BNS,
    "code-of-criminal-procedure": {**BNS, "by": "the Bharatiya Nagarik Suraksha Sanhita, 2023"},
    "evidence-act": {**BNS, "by": "the Bharatiya Sakshya Adhiniyam, 2023"},
    "consumer-protection-act-1986": {"on": "2020-07-20", "by": "the Consumer Protection Act, 2019"},
    "factories-act": {"on": "2025-11-21", "by": "the Occupational Safety, Health and Working Conditions Code, 2020"},
    "industrial-disputes-act": {"on": "2025-11-21", "by": "the Industrial Relations Code, 2020"},
    "payment-of-wages-act": {"on": "2025-11-21", "by": "the Code on Wages, 2019"},
    "rural-employment-act": {"on": "2026-07-01", "by": "the Viksit Bharat – Guarantee for Rozgar and Ajeevika Mission (Gramin) Act, 2025"},
}
# What we know is missing from, or wrong in, a copy.
WARN = {
    "benami-act": "An amending Act rewrote this law from 1 November 2016. This copy is older than that.",
    "code-of-civil-procedure": "The 2015 changes for commercial disputes, such as Order XIIIA, appear here as if they were in the original.",
    "prevention-of-corruption-act": "An Act of 2018 changed the main offences. This copy is older than that.",
    "sc-st-atrocities-act": "An Act of 2018 added section 18A. This copy is older than that.",
    "telegraph-act": "The Telecommunications Act, 2023 is meant to replace this Act. We couldn't confirm whether it has yet.",
}


def roman(s):
    n = [dict(I=1, V=5, X=10, L=50)[c] for c in s]
    return sum(-a if a < b else a for a, b in zip(n, n[1:] + [0]))


def orders(text):
    """The Civil Procedure Code's First Schedule is 800 KB: {path: text}, a file for each Order and Appendix, without
    the contents list printed before it."""
    parts, name = {}, None
    lines = text.split("\n")
    for line in lines[max(n for n, l in enumerate(lines) if "THE FIRST SCHEDULE" in l):]:
        if m := ORDER.match(line):
            number, letter, appendix, rest = m.groups()
            name = f"appendix-{appendix.lower()}.md" if appendix else f"order-{roman(number):02d}{(letter or '').lower()}.md"
            title = f"Appendix {appendix}" if appendix else f"Order {number}{letter or ''}"
            assert name not in parts, name
            parts[name] = [f"# {title}", ""]
            line = rest.strip()
        if name:
            parts[name].append(line)
    return {f"first-schedule/{path}": re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n" for path, lines in parts.items()}


def gold(data):
    """Where a history checked by hand covers the same change, its words and dates win over the footnotes'."""
    path = Path(__file__).resolve().parents[1] / "history" / f"{data['law']}.yaml"
    if not path.exists():
        return
    history = yaml.safe_load(path.read_text(encoding="utf-8"))
    at = {(c["act"], c["section"]): i for i, c in enumerate(data["commits"])}
    files = {f["path"]: {v["commit"]: v for v in f["versions"]} for f in data["files"]}
    for act in history["amendments"]:
        for sec in act["sections"]:
            i = at[act["act"], None if sec["section"] is None else str(sec["section"])]
            data["commits"][i] |= {"enacted": str(act["enacted"]), "source": act["source"]} | ({"footnote": False} if sec.get("text") else {}) | {
                k: v for k, v in (("gazette", act.get("gazette")), ("text", (sec.get("text") or "").strip())) if v}
            for path, text in sec["files"].items():
                files[path][i]["text"] = text


def export(history, out):
    law, commits, versions = history["law"], [], {}
    for n, act in enumerate(history["amendments"]):
        for sec in act["sections"]:
            notes = "\n".join(sec.get("footnotes", []))
            pending = bool(n and not sec.get("in_force") and PENDING.search(notes))
            # an Act's first entry is dated by its assent: when each section came into force isn't in the copy
            known = sec.get("in_force") if n or law == "constitution" else None
            placed = None if pending else str(sec.get("in_force") or act.get("placed") or act["enacted"])
            commits.append({
                "act": act["act"], "instrument": "notification" if act["act"].startswith("Notification") else None,
                "section": sec.get("section"), "enacted": act.get("enacted") and str(act["enacted"]),
                "in_force": known and str(known), "placed": placed, "retrospective": bool(sec.get("retrospective")),
                "source": act["source"], "text": notes or None, "footnote": True,
            })
            files = dict(sec["files"])
            if law == "code-of-civil-procedure" and files.get("schedule-1.md"):
                files |= orders(files.pop("schedule-1.md"))
            for path, text in files.items():
                text = text and GAP.sub("[earlier words not recorded]", text)
                vs = versions.setdefault(path, [])
                if vs and vs[-1]["text"] == text:
                    continue
                last = max((v["from"] for v in vs if v["from"]), default="")
                vs.append({"commit": len(commits) - 1, "text": text, "from": placed and max(placed, last)})
    used = sorted({v["commit"] for vs in versions.values() for v in vs})
    at = {c: i for i, c in enumerate(used)}
    for vs in versions.values():
        for v in vs:
            v["commit"] = at[v["commit"]]
    commits = [commits[c] for c in used]
    data = {
        "version": 1, "law": law, "title": history["title"], "official": history["official"], "rebuilt": True,
        "upto": max((c["in_force"] or "" for c in commits[1:]), default="") or commits[0]["enacted"], "ended": ENDED.get(law), "warn": WARN.get(law),
        "gaps": sum("[earlier words not recorded]" in (v["text"] or "") for vs in versions.values() for v in vs),
        "commits": commits, "files": [{"path": p, "versions": vs} for p, vs in sorted(versions.items())],
    }
    gold(data)
    out = Path(out) / f"{law}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for path in sys.argv[2:]:
        print(export(yaml.load(Path(path).read_text(encoding="utf-8"), getattr(yaml, "CSafeLoader", yaml.SafeLoader)), sys.argv[1]))
    list_laws(Path(sys.argv[1]))
