"""The amend tool: what it applies, what it leaves alone, and what it says about both."""
import ast
import json
import sys
import tomllib
from pathlib import Path

import pytest

from amend import cli
from build_repo import build, git

ROOT = Path(__file__).resolve().parents[1]
ACT = """THE TEST (AMENDMENT) ACT, 2026
BE it enacted by Parliament as follows:—
1. Short title.—This Act may be called the Test (Amendment) Act, 2026.
2. Amendment of section 7.—In section 7 of the principal Act, in sub-section (1), for the words "thirty days", the words "fifteen days" shall be substituted.
3. Amendment of section 8.—In section 8 of the principal Act,—
(a) in sub-section (1), for the words "a fee", the words "no fee" shall be substituted;
(b) in sub-section (2), for the words "not there", the words "anything" shall be substituted.
4. Amendment of section 9.—Section 9 of the principal Act shall be read with such changes as the officer thinks fit.
"""


@pytest.fixture
def law(tmp_path):
    folder = tmp_path / "law"
    folder.mkdir()
    for n, text in ((7, "- (1) The officer shall decide within thirty days."),
                    (8, "- (1) Every request carries a fee.\n- (2) The fee is as prescribed."), (9, "Appeals lie to the Board.")):
        (folder / f"section-00{n}.md").write_text(f"# {n}. Heading.\n\n{text}\n", encoding="utf-8")
    (tmp_path / "act.txt").write_text(ACT, encoding="utf-8")
    return folder


def run(law, *more):
    out = law.parent / "out"
    code = cli.main(["apply", str(law), str(law.parent / "act.txt"), str(out), *more])
    return code, {p.name: p.read_text(encoding="utf-8") for p in (out / "law").iterdir()}, {
        r["section"]: r for r in json.loads((out / "edits.json").read_text(encoding="utf-8"))}, (out / "report.md").read_text(encoding="utf-8")


def test_a_provision_goes_in_whole_or_not_at_all(law):
    before = {p.name: p.read_text(encoding="utf-8") for p in law.iterdir()}
    code, after, records, said = run(law)
    assert code == 1  # a person is needed
    assert "within fifteen days" in after["section-007.md"] and records["2"]["status"] == "applied"
    assert after["section-008.md"] == before["section-008.md"]  # (a) applies, (b) doesn't: neither went in
    assert records["3"]["status"] == records["4"]["status"] == "not applied"
    assert "not found" in records["3"]["notes"][0] and "s. 3, Amendment of section 8" in said and "s. 1, Short title" in said
    assert before == {p.name: p.read_text(encoding="utf-8") for p in law.iterdir()}  # the law given is untouched
    with pytest.raises(SystemExit) as e:  # nor is an earlier result written over
        run(law)
    assert e.value.code == 2


def test_the_model_is_asked_only_for_the_rest_and_never_trusted(law, monkeypatch):
    import sanshodhan
    asked = []

    def system(source):
        asked.append(source.split("\n", 1)[0])
        return '[{"op": "SUBSTITUTE_WORDS", "target": "s.9", "old": "Board", "new": "Tribunal"}]' if "section 9" in source else "refused"
    monkeypatch.setattr(sanshodhan, "system", system)
    monkeypatch.setenv("SANSHODHAN_URL", "http://localhost:1")
    monkeypatch.setenv("SANSHODHAN_MODEL", "x")
    monkeypatch.setenv("SANSHODHAN_EXTRA", "{}")
    code, after, records, said = run(law, "--model")
    assert len(asked) == 2 and not any("section 7" in a for a in asked)
    assert "Tribunal" in after["section-009.md"] and records["4"]["by"] == "model" and records["4"]["status"] == "check"
    assert records["3"]["status"] == "not applied" and code == 1


def test_only_and_what_cannot_run(law, monkeypatch):
    code, _, records, _ = run(law, "--only", "section 7")
    assert code == 0 and list(records) == ["2"]
    monkeypatch.delenv("SANSHODHAN_URL", raising=False)
    (law.parent / "act.txt").write_text("a letter", encoding="utf-8")
    for more in ([], ["--model"]):
        with pytest.raises(SystemExit) as e:
            cli.main(["apply", str(law), str(law.parent / "act.txt"), str(law.parent / "out2"), *more])
        assert e.value.code == 2 and not (law.parent / "out2").exists()


