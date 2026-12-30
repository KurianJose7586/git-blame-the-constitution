"""amend: apply an amending Act to a law's files, or check a law or its repository.

    amend apply LAW ACT OUT [--only NAME] [--model]
    amend verify REPO
    amend lint LAW

LAW is a folder of a law's files, one per section (a repository of https://github.com/india-law, say). ACT is the
amending Act, a Gazette PDF or its text. OUT, a new folder, gets the amended law in law/, the edit operations in
edits.json and what was and wasn't done in report.md. LAW itself is never changed.

A provision goes in whole or not at all: if one of its instructions isn't understood or doesn't apply, the law is left
as it was and the report says why. The verifier then checks each provision that went in (eval/verify.py), and the
report lists what it doubts. --model asks Sanshodhan for the provisions the rules can't do, from the server at
SANSHODHAN_URL (model/sanshodhan.py); on its test set it got 41% of such provisions right, so each is marked for a
person to check.

verify replays each commit's amending text on the law before it and compares. It says which commits it reproduces,
and which ones break the numbering, leave a quotation open or change a file their text doesn't name.

lint lists a law's references to provisions it doesn't have or to the repealed criminal laws, and gaps and slips in
its numbering (eval/lint.py). A
flag can be the law's own mistake, a provision omitted on purpose, or one lost when the text was parsed.

Exit code: 0 when nothing needs a person, 1 when something does, 2 when it couldn't run.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / "engine").is_dir() else HERE.parent  # installed, the folders are beside this file
sys.path[:0] = [str(ROOT / d) for d in ("engine", "eval", "model", "ingest")]
from baseline import baseline  # noqa: E402
from examples import example, folders, named  # noqa: E402
from lint import lint  # noqa: E402
from ops import EditError, apply, file_id  # noqa: E402
from reconstruct import load, provisions  # noqa: E402
from replay import LEVELS, norm  # noqa: E402
from verify import INSTRUCTION, breaks, problems, unpaired  # noqa: E402


def stop(message):
    print(message, file=sys.stderr)
    raise SystemExit(2)


def read(path):
    """The amending Act's text, and what the reader wasn't sure of."""
    if Path(path).suffix.lower() != ".pdf":
        return Path(path).read_text(encoding="utf-8"), []
    from pdf import PAGE_BREAK, gazetted, scanned
    texts, lost = gazetted(path)
    return PAGE_BREAK.join(texts), [f"a margin note with no place: {n}" for n in lost
                                    if not re.search(r"MGIPM|UPLOADED BY THE", n)] + [  # the press's own lines
        f"page {n} has no readable text" for n in scanned(texts)]


def by_rules(files, heading, text):
    ops, misses = baseline(text)
    if misses or not ops:
        raise EditError("not understood: " + "; ".join(misses or ["no instruction found"]))
    return ops, apply(files, ops)


def by_model(files, heading, text):
    from sanshodhan import system
    answer = system(example(files, heading, text, [])[0])
    try:
        ops = json.loads(answer)
        if not ops or not isinstance(ops, list) or not all(isinstance(op, dict) and isinstance(op.get("target"), str) for op in ops):
            raise ValueError("not a list of operations")
        return ops, apply(files, ops)
    except ValueError as e:  # EditError and JSONDecodeError are both
        raise EditError(f"the model's answer doesn't apply: {e}") from e


def amend(files, act, model=False, only=None):
    """(the law after, a record per provision, the provisions left out). A record's status: applied, check (applied,
    but a person should look), or not applied, with the reasons in its notes."""
    records, skipped = [], []
    for number, heading, text in provisions(act, skipped):
        if only and only not in " ".join(text.split()):
            skipped.append((number, heading))
            continue
        record = {"section": number, "heading": heading, "text": text, "by": "rules", "ops": [], "notes": []}
        after = None
        try:
            record["ops"], after = by_rules(files, heading, text)
        except EditError as e:
            record["notes"].append(str(e))
            if model:
                try:
                    record["ops"], after = by_model(files, heading, text)
                    record["by"] = "model"
                    record["notes"].append("written by the model")
                except EditError as e:
                    record["notes"].append(str(e))
        if after is not None:
            record["notes"] += problems(files, text, record["ops"])
            files = after
        record["status"] = "not applied" if after is None else "check" if record["notes"] else "applied"
        records.append(record)
    return files, records, skipped


def report(law, act, records, skipped, doubts):
    count = lambda s: sum(r["status"] == s for r in records)
    out = [f"# {Path(act).name} on {Path(law).name}", "",
           "Unofficial, and not legal advice. Compare the result with the amending Act before relying on it.", "",
           f"{len(records)} amending provisions: {count('applied')} applied, {count('check')} applied but to be checked, "
           f"{count('not applied')} not applied.", ""]
    for status, title in (("not applied", "Not applied: do these by hand"), ("check", "Applied: check these")):
        if count(status):
            out += [f"## {title}", ""]
            for r in records:
                if r["status"] == status:
                    out += [f"- **s. {r['section']}, {r['heading']}**"] + [f"  - {' '.join(n.split())[:250]}" for n in r["notes"]]
            out.append("")
    if count("not applied"):
        out += ["A provision after one that wasn't applied was applied to the law without it.", ""]
    if doubts:
        out += ["## Reading the Act", ""] + [f"- {d}" for d in doubts] + [""]
    if skipped:
        out += ["## Left out: these amend no text of this law, by their heading or name", ""] + [f"- s. {n}, {h}" for n, h in skipped] + [""]
    if count("applied"):
        out += ["## Applied", ""] + [f"- s. {r['section']}, {r['heading']}: "
                                    + ", ".join(dict.fromkeys(f"{op['op']} {op['target']}" for op in r["ops"])) for r in records if r["status"] == "applied"]
    return "\n".join(out).rstrip() + "\n"


def cmd_apply(a):
    out = Path(a.out)
    if out.exists():
        stop(f"{out} exists; give a new folder")
    files = load(a.law)
    if not any(map(file_id, files)):
        stop(f"{a.law}: no law files (section-001.md, article-015.md, schedule-1.md)")
    if a.model:
        if not os.environ.get("SANSHODHAN_URL"):
            stop("--model needs SANSHODHAN_URL, the address of the server that runs the model")
        os.environ.setdefault("SANSHODHAN_MODEL", "sanshodhan")
        os.environ.setdefault("SANSHODHAN_EXTRA", '{"chat_template_kwargs": {"enable_thinking": false}}')
    text, doubts = read(a.act)
    try:
        after, records, skipped = amend(files, text, a.model, a.only)
    except (ValueError, OSError) as e:  # not an Act's text; no answer from the model's server
        stop(f"{a.act}: {e}")
    if not records:
        stop(f"{a.act}: no amending provision found")
    for p, t in after.items():
        (out / "law" / p).parent.mkdir(parents=True, exist_ok=True)
        (out / "law" / p).write_text(t, encoding="utf-8", newline="\n")
    (out / "edits.json").write_text(json.dumps(records, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    said = report(a.law, a.act, records, skipped, doubts)
    (out / "report.md").write_text(said, encoding="utf-8", newline="\n")
    print(said + f"\nWritten to {out}")
    return bool(doubts) or any(r["status"] != "applied" for r in records)


def history(repo):
    """(subject, message, law before, law after) for each commit of a law's repository, oldest first."""
    def git(*args, **kw):
        return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=repo, capture_output=True, check=True, **kw).stdout
    log = git("log", "--reverse", "--first-parent", "-m", "--no-renames", "--no-abbrev", "--raw",
              "--format=%x01%B%x02").decode("utf-8")
    commits = []
    for entry in log.split("\x01")[1:]:
        message, _, changes = entry.partition("\x02")
        commits.append((message.strip(), re.findall(r"^:\d+ \d+ \w+ (\w+) (\w)\t(.+\.md)$", changes, re.M)))
    blobs = sorted({sha for _, changes in commits for sha, how, _ in changes if how != "D"})
    out, texts, at = git("cat-file", "--batch", input="".join(b + "\n" for b in blobs).encode()), {}, 0
    for sha in blobs:  # each is "<sha> blob <size>", its bytes and a newline
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[2])
        texts[sha], at = out[end + 1:end + 1 + size].decode("utf-8"), end + size + 2
    files = {}
    for message, changes in commits:
        after = {**files, **{p: texts[sha] for sha, how, p in changes if how != "D"}}
        for _, how, p in changes:
            if how == "D":
                after.pop(p, None)
        yield message.split("\n", 1)[0], message, files, after
        files = after


