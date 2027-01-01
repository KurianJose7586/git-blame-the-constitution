# Decisions

Why things are the way they are, including the ones that were reversed. PLAN.md section 2 holds the decisions made before any code; this file holds everything after.

---

## 2026-11-21: Kickoff defaults (accepted as written in KICKOFF.md)

1. **One commit per section of an amending act, not one per act.** Sections of one act often come into force on different dates, and `In-Force` is a per-commit trailer. Blame then reads "First Amendment, s. 2".
2. **No front matter in the law files** (changes PLAN §4). The path is the ID, the trailers hold the provenance, and GitHub would render front matter as a table above the law.
3. **`Retrospective` is derived:** `yes` exactly when `In-Force` is earlier than `Enacted`.
4. **Permanent links name a date, not a commit.** Correcting an old amendment rebuilds every later commit with new hashes.
5. **Law repositories are build outputs.** History files in the code repository are the source of truth. Builds are deterministic, so appending an amendment is a fast-forward; only corrections to old entries need a force push.
6. **The commit author is the amending act; the committer is KurianJose7586.** Plain `git blame` names the law.
7. **Commencement finer than a file takes the later date,** so the reader never shows text as in force before it was. Each case goes in observations.md.
8. **UK ingest moves from M1 to the start of M2** (changes PLAN M1.1). Nothing reads UK data before then.
9. **Edit operations as JSON** (recommended, changes PLAN §4). One JSON Schema serves the parser and constrained decoding; the DSL stays as the display format. To be confirmed at the start of M1.

## 2026-11-21: Made while building T1–T4

- **Year tags only for completed years** (KICKOFF said up to 2026). A tag for the current year would move whenever a new amendment lands before 31 December.
- **The official-text check compares words, not layout.** It drops our Markdown markup and treats dashes as spaces, so the fixture can be the official text as extracted, line wraps and run-in headings included, rather than a copy retyped into our format. Retyping would make the check compare our typing with itself.
- **The test for "as in force on" dates moves from T4 to T5,** where the date-selection code lives. T4 checks the year tags instead.
- **`.gitattributes` forces LF** in the code repository, because this machine has `core.autocrlf=true`.

## 2026-11-21: Reader v0 (T5, T6)

