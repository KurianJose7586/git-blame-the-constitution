# Results

Every number produced, and how it was obtained. Append as you go. Never round in the model's favour.

## 2026-11-21: M0's history replayed through the regex baseline and the executor (T16, T17)

**How:** `uv run engine/replay.py history/constitution.yaml history/rti-act.yaml`. For each amending provision in M0's history that has its text (4 Constitution amendments, 5 sections of 3 amending Acts and 7 notifications on the RTI Act), the regex baseline turns the text into edit operations, the executor applies them to the law as it stood before, and the result is compared with the hand-made text after. Three grades: exact; equal after mapping curly quotes to straight and collapsing whitespace; same words (lower-cased letters and digits only).

| | Count |
|---|---|
| Amending provisions | 16 |
| Baseline produced operations for every instruction, none unparsed | 16 |
| Exact match | 12 |
| Match after normalising quotes and whitespace | 13 |
| Same words | 15 |

The four that aren't exact:

- **103rd Amendment, s. 2:** matches after normalising quotes. The amending text in the history file was typed with straight quotes; the article has curly ones.
- **G.S.R. 726(E) of 2008 and 673(E) of 2016:** same words. The notifications put the full stop outside the quote ("26. Strategic Forces Command".), so the entry comes out without one; the history keeps the consolidated form with a full stop (decision of 21 Nov: the primary text wins on words, not punctuation).
- **DPDP Act, 2023, s. 44(3): no match, by one line.** "For clause (j), the following clause shall be substituted", applied literally, replaces clause (j) and leaves the proviso after it. DoPT's consolidation, which the history follows, also drops the proviso. The difference is exactly the contested question of whether that proviso survives.

**Caveats, so nobody rounds this up:** 16 provisions is tiny, and the baseline's rules were written while reading these same 16 texts, so this is in-sample and says nothing yet about how far formulaic drafting goes (experiment E2). E2's numbers come from T18's three acts and from India Code's footnotes across the 20.

## 2026-11-21 (night): The whole current Constitution parsed (T12, T13, T15; E1 on one document)

**How:** `uv run ingest/pdf.py sources/coi-2026-09-10.pdf out/coi.txt`, then `uv run engine/constitution.py out/coi.txt out/constitution-current`. The source is the Legislative Department's "The Constitution of India (as on 10 September 2026)", 402 born-digital pages. Parsed: pages 32–283, the Preamble to article 395. Not parsed: the Schedules. The output stays in `out/` (git-ignored) and isn't published (T10).

| | Count |
|---|---|
| Articles written as files | 471 |
| Omitted articles (no file; listed in report.json with their notes) | 31 |
| Omitted Parts (VII) | 1 |
| Omitted clauses ("(f)* * * * *"; no line) | 20 |
| Sub-headings ("Right to Equality"; listed, not in files) | 39 |
| **E1, words:** article files whose words equal their source text's, after the stated removals (footnote markers and brackets, omission stars, an omitted clause's label) | **471 / 471** |
| **E1, round trip:** provisions that `structure()` reads back to the same depth and text | **1812 / 1812** |
| Footnotes | 499 |
| … recording a change (substituted, inserted, omitted, added, re-lettered, renumbered) | 477 |
| … of those, instrument found ("ibid." resolved to the one before) | **477 (100%)** |
| … of those, with an in-force date | 461 (the rest: "with retrospective effect", or not yet in force) |
| … of those, not yet in force ("date to be notified", "shall stand substituted") | 18 |
| Other notes (references, judgments, remarks: "See C.O. 41") | 22 |
| Footnotes whose marker wasn't found on its page, or markers without a note | 0 |
| Brackets the source never closes (closed where their article, Chapter or Part ends) | 9 |
| **Against M0:** Preamble, Part III heading and Article 15 byte-identical to the files M0 built by hand | **3 / 3** |
| **Against M0:** footnotes.yaml lines whose footnote the parser links to the same act and section | **8 / 8** |
| Instruments named: Constitution amendment Acts / other Acts / Constitution Orders | 85 / 21 / 1 |
| Substitutions where both the old words (from the footnote) and the new words (in brackets on one line) are known | 109 |

Tests: `tests/test_parse.py`, 13 tests, two of them on the whole PDF (skipped when `sources/` is missing). All 30 tests pass.

**Caveats, so nobody rounds this up:**

- **E1 checks the parser against the extracted text, not the text against an independent copy.** An extraction error passes E1. The only independent check is the M0 cross-check, which covers 2 of 471 articles. Extraction order was wrong on 23 of the 252 pages and is fixed by sorting lines by height (see observations); pages 1 and 336 couldn't be matched and keep pypdf's order (neither is in the parsed range).
- **KICKOFF's T13 asks for a round trip on 30 acts.** This is one document, the biggest, and the parser is Constitution-specific (Parts, Chapters, articles). Acts need sections and Schedules.
- **The round-trip number checks `structure()` against itself:** it shows the files read back stably, not that the nesting is legally right. Known: a proviso after lettered clauses nests under the last clause (contract 2's rule); art. 371A(2)(e) starts "(e) (i) one of the members", so (i) stays inside (e)'s line.
- **The footnote parser was written while reading these footnotes,** so 100% is in-sample. T15's done-when is the three T18 acts, not run yet. "Instrument found" isn't checked note by note; the list of 107 instruments was read by eye.
- **The oath forms in arts. 60, 69 and 159 stack their alternatives** ("swear in the name of God" over "solemnly affirm"). Read in order, the alternative lands mid-sentence: "faithfully execute the office solemnly affirm of President". Every word is there; the layout isn't.
- **Provisions inserted but not yet in force are in the files as printed** (arts. 330A, 332A and 334A by the 106th Amendment, for example), and their footnotes are marked pending in provenance.json.

## 2026-11-22: The Schedules, a silver history of the whole Constitution, and the parser on an Act

### 1. The whole Constitution, Schedules included (T13, T15)

Same command as above; parsed pages now run to 381, the end of the Twelfth Schedule. Fixed since yesterday: the oath forms now read "swear in the name of God / solemnly affirm"; "(2)(a) There shall be" (art. 239AA, and arts. 6, 112, 233A, 371A) is a clause and its first sub-clause, where before everything after it ran together. Word checks hadn't caught that, because no words were lost.

| | Count |
|---|---|
| Files | 532: 471 articles, 12 Schedules, 48 Part and Chapter headings, the Preamble |
| **E1, words:** article and Schedule files whose words equal their source's | **483 / 483** (over the wrong 471 articles until 24 Nov: see there) |
| **E1, round trip:** list items that `structure()` reads back the same, each list on its own | **2760 / 2760** |
| Footnotes | 772 |
| … recording a change, with the instrument found | **732 / 736** (the 4: three state-government notifications and one "s. 74 and Fourth Sch. of" an Act) |
| Brackets the source never closes / closes twice | 27 / 2 (the extra "]" are on pp. 330 and 375) |
| Against M0: Preamble, Part III heading, Article 15 | still byte-identical |

The Schedules' tables (First, Fourth, and the Sixth's table of tribal areas) come out a row per line. Where a "Name" cell wraps ("The Andaman / and Nicobar / Islands"), its pieces interleave with the next column's text: every word is there, but not in reading order.

### 2. A silver history of the whole Constitution, rebuilt from its footnotes

**How:** `uv run engine/rebuild.py out/coi.txt out/constitution-silver.yaml`, then `uv run publish/build_repo.py out/constitution-silver.yaml out/constitution-silver`. Each footnoted change is undone on today's text, newest first. An insertion comes out; a substitution or omission puts back the words its footnote quotes; where it quotes nothing, a bracketed placeholder ("[before The Constitution (Seventh Amendment) Act, 1956, s. 2: not quoted in the footnote]") stands in, so blame is still right. Compound notes ("Ins. by the 38th Amendment … and omitted by the 44th") are two changes.

| | Count |
|---|---|
| Commits (one per section of each instrument) | 441 |
| Changes undone: words put back as quoted / insertions removed / placeholders | 261 / 268 / 242 |
| Changes that couldn't be undone (listed in the report) | 11 |
| ~~Replayed forwards, the history gives today's text~~ | ~~exactly~~: true by construction, withdrawn 24 Nov |
| The rebuilt 1950 text | 393 of 395 articles, Schedules 1–8, 160 placeholders |
| **1950 Article 15 against M0's hand-made one** | **identical** |
| 1950 Preamble against M0's | identical but for one letter: "Unity of the Nation", the footnote's misquote of the 42nd Amendment (observed 21 Nov) |

`git blame` on Article 19 in the result names the First (1951), Sixteenth (1963), Forty-fourth (1978) and Ninety-seventh (2011) Amendments on the right lines.

**Caveats:** silver, not gold, and local only.
- **Placement, not enactment.** Commits sit at in-force dates; the footnotes give no enactment dates, so the trailers say "Enacted: unknown". A change inside another change's brackets is placed after it whatever the dates say: the 70th Amendment changed art. 239AA "w.e.f. 21-12-1991", before the 69th inserted it (1 Feb 1992).
- **Footnotes' words are evidence, not text.** The Preamble's "Unity" shows one misquote; others won't be visible without the amending Acts.
- **What can't be rebuilt.** Art. 238 (Part VII) isn't in today's text at all; the original art. 243 is hidden behind a compound note ("Original Part IX … omitted … Part IX ins. by the 73rd"). Changes noted as "amended in its application to the State of Assam" aren't changes to this text and are skipped.
- **Ordering among same-day changes** follows the Act's year, then nesting, so two changes on one day by Acts of the same year can be swapped.

### 3. The parser on an Act: the RTI Act from DoPT's text

**How:** `uv run engine/constitution.py --act sources/rti-act-dopt-2025-11-18.txt out/rti-act-current`, the text extracted from DoPT's consolidated PDF in T7. Act mode: the preamble runs from "An Act to" to "BE it enacted", Chapters are folders, files are `section-NNN.md`, and parsing stops at the Bill's Statement of Objects and Reasons.

| | Count |
|---|---|
| Files, against M0's hand-built repository | 40 and 40, the same paths |
| E1 words / round trip | 33 / 33, 317 / 317 |
| Footnotes understood | 16 / 17 (the one: "Omitted by G.S.R. 235(E) dated 27-3-2008", which names no Act) |
| Files identical to M0's | 33 of 40 (35 after the fix below) |