TRAILERS = ("Amending-Act", "Enacted", "In-Force", "Source")


def verify(message, before, after):
    """(how the amending text's replay went, what's wrong) for one commit after the first."""
    parts = message.split("\n\n")
    text = "\n\n".join(parts[1:-1])
    wrong = [f"no {t} trailer" for t in TRAILERS if not re.search(rf"^{t}: \S", parts[-1], re.M)]
    changed = sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))
    for p in changed:
        if breaks(after.get(p, "")) > breaks(before.get(p, "")):
            wrong.append(f"{p}: labels out of sequence")
        if unpaired(after.get(p, "")) > unpaired(before.get(p, "")):
            wrong.append(f"{p}: unpaired quotes")
    if not INSTRUCTION.search(text):
        return "no amending text", wrong
    beside = folders(text)
    wrong += [f"{p}: changed, but the text doesn't name it" for p in changed if p in before and file_id(p)
              and file_id(p) not in named(text) and not any("/" + f in "/" + p for f in beside)]
    try:
        _, got = by_rules(before, "", text)
    except EditError as e:
        return f"not replayed: {e}", wrong
    match = next((lv for lv in LEVELS if got.keys() == after.keys()
                  and all(norm(got[p], lv) == norm(after[p], lv) for p in after)), None)
    if match is None:
        return "differs", wrong + ["replaying its text gives a different law: " + ", ".join(
            sorted(p for p in got.keys() | after.keys() if norm(got.get(p, ""), "words") != norm(after.get(p, ""), "words")))]
    return "reproduced" if match == "exact" else "reproduced, but for punctuation or spacing", wrong


