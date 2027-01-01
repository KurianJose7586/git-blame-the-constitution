"""M0 gate as a test (KICKOFF.md, T4 and T5): built repos match the official text, blame matches its
footnotes, and the export hands the reader the right versions."""
import json
import re
from datetime import date
from pathlib import Path

import pytest
import yaml

from build_repo import build, git, write
import silver
from export import blame, export

ROOT = Path(__file__).resolve().parents[1]
LAWS = sorted(p.stem for p in (ROOT / "history").glob("*.yaml"))


def words(text):
    # Compare words only: drop our Markdown markup, and treat dashes as spaces so a run-in
    # heading ("birth.—(1) The State") matches ours on two lines ("birth." / "- (1) The State").
    # Official consolidated texts mark omissions ("7. ***." for an entry, "India ***." for words) and
    # amendments ("[...]"); our files simply leave omitted text out.
    text = re.sub(r"(\w)-[ \t]*\n\s*", r"\1-", text)  # a word broken after its hyphen: "sub-" / "section"
    text = re.sub(r"^\s*\d+\.\s*\*[\s*]*\.?\s*$", "", text, flags=re.M)
    text = re.sub(r"\s*\*\s*\*\s*\*[\s*]*", "", text)
    text = re.sub(r"^\s*[#-] ", "", text, flags=re.M)
    text = re.sub(r"[*\[\]]", "", text).replace("—", " ")
    text = re.sub(r"(\(\w+\))(?=\w)", r"\1 ", text)  # a label glued to its first word: "(1)Where"
    return " ".join(text.split())


def law_files(repo):
    return [f for f in git(repo, "ls-files").split("\n") if f.endswith(".md") and f != "README.md"]


def provenance(repo):
    fmt = "%H%x00%(trailers:key=Amending-Act,valueonly)%x00%(trailers:key=Section,valueonly)%x1e"
    out = {}
    for rec in git(repo, "log", f"--format={fmt}").split("\x1e"):
        if rec.strip():
            sha, act, section = (f.strip() for f in rec.split("\x00"))
            out[sha] = (act, section or None)
    return out


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    return {law: build(ROOT / "history" / f"{law}.yaml", tmp_path_factory.mktemp(law) / "repo") for law in LAWS}


@pytest.mark.parametrize("law", LAWS)
def test_matches_official_text(built, law):
    repo, official = built[law], ROOT / "tests" / "official" / law
    expected = {t.relative_to(official).with_suffix(".md").as_posix(): t for t in official.rglob("*.txt")}
    assert sorted(expected) == sorted(law_files(repo)), "every law file needs an official copy, and vice versa"
    for path, txt in expected.items():
        assert words(git(repo, "show", f"HEAD:{path}")) == words(txt.read_text(encoding="utf-8")), path


@pytest.mark.parametrize("law", LAWS)
def test_blame_matches_footnotes(built, law):
    repo = built[law]
    table = yaml.safe_load((ROOT / "tests" / "official" / law / "footnotes.yaml").read_text(encoding="utf-8"))
    acts = provenance(repo)
    used = set()
    for path in law_files(repo):
        for sha, line in blame(repo, path):
            if not line.strip():
                continue
            hits = [i for i, f in enumerate(table["footnotes"]) if f["file"] == path and f["line"] in line]
            assert len(hits) <= 1, f"{path}: several footnotes match {line!r}"
            used.update(hits)
            f = table["footnotes"][hits[0]] if hits else None
            want = (f["act"], f["section"] and str(f["section"])) if f else (table["base"], None)
            assert acts[sha] == want, f"{path}: {line[:60]!r}"
    unused = [table["footnotes"][i]["line"] for i in range(len(table["footnotes"])) if i not in used]
    assert not unused, f"footnotes that match no line: {unused}"


@pytest.mark.parametrize("law", LAWS)
def test_build_is_deterministic(built, law, tmp_path, monkeypatch):
    # Every build gives the published HEAD (git ls-remote https://github.com/india-law/<law>),
    # even under a git config that would change every commit if the build read it.
    heads = {"constitution": "9b0f145c36fe79520506dbd0afdd7c239237c34a", "rti-act": "d37ec0f38a8bb65014a5bb5db5bf0b2bc71a6473"}
    (tmp_path / "gitconfig").write_text("[i18n]\n\tcommitEncoding = latin1\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", str(tmp_path / "gitconfig"))
    again = build(ROOT / "history" / f"{law}.yaml", tmp_path / "repo")
    assert git(again, "rev-parse", "HEAD").strip() == git(built[law], "rev-parse", "HEAD").strip() == heads[law]


def test_year_tags(built):
    repo = built["constitution"]
    assert "SOCIALIST" not in git(repo, "show", "1975-12-31:preamble.md")
    assert "SOCIALIST" in git(repo, "show", "1976-12-31:preamble.md")  # enacted 18 Dec 1976, in force 1977


