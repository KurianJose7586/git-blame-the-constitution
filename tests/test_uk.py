"""M2.md T22: reading a section out of legislation.gov.uk's CLML, as model/uk.py does."""
import pytest

import lex
import uk

DOC = """<Legislation xmlns="http://www.legislation.gov.uk/namespaces/legislation" xmlns:leg="http://www.legislation.gov.uk/namespaces/legislation"><Body>
<P1group><Title>References to <Addition>employment tribunals</Addition>.</Title><P1 IdURI="http://www.legislation.gov.uk/id/ukpga/1996/18/section/11" id="section-11"><Pnumber><CommentaryRef Ref="c1"/>11</Pnumber><P1para>
<P2 IdURI="http://www.legislation.gov.uk/id/ukpga/1996/18/section/11/2"><Pnumber>2</Pnumber><P2para><Text>Where—</Text>
<P3><Pnumber>a</Pnumber><P3para><Text>a statement has been given, and</Text></P3para></P3>
<P3><Pnumber>b</Pnumber><P3para><Text>a question arises,</Text></P3para></P3>
<Text>either the employer or   <Substitution>the worker</Substitution>   may require it.</Text></P2para></P2>
<P2><Pnumber>3</Pnumber><P2para><Text>In this section—</Text><UnorderedList><ListItem><Para><Text>“<leg:Term>pay</leg:Term>” means wages.</Text></Para></ListItem></UnorderedList></P2para></P2>
</P1para></P1></P1group></Body></Legislation>"""


def test_a_section_reads_as_contract_2():
    title, p1 = uk.section(DOC, "ukpga/1996/18", "11")
    assert lex.layout("11", title, uk.clml_rows(p1)) == """# 11. References to employment tribunals.

- (2) Where—
  - (a) a statement has been given, and
  - (b) a question arises,
  - either the employer or the worker may require it.
- (3) In this section—
  - “pay” means wages.
"""
    assert uk.section(DOC, "ukpga/1996/18", "12") is None
    for inside in ("<Tabular/>", "<P2><P2para><Text>no number</Text></P2para></P2>"):
        with pytest.raises(uk.Unread):
            uk.clml_rows(uk.ET.fromstring(f"<P1><Pnumber>9</Pnumber><P1para>{inside}</P1para></P1>"))


def test_a_days_units_chain_to_the_next_version():
    before = "# 5. Fees.\n\n- (1) The fee is ten pounds.\n- (2) It is paid to the clerk.\n"
    after = "# 5. Fees.\n\n- (1) The fee is twenty pounds.\n- (2) It is paid to the court.\n"
    sub = lambda target, old, new: {"ops": [{"op": "SUBSTITUTE_WORDS", "target": target, "old": old, "new": new}]}
    a, b, decoy = sub("s.5(1)", "ten", "twenty"), sub("s.5(2)", "the clerk", "the court"), sub("s.5(1)", "fee", "charge")
    got = uk.chain("section-005.md", before, after, [decoy, b, a])
    assert {id(u) for u, _, _ in got} == {id(a), id(b)}
    assert got[0][1] == before and got[-1][2] == after and got[0][2] == got[1][1]
    assert uk.chain("section-005.md", before, after.replace("pounds", "euros"), [decoy, b, a]) == []
    gone = {"ops": [{"op": "OMIT_NODE", "target": "s.5"}]}  # "Omit section 5": the next version has it as dots
    assert uk.chain("section-005.md", before, None, [a, gone]) == [(gone, before, None)]


def test_omitted_text_is_not_printed():
    p1 = uk.ET.fromstring("<P1><Pnumber>5</Pnumber><P1para><P2><Pnumber>1</Pnumber><P2para><Text>A . . . B, . . .</Text>"
                          "</P2para></P2><P2><Pnumber>2</Pnumber><P2para><Text>. . . . .</Text></P2para></P2></P1para></P1>")
    assert uk.clml_rows(p1) == [[0, "1", "A B,"]]
    assert uk.lex.tidy(uk.undotted("to provide... later years provision as a provider....")) == "to provide later years provision as a provider."


