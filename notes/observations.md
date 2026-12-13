# Observations

Things noticed along the way: bugs, contradictions, surprises, dead ends. Append as you go. Do not tidy.

---

## 2026-11-21: Sourcing the Preamble and Article 15 (T2)

- **India Code was down** (HTTP 504 on search and on act pages) all afternoon. Used the Legislative Department's consolidated PDF instead: "The Constitution of India [As on 10th September, 2026]", English version. Its footnotes match India Code's style ("Ins. by … (w.e.f. 20-1-2006)"). Re-check `tests/official/constitution/` against India Code itself once it's back.
- **The consolidated text misquotes the replaced words.** Preamble footnote 2 says the 42nd Amendment substituted for "Unity of the Nation", capital U. Section 2(b) of the Act itself says "unity of the Nation". The 1950 text here follows the Act. Expect more of this: the footnotes' quoted "old text" is weak evidence and needs checking against the amending act. Matters for the T15 footnote parser and for reconstructing enacted texts in M1.
- **The Legislative Department's list of amending acts shows wrong dates.** The 42nd Amendment is listed at 28/08/1976 (assent was 18 Dec 1976), the First at 18/07/1951 (assent 18 June 1951), and many acts at 30/10/2025, which looks like an upload date. Take enactment dates from the act's own text.
- **The 1950 text is reconstructed, not read.** It is the consolidated text with the four amendments reversed, using the amending acts' wording. All four amendments here only insert or substitute, so the reversal is mechanical, but compare with a 1950 printing when one turns up.
- **Scans.** The 103rd Amendment PDF is a pure image scan (no text layer); read from the page images. The 93rd's text layer is poor OCR. The First and 42nd are retyped and clean. Born-digital isn't guaranteed even for recent acts, which PLAN's risk table assumes.
- **Typesetting slips in the Gazette.** The 103rd Amendment runs words together ("institutionsincluding", "existingreservations", "eachcategory"). The commit message uses the spaced form, as the consolidated text does. A model trained on Gazette text will see these.
- **Commencement notification.** The 103rd came into force by S.O. 292(E) of 14 Jan 2019, two days after assent. There's no trailer for the notification yet; it's a comment in the history file.

## 2026-11-21: Build (T3, T4)

- `git blame` on the built `article-015.md` lines up with the four footnotes with no tuning: one line per provision is enough.
- Checked that the tests bite: naming the wrong act in a footnote fails the blame test, a one-word typo in the final text fails the official-text test, and putting clause (4) in the 1950 text stops the build with "The Constitution (First Amendment) Act, 1951, s. 2: changes nothing".

## 2026-11-21: Reader v0 (T5, T6)

- **A two-timeline case already in M0's data:** the 103rd Amendment was enacted on 12 Jan 2019 and came into force on 14 Jan. On 13 Jan 2019 the reader shows Article 15 with clauses (1) to (5) as in force, and with (6) as published. Good for the write-up: the gap needn't be years to matter.
- The Preamble diff from 1950 to today shows exactly the demo-video shot: "SOCIALIST SECULAR" and "and integrity" in green.
- Checked in the browser: all three views, the slider, date box and timeline switch, tapping a blame block, an unknown provision, phone width (375 px, no sideways scroll), and light and dark modes. Not checked: the "copy a link" button, which needs clipboard permission.
- `node --test reader/` fails on Node 22: it wants files or globs, not a folder. Use `node --test reader/app.test.mjs`.

## 2026-11-21: The RTI Act (T7)