def test_export(built, tmp_path):
    data = json.loads(export(built["constitution"], tmp_path / "constitution.json").read_text(encoding="utf-8"))
    files = {f["path"]: f for f in data["files"]}
    commits = data["commits"]
    pre = files["preamble.md"]["versions"]
    assert [(commits[v["commit"]]["enacted"], commits[v["commit"]]["in_force"]) for v in pre] == [
        ("1949-11-26", "1950-01-26"), ("1976-12-18", "1977-01-03")]
    assert "SOCIALIST" in pre[1]["text"] and "SOCIALIST" not in pre[0]["text"]
    # Article 15 at HEAD: seven lines from 1950, then clause (4) from commit 1, (5) from 3, (6) onwards from 4.
    assert files["part-iii/article-015.md"]["blame"] == [0] * 7 + [1, 3] + [4] * 4
    assert commits[1]["text"].startswith("To article 15 of the Constitution")
    assert data["official"].startswith("https://www.legislative.gov.in/")
    assert json.loads((tmp_path / "laws.json").read_text(encoding="utf-8")) == [
        {"law": "constitution", "title": "The Constitution of India", "only": ["part-iii/article-015.md", "preamble.md"]}]


def test_export_refuses_out_of_order_commencement(tmp_path):
    # Enacted 2005 but in force only in 2010, then a 2007 amendment in force at once: the 2007
    # snapshot carries the 2005 change, so "latest version in force" would show it too early.
    history = {"law": "x", "title": "X", "official": "https://example.invalid", "amendments": [
        {"act": f"Act {y}", "enacted": date(y, 1, 1), "source": "https://example.invalid",
         "sections": [{"section": None, "in_force": date(f, 1, 1), "files": {"a.md": f"# A\n\n{y}\n"}}]}
        for y, f in [(2000, 2000), (2005, 2010), (2007, 2007)]]}
    (tmp_path / "x.yaml").write_text(yaml.safe_dump(history), encoding="utf-8")
    repo = build(tmp_path / "x.yaml", tmp_path / "repo")
    with pytest.raises(SystemExit, match="out of commit order"):
        export(repo, tmp_path / "x.json")


def test_export_of_a_placed_act(tmp_path):
    # A silver history's placed act (enactment unknown), an empty trailer, and a note with its own link.
    history = {"law": "x", "title": "X", "official": "https://example.invalid/x", "note": "See https://example.invalid/note",
               "amendments": [{"act": "Act", "placed": date(2000, 1, 1), "gazette": "", "source": "https://example.invalid",
                               "sections": [{"section": None, "in_force": None, "files": {"a.md": "# A\n"}}]}]}
    (tmp_path / "x.yaml").write_text(yaml.safe_dump(history), encoding="utf-8")
    data = json.loads(export(build(tmp_path / "x.yaml", tmp_path / "repo"), tmp_path / "x.json").read_text(encoding="utf-8"))
    assert data["official"] == "https://example.invalid/x"
    assert data["commits"][0]["enacted"] is None and data["commits"][0]["gazette"] is None


def test_silver_export_says_what_it_does_not_know(tmp_path):
    def act(name, placed, in_force, text, note="Subs. by it."):
        return {"act": name, "enacted": None, "placed": placed, "source": "s", "sections": [
            {"section": "2", "footnotes": [note], "files": {"section-001.md": text}} | ({"in_force": in_force} if in_force else {})]}
    history = {"law": "penal-code", "title": "X", "official": "o", "amendments": [
        {"act": "X", "enacted": date(1860, 10, 6), "source": "s", "sections": [
            {"section": None, "in_force": date(1860, 10, 6), "files": {"section-001.md": "# 1. A\n\n[before Act 3 of 1951, s. 2: not quoted in the footnote]\n"}}]},
        act("Act 3 of 1951", date(1951, 1, 1), None, "b"),
        act("Act 2 of 1960", date(1960, 5, 1), date(1960, 5, 1), "c"),
        act("Act 1 of 1955", date(1960, 5, 1), date(1955, 1, 1), "d"),  # it undid the one before, so it comes after it
        act("Act 9 of 1990", date(1990, 1, 1), None, "e", "Ins. by Act 9 of 1990 (date yet to be notified).")]}
    data = json.loads(silver.export(history, tmp_path).read_text(encoding="utf-8"))
    versions = data["files"][0]["versions"]
    assert "[earlier words not recorded]" in versions[0]["text"] and data["gaps"] == 1
    assert [v["from"] for v in versions] == ["1860-10-06", "1951-01-01", "1960-05-01", "1960-05-01", None]
    # assent isn't commencement; a guessed day is never given as one; "upto" counts only dates the source gives
    assert [c["in_force"] for c in data["commits"]] == [None, None, "1960-05-01", "1955-01-01", None]
    assert data["upto"] == "1960-05-01" and data["ended"]["on"] == "2024-07-01"


def test_silver_orders_skip_the_contents_list():
    text = "# THE FIRST SCHEDULE\nORDER I\n- 1. Who.\n# THE FIRST SCHEDULE\nORDER I\nParties\nORDER XIII-A\nSummary\nAPPENDIX A PLEADINGS\nORDER FOR COSTS\n"
    assert silver.orders(text) == {"first-schedule/order-01.md": "# Order I\n\nParties\n", "first-schedule/order-13a.md": "# Order XIIIA\n\nSummary\n",
                                   "first-schedule/appendix-a.md": "# Appendix A\n\nPLEADINGS\nORDER FOR COSTS\n"}


@pytest.mark.parametrize("path", ["../a.md", "/a.md", "..\\a.md", "C:/a.md", "C:a.md"])
def test_build_refuses_a_path_outside_the_repository(tmp_path, path):
    with pytest.raises(SystemExit, match="bad path"):
        write(tmp_path, path, "x")
