"""The Gazette watcher (DELIVERABLES.md 5): find new Acts, and draft the change to each law we publish.

    uv run watcher/watch.py SEEN OUT                  # what PRS India lists that SEEN doesn't
    uv run watcher/watch.py SEEN OUT ACT.pdf TITLE    # an Act by hand, its Gazette PDF or text; fetches nothing

SEEN is a text file of the Acts already read, a PDF's path a line; the Acts read now are added to it. On the first run,
with no SEEN, the Acts listed are taken as read. OUT, a new folder, gets a folder ACT/LAW for each law in history/
that an Act amends, with edits.json, report.md (what `amend apply` writes) and changes.diff: a proposal for a person to
check, never applied by itself.

The list is PRS Legislative Research's (prsindia.org/acts/parliament, CC BY 4.0). It takes one request a day, and one
more per new Act, 10 seconds apart as its robots.txt asks. India Code and the e-Gazette aren't fetched: no permission
yet. If the page can't be fetched, or lists no Acts, or an Act can't be read, the exit code is 1, and GitHub mails the
repository's owner. A site that refuses is left alone: put the PDF in by hand.
"""
import difflib
import json
import re
import sys
import tempfile
import time
from html import unescape
from pathlib import Path
from urllib.parse import quote, urljoin
from urllib.request import Request, urlopen

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from amend.cli import INSTRUCTION, amend, read, report  # noqa: E402

LIST = "https://prsindia.org/acts/parliament"
ACT = re.compile(r'<a href="(/files/bills_acts/acts_parliament/\d{4}/[^"]+)"[^>]*>\s*([^<]+?)\s*</a>')


def fetch(url):
    time.sleep(10)
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; act-watcher)"}), timeout=60) as r:
        return r.read()


def listed(page):
    """{the PDF's path: the Act's title}, as listed."""
    return {unescape(path): " ".join(unescape(title).split()) for path, title in ACT.findall(page)}


def about(law, act, text):
    """The part of an Act's text that amends a law: all of it for the law's own amending Act, the sub-sections that name
    the law for another Act, None if it only cites the law or doesn't name it."""
    name = law.removeprefix("The ").removesuffix(" of India")  # "Right to Information Act, 2005", "Constitution"
    own = re.sub(r",? ?(Act)?,? \d{4}$", "", name)
    if re.match(rf"(?:The )?{re.escape(own)} \([^)]*Amendment\)", act, re.I):
        return text
    if own == name:  # the Constitution, which every Act may cite and only its own amending Acts amend
        return None
    lines = " ".join(text.split())
    parts = re.split(r"(?=\(\d+\) In )|(?= \d+\. [A-Z][^.]{3,150}\.—)", lines)
    parts = [p.strip() for p in parts if re.search(rf"\b{re.escape(name)}", p) and INSTRUCTION.search(p)]
    if not parts:
        return None
    return "BE it enacted\n" + "\n".join(  # each part as a section, the shape amend() reads
        f"{n}. {act}.—" + re.sub(r"^(?:\(\d+\)|\d+\. [^—]*—)\s*", "", p) for n, p in enumerate(parts, 1))


def propose(act, pdf, out):
    """Write a proposal for each law the Act amends; what a person has to look at because no proposal covers it."""
    text, doubts = read(pdf)
    if len(text.split()) < 50:
        return ["no readable text: a scan?"]
    missed = []
    for history in sorted((ROOT / "history").glob("*.yaml")):
        law = yaml.safe_load(history.read_text(encoding="utf-8"))
        part = about(law["title"], act, text)
        if part is None:
            if law["title"].removeprefix("The ") in " ".join(text.split()) and law["law"] != "constitution":
                missed.append(f"names {law['title']}, with no amendment found")
            continue
        before = {}  # the law today: the last text of each file in its history
        for sec in (sec for a in law["amendments"] for sec in a["sections"]):
            before |= sec["files"]
        before = {p: t.rstrip("\n") + "\n" for p, t in before.items() if t is not None}
        try:
            after, records, skipped = amend(before, part)
        except ValueError as e:
            missed.append(f"{law['title']}: {e}")
            continue
        if not records:
            missed.append(f"{law['title']}: no amending provision found")
            continue
        folder = out / re.sub(r"[^a-z0-9]+", "-", act.lower()).strip("-") / law["law"]
        folder.mkdir(parents=True)
        diff = [line for p in sorted(before.keys() | after.keys()) for line in difflib.unified_diff(
            before.get(p, "").splitlines(), after.get(p, "").splitlines(), f"a/{p}", f"b/{p}", lineterm="")]
        for name, said in (("edits.json", json.dumps(records, indent=1, ensure_ascii=False)), ("changes.diff", "\n".join(diff)),
                           ("report.md", report(law["title"], act, records, skipped, doubts))):
            (folder / name).write_text(said.rstrip("\n") + "\n", encoding="utf-8", newline="\n")
        print(f"proposed: {folder}")
    return missed


def main(seen, out, pdf=None, title=None):
    seen, out = Path(seen), Path(out)
    if pdf:
        problems = propose(title, pdf, out)
        print("\n".join(f"look: {title}: {p}" for p in problems))
        return bool(problems)
    acts = listed(fetch(LIST).decode("utf-8"))
    if not acts:
        print(f"{LIST} lists no Acts: its layout has changed")
        return 1
    if not seen.exists():
        seen.write_text("".join(f"{p}\n" for p in acts), encoding="utf-8", newline="\n")
        print(f"first run: {len(acts)} Acts taken as read")
        return 0
    known, failed = set(seen.read_text(encoding="utf-8").splitlines()), False
    for path, act in acts.items():
        if path in known:
            continue
        print(f"new: {act}")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                pdf = Path(tmp) / "act.pdf"
                pdf.write_bytes(fetch(urljoin(LIST, quote(path, safe="/%"))))
                problems = propose(act, pdf, out)
        except OSError as e:  # not fetched, so not marked as read: tomorrow's run tries again
            print(f"look: {act}: {e}")
            failed = True
            continue
        except Exception as e:  # a PDF that can't be read: say so once, and go on to the next Act
            problems = [f"not read: {type(e).__name__}: {e}"]
        print("".join(f"look: {act}: {p}\n" for p in problems), end="")
        failed |= bool(problems)
        with seen.open("a", encoding="utf-8", newline="\n") as f:
            f.write(path + "\n")
    return failed


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5):
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