- **India Code was still down** (504) in the evening. The current text comes from DoPT, the department that administers the Act: "The Right to Information Act, 2005 [As on the 18th November, 2025]", born-digital, with a list of amending acts and footnotes. The enacted text is DoPT's copy of the Gazette of 21 June 2005, a scan with an OCR layer.
- **What changed since 2005:** three amending acts (RTI (Amendment) Act, 2019 on ss. 13, 16 and 27; J&K Reorganisation Act, 2019 on s. 1(2); DPDP Act, 2023 on s. 8(1)(j)) and six notifications under s. 24(2) on the Second Schedule (2005, two in 2008, 2011, 2016, 2021). 13 commits in all.
- **The 2005 text checks out against the Gazette.** Rebuilt by undoing every change, then compared word by word with the Gazette OCR: 98.3% similar, and every difference read by hand. They're OCR errors ("infaimed", "Inteffigence"), marginal notes and chapter headings in different places, and two typos in DoPT's copy that the Gazette doesn't have: "expendient" for "expedient" in the preamble, and "suomotu" for "suo motu" in s. 4(2). The repository follows the Gazette there.
- **The 2005 Gazette has a typo of its own:** the Second Schedule lists "8. Special Prontier Force." (checked on the page image, not OCR). G.S.R. 319(E) of 2021 replaced the entry, which is why DoPT's footnote brackets only "[Frontier]". A 16-year-old typo in an Act, fixed by notification.
- **DoPT reads s. 44(3) of the DPDP Act as removing the proviso to s. 8(1)(j)** ("information which cannot be denied to the Parliament … shall not be denied to any person"): its consolidated text has no proviso after the new clause (j). Whether the proviso survives is contested (it's part of the challenge in Venkatesh Nayak v Union of India, per a petition synopsis). The repository follows DoPT, and this is worth a line in the write-up: consolidation is itself an interpretation.
- **Notification dates vs. effect.** G.S.R. 347 is dated 28 Sep 2005, but the CAG-hosted copy is stamped as published in the Gazette of 8 Oct 2005, and s. 24(2) gives effect on publication. So: enacted 28 Sep, in force 8 Oct, another two-timeline case. G.S.R. 235(E) is dated 27 Mar 2008 and published 28 Mar 2008. The four later (E) notifications are taken as published on their dates; their copies weren't fetched.
- **The file CIC calls "Notification-DOPT-IISch-Amdt.pdf" is G.S.R. 235(E) of 2008,** not the latest amendment, as the name suggests. NCTE hosts the 2005 and 2008 notifications, but its TLS certificate chain doesn't verify, so nothing was fetched from it.
- **Commencement, read literally.** s. 1(3) brings ss. 4(1), 5(1), 5(2), 12, 13, 15, 16, 24, 27 and 28 into force at once and "the remaining provisions" on the 120th day (12 Oct 2005). Read literally, s. 1 itself is a remaining provision; the repository follows the text. ss. 4 and 5 take 12 Oct as whole files (decision 7). The Schedules commence with the sections that use them (13, 16, 24), or G.S.R. 347 would amend a Schedule not yet in force.
- **Assent dates for the three amending acts come from secondary sources** (1 Aug 2019, 9 Aug 2019, 11 Aug 2023); their in-force dates come from DoPT's footnotes. Fetch the Acts themselves to confirm, and to fill in their amending text, which the commits leave out for now.
- **Chapter titles aren't stored anywhere yet** (the folder says "chapter-iii", the title "THE CENTRAL INFORMATION COMMISSION" is dropped), so the official-text check doesn't cover them.
- **The splitter that turned DoPT's text into section files** is a one-off script (not in the repository). Its hard cases are an early look at M1's parser: "(i)" as a clause after (h) versus a roman sub-clause (decided by whether "(ii)" follows), lists nested inside clauses (s. 2(h)), four-letter labels like "(viii)", and wrapped lines that start with "(3) of section 12".

## 2026-11-21: Publishing (T8)

- Live: the reader at https://kurianjose7586.github.io/git-blame-the-constitution/, and the law repositories india-law/constitution (5 commits, 77 year tags) and india-law/rti-act (13 commits, 21 tags).
- **The builds are deterministic across platforms.** The Pages workflow builds on Linux and prints each law's HEAD, and it matched the Windows build that was pushed: constitution 458b82c, rti-act 6cac3cd. So the force-push-free update path in decision 5 holds.
- GitHub's own blame view of `part-iii/article-015.md` shows the amending act beside each clause, because the commit author is the act (decision 6). No reader needed for the basic demo.

## 2026-11-21 (evening): India Code, re-check and loose ends

- **India Code wasn't down; it moved.** www.indiacode.nic.in now only shows a migration notice; the site is https://indiacode.gov.in, a DSpace 7 repository with a public JSON API (`/server/api/discover/search/objects`, filtered by `act_id` and collection: SECTION, SCHEDULE, PREAMBLE, RULE…). Each section carries its text with footnote markers (`section_page_note`) and its footnotes (`section_footnote`) as HTML. T11 (ingest) could use it instead of scraping pages, but only with written permission: India Code's terms ban automated access (see decisions, 21 Nov, T10). Its search ranks the principal act below related acts (the central CPC is on page 3 of its own name), and it served one 502 during a 140-request run.
- **The official consolidations disagree with each other, and with the law.** Re-checking the RTI Act against India Code, word by word:
  - India Code's s. 8 still has the 2005 clause (j) and no footnote for the DPDP Act, two years after enactment and a year after commencement. DoPT's copy has the change.
  - India Code's s. 13 heading says "Terms of office" (the Gazette and DoPT: "Term"), and it keeps the old "Provided also that…" proviso after the new s. 13(5), which the 2019 Act replaced in full.
  - DoPT adds "(24 of 2019)" twice to the new s. 13(5) and writes "there under" in s. 16(5). The 2019 Act has neither. The repository now follows the Act on both.
  - Everything else is formatting: India Code writes "--" for "—", uses straight quotes and puts spaces before commas.
- **Neither official consolidation has the latest Second Schedule.** G.S.R. 864(E) of 23 Nov 2023 added CERT-In as entry 27 (widely reported; a CIC decision relies on it). DoPT's copy "as on 18 Nov 2025" and India Code both stop at entry 26. Not in the repository yet: it needs the notification's exact wording, from the e-Gazette.
- **Assent dates now come from the Acts themselves,** via India Code: 1 Aug 2019 (Act 24 of 2019), 9 Aug 2019 (Act 34 of 2019), 11 Aug 2023 (Act 22 of 2023). The commits now carry each Act's amending text. India Code marks the 2019 Act "Rep., Act 37 of 2023": the routine repeal of spent amending acts, which leaves its amendments in force.
- **India Code doesn't hold the Second Schedule notifications** as documents (none filed under the RTI Act), and NACIN's 2023 "compendium" of RTI amendments turned out to be office memoranda, not the notifications.
- **The IBC (Amendment) Act, 2017 is Act 8 of 2018** (assent 18 Jan 2018), and India Code titles it "2018". Year in the short title and year of the Act number can differ, so match amending acts by number and year, not by title.

## 2026-11-21 (night): The Second Schedule notifications, read on the e-Gazette

- **All six earlier notifications are confirmed, and there are no others.** G.S.R. 864(E) of 23 Nov 2023 (Gazette Extraordinary No. 681) ends with an official list of every earlier amendment to the Second Schedule: G.S.R. 347 (2005), 235(E) (2008), 726(E) (2008), 442(E) (2011), 673(E) (2016) and 319(E) (2021). That's exactly the six in the repository, so the "2014 notification" one web source mentioned doesn't exist.
- **The e-Gazette search had no CAPTCHA** (Search by Ministry, month and year). Each notification was read in the browser's PDF viewer; the files themselves weren't saved, except 864(E), which you downloaded. Its date fields: "Issue Date" is the Gazette's date, "Publish Date" is when it was uploaded (G.S.R. 442(E) of June 2011 was uploaded in September 2012).
- **Every in-force date holds:** each notification's Gazette issue date matches the date used (8 Oct 2008, 9 Jun 2011, 8 Jul 2016, 4 May 2021). G.S.R. 235(E) is dated 27 Mar and published 28 Mar 2008, and the later notifications' notes cite it as "dated the 28th March": the date of publication, not of signature.
- **Entry 8 contains words no notification enacted.** The 2005 Act printed "8. Special Prontier Force." G.S.R. 319(E) of 2021 says only "in serial number 8 for the word “Prontier”, the word “Frontier” shall be substituted". Yet DoPT's copy and India Code both read "8. Special Frontier Force of the Cabinet Secretariat." The repository follows the instruments: "8. Special Frontier Force." (A corrigendum could explain it; none is listed.)
- **Entry 27 (CERT-In) is now in the repository,** from the notification itself, in force 23 Nov 2023. Both official consolidations still lack it two years on.
- **Punctuation-only differences are noted, not applied.** G.S.R. 726(E) and 673(E) close the quote before the full stop ("26. Strategic Forces Command".), where the consolidations print a full stop on the entry. The repository keeps the consolidated form; it follows the primary text where the words differ.

## 2026-11-21: First engine run (T14, T16, T17)

- **The engine turns an interpretive dispute into a one-line diff.** Applied literally, s. 44(3) of the DPDP Act replaces clause (j) of RTI s. 8(1) and leaves the proviso that followed it; DoPT's consolidated text drops the proviso. A reader could show both readings, labelled, instead of silently picking one. Worth a paragraph in the paper.
- **Indian drafting in M0 needed only seven patterns:** for/after/omit the words, for/after/omit a provision (sub-section, clause, serial number, S.No.), and "the following … shall be added". Notifications number entries "(15)" where the Schedule prints "15.", so the executor converts when the target is a Schedule.
- **Keeping blocks as the amending text's own lines worked:** every block's depth came out right from labels alone, including (6)(a), (6)(b) and the Explanation in Article 15, and the provisos of RTI s. 13(5).

## 2026-11-21 (late): Re-sourcing from the e-Gazette

- The three Acts whose amending text the RTI commits quote are all on the e-Gazette, under the Ministry of Law and Justice (Legislative Department), Part II Section 1: the RTI (Amendment) Act, 2019 (1 Aug 2019, e-Gazette 209696), the J&K Reorganisation Act, 2019 (9 Aug 2019, 210407) and the DPDP Act, 2023 (issued 11 Aug, published 12 Aug 2023, CG-DL-E-12082023-248045). Those listings independently confirm the assent dates; the commits now cite the e-Gazette, not India Code.
- **Not done:** reading the three on the e-Gazette's own viewer. "Search by Bill / Assent / Act" and the ministry search both returned server errors from `ViewPDF.aspx` this time, though the same route worked for the notifications earlier. The quoted wording is the Gazette print as reproduced on India Code; a hand check against the e-Gazette copies is still owed (gate check 13–16 covers the result, not the source).
- India Code also publishes "IndiaCode Legislative APIs" through API Setu (15 GET endpoints: bitstream, browse, collections, communities, search), the same DSpace API the earlier scripts called directly, but with registration and keys. That's the sanctioned route for T11.

## 2026-11-21 (night): Parsing the whole Constitution PDF (T12, T13, T15)

- **pypdf's text comes in drawing order, not reading order.** On 23 of the 252 body pages some lines are drawn out of place: page 252 draws "India." (the end of art. 393) above the Part heading, and several pages draw a footnote first. Each chunk's height is in the PDF, so `ingest/pdf.py` sorts lines top to bottom. pypdf's layout mode is worse: it merges lines ("the charge shall61. Procedure for impeachment").
- **Footnote markers come in seven shapes:** "1[" before bracketed text; "1* * *" for an omission; "1(2)* * * *" for an omitted clause; a superscript glued to a word ("such date4 as", art. 166); one glued to an omitted article's number ("731D. [Saving of laws ...]" is note 7 on art. 31D); runs of the private-use glyph U+F02A ("*" to "****" on one page) for unnumbered notes; and a plain asterisk ("of *Puducherry", "3*[239A.").
- **Numbering slips in the footnotes:** "1 Subs." and "2 Subs." without the full stop, "1.Ins." without a space, and a letter-spaced note: "Art 338A i n s . by the Constitution ( Eighty-ninth Amendment) A c t , 2003". One note number serves two markers in art. 214 ("2(2)* * * *", "2(3)* * * *").
- **Art. 330A's heading ends ".-" with a hyphen,** where every other article has ".—".
- **Nine brackets are never closed.** Art. 81(3)'s proviso ends "census.]]", closing two of the three brackets opened in it.
- **One bracket can span articles:** "Arts. 350A and 350B ins.", "Art. 371D and Art. 371E ins.", and arts. 230 and 231 under one substitution note.
- **A side note beside a footnote:** on printed page 192, "(date yet to be notified)" sits to the right of footnote 1, which also says "w.e.f. 16-4-2026". Both can't be right.
- **18 changes the text describes but which aren't in force,** some for decades: the 44th Amendment's rewrite of art. 22(4)–(7) "shall stand substituted" but was never notified (1978); some 42nd Amendment items are "date to be notified"; the 88th Amendment's s. 2 is "date not notifed" [sic].
- **The PDF is current to 2026:** Kerala is "Keralam" (Kerala (Alteration of Name) Act, 2026), and a note on art. 124 says the Supreme Court now has "thirty-seven" other Judges (Supreme Court (Number of Judges) Amendment Act, 2026). Neither is a constitutional amendment.
- **The parser rebuilt M0's hand-made Preamble and Article 15 byte for byte,** blame included: the first check of M0's files that a person didn't do.

## 2026-11-22: The Schedules, the silver history, and the RTI Act through the parser

- **Word checks miss structure.** "(2)(a) There shall be" in art. 239AA has no space between its labels, so clauses (2) to (8) ran together into one line, and E1 still passed, since no words were lost. Found while rebuilding history, when a footnote's bracket landed in the wrong line. A check that every clause label sits at the start of its own line would have caught it.
- **One note number, two brackets.** "7[Puducherry]" can appear twice on a page with one footnote 7. Undoing it as one span (first bracket to last) wiped out the lines between.
- **Brackets the source opens and never closes get "closed" by a stray "]" far away.** In the Fourth Schedule's seat table one note ended up covering 838 lines, into the Ninth Schedule. No bracket crosses a Part or a Schedule, so one still open there is now treated as never closed.
- **Retrospective dates break date order.** The 70th Amendment changed art. 239AA with effect from 21 Dec 1991, before the 69th Amendment that inserted the article came into force (1 Feb 1992).
- **Compound footnotes carry the Emergency's history:** 35 notes like "Ins. by the Constitution (Thirty-eighth Amendment) Act, 1975 … and omitted by the Constitution (Forty-fourth Amendment) Act, 1978" record a change and its reversal in one line. Read as one change, the history loses both.
- **Typesetting in the Fourth Schedule's table:** "14[1[2[** * * *… *]" opens three brackets and closes one; renumbered rows read "4[3.] Assam"; and the Sixth Schedule has "18.* * * * *" with no space and a note glued to a paragraph number ("21. Autonomous districts" is note 2 on paragraph 1, as "731D." was on art. 31D).
- **The same footnote parser read DoPT's RTI notes** with one exception, "Omitted by G.S.R. 235(E)", which names a notification, not an Act.
- **M0's own RTI files have two formatting slips,** found by the parser, not by a person: s. 17(1) and s. 20(1) aren't list items. Fixed on 22 Nov by rebuilding india-law/rti-act (see decisions).

## 2026-11-22 (evening): The Gazette's layout (the IBC)

- **The Gazette prints headings and Act numbers in the margin,** left or right of the body (x about 58 or 489 points; the body runs from 117 to about 470). A heading's first line sits level with its section's first line, to within about 3 points, and wraps every 9.6 points. Plain text extraction puts them on lines of their own, between body lines.
- **Act numbers queue up.** Where one line names several Acts ("the Indian Contract Act, 1872, the Indian Partnership Act, 1932, the Securities Contracts (Regulation) Act, 1956 ..."), their numbers stack in the margin one per line below it, so a number can be four lines below its Act. Matching by year first, then the nearest name above, places them; the year can differ ("6 of 2009" is the Limited Liability Partnership Act, 2008).
- **A citation in the other margin can sit between the lines of a heading** (p. 34), and a citation can wrap ("XXXVIII of" / "1949."). Each margin has to be read on its own.
- **Signatures look like law.** "Secretary to the Government of India" ends the Act, but also appears inside it, in s. 189's selection committee. Only a line that is nothing else is the signature.
- **The text layer has typesetting in it:** "sub-section ( 5)" 264 times; 10 words with no space between them ("thecosts"); dashes that map to U+FFFD on later pages; "41.Determination" with no space after the number; and a margin note "9 to 1932." for "9 of 1932".
- **Three layouts in one Act's history:** the Gazette (2016 to 2021), the Bill as passed with line numbers and a "BILL" watermark (the 2026 Act), and a scan (the 2019 Act). IBBI's consolidated copies are a fourth: headings on a line of their own, and footnotes like "1 Subs. by Act No. 26 of 2018, sec. 2 for the word ‘repaid’ (w.e.f. 6-6-2018)", often quoting the old text ("Clause (e), before substitution, stood as under: ...").
- **IBBI's consolidations have slips too:** "(XXXVIII of 1939)" for the Chartered Accountants Act, 1949.

## 2026-11-22 (night): Replaying the IBC

- **Amending text is drafted for a reader who knows the law.** "After the words 'resolution professional'" in s. 22(3)(a) means the plain term, not the one inside "interim resolution professional"; "the Explanation" of s. 18 is printed after its last clause, so contract 2 nests it there. Both are easy for a person and for a model with context, and both are where a regex has to stop.
- **IBBI's consolidations rewrite as well as consolidate:** they correct the Gazette's typos ("secton"), but also change its words ("an" to "any", "clauses (a) and (c)" to "clause (a) and clause (c)", an added "shall"), drop Act numbers, and introduce their own ("shall be form part", "1939" for 1949). Word-for-word agreement with a consolidation is a ceiling below 100% for any correct replay.
- **The scanned 2019 Act** OCRs well enough to read but not to replay: "(J)" for "(1)", "(6)" for "(b)", "(@" for "(i)", "namiely", and margin notes that land on the wrong line. Its quoted text would need checking against a digital copy, which doesn't exist for this Act.
- **A Chapter inserted by amendment says where it goes only through its sections' numbers:** "After Chapter III of the principal Act" is ambiguous in the IBC (Parts II and III both have a Chapter III); "54A" puts it after s. 54, in Part II.
- **Blocks quoted in single quotes hold terms in double quotes** ('(2A) "base resolution plan" means'); a block can only be closed by the kind of quote that opened it.

## 2026-11-23 (night): The 2026 Act's Bill layout, and drafting that skips levels

- **A Bill as passed draws a label and its text at the same x.** "1" and ". (1)" start at the same point, so sorting a line's pieces by x and then by text put ". (" first. Pieces at the same x keep the order they're drawn in.
- **The Bill's text layer breaks words with spaces** ("insolven cy", "satisfi ed", "inf ormation") and writes "––" for "—" and "re- numbered". A broken word is joined back when its first part is no word anywhere else in the Act and the whole word occurs at least three times; "t he" and "pro ceeding" stay broken.
- **Drafting skips levels the tree has.** "Clause (c)" of s. 224 is in sub-section (2), and the amendment doesn't say so; it is found because it is the only clause (c) in the section. In s. 208, which has two, it isn't.
- **"Explanation I" is numbered by amendment:** "the Explanation occurring after clause (j) shall be numbered as Explanation I, and in Explanation I as so numbered, for the proviso ...". The proviso in it, and the proviso's own list (A) to (C), follow the Explanation in the file without nesting under it.
- **The Department of Legal Affairs' site refused the browser with Akamai's "Access Denied"** while looking for the Arbitration Act's amendments. Not worked around.

## 2026-11-23: POCSO and the e-Gazette

- **The e-Gazette's "Search by Bill / Assent / Act" needs no CAPTCHA,** but a document opens in a new tab through the session; the browser pane opens new tabs only from your clicks, and opening the document address directly was refused. Saving e-Gazette files stays with you.
- **The e-Gazette's index has gaps:** the Arbitration Act, 1996 and its three amending Acts, and the Criminal Law (Amendment) Act, 2018, are there (Gazette IDs 48447, 167377, 210414, 225832; 188472); the POCSO Act, 2012 and the Criminal Law (Amendment) Act, 2013 are not, under any keyword tried. Old Acts are listed by their assent line ("The following Act of Parliament received the assent of the President on the 16th August 1996").
- **A ministry's copy can be a scan with its own OCR** (POCSO 2012, "PDF24 Tools - OCR"): "(6)" for "(b)", "CHAPTERI", sections 1 and 2 placed in the margin. And a High Court's "AA2012-32.pdf" was India Code's consolidated text, not the Act as enacted.
- **Amending Acts misquote too.** The POCSO (Amendment) Act, 2019 quotes the words it replaces as "communal or sectarian violance" once and "violence" once; the consolidated text applies both. An exact executor can't, and shouldn't silently.

## 2026-11-23: The Arbitration Act's sources

- **"The Arbitration and Conciliation Act, 1996" on a court's site was India Code's consolidated text again,** and an old one: consolidated to the 2015 amendment, though uploaded in 2021. PRS India's copies of amending Acts match the e-Gazette's file sizes to the kilobyte.
- **Footnotes misquote, amending Acts misquote:** India Code's note to s. 11(9) has "the Chief Justice of India of India"; the 2015 Act closes a quoted section with "’’" instead of "”".
- **The Legislative Department's typesetting runs words together at the start of a paragraph** ("Insection 12", "Providedthat") in the 2015 Act's text layer, several times each.

## 2026-11-23 (late): India Code's own words, and other people's copies

- **India Code adds words no Act has.** POCSO s. 42 reads "liable to punishment only under this Act" in India Code; the 2013 Act that substituted it, the 2018 Act and the 2019 Act that amended it don't say "only". The 2013 scan was read by eye to be sure. India Code also prints state amendments inside the section they amend (Arunachal Pradesh's, in s. 42).
- **The Gazette has typos the consolidations correct:** "additon" (POCSO s. 42A, 2013), as well as "violance" (2019). The amending Act's words win (21 Nov), so the replay keeps them and the difference is listed.
- **WIPO Lex's copy of India Code's text** has its own slips ("contained by", "confidentially", "takeaway", "endeavor"), writes some footnote markers with a space ("2 [29A."), and includes the 2020 Jammu and Kashmir and Ladakh adaptation orders inside the sections.
- **An amending Act can amend an earlier amending Act:** the 2019 Arbitration Act's s. 15 is "Amendment to Act 3 of 2016". Read as an amendment of the principal Act, it deleted the wrong s. 26, and nothing failed. A wrong edit that applies cleanly is the case PLAN's verifier is for.
- **A scan can be JBIG2, which Tesseract can't read**: the 2013 Act's Gazette copy. Poppler's `pdftoppm` renders it, and Tesseract reads the render well, but the page's layout (body to x≈495, margin notes from x≈55 to 110) doesn't fit `--gazette`'s margins, so margin notes land in the body. Only the one section needed was transcribed; a general fix waits for M2's T20, which will meet more scans.
- **India Code lists Acts as amended, not amending Acts:** "The Criminal Law (Amendment) Act, 2013" returns nothing there, and its old address (indiacode.nic.in) timed out; indiacode.gov.in answers.