The 7 that differ: 5 where M0 follows the Gazette over DoPT on purpose ("expedient", "suo motu", "(24 of 2019)", "thereunder", Second Schedule entries 8 and 27; see tests/official/rti-act/footnotes.yaml), and **2 slips in M0's published files** that the parser gets right: in s. 17 and s. 20, sub-section (1) isn't a list item (s. 20's reads "(1)Where", as DoPT printed it).

**Fixed later on 22 Nov:** the 2 slips are corrected in `history/rti-act.yaml` and india-law/rti-act is rebuilt. The parser now differs from M0 only in the 5 deliberate places.

## 2026-11-22 (evening): T18 started on the Insolvency and Bankruptcy Code

**Sources:** 16 PDFs from IBBI's own list (ibbi.gov.in, Legal Framework, Act), downloaded with your approval and listed in `sources/ibc/SOURCES.txt` (not committed): the Code as gazetted, its seven amending Acts (2017 to 2026) and a corrigendum, the J&K Adaptation Order, 2020, and IBBI's consolidated Code after six of the amendments.

### 1. The Code as gazetted, into law files (T12, T13)

**How:** `uv run ingest/pdf.py --gazette sources/ibc/2016-05-28-ibc-2016.pdf out/ibc/g-2016.txt`, then `uv run engine/constitution.py --act out/ibc/g-2016.txt out/ibc/code-2016`. The Gazette prints each section's heading and each cited Act's number in the margin; the extractor runs them in where a consolidated text has them ("2. Application.—", "Companies Act, 2013 (18 of 2013)").

| | Count |
|---|---|
| Sections / Schedules | 255 of 255 / 11, in 5 Parts and their Chapters |
| Margin headings placed | 267 (sections, and sections quoted in the Schedules) |
| Margin citations placed | 48 of 49 (the one: "Indian Penal" / "Code." wraps across lines) |
| **E1, words** / round trip | **266 / 266**, 1916 / 1916 |
| **Independent check:** words of the parse found, in order, in IBBI's consolidated text of 17 Aug 2018 | **53,996 of 54,257 (99.5%)** |

The 0.5% is mostly the 2017 and 2018 amendments themselves ("repaid" became "paid", new clauses), which is what the replay has to produce. Also in it: 10 words the Gazette PDF's text layer runs together ("thecosts", "threemonths"; pypdf's own text has them too), and spelling differences between the Gazette and IBBI ("maximisation"/"maximization", and IBBI's "(XXXVIII of 1939)" for the Chartered Accountants Act, 1949).

### 2. Experiment E2, held out: the regex baseline on the IBC's amending Acts (T16)

**How:** each amending Act extracted with `--gazette`, split into its sections, each section's wrapped lines rejoined into instructions and quoted blocks, then `engine/baseline.py`. The baseline's rules were written on M0's 16 provisions, before these were seen. Repeal-and-savings sections and amendments of other Acts are left out.

| Amending Act | Provisions |
|---|---|
| IBC (Amendment) Act, 2017 (Act 8 of 2018) | 8 |
| IBC (Second Amendment) Act, 2018 | 38 |
| IBC (Amendment) Act, 2020 | 12 |
| IBC (Second Amendment) Act, 2020 | 2 |
| IBC (Amendment) Act, 2021 | 15 |
| **Total** | **75** |
| **Fully understood (operations, nothing missed)** | **38 (51%)** |
| Partly understood | 10 |
| Not understood | 27 |

What the 37 misses need: inserting a whole new section, Chapter or Schedule (12; the executor can't add a file yet); a proviso or Explanation as a node, as in "for the proviso", "before the Explanation", "the Explanation shall be numbered as Explanation I" (10); "the words and figures", "the words, figures, brackets and letter" (7); a clause's block quoted on the instruction's own line (3); "at both the places where they occur" (1); the rest, instructions the rejoining split.

Not counted: the IBC (Amendment) Act, 2019 is a scan with no text layer (OCR isn't built), and the 2026 Act is printed as the Bill as passed, with line numbers that displace its section numbers (". (1)", "Code1"); it needs its own layout handling.

**Caveat:** "understood" means the baseline produced operations and missed no instruction, not that they're right. Whether they're right is the replay against IBBI's consolidated copies, which hasn't run yet. The split into provisions and the rejoining of lines are a script in progress, not committed.

## 2026-11-22 (night): T18's replay on the IBC, 2016 to 2021

**How:** `uv run engine/reconstruct.py out/ibc/code-2016 out/ibc/replay <amending Acts and =checkpoints in order>`. The Code as gazetted, then each amending Act's provisions through the regex baseline and the executor, compared word for word with IBBI's consolidated Code at each of its six dates. The 2019 Act is read by OCR (Tesseract) from its scan; the J&K Adaptation Order, 2020 isn't applied (it amends dozens of Acts at once); the 2026 Act is past the last checkpoint and its Bill layout isn't read yet.

A file "differs only where the Act as gazetted already did" when every difference left is one the unamended 2016 text already had against that consolidation: IBBI's spelling and typesetting ("judgement", "t h e", "co operation"), or its own slips against the Gazette. "New differences" are the rest: the replay's errors, and IBBI departing from the amending Act's words.

| Checkpoint (IBBI) | Files matching word for word | Before any amendment | Amended files | … matching | … differing only where the 2016 text did | … with new differences |
|---|---|---|---|---|---|---|
| 17 Aug 2018 | 201 of 299 | 181 | 44 | 20 | 15 | 9 |
| 6 Aug 2019 | 199 of 299 | 181 | 44 | 18 | 14 | 12 |
| 13 Mar 2020 | 197 of 300 | 179 | 48 | 18 | 15 | 15 |
| 18 Mar 2020 | 196 of 300 | 178 | 48 | 18 | 15 | 15 |
| 23 Sep 2020 | 197 of 301 | 178 | 50 | 19 | 15 | 16 |
| **12 Aug 2021** | **252 of 319** | 210 | **75** | **42** | **10** | **23** |

| Amending provisions | Count |
|---|---|
| Applied in full | 69 of 78 |
| Partly / failed | 5 / 4 |

**Up to 2018, every difference is explained** (the two Acts the T18 test replays, `tests/test_parse.py`):
- *Failed, on purpose:* 2018 Act s. 16, "after the words 'resolution professional'" in s. 22(3)(a), where the words occur three times ("interim resolution professional"); the executor won't pick one. 2018 Act s. 21, "for the word 'seventy-five'" in s. 28(3), where the Gazette's text layer has "seventy five". 2018 Act s. 22(vii), a proviso inside s. 29A's Explanation: contract 2 can't nest a provision under an Explanation, and numbering an Explanation ("shall be numbered as Explanation I") isn't an operation.
- *IBBI departs from the amending Act* (the instrument wins, decision of 21 Nov): "section 7, 9 or section 10" (IBBI drops "section"), "no payment of an unpaid" ("any"), "in specified form, act" (IBBI adds "shall"), "clauses (a) and (c)" ("clause (a) and clause (c)"), "shall form part" ("shall be form part"), "conforms" ("confirms"), "sub-section" ("subsection"), and Act numbers IBBI leaves out ("(12 of 2003)", "(36 of 1963)"). The Gazette's own typo "secton" (2018 Act) is corrected by IBBI.
- *Structure:* s. 2's last clause is followed by unlabelled text ("in relation to their insolvency ..."), which the parser joins to clause (e); substituting (e) drops it. The Gazette's x positions show it (flush left), but the parser doesn't use them.

**From 2019 on, not every difference is checked yet.** The 23 files with new differences in 2021, by first reading: about half are IBBI's (spelling, typesetting such as "t he rem unera tion", Act numbers it omits, "7or" run together in the Gazette's text layer); the rest are the replay's: the OCR'd 2019 Act (two provisions not understood, s. 12 targeted at "(J)" for "(1)", its s. 5 run into s. 4, a clause read as "(6)" for "(b)"), s. 29A's Explanations again, "occurring at the end" (2020 Act, s. 5(15)), the margin headings of two new sections (54H, 54N), s. 208's sub-section, and s. 54A's sub-clause numbering and s. 66, still to look at.

**What it took (held out, so this is the honest cost of the IBC):** the baseline needed whole sections and Chapters, provisos and Explanations as nodes, "the words, figures and letter", "at both the places" (now an `every` flag; without it, words that occur twice are an error rather than a guess), the marginal heading, "for sub-sections (7) and (8)", and context that follows the instruction list's own labels. The executor matches whole words only (before, "payment" would have matched inside "repayment"). M0's replay is unchanged: 12 exact, 13 after quotes, 15 same words.

## 2026-11-23 (night): T18 on the IBC, every difference to 2021 explained

**How:** as on 22 Nov, with the 2019 Act transcribed from its scan (below) and the 2026 Act read from its Bill layout and applied after the last checkpoint.

| Checkpoint (IBBI) | Files matching word for word | Before any amendment | Amended files | … matching | … differing only where the 2016 text did | … with new differences |
|---|---|---|---|---|---|---|
| 17 Aug 2018 | 201 of 299 | 181 | 44 | 20 | 15 | 9 |
| 6 Aug 2019 | 201 of 299 | 181 | 44 | 20 | 13 | 11 |
| 13 Mar 2020 | 200 of 300 | 179 | 48 | 21 | 12 | 15 |
| 18 Mar 2020 | 199 of 300 | 178 | 48 | 21 | 12 | 15 |
| 23 Sep 2020 | 200 of 301 | 178 | 50 | 22 | 12 | 16 |
| **12 Aug 2021** | **259 of 321** | 210 | **77** | **49** | **8** | **20** |

| Amending provisions | Applied in full | Partly | Failed |
|---|---|---|---|
| 2017 to 2021 Acts (83) | **80** | 2 | 1 |
| 2026 Act (71; no consolidation after it to check against) | 56 | 9 | 6 |

**Every difference at the 2021 checkpoint is explained.** Of the 20 files with new differences, 17 differ only where IBBI departs from the amending Act's own words, each checked against the Gazette text or, for 2019, the scan: "initiating" (IBBI "initiation"), "license", "clearances", "arrangements" (2020 Act; IBBI "licence", "clearance", "arrangement"), "having been fulfilled" (IBBI drops "been"), "incharge" (Gazette's text layer; IBBI "in charge"), "under Explanation I" (IBBI adds "the"), "any other law" (2018 Act; IBBI drops "other"), "For the removal of doubts" and "For the purposes" (2019 Act; IBBI drops "the", writes "purpose"), "section 7 or section 9" (2021 Act; IBBI drops "or"), "(ii)", "(iii)" in s. 54A (IBBI renumbers them), "secton" (the 2018 Act's typo, which IBBI corrects), "subsection", "register", "shall be form part", "t he rem unera tion", "fo rce", "1939", and the Act numbers IBBI leaves out ("(12 of 2003)", "(36 of 1963)", "(6 of 2009)", "(18 of 2013)", "(27 of 2006)").

The replay's own differences, all explained:
- **s. 2:** the unlabelled text after its last clause ("in relation to their insolvency ...") is joined to clause (e) by the parser, so substituting (e) drops it. The Gazette's x positions show it is flush left; the parser doesn't use them.
- **s. 66:** "after sub-section (2)" puts the new (3) after the section's closing Explanation, which contract 2 nests under (2); IBBI puts it before. Changing where a closing Explanation nests would change M0's published Article 15.
- **s. 208:** the 2021 Act inserts "after clause (c)" of s. 208, which has a clause (c) in both sub-sections; the executor won't choose.
- **s. 22(3)(a), s. 28(3)** (2018): "after the words 'resolution professional'" matches three places; the Gazette's text layer has "seventy five" where the amendment quotes "seventy-five". These two don't show as new differences, because the 2016 text already lacked the change.

**The 2019 Act, transcribed.** It is a scan. Tesseract reads it but misreads labels ("(6)" for "(b)", "(J)" for "(1)", "(@" for "(i)") and puts margin notes on the wrong lines, because the scan is skewed and the margins overlap the body's x range. So the three pages were read from the page images and typed out, in the extractor's format, into `sources/ibc/2019-08-06-amendment-act-2019.transcribed.txt` (not committed), then compared word for word with Tesseract: they agree except where Tesseract misread a label or dropped a word ("a", "(i)", "(1)"), each checked against the image. All 8 of its provisions apply.

**Held out once more: the 2026 Act.** Read before any rule was written for it, the baseline fully understood **56 of its 71 provisions (79%)**, partly 9, not at all 6, against 38 of 75 (51%) for the 2017 to 2021 Acts before T18's rules. After rules for what it showed (renumbering a clause, omitting several sections or clauses at once, replacing a marginal heading, four sub-sections substituted together, "occurring at both the places"), 64 of 71; 56 of 71 apply in full, with nothing to check them against until IBBI or India Code publishes a consolidation after 2026. What fails: words the Bill's text layer breaks with a space the repair can't decide ("t he", "pro ceeding"), words that occur twice ("period of", "liquidate"), "the long line" and "the opening portion" (no operation for them), a Chapter omitted, and amendments to the 2021 Act's (ca), which wasn't applied.

## 2026-11-23: T18 on POCSO, rebuilt backwards and replayed forwards

**Sources** (`sources/pocso/`, not committed): the Ministry of Women and Child Development's copies of the Act (a scan with someone else's OCR layer, unusable for parsing) and of the POCSO (Amendment) Act, 2019 (a digital Gazette copy); and India Code's consolidated text as of 28 Feb 2023, as hosted by the Jharkhand High Court. Neither the 2012 Act nor the Criminal Law (Amendment) Act, 2013 is in the e-Gazette's index.

**How:** with no clean copy of the Act as enacted, the 2012 text is rebuilt backwards from the consolidated text's footnotes (`engine/rebuild.py`, as for the Constitution), then the 2019 amending Act is replayed forwards on it (`engine/reconstruct.py`) and compared, file by file, with the consolidated text.

| | Count |
|---|---|
| Consolidated text parsed: sections, the Schedule | 47, 1; E1 48 / 48, round trip 221 / 221 |
| Footnotes; change notes understood | 21; 20 / 20 (Act 25 of 2019: 17, Act 34 of 2019: 1, Act 13 of 2013: 1, Act 22 of 2018: 1) |
| Rebuilt 2012 text: changes undone (words put back / insertions removed / placeholders) | 10 / 5 / 5, none lost |
| **Independent check:** words of the rebuilt 2012 text found, in order, in the scan's OCR | **7,318 of 7,664 (95.5%)** |
| **The 2019 Act replayed, held out:** provisions applied in full / partly / failed | **7 / 1 / 2 of 10** |
| Files matching the consolidated text word for word | **53 of 57** (46 before the replay) |

**Every difference is explained:** s. 1 (the J&K Reorganisation Act's omission), s. 42 and s. 42A (the Criminal Law (Amendment) Acts, 2013 and 2018) are instruments not to hand; s. 9 fails because **the 2019 Act misquotes the text it amends**, "communal or sectarian violance" (its s. 6; its s. 4 spells the same words right, and India Code applies both); s. 4 is a placeholder in the rebuilt text, because its footnotes don't quote the old section, and the Act renumbers it "as section 4(1)", an operation the executor doesn't have.

**Caveats:** the base is silver, rebuilt from the same consolidation the replay is compared with, so agreement shows the amending Act's instructions produce what the footnotes record, not that either matches the 2012 Gazette word for word; the 95.5% against the scan is the only independent check of the base. The baseline needed two more things from this Act: "re-lettered", and Roman numerals "(I)", "(II)" as a list of their own.

## 2026-11-23: T18 on the Arbitration and Conciliation Act

**Sources** (`sources/arbitration/`, not committed), found without the e-Gazette: the Tripura High Court's copy of the Act, which is India Code's consolidated text as amended by the 2015 Act only (every footnote cites Act 3 of 2016); and PRS India's copies of the amending Acts of 2015 (Act 3 of 2016), 2019 (Act 33 of 2019) and 2021 (Act 3 of 2021), the same sizes as the e-Gazette's files.

**How:** as for POCSO: the 1996 text rebuilt backwards from the consolidated text's footnotes, the 2015 Act replayed forwards on it and compared file by file; the 2019 and 2021 Acts replayed after it, with no consolidation to check them against.

| | Count |
|---|---|
| Consolidated text parsed: sections, Schedules | 90, 7; E1 97 / 97, round trip 680 / 680; 40 / 40 change notes understood |
| Rebuilt 1996 text: changes undone (words put back / insertions removed / placeholders) | 6 / 16 / 18, none lost |
| **The 2015 Act replayed:** provisions applied in full / partly / failed | **20 / 3 / 2 of 25** |
| Files matching the consolidated text word for word | **102 of 112** (89 before the replay) |
| **Held out, the 2019 Act** (no rule written for it): provisions fully understood | **14 of 15** |
| Held out, the 2021 Act | 1 of 3 |
| The 2019 and 2021 Acts replayed, unchecked: applied / partly / failed | 11 / 1 / 6 of 18 |

**Why the 2015 replay falls short, file by file:** the rebuilt base, not the replay, in most of them. Where a footnote says only "Subs. ..., for clauses (a) and (b)" (s. 37) or "for sub-section (12)" (s. 11), one unlabelled placeholder stands for what was replaced, so a later instruction that names (b) or (12) finds nothing; s. 9's placeholder lands inside its first line, so "Section 9 ... shall be renumbered as sub-section (1)" has no clean paragraph to wrap. And **India Code's footnote misquotes the old words** of s. 11(9), "the Chief Justice of India of India or the person ...", which the rebuilt base inherits, so the 2015 Act's correct quotation can't match (the Constitution's "Unity" again). Checking the base needs the Act as enacted: the e-Gazette's 1996 scan (Gazette ID 48447).

**What the 2019 and 2021 Acts need that the engine hasn't got:** inserting a whole new Part (Part IA, ss. 43A to 43M), so the 2021 Act's substitution of s. 43J has nothing to substitute; omitting a Schedule; "in the long line, for the portion beginning with ... and ending with ...".

New in the engine for this Act: "Section 9 ... shall be renumbered as sub-section (1)" (a RENUMBER of a whole section), "the Explanation to sub-section (2)", a closing double quote typeset as "’’", "(8),the following" with no space, an Explanation of clause (b) found under sub-section (2) where contract 2 nests it, and placeholders that say "Explanation.—" or "Provided that" when the footnote says what they replace. Words the text layer runs together more than once ("Insection", "Providedthat") are split when the separated form is clearly more common; hyphenated words don't count as pairs, so "cooperate" stays whole.

## 2026-11-23: The rebuilt bases checked against the Gazette

You downloaded two files from the e-Gazette by hand: the Arbitration and Conciliation Act, 1996 as gazetted (19 Aug 1996, Gazette No. 54, ID 48447; a scan with a text layer) and the Criminal Law (Amendment) Act, 2018 (ID 188472; digital).

| | Count |
|---|---|
| **Arbitration:** words of the 1996 text rebuilt from India Code's footnotes, found in order in the 1996 Gazette | 14,919 of 21,812 (68.4%) |
| … leaving out the Fifth to Seventh Schedules, which the rebuild didn't remove | **14,912 of 15,760 (94.6%)** |
| POCSO, for comparison: the rebuilt 2012 text against the 2012 scan | 7,318 of 7,664 (95.5%) |

**Why the Fifth to Seventh Schedules are still in the rebuilt 1996 text:** the 2015 Act inserted the Fourth to Seventh Schedules together, and India Code marks them with one bracket from the Fourth Schedule's heading to the end of the Seventh. The parser closes any bracket still open at a Schedule's end (a rule that stopped one note in the Constitution covering 838 lines), so only the Fourth comes out. Without those, the rebuilt base agrees with the Gazette as well as POCSO's does; the remaining 5% is the OCR layer's errors and the 18 placeholders.

**POCSO and the Criminal Law (Amendment) Act, 2018:** its POCSO provision (s. 25, on s. 42) is read correctly, held out, but can't apply: s. 42 was substituted by the Criminal Law (Amendment) Act, 2013 first, and India Code's footnote doesn't quote what it replaced, so the rebuilt 2012 text has a placeholder there. The 2013 Act would fill it. POCSO stays at 53 of 57 files matching.

## 2026-11-23 (late): POCSO's s.42, and the Arbitration Act checked to 2021

Two more sources, downloaded on your yes: the Criminal Law (Amendment) Act, 2013 as gazetted (a scan; the Government of India's copy that UNHCR keeps on ecoi.net), and the Arbitration and Conciliation Act consolidated "up to Act No. 3 of 2021" (WIPO Lex's copy of India Code's text; indiacode.nic.in timed out for you, and India Code doesn't list the 2013 Act).

**POCSO, every instrument replayed:** the 2013 Act's s. 29 (s. 42 replaced by ss. 42 and 42A), the 2018 Act's s. 25 (on s. 42), then the 2019 Act.

| | Count |
|---|---|
| Amending provisions applied | 10 of 12 (the 2013 and 2018 ones both apply) |
| Files matching India Code's consolidated text | 53 of 58 |

The five that differ, all explained: s. 1 (the Jammu and Kashmir Reorganisation Act, not to hand); s. 4 (a placeholder the footnotes can't fill); s. 9 (the 2019 Act's own "violance"); **s. 42**, where India Code has "liable to punishment **only** under this Act", a word none of the three Acts has (the 2013 scan read by eye as well as by two OCRs), and prints Arunachal Pradesh's state amendment inside the section; **s. 42A**, where India Code corrects the Gazette's "additon".

**The Arbitration Act, 1996 to 2021:** the rebuilt 1996 text, the 2015 Act, a check against the 2015 consolidation, the 2019 and 2021 Acts, and a check against WIPO's 2021 consolidation.

| | Count |
|---|---|
| At 2015: files matching | 104 of 113 (was 102 of 112: ss. 29A and 29B, inserted together, are now two files) |
| At 2021: files matching | 84 of 116 (73 before any amendment) |
| … amended files that match, or differ only where the rebuilt 1996 text already did | 26 of 34 |
| 2019 Act: provisions applied | 10 of 14 (1 partly, 3 failed) |
| 2021 Act: provisions applied | 0 of 3 |

The first reading (held out, 21–23 Nov) counted the 2019 Act 14 of 15 understood. With a consolidation to check against, 10 apply cleanly, and one of the 14 was wrong: s. 15 ("Amendment to Act 3 of 2016") omits a section of the 2015 amending Act, and the replay had omitted s. 26 of the Arbitration Act itself. It's now skipped, like any amendment of another Act.

The eight files with differences the replay introduced:

| File | Why |
|---|---|
| s. 12 | The rebuilt 1996 text has one placeholder for sub-sections (1) and (2) (India Code's note doesn't quote them), and the 2015 Act's "after sub-section (4)" insertion is missed; both already at the 2015 check |
| s. 17 | The 2019 Act's "in sub-section (1)" isn't found: in the 2015 Act's text layer, s. 17 as substituted begins "(1)A party", so "(1)" isn't read as a label |
| s. 29A | WIPO's "endeavor" for the Gazette's "endeavour", and a Jammu and Kashmir and Ladakh adaptation printed inside the section |
| s. 31A | WIPO's copy numbers that page's footnotes so that s. 31A stays in s. 31's file: the consolidation's parse, not the replay |
| s. 36 | The 2021 Act's proviso, "inserted and shall be deemed to have been inserted with effect from ...", isn't read |
| s. 37 | WIPO's "takeaway" for "take away" |
| s. 42A | WIPO's "contained by" and "confidentially" for the 2019 Act's "contained in" and "confidentiality" |
| s. 87 | The Gazette's margin citations, "(3 of 2016)", which the consolidation leaves out and replaces once with "(23rd October, 2015)" |

What the baseline can't read, from the 2019 and 2021 Acts: "in the long line, for the portion beginning with ... and ending with ..." (s. 11), a new Part (Part IA, so the 2021 Act's s. 43J has nowhere to go), "shall be deemed to have been inserted with effect from", "the Eighth Schedule ... shall be omitted", and a Schedule's reference "[See section 11 (14)]" read as a target in s. 11. These are M2's hard cases (M2.md); they stay out of IndiaAmend-200 because they've been read.

## 2026-11-23 (night): T19, the task format, and the silver examples

**The format** (`model/examples.py`, M2.md decision 2). Input: the amending provision's heading and text, then `---`, then the law it can touch: every file the provision names outside its quotations, line by line, each line after the ID a target would use (`s.30(2)(a)`, `s.29A(c)/proviso2`), and the headings of the files either side. Output: the operations as JSON, each target rewritten to the ID the law shows (`s.18/explanation` becomes `s.18(1)(g)/explanation`). Each example also lists its targets, the enum constrained decoding would allow. `model/build-silver.sh` builds all three laws from their checked replays.

| Law | Amending provisions | All operations applied | Silver | … every target in the law shown | … round-trip |
|---|---|---|---|---|---|
| IBC, 2016 to 2021 | 83 | 80 | 46 | 46 | 46 |
| Arbitration, 1996 to 2021 | 41 | 34 | 21 | 21 | 21 |
| POCSO, 2012 to 2019 | 12 | 10 | 7 | 7 | 7 |
| **Total** | 136 | 124 | **74** | **74** | **74** |

Silver means the files a provision changed are still there at the next consolidation and have no difference there that the base text didn't already have. That is strict: IBBI's own rewordings ("an" to "any", a dropped Act number) count against the IBC's provisions, which is why 46 of its 80 are silver. Round-trip means the output, parsed back and applied to the law before, gives the law the replay made. **T19's "done when" holds: every silver example round-trips.**

Inputs: median 2,044 characters, 90% under 5,042, one over 16,000 (26,746: an IBC provision naming several long sections). Operations: 30 SUBSTITUTE_WORDS, 29 INSERT_NODE, 19 SUBSTITUTE_NODE, 9 INSERT_WORDS, 7 ADD_AT_END, 5 OMIT_WORDS, 2 OMIT_NODE, 1 RENUMBER.

**What M1 found missing, now in the schema, the executor and the baseline:** inserting a Part (as a Chapter is inserted: a folder beside the Part its first section follows); inserting, substituting and omitting a whole Schedule, several in one block ("the following new Schedules"); "the portion beginning with ... and ending with ..." (a `to` field on word operations, within one line, so "in the long line" needs nothing more); label ranges ("sub-sections (11) to (14)"); a block opened with a double quote typeset as two single ones ("‘‘"). Not added, because no Act read so far has them: "the opening portion", and omitting a Chapter.

**The Arbitration Act to 2021, again** (these numbers replace those above). The comparison with parsed law files had summarised each file by its first 80 characters, so a wrong edit further into a file that already differed went unseen; it now lists the differences word by word, as the comparison with a text always did. That showed two wrong edits that had applied cleanly: the 2019 Act's Eighth Schedule appended to the Seventh's file, and the 2015 Act's Fourth to Seventh Schedules appended to the Third's.

| | Count |
|---|---|
| At 2015: files matching | 106 of 113 |
| 2015 Act: provisions applied | 19 of 24 (s.25's four Schedules now fail: the rebuilt 1996 base already has the Fifth to Seventh, the bracket problem of 23 Nov) |
| 2019 Act: provisions applied | 12 of 14 (s.11's: India Code's misquote in s.11(9) and sub-sections the 2015 replay left out; s.16, because there's no Fourth Schedule to amend) |
| 2021 Act: provisions applied | 3 of 3 |
| At 2021: files matching | 88 of 130 |

The 22 files with new differences at 2021: **ss. 2 and 11**, the 2019 Act's ss. 2 and 3, which aren't in force (WIPO's copy cites only its ss. 4 to 13, and Part IA from 12 Oct 2023), and the 2015 replay's gaps in s.11; **Part IA, ss. 43A to 43M** (13 files), WIPO's text layer drops the dash after most headings, so its parse runs sections together; **s.12**, the base's placeholder; **ss. 29A and 34**, Jammu and Kashmir and Ladakh adaptations printed inside the sections, and "endeavor"; **s.31**, India Code keeps the old Explanation to s.31(8), which explains a clause (a) the 2015 substitution of (8) removed; **s.31A**, WIPO's footnote numbering; **s.36**, a word broken at a line end in the 2015 Act's text ("enforce ment"); **s.42A**, WIPO's "contained by" and "confidentially"; **s.87**, the Gazette's margin citations.

## 2026-11-24: The audit, and what its fixes change

`notes/audit-2026-11-24.md` read all the code and found errors that produce wrong text without an error: 7 in the parser and the rebuild, 3 in the executor and the baseline, and a cross-site scripting hole in the reader. None changes what's published or M0's results. All of the high and medium findings are fixed, each with a test where it can be shown on made-up text; 66 Python tests pass (49 before). What was skipped, and why: P11 (the slider before the first version; a UI change), R17 and R22 (suspected only), R20 (its one case is better as a placeholder), and the half of E19 that would tell a quoted Schedule's "1." from a new section (the Gazette texts' curly quotes don't balance, so counting them can't tell).

**Two claims that couldn't fail.** "Replayed forwards, the history gives today's text: exactly" (22 Nov) is true whatever the undo steps do, because each commit stores the snapshot it was built from. It's withdrawn. The tests now check the rebuilt 1950 text itself: Article 15 and the Preamble against M0's, art. 19's and art. 214's clauses in order, art. 226's clause (7) with its text before 1979, and the 38th Amendment's year. E1 compares each unit with its own stretch of the source, so it couldn't see text in the wrong article. It still reads 483/483, and the 471 articles are now the right ones: the parse matches the Constitution's own list of contents, all 506 entries (471 files, 34 omitted articles, and art. 238).

| The Constitution | Before | Now |
|---|---|---|
| Articles written as files | 471, with 131A, 226A and 228A (omitted in 1977) live, and 124B, 124C and 371-I glued into the articles before them | 471, as the list of contents has them |
| Footnotes / changes understood | 772 / 732 of 736 | 773 / 732 of 736 |
| ... with an in-force date | 714 | 698: the 38th Amendment's notes no longer take the 44th's date |
| Pages with a footnote left unpaired | 0 | 1 (p. 379: the Tenth Schedule's para 8(3), whose note's marker is on the page before; the note was in the text) |
| Silver history: commits / entries | 441 / 175 | 443 / 150 (an Act's sections on one day no longer interleave with another's) |
| ... words put back / insertions removed / placeholders | 261 / 268 / 242 | 267 / 268 / 247 |
| ... changes that couldn't be undone | 11 | 10 |
| ... sections committed later than their date | 25 | 4, all table rows in the First and Fourth Schedules whose brackets the source never closes or whose columns interleave |
| The 38th Amendment placed on | 1979-06-20 | 1975 |
| The rebuilt 1950 text | 393 of 395 articles | 392 of 395: 238 and 243 as before, and 231 (below) |

In the rebuilt 1950 text, art. 19's (f) now sits between (e) and (g) (it was nested under (6) at the end), art. 214 reads (1), (2), (3) once each (it read (3), (2), (3), (2)), art. 226's (7) keeps its text, and arts. 131A, 226A and 228A are inserted in 1977 and gone in 1978. Art. 231 is a gap: one note of the Seventh Amendment covers arts. 230 to 232, and the rebuild used to leave a stray clause with no heading in 231's place; now it leaves nothing, which is honest but still wrong.

RTI 16 of 17, POCSO 20 of 20 and Arbitration 40 of 40 changes are understood, as before. POCSO's rebuilt 2012 text gains one space ("(a)the" read as "(a) the"); the Arbitration Act's 1996 text is unchanged.

**The Arbitration Act at 2021 (these replace 23 Nov's).** WIPO's headings ending ".––" are now read, so Part IA's sections parse apart (97 sections, now 105). At 2021, 99 of 130 files match (88 before) and 11 have new differences (22): Part IA's 13 are down to s.43A; the other ten are those explained on 23 Nov. The 2021 Act's s.3 becomes silver.

**The executor and the baseline.** The fixes made no silver example's input or output change, and no provision changed outcome: 136 provisions, 124 applied, **75 silver** (IBC 46, Arbitration 22, POCSO 7), all round-trip with every target shown. M0's replay is unchanged (12 of 16 exact). What changed is what the executor accepts: every operation is now checked against `ops.schema.json` (fields, types, targets), a target that two provisions share is refused, a proviso's omission no longer takes a sibling clause, letter ranges ("(a) to (d)") are counted and a range the baseline can't count is a miss, and a quoted block holding quoted words isn't cut short. Silver examples go to `out/examples/*.jsonl`, the rest to `*.unchecked.jsonl`.

**Reproducing it.** `uv run model/build-replays.py` rebuilds from `sources/` everything `model/build-silver.sh` reads, and the Constitution's parse and history, in 89 s. Against the `out/` the numbers above came from, it differs in one word: the IBC's 2016 Gazette prints "alongwith" (s.5(8), page 6, checked by eye), which the current extractor splits; `out/` keeps the Gazette's word. `notes/sources.sha256` records every source file's hash (`sha256sum -c notes/sources.sha256`).

**M1's gate is met,** on PLAN's "every difference explained" branch: the IBC to 2021, POCSO to 2019 and the Arbitration Act to 2021 are replayed and checked against consolidations, with every difference explained (23 Nov, and above). No Act matches exactly.

## 2026-11-26: T24, the evaluation harness

`eval/run.py` takes any system (a function from an item's input to the JSON of operations) and scores it on the law it produces (M2.md decision 4): exact match of the files the item carries after the output is applied, the same words, validity, unintended changes (a line the gold leaves alone changed or removed), edit F1 against gold operations where an item has them, determinism over 5 runs, and seconds per item. `model/examples.py`'s records now carry those files, before and after: the files shown and the files the replay changed. M0's hand-written histories are read as items too, with no gold operations.

`uv run eval/run.py regex out/examples/*.jsonl history/*.yaml --by law,silver`:

| law, silver | items | exact | words | valid | unintended | edit F1 | same | s/item |
|---|---|---|---|---|---|---|---|---|
| arbitration True | 22 | 100% | 100% | 100% | 0% | 100% | 100% | 0.001 |
| arbitration False | 12 | 92% | 92% | 92% | 0% | 100% | 100% | 0.001 |
| ibc True | 46 | 100% | 100% | 100% | 0% | 100% | 100% | 0.000 |
| ibc False | 34 | 97% | 97% | 97% | 0% | 100% | 100% | 0.000 |
| pocso True | 7 | 100% | 100% | 100% | 0% | 100% | 100% | 0.000 |
| pocso False | 3 | 100% | 100% | 100% | 0% | 100% | 100% | 0.000 |
| constitution (M0) | 4 | 75% | 100% | 100% | 0% | n/a | 100% | 0.000 |
| rti-act (M0) | 12 | 75% | 92% | 100% | 0% | n/a | 100% | 0.000 |
| all | 140 | 96% | 98% | 99% | 0% | 100% | 100% | 0.000 |

**Only M0's rows are a result.** Every other label is the baseline's own output, so its 100% on them is by construction: those rows check the harness (every silver item reproduces its own after-text from the files it carries), not the baseline. M0's after-texts were written by hand, independently of the baseline, and the harness gives what `engine/replay.py` does: 12 of 16 exact, 15 the same words. They're in-sample, since M1's rules were written on them. The baseline's row by IndiaAmend-200's strata waits for T21, and the UK held-out set's for T22.

**Two items show no law to target.** The IBC's 2021 Act s.8 inserts Chapter III-A after Chapter III of Part II, and the Arbitration Act's 2019 Act s.10 inserts Part IA after Part I. The input shows the files a provision names by section, article or Schedule, and these name only a Chapter or Part, so they show none; the baseline's target (s.54, s.43) is outside the input and the harness counts them invalid. Both are unchecked (`shown` false), so no silver example is affected. T19's input should show the named Chapter's or Part's last section before IndiaAmend-200 is drawn. (Fixed 30 Nov: see there.)

Not built yet, and when: money per Act at a reference price with T26, which states one; whole-set numbers reweighted to the held-out Acts' failure rate (decision 3) with T21's strata; act-level exact match stays in `engine/reconstruct.py`.

## 2026-11-30: T25's invariants, and T19's Chapter and Part inputs

**The verifier.** `eval/verify.py` checks any system's operations, op by op, without a consolidation:

- **only cited provisions change:** each target is in a file the amending text names, or beside a Chapter or Part it inserts after, and its last label is cited ("(d)", "proviso", "S. No. 15");
- **nothing outside the target moves:** the executor changed only the target's lines, and added or removed files only for a whole-file target;
- **labels stay in sequence:** no file has more siblings out of order or repeated than before;
- **quotes balance:** no file has more unpaired double quotes than before.

Run on each item's gold operations (the baseline's, for M0), `uv run eval/verify.py out/examples/*.jsonl history/*.yaml`:

| Items | Flagged | Of |
|---|---|---|
| Silver (consolidation-checked) | 0 | 75 |
| M0 (hand-written after-text) | 0 | 16 |
| Unchecked | 4 | 49 |

**No false alarm on the 91 checked items.** Of the 4 unchecked items flagged, 3 are real errors in what the baseline and executor made: the 2019 Arbitration Act's s.2 inserts clause (ca) with a stray closing quote from the Gazette's typesetting (and nests the new clause (j) under (i)); its s.14 inserts an Eighth Schedule whose list runs (i) to (ix) and then repeats (ii); the IBC's 2018 Act s.3 inserts s.5(24A) with two clauses (i) among the same siblings, a list of sub-clauses laid out as letters (corrected the same day, with E8: the second (i) opens the Explanation's own list of relatives, so it's the parse's shape too, not a wrong law). The fourth (the IBC's 2018 Act s.22) substitutes s.29A's proviso to clause (iii) of the Explanation, and the executor removes the old proviso's clauses (A) to (C) with it: right for the law, but the parse lays them out as the proviso's siblings rather than under it, so the change is outside the target as parsed. It's a flag on the parse's shape, not a wrong law. Recall on deliberately corrupted operations (E8) is week 9's, as M2.md has it; wrong words and a missing edit leave no structural trace, so E8 will likely need checks against the amending text's quoted words too.

One false alarm was fixed on the way: the 2019 Arbitration Act closes a quoted block with ’’, and the quote-stripping that finds what a provision names ran on to the next ” and swallowed "(b) in sub-section (4), after the proviso". `model/examples.py` now closes “ at ’’ too, as the baseline does; no example's input changed.

**T19's inputs.** A provision that inserts after a Chapter or Part ("After Chapter III", "After Part I") now shows each such folder's first and last sections by heading, so the section a new Chapter follows is a target the input shows. The two items of 26 Nov (the IBC's Chapter III-A, the Arbitration Act's Part IA) now show it, and no other example's input changed. With them, the harness finds every item's gold operations valid on the files it carries: 140 of 140, 97% exact (M0's 12 of 16 as before).

## 2026-11-30: T23's template half, and T22 blocked

**Synthetic examples.** `model/synthetic.py` takes a section or article of a parsed Act, makes one to three random edits on it (any of the eight operations, each on a different provision, in document order), and writes the amending provision as an Indian amending Act would, in the drafting the baseline reads. Replacement words and new clauses come from elsewhere in the same Act, so the vocabulary is real even where the sense isn't. An example is kept only when the executor applies every operation, and its input and output are made by `model/examples.py`, so it has the same shape as silver.

`uv run model/synthetic.py out/examples/synthetic.jsonl 50000 23 out/constitution-current out/ibc/code-2016 out/pocso/current out/arbitration/current-2021 out/rti-act-current` (14.5 minutes):

| | |
|---|---|
| Examples | 50,000, all inputs distinct, every one applied by the executor |
| Read back by the baseline to the same law | 50,000 |
| By Act | IBC 10,303, Arbitration 10,166, Constitution 10,142, RTI 9,774, POCSO 9,615 |
| Instructions per provision | 1: 39,691; 2: 8,069; 3: 2,240 |
| Operations | SUBSTITUTE_WORDS 19,314, OMIT_WORDS 13,352, INSERT_WORDS 12,681, ADD_AT_END 4,543, SUBSTITUTE_NODE 4,323, INSERT_NODE 4,112, OMIT_NODE 3,503, RENUMBER 721 |
| Input length | median 1,253 characters, longest 12,239 |

The baseline reading every one back is the template half's definition, not a result: it is drafting the baseline already knows, like silver, and it teaches the model the task's shape and the executor's targets, not hard drafting. Two generator bugs the read-back check caught on the way, both fixed: a quoted span ending on a lone "." kept the space before it ("Tamil Nadu "), and the same short edit was drawn twice (2,279 repeats in the first 50,000). Schedules are left out (their drafting is a template of its own), and synthetic records carry no before and after files, to keep the file at 107 MB; `eval/verify.py` and `eval/run.py` don't read them. The paraphrased half waits for T26's 70B model and goes to its own file, for E7. The file stays local: it carries Constitution text.

**T22 is blocked on access.** legislation.gov.uk's AWS WAF answers every scripted request with a challenge (HTTP 202, `x-amzn-waf-action: challenge`, no body), including `robots.txt` and including requests identified as its fair-use policy asks. That policy also sends large one-off downloads to the bulk datasets on research.legislation.gov.uk, which answer 401 without a login. Five requests were made, none got data, and nothing worked around the challenge. `ingest/uk.py` (cached, one request a second, identified) is written and untested; M2.md's "Needs you" has the request for bulk access.

## 2026-11-30 (late): E8, the verifier against corrupted operations

**Two checks against the amending text,** added to `eval/verify.py` because a wrong word or a missing edit leaves no mark on the law's structure:

- **the words are the text's:** every word an operation writes or looks for (old, new, anchor, text, block, to, label) is a run of the amending text's words;
- **nothing asked is left out:** each quotation in the text is in some operation, and there are at least as many operations as instructions ("shall be omitted", "substituted", "inserted", "added", "re-lettered").

And one rule now shared with the executor (`ops.owned`): a proviso's or an Explanation's own list, printed after it at its depth, goes with it. The executor already removed and replaced such a list with its provision; the verifier now reads it as part of the target and as a list of its own, not more of the clauses before it.

**E8.** Each correct output is corrupted three ways: a wrong target (another provision of the law shown, where the operation still applies and gives a different law if one does; one giving the same law, as the same words found in the whole section, isn't a mistake), wrong words (one word of what an operation writes swapped for another from the law), and a missing edit (one operation dropped). `uv run eval/verify.py --e8 FILES` and `--e8 --limit 5000 out/examples/synthetic.jsonl`:

| Mistake | Checked outputs (silver, M0's exact ones) | Synthetic outputs |
|---|---|---|
| Wrong target | 84 of 87 (97%) | 4,986 of 5,000 (99.7%) |
| Wrong words | 76 of 76 | 3,407 of 3,407 |
| Missing edit | 87 of 87 | 5,000 of 5,000 |
| **Recall** | **98.8%** | **99.9%** |
| False alarms on the correct outputs | 0 of 87 | 0 of 5,000 |

E8's target (recall of at least 95%, false alarms of 5% or less) is met on both. The executor alone catches 27 of the checked wrong targets and 2,601 of the synthetic ones, where the operation doesn't apply at its new target; everything else is the invariants. The 3 wrong targets missed moved an edit to another provision the same text also cites. Before the text checks, recall was 77%, 0% and 92% on the three kinds (wrong words leave no structural trace at all).

Two limits. The corruptions are mistakes made on purpose, one at a time; a model's own mistakes, from T26 and T27, are the real test. And the text checks assume drafting that quotes what it inserts, as Indian Acts do: a model that rewrites a whole provision (E4's rewrite mode) fails "the words are the text's" by design.

**The verifier on every item now** flags 2 of the 49 unchecked, both real errors (the 2019 Arbitration Act's s.2, a stray quote in clause (ca); its s.14, an Eighth Schedule whose list goes from (ix) to (ii)), and none of the 91 checked. The IBC's 2018 Act s.3 and s.22, flagged this morning, were the parse's shape: an Explanation's or a proviso's own list laid out beside it, which the shared rule now reads as its own.

## 2026-11-30 (evening): T22 by way of Lex, 9,501 UK examples rebuilt from the law now

**The source.** Lex (i.AI, built with The National Archives' support) publishes a weekly bulk export of legislation.gov.uk's data under the Open Government Licence, with no login: every change record (2,610,939: which provision changed which, and how) and every section and Schedule as it reads now (1,934,924). The 29 Nov export is in `sources/uk/lex/` (2.0 GB, git-ignored; the manifest and file list beside it). It has no earlier versions of a provision, so T22's plan, diffing the versions before and after each change, can't be followed with it. It also has no sections at all for 1996 or 2000–2004, in this export or the three before it, though Lex's API serves them.

**Built backwards.** `model/lex.py` takes a change that is the last on its provision (no change by another amending provision to it, or to what holds it or what it holds, in the same year or later), and the numbered provision of the amending section or Schedule paragraph it comes from, with the "(1) The X Act is amended as follows." that opens it. A UK reader (`read()`: 'for “X” substitute “Y”', 'after “A” insert “B”', "after subsection (2) insert—", "at the end insert—", the older "there is inserted", "in each of subsections (6A), (6B) and (7)") gives operations, which are kept only if:

- they match the change records one for one, on the provision each names and of the kind it names ("words substituted": SUBSTITUTE_WORDS; "inserted": INSERT_NODE);
- what each writes is in the section as it reads now, exactly once, where it writes it, and inserted provisions are laid out as the executor lays them out;
- undoing them gives a before-text that they reapply to, giving the after-text again.

So the after-text and the records are official and checked; the before-text is rebuilt, and never compared with an official one. Only word changes and insertions can be undone: an omitted or substituted provision's old text is in neither the instruction nor the law now.

`uv run --with pyarrow model/lex.py sources/uk/lex out/examples/uk.jsonl` (a minute):

| Amending provisions with a change that can be undone (whole sections or paragraphs where the row says so) | |
|---|---|
| Kept | 9,501 |
| Hold a change that can't be undone (an omission, repeal or substitution of a provision; not the last change; another Act's) | 31,630 |
| An instruction the reader doesn't know (a new section inserted, "for the words from ... to ...", "in each place", "that subsection") | 11,717 |
| The amended section isn't in Lex's export (mostly 1996 and 2000–2004) | 9,688 |
| A Schedule paragraph not placed (below; whole paragraphs) | 4,759 |
| The amending section or Schedule isn't in Lex's export (whole sections) | 4,325 |
| The words aren't where the instruction puts them (a change not yet applied in the text, an "and" moved, Lex's text) | 2,745 |
| Operations and records differ | 883 |
| Another provision of the same amending section changes the same words | 728 |
| The amended section's layout not read, or printed twice (both versions of a provision) | 429 |
| A quotation mark lost in Lex's text | 86 |
| Undone, but don't reapply to the same text | 3 |

| The 9,501 examples | |
|---|---|
| Operations | 11,342: SUBSTITUTE_WORDS 5,636, INSERT_NODE 3,184, INSERT_WORDS 2,397, ADD_AT_END 125 |
| Operations per example | 1: 8,103; 2: 1,092; 3 or more: 306 |
| Amended Acts | 793 (UK Public General Acts 8,744 examples, Scottish 383, Northern Ireland 173, Church Measures 105, Welsh 96) |
| Amending Acts and instruments | 1,014, 1988–2026; 5,943 of the examples from Schedule paragraphs, 1,722 from statutory instruments |
| Input length | median 2,614 characters, longest 29,502 |
| The regex baseline (Indian drafting) on them | exact 0%: it reads "shall be substituted", and UK drafting says "substitute" |

**The verifier** (`eval/verify.py`) flags 122 of the 9,501 (1.3%). Two of its rules were wrong for UK drafting and now aren't, with the Indian items unchanged (0 of 91 checked, 2 of 49 unchecked flagged; E8 98.8% and no false alarm): a quotation that names where ("in the definition of “the court”", "the expression “X”") isn't an edit, and UK numbering puts (1ZA) before (1A) and (za) before (a). What's left is mostly its reading of quotation marks nested in a quoted block, and "(aa)" inserted before "(a)", which older Acts did; the faults in Lex's text it found (a provision printed twice, a lost quotation mark) are now refused by `model/lex.py`.

**Lex's text, and Schedules.** Lex joins every XML text node with a space and drops the quotation marks around a quoted block, printing an inserted "(2A)" at the instruction's own depth; `grouped()` ends a block at the stray " ;" or " ." where the closing quote was, or where the instructions' labels go on, and restores the quotes in the input. It prints a Schedule's paragraphs and sub-paragraphs at one depth, both as "N)"; `paragraphs()` tells them apart by their numbering (a paragraph's sub-paragraphs start again at 1), and where sub-paragraph k + 1 could be paragraph p + 1, by whether a record cites it or it names a section. A wrong guess fails the checks against the records and is lost, not kept.

**Against T22's target** (20,000 examples the executor reproduces), 9,501. What would add more: the missing years from Lex's API or its team (up to 14,013 units are blocked on them, though most would then hit the other filters); new sections inserted (about 1,300 units); and, for the 31,630 units with omissions and substitutions, legislation.gov.uk's own point-in-time versions, which the request of 30 Nov asks for. When they come, a sample of these examples measures how often the rebuilt before-text is right. The file stays local (`out/` is git-ignored).

## 2026-12-02: T20, the baseline on 25 held-out amending Acts

**Sources** (`sources/`, not committed; URLs in each folder's `SOURCES.txt`, hashes in `notes/sources.sha256`), downloaded with your approval on 2 Dec: 22 Constitution amendment Acts since 2000 (the Legislative Department's CDN, PRS, NCST, and archive.org's mirror of the e-Gazette), then Gazette copies of the 80th, 81st, 83rd, 84th, 88th, 89th and 91st from the same mirror; and for six statutory pairs the amending Acts (PRS, IBBI, MCA, UIDAI and MeitY copies, the last three through the Wayback Machine) with India Code's consolidated texts as WIPO Lex, UIDAI and the Tripura High Court hold them. Fifteen Constitution amendments are scans (the mirror's "text" copies of 2000–2002 are scans with an OCR layer that reads "19%" for "1996") and were transcribed from their page images, each word checked against Tesseract's reading and any OCR layer (`sources/constitution/amendment-NNN.transcribed.txt`; what each kept as printed, and the two or three marks a reader was unsure of, are on its first line). None of these Acts had been read while writing the baseline's rules.

**How.** Each amending Act is replayed by the baseline and the executor on its law as it stood just before, and checked against the law just after, with `model/examples.py`: a provision **matches** when its operations applied and the files they changed have no new difference from the check (silver, decision 6).

- *Constitution:* the silver history (21 Nov) gives both sides: before the Act's first commit, and that tree plus the Act's own commits (`model/t20-constitution.sh`, `model/t20-replay.sh`).
- *Companies, NI and Aadhaar Acts:* histories rebuilt the same way from a consolidation's footnotes (`engine/rebuild.py --act`, new), each Act checked against its own commits only. Commits sit at in-force dates, so other instruments fall between an Act's first and last (85 for the Companies (Amendment) Act, 2017); they're left out. Aadhaar's base is the 2016 Act as gazetted, its Part II only (Parts III and IV amend the Telegraph Act and the PMLA).
- *Competition Act:* between two of India Code's consolidations on WIPO Lex, "Last Updated: 22-7-2022" and the text after Act 9 of 2023.

| Amending Act | Amending provisions | Understood (coverage) | Applied in full | **Match (accuracy)** |
|---|---|---|---|---|
| Constitution, 80th (2000) | 3 | 1 | 0 | 0 |
| 81st (2000) | 1 | 1 | 1 | 1 |
| 83rd (2000) | 1 | 1 | 1 | 1 |
| 84th (2001) | 6 | 2 | 2 | 2 |
| 88th (2003) | 3 | 3 | 3 | 1 |
| 89th (2003) | 2 | 2 | 1 | 0 |
| 90th (2003) | 1 | 1 | 1 | 0 |
| 91st (2003) | 4 | 3 | 3 | 2 |
| 92nd (2003) | 1 | 0 | 0 | 0 |
| 94th (2006) | 1 | 1 | 1 | 1 |
| 96th (2011) | 1 | 1 | 1 | 1 |
| 97th (2011) | 3 | 3 | 2 | 2 |
| 98th (2012) | 1 | 1 | 1 | 0 |
| 100th (2015) | 1 | 0 | 0 | 0 |
| 101st (2016) | 16 | 13 | 9 | 6 |
| 102nd (2018) | 4 | 4 | 3 | 0 |
| 104th (2019) | 1 | 1 | 1 | 1 |
| 105th (2021) | 3 | 3 | 2 | 2 |
| 106th (2023) | 4 | 4 | 4 | 0 |
| *Constitution, 19 Acts* | *57* | *45* | *36* | *20* |
| Competition (Amendment) Act, 2023 | 44 | 40 | 29 | 25 |
| Companies (Amendment) Act, 2017 | 91 | 81 | 40 | 33 |
| Companies (Amendment) Act, 2019 | 42 | 37 | 25 | 12 |
| Companies (Amendment) Act, 2020 | 65 | 64 | 28 | 23 |
| Aadhaar and Other Laws (Amendment) Act, 2019, Part II | 23 | 23 | 20 | 15 |
| Negotiable Instruments (Amendment) Act, 2015 | 3 | 2 | 1 | 1 |
| **25 Acts** | **325** | **292 (90%)** | **179 (55%)** | **129 (40%)** |
| Motor Vehicles (Amendment) Act, 2019 (coverage only: no consolidation found) | 91 | 75 (82%) | | |

Six provisions that amend nothing (definitions, transitional provisions, a power to remove difficulties, a saving) are left out of the counts. "Understood" is the M1 measure: operations produced and no instruction missed.

**What it says about E2.** Held out, the baseline understands nine provisions in ten, as M1's 51–93% suggested, but only four in ten come out right. The difference is the pool T21's hard half is drawn from: 196 provisions that don't match, against M2.md's need of 100. Not all of them are the baseline's fault, so 40% is a floor on its accuracy, and every hard item still has to be checked:

- **Where the check is wrong, not the replay.** The Act's words win (21 Nov): the 106th inserts "the number of seats reserved for women" in art. 239AA(2)(bc), and the Legislative Department's text says "numbers"; the 98th's art. 371J(2)(a) has "seats in educational", the text "seats educational". A silver placeholder stands where a footnote doesn't quote what a later Act replaced: art. 366(26C), which the 102nd inserted and the 105th substituted; arts. 81, 82 and 170 as the 84th left them; the Tenth Schedule's para. 3, which the 91st omitted; art. 269 before the 80th. The 88th's entry 92C in List I, which the 101st later omitted, isn't in the silver history at all.
- **Applied, and wrong.** "After article 338A of the Constitution, the following article shall be inserted" opens with "After", with no "In article ..." before it; the baseline reads it as ADD_AT_END inside art. 338A, so the new article lands in its neighbour's file without an error. Eight times: 88th s. 2 (268A), 89th s. 3 (338A), 91st s. 4 (361B), 102nd ss. 3–4, 106th ss. 3–5. "In Part IV ..., after article 43A" (97th s. 3) is read right.
- **The executor refused, about 180 operations:** words or provisions not found (92) and no such target (79), split between rebuilt bases with placeholders and targets the baseline misread; operations with no file at all, where an instruction doesn't name its section ("wherever they occur in the principal Act", a list whose context is lost); labels printed twice (the Seventh Schedule's entries 54 and 62 in the 101st's base, s. 53(2) of the Aadhaar Act as gazetted).
- **Instructions the baseline didn't read, about 370 lines:** mostly "for the portion beginning with ... and ending with ...", provisos named by ordinal, "(ii) for the words ..., the following shall be substituted, namely:—" (84th ss. 3–5), a substitution "deemed to have been substituted with effect from" a date (80th s. 3), an omission whose section has sub-sections, "(1) Article 272 ... shall be omitted" (80th s. 4), and the 100th's lists of enclaves added to the First Schedule (36 misses in one provision).

**Not replayed:**

- **82nd and 85th to 87th:** only the Legislative Department's retyped "accessible versions" (Word, 2023) were found, with typos ("ccordance", "takes place" twice), so they aren't the Acts' words. The e-Gazette by hand would give them.
- **IT (Amendment) Act, 2008:** MeitY's copy is a 20-page scan, so it needs a transcription first; the IT Act's history (from WIPO Lex's 2023 text) is built.
- 93rd and 103rd: M0's, in-sample. 95th: not in the silver history, so nothing to check it against. 99th: struck down.

**Against T20's target** (20 Acts with coverage and accuracy, differences explained or listed): met on count, 25 Acts; differences listed by kind above, not yet one by one. T21 reads each hard item it draws, which explains the ones it uses. `out/t20/` stays local.


## 2026-12-04: T21's first labelling pass, 37 hard against a target of 100

**How.** `eval/indiaamend.py` replays T20's 24 checked Acts with hand-drafted gold standing in for the baseline, and judges each provision against its check (decisions, 4 Dec). Of the 202 provisions the baseline doesn't match, 82 can't be gold as their bases stand (71 show a placeholder, 8 a consolidation's footnote marker, 3 a section that is only its heading); the other 120 were labelled, in four batches by Act, each label checked by the executor against the check.

| | Provisions | Hard | Formulaic | Excluded |
|---|---|---|---|---|
| Baseline doesn't match, labelled | 120 | 37 | 13 | 70 |
| Baseline matches | 129 | | 94 | 35 (a placeholder in the law shown) |
| Shown a broken base, not labelled | 82 | | | 82 |
| **All** | **331** | **37** | **107** | **187** |

Of the 120 labelled, 4 amend nothing and 66 are defects of the base (twice, of the check), not the baseline's: the formulaic half is full, the hard half is 63 short. Thirteen the baseline gets right after all: the check was wrong (the 106th's "numbers"; a consolidation's "his appointments as valuer"; nine typos in the Companies Act's s.241).

**The base defects, by cause.** Most are fixable, and they cluster:

- **Companies Act ss.138–188 are missing before the 2019 Act** (40 provisions). India Code prints s.137(3) as "shall be 6[shall be liable to a penalty of ..." and never closes the bracket; the parser's bracket matching runs it to a stray "]" 51 sections on, and undoing that footnote deletes everything between. s.132(4)–(15) goes the same way (2).
- **The Companies (Amendment) Act, 2020's base is the law before 15 Nov 2016:** three "ibid." footnotes credited to Act 29 of 2020 put its first commit in 2016, so every section the 2017 and 2019 Acts changed is out of date in it. This also puts T20's 2020 figures in doubt.
- **Clauses or sections glued together by the parser** (12): Competition's Chapter VIIIA (ss. 53A–53U, behind "1[CHAPTER VIIIA" and "253N."), clauses after an omitted one (ss. 51, 63), a page number before "(d)" (s.27); Aadhaar's s.54 inside s.53 ("regulations—(1)" with no full stop); Companies s.248; the Constitution's art. 371-I inside 371H.
- **Not fixable from footnotes** (a dozen): sections the consolidation prints only as "[Omitted.]", a footnote that misquotes the old words, art. 268A and art. 366(26C) whose text no footnote quotes.

**Against T21's target:** not met. 37 hard and 107 formulaic, with the readers not yet engaged and nothing frozen. Fixing the bracket matching, the "ibid." attribution and the parser's glue would bring back about 60 provisions for labelling; at this pass's rate (37 hard of 50 usable) that is about 40 more hard, so about 80, still short of 100 without more Acts (the 82nd and 85th–87th from the e-Gazette, the IT (Amendment) Act, 2008 once transcribed). The executor also named a new Part's articles as sections (the 97th's Part IXB); fixed.


## 2026-12-04: T20 again, on mended bases

**How.** With the parser's bracket matching, its glue and the "ibid." attribution mended (decisions, 4 Dec), the Constitution's silver history and the five statutory bases were rebuilt and every Act replayed, as on 2 Dec. The baseline is unchanged; only the laws before and the checks moved.

| Amending Act | Amending provisions | Understood (coverage) | Applied in full | **Match (accuracy)** | Match, 2 Dec |
|---|---|---|---|---|---|
| Constitution, 19 Acts (the 101st: 10 applied, 7 match) | 57 | 45 | 37 | 21 | 20 |
| Competition (Amendment) Act, 2023 | 44 | 40 | 33 | 30 | 25 |
| Companies (Amendment) Act, 2017 | 91 | 81 | 55 | 45 | 33 |
| Companies (Amendment) Act, 2019 | 42 | 37 | 30 | 16 | 12 |
| Companies (Amendment) Act, 2020 | 65 | 64 | 43 | 38 | 23 |
| Aadhaar and Other Laws (Amendment) Act, 2019, Part II | 23 | 23 | 22 | 17 | 15 |
| Negotiable Instruments (Amendment) Act, 2015 | 3 | 2 | 1 | 1 | 1 |
| **25 Acts** | **325** | **292 (90%)** | **221 (68%)** | **168 (52%)** | 129 (40%) |

Coverage can't move: it reads the Act alone. Accuracy rises from 40% to 52% because 39 more provisions now find in the law before the text they amend: the Companies Act's ss.138–188 and s.132 (the bracket), the 2020 Act's base as it stood in 2020, not 2016 (the "ibid."), Competition's Chapter VIIIA and Aadhaar's s.54 (the glue). 52% is still a floor: the defects left are the consolidations' own (s.132(3B)'s and s.379's lost "]"), silver placeholders, and the check's errors that T21 records as departures.

**T21 again.** The 53 exclusions the mending explained are superseded (decisions, 4 Dec) and their provisions judged afresh; most now match with the baseline alone. Twelve more were labelled, the 98th's s.2 among them (art. 371J after 371-I, not inside art. 371): 8 hard, 4 excluded for defects of the consolidation no rule reads back (decisions, 4 Dec). Every provision on a usable base is now labelled.

| | Provisions | Hard | Formulaic | Excluded |
|---|---|---|---|---|
| Baseline doesn't match, labelled | 80 | 44 | 13 | 23 (4 amend nothing, 13 base or check defects, 6 a placeholder in the law shown) |
| Baseline matches | 168 | | 121 | 47 (a placeholder in the law shown) |
| Baseline doesn't match, base unusable | 83 | | | 83 (77 a placeholder, 6 a consolidation's footnote marker) |
| **All** | **331** | **44** | **134** | **153** |

Hard rose from 37 to 44, not the 80 the first pass hoped: the provisions the mending brought back mostly match with the baseline alone, so they are formulaic. 13 of the 44 carry a departure, where the check is wrong and the gold keeps the Act's words; the readers check those first.

**Against T21's target:** not met, and no usable provision is left. The formulaic half is full (134 for 100); the hard half is 56 short. At this pass's rate (44 hard of 80 labelled) that is about 100 more provisions the baseline misses on usable bases, several statutory Acts' worth. The 77 placeholders can't be mended from footnotes that don't quote the old words. The ways on: more Acts (the 82nd and 85th–87th from the e-Gazette, the IT (Amendment) Act, 2008 once transcribed, more statutory pairs), or M2.md's fallback for too few hard items, freezing the hard half at what exists and re-freezing as IndiaAmend-v2 in M3. Nothing frozen; the readers' sheets wait on the choice.

## 2026-12-04: The IT (Amendment) Act, 2008, T20's 26th Act

**How.** The Act transcribed from MeitY's scan of the Gazette, Parts I and II (ss.1–50); the IT Act's history rebuilt from WIPO's 2023 consolidation with three more things the parser reads; the law before it filled from the Act of 2000 as gazetted where the history only says "not quoted in the footnote", and its check is the history after the Act (decisions, 4 Dec). Then replayed as the others, and labelled.

| Amending Act | Amending provisions | Understood (coverage) | Applied in full | **Match (accuracy)** |
|---|---|---|---|---|
| Information Technology (Amendment) Act, 2008, Parts I–II | 49 | 39 | 27 | 20 |
| **26 Acts** | **374** | **331 (89%)** | **248 (66%)** | **188 (50%)** |

Unfilled, the history's own base let 13 match and left 20 behind placeholders; filled, 20 match and 12 stay excluded, each because its check has a placeholder too (the Finance Act, 2017's and the Jan Vishwas Act's).

**T21 with it.** Of the 17 provisions labelled, 6 are hard: two the baseline can't read ("substiuted"; a quoted block the Gazette never closes, s.77B), a proviso it must find again after omitting the one before it, words ending a clause ("after the word 'assured', the word 'and'"), sections 15 and 16 substituted together, and s.43's five changes, one of them a portion whose quoted end ("persons so affected") is not the law's ("person so affected"). Five are formulaic with a departure each, all the check's: an "electronic records", a "time, data", "white papers", and citations the Gazette prints in the margin set in the text. Six are excluded: four change a Chapter's heading, which contract 2 can't address; s.28's s.54 is in neither base nor check; s.84 already has the change.

| | Provisions | Hard | Formulaic | Excluded |
|---|---|---|---|---|
| Baseline doesn't match, labelled | 97 | 50 | 18 | 29 (4 amend nothing, 4 a Chapter's heading, 15 base or check defects, 6 a placeholder in the law shown) |
| Baseline matches | 188 | | 139 | 49 (a placeholder in the law shown) |
| Baseline doesn't match, base unusable | 95 | | | 95 (89 a placeholder, 6 a consolidation's footnote marker) |
| **All** | **380** | **50** | **157** | **173** |

**Against T21's target:** 50 hard, 50 short; no usable provision is left unlabelled. A search of India Code's metadata found three statutory pairs with a printed text before and after and nothing else in between: the Motor Vehicles (Amendment) Act, 2019 (91 provisions, already read for coverage), the Waqf (Amendment) Act, 2025 (48 sections) and the Biological Diversity (Amendment) Act, 2023 (43 sections). Clean pairs gave Competition 14 hard of 44 provisions; at that rate the three would give about 55. Not downloaded yet.

## 2026-12-04: Three Acts from India Code, T20's 27th to 29th, and 94 hard

**How.** The Motor Vehicles (Amendment) Act, 2019, the Waqf (Amendment) Act, 2025 and the Biological Diversity (Amendment) Act, 2023 were each checked against India Code's text before and after (decisions, 4 Dec). Waqf is a direct pair. The other two are rebuilt histories, filled from a printed text before. All three were replayed like the others and labelled.

| Amending Act | Amending provisions | Understood (coverage) | Applied in full | **Match (accuracy)** |
|---|---|---|---|---|
| Motor Vehicles (Amendment) Act, 2019 | 91 | 75 | 58 | 51 |
| Waqf (Amendment) Act, 2025 | 47 | 41 | 34 | 29 |
| Biological Diversity (Amendment) Act, 2023 | 42 | 35 | 30 | 22 |
| **29 Acts** | **554** | **482 (87%)** | **370 (67%)** | **290 (52%)** |

Filling matters here as it did for the IT Act. On the history's own base, 42 of the Motor Vehicles provisions match and 17 of the Biological Diversity ones; filled, 51 and 22.

**T21 with them.** 63 provisions were labelled: 44 hard, 15 formulaic and 5 excluded.

- **Motor Vehicles, 19 hard.** New sub-sections and sections that go where the baseline doesn't put them. A proviso it must find again after omitting the one before it. "Shall be renumbered as sub-section (1)" on a section that opens with one paragraph. s.215's block, cut where the Act's next section starts.
- **Waqf, 13 hard.** Provisos renumbered by an insertion before them. An Explanation's proviso printed after it. A long penalty line. A section the Act names in its heading ("In section 6 of the principal Act,"). s.108B, placed after s.107 because the Act omits s.108A.
- **Biological Diversity, 12 hard.** The preamble's portion "beginning with ... and ending with". Quoted blocks the baseline loses ("substiututed", "prinicpal", 36B opening on 36A's last line). A marginal heading substituted. A sub-section (1) that s.52 doesn't have, since it is one paragraph. "Substituted" where the words are inserted, wherever they occur. The first of two "heritage sites".

8 of the 44 hard labels carry a departure, and all 15 formulaic ones do: they match the check except where the check is wrong. The check's errors are India Code's:

- It corrects the Acts' misprints: "Commitee", "sustainble", "Pachayati", "Biodivesity".
- It adds misprints of its own: "as may prescribed", "the the Bharatiya", "Aghkhani".
- It adds "(14 of 2025)" after the Waqf Act's citations.
- It keeps the provisos of the Waqf Act's s.4(6), s.67(4) and s.83(9), which the Act replaces.
- It leaves the Biological Diversity Act's s.8(3) unchanged, though the Act substitutes it.

The five exclusions: Motor Vehicles' old Chapters X and XI and Biological Diversity's Chapter II heading, which contract 2 can't address; and two Motor Vehicles provisions whose checks a 2026 Act made unverifiable (s.194E and s.194F placeholders; s.210A missing).

| | Provisions | Hard | Formulaic | Excluded |
|---|---|---|---|---|
| Baseline doesn't match, labelled | 161 | 94 | 33 | 34 (4 amend nothing, 7 a Chapter's heading, 18 base defects, 5 the check can't verify) |
| Baseline matches | 290 | | 237 | 53 (a placeholder in the law shown) |
| Baseline doesn't match, base unusable | 109 | | | 109 (103 a placeholder, 6 a consolidation's footnote marker) |
| **All** | **560** | **94** | **270** | **196** |

**Against T21's target:** 94 hard, 6 short, and no usable provision is left unlabelled. The three Acts gave 44 against the 55 Competition's rate predicted. Every label replays, and the draw finds none to fix. The test suite passes (74). The two ways to 100 are those of 4 Dec:

- Another Act or two. India Code's metadata showed no fourth clean pair.
- M2.md's fallback: freeze the hard half at 94, say so, and re-freeze as IndiaAmend-v2 in M3.

Nothing is frozen yet. The readers' sheets wait on that choice.

## 2026-12-04: IndiaAmend-200 frozen, 94 hard and 100 formulaic

**How.** The hard half is frozen at what exists (decisions, 4 Dec). `uv run eval/indiaamend.py` wrote 194 items to `out/indiaamend-200/items.jsonl`, and `eval/indiaamend-200.json` pins their IDs, strata, exclusions and hashes, and the baseline's commit (6f6a238). The set covers 29 Acts and 560 provisions, of which the baseline matches 290. Then `indiaamend.py pack` wrote the readers' sheets: 194 items, a seeded 19 for both readers.

| Act | Hard | Formulaic |
|---|---|---|
| Motor Vehicles, 2019 | 19 | 19 |
| Constitution, 19 Acts | 17 | 6 |
| Competition, 2023 | 14 | 11 |
| Waqf, 2025 | 13 | 13 |
| Biological Diversity, 2023 | 12 | 9 |
| Companies, 2017, 2019 and 2020 | 10 | 24 |
| IT, 2008 | 6 | 10 |
| Aadhaar, 2019 | 2 | 8 |
| NI, 2015 | 1 | |
| **29 Acts** | **94** | **100** |

**The regex baseline's first row on it** (T24), from `uv run eval/run.py regex out/indiaamend-200/items.jsonl --by stratum`:

| Stratum | Items | Exact | Words | Valid | Unintended | Edit F1 | Same |
|---|---|---|---|---|---|---|---|
| formulaic | 100 | 100% | 100% | 100% | 0% | 100% | 100% |
| hard | 94 | 0% | 2% | 50% | 0% | 55% | 100% |
| all | 194 | 52% | 53% | 76% | 0% | 74% | 100% |

The strata define exact match: 100% on formulaic and 0% on hard. The other columns are what the row adds. On the hard half, half of the baseline's outputs are valid operations, and they find 55% of the gold edits (edit F1). In 2 hard items its operations differ from gold but still leave the right words. It changes nothing the gold doesn't (0% unintended).

**Against T21's done-when:** every item reproduces the check's after-text, or carries a departure the readers check first. The two readers have not read it yet, and the manifest is not committed.

## 2026-12-13: T22 on legislation.gov.uk's point-in-time versions, 7,355 examples official on both sides

**How:** `uv run --with pyarrow model/uk.py sources/uk/lex sources/uk/research/revised-all-versions-xml-ukpga.zip out/examples/uk-versions.jsonl` (11 minutes on 16 cores, read from the zip in place). The amending units are `model/lex.py`'s: the same reader, and its operations must match Lex's change records one for one. What's new is the amended section's text. It is read from research.legislation.gov.uk's "Revised All Versions" CLML for UK Public General Acts (every version of every Act, one per date a change took effect), not rebuilt from the law now. A unit is kept where one step from a version of the section to the next is exactly what the executor gives: `apply(before, ops) == after`, word for word, with both sides official. Records are written as `model/examples.py` writes them, with `"rebuilt": false`, `"silver": true` and the two dates in `"versions"`.

| | Units |
|---|---|
| Amending units read, their operations matching their records (as in `model/lex.py`) | 25,792 |
| … the amended Act isn't a UK Public General Act, so isn't in this download | 2,140 |
| … the section's CLML not read (a provision numbered twice or a heading inside 960, the section twice 619, `BlockText` 536, `BlockAmendment` 328, `Tabular` 218, versions by extent 216, a section quoted inside 67, other 30) | 2,973 |
| … the section is in fewer than two versions | 520 |
| … the operations apply to no version | 1,107 |
| … they apply, but the next version also has other changes (made the same day, mostly by other units) | 11,697 |
| **Kept** | **7,355** (8,856 operations: 4,209 substitute words, 2,315 insert a provision, 2,200 insert words, 132 add at the end) |

They come from 1,058 amending instruments and touch 693 amended Acts. Of the 7,355, 2,043 are in 1996 and 2000–2004, years for which Lex's export has no sections. `model/lex.py` couldn't make those at all.

**How far it drops units before this step** (the same filters as `model/lex.py`, so these counts belong to the reader, not the versions): a change the reader doesn't read or more than one section 31,282; instruction not read 30,820; the amending section not in Lex's export 8,020; a Schedule paragraph not placed 6,726; operations and records differ 2,336; a quotation mark lost 199.

**Against `model/lex.py`'s 9,501** (9,498 distinct units): 3,316 are in both, 4,039 only here and 6,182 only there. Of the 3,316, 3,315 have the same operations. The rebuilt before-text is the official one exactly in 1,457 (44%), has the same words in another layout in 772 (23%), and differs only in spacing or punctuation in 198 (6%). **It has other words in 889 (27%).** This is the measure the 30 Nov entry promised: about a quarter of the rebuilt before-texts don't read as the law did before the change. Only 2 of the 889 were read by eye. In one, the rebuilt text carries later amendments ("NHS England" and "integrated care boards", where the 2015 text said "the Board" and "clinical commissioning groups"). The other was spacing (below). The rebuilt examples still teach the executor's format, since each reproduces its own after-text, but they aren't history.

**The converter** reads a section (`P1`) into contract 2's layout: `P2`–`P7` and list items as nested lines, a `Text` after a list as words of its own, `Addition`, `Substitution` and `Repeal` markers as plain text. Anything else is refused, never guessed: tables, formulas, quoted blocks, alternative versions by extent, a `P2`–`P7` without its number. Checked on 400 random sections against Lex's current text: 151 the same, 76 the same words in another layout (Lex flattens sub-lists), 7 with other words, all genuine changes since Lex's export, and no wording error found. The other 166 weren't compared: 105 Lex sections whose address didn't map, 46 refused, 15 not in the versions. `tests/test_uk.py` covers the layout and the refusals; all 75 tests pass.

**Caveats, so nobody rounds this up:**

- **The amending side is still Lex's text and Lex's reader.** 8,020 units are lost because the amending section isn't in Lex's export, and research.legislation.gov.uk's enacted versions would supply those for Acts (not SIs, which are another download). The reader's limits (62,102 units, including the omissions and substitutions it doesn't read) are untouched.
- **11,697 units apply but aren't kept,** because legislation.gov.uk makes one version per date and the step bundles every change that took effect that day. Recovering them means either checking only the provisions a unit targets (the after-text would then be the executor's, matched to the official text only where the unit changes it) or composing all of the day's units. Neither is done.
- **Spacing in the source:** CLML sometimes has no space at an amendment's edge (`…council tax or</Addition>for the use…`, 1977 c. 42 Sch. 1 para. 15), so the text reads "orfor". It's kept as published. 190 of the 3,316 in both differ from Lex only in spacing like this.
- **"Silver", not gold:** the after-text is legislation.gov.uk's consolidation, an editorial product, and the match is by the executor, not checked by a reader.
- The file stays local (`out/` is git-ignored).

## 2026-12-13 (later): T22's same-day changes chained, 9,107 examples

**How:** the same command. legislation.gov.uk makes one version per date, so 11,697 units applied to a step that also carried other changes made the same day. `chain()` in `model/uk.py` now applies a step's read units one after another. Each time it takes the unit that leaves the fewest words different from the next version, and it keeps the step only if the chain ends on that version exactly. Each record says where it sits in its chain: `"chain": [position, length]`. Inside a chain longer than one, the texts between units are the executor's, and only the chain's two ends are official. A unit that makes a step by itself still wins (it leaves nothing different). `tests/test_uk.py` covers a two-unit day with a decoy that applies but isn't in the next version.

| | Units |
|---|---|
| Kept alone (a chain of one) | 7,348 |
| **Kept in a chain** (750 steps: 564 of two units, 135 of three, 35 of four, 16 of five to seven; 36 of the 750 join units from different instruments) | **1,759** |
| Apply, but their step has a change no read unit makes | 9,949 |
| Apply to no version (4 fewer than before: they apply only after another unit of the same day) | 1,103 |
| In fewer than two versions, or the section's layout not read, or not a UK Public General Act | 5,633 (unchanged) |
| **Examples** | **9,107** (10,937 operations; 2,558 in 1996 and 2000–2004) |

**Every earlier example is kept again with the same texts, except 7.** Each of those 7 is a step where two instruments make the identical change, usually a UK SI alongside a Scottish or Northern Ireland instrument changing the same words. Before, both were kept against the one step. Now the step is credited once, to whichever unit comes first, which is an arbitrary choice. legislation.gov.uk's note on the change names the instrument it credits, and isn't read yet.

**Against `model/lex.py`:** 4,141 units are in both, 4,966 only here and 5,357 only there, so 14,464 distinct units between them against T22's 20,000. Of the 4,141, 4,140 have the same operations. The before-texts are the same text in 1,611, the same words in another layout in 839, and other words in 1,691. This last figure counts the chains' in-between texts, which are the executor's, so the 27% of the earlier entry (on examples that each make a whole step) is the measure of the rebuilt before-texts.

**Caveats:** the greedy pick never backtracks, so a wrong first pick loses the whole step. It was not measured how often that happens. What is left is mostly steps carrying a change the reader can't read (an omission, a whole-provision substitution): those wait on the reader.

## 2026-12-13 (evening): T22 reads omissions and whole provisions substituted, 13,293 examples

**How:** the same command, with `model/lex.py`'s reader taught the changes it could never undo, now that both versions are official. The new forms are words omitted ('omit “X”', 'omit “X” and “Y”', 'omit the words from “A” to “B”', '“X” is omitted', "(in both places)"), one provision omitted or repealed ("omit subsection (6)", "Omit section 16 (…)", "subsection (3) is repealed", "section 86 … is repealed"), and one provision substituted ("for subsection (4) substitute—" and a block). More than one provision at once ("omit subsections (3) and (4)", "for paragraphs (b) and (c) substitute—") isn't read. `lex.READS` says which change records these match. `lex.py`'s own build still takes only what it can undo (`KINDS`), and its output is byte-identical to before (9,501 examples). On Lex's single-section units, the new forms are read with operations matching their records in 9,249 units; the 25,792 read before are unchanged.

**legislation.gov.uk's dots.** An omitted provision stays in the versions as its number and dots ("(5) . . ."), and omitted words become "..." or ". . ." in place. `undotted()` takes both out, three dots at a time ("provider...." keeps its full stop), headings included, because contract 2 prints an omission as nothing, as the executor makes it. A section of dots alone is a section omitted. The first try caught only ". . ." and kept 36 word omissions; with "..." too, 1,150. No dots are left in any example.

| | Units |
|---|---|
| Amending units read (25,792 before) | 35,041, in 1,273 amended Acts |
| … not a UK Public General Act | 2,942 |
| … the section's CLML not read | 4,070 |
| … the section in fewer than two versions | 768 |
| … apply to no version | 1,679 |
| … apply, but their step has a change no read unit makes | 12,289 |
| **Kept alone** | **10,544** |
| **Kept in a chain** (1,148 steps, 54 of them joining instruments) | **2,749** |
| **Examples** | **13,293** (16,204 operations; 800 amended Acts, 1,299 amending instruments; 3,655 in 1996 and 2000–2004) |

The operations are 6,021 substitute words, 3,088 insert a provision, 2,927 insert words, 1,907 omit a provision (897 whole sections), 1,150 omit words, 951 substitute a provision and 160 add at the end. One example of each new kind was read and is right: Learning and Skills Act 2000 s. 41(1)(b) losing "139A or", Finance Act 2004 s. 168(1)(e) replaced, and RIPA 2000 s. 19(2)(c) (the Serious Organised Crime Agency) omitted.

**Against the previous run's 9,107:** 9,102 are kept again, 6,936 with the same texts (the rest changed only by the dots taken out). The 5 lost each share a step with an insertion placed after an omitted provision ("after subsection (12)", (12) printed as dots), which has nowhere to go once the dots are gone. That is the cost of printing omissions as nothing, and it is kept.

**Against `model/lex.py`:** 4,345 units in both, 8,948 only here, 5,153 only there: 18,446 distinct units against T22's 20,000.

**Left:** 23,407 units whose records include a change not read or more than one section (the largest: units touching several sections); 37,728 units the reader can't read (definitions omitted, several provisions at once, "Omit—" lists, amending text that is itself repealed); 8,982 whose amending text Lex lacks; and the 12,289 that apply but share a step with one of those.

## 2026-12-13 (night): The UK held-out set, and the regex baseline's row on it (T22, T24)

**How:** `uv run eval/uk_heldout.py out/examples/uk-versions.jsonl out/examples/uk.jsonl`, then `uv run eval/run.py regex out/examples/uk-heldout.jsonl --by kind`. Decision 5 splits by amending Act, so the held-out set is a tenth of the amending instruments: an instrument is held out when the first byte of the SHA-256 of its ID is below 26. The rule doesn't depend on what else is in the data. `eval/uk-heldout.json` (committed) names the 141 held out of the 1,521 instruments in either UK file, with the items' count and hash. The items stay in `out/` because they hold Act text. They are `model/uk.py`'s examples from those instruments that make a whole step alone (chain [1, 1]), so both sides are official. Training must drop every example of a held-out instrument, from `model/uk.py`'s file or `model/lex.py`'s, whatever its chain.

| | Count |
|---|---|
| Held-out instruments (of 1,521) | 141 |
| … with items | 116, touching 227 amended Acts |
| Items | 944: substitute words 387, insert a provision 177, insert words 142, omit a provision 88, substitute a provision 41, omit words 38, add at the end 9, mixed 62 |
| Largest instruments | the Corporation Tax Act 2010 (169), the Finance Act 2016 (114), the Finance Act 2011 (67) |

**The regex baseline's row:**

| | items | exact | words | valid | unintended | edit F1 |
|---|---|---|---|---|---|---|
| all | 944 | 0% | 0% | 100% | 0% | 0% |

**It reads no UK drafting.** `engine/baseline.py` was written for Indian drafting ('for the words “X”, the words “Y” shall be substituted'). On 'for “X” substitute “Y”', 'after “A” insert “B”' or 'omit “X”' it returns no operations, and doesn't report the line as unread either. So every output is empty: "valid" and "no unintended change" hold only because an empty output changes nothing. The UK row says the baseline has no coverage of UK drafting. It doesn't measure how good it is on hard cases. `model/lex.py`'s reader is the UK equivalent, but it drew these labels, so its score would be 100% by construction and isn't reported. The comparisons that mean something on this set come with T26's 70B model and T27's fine-tune.

## 2026-12-13 (late): T22 reads UK Acts' Schedules, 15,425 examples; 20,580 distinct units with the rebuilt ones

**How:** the same commands: `model/uk.py`, then `model/lex.py`, then `eval/uk_heldout.py` and `eval/run.py`. A Schedule's paragraph is now a file of its own, as a section is. Its heading is the Schedule's number and title, the paragraph is a list item ("- 7. ..."), and its sub-paragraphs sit under it. So "paragraph 7(1) of Schedule 2" is `sch.2(7)(1)`, and so is Lex's "Sch. 2 para. 7(1)". A paragraph printed as dots leaves the Schedule's heading alone, which is exactly what OMIT_NODE leaves. The reader learnt these new forms:

- Schedules as places: "In Schedule 3, in paragraph 2(1)", "In paragraph 5 of Schedule 1", "Schedule 4 to the 2000 Act is amended as follows", "In Schedule 17A, paragraph 3 is amended as follows".
- A paragraph substituted or omitted by its bare number: "for paragraph 4 substitute—", "omit paragraph 7", "paragraph 9 is repealed".
- Anywhere in an Act:
  - words substituted over a range ('for the words from “A” to “B” substitute “C”', 165 operations);
  - words changed in every place ('(in both places)', ', in both places,', or "in both places" after the words; 488 operations, and "omit “X” in both places" used to be applied to one place only);
  - a location in an "is amended as follows" line, carried into the lines after it ("Section 9(2) is amended as follows.");
  - "(inserted by section 4 of …)", no longer counted as an instruction.

A Schedule counts as a place only where an instruction starts. "(which introduces Schedule 5)" or "In consequence of the omission of paragraph 9 of Schedule 3" doesn't count: the first try let those take over the file, and 13 units read before came out wrong. In the engine, `FILE_ID` takes `sch.1A`, `in_order` sorts `schedule-1a.md`, and `examples.named` sees "Schedule 2"; no Indian example says "Schedule" followed by a digit. A paragraph inserted whole isn't read, because Lex's text for one is garbled ("Section 2A) ****").

| | Units |
|---|---|
| Amending units read (35,041 before) | 40,348, in 1,327 amended Acts |
| … not a UK Public General Act | 3,150 |
| … the CLML not read | 4,602 |
| … in fewer than two versions | 995 |
| … apply to no version | 2,407 |
| … apply, but their step has a change no read unit makes | 13,769 |
| **Kept alone** | **12,200** |
| **Kept in a chain** (1,320 steps) | **3,225** |
| **Examples** | **15,425** (19,125 operations; 845 amended Acts, 1,356 amending instruments) |

The operations are 7,846 substitute words, 3,255 insert a provision, 3,238 insert words, 2,130 omit a provision, 1,419 omit words, 1,072 substitute a provision and 165 add at the end. **Schedule paragraphs:** 1,351 examples in 325 amended Acts (957 substitute words, 260 insert words, 193 omit a provision, 168 omit words, 86 substitute a provision, 73 insert a provision, 4 add at the end; 63 in chains). Three were read by eye and are right:
- Finance Act 2026 s. 92(2) puts VERA 1994 Sch. 1 para. 1(2) and (2A) up from £360 to £375 and from £220 to £230.
- The Civil Aviation Act 2012 omits Local Transport Act 2008 Sch. 4 para. 54(3).
- The EU (Withdrawal Agreement) Act 2020 changes "exit day" to "IP completion day" in Northern Ireland Act 1998 Sch. 3 para. 38, as the second unit of a two-unit chain.

**Against the previous run's 13,293:** 13,292 are kept again, 13,291 with the same texts. The one lost is S.I. 2016/1030 reg. 110(2) on the Care Standards Act 2000 s. 71(3A). Lex prints "Section 71(rules) is amended as follows" with no space, so "(rules)" reads as a label, and once the location is carried into the next line the target is s. 71(rules)(3A). That's one lost against 1,809 section units gained, and it is kept.

**`model/lex.py`:** 9,605 examples (9,501 before, none lost), the gain coming from the new forms on the changes it can undo.

**T22's 20,000:** 20,580 distinct amending units between the two files: 4,446 in both, 10,979 only here (official on both sides), 5,155 only in `model/lex.py`'s (before-text rebuilt).

**The UK held-out set, regenerated by the same rule:**
- 151 of 1,578 instruments: the 141 held out before, plus 10 that appear in the data for the first time.
- 1,102 items: 484 substitute words, 185 insert a provision, 161 insert words, 101 omit a provision, 48 substitute a provision, 47 omit words, 9 add at the end and 67 mixed. 129 of them are Schedule paragraphs.
- Largest instruments: the Corporation Tax Act 2010 (202), the Finance Act 2016 (127), the Finance Act 2011 (86).
- `eval/uk-heldout.json` is replaced. Nothing has trained yet, so it is still frozen before any training run.

The regex baseline scores 0% of 1,102 exact, empty outputs as before.

**Also mended:** `tests/test_engine.py` still expected "Section 9 is repealed." to go unread, and has failed since the omissions commit. It now expects the omission, and that `lex.py`'s build, which can't undo a repeal, never takes it. The suite is 79 tests.

**Left:**
- 25,268 units whose records include a change not read, or more than one provision.
- 43,295 the reader can't read: definitions, several provisions at once, "at the end insert", "to the end", paragraphs inserted whole.
- 10,548 whose amending text Lex lacks, and 9,811 amending Schedule paragraphs not placed.
- Schedule Parts ("Sch. 2 Pt. 1 para. 3", about 1,500 records) and whole Schedules (4,795 records).

## 2026-12-13 (later still): Lettered Schedules, and T27's groundwork

**Lettered Schedules.** `engine/ops.schema.json`'s target pattern took `sch.2` but not `sch.1A`. The executor checks every operation against it, so every change to Schedule 1A, 7AC or 17A was refused, with no reason given, and showed up as "applies to no version". The previous commit widened `FILE_ID` but not the schema. Now that both take a letter, `model/uk.py` keeps 15,671 examples (19,437 operations), none lost. That's 246 more, all in lettered Schedules, so 1,597 examples are now Schedule paragraphs. Distinct units with `model/lex.py`'s: 20,826. The UK held-out set, regenerated by the same rule, is 152 of 1,587 instruments and 1,119 items, 146 of them Schedule paragraphs. The regex baseline still scores 0% exact.

**T27's groundwork, built and tested without a GPU:**

- `model/sanshodhan.py` asks a model served behind an OpenAI-compatible API. vLLM on the DGX serves the 70B baseline and the fine-tune's LoRA alike. The answer is decoded under `ops.schema.json`, with each target held to an ID the input shows (decision 2). `SANSHODHAN_GRAMMAR` is E5's switch: enum, schema or none. `SANSHODHAN_SHOTS` gives T26's 70B model its few examples. It's a system for `eval/run.py`, so T26's and T27's rows come from the same harness as the baseline's. It uses the standard library only. Tested against a stub server on localhost: the request's grammar, its target enum, and free decoding without one.
- `model/mix.py` writes E7's sources as TRL's prompt and completion:

  | Source | Train | Validation | Instruments | Characters (median, 99th percentile, most) |
  |---|---|---|---|---|
  | uk (official both sides) | 13,566 | 741 | 1,232 | 2,320, 8,796, 22,423 |
  | uk-rebuilt (units `model/uk.py` lacks) | 4,478 | 284 | 697 | 3,278, 13,475, 29,998 |
  | silver | 74 | 1 | 10 | 2,446, 28,855, 28,855 |
  | synthetic (template half) | 47,439 | 2,561 | 50,000 | 1,419, 6,273, 12,707 |

  - Every example of a held-out instrument is left out, whatever its chain. It goes by `held_out()`, the rule, not the list, so an instrument new to the data can't slip in. The UK count checks out: 14,307 written, the number left once those instruments are removed.
  - Validation is a twentieth of instruments, by a different hash.
  - A silver example from a law IndiaAmend-200 tests stops the script; there are none.
  - The enum refuses no gold target in the 1,119 held-out items.
- `model/train.py` is LoRA through TRL 1.20's `SFTTrainer`, with the loss on the operations only. Two of TRL's defaults would have hurt:
  - `max_length` 1,024 cuts an example's end, which is the operations. So the default is 4,096 tokens (above the UK's 99th percentile at about 3.5 characters a token), and a longer example is left out, not cut.
  - The learning rate, 2e-5, suits a full fine-tune. LoRA gets 2e-4.

  Transformers 5's `apply_chat_template` returns a dict by default, so counting tokens with `len()` would have counted its keys and let everything through. That is tested with a stub tokenizer. **Not yet run on a model:** it needs a base model's weights, which the next step is to download.

**A note for E7:** the synthetic half is drawn from the current Constitution, among other trees. That text contains the after-text of the 80th to 106th amendments IndiaAmend-200 tests. A model trained on synthetic data has seen those articles as they stand now, but not the amending provisions or their operations. Decision 1 planned synthetic data on the Constitution, and E7's "plus synthetic" arm should be read with this in mind.

## 2026-12-14: T27's first run, UK data alone: 99% on the UK held-out set, 51% on IndiaAmend-200

E7's first arm, run on Kaggle's free GPUs with `model/kaggle.ipynb`:

- Qwen3-1.7B (decision 7) with LoRA (rank 16), trained on the official and rebuilt UK examples. That is 18,044 examples, less 27 longer than 4,096 tokens, so 18,017.
- One epoch, an effective batch of 32 and a learning rate of 2e-4, in float16 on two T4s.
- Training took 4.6 hours. With scoring, the run used 6.3 of Kaggle's 30 weekly GPU-hours.
- Final training loss 0.0145. Validation loss 7.3e-5 on 741 examples from instruments training didn't see.

Scoring used vLLM 0.35 on a T4, which worked despite the worry about newer releases and older GPUs. It ran under the target enum (E5's default), with thinking off and one run per item. **So the Same column is 100% by construction here**, not a finding on determinism.

**The UK held-out set** (1,119 items from 127 instruments; the regex baseline gets 0%): 99% exact, 99% the same words, 99% valid, 0% unintended, 99% edit F1, 2.9 seconds an item. Every miss involves SUBSTITUTE_WORDS:

| Kind | Items | Exact |
|---|---|---|
| SUBSTITUTE_WORDS | 492 | 98% |
| INSERT_WORDS+SUBSTITUTE_WORDS | 8 | 88% |
| INSERT_NODE+SUBSTITUTE_WORDS | 8 | 75% |
| ADD_AT_END+SUBSTITUTE_WORDS | 1 | 0% |
| The other 24 kinds | 610 | 100% |

Before trusting that, I checked it isn't memorised text. None of the 1,119 held-out provisions appears in training, with or without its heading. 25 gold outputs do occur verbatim among training outputs, but they are short ones (an OMIT_NODE, say), not their inputs. The split holds; what the number says is that UK amending drafting is regular enough for a 1.7B model to learn from 18,000 examples.

**IndiaAmend-200**, from training on UK text alone, beside the regex baseline's row (4 Dec):

| Stratum | Items | Exact | Words | Valid | Unintended | Edit F1 | Baseline exact | Baseline edit F1 |
|---|---|---|---|---|---|---|---|---|
| formulaic | 100 | 76% | 81% | 87% | 1% | 82% | 100% | 100% |
| hard | 94 | 24% | 30% | 47% | 5% | 47% | 0% | 55% |
| all | 194 | 51% | 56% | 68% | 2% | 61% | 52% | 74% |

- The strata are the baseline's own (decision 3), so its 100% and 0% are by construction. The comparison isn't the gate either, which goes by the readers' label (T21) and against the 70B model (T26).
- What it does show:
  - On the half the baseline gets wrong by construction, the model gets 24% exact.
  - On the half the baseline gets right, the model falls 24 points short.
  - It changes words gold doesn't in 5% of hard items, where the baseline changes none.
- M2.md's risk "UK drafting doesn't transfer" said the UK-only model would be far below the baseline. It isn't: 51% against 52% overall. Indian silver and synthetic data (E7's next two arms) are what should lift the formulaic half.
- **3 of the 194 items were refused by the server** (HTTP 400) and scored invalid. **Corrected 15 Dec:** I put one refusal down to `constitution/101 s.16`'s length, but it wasn't that. The next run, with 32,768 tokens, was refused on the same three. They are the three items whose input shows no law (`shown` false): `biodiversity s.2`, `competition s.2` and `waqf s.46`. The target enum is empty for them, and the server rejects an empty enum as a schema. See 15 Dec.
- Answers took 11.2 seconds an item, against 2.9 on the UK set. Indian inputs and answers are longer, and one T4 generates about 26 tokens a second.

**For E7's third arm:** the "all" mix, 65,000 examples, would take about 16 hours on two T4s at this run's 1.09 examples a second. That is past Kaggle's 12-hour session, so it needs fewer synthetic examples or the DGX.

## 2026-12-15: E7's second arm, UK plus Indian silver: 56% on IndiaAmend-200

This run was the same as the first in every way but its data:

- The same notebook, environment, seed and settings, with the 73 silver training examples added. That is 18,090 examples once the 28 over 4,096 tokens are left out; one of those 28 is a silver example.
- Training took 4.7 hours, and the run 6.4 GPU-hours, so this week has used about 12.7 of Kaggle's 30.
- The silver laws (IBC, Arbitration, POCSO) aren't among IndiaAmend-200's; `model/mix.py` stops if one is. So what the 73 examples carry is Indian drafting, not the laws tested.

**IndiaAmend-200**, both arms beside the regex baseline:

| Stratum | Items | UK exact | UK + silver exact | Words | Valid | Unintended | Edit F1 | Baseline exact | Baseline edit F1 |
|---|---|---|---|---|---|---|---|---|---|
| formulaic | 100 | 76% | 83% | 83% | 91% | 0% | 83% | 100% | 100% |
| hard | 94 | 24% | 28% | 35% | 50% | 2% | 49% | 0% | 55% |
| all | 194 | 51% | 56% | 60% | 71% | 1% | 63% | 52% | 74% |

- 73 examples, 0.4% of the training set, moved IndiaAmend-200 by 5 points:
  - 7 on the formulaic half and 4 on the hard half, about 10 items in all;
  - unintended changes fell from 2% to 1%, and on the hard half from 5% to 2%.
- This arm is now 4 points above the regex baseline overall: 56% against 52%.
- **One run per arm:** about ten items between them is a real difference only if it holds across seeds. Kaggle's quota allows a second seed of each arm if it matters for the write-up.

**The UK held-out set** is unchanged at 99%. Every row by kind matches the first arm, except that the one ADD_AT_END+SUBSTITUTE_WORDS item is now right. The Indian examples cost the UK nothing.

**The three refused items, and the fix.**

- Both runs lost the same three items, `biodiversity s.2`, `competition s.2` and `waqf s.46`, so the comparison between the arms holds.
- Their inputs show no law:
  - a preamble;
  - words replaced "wherever they occur" across a whole Act;
  - a section placed after one the same amending Act omits.
- With no IDs, `sanshodhan.schema` made an empty enum, and the server refused the request.
- It now keeps the target pattern when the input shows nothing, so a model can still name `preamble` or `s.2`. Scores from now on may differ from these two arms by up to those three items.
- The real fix is T19's input showing the law these provisions touch, as was done on 30 Nov for named Chapters and Parts.

**E7's third arm** ("all", with 47,439 synthetic examples) would take about 16 hours on two T4s, past a 12-hour session. Two ways to run it:

- **Kaggle:** with 10,000 synthetic examples, training takes about 7 hours and the run about 9, which fits a session and the week's quota.
- **The DGX:** the full mix, as planned.

## 2026-12-15 (later): E7's third arm, "all": 58% on IndiaAmend-200

The same notebook and seed again, with 10,000 of the 47,439 synthetic examples added, sampled with seed 27:

- 28,090 training examples once the 28 over 4,096 tokens are left out; none of the 28 is synthetic.
- Training took 6.0 hours, and the run 7.7 GPU-hours, so this week has used about 20.4 of Kaggle's 30.
- train_loss 0.0117, eval_loss 8.2e-5 on the UK validation set.
- This run had the empty-enum fix: vLLM answered all 1,313 requests, none refused.

**IndiaAmend-200**, all three arms beside the regex baseline (the Words to Edit F1 columns are this arm's):

| Stratum | Items | UK | UK + silver | All | Words | Valid | Unintended | Edit F1 | Baseline exact | Baseline edit F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| formulaic | 100 | 76% | 83% | 85% | 86% | 91% | 1% | 87% | 100% | 100% |
| hard | 94 | 24% | 28% | 30% | 36% | 56% | 2% | 56% | 0% | 55% |
| all | 194 | 51% | 56% | 58% | 62% | 74% | 1% | 69% | 52% | 74% |

- Against the second arm that is 4 more items: 2 formulaic, 2 hard.
- **The hard gain may be the fix, not the data.** The three items the earlier arms lost are all hard, so the 2 extra hard items could be them. `eval/run.py` writes no per-item results, so this run can't tell. The formulaic gain isn't touched by the fix.
- Validity rose more than exactness: 74% against 71%, and on the hard half 56% against 50%. Edit F1 on the hard half (56%) now matches the baseline's (55%).
- This arm is 6 points above the regex baseline overall: 58% against 52%. On the formulaic half it is still 15 points below the baseline, which gets 100% there by construction.
- **One run per arm, as before.** 4 items is inside what a second seed could move.
- **The synthetic examples include the Constitution.** 2,000 of the 10,000 are random edits on the current Constitution, and IndiaAmend-200 tests 23 Constitution items (6 formulaic, 17 hard). The edits are random, not the real amendments, so no answer leaks; but the model has seen that law's text and IDs, which no other tested law gets. Scoring with `--by stratum,law` would show whether the Constitution items gain more than the rest.

**The UK held-out set** stays at 99%. Every row by kind matches the second arm.

**What E7 shows so far.** Each source helped on Indian items without costing UK items: 51%, then 56%, then 58%. The steps shrink, and the last is within one seed's noise and the fix. The paraphrased half waits for T26.

**Corrected the same day: the full synthetic set doesn't need the DGX.**

- The entries of 14 and 15 Dec put all 65,000 examples at about 16 hours, at the UK examples' speed. Synthetic ones are shorter: this run's 10,000 added 4,750 seconds of training, 0.48 seconds each against 0.93 for the rest.
- At that rate the full mix trains in about 10.9 hours, and the whole run takes about 12.6. That is an estimate until it runs.
- It is too near Kaggle's 12-hour session for one, so `model/kaggle.ipynb` now splits it: `model/train.py --stop-at` leaves a checkpoint at step 1,400 of about 2,050, and a second session carries on with `--resume` and scores.
- Checked on the CPU with a tiny model, as one process and as two: the stopped and resumed run's weights equal an unbroken run's exactly. Not yet checked in float16 on the T4s.
- `eval/run.py --save` now keeps each item's output and scores, so the next run can be read by law, by the readers' label, and item against item.

**16 Dec: the first of the two sessions is done, and resuming works on the T4s.**

- It stopped at step 1,400 of 2,048 with its checkpoint, after 7.9 hours of training and 8.1 in all. There are no scores until the second session.
- That is 20.4 seconds a step, so the whole mix should train in about 11.6 hours and take about 13.6 over the two sessions, not the 10.9 and 12.6 above.
- A test in a second notebook took the checkpoint from the first one's output and trained 10 more steps, in float16 on both T4s. It started at step 1,401, and the learning rate (6.54e-5 to 6.44e-5) and the loss (about 1e-4 to 2e-5, inside the last steps' range) carried on from the first session's. It doesn't show that the weights match an unbroken run's; only the CPU check does that.
- The second session waits for Kaggle's weekly quota, which resets on 19 Dec.

## 2026-12-23: E7's full mix, all 47,439 synthetic examples: 59% on IndiaAmend-200

The second session carried on from step 1,400 to 2,048 and scored. Training took 11.8 hours over the two sessions, and the runs 13.8. The settings and the seed are the other arms'. The timer meant to start this session on 19 Dec didn't, so it ran on the 23rd.

| Stratum | Items | UK | UK + silver | + 10,000 synthetic | + all synthetic | Words | Valid | Unintended | Edit F1 | Baseline exact |
|---|---|---|---|---|---|---|---|---|---|---|
| formulaic | 100 | 76% | 83% | 85% | 88% | 90% | 94% | 0% | 88% | 100% |
| hard | 94 | 24% | 28% | 30% | 28% | 32% | 47% | 5% | 58% | 0% |
| all | 194 | 51% | 56% | 58% | 59% | 62% | 71% | 1% | 70% | 52% |

- **Nearly five times the synthetic data bought 1 point.** Formulaic items rose 3 points; hard ones fell 2, and their validity fell from 56% to 47%. One seed each, so none of these steps is outside noise. More of the same synthetic data is not the way to the hard half.
- The UK held-out set stays at 99%.
- **The Constitution items gain nothing special** from the synthetic edits on the Constitution: 13 of 23 exact (57%), against 101 of 171 (59%) for the other laws.

**Why the misses miss.** 80 items are not exact. 56 of them are invalid: an operation doesn't apply. Replayed here (all 194 score the same as on Kaggle), the first error in each is:

| First error | Items |
|---|---|
| The quoted words are not in the provision as quoted (a comma, a capital, a singular, or the wrong words) | 24 |
| The quoted words occur more than once, and the operation doesn't say which | 13 |
| The target doesn't exist, or its ID is ambiguous | 12 |
| A new section's block lacks a number and heading the engine can read | 4 |
| The output was cut off before its end | 2 |
| It names a whole file | 1 |

So 37 of the 56 are about finding words in a text the engine holds, and the engine's error says what is wrong, often with the nearest match. Two things to try, neither tested: show the model that error and ask again, or train on examples where the quoted words are ambiguous or slightly off. Neither can use the test items to choose between them.

## 2026-12-24: Asking again with the engine's error doesn't help; heading edits were never taught

**How:** `SANSHODHAN_RETRIES=2` (`model/sanshodhan.py`) shows the model the engine's error when its answer doesn't apply to the law its input shows, and asks again, up to twice. Run with E7's full-mix adapter on a new development set, `model/dev.py`: 120 provisions no model trained on, from Acts IndiaAmend-200 doesn't test (71 of the IBC's 2026 Act, 49 unchecked ones of the older replays). Where it has gold (105), that is the regex baseline's, so it leans easy; the other 15 can only show validity. 1.4 GPU-hours.

| Development set | Items | Exact | Valid |
|---|---|---|---|
| No retry | 120 | 78 | 99 |
| Up to 2 retries | 120 | 78 | 100 |

- Of the 21 rejected answers, 18 came back word for word the same. Two changed and still failed; one became valid, on an item without gold.
- The model was only ever trained to answer once. Nothing taught it to read an error.
- **IndiaAmend-200 was not run with retries**: nothing here earned it. The switch stays, off by default.

**What the misses show: marginal headings.** 7 of the 120 provisions change a section's marginal heading. The model gets none right, and never uses the `/heading` target: it edits the section's text instead. Of the 65,557 training examples, 1 has a `/heading` target (an Indian silver one); the synthetic data and the UK data have none. That is a hole in the training data, not a limit of the model. The next thing to try is synthetic examples of heading edits, with examples of an error and its correction if retries are to work; both need a training run. Not tested.

## 2026-12-25: Training further on the lessons: 86 of 120 on the development set (from 78), a small loss on the UK set

**How:** E7's full-mix adapter, trained once more through 11,574 lessons (`model/lessons.py`: 3,000 heading edits, 1,500 misquotes, 3,000 errors with their corrections, 4,074 old examples), at half the learning rate (1e-4). One seed. Training took 2.3 hours, the run 5.7. An earlier attempt crashed after 4 minutes: both GPU processes created the same signature-cache file. With a cache for each process (`model/train.py`), it trained to the end.

| Set | Items | Exact before | Exact after | Valid before | Valid after | After, up to 2 retries: exact | Valid |
|---|---|---|---|---|---|---|---|
| Development | 120 | 78 | 86 | 99 | 107 | 86 | 109 |
| UK held-out | 1,119 | 1,104 (98.7%) | 1,099 (98.2%) | 1,108 | 1,115 | 1,100 | 1,116 |

- **Heading edits are learnt.** All 7 development items that need the `/heading` target now use it (none did); 5 are exact. Of the other two, s. 12 has the right words but not the gold's operations, and s. 27 has no gold that could be met.
- **Development: 13 gained, 5 lost.** All 5 lost still give the right words; the operations differ from the gold's. The gold is the regex baseline's and leans easy. One seed: a gain this size comes up by chance about 1 time in 10 (two-sided sign test, p = 0.10).
- **UK: 3 gained, 8 lost** (p = 0.23, so it may be noise). Validity rose, by 7. 4 of the 8 lose the comma at the end of a quoted phrase, which looks like a side effect of the lessons; not tested.
- **Retries still fix next to nothing.** On the development set, of 13 rejected answers, 10 came back unchanged, 1 changed and still failed, and 2 became valid but not exact. Training on corrections did not teach the model to use the error. The switch stays off.
- **IndiaAmend-200 has not been run with this adapter.** The condition set beforehand was a better development score and a UK set still at 99%; the UK set rounds to 98%.

### The same adapter on IndiaAmend-200: 60% exact (from 59%), 68% with the right words (from 62%)

**How:** one scoring pass, retries off, 0.7 GPU-hours. The UK set had missed the condition above (98.2%, not 99%); the run went ahead anyway, on a decision made before its score was known.

| Stratum | Items | Exact before | Exact after | Words before | Words after | Valid before | Valid after | Unintended after | Edit F1 after | Baseline exact |
|---|---|---|---|---|---|---|---|---|---|---|
| formulaic | 100 | 88% | 87% | 90% | 94% | 94% | 97% | 0% | 88% | 100% |
| hard | 94 | 28% | 31% | 32% | 39% | 47% | 57% | 6% | 58% | 0% |
| all | 194 | 59% | 60% | 62% | 68% | 71% | 78% | 2% | 70% | 52% |

- **Exact didn't really move**: 114 to 116 items, 12 gained and 10 lost (sign test, p = 0.83).
- **The resulting text did.** The words are right on 131 items, from 120: 12 gained, 1 lost (p = 0.003). Validity rose from 138 to 151: 16 gained, 3 lost (p = 0.004). These tests cover this set's items, not the luck of a training run: there is still one seed.
- 9 of the 10 items lost on exact still have the right words; the operations differ from the gold's. 15 items in all now have the right words without being exact (6 before).
- **Headings:** 8 items need the `/heading` target. All 8 now use it (none did), and 4 are exact, a third of the 12 gained.
- **What still doesn't apply** (43 items, from 56), by first error: quoted words not found 16 (from 24), quoted words ambiguous 15 (13), target missing or ambiguous 7 (12), a new section's block 2 (4), broken or cut-off output 2 (2), a whole file named 1 (1). Misquotes and targets improved; words that occur more than once did not, and the lessons barely cover them (233 of the 3,000 corrections, and no kind of first-time example made for them).
- Fixes must be chosen and checked on the development set, not here.

## 2026-12-25: T21 read by Claude, not by people: 191 of 194 items stand as they are, and only 5 are non-formulaic

**How:** no outside readers will come (the user's decision, 25 Dec), so two fresh Claude sub-agents took the two readers' parts. Each marked all 194 provisions' drafting from the text alone, then checked its share of the items' law before and after, 19 of them read by both (`indiaamend.py pack`'s split). They saw no strata, no gold operations and no system's output on any item; the commit subjects in their context did give some overall scores. The rule for "formulaic", written before they started: every change is a stock direction that names its place and quotes its words or gives the full new text; many such changes in one provision are still formulaic.

**How far to trust it:** both readers are the same model, so their agreement is not two people's. Claude also drafted the hand-made labels they checked. This is a machine's reading, and any release must say so. Decision 4 ("a person has read it") is not met.

- **Drafting: 189 formulaic, 5 not, the readers agreeing on all 194.** The 5: Biological Diversity 2023 s. 37 and Waqf 2025 s. 22 ("after the words … shall be substituted"), Waqf s. 46 (a place "as so omitted"), Motor Vehicles 2019 s. 69 (two changes paired by "respectively") and s. 70 (one change acts on another's result). 36 others are formulaic with a note, most often a proviso or Explanation inserted with no stated place.
- **The law after: 191 right, 3 flagged; the 19 shared items agree.** Checked against the Gazette's pages:
  - Motor Vehicles s. 17 is a label error: the Act omits "other than a transport vehicle," with its comma, and the gold leaves the comma in s. 41(8).
  - Motor Vehicles s. 11 ("mayeither") and Biological Diversity s. 38 ("Ifany") carry spaces our extraction lost; the Gazette prints them. The input has the same slip, so a system that copies it still matches.
  - The frozen set is left as it is, so every score so far stays comparable. No exact score of the full mix or the lessons adapter depends on the three; the lessons adapter's right words on s. 17 repeat the label's error, so its 131 would be 130. They are for IndiaAmend-v2 to mend.

**What it does to the gate.** The gate is set on the non-formulaic items, and there are 5. All 5 are in the hard half, so the baseline gets 0; the lessons adapter gets 1 (s. 69), as the full mix did. That is 20 points above the baseline on paper, and one item in fact: **it can't show the gate passed or missed.** The hard half is hard mostly because the regex baseline doesn't cover its stock forms, not because its drafting is unusual. The gate needs restating before the 70B baseline is run; the rule for "formulaic" won't be loosened now that scores are known.

## 2026-12-25: E5: the constraints help on Indian drafting, and one line of our schema was hurting UK scores

**How:** the lessons adapter with no retries, scored with free text ("none"), under the schema alone ("schema"), and under the schema with targets held to the input's IDs ("enum", the default, scored earlier). 4.3 GPU-hours. "Well-formed" is JSON that `ops.schema.json` accepts; "valid" also needs every operation to apply to the law. All scores here are from before the fix below.

| Set | Grammar | Exact | Words | Valid | Well-formed |
|---|---|---|---|---|---|
| IndiaAmend-200 (194) | none | 112 (58%) | 126 | 139 | 175 (90%) |
| | schema | 114 (59%) | 129 | 146 | 192 (99%) |
| | enum | 116 (60%) | 131 | 151 | 192 (99%) |
| Development (120) | none | 86 | 92 | 104 | 110 |
| | schema | 86 | 93 | 107 | 115 |
| | enum | 86 | 93 | 107 | 114 |
| UK held-out (1,119) | none | **1,109 (99.1%)** | 1,113 | 1,115 | 1,118 |
| | schema | 1,099 (98.2%) | 1,103 | 1,115 | 1,118 |
| | enum | 1,099 (98.2%) | 1,103 | 1,115 | 1,118 |

**Against what we expected** ("100% validity with constraints, and a measurable exact-match gain"): neither half holds as written.

- **IndiaAmend-200: constraints make more answers apply.** None to enum: 12 more valid, none lost (sign test, p < 0.001). Exact goes up by 4 and none is lost, too few to be sure of (p = 0.125). The schema and the target rule each give about half: 7 and 5 valid, 2 and 2 exact.
- **Validity isn't 100%, and a grammar can't make it so.** It fixes the form of an answer, not whether the quoted words are in the law. Every answer that is still broken JSON under a grammar was cut off at the 2,048-token limit.
- **Development: no difference in exact** (1 gained, 1 lost).
- **UK: the grammar cost 10 items** (1 gained, 11 lost, p = 0.006), and that was our mistake, below.
- **Speed: no clear cost**, within 7% a set either way.

**The mistake.** vLLM's grammar holds an answer to the order of keys in the schema. Ours listed `"to"` (for "from X to Y") before `"new"`; all 150 substitutions with a `"to"` in the training data write it after. So once the model had written `"new"`, the grammar forbade the `"to"` it was taught to write next, and it wrote a wrong `"last": true` instead. All 11 UK items lost are this. Of the 16 UK items that need a `"to"`, 14 are exact with free text and 3 under the grammar.

- **Fixed** in `engine/ops.schema.json` by moving one key, with a check in `tests/test_model.py`. Every training answer now fits the grammar's order.
- **Every score before this fix that was made under a grammar carries the mistake**, E7's arms and the lessons run included, so UK scores are understated. IndiaAmend-200 has 4 items that need a `"to"`; none is exact with free text either, so little should change there.
- It was found on the UK set, and the fix comes from the training data's order, not from tuning on a test set.

### Scored again with the fix: UK 99.2%, the other two sets unchanged

**How:** the same adapter, enum grammar, no retries, all three sets, 2.3 GPU-hours. IndiaAmend-200 was included so that the 70B comparison uses the corrected grammar.

| Set | Items | Exact before | Exact after | Words after | Valid after |
|---|---|---|---|---|---|
| UK held-out | 1,119 | 1,099 (98.2%) | **1,110 (99.2%)** | 1,114 | 1,116 |
| IndiaAmend-200 | 194 | 116 (60%) | 116 (60%) | 131 | 151 |
| Development | 120 | 86 | 86 | 93 | 107 |

- **All 11 UK items came back and none were lost.** No other UK answer changed, and no development answer. One IndiaAmend-200 answer changed (Companies 2019 s. 31) and still doesn't apply.
- **The grammar now costs nothing on any set:** against free text it is 1,110 to 1,109 on the UK set, 116 to 112 on IndiaAmend-200, and 86 each on the development set.
- **IndiaAmend-200's numbers to compare with the 70B model stay as they were:** 60% exact, 31% on the hard half.
- The lessons run's fall on the UK set (1,104 to 1,099) was measured with the mistake on both sides. The full mix has not been scored with the fix, so 1,110 can't be set against its 1,104.

## 2026-12-27: T26: Claude on IndiaAmend-200: Opus 5.6 gets 88%, Haiku 5.5 69%, Sanshodhan 60%

**How:** the comparison set in M2.md's Gate section before either was run (`model/claude.py`): the same prompt, operations and target IDs, 5 examples in the prompt, one run each. Haiku chose the 5 examples on the development set, by the rule, but only just: 73 exact with them, 72 without (13 gained, 12 lost). Haiku ran live, Opus through the Batch API at half price. The test text went to Anthropic's API. The 32B open model is still to come.

| System | Exact, hard (94) | Exact, formulaic (100) | Exact, all (194) | Words | Valid | Unintended | s/item | $/item |
|---|---|---|---|---|---|---|---|---|
| Regex baseline | 0% (by construction) | 100% (by construction) | 52% | | | | | about 0 |
| Sanshodhan, 1.7B | 31% | 87% | 60% (116) | 131 | 151 | 2% | 10.0, on a T4 | about 0.0010 |
| Claude Haiku 5.5 | 52% | 84% | 69% (133) | 151 | 167 | 1% | 5.0 | 0.0018 |
| Claude Opus 5.6 | 77% | 99% | 88% (171) | 175 | 182 | 0% | not measured | 0.063 (0.032 in batch) |

- **Both beat Sanshodhan on the hard half.** Haiku: 21 gained, 1 lost (sign test, p < 0.001). Opus: 43 gained, none lost. On the formulaic half Haiku is level (7 gained, 10 lost, p = 0.63) and Opus is better (13 gained, 1 lost, p = 0.002). One item of the 194 is exact for Sanshodhan alone (Motor Vehicles 2019 s. 31).
- **Sanshodhan has no clear price advantage over Haiku as it was run.** 10 seconds an item on a T4 is $0.0004 to $0.0019, at rental prices from $0.15 to $0.70 an hour; the table uses Google Cloud's $0.35 (prices looked up 27 Dec, from secondary listings). Haiku is $0.0018 live and half that in batch. Sanshodhan was run one item at a time; serving many at once would cost less, by an amount not measured. Against Opus it is about 60 times cheaper live, 30 in batch.
- **What is left to claim for the small model:** open weights that run on one's own hardware with no text sent out, and level accuracy with Haiku on stock drafting. Not: better, or cheaper, than a small hosted frontier model.
- **The test set isn't the obstacle.** Opus gets 77% of the hard half, so at least that much of it can be solved from the input shown.
- **In Claude's favour:** Claude drafted many of the labels and read them all, though every system is scored on the law it produces. **Against it:** the API's schemas don't take our patterns for `new` and `label`, so some answers that vLLM's grammar would have prevented count as invalid (at least 5 of Haiku's 27 and 3 of Opus's 12).
- Claude's outputs have not been used for training.
- **Corrected 30 Dec:** Opus's totals were written as 170 exact and 174 with the right words; the saved run has 171 and 175. The percentages and the tests were right.

## 2026-12-30: T27: Sanshodhan on Qwen3-4B: 80% on the development set, 100% on the UK set, 69% on IndiaAmend-200. It is the release

**How:** `model/kaggle-4b.ipynb`, under the rule set in M2.md on 27 Dec, before training: the 4B is released if it gets more than 86 of 120 on the development set and at least 98% on the UK set. One training pass over 35,618 examples (less 146 longer than 3,072 tokens) in two sessions, 16.8 hours of training on two T4s. Enum grammar, no retries, one seed. Scored 28 Dec, one run on each set; an earlier try stopped before answering anything. The 1.7B is the lessons adapter with the corrected grammar.

| Set | Items | 1.7B exact | 4B exact | Gained, lost | Sign test | 4B words | 4B valid |
|---|---|---|---|---|---|---|---|
| Development (chooses) | 120 | 86 (72%) | **96 (80%)** | +10 -0 | p = 0.002 | 98 | 111 |
| UK held-out (chooses) | 1,119 | 1,110 (99.2%) | **1,119 (100%)** | +9 -0 | p = 0.004 | 1,119 | 1,119 |
| IndiaAmend-200 (reported only) | 194 | 116 (60%) | **134 (69%)** | +21 -3 | p < 0.001 | 144 | 160 |
| hard | 94 | 29 (31%) | 39 (41%) | +13 -3 | p = 0.02 | 48 | 61 |
| formulaic | 100 | 87 | 95 | +8 -0 | p = 0.008 | 96 | 99 |

- **Both conditions hold, so the 4B is released.**
- **Is the UK 100% real?** No held-out input or provision is in the training data, with punctuation, spacing and case ignored, and the saved answers score the same when scored again here. 2 of the 1,119 show law that a training example also shows, under a different provision. The set is mostly stock drafting, so it is now too easy to tell models apart.
- **The development set isn't fully unseen:** 33 of its 120 items show law that some synthetic examples were built on, though not the same amendments. Both models had such examples. On the other 87 the 4B leads 68 to 61 (+7 -0, p = 0.016). IndiaAmend-200 has no such item.
- **Against Claude on IndiaAmend-200:** level with Haiku 5.5 over all (134 to 133). Behind it on the hard half, 39 to 49 (+6 -16, p = 0.053), and ahead on the formulaic half, 95 to 84 (+13 -2, p = 0.007). Opus 5.6 is far ahead: 171 over all, 72 on the hard half, where the 4B gets nothing that Opus misses (+0 -33).
- **What still fails on IndiaAmend-200:** 34 answers don't apply, mostly because the quoted words aren't in the law or occur more than once. On the Constitution's 23 items it gets 13 and the 1.7B 14.
- **Unintended changes:** 8 answers on the development set, from 4; 4 on IndiaAmend-200, from 3.
- **Speed isn't comparable.** Ten requests ran at once, so the 30 seconds an item measured here includes waiting; the 1.7B's 10 seconds was one at a time. The 4B's cost an item has not been measured, so the 1.7B's $0.0010 must not be quoted for it.
- **Not a clean test of size.** The 4B had 10,000 synthetic examples, not 47,439, and one pass, not two.
- **Published 30 Dec** (T29): https://huggingface.co/joserman/sanshodhan-4b, revision 46752ee, by `model/kaggle-release.ipynb`. The three files, downloaded again without a login, are the ones uploaded. The published copy has not been served and scored again.

## 2026-12-30 (later): `amend apply` and `amend verify`

**How:** `amend/cli.py`, installed with pip in a clean environment and run on the Gazette PDFs, each Act on the result of the one before it. Rules only, no model.

| Act | Provisions | Applied | Applied, to check | Not applied |
|---|---|---|---|---|
| IBC, 2017 Act | 8 | 8 | 0 | 0 |
| IBC, second 2018 Act | 37 | 35 | 0 | 2 |
| Arbitration, 2015 Act | 24 | 19 | 0 | 5 |
| Arbitration, 2019 Act | 14 | 10 | 2 | 2 |
| Arbitration, 2021 Act | 3 | 3 | 0 | 0 |
| POCSO, 2019 Act | 10 | 7 | 0 | 3 |
| All | 96 | 82 | 2 | 12 |

- **Not a measure of accuracy.** The rules were developed on these Acts. On Acts nobody had read they got 52% right (T20).
- **The same law as the checked replays** (T18) in every file, for the IBC to August 2018 and the Arbitration Act to 2021, but for four (IBC s. 22; Arbitration ss. 11, 12 and 37). There a provision only partly applied: the replay keeps the part that did, and `amend` leaves the whole provision out.
- **`verify`** reproduces 9 of the RTI Act's 13 amending commits exactly and 2 but for punctuation or spacing; one has no instruction to replay. The last is the DPDP Act's s. 44(3), whose words leave s. 8(1)(j)'s proviso standing where DoPT's text drops it. For the Constitution (M0) it is 3 of 4 exactly, and 1 but for punctuation or spacing.
- **The Constitution's silver history** has footnotes, not amending text, so nothing can be replayed. `verify` flags 9 of its 443 commits for numbering. One is a real mistake in the parse: art. 360's clause (5) sits inside clause (4). The other 8 were read next, below.
- `--model` is tested against a stand-in, not yet against the real model.

## 2026-12-30 (later still): the Constitution's numbering flags

**How:** each of the 9 flagged commits read against the PDF's text, the causes fixed, and `out/constitution-current` and `out/constitution-silver` built again (the old ones are kept beside them, `.stale-2026-12-30`).

| | Before | After |
|---|---|---|
| Numbering breaks in the current text | 28, in four Schedules | 0 |
| Versions, of 444, with a break anywhere | 444 | 0 |
| Commits `verify` flags for numbering | 9 | 0 |
| E1: files whose words match / provisions that read back the same | 483 of 483 / 2760 | 483 of 483 / 2756 |

- **A footnote was in the law.** The Sixth Schedule's note on para. 3 runs over two more pages ("Foot-note Continue"), and most of paras. 3A and 3B, which apply in Assam alone, had been read as part of para. 3. They are back in the note. E1 can't see this: it compares the files with the lines the parser took for the law. This is the only change to the law's words, and it was in all 444 versions.
- **A clause put back into an article** took the indent of the line before it, so it landed in the last clause's list: arts. 213(4), 360(5) and 366(21). Arts. 102(2) and 191(2) took the indent of the Explanation that had replaced them. Arts. 102, 191 and 366 were wrong from the first version, so `verify`, which looks at what a commit adds, hadn't flagged them.
- **Schedules:** "(2)" is now beside the "(1)" that runs on from a paragraph's heading, and a list that a table or a line of text interrupts carries on after it. "1963. (20 of 1963)" is no longer read as an entry, and paras. 12 and 20B and the Bodoland entry, joined to the one before by misprints, stand alone.
- **Two of the nine were the checker's:** a list that starts again under a new heading (the First Schedule's tables, Part III of the Sixth's) isn't a break, and `eval/verify.py` no longer says so. The UK count of 122 flags (T22) hasn't been taken again since.
- **Scores don't move:** every saved answer of every model, scored again, gets the same result. One item of IndiaAmend-200, the 101st Amendment's s. 16, still carries the old text of the Fifth and Sixth Schedules, before and after; it is left as it is, so scores stay comparable. The IBC's Schedules 8 and 11 also read better; `out/ibc` hasn't been built again.

## 2026-12-30 (evening): T26: Qwen3-32B, untrained, on IndiaAmend-200: 52%, behind both of our small models

**How:** `model/kaggle-32b.ipynb`, as set in M2.md's Gate section: Qwen3-32B's 4-bit AWQ build on two T4s, thinking off, the same prompt, operations and target IDs, answers up to 2,048 tokens, no retries, one run. The development set chose 5 examples in the prompt over none, 52 of 120 exact to 26. This completes the comparison.

| System | Exact, hard (94) | Exact, formulaic (100) | Exact, all (194) | Words | Valid | Unintended | GPU-s/item | $/item |
|---|---|---|---|---|---|---|---|---|
| Regex baseline | 0% (by construction) | 100% (by construction) | 52% | | | | none | about 0 |
| Qwen3-32B, 4-bit, 5 examples | 28% (26) | 74% | 52% (100) | 114 | 138 | 5 | 57 | about 0.0056 |
| Sanshodhan, 1.7B | 31% (29) | 87% | 60% (116) | 131 | 151 | 3 | 10, one at a time | about 0.0010 |
| **Sanshodhan-4B** | 41% (39) | 95% | 69% (134) | 144 | 160 | 4 | about 8 (estimate) | about 0.0008 (estimate) |
| Claude Haiku 5.5, 5 examples | 52% (49) | 84% | 69% (133) | 151 | 167 | 2 | | 0.0018 |
| Claude Opus 5.6, 5 examples | 77% (72) | 99% | 88% (171) | 175 | 182 | 0 | | 0.063 (0.032 in batch) |

- **The 4B beats it on both halves:** hard +16 -3 (sign test, p = 0.004), formulaic +22 -1 (p < 0.001), all +38 -4. On the development set 96 to 52 (+45 -1), though that set chose the 4B.
- **The 1.7B is ahead over all** (+26 -10, p = 0.01) and on the formulaic half (+17 -4, p = 0.007), and level on the hard half (+9 -6, p = 0.61).
- **Both Claude models beat it on the hard half:** Haiku +24 -1, Opus +46 -0.
- **What it shows:** on this task, training a 4B model did more than using an untrained one eight times its size. It says nothing about a trained 32B, one with thinking on or at full precision, or a 70B; none was run.
- **How it fails:** 56 answers don't apply, mostly because the quoted words aren't in the law or occur more than once. It also inserts whole clauses as words and targets the section where the heading is meant. In 14 answers only punctuation, spacing or capitals are wrong; the 4B has 10 such. The answers read normally, none was refused and one hit the token limit, so a serving fault is unlikely.
- **Cost:** 5,558 seconds on two T4s for the 194 items, four at a time, is 57 GPU-seconds an item: $0.0024 to $0.0111 at $0.15 to $0.70 a GPU-hour, $0.0056 at the $0.35 used for the 1.7B. Loading the model isn't counted.
- **The 4B's cost is an estimate.** Its three sets ran together: 1,433 items in 6,291 GPU-seconds, 4.4 an item. IndiaAmend-200's share, split by how long its requests took, is 8.3 an item. How many requests run at once differs for every system here, so read the costs as orders of magnitude.

## 2026-12-30 (night): `amend lint`, and 14 broken references in the laws themselves

**How:** `eval/lint.py`, run as `amend lint LAW` on 13 laws: the Constitution (as on 10 Sep 2026), the Insolvency Code as replayed to 2021, the RTI Act, POCSO, the Arbitration Act, and the consolidated texts of eight of T20's Acts. It checks a law's references to its own sections, sub-sections, clauses, Schedules, Chapters and Parts, and its numbering. References to other laws are left alone, and so is anything it can't tell apart from one.

**Broken references: 25 flags, each read by Claude against the law's text, not by a person.**

| What the flag shows | Flags |
|---|---|
| The law's own leftover: the provision named isn't there any more, or never was | 14 |
| Our copy's fault: the parser lost or merged the provision, took in a State amendment, or kept text no longer in force | 10 |
| False: the reference is to another Act | 1 |

The 14:

- **Constitution:** art. 323B(2) names art. 329A; art. 392, art. 391; art. 394, arts. 379, 380, 388 and 391. All are omitted or repealed.
- **Insolvency Code (2021):** s. 239(2)(i) names s. 79(14)(f), where the clauses stop at (e); s. 240(2) names s. 208(2)(f), where they stop at (e), and s. 220(7), where the sub-sections stop at (6).
- **Competition Act:** ss. 2 and 53N name s. 53A(1); s. 53A has had no sub-sections since the Finance Act, 2017.
- **Motor Vehicles Act:** s. 212 names s. 163A, omitted; s. 64 names s. 63(2), which isn't there.
- **Waqf Act:** s. 4 names its sub-section (3), and s. 106 names s. 14(7); neither is there.
- **Companies Act:** s. 343(2) names clause (b)(iii) of its sub-section (1), which now has only (i) to (iii).
- **IT Act:** s. 87(2)(w) names s. 52A, omitted.

- **Not E10 yet.** That asks for 90% precision on 200 flags checked by hand. Here 24 of 25 are right about the text they were given, but only 14 of 25 are the law's fault, and the rules were tuned on these same laws.
- **The Insolvency Code after the 2026 Act** has at least two more: s. 54P still names s. 74 and s. 77A still names s. 76, both of which that Act omits. Its other flags come from the 15 provisions the rules couldn't apply, so they are not counted.
- **Numbering:** 122 gaps, not read one by one; most look like provisions omitted by amendments, which our files leave out. Of 143 labels out of order, 135 are in one file, the Companies Act's s. 470, which took in the Act's Schedules when it was parsed.
- **Article 370 is out of date in `out/constitution-current`.** Its clause (1)(a) names art. 238, omitted. The declaration of 6 Aug 2019 under art. 370(3) replaced the whole article's text; the PDF still prints the old text in the body and gives the new one in a footnote and in Appendix III, and our parser took the body. **Fixed the same night, below.**
- **It finds our mistakes too:** the parse of the Arbitration Act has s. 31A inside s. 31, and the Companies Act's has lost s. 378ZI. Neither is fixed.
- **`verify` shares the label check,** which now reads (za) after (z) and (xxix) after (xxviii) as in order.
- **Not done:** references to the repealed IPC, CrPC and Evidence Act, which need the official correspondence tables, and a public report.

## 2026-12-30 (night): Article 370 as it has read since 6 August 2019

**How:** `constitution.declared()` reads the footnote in which C.O. 273 gives the article's new text. `engine/constitution.py` writes that text to the current files, and `engine/rebuild.py` adds a commit for it. `out/constitution-current` and `out/constitution-silver` were built again (the old ones are kept beside them as `.stale-2026-12-30b`).

- **Current text:** the one paragraph that begins "All provisions of this Constitution, as amended from time to time". The heading stays as printed, because the declaration ended the article's clauses and didn't mention its heading.
- **History:** a commit "C.O. 273", in force 6 Aug 2019, between C.O. 272 (5 Aug) and the Jammu and Kashmir Reorganisation Act, 2019. 444 commits, one more than before; no other commit's text differs.
- **Nothing else moved:** of the 532 current files only `article-370.md` differs, and the history replayed to its end is the current text, file for file (now a test).
- **Is any other article like it?** All 37 footnotes that record no change to the text were read: no other one replaces an article.
- **Left as printed:** art. 367(4), which C.O. 272 added for Jammu and Kashmir, is only stars in the body, with its words in Appendix II, so our art. 367 lacks it. C.O. 44's 1952 change to art. 370's Explanation is in a footnote only, so the history lacks it. The proviso to art. 370(3) reads "the recommendation of the clause (2) of Legislative Assembly of the State" for its one day in force, which is how the PDF prints it.
- **Lint:** the Constitution's broken references are the three articles listed above; art. 370's is gone.

## 2026-12-30 (night): `amend lint` finds citations of the repealed criminal laws

**How:** `eval/lint.py` flags each citation of the Indian Penal Code, the Code of Criminal Procedure, 1973 and the Indian Evidence Act, all repealed on 1 July 2024. `ingest/criminal_laws.py` reads the National Crime Records Bureau's (NCRB) correspondence tables, so that the flag can name the new section. Run on the same 13 laws.

- **95 citations flagged.** 40 name sections or Chapters, 75 in all and 49 different ones; every one of the 49 is in the table. The other 55 name only the law.
- **No false alarm seen:** Claude read the list of flags, not a person. The 1898 Code, the Code of Civil Procedure and other laws' sections are left alone.
- **An out-of-date citation isn't an error.** Section 8 of the General Clauses Act, 1897 reads a reference to a repealed law as one to the law that re-enacted it. The report has to say so.
- **The matches were checked against a second source,** the Bureau of Police Research and Development's (BPR&D) comparison PDFs. The two give 1,146 old sections in common (IPC 524, CrPC 457, Evidence Act 165), and share a new section for 1,145; the other is IPC s. 29A, a definition, which NCRB calls deleted. Three IPC sections NCRB leaves out (142, 232, 249) come from BPR&D. Another 122 are in NCRB's table alone, so unchecked.
- **The table isn't published.** NCRB's [copyright statement](https://www.ncrb.mha.gov.in/copyright-statement) allows downloading, but copying any part, or any other use, needs its permission; the BPR&D's PDFs are marked with their author's copyright. Everything stays in `sources/criminal-laws/`, which isn't committed. Without the table, `amend lint` says only which law replaced the old one.
- **Before the public report** (DELIVERABLES.md 6), which pairs old and new sections: NCRB's permission, or a table of our own made from the texts of the old and new laws.
- **Not caught:** "Chapters XXIX and XXX of the Code" gives the law but not the Chapters, and of a range only the two ends are matched.

## 2026-12-30 (night): T29: the published model, used as its card says

**How:** `model/kaggle-check.ipynb`, a private Kaggle notebook on two T4s, took its commands from the live card (Hugging Face commit 747c472) and downloaded the model with no login. It used 0.73 GPU-hours of the week's 30. IndiaAmend-200 was not run.

- **The card's instructions work as they are.** `vllm serve` started with the card's flags and no others, using 12.4 GB of each T4, and the card's example gave the card's answer.
- **It is the model that was scored.** All 120 development items and 224 UK held-out items (every fifth) came back with the same output, character for character, as before publication: 96/120 exact, 111/120 valid; UK 224/224.
- **`amend` installs from GitHub** as the README says, and gives the same rules-only report on Kaggle's Linux as on this PC.

**`amend apply --model` on the IBC (Amendment) Act, 2026, over the Code as it stood in 2021** (71 amending provisions; the model wasn't trained on this Act, but it is in the development set, so this is not a held-out score):

| | Rules only | With the model |
|---|---|---|
| Applied | 55 | 55 |
| Applied, marked to be checked | 1 | 12 |
| Not applied | 15 | 4 |
| Time | 20 s | 757 s |

- **The model wrote 11 provisions; 10 are right** (ss. 6, 18, 22, 26, 27, 29, 41, 59, 60, 72). Claude read each one's operations against the Act's text, not a person. The spaces the PDF's text puts inside words ("t he") are left in the new text.
- **One is wrong: s. 67, on s. 224(2).** The Act omits the word "and" after "any other source;" in clause (c); the model omitted "any other source;" and kept "and". In clause (d) it replaced "Fund" where the Act says "Fund.", which leaves "Fund; and.". The report marks the provision to be checked, as it does all the model's, but not what is wrong with it.
- **s. 60 goes after clause (c), not (ca),** because our 2021 text has no clause (ca).
- **Four are left to do by hand:** ss. 20 and 66, where the model's answer didn't fit the law, and ss. 39 and 70, where its answer was cut off before the end.
- **The 55 the rules applied** were not read again here.

## 2026-12-30 (night): our own table of where the repealed criminal laws' sections went

**How:** `ingest/section_table.py` reads the six laws' own texts (the new three from the Ministry of Home Affairs, the old three from WIPO Lex, amended up to Act 34 of 2019; URLs in `sources/criminal-laws/acts/SOURCES.txt`, hashes in `notes/sources.sha256`) and puts each old section where most of its wording is. The result, `eval/repealed.json`, is committed and ships with `amend`, so the linter now names the new section on any computer. This replaces the NCRB table, which stays on this PC as a check only.

- **What it holds:** every section and Chapter of the old laws: IPC 574 sections, CrPC 535, Evidence Act 185. An empty entry means no counterpart, which includes sections repealed long before 2024.
- **On wording alone** it gives NCRB's section for 1,222 of the 1,271 old sections both have (96%). The run length and the two cut-offs were chosen while looking at that comparison, so 96% isn't a blind score.
- **The rest were decided by reading both laws,** and are listed in the script's `READ`. NCRB's table showed where to look; the answers come from the texts. They are mostly definitions, the coin and stamp offences now merged into BNS ss. 178 to 181, and sections split in two. Claude read them, not a person.
- **It now differs from NCRB in 2 of 1,339 sections and Chapters:**
  - **CrPC s. 10:** NCRB says deleted. Its sub-sections (2) and (3), on sharing out work and urgent applications, are BNSS s. 8(7) and (8), without the Assistant Sessions Judges.
  - **IPC s. 29A** ("electronic record"): NCRB says deleted. We point to BNS s. 2(39), which gives words the IT Act defines that Act's meaning.
- **Judgements to know about:** sedition (IPC s. 124A) and attempted suicide (s. 309) are given no counterpart, as in NCRB's table. BNS ss. 152 and 226 are near them but are different offences.
- **Sub-sections are named only when one clearly holds the text,** so some entries say "section 70" where NCRB says "70(2)". The table can be less exact there, not wrong.
- **Not checked by a second source:** the entries NCRB lacks, nearly all long-repealed IPC sections and Chapter headings.
- **The linter on the same 13 laws:** the same 95 citations, each with the same new sections as before, apart from sub-sections named or left out (POCSO ss. 32 and 42).
- **The public report** (DELIVERABLES.md 6) no longer needs NCRB's permission for its section pairs.

## 2026-12-30 (night): the linter's flags checked, for the public report (E10)

**How:** every flag on the 13 laws was read against the source text (Claude, not a person). "Right" means what the flag says is true of the law itself, not only of our copy of it. The report on 9 of them is `posts/old-citations-in-9-acts.md`, published 31 Dec.

| Kind | Flags | Right |
|---|---|---|
| Citation of a repealed criminal law | 91 | 90 |
| Reference that leads nowhere | 18 | 15 |
| Missing number or label | 86 | 71 |
| Label out of order | 7 | 0 |
| **All** | **202** | **176 (87%)** |

- **E10 asks for 90%, so it isn't met.** Citations of the repealed laws, the main list, are at 99%. Nearly all the rest that is wrong is our parse losing or misplacing a provision, so those flags are about our copy.
- **Even 87% flatters it.** The rules were tuned on these laws, tonight included: checking the flags showed faults that were then fixed.
- **On three laws it had never seen** (the IPC, CrPC and Evidence Act, WIPO Lex's copies), 127 of 236 flags were right (54%): 125 of 137 citations of the repealed laws, but 1 of 80 broken references. These texts are hard ones, with words split by the PDF and long lists of the Penal Code's sections. After the fixes below it is 127 of 168 (76%), no longer an unseen score.
- **Fixed in the linter:** a list of sections broken by a split word ("secti on 153B") stays one list; illustrations and Schedules of printed forms aren't checked for numbering; an amending Act's name or long title isn't a citation; a missing Part isn't flagged when the parse has lost Part I.
- **Fixed in the parser,** 15 provisions it had lost: seven Schedules of the Companies Act ("252 SCHEDULE I") and its ss. 378ZI and 378ZO; Negotiable Instruments Act ss. 4, 13, 65, 66 and 133; Biological Diversity Act s. 18. The Constitution's parse and the other laws' come out as before, file by file.
- **Two folders were stale:** the Aadhaar and Arbitration Acts had been linted from parses older than the parser's fixes of early December. Fresh parses removed ten false flags.
- **Known and left:** page 8 of the Negotiable Instruments Act, where the footnotes don't pair, so s. 5's text sits under s. 6; Aadhaar s. 29(3); IT Act Second Schedule's two-column table; Arbitration s. 31A.

**The Insolvency and Bankruptcy Code (Amendment) Act, 2026 leaves references behind.** It omits ss. 74 and 76 (its ss. 49 and 50) without amending s. 54P(1)(f) and (g) or s. 77A's Explanation, which cite them. It also gives s. 220 a sub-section (7) on appeals, though s. 240(2)(zzzb) already cites s. 220(7) for restitution. Checked in the Act's text; not checked for which of its sections are in force.

## 2026-12-31: 11 central Acts as git repositories, on this PC only

**How:** `sh publish/build-acts.sh` rebuilds each Act backwards from its consolidation's footnotes (`engine/rebuild.py --act`) and commits it forwards (`publish/build_repo.py`). Each repository has one commit per section of each amending instrument, the trailers, a tag for each year and a README with the disclaimer. None is published: the texts' reuse isn't cleared.

| Act | Commits | Instruments | Files as enacted | Stand-ins for words not known | `amend verify`: to check |
|---|---|---|---|---|---|
| Aadhaar Act, 2016 | 35 | 2 | 72 | 9 | 0 |
| Arbitration and Conciliation Act, 1996 | 37 | 4 | 122 | 17 | 0 |
| Biological Diversity Act, 2002 | 44 | 3 | 77 | 39 | 0 |
| Companies Act, 2013 | 241 | 40 | 521 | 158 | 7 |
| Competition Act, 2002 | 87 | 5 | 72 | 60 | 0 |
| Insolvency and Bankruptcy Code, 2016 (to 2021) | 114 | 8 | 293 | 6 | 3 |
| Information Technology Act, 2000 | 48 | 9 | 99 | 37 | 1 |
| Motor Vehicles Act, 1988 | 139 | 8 | 205 | 74 | 0 |
| Negotiable Instruments Act, 1881 | 46 | 19 | 151 | 10 | 0 |
| POCSO Act, 2012 | 14 | 4 | 57 | 5 | 0 |
| Waqf Act, 1995 | 99 | 4 | 124 | 71 | 0 |

- **The last commit is the consolidation as parsed,** in every file, blank lines aside. That says the rebuild loses nothing at the end; it says nothing about the earlier versions.
- **Blame is the sound part, old text isn't always.** Where a footnote doesn't quote what it replaced, a bracketed stand-in says so. The Competition, Waqf and Motor Vehicles Acts have many, so their old versions aren't readable as law. They need the Act as first printed, as T20 did for the Motor Vehicles and IT Acts.
- **Checked against the Gazette, where a text of the Act as enacted was already parsed** (sections and Schedules, letter for letter, ignoring punctuation and spacing):

| | In the Gazette | The same | With a stand-in | Different |
|---|---|---|---|---|
| IBC, 2016 | 266 | 228 | 6 | 32 |
| Aadhaar Act, 2016 | 58 | 38 | 7 | 13 |
| Biological Diversity Act, 2002 | 65 | 23 | 27 | 15 |

- **Why files differ, from the worst of each:** changes the consolidation gives no footnote for (IBC ss. 24, 30 and 31), UIDAI's own comments and notifications printed among its sections, and the Gazette copy's own misprints. Not every one was read.
- **Three things now read,** which had left the IBC with 9 commits and 39 stand-ins, and the Aadhaar Act with 3 and 14:
  - footnotes in the regulators' forms: "sec. 3(a)", "w.r.e.f.", "for the words ‘repaid’", and "Clause (d) before substitution stood as under: ...", taken only when it is a single provision;
  - a notification's date in words ("dated 12th September, 2016");
  - a section heading that lost its dash (IBC ss. 7 and 127, which sat inside ss. 6 and 126).
- **Unchanged:** every other law's text parses as before. The Constitution's rebuilt history gains one commit and loses 3 of its 147 stand-ins; `out/constitution-silver` hasn't been rebuilt with it.
- **The "to check" commits** are labels out of sequence and unpaired quotes, mostly in the Companies Act's Schedules III, V and VII. Not read yet.
- **A build takes about four minutes** on Windows, nearly all of it `git commit`.

## 2027-01-01: three more Acts, the old criminal laws: 14 built, on this PC only

**How:** `publish/build-acts.sh`, from WIPO Lex's copies, already here for the linter's table. The Penal Code and the Evidence Act failed before, because they have no long title ("An Act to ...") and open with "Preamble.—WHEREAS".

| Act | Commits | Instruments | Lines with a stand-in for words not known |
|---|---|---|---|
| Indian Penal Code, 1860 | 115 | 61 | 57 |
| Code of Criminal Procedure, 1973 | 166 | 24 | 57 |
| Indian Evidence Act, 1872 | 45 | 23 | 9 |

- **Dates checked against known history, a few only:** dowry death (IPC s. 304B) in 1986, cruelty (s. 498A) in 1983, stalking (s. 354D) in 2013. None of the three was compared with its Act as first printed.
- **They end in 2019.** All three were repealed on 1 July 2024, which their histories don't show.
- **Sections with no file** were repealed before WIPO's copy was made, 18 in the Penal Code and one in the Evidence Act; their text isn't in the footnotes.
- **Two of the Penal Code's commits come later than they should** (Acts of 1955 and 1957, after one of 2000), because a later change is nested in theirs. Their `In-Force` trailers are right where the footnote gives a date. Git also shows every date before 1970 as 1 January 1970.
- **Markers the parser now reads:** before a word ("under 4Regulation VII"), after a space ("police-officer 3,"), on a year ("1860" + 1) and on a three-figure section number ("1145." is note 1 on s. 145). They are tried last, and never on a cited number ("section 2 of", "Act 1 of 1944"); a first version did take those, and the IBC's reconstruction test caught it.
- **Two Acts built before had lost text, now repaired:** the Negotiable Instruments Act's ss. 3 to 6 (s. 5 was missing and s. 6, "cheque", was garbled), and the Aadhaar Act's s. 2, whose footnotes sat in the text. Neither was published. IndiaAmend-200 and the scores on it use the files as frozen and were not rebuilt.
- **Every other law parses as before,** the Constitution included, except one serial number in a table in the Companies Act's Schedule II, wrong before and wrong in a different place now.
- **More sources found:** the Tripura High Court lists about 900 central Acts as PDFs, most of PLAN M3's candidates among them. None downloaded yet.

## 2027-01-01: 18 more Acts from the Tripura High Court's copies: 32 built, on this PC only

**How:** 21 PDFs (31 MB) from thc.nic.in, downloaded with approval; `publish/build-acts.sh` has each URL. Three are scans with no text and weren't built: the Medical Termination of Pregnancy, Forest (Conservation) and Senior Citizens Acts.

| Act | Commits | Instruments | Lines with a stand-in for words not known |
|---|---|---|---|
| Code of Civil Procedure, 1908 | 226 | 55 | 231 |
| Consumer Protection Act, 1986 | 49 | 7 | 28 |
| Indian Contract Act, 1872 | 16 | 14 | 6 |
| Drugs and Cosmetics Act, 1940 | 135 | 20 | 104 |
| Guardians and Wards Act, 1890 | 13 | 10 | 8 |
| Hindu Adoptions and Maintenance Act, 1956 | 8 | 6 | 5 |
| Hindu Minority and Guardianship Act, 1956 | 3 | 3 | 0 |
| Industrial Disputes Act, 1947 | 137 | 49 | 69 |
| Right to Fair Compensation and Transparency in Land Acquisition, Rehabilitation and Resettlement Act, 2013 | 2 | 2 | 1 |
| Prevention of Illicit Traffic in Narcotic Drugs and Psychotropic Substances Act, 1988 | 2 | 2 | 0 |
| Payment of Wages Act, 1936 | 58 | 17 | 29 |
| Prevention of Money-Laundering Act, 2002 | 66 | 12 | 37 |
| Representation of the People Act, 1950 | 93 | 47 | 75 |
| Representation of the People Act, 1951 | 199 | 40 | 125 |
| Right of Children to Free and Compulsory Education Act, 2009 | 11 | 5 | 3 |
| Indian Telegraph Act, 1885 | 28 | 16 | 11 |
| Unlawful Activities (Prevention) Act, 1967 | 43 | 5 | 14 |
| Water (Prevention and Control of Pollution) Act, 1974 | 46 | 3 | 33 |

- **They are consolidations of about 2019 to 2021,** so later amendments are missing. The Civil Procedure Code's last footnote is of 2002. The 1986 Consumer Protection Act has since been replaced, and the labour and telegraph Acts may have been; the histories don't say.
- **Little history in three:** the land acquisition, Hindu minority and narcotics detention Acts have one or two amendment footnotes each.
- **Checked:** the 18 dates of assent against the PDFs; every Act's last commit against its parsed text; `amend verify`; and a few dates known from elsewhere (RPA 1951 s. 8A: 1966, 1975, 2010; PMLA s. 45: 2018, 2019; UAPA s. 43D: 2008; the Industrial Disputes Act's Chapters VA: 1953, and VB: 1976). Not read section by section.
- **`amend verify` has 38 flags on the Civil Procedure Code,** nearly all in the First Schedule, where each Order's rules start again at 1.
- **Sections with no file** were mostly repealed, and the copy prints no text for them (the Contract Act's ss. 76 to 123 on the sale of goods, for one). Not each was confirmed.

**Faults the new Acts showed, fixed for all 32:**

- **State law had been taken for national law.** India Code's text prints a State's own amendments after a section. Six sections only some States have sat in the Penal Code (354E, 376F, 379A, 379B, 509A, 509B), one in the CrPC (439A) and one in the Arbitration Act (8B, Bihar's), plus State entries in Schedules. All are out.
- **The Adaptation of Laws Orders** (1937, 1948, 1950, 1956) and gazette notices cited as "S.O. 726" weren't read as instruments, so their changes were dropped: about 70 footnotes each in the Penal Code and the CPC.
- **A bracket never closed in print could cover most of an Act:** a 1982 amendment seemed to have inserted 49 files of the Industrial Disputes Act. A bracket now ends with the sections its note names, or with its clause.
- **Repealed sections** were sometimes glued to the end of the section before (IPC ss. 56 and 492, Companies Act ss. 194, 304 and 325).
- **Unchanged:** the Constitution and the RTI Act parse as before. One RTI footnote, a notification of 2008, is now understood; the published RTI repository was built without it and hasn't been rebuilt.
- **IndiaAmend-200 and its scores** use the files as frozen and weren't rebuilt.

## 2027-01-01 (evening): seven more PDFs, all scans: nothing built from them

**What came:** the Transfer of Property, Specific Relief, Limitation, Hindu Marriage, Hindu Succession, Foreign Exchange Management and Prevention of Corruption Acts from thc.nic.in (151 MB, with approval). None has a text layer.

- **They aren't the official print.** The pages looked at are photographs of an annotated edition, with case notes between the sections. The notes would be somebody's copyright, and would have to be cut out of the law by hand.
- **OCR isn't exact enough.** Tesseract (300 dpi) on three of them, one page of each read: "$." for "8.", "contro]", "(6)" for "(b)", "aay", "(vii)" for "(iii)". It scored 2.5% to 7% of words below 80% confidence. A wrong clause number or word here is a wrong law, so OCR was dropped.
- **Copies with text exist** for these seven and for the three earlier scans, on other official sites (about 3.6 MB in all, found by search, sizes checked, not downloaded): thc.nic.in's second Transfer of Property file; sclsc.gov.in for Specific Relief, Limitation, Hindu Marriage and Hindu Succession; fifp.gov.in for FEMA; the Bombay High Court's library (`bombayhighcourt.gov.in/bhc/libweb/legislation/actc/YEAR.NUMBER.pdf`) for Prevention of Corruption, Medical Termination of Pregnancy, Forest (Conservation) and Senior Citizens. Whether they carry usable footnotes isn't known until they are read.

## 2027-01-01 (night): nine more Acts from copies with text: 41 built, on this PC only

**How:** 13 PDFs (6.3 MB) from thc.nic.in, sclsc.gov.in, fifp.gov.in and the Bombay High Court, downloaded with approval; each used one's URL is in `publish/build-acts.sh`.

| Act | Commits | Instruments | Lines with a stand-in | Last amendment in the copy |
|---|---|---|---|---|
| Transfer of Property Act, 1882 | 86 | 22 | 43 | 2003 |
| Indian Succession Act, 1925 | 32 | 22 | 17 | 2002 |
| Special Marriage Act, 1954 | 32 | 11 | 20 | 2019 |
| Hindu Marriage Act, 1955 | 30 | 11 | 22 | 2019 |
| Specific Relief Act, 1963 | 15 | 3 | 4 | 2018 |
| Foreign Exchange Management Act, 1999 | 9 | 4 | 11 | 2019 |
| Limitation Act, 1963 | 7 | 7 | 2 | 1999 |
| Prevention of Corruption Act, 1988 | 3 | 3 | 1 | 2014 |
| Maintenance and Welfare of Parents and Senior Citizens Act, 2007 | 1 | 1 | 0 | none noted |

(Instruments count the Act itself.)

- **The Prevention of Corruption Act stops before its 2018 rewrite** (Act 16 of 2018), so its text is not today's law.
- **Four not built:** Hindu Succession (a scan of the 1956 Gazette with a bad text layer, and none of its amendments); CGST (the Gazette of April 2017, as enacted); Medical Termination of Pregnancy ("update 2013") and Forest (Conservation) ("updated as 1988"), whose copies print amended text without saying what changed. For Hindu Succession, aphc.gov.in and cra.tn.gov.in have other copies, not downloaded.
- **Transfer of Property needed the most mending:** loosely typed section numbers, and a note to s. 58 that says Act 20 of 1920 where the notes beside it, citing the same section 19, mean 1929.
- **Five sections had been run into the one before:** Companies s. 3A and Money-Laundering s. 72A (headings ending ".-If" and ".--", now read by the parser), Arbitration s. 31A and Companies s. 454A (the source misnumbers that page's notes, mended), and Succession s. 195 (its first digit taken for a footnote marker). All 41 Acts were then searched for more: none found. What the search still lists is explained: State sections, the Civil Procedure Code's Order rules, quoted amendments to other Acts, and numbers with a marker glued on. Companies s. 37ZA was not looked into.
- **The heading change was compared on all 41 texts:** only those two Acts parse differently.
- **Left over:** a few lines still show an unread marker or a repeal note: about nine in Companies, three in Arbitration, one in Succession.
- **Checked:** tests (111 passed, 1 skipped); `amend verify` (nothing flagged in the nine, except one in Succession); known dates (Hindu Marriage s. 13B 1976, Specific Relief s. 20A 2018, FEMA s. 37A 2015). Not read section by section.

## 2027-01-01 (night): what the Bombay High Court's library has

Its [list of central Acts](https://bombayhighcourt.gov.in/bhc/libweb/legislation/actc/listofcentralacts.htm) has 358 PDFs (334 MB), nearly all uploaded in October 2019, so anything later is missing. Only the list and the sizes were read. Some will be scans, or copies without amendment notes.

50 picked for being widely used and much amended (56 MB), not downloaded:

- Scheduled Castes and the Scheduled Tribes (Prevention of Atrocities) Act, 1989 (`1989.33.pdf`, 0.3 MB)
- Juvenile Justice (Care and Protection of Children) Act, 2015 (`2016.02.pdf`, 0.2 MB)
- Protection of Women from Domestic Violence Act, 2005 (`2005.43.pdf`, 0.3 MB)
- Protection of Women Against Sexual Harassment at Work Place Act, 2013 (`2013.14.pdf`, 0.3 MB)
- Dowry Prohibition Act, 1961 (`1961.28.pdf`, 0.7 MB)
- Prohibition of Child Marriage Act, 2006 (`2007.06.pdf`, 0.2 MB)
- Family Courts Act, 1984 (`1984.66.pdf`, 1.9 MB)
- Dissolution of Muslim Marriage Act, 1939 (`1939.08.pdf`, 1.7 MB)
- Pre-conception and Pre-natal Diagnostic Techniques (Prohibition of Sex Selection) Act, 1994 (`1994.57.pdf`, 0.4 MB)
- Transplantation of Human Organs and Tissues Act, 1994 (`1994.42.pdf`, 0.3 MB)
- Contempt of Courts Act, 1971 (`1971.70.pdf`, 3.0 MB)
- Legal Services Authorities Act, 1987 (`1987.39.pdf`, 1.0 MB)
- Protection of Human Rights Act, 1993 (`1994.10.pdf`, 0.4 MB)
- Commission of Inquiry Act, 1952 (`1952.60.pdf`, 3.0 MB)
- Commercial Courts, Commercial Division and Commercial Appellate Division of High Courts Act, 2015 (`2016.04.pdf`, 0.2 MB)
- Administrative Tribunals Act, 1985 (`1985.13.pdf`, 0.1 MB)
- Lokpal and Lokayuktas Act, 2013 (`2014.01.pdf`, 0.4 MB)
- National Investigation Agency Act, 2008 (`2008.34.pdf`, 0.3 MB)
- Foreign Contribution (Regulation) Act, 2010 (`2010.42.pdf`, 0.3 MB)
- Conservation of Foreign Exchange and Prevention of Smuggling Activities Act, 1974 (`1974.52.pdf`, 3.0 MB)
- Environment Protection Act, 1986 (`1986.29.pdf`, 8.1 MB)
- Air (Prevention And Control of Pollution) Act, 1981 (`1981.14.pdf`, 3.1 MB)
- National Green Tribunal Act, 2010 (`2010.19.pdf`, 0.2 MB)
- Scheduled Tribes and Other Traditional Forest Dwellers (Recognition of Forest Rights) Act, 2006 (`2007.02.pdf`, 0.2 MB)
- Disaster Management Act, 2005 (`2005.53.pdf`, 0.4 MB)
- Electricity Act, 2003 (`2003.36.pdf`, 0.8 MB)
- Real Estate (Regulation and Development) Act, 2016 (`2016.16.pdf`, 0.2 MB)
- National Food Security Act, 2013 (`2013.20.pdf`, 0.3 MB)
- Mahatma Gandhi National Rural Employment Guarantee Act, 2005 (`2005.42.pdf`, 0.3 MB)
- Food Safety and Standards Act, 2006 (`2006.34.pdf`, 0.3 MB)
- Securities and Exchange Board of India Act, 1992 (`1992.15.pdf`, 0.4 MB)
- Securitisation and Reconstruction of Financial Assets and Enforcement of Security Interest Act, 2002 (`2002.54.pdf`, 0.4 MB)
- Recovery of Debts Due to Banks and Financial Institutions Act, 1993 (`1993.51.pdf`, 0.3 MB)
- Benami Transactions (Prohibition) Act, 1988 (`1988.45.pdf`, 0.2 MB)
- Limited Liability Partnership Act, 2008 (`2009.06.pdf`, 0.4 MB)
- Micro, Small and Medium Enterprises Development Act, 2006 (`2006.27.pdf`, 0.3 MB)
- Trade Marks Act, 1999 (`1999.47.pdf`, 0.6 MB)
- Telecom Regulatory Authority of India Act, 1997 (`1997.24.pdf`, 0.2 MB)
- Essential Commodities Act, 1955 (`1955.10.pdf`, 7.4 MB)
- General Clauses Act, 1897 (`1897.10.pdf`, 0.5 MB)
- Factories Act, 1948 (`1948.63.pdf`, 1.6 MB)
- Employees' Provident Funds and Miscellaneous Provisions Act, 1952 (`1952.19.pdf`, 1.1 MB)
- Employees' State Insurance Act, 1948 (`1948.34.pdf`, 1.1 MB)
- Equal Remuneration Act, 1976 (`1976.25.pdf`, 2.3 MB)
- Mental Healthcare Act, 2017 (`2017.10.pdf`, 1.3 MB)
- Rights of Persons with Disabilities Act, 2016 (`2016.49.pdf`, 1.2 MB)
- Arms Act, 1959 (`1959.54.pdf`, 3.1 MB)
- Railways Act, 1989 (`1989.24.pdf`, 0.6 MB)
- Street Vendors (Protection of Livelihood and Regulation of Street Vending) Act, 2014 (`2014.07.pdf`, 0.3 MB)
- Prohibition of Employment As Manual Scavengers and Their Rehabilitation Act, 2013 (`2013.25.pdf`, 0.3 MB)

**The quote checker, tested on the live site the same night:** 11 pasted lines on a phone-size and a desktop screen, 22 of 22 right, no errors, and no request sent while checking. One flaw: a word swapped for another counts as two ("2 words differ" for "sixty" in place of "thirty").

## 2027-01-01 (late night): 15 more Acts from the Bombay High Court library, 56 in all

The 50 PDFs picked above were downloaded (56 MB, `sources/bhc/`, every size as listed). 15 could be built, locally:
Factories, Family Courts, Benami, Railways, SC/ST Atrocities, SEBI, Recovery of Debts, Human Rights, Human Organs,
Pre-natal Diagnostics, Trade Marks, SARFAESI, Electricity, Rural Employment Guarantee, Manual Scavengers.

The other 35:

- **18 show no amendment:** they print the Act as passed, so there is no history to rebuild (Domestic Violence, Disaster Management, MSME, Forest Rights, Child Marriage, NIA, LLP, Green Tribunal, FCRA, Sexual Harassment, Food Security, Lokpal, Street Vendors, Juvenile Justice, Commercial Courts, RERA, Disabilities, Mental Healthcare).
- **9 have no footnotes**, so they don't say what changed (General Clauses, Muslim Marriage, State Insurance, Provident Funds, Commissions of Inquiry, Arms, Contempt, COFEPOSA, Air).
- **3 are scans:** Essential Commodities and Environment have no text at all, Legal Services Authorities only garbled text.
- **3 are other Acts.** The library's link for Dowry, TRAI and Food Safety opens a Maharashtra Act of the same number and year.
- **2 mark their changes another way** (Equal Remuneration has no long title; Administrative Tribunals uses asterisks for every note). They could be added by hand.

The copies stop early: most at 2013 or before. Benami predates its 2016 rewrite, and SC/ST Atrocities its 2018 change.

**Fixed: changes dated too early.** `engine/rebuild.py` joined neighbouring changes by one amending Act into one entry, under the first one's date, so SEBI's penalties of 8 September 2014 had a commit dated 18 July 2013. The `In-Force` trailer was right. All 56 were rebuilt: no commit is now earlier than its own in-force date, and the text of no Act changed except the two mended that night. The published RTI and Constitution histories are written by hand and were never affected.

**Not fixed that night (fixed next, see below):** when one section of an amending Act came into force on several days, all its changes get the earliest, in the trailer too. Factories s. 7B and 41F say 1 December 1987 for 1 June 1988. 70 changes in 42 sections of 16 Acts. Splitting them by date needs each looked at, since some odd dates are the source's typing errors ("3013", "2976").

Small leftovers: three stray brackets in Factories, and an entry added to the Electricity Act's Schedule by a 2003 order, shown as if always there. None of the 15 has been read through.

## 2027-01-01 (last): one section's changes, each on its own date

The 70 changes above are fixed. `engine/rebuild.py` now makes a commit for each date a section took effect on, so Factories s. 7B and 41F say 1 June 1988. Of 4,517 dated notes in the 56 Acts, 4,512 sit at exactly their own date. The other five are right as they are: one date can't exist ("21-21-2020"), and four in SARFAESI (21 June 2002) come before that Act's own assent, so they sit at the assent.

Taking the earliest date had also been hiding typing errors in the sources. Corrected in `publish/build-acts.sh`, where the source itself shows the slip:

- Impossible years: Companies 5017, Money-Laundering 3013, Hindu Marriage 2976.
- Dates before the amending Act existed: Criminal Procedure s. 327 (1978 for 1983), PITNDPS s. 10 (1990 for 1996, in a note replacing "1996"), Representation of the People 1951 (1975 for 1996; 15-9-1979 for 15-3-1989).
- Against the rest of the same section's notes: Representation of the People 1951 s. 11A (5-9-1979 for 6-8-1975), Industrial Disputes s. 2 (11-10-1996 for 1995). These two are the least certain.
- An Act's year: "Act 21 of 1966" in force in 1996 is Act 21 of 1996.
- Notes run together: IBC s. 30(4) (which also had stray markers in its text), two in Drugs and Cosmetics, one in Succession.

Left as printed, but doubtful, and worth checking against the Gazette: Representation of the People 1951, Act 37 of 1957, s. 13 (8-9-1957, elsewhere 18-9-1957); Criminal Procedure, Act 22 of 2018, s. 11 (21-4-2019, the rest 2018); Competition, Act 9 of 2023, s. 12 (18-7-2023, the rest 18-5-2023) and s. 19 (19-9-2024, the rest 10-9-2024); Civil Procedure, Act 104 of 1976, ss. 13 and 32 (1-7-1977 and 1-7-2002, the rest 1-2-1977); Act 1 of 2013 in SARFAESI s. 8 and Recovery of Debts s. 15 (15-5-2013, the rest 15-1-2013); Electricity, Act 57 of 2003, s. 6 (27-4-2004, the rest 27-1-2004).

## 2027-01-02: Every law in the reader

**How:** `uv run publish/silver.py silver out/constitution-silver.yaml out/acts/*.yaml`, with the Constitution's history rebuilt first under the date fix. The reader was then run on all 58 laws: the Constitution, the RTI Act and the 56 rebuilt Acts.

- **Size:** 23 MB of JSON, about 4 MB zipped. The home page no longer loads any of it until a quote is checked.
- **Against the hand-made history:** the rebuilt article 15 is the same in all four versions. The Preamble is the same but for "Unity", a capital its footnote prints wrongly.
- **Pages:** 568 views at phone width (every contents page, and up to three provisions of each law: opened, at their first version, and compared with today). No errors, no sideways scrolling. Every one of the 7,668 provisions was also run through the code that dates each line, without a fault. Nobody has read the laws through.
- **Quote checker:** the first check took 4.7 s on this PC with 58 laws and now takes 1.2 to 1.6 s; later ones 0.1 to 0.9 s. Not timed on a real phone. Against the slower version on 116 quotes drawn from the laws, 113 answers were the same, and the other three were better (an exact match where the old one had missed it).
- **Found on the way:** the Civil Procedure Code's Order XIIIA, added in 2015 for commercial disputes, has no footnote in this copy, so it looks original. The page warns of it. The same can be true of any text whose change the copy doesn't mark.

**Repealed Acts, and where the dates come from:** the Penal Code, Criminal Procedure Code and Evidence Act (1 July 2024, when the three new codes began); the Factories, Industrial Disputes and Payment of Wages Acts (21 November 2025: SCC Online's list of what the labour codes repealed, read in summary); the rural employment Act (1 July 2026: a news report of the notification of 11 May 2026); the Consumer Protection Act, 1986 (20 July 2020: reported commencement of the 2019 Act; its repeal section wasn't checked separately). None was checked in the Gazette. Whether the Telegraph Act has been repealed couldn't be established, and its page says so.

**Known to be out of date:** the Benami Act (before its 2016 rewrite), Prevention of Corruption (before 2018) and SC/ST Atrocities (before 2018). These three were tested here but not published. Other copies also stop years ago; each page gives its newest dated change. A few of those dates are on the doubtful list above (Competition, SARFAESI, Recovery of Debts, Criminal Procedure).

## 2027-01-02: Files for a test on state Acts (list only, nothing downloaded)

`notes/state-test-files.csv`: 214 files, 222.7 MB, sizes from the servers' headers.

- **Karnataka** (dpal.karnataka.gov.in): 10 Acts, each with a full copy after nearly every amendment since 2021. 72 steps, 61 amending Acts, 79 full copies. The longest run is the Land Revenue Act, 12 amendments from 2022 to 2026. The links read like amending Acts ("23 of 2026") but the files' sizes, and a search engine's text of three of them, show whole Acts.
- **Maharashtra** (lj.maharashtra.gov.in): 6 Acts with one dated full copy each, 41 amending Acts up to those dates, 19 older copies whose dates have to be read inside.
- **Central** (PRS): 8 amending Acts that our rebuilt Acts credit with 165 changes, on laws the model neither trained nor was tested on.
- **Left out:** Kerala, Tamil Nadu and Delhi. PRS has their amending Acts, but no dated before and after copies were found. Karnataka's GST Act, because it copies the central one.
- **Not known until the files are opened:** how many state changes there are, and which files are scans.
- Both states' sites ask for permission before their text is republished. The test would keep it private.

## 2027-01-02: The state files, downloaded and checked

All 214 came down at the listed size (`sources/states/`, not committed; hashes in `notes/sources.sha256`).

- **Scans:** 3 of 214 in full: Maharashtra's undated Stamp Act copy (not needed), and the central Criminal Law (Amendment) Act, 2013 (16 pages) and the 2011 human organs file (9 pages), which need OCR. No amending Act from either state is a scan.
- **Karnataka's copies line up.** Of 69 steps from one full copy to the next, 63 gain notes of the form "Substituted by Act N of Y" for that step's Act, 381 in all. In the other 6 the note is there but misprinted ("ct 25 of 2023", "by the Act 37 of 2024"), or, for the Stamp Act's 12 of 2022, already in the copy before, so 11 and 12 of 2022 are one step.
- **Each Karnataka copy prints its amending Acts at the back.** That appendix has to be cut off before a copy is used: left in, it would put past amendments in the model's input, and it fooled a first count that took any mention of the Act as proof.
- **Maharashtra's older copies are dated after all** ("modified up to" 2010, 2012, 2013, 2015, 2016 or 2018). Of the 41 amending Acts, 26 are cited in their law's newest copy; 10 aren't (some are later than it, the rest not looked into), and for 5 the Act's number wasn't read. Several older copies are duplicates of each other.
- **Instructions ("shall be substituted", "inserted", "omitted" and so on), counted roughly:** Karnataka 536, Maharashtra 278, central 227 without the two scans. Some are to other laws, so this is a ceiling; Karnataka's 381 notes are the better figure for what can be checked.
- **The splitter reads none of them yet.** `engine/reconstruct.py provisions()` finds no amending section in any of the 110 Acts: the states and PRS lay their headings out differently from the Gazette copies it was written for. That's the next piece of work.