def test_omissions_and_whole_provisions_read():
    read = lambda s, block=None: uk.lex.read([(0, None, s, block)])
    assert read("In section 14 (commencement) omit subsection (2)(d).") == [{"op": "OMIT_NODE", "target": "s.14(2)(d)"}]
    assert read("Omit section 16 (annual reports to Parliament).") == [{"op": "OMIT_NODE", "target": "s.16"}]
    assert read("In the 1975 Act, section 86 (appointments) is repealed.") == [{"op": "OMIT_NODE", "target": "s.86"}]
    assert read("In section 5(1), omit the words from “and will” to “that Directive”.") == [
        {"op": "OMIT_WORDS", "target": "s.5(1)", "text": "and will", "to": "that Directive"}]
    assert read("In section 9, omit “the Board” (in both places).") == [
        {"op": "OMIT_WORDS", "target": "s.9", "text": "the Board", "every": True}]
    assert [op["text"] for op in read("In section 55(1), omit “on any premises” and “in respect of the premises”;")] == [
        "on any premises", "in respect of the premises"]
    assert read("In section 3(2), the words “or Wales” are omitted.") == [{"op": "OMIT_WORDS", "target": "s.3(2)", "text": "or Wales"}]
    assert read("In section 11, for subsection (5) substitute—", ["(5) New words."]) == [
        {"op": "SUBSTITUTE_NODE", "target": "s.11(5)", "block": "(5) New words."}]
    assert read("In section 5(1), for the words from “a fee” to “clerk” substitute “nothing”.") == [
        {"op": "SUBSTITUTE_WORDS", "target": "s.5(1)", "old": "a fee", "new": "nothing", "to": "clerk"}]
    assert read("In section 9, for “the Board” (in both places) substitute “the Authority”.")[0]["every"] is True
    assert read("In section 9, omit “in England” in both places.")[0]["every"] is True
    assert uk.lex.read([(0, None, "Section 9(2) is amended as follows.", None), (0, None, "For “A” substitute “B”.", None)]) == [
        {"op": "SUBSTITUTE_WORDS", "target": "s.9(2)", "old": "A", "new": "B"}]  # the lines after are inside s.9(2)
    for unread in ("In section 14, omit subsection (2)(d) and (e).", "In section 14, omit subsections (3) and (4)."):
        assert read(unread) is None  # more than one provision: not read, rather than half read


SCHEDULES = """<Legislation xmlns="http://www.legislation.gov.uk/namespaces/legislation"><Body/><Schedules>
<Schedule IdURI="http://www.legislation.gov.uk/id/ukpga/1996/18/schedule/2"><Number>SCHEDULE 2</Number><TitleBlock><Title>Transitional <Addition>provisions</Addition></Title></TitleBlock><ScheduleBody>
<BlockAmendment><Schedule><Number>SCHEDULE 9</Number><ScheduleBody/></Schedule></BlockAmendment>
<P1 IdURI="http://www.legislation.gov.uk/id/ukpga/1996/18/schedule/2/paragraph/7"><Pnumber>7</Pnumber><P1para>
<P2><Pnumber>1</Pnumber><P2para><Text>A fee is payable.</Text></P2para></P2><P2><Pnumber>2</Pnumber><P2para><Text>. . .</Text></P2para></P2>
</P1para></P1>
<P1 IdURI="http://www.legislation.gov.uk/id/ukpga/1996/18/schedule/2/paragraph/8"><Pnumber>8</Pnumber><P1para><Text>. . .</Text></P1para></P1>
</ScheduleBody></Schedule></Schedules></Legislation>"""


def test_a_schedule_paragraph_reads_as_its_own_file():
    at = uk.ids(SCHEDULES, "ukpga/1996/18")
    assert set(at) == {("2", "7"), ("2", "8")}
    title, p1 = uk.section(SCHEDULES, "ukpga/1996/18", ("2", "7"), at)  # its Schedule's heading, not the one quoted
    seven = uk.text_of(("2", "7"), title, uk.clml_rows(p1))
    assert seven == "# SCHEDULE 2 Transitional provisions\n\n- 7. \n  - (1) A fee is payable.\n"
    title, p1 = uk.section(SCHEDULES, "ukpga/1996/18", ("2", "8"), at)
    eight = uk.text_of(("2", "8"), title, uk.clml_rows(p1))  # all dots: omitted, the Schedule's heading left
    path = uk.path_of(("2", "8"))
    assert uk.chain(path, eight.replace("\n\n", "\n\n- 8. Old.\n"), eight, [{"ops": [{"op": "OMIT_NODE", "target": "sch.2(8)"}]}])
    assert uk.lex.read([(0, None, "Schedule 2 to the 1996 Act is amended as follows.", None),
                        (0, None, "In paragraph 7, in sub-paragraph (1), for “A fee” substitute “No fee”.", None)]) == [
        {"op": "SUBSTITUTE_WORDS", "target": "sch.2(7)(1)", "old": "A fee", "new": "No fee"}]
    assert uk.lex.read([(0, None, "In Schedule 17A (leases), paragraph 3 (fixed terms) is amended as follows.", None),
                        (0, None, "In sub-paragraph (4), omit “X”.", None)]) == [{"op": "OMIT_WORDS", "target": "sch.17A(3)(4)", "text": "X"}]
    assert uk.lex.read([(0, None, "In paragraph 16(1) of Schedule 7, omit “X”.", None)])[0]["target"] == "sch.7(16)(1)"
    assert uk.lex.target("Sch. 2 para. 7(1)") == "sch.2(7)(1)" and uk.lex.target("Sch. para. 3") == "sch.1(3)"