## 2026-11-23 (night): Commencement, and wrong edits that apply cleanly

- **Consolidations follow commencement; the replay follows enactment.** The 2019 Arbitration Act's ss. 2, 3 and 14 aren't in force, so India Code's text doesn't have them, and its Part IA is shown from 12 Oct 2023. Checking a replay against a consolidation needs each provision's commencement, which the amending Act alone doesn't give (it says "on such date as the Central Government may ... appoint").
- **Three wrong edits applied without an error in one day,** all of them a new unit read as text to add: an amendment of an amending Act read as one of the principal Act (s.26 deleted), the Eighth Schedule appended to the Seventh, the Fourth to Seventh appended to the Third. A block that opens with "THE ... SCHEDULE", "PART" or "CHAPTER" is a unit of its own; T25's verifier can check that ADD_AT_END never adds one.
- **WIPO Lex's copy of India Code's text drops the dash after a heading** in most of Part IA ("43A. Definitions. In this Part"), so the sections run together when parsed.

## 2026-11-24: What the audit's fixes turned up

- **A parse can be right word for word and wrong in shape.** Arts. 124B and 124C (headings ending ".––") were glued into art. 124A, and art. 371-I into 371H, with every word in place, so E1 passed. Only the Constitution's own list of contents caught them. Every new Act's parse should be checked against its arrangement of sections.
- **A footnote's marker can be on the page before its note.** The Tenth Schedule's para 8(3) ended with "* Paragraph 7 declared invalid ...", a note printed with no marker on its page.
- **The extractor's word-splitting can be wrong where the Gazette is.** The IBC's 2016 Gazette prints "alongwith" as one word in s.5(8); the rule that splits glued words, written for other pages, splits it.
- **Gazette texts' quotes don't balance.** The 2015 Arbitration Act has 52 opening and 48 closing curly double quotes, partly because some closings are typeset as two single ones ("’’"). Counting quotes to find where a block ends has to count those too, and can't be trusted to tell a quoted "1." from a new section.