def test_verify_passes_a_good_history_and_finds_a_bad_commit(tmp_path, capsys):
    repo = build(ROOT / "history" / "constitution.yaml", tmp_path / "repo")
    assert cli.main(["verify", str(repo)]) == 0
    assert "4 amending commits" in capsys.readouterr().out
    page = repo / "preamble.md"
    page.write_text(page.read_text(encoding="utf-8").replace("SOVEREIGN", "SOVERIGN"), encoding="utf-8", newline="\n")
    message = ('A bad Act, s. 2\n\nIn article 15 of the Constitution, clause (6) shall be omitted.\n\n'
               'Amending-Act: A bad Act\nEnacted: 2020-01-01\nSource: https://example.org\n')
    git(repo, "-c", "user.name=x", "-c", "user.email=x@invalid", "commit", "-qam", message)
    assert cli.main(["verify", str(repo)]) == 1
    out = capsys.readouterr().out
    assert "no In-Force trailer" in out and "preamble.md: changed, but the text doesn't name it" in out
    assert "gives a different law: part-iii/article-015.md, preamble.md" in out and "To check: 1." in out


def test_the_package_holds_every_module_the_tool_imports():
    listed = set(tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"])
    ours = {p.stem: p for d in ("engine", "eval", "model", "ingest") for p in (ROOT / d).glob("*.py")}
    todo, seen = [ROOT / "amend" / "cli.py"], set()
    while todo:
        for node in ast.walk(ast.parse(todo.pop().read_text(encoding="utf-8"))):
            names = [node.module] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names] if isinstance(node, ast.Import) else []
            for path in (ours[n] for n in names if n in ours and n not in seen):
                seen.add(path.stem)
                todo.append(path)
    assert {ours[n].relative_to(ROOT).as_posix() for n in seen} == {f for f in listed if f.endswith(".py")}


def test_lint_flags_only_the_laws_own_broken_references(tmp_path, capsys):
    text = {1: "Sections 2 and 3 and sub-section (2) of section 2 apply.",  # all there
            2: "- (1) Under clause (a) of sub-section (2) or section 9.\n- (2) Persons—\n  - (a) one;\n  - (c) two.",  # no 9; no (b)
            3: "Sections 193 and 228, and for the purposes of section 196, of the Factories Act, and section 40 of that Act.",
            4: "Under sub-section (3) of section 2, clause (d) and the Second Schedule. The Fifth Schedule to the Constitution applies.",
            6: "Sections 14-I to 14K (both inclusive), 16 and 17 of the Telecom Act; the omission of section 5."}
    for n, body in text.items():
        (tmp_path / f"section-00{n}.md").write_text(f"# {n}. Heading.\n\n{body}\n", encoding="utf-8")
    (tmp_path / "schedule-1.md").write_text("# The First Schedule\n\n- 1. One.\n", encoding="utf-8")
    assert cli.main(["lint", str(tmp_path)]) == 1
    said = [line.strip() for line in capsys.readouterr().out.split("\n") if line.startswith("  ")]
    assert said == ["section-002.md:3: section 9: there is no section 9",
                    "section-004.md:3: sub-section (3) of section 2: section 2 has no (3)",
                    "section-004.md:3: clause (d): no (d) here",
                    "section-004.md:3: Second Schedule: there is no Second Schedule",
                    "numbers with no section or article: 5",
                    "section-002.md:6: - (c) two.: (c) after (a)"]


def test_lint_leaves_lists_forms_and_history_alone():
    """What it got wrong on laws it hadn't seen: a word the PDF split mid-list, illustrations lettered apart, a
    Schedule's printed forms, and citations of an old law as it was."""
    from lint import lint
    law = {"preamble.md": "An Act further to amend the Indian Penal Code.\n",
           "section-001.md": "# 1. A.\n\nUnder section 153A or secti on 153B or section 295A or section 376 DB of the Factories Act.\n",
           "section-002.md": "# 2. B.\n\n- (1) One. Illustrations\n  - (a) x;\n  - (d) y.\n",
           "section-003.md": "# 3. C.\n\nThe Code of Criminal Procedure (Amendment) Act, 1955, and the Indian Penal Code "
                             "at the commencement of this Act.\n",
           "part-iii/section-004.md": "# 4. D.\n\nPart II applies.\n",
           "schedule-1.md": "# SCHEDULE I\n\n" + "- (a) x;\n- (b) y.\n- (a) x;\n- (d) z.\n" * 3}
    assert lint(law) == []
    assert [f[0] for f in lint({**law, "part-i/section-005.md": "# 5. E.\n\nText.\n"})] == ["reference"]  # Part II is missed now


