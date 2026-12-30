"""The Gazette watcher, with no network: the list, which law an Act amends, what it proposes and when it alerts."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "watcher"))
import watch  # noqa: E402

PAGE = """<a href="/files/bills_acts/acts_parliament/{0}" title="x" data-pjax="0">{1}</a> </div>"""
OLD = PAGE.format("2026/Old_(A)_Act_2026.pdf", "The Old (Amendment) Act, 2026")
PASSING = """THE DATA ACT, 2027
BE it enacted by Parliament in the Seventy-eighth Year of the Republic of India as follows:—
1. Short title.—This Act may be called the Data Act, 2027. Nothing in the Right to Information Act, 2005 is affected by it.
2. Amendments to certain Acts.—(1) In section 81 of the Information Technology Act, 2000, the words "or the Patents Act" shall be omitted.
(2) In section 6 of the Right to Information Act, 2005 (22 of 2005), in sub-section (2), for the word "applicant", the words "person applying" shall be substituted.
"""
OWN = """THE RIGHT TO INFORMATION (AMENDMENT) ACT, 2027
BE it enacted by Parliament in the Seventy-eighth Year of the Republic of India as follows:—
1. Short title.—This Act may be called the Right to Information (Amendment) Act, 2027.
2. Amendment of section 6.—In section 6 of the Right to Information Act, 2005 (hereinafter referred to as the principal Act), in sub-section (2), for the word "applicant", the words "person applying" shall be substituted.
"""


@pytest.fixture
def run(tmp_path, monkeypatch):
    def go(acts, texts, seen="/files/bills_acts/acts_parliament/2026/Old_(A)_Act_2026.pdf\n"):
        asked = []

        def fetch(url):
            asked.append(url)
            if url == watch.LIST:
                return (OLD + "".join(PAGE.format(*a) for a in acts)).encode()
            text = texts[len(asked) - 2]
            if isinstance(text, Exception):
                raise text
            return text.encode()
        monkeypatch.setattr(watch, "fetch", fetch)
        monkeypatch.setattr(watch, "read", lambda p: (Path(p).read_text(encoding="utf-8"), []))
        if seen is not None:
            (tmp_path / "seen").write_text(seen, encoding="utf-8")
        code = watch.main(tmp_path / "seen", tmp_path / "out")
        return code, asked, (tmp_path / "seen").read_text(encoding="utf-8").splitlines(), tmp_path / "out"
    return go


@pytest.mark.parametrize("title, text", [("The Data Act, 2027", PASSING), ("The Right to Information (Amendment) Act, 2027", OWN)])
def test_proposes_the_change_to_a_law_it_amends(run, title, text):
    code, asked, seen, out = run([("2027/a b.pdf", title)], [text])
    assert not code and asked[1].endswith("/2027/a%20b.pdf") and len(seen) == 2
    [folder] = out.glob("*/*")
    assert folder.name == "rti-act"
    diff = (folder / "changes.diff").read_text(encoding="utf-8")
    assert [line[:1] for line in diff.splitlines()].count("+") == 2 and "person applying" in diff  # "+++" and one line
    [record] = json.loads((folder / "edits.json").read_text(encoding="utf-8"))
    assert record["status"] == "applied"
    assert "Unofficial" in (folder / "report.md").read_text(encoding="utf-8")


def test_an_act_that_amends_none_of_our_laws_is_only_marked_as_read(run):
    code, _, seen, out = run([("2027/x.pdf", "The Income-tax (Amendment) Act, 2027")], [
        "BE it enacted\n1. Amendment of section 2.—In section 2 of the Income-tax Act, 2025, the word “tax” shall be omitted. " + "word " * 50])
    assert not code and len(seen) == 2 and not out.exists()


def test_alerts(run, capsys):
    code, _, seen, _ = run([("2027/x.pdf", "The X Act, 2027")], [OSError("HTTP Error 403")])
    assert code and len(seen) == 1  # not marked as read: tried again tomorrow
    code, _, seen, _ = run([("2027/x.pdf", "The X Act, 2027")], [""])
    assert code and len(seen) == 2 and "a scan?" in capsys.readouterr().out
    code, _, _, out = run([("2027/x.pdf", "The X Act, 2027")], [
        "BE it enacted\n1. A.—The Right to Information Act, 2005 applies to the Board. " + "word " * 50])
    assert code and not out.exists() and "with no amendment found" in capsys.readouterr().out


def test_first_run_and_a_changed_page(run, monkeypatch, tmp_path):
    code, asked, seen, _ = run([], [], seen=None)
    assert not code and len(asked) == len(seen) == 1
    monkeypatch.setattr(watch, "fetch", lambda url: b"<html>Please verify you are human</html>")
    assert watch.main(tmp_path / "seen", tmp_path / "out")