## 2026-11-30: UK drafting, and Lex's copy of legislation.gov.uk

- **UK drafting puts the verb last and drops "shall be".** 'In subsection (1), for “X” substitute “Y”', 'after “A” insert “B”', 'omit “X”', "after subsection (2) insert—", against India's 'for the words “X”, the words “Y” shall be substituted'. Older Acts use "there is inserted" and "there shall be substituted", nearer India's. The regex baseline reads none of 9,501 UK examples, so E7's UK arm is a test of transfer, not of the same drafting.
- **UK amending provisions point back.** "(2) In subsection (7) of that section", "After that subsection insert—" name the section only in the provision before, and a typical section opens "(1) The Pensions Act 2004 is amended as follows." before the instructions that need it. An example has to carry that opening line.
- **UK numbering inserts before as well as after:** (1ZA) comes before (1A), (za) before (a), and older Acts put (aa) before (a). A check of label order written for Indian Acts, where inserted labels only follow, calls these out of order.
- **One UK instruction can be several changes, and some are no operation of ours.** "in each of subsections (6A), (6B) and (7), for “(4)” substitute “(4A)”" is three change records; "after paragraph (b) (and before the “and”) insert—" moves the "and" from (b) to the new (ba), which no operation of ours expresses.
- **legislation.gov.uk applies changes late.** The Water (Special Measures) Act 2025 inserted s.2(4A) and (4B) of the Water Industry Act 1991, which the text has, and changed "(4)" to "(4A)" in s.2(6A), (6B) and (7), which it doesn't yet. A change record isn't proof that the text has the change.
- **Lex's text isn't legislation.gov.uk's word for word.** It joins every XML text node with a space ("Office , "), drops the quotation marks around a quoted block and prints the block at the instruction's depth, breaks a line before an inline citation, keeps line breaks inside a quotation (Welsh Acts), runs definition sub-items together ("the copyright owner, orthe owner"), sometimes loses a closing quotation mark inside a definition, prints both versions of a provision that has two, and prints a Schedule's paragraphs and sub-paragraphs at one depth. Its export has no sections for 1996 or 2000–2004.

## 2026-12-13: UK Schedules, and legislation.gov.uk's versions

- **A UK Schedule's paragraphs are cited by bare number:** "paragraph 7(1) of Schedule 2", "in paragraph 4", "omit paragraph 7", against a section's "(4)" for subsection (4). Inside a paragraph, sub-paragraphs and paragraphs are bracketed again ("in sub-paragraph (1), omit paragraph (hb)").
- **"Is amended as follows" carries a place.** "In Schedule 17A, paragraph 3 is amended as follows." and "Section 9(2) is amended as follows." make every line after it a line inside that place, so a reader has to carry the place forward, not only the Act or section.
- **"In both places" comes in three spellings:** "(in both places)", ", in both places," and "in both places" after the words. Missing one means a change applied once where it should be applied twice.
- **legislation.gov.uk keeps an omitted provision as its number and dots** ("(5) . . .") and omitted words as "..." or ". . ."; contract 2 prints an omission as nothing.
- **Lex's text loses things legislation.gov.uk has:** a space before a description ("Section 71(rules) is amended"), and an inserted Schedule paragraph's number, printed "Section 2A) ****".