def cmd_verify(a):
    try:
        commits = list(history(a.repo))
    except (OSError, subprocess.CalledProcessError) as e:
        stop(f"{a.repo}: not a git repository with commits ({e})")
    counts, bad = {}, 0
    for subject, message, before, after in commits[1:]:
        how, wrong = verify(message, before, after)
        kind = how.split(":")[0]
        counts[kind] = counts.get(kind, 0) + 1
        bad += bool(wrong)
        if wrong or kind == "not replayed":
            print(f"{'CHECK' if wrong else 'note '}  {subject}\n" + "".join(f"       {' '.join(w.split())[:300]}\n" for w in wrong + [how] * (kind == "not replayed")), end="")
    print(f"{len(commits) - 1} amending commits: " + "; ".join(f"{n} {k}" for k, n in counts.items()) + f". To check: {bad}.")
    return bool(bad)


def cmd_lint(a):
    files = load(a.law)
    if not any(map(file_id, files)):
        stop(f"{a.law}: no law files (section-001.md, article-015.md, schedule-1.md)")
    found = lint(files)
    for kind, title in (("reference", "References to provisions that aren't there"), ("repealed", "Citations of the criminal laws repealed on 1 July 2024"), ("order", "Labels out of order or repeated"),
                        ("gap", "Gaps in the numbering (often a provision omitted by an amendment)")):
        flags = [f for f in found if f[0] == kind]
        if flags:
            print(f"{title}: {len(flags)}")
            for _, path, line, quote, wrong in flags:
                print(f"  {path}:{line}: {quote}: {wrong}" if path else f"  {wrong}: {quote}")
    print(f"{len(files)} files, {len(found)} flags.")
    return bool(found)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # a Windows console's code page can't print every quotation
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="amend", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("apply", help="apply an amending Act to a law's files")
    s.add_argument("law"), s.add_argument("act"), s.add_argument("out")
    s.add_argument("--only", metavar="NAME", help="for an Act that amends several: only the provisions with this name in them")
    s.add_argument("--model", action="store_true", help="ask Sanshodhan for what the rules can't do")
    s.set_defaults(run=cmd_apply)
    s = sub.add_parser("verify", help="check a law's repository, commit by commit")
    s.add_argument("repo")
    s.set_defaults(run=cmd_verify)
    s = sub.add_parser("lint", help="find a law's broken references and numbering gaps")
    s.add_argument("law")
    s.set_defaults(run=cmd_lint)
    a = p.parse_args(argv)
    return int(a.run(a))


if __name__ == "__main__":
    sys.exit(main())