def test_labels_past_z_and_twenty():
    from verify import breaks
    law = lambda *labels: "\n".join(f"- ({x}) text" for x in labels)
    assert breaks(law("y", "z", "za", "zb")) == 0 and breaks(law("z", "zb", "za")) == 1
    assert breaks(law("i", "ii", "xxviii", "xxix", "xxx")) == 0


def test_lint_names_the_new_section_for_a_repealed_criminal_law(tmp_path, capsys, monkeypatch):
    import lint  # the numbers it is given here are made up
    monkeypatch.setattr(lint, "WENT", {"IPC": {"193": ["1"], "228": ["2"], "196": ["3", "4(1)"], "377": []},
                                       "CrPC": {"262": ["5"], "265": ["6"], "195": ["7"], "ch.XXVI": ["VIII"]}})
    text = {1: "Within the meaning of sections 193 and 228, and for the purposes of section 196, of the Indian Penal Code (45 of 1860).",
            2: "The Code of Criminal Procedure, 1973 applies; sections 262 to 265 (both inclusive) of the said Code do not.",
            3: "Section 195 and Chapter XXVI of the Code of Criminal Procedure, 1973, and section 377 of the Indian Penal Code.",
            4: "The Code of Criminal Procedure, 1898, section 2 of this Act and the Code of Civil Procedure, 1908."}
    for n, body in text.items():
        (tmp_path / f"section-00{n}.md").write_text(f"# {n}. Heading.\n\n{body}\n", encoding="utf-8")
    assert cli.main(["lint", str(tmp_path)]) == 1
    said = [line.strip().split(": ", 1) for line in capsys.readouterr().out.split("\n") if line.startswith("  ")]
    bns, bnss = "now the Bharatiya Nyaya Sanhita, 2023", "now the Bharatiya Nagarik Suraksha Sanhita, 2023"
    assert [(where, wrong.split(": ")[-1]) for where, wrong in said] == [
        ("section-001.md:3", f"{bns}; section 193 is now section 1; section 228 is now section 2; section 196 is now sections 3 and 4(1)"),
        ("section-002.md:3", bnss),
        ("section-002.md:3", f"{bnss}; section 262 is now section 5; section 265 is now section 6"),
        ("section-003.md:3", f"{bnss}; section 195 is now section 7; Chapter XXVI is now Chapter VIII"),
        ("section-003.md:3", f"{bns}; section 377 has no counterpart")]
    monkeypatch.setattr(lint, "WENT", {})  # without the table it says only which law replaced the old one
    assert {f[4] for f in lint.lint(cli.load(tmp_path)) if f[0] == "repealed"} == {bns, bnss}


def test_the_table_of_repealed_sections():
    import lint
    table = {law: {k: v for k, v in went.items()} for law, went in lint.WENT.items()}
    assert [table["IPC"][n] for n in ("302", "420", "376", "82", "309", "ch.XVII")] == [["103(1)"], ["318(4)"], ["64", "65(1)"], ["20"], [], ["XVII"]]
    assert [table["CrPC"][n] for n in ("154", "438", "482", "105I")] == [["173"], ["482"], ["528"], ["121"]]
    assert [table["IEA"][n] for n in ("65B", "27", "88")] == [["63"], ["23(2)"], []]


def test_section_table_reads_and_matches():
    sys.path.append(str(Path(cli.__file__).resolve().parents[1] / "ingest"))
    from section_table import sections, table
    old = sections("1. Theft.\n2. Affray.\nenacted as follows:\nCHAPTER I\n1. Theft.\u2014Whoever takes movable property dishonestly commits theft.\n"
                   "2. Subs. by Act 3 of 1951, for \u201cx\u201d.\n1[2. Affray.\u2014Whoever fights in a public place disturbs the public peace.\n", "2")
    new = sections("enacted by Parliament as follows:\u2014\nCHAPTER IV\n1. This Act applies to India.\n2. (1) Whoever fights in a publicplace disturbs the\npublic peace.\n"
                   "(2) The fine is one thousand rupees.\n", "2")
    assert list(old) == ["1", "2"] and "Subs." not in old["1"][1]
    assert table(old, new, {}) == {"1": [], "2": ["2(1)"], "ch.I": ["IV"]}