- **Route format.** `#/<law>/<file>@<date>` reads as in force on a date, `@<from>..<to>` diffs (git's range syntax), `?view=blame` blames, and `?published` switches to the enactment timeline. Every view is a permanent link because all state is in the hash.
- **Blame shows the current text only.** Blame as of an earlier date is cheap (`git blame <sha>`), but nothing needs it before the M3 reader.
- **The date picks a whole-file snapshot, not a replay.** `export.py` refuses a law where a file's in-force dates run out of commit order, so the shortcut can't silently show text early. M1's edit operations lift the limit.
- **`export.py` also writes `laws.json`,** the list of laws for the home page, from whatever law JSON sits beside it.
- **No framework or build step.** Plain ES module, one HTML file with inline CSS, jsdiff 5.2.0 from jsDelivr for word diffs. `reader/package.json` only tells Node that `app.js` is a module, for the tests. The jsdiff tag carries its integrity hash (added before the launch).
- **The slider re-renders on release (`change`), not while dragging,** because re-rendering replaces the slider mid-drag.

## 2026-11-21: The RTI Act (T7)

- **Notifications that amend an Act are commits,** with `instrument: notification` in the history file and an `Instrument: notification` trailer (decided over PLAN's "notes, not commits", so the repository matches the official text). Their in-force date is the date of publication, since s. 24(2) gives effect on publication.
- **Omitted text simply disappears from our files.** No "* * *" placeholders: git shows the omission. The official-text check treats a consolidated copy's placeholders ("7. ***.", "India ***.") and amendment brackets as absent, and rejoins words broken across a line after a hyphen.
- **Where the official consolidated copy and the Gazette disagree on text no amendment touched, follow the Gazette,** and say so in the fixture's notes (two cases in the RTI Act).
- **Fixtures moved from `tests/indiacode/` to `tests/official/`,** since the sources now include DoPT and the Legislative Department.
- **Schedules commence with the sections that use them,** and the literal words of a commencement section win over convention (s. 1 of the RTI Act).
- **The reader cycles eight era colours** (was six); the Second Schedule has seven versions.

## 2026-11-21: Choosing the 20 acts (T9)

**Obtained by scripted access to India Code's API before its terms of use were read (see "Terms of use (T10), and a mistake" below). Kept as aggregate counts only; the fetched data was deleted.** Counted from India Code's own footnotes, through its API (one request every two seconds): for each candidate in PLAN M3, the provisions India Code holds, its footnotes, and the distinct amending acts named after "by" in them ("Subs. by Act 24 of 2019"). The counts are a floor, not a census: India Code's footnotes lag (they cite 2 amending acts for the RTI Act, where there are 3), and ordinances and adaptation orders aren't counted.

| Act | Provisions | Footnotes | Amending acts cited | First–last | Before 1950 | Since 2000 | Changes by notification |
|---|---|---|---|---|---|---|---|
| Code of Civil Procedure, 1908 | 176 | 249 | 38 | 1909–2019 | 23 | 3 | 0 |
| Indian Contract Act, 1872 | 269 | 53 | 11 | 1877–2019 | 7 | 2 | 0 |
| Transfer of Property Act, 1882 | 149 | 174 | 23 | 1885–2019 | 16 | 3 | 1 |
| Negotiable Instruments Act, 1881 | 156 | 70 | 21 | 1885–2018 | 12 | 3 | 0 |
| Specific Relief Act, 1963 | 49 | 22 | 3 | 1964–2019 | 0 | 2 | 0 |
| Limitation Act, 1963 | 33 | 25 | 3 | 1969–2019 | 0 | 1 | 0 |
| Hindu Marriage Act, 1955 | 37 | 55 | 9 | 1964–2019 | 0 | 4 | 0 |
| Representation of the People Act, 1951 | 205 | 348 | 39 | 1951–2021 | 0 | 14 | 0 |
| Motor Vehicles Act, 1988 | 259 | 256 | 8 | 1988–2026 | 0 | 6 | 0 |
| Prevention of Corruption Act, 1988 | 35 | 32 | 3 | 2014–2019 | 0 | 3 | 0 |
| Arbitration and Conciliation Act, 1996 | 114 | 53 | 3 | 2016–2021 | 0 | 3 | 0 |
| Foreign Exchange Management Act, 1999 | 52 | 28 | 4 | 2015–2019 | 0 | 4 | 0 |
| Information Technology Act, 2000 | 129 | 131 | 4 | 2002–2023 | 0 | 4 | 5 |
| Prevention of Money-Laundering Act, 2002 | 82 | 125 | 9 | 2005–2019 | 0 | 9 | 0 |
| Right to Information Act, 2005 | 33 | 6 | 2 | 2019–2019 | 0 | 2 | 0 |
| Protection of Children from Sexual Offences Act, 2012 | 48 | 24 | 4 | 2013–2019 | 0 | 4 | 0 |
| Companies Act, 2013 | 534 | 459 | 6 | 2015–2020 | 0 | 6 | 12 |
| Insolvency and Bankruptcy Code, 2016 | 294 | 118 | 6 | 2018–2021 | 0 | 6 | 1 |
| Central Goods and Services Tax Act, 2017 | 191 | 252 | 14 | 2017–2025 | 0 | 14 | 0 |
| Consumer Protection Act, 2019 | 107 | 2 | 1 | 2021–2021 | 0 | 1 | 0 |

What it says about M3:

- **Three tiers of difficulty.** The four colonial-era acts (CPC, Contract, Transfer of Property, Negotiable Instruments) carry 58 pre-1950 amending acts between them, so scans and OCR. The Representation of the People Act has the most amending acts (39) but all after 1950. Everything enacted since 1988 is amended only by born-digital acts.
- **Notifications matter beyond the RTI Act.** The Companies Act (12 footnotes), the IT Act (5) and the IBC (1) have changes made by notification, so the `Instrument` path from T7 will be needed in M3.
- **Born-digital, checked on samples:** India Code's copies of the IBC (Amendment) Act (Act 8 of 2018) and the POCSO (Amendment) Act, 2019 have full text layers.
- **The list of 20 stands as drafted in PLAN.** None is missing from India Code; the Consumer Protection Act, 2019 has barely been amended (1 act) and could make way for a busier act if M3 needs one.

**M1's three reconstruction acts (recommended, to confirm at the start of M1):** the Insolvency and Bankruptcy Code, 2016 (6 amending acts, 294 provisions), the POCSO Act, 2012 (4 amending acts) and the Arbitration and Conciliation Act, 1996 (3 amending acts, including the large 2015 rewrite). All their amendments date from 2013 on, so the engine and baseline get tested on clean digital text first, as PLAN's risk table advises; the colonial acts come in M3.

## 2026-11-21: The primary text wins on words, not on punctuation

Where an official consolidation disagrees with the instrument that made the change (the Gazette, the amending Act, the notification), the repository follows the instrument when the words differ: "(24 of 2019)", "thereunder", "of the Cabinet Secretariat", entry 27. Where only punctuation differs (a full stop inside or outside the closing quote), it keeps the consolidated form and notes the difference. Every deviation from the official fixture is listed in that fixture's footnotes.yaml.

## 2026-11-21: Starting M1

- **Decision 9 confirmed: edit operations are JSON.** One object per operation, `{"op": ..., "target": ...}`, described by `engine/ops.schema.json`; the same schema will drive constrained decoding in M2.
- **M1's three reconstruction acts confirmed:** the Insolvency and Bankruptcy Code, 2016, the POCSO Act, 2012 and the Arbitration and Conciliation Act, 1996.
- **One `engine/` folder instead of PLAN §6's `parse/`, `dsl/` and `baseline/`.** They're a few hundred lines between them and change together; split them when one grows.
- **A block is the amending text's own lines, not our Markdown.** `SUBSTITUTE_NODE` and friends carry the inserted provisions verbatim, one provision per line, and the executor works out depth and formatting. The model in M2 only has to copy text, never indent it.
- **Targets are written the way lawyers cite them**, with the file's own short form: `art.15(4)`, `s.13(5)`, `s.8(1)(j)`, `sch.2(8)`, `preamble`; unlabelled provisions as `s.13(1)/proviso`, `s.13(2)/proviso2`, `art.15(6)/explanation`.

## 2026-11-21: Terms of use (T10), and a mistake

**What the sources say** (read on 21 Nov 2026):

- **India Code** (indiacode.gov.in). Terms of Use, updated 22 Jun 2026: you may "access, download, and print materials ... for personal, non-commercial use only", keeping notices; users must "Not use any automated means to access the Portal for any purpose without our express written permission". Copyright Policy, same date: the Legislative Department claims all content (legislative texts, amendments, annotations, metadata, databases, APIs), and prohibits without prior written permission "copying, reproducing, republishing ... or distributing any content", derivative works, and using API data "for unauthorized purposes".
- **Legislative Department** (legislative.gov.in), where the Constitution text came from: material "may be reproduced free of charge after taking proper permission by sending a mail to us", reproduced accurately, not misleadingly, with the source acknowledged.
- **e-Gazette** (egazette.gov.in): only a liability disclaimer. Nothing restricts access or reproduction.
- **DoPT** (dopt.gov.in), where the RTI Act text came from: its copyright page didn't load. The site runs on the same government template as the Legislative Department's, so the same permission-by-email rule is likely. Unverified.

**The mistake.** India Code's API was queried by script before these terms were read: the RTI re-check, the T9 counts and three amending-act PDFs, about 200 requests on 21 Nov. KICKOFF put T10 first for exactly this reason. Automated access to India Code has stopped and won't resume without written permission.

**What it changes:**

- **T11 as planned (an automated India Code ingester) is blocked** until the Legislative Department grants written permission.
- **Published content that came from India Code:** the amending text in the RTI repository's commits for the 2019 Act (ss. 2–4), the J&K Reorganisation Act (entry 95) and the DPDP Act (s. 44(3)), with their source links; and the T9 counts above. The same Acts are in the Gazette, so they can be re-sourced from the e-Gazette.
- **The copyright question PLAN §8 parked is now pressing,** because M0 is public. Section 52(1)(q)(ii) of the Copyright Act, 1957 makes reproducing an Act non-infringing only "together with any commentary thereon or any other original matter". Whether commit trailers, notes and the reader count is a question for the law-faculty contact, not something to settle here.

## 2026-11-21: API Setu needs an organisation

API Setu's consumer sign-up (Partners portal, "Organization set-up") requires an organisation type (industry and private sector, central or state government), a GSTN or similar ID, an organisation website and an email on the organisation's official domain. Its help assistant said individuals can register, but the form says otherwise. Registering the university ourselves without its authority would misrepresent who is asking, so the options are: the university (through the mentor or department) registers with a staff member or us as its contact, or API Setu waits until M3. M1 uses the e-Gazette and hand-downloaded PDFs either way.

## 2026-11-21 (night): Parsing the consolidated Constitution (T13)

- **Chapters are folders inside their Part:** `part-v/chapter-i/article-052.md`. A file's ID is still its name (`art.52`), and the reader already groups files by folder, titled from each README.
- **Sub-headings ("Right to Equality") aren't in the law files.** Contract 2 has no place for them; report.json lists them. Revisit if the reader should show them.
- **Omitted articles, Parts and clauses get no file or line.** report.json keeps them with their notes. In the history, an omitted article is a deleted file.
- **Footnote markers and their brackets come out of the text,** and provenance.json maps each footnote to the lines it covers. Brackets that belong to the text stay: art. 368(4) "[whether before or after the commencement of section 55 ...]".
- **Provisions inserted but not yet in force stay in the files, as printed,** and their footnotes are marked pending. The history will need an in-force date for them that doesn't exist yet.
- **The parser is `engine/constitution.py`,** following the one-folder decision above, and it's Constitution-specific; a general act parser comes with T18. The footnote parser is `ingest/footnotes.py`, where KICKOFF puts it.
- **Nothing parsed from the Constitution PDF is published** until the Legislative Department's permission or the legal opinion arrives (T10).

## 2026-11-22: Schedules, silver history, Act mode

- **Schedules are one file each,** `schedule-7.md`, headed as printed ("FIRST SCHEDULE", or "THE FIRST SCHEDULE" in an Act). Their headings ("PART A", "List I—Union List", "[Article 244(1)]", a form's number "III") are plain lines, and each run of entries between headings is its own list. A table is a row per line, leaders kept.
- **The engine tells "2." from "(2)".** A Schedule's paragraph "2." and its sub-paragraph "(2)" were the same kind of label to `structure()`, so paragraph 2 nested under sub-paragraph (1). Not in Schedule mode, "N." labels are now their own kind. M0's builds are unchanged (same hashes), and the engine tests pass.
- **A clause that opens with its sub-clause is split:** "(2)(a) There shall be" becomes "(2)" and "(a) There shall be", so `art.239AA(2)(a)` can be cited. The engine reads a label standing alone.
- **Oath forms read "swear in the name of God / solemnly affirm"**, spaced as M0's RTI Act already has it.
- **Silver histories are separate from gold ones.** `engine/rebuild.py` writes `out/constitution-silver.yaml`, never `history/`. The builder takes two optional fields for them: `placed` (the date an act is placed at when its enactment date is unknown; the trailer says "Enacted: unknown") and `footnotes` (the commit body when there's no amending text). A `note` in the history goes into the repository's README. M0's histories build exactly as before.
- **A placeholder stands in for words no footnote quotes,** in square brackets and naming the change, so blame is right even where the old words aren't known. Placeholders aren't law and keep the history silver.
- **Act mode is the same parser,** `--act`: Constitution-specific only in where it starts and what it calls things. The three T18 Acts go through it when their PDFs arrive.
- **M0's two RTI slips (ss. 17(1) and 20(1)) are left as published** until you decide to rebuild india-law/rti-act; fixing them changes every commit's hash.
- **Later the same day: fixed and rebuilt.** Sub-section (1) of ss. 17 and 20 is now a list item, with s. 20's provisos under it, and india-law/rti-act was force-pushed (`--force-with-lease`). The first commit keeps its hash; the other 13 and the year tags from 2005 on change. The word check reads a label glued to its word ("(1)Where", as DoPT and the official copy print it) as two words.

## 2026-11-22: API Setu dropped

- **API Setu is dropped.** Its sign-up needs an organisation (21 Nov), and you judged that unworkable. Nothing in M1 depended on it.
- **Sources stay as T11's revision has them:** the e-Gazette, whose terms don't restrict access or reproduction, and PDFs you download by hand into `sources/`, one CAPTCHA each. India Code is read by script only with the Legislative Department's written permission.
- **The Legislative Department's own site isn't a substitute.** Its Terms of Use (last updated 16 Jul 2025, read 22 Nov) are a disclaimer with no ban on automated access, but its Documents section holds the Constitution, lists of central Acts, ordinances, regulations and repeal lists, not the Acts' texts.
- **What it costs later, to decide at M3:** the 20 acts cite at least 211 amending Acts (T9's table), all to download by hand; 93 belong to the four colonial-era acts, 58 of them from before 1950. Without those four, about 135 PDFs with the principal Acts. The Gazette watcher needs a feed without a CAPTCHA; the fallback is a pull request opened when a new Gazette PDF lands in `sources/`.
- **Both permission emails went out on 21 Nov,** the Legislative Department's still asking about API Setu (its point 2). It went to India Code's support desk; a forward to legislative.gov.in's Web Information Manager, the address its Contact Us page gives for the website, withdraws point 2 (`permission-requests.md`, request 3, sent 22 Nov). The API Setu sign-up steps are gone.

## 2026-11-22 (evening): T18's sources and the Gazette's layout

- **The IBC's sources are IBBI's copies.** IBBI publishes the Code, every amending Act and a consolidated Code after each one; its terms of use are a disclaimer and its copyright policy is empty. Downloaded with your approval, 16 files, into `sources/ibc/` (git-ignored). The ordinance-stage consolidations are skipped: each ordinance was replaced by an Act.
- **IBBI's consolidated copies are the comparison at every step, not only at the end:** 17 Aug 2018, 6 Aug 2019, 13 and 18 Mar 2020, 23 Sep 2020, 12 Aug 2021. Nothing from them is published.
- **Margin notes go where a consolidated text has them:** the heading run into its section ("2. Application.—"), as the parser already reads DoPT's RTI text, and an Act's number after its name, as M0's RTI files have it ("(19 of 1923)").
- **The text layer is kept as it is, except for typesetting:** "( 5)" becomes "(5)". An unknown glyph (U+FFFD) isn't guessed at: the pages that have one are reported (audit, 24 Nov; none of the 28 PDFs has one). Words run together in the PDF ("thecosts") stay run together; splitting them would need a dictionary and could be wrong.
- **`--gazette` is a mode of `ingest/pdf.py`, not a new file.** The parser needed one change: in act mode, a Part's title stops at "CHAPTER I".

## 2026-11-22 (night): T18's replay

- **Words that occur more than once need `every`.** "At both the places where they occur" and "wherever they occur" set it; without it, a word operation on words that occur twice in its target is an error, not a guess. The schema has the optional field; M0's operations don't use it and replay as before.
- **The executor matches whole words.** "payment" no longer matches inside "repayment".
- **A whole section is a file:** INSERT_NODE, SUBSTITUTE_NODE and OMIT_NODE on `s.29` add a file beside it, replace it, or delete it; a block starting "CHAPTER" adds a Chapter folder with its README. `/heading` targets a section's heading ("in the marginal heading").
- **"The Explanation" of a provision is found inside it when it is the only one,** because contract 2 nests a closing Explanation under the last clause. The same for a proviso. Contract 2 still can't nest a provision under an Explanation; that waits for the contract to change.
- **The comparison counts a difference against the replay only if the 2016 text didn't already have it** against the same consolidation. The Gazette wins on words, as decided on 21 Nov, so IBBI departing from an amending Act is listed, not fixed.
- **Scans are read with Tesseract** (installed on this machine; on PATH elsewhere), through the same margin layout as digital pages. OCR text isn't trusted for quoted words.

## 2026-11-23 (night): T18, the rest of the IBC

- **The 2019 Act is transcribed from its scan,** not OCR'd: three pages, read from the page images and checked word for word against Tesseract's text (decision of 22 Nov: OCR text isn't trusted for quoted words). The transcription is a source file, in `sources/ibc/`.
- **`last` joins `every`:** "occurring at the end" applies a word operation to the last occurrence. Both are optional fields in the schema.
- **Provisos and Explanations that contract 2 nests differently are found only when exactly one fits:** an Explanation printed after a proviso is its sibling, so "in the second proviso, in Explanation I" falls back to "Explanation I"; the proviso of an Explanation is the first after it, before the text leaves its depth; a substituted or omitted proviso or Explanation takes the labelled list printed after it. A labelled target that skips a level ("clause (c)" of s. 224) is found when the provision has only one such label.
- **IBBI's departures from the amending Acts are listed, not followed.** The Gazette wins on words (21 Nov).
- **POCSO's sources:** the Ministry of Women and Child Development lists the Act (2.77 MB) and the 2019 amending Act (1.08 MB) at wcd.gov.in/documents/legislations; its copyright policy is the standard permission-by-email one. Not downloaded: waiting for your approval. The other amending Acts (the Criminal Law (Amendment) Acts, 2013 and 2018) and the Arbitration Act's are still to find; the Department of Legal Affairs' site refused automated browsing.

## 2026-11-23: POCSO

- **POCSO's base text is rebuilt backwards from India Code's footnotes,** because no clean copy of the 2012 Act was found (the ministry's is a badly OCR'd scan; the e-Gazette doesn't index it). Checked against the scan's OCR (95.5% of words in order) and kept silver: a forward replay on it tests the amending Act's instructions, not the base.
- **India Code's consolidated text is used locally for this test only,** as T18 intended ("compared with India Code's current text"). It came from the Jharkhand High Court's site, not from India Code, and nothing from it is published.
- **The comparison also takes a folder of law files,** compared file by file, when the consolidation has been parsed already.

## 2026-11-23: The Arbitration Act

- **Sources other than the e-Gazette, when the e-Gazette needs a click:** a High Court's copy of the consolidated text and PRS India's copies of the amending Acts, downloaded at your request ("try to do it on your own"). PRS isn't a government site; its copies are the Legislative Department's PDFs, and their sizes match the e-Gazette's. Kept local.
- **Rebuilt bases stay silver.** The Arbitration Act's 1996 text, like POCSO's 2012, is rebuilt from footnotes; a forward replay on it tests the amending Act's instructions, and the parts the footnotes don't quote (18 placeholders) can't be tested. The e-Gazette's scan of the 1996 Act would check it.

## 2026-11-23: Hand-downloaded Gazette copies

- **The e-Gazette files you download go in `sources/` under dated names,** with "downloaded by hand" and the Gazette ID in `SOURCES.txt`.
- **A replay step can take one Act's provisions out of an amending Act that amends several:** `act.txt::Protection of Children from Sexual Offences Act` keeps only the provisions that name it (the Criminal Law (Amendment) Act, 2018 also amends the Penal Code, the Evidence Act and the Code of Criminal Procedure).

## 2026-11-23 (late): Excerpts, and one section replaced by several

- **An amending Act can be replayed from an excerpt** when only one of its sections touches the law and the rest can't be read cleanly: the enacting formula and that section, transcribed from OCR and checked word by word, with a first line saying so (`sources/pocso/2013-04-02-criminal-law-amendment-act-2013-s29.txt`). The reader takes the first section it finds, not only s. 1.
- **A section replaced or inserted by several ("the following sections shall be substituted") makes a file each.**
- **An amendment "to Act N of YYYY" is skipped,** like "of Act N of YYYY": it amends an amending Act, not the law being replayed.

## 2026-11-23 (night): T19's format

- **Targets in the model's output are the IDs the input shows,** found by the executor and rewritten (`s.18/explanation` is shown, and written, as `s.18(1)(g)/explanation`). Every target is then in the example's list of targets, which is the enum for constrained decoding, with one exception: an operation can name what an earlier one in the same output made ("clause (a) shall be re-lettered as clause (ab) ... and before clause (ab) ..."). T26's decoder has to allow those.
- **The law shown is what the provision names outside its quotations, in full, and the neighbours' headings only.** "section 7 or 9" inside a quotation names nothing.
- **Silver needs the changed files to be there at the next consolidation:** a Schedule inserted in 2019 and omitted in 2021 was checked by nothing.
- **Comparisons with parsed law files are word by word,** like comparisons with text.
- **"The opening portion" and omitting a Chapter wait for an Act that has them** (M2.md listed them for T19).

## 2026-11-24: After the audit

- **The executor checks every operation against `ops.schema.json`,** which is now the only list of operations and their fields. A field the schema doesn't give an operation is refused, not ignored.
- **A target two provisions share is refused,** not resolved to the first: Schedules repeat their labels.
- **The baseline records a miss rather than half-apply:** a label range it can't count, and a quoted block that never closes.
- **Silver and unchecked examples are written to separate files.**
- **M2.md's decisions 3 to 6 are revised** as the audit proposed (2.1 to 2.4): the gate's "non-formulaic" is the readers' blind label, not the baseline's failure; everything is scored on the law it produces; the baseline's commit is frozen with IndiaAmend-200; silver needs the provision in force at the check. They're the plan's defaults until you change them.
- **`model/build-replays.py` makes `out/` from `sources/`,** and `notes/sources.sha256` pins the sources. `sources/` itself still has one copy, on this laptop.

## 2026-12-02: T20's sources and replays

- **New kinds of source, kept local:** archive.org's mirror of the e-Gazette (Public Resource's `gazetteofindia` collection) and Wayback Machine copies of government files whose live links are gone, alongside the regulators, High Courts, PRS and WIPO Lex already used. Each was downloaded with your approval.
- **The Legislative Department's retyped "accessible versions" of the 80th to 89th Amendments aren't used as the Acts' text:** they carry typos the Gazette doesn't. A Gazette copy comes first, from archive.org's mirror or the e-Gazette by hand; `model/t20-constitution.sh` skips an Act that has only a retyped copy.
- **archive.org's "text" copies of 2000–2002 Gazettes are scans with an OCR layer** ("April, 19%"), so they are transcribed from the page images like any scan, the OCR layer serving as one more reading to check against.
- **A Gazette's typesetting is normalised, its words are not:** "243.ZQ." is written "243ZQ."; the 97th's "memebrs" and "conterminous" stay.
- **Any consolidation with India Code's footnotes gives a silver history:** `engine/rebuild.py --act NAME DATE TEXT OUT URL`. An amending Act is checked against the history before it plus its own commits only, so instruments that commence between its first and last commits don't count against it.
- **The baseline isn't changed for what T20's Acts show** (M2.md decision 5): they're the held-out Acts IndiaAmend-200 is drawn from. Two fixes that change no reading went in: `list_kind` no longer crashes on a two-letter label after a one-letter one (the 100th), and the parser finds "Be it enacted" and "It is hereby enacted" as well as "BE it enacted" (UIDAI's Aadhaar Act; the NI Act, 1881).

## 2026-12-04: T21's draw

- **IndiaAmend-200's Acts are T20's 24 with a check** (19 Constitution amendments, the Competition Act 2023, three Companies Acts, Aadhaar 2019 Part II, NI 2015; the Motor Vehicles Act has no consolidation). Every provision of them is test data, drawn or not, so none of T20's checked replays becomes training silver (decision 5).
- **The draw is one seeded order (seed 21) over all 331 provisions.** The hard half walks the ones the baseline doesn't match, labelling each, until 100 are hard against their gold; one whose gold the baseline turns out to reproduce (the check was wrong) is formulaic instead. The formulaic half is the first 100 baseline-right provisions in the same order. `eval/indiaamend.py` does both.
- **A provision is excluded, not labelled, when the law it shows isn't law:** a silver history's placeholder, a consolidation's footnote marker ("a shareholder 2[or a member]") or a file that is only its heading, in a file the provision names or changes. A neighbour shown by its heading alone doesn't count. Base defects found while labelling (a section missing, clauses glued together, the change already there) and provisions that amend nothing are excluded by hand, each with its reason in the manifest.
- **Gold labels are drafted from the baseline's own extraction, never retyped,** and kept in `out/indiaamend-200/labels/` (Act text, so local: decision 8); the manifest pins their hash. Where the Act misquotes the law ("equality of votes" for "an equality of votes"), the operation uses the law's words; where the check departs from the Act's words, the label records the departure and the Act wins. Where literal application would print "space;.", the gold reads as the consolidation does and says why.
- **A new Part's provisions are articles where the Part goes into the Constitution** (`ops.section_file`), and "article 371-I" names art. 371I in an input (`examples.named`).

## 2026-12-04: T21's bases mended

The first labelling pass found most of the provisions it lost were lost to the bases, not the baseline (results, 4 Dec). The parser and the rebuild now read what India Code's and the Gazette's prints did to them; on every other law the parse and the silver history come out as before, the Constitution's included, checked file by file.

- **A bracket opened on words or a clause closes with its section.** India Code prints the Companies Act's s.137(3) as "shall be 6[shall be liable to ..." and s.132's "1[(3A) ..." and never closes either; a stray "]" 51 sections on closed them, and undoing their footnotes deleted ss.138–188. Only a bracket that opens a whole section ("1[350A. ...") may span sections. A stray "]" stays in the text, as before ("five lakh rupees]." in s.188(5)).
- **"ibid." means the recent note with its date when the note before has another:** "Ins. by Act 1 of 2018, s. 77 (w.e.f. 9-2-2018)", then Act 29 of 2020's note, then "... by s. 77, ibid. (w.e.f. 9-2-2018)". Three such notes had dated the Companies (Amendment) Act, 2020's first commit to 2016, and two more put a 2018 change under the 2019 Act. A retrospective date ("Act 3 of 2016 ... w.e.f. 23-10-2015") is unaffected: the note before has it too.
- **A commencement note's number glued to a section's** ("553B. Appeal", one note on "153Q.", "153-S.", "153T.") and a star glued to a word ("such place* as") are footnote markers. Unfound, they left the Competition Act's Chapter VIIIA unparsed in both consolidations. A note that commences sections ("20-5-2009, vide S.O. No. 1242(E)") marks them even where its number also opens a bracket on the page: the 2023 text's "1[" there had kept 53-O and 53P glued.
- **Clauses omitted with no label printed** ("(b) ...", "2* * * * *", "(d) ...") no longer glue the next clause to the one before it, however many went: after the stars any later label of the kind counts ("(k)" after "(g)", Competition s.63(2)). Competition ss.27, 28, 51, 63; Companies ss.26, 92, 248, 342 and others; the IT Act's s.2 and s.87.
- **A running head is a line that heads a third of the pages** ("N The Aadhaar (Targeted Delivery of Financial and Other", "[Sec. 53"), dropped like the Constitution's. UIDAI's consolidation had them inside twenty sections.
- **A heading that lost its full stop before "—(1)"** gets it back: the Aadhaar Act as gazetted prints "54. Power of Authority to make regulations—(1)", which glued s.54 into s.53.
- **The Constitution's silver repository is rebuilt from its yaml.** `out/constitution-silver` was built on 22 Nov from an earlier history than `out/constitution-silver.yaml` (24 Nov): it lacked art. 371I and kept arts. 131A, 226A and 228A, which the 43rd Amendment omitted. T20's Constitution bases came from it.
- **Exclusions for a fixed defect are superseded, not deleted:** they move to `out/indiaamend-200/superseded.json` with their reasons, and the provisions are labelled again.
- **Left as they are, each an exclusion with its reason:** the consolidations' own misprints, which no rule reads back. India Code's Companies Act prints s.132(3B) and s.379 each a "]" short; on the page of s.452 its markers run one ahead of its footnotes ("2[Provided" for note 1); it credits s.247(3)'s new words to the commencement notification, unquoted; and its "The Proviso ins. by s. 27, ibid." in s.135 follows a 2019 Act's note of the same date, though the 2020 Act's s.27 inserted it. Also left: Chapter XXIA's Parts, which the parser files outside the Chapter (one provision), and a base dated to an Act's first commencement, which lacks what another Act brought into force later but before this provision (s.135(6)–(8)).

## 2026-12-04: The IT (Amendment) Act, 2008, the 26th Act

T21's hard half was 56 short with no usable provision left, so T20 takes the one more Act whose texts were already here: the IT (Amendment) Act, 2008 (Act 10 of 2009), Parts I and II, against WIPO's 2023 consolidation of the IT Act.

- **Its text is a transcription.** MeitY's Gazette copy is a scan with no text layer: transcribed from the page images (`sources/it-act/amendment-act-2008.transcribed.txt`, local by decision 8) and checked word by word against Tesseract's reading. As for the Constitution's scans, margin headings are run in and marginal citations ("2 of 1974.") left out, so where the check prints a citation in the text ("the Code of Criminal Procedure, 1973 (2 of 1974)") the Act's words win, a departure. Misprints stay as printed and are listed on the file's first line ("substiuted", "preventation", "whcih").
- **Three things the parser and the rebuild now read.** WIPO prints "CHAPTERVII" with no space, which lost Chapter VII; it ends lines leading into clauses with an en dash ("shall–"), which glued every first clause "(a)" in 30 files to the line before, so a line ending "–" now ends one as "—" does; and it credits "Ins. by 10 of 2009, s. 45" without "Act", which had put ss.84A–84C in the Act of 2000. The Constitution's parse, and every other law's parse and history, come out as before, checked file by file.
- **The law before is the history's, filled from the Act as gazetted in 2000.** The rebuilt history knows the text before the 2008 Act only where a footnote quotes it; elsewhere it has "not quoted in the footnote", which excludes the provision. `check-base` fills those from WIPO's PDF of the 2000 Act, where a provision of the 2008 Act needs it: thirteen files in part or whole, by hand from the plain text where the parse of that PDF lost lines (it draws some margin notes and body lines as one run, and its s.69 swallowed lines of ss.70 and 71); ss.16, 20, 79, 92–94 and the Third and Fourth Schedules, which the history has no file for; and two slips where the history's words before the Act are not the 2000 text's that the Act quotes (s.17(4) without "and"; s.29(1) "rules and regulations" for "rules or regulations"). A file whose check has a later Act's placeholder of its own (the Finance Act, 2017's, the Jan Vishwas Act's) is not filled: its provision can't be checked either way. `check-after` is the history's text after the Act, with every file the Act left alone taken from `check-base`. The recipe, fills and all, is local beside the text (`out/t20/it-act/it-base.py`, `it-2008.sh`).
- **A Chapter's heading has no ID in contract 2**, so the executor can't change one: the four provisions that do (Chapters II, IX and X, and the Chapter XII the Act replaces with XII and XIIA) are excluded as out of its reach. If later Acts bring more, `chapter-x/README.md` wants an ID (`ch.X/heading`) in contract 2 and the executor.

## 2026-12-04: Three statutory pairs from India Code, T20's 27th to 29th Acts

The hard half was still 50 short. India Code holds three principal Acts both as printed before an amending Act and as consolidated after it, with nothing else amending them in between: the Motor Vehicles (Amendment) Act, 2019, the Waqf (Amendment) Act, 2025 and the Biological Diversity (Amendment) Act, 2023. Eight files, downloaded by hand with their sources listed (`sources/*/SOURCES.txt`, local by decision 8).

- **Four things the parser and the rebuild now read in India Code's prints.** It stamps "IndiaCode" on every page it serves, mid-line too, which `ingest/pdf.py` drops. Its Motor Vehicles Act credits changes "by Act of 54 of 1994", which names Act 54 of 1994. A "STATE AMENDMENT" note, up to the next section, is a State's own law, not the Act's, and is dropped from the parse. A change with no in-force date goes at the date its instrument was issued ("Subs. by Notification No. S.O. 475(E) dated 1-7-1989") before falling back to its year.
- **Waqf needs no history.** India Code's copy of the Waqf Act, 1995 before 2025 (Uttarakhand's) is the law before, and its 2025 consolidation is the check, both parsed. The Act's text layer splits or glues ten words ("a ny", "jurisd iction", "waqifor"), mended before the replay (`out/t20/waqf/fix-act.py`).
- **Motor Vehicles and Biological Diversity are rebuilt histories, filled as the IT Act's was.** `check-base` fills each "not quoted in the footnote" from a printed text before the Act (Chandigarh's copy of the Motor Vehicles Act before 2019; Tamil Nadu's copy of the Biological Diversity Act as enacted), aligning words, wherever the check after has no placeholder of its own. Files the history never had, because the Act omits or substitutes them whole, come whole from the printed text: for Motor Vehicles, old Chapters X and XI, s.75, ss.191 and 195 and the Second Schedule; for Biological Diversity, s.18. So do files where the history slips: Motor Vehicles s.166 already has the (3) the Act inserts, and s.94; Biological Diversity s.13 lacks the (2) the Act substitutes (India Code notes it "Ins."), and s.24 is placeholders throughout. Four Motor Vehicles slips are fixed by hand where the history's words are not the ones the Act quotes: ss.41, 135, 193 and 194. `check-after` is the history after the Act, with every file the Act left alone taken from `check-base`, and the check's own slips mended where its footnotes say what was there. Motor Vehicles s.199B, which the history lost, is rebuilt from India Code's current text less a 2026 Act's words, and s.94 loses a footnote's "3[...]" brackets, left in the text. Biological Diversity's s.18 had been parsed into Chapter IV's heading ("Authority—(1)", no full stop) and is split back out. The recipes are local beside the texts (`out/t20/mv-act/mv-base.py`, `out/t20/biodiversity/bd-base.py`).
- **The Biological Diversity Act as enacted is read with pdftotext.** Tamil Nadu's copy is a Word print whose words `ingest/pdf.py` splits ("biologi cal"). `pdftotext -raw` reads it cleanly, and `out/t20/biodiversity/enacted.py` lays it out as the Gazette does. That means dropping India Code's stamp, which runs down the margin one letter per line, and joining marginal headings set on their own lines to their sections. The copy drops Chapter V's heading, so its files are found by name. Its s.18(3) prints "may-(a)", gluing (a) to (3), which is split. The 2023 Act's own text layer glues two words four times ("ANDWHEREAS", "DiversityAct"), mended before the replay (`fix-act.py`).
- **Chapter headings stay out of reach.** Three more provisions are excluded for it: Motor Vehicles ss.50 and 51 (old Chapters X and XI, omitted and substituted whole) and Biological Diversity s.4 (Chapter II's heading). That makes seven in T20, enough to give `ch.X/heading` an ID in contract 2 in M3.

## 2026-12-04: IndiaAmend-200's hard half frozen at 94

- **The hard half is what exists, M2.md's fallback for too few hard items.** Every usable provision of T20's 29 Acts is labelled, and India Code showed no fourth clean pair. So the set is frozen with 94 hard items and 100 formulaic, and keeps its name. `eval/indiaamend.py` now writes the set when nothing is left to label even if the hard half is short, and says by how much. It still stops while a provision waits for a label, a label fails, or the formulaic half is short.
- **More Acts in M3 make IndiaAmend-v2,** a new freeze with its own manifest. This one stays as pinned, so the scores M2 reports on it stay comparable.

## 2026-12-30: The Legislative Department's first reply

- **Not permission yet.** On 25 Nov the Web Information Manager of legislative.gov.in passed the request to the India Code Section "for necessary action". No answer from that section so far, so nothing parsed from the Constitution PDF is published.
- **India Code's support address rejects mail** (delivery failure, 24 Nov), so the request reached the Department only through the forward of 22 Nov. The follow-up went to both officers in that thread on 30 Dec (`permission-requests.md`).

## 2026-12-31: The Gazette watcher

- **It reads PRS Legislative Research's list of Acts,** one request a day and one per new Act. Its robots.txt allows the page and asks for 10 seconds between requests; its footer gives CC BY 4.0 (and also "All Rights Reserved"). PRS publishes no terms page that could be found. India Code and the e-Gazette stay out until permission; sansad.in and pib.gov.in refuse automated requests, so they were left alone.
- **A proposal is a pull request that adds `proposals/ACT/LAW/`** (edits, diff, report). It doesn't change `history/`: a person writes the entry there after checking it. Merging can't publish a wrong law by itself.
- **It covers the laws in `history/`,** two today, and uses the rules only. The model stays out of the daily job: the 4B needs a GPU, or a 4-bit build nobody has scored.
- **An Act that amends one of our laws in passing** is found by the law's name in an amending sentence, as the Data Protection Act's s. 44(3) was. A table of amendments, as in the Jammu and Kashmir Reorganisation Act's Fifth Schedule, isn't read, but the run fails and says the Act names the law.
- **The alert is a failed run,** which GitHub mails out. The Acts already read are kept in the Actions cache; if that is ever lost, the next run takes the whole list as read, so an Act new that day would be missed.
- **It runs daily from 31 Dec (your call),** at 08:47 in India. Opening pull requests also needs a repository setting.

## 2027-01-02: Permission, and every law in the reader

- **Permission isn't needed for the law texts.** A lawyer the project asked said so. Still to confirm in writing: whether that covers the official copies' footnotes as well as the law's own words, and whether any condition applies, such as adding commentary or naming the source. India Code's ban on scripted access is a site rule, not copyright, so it stands.
- **Published on 2 January 2027 (your call):** the Constitution and 53 of the 56 Acts. Held back, because their copies miss major later changes: the Benami, Prevention of Corruption and SC/ST Atrocities Acts. Each later publication needs its own yes.
- **Rebuilt laws go to the reader straight from their history files** (`publish/silver.py`), not through a git repository each. The reader has to say things a commit can't, and the 56 Acts have no repository under `india-law` yet.
- **The reader says what it doesn't know.** It gives the newest dated change in the copy, whether the Act has been repealed, and where earlier words aren't recorded. It never shows a guessed day as a date, and never says "in the law today" about a rebuilt law.
- **Assent isn't commencement.** An Act's first version is dated by its assent, and the page says the source doesn't give the day each section took effect.
- **The hand-made history wins** where both cover a change: the Preamble and article 15 keep their checked words, dates and sources.
