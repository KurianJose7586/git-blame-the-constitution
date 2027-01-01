# git blame the Constitution

Every Indian law as a git repository, rebuilt automatically from the text of its amendments.

Parliament changes laws with patches written in English: "for the words 'thirty days', the words 'fifteen days' shall be substituted". People still apply those patches by hand, and the Legislative Department's own dashboard lists central act texts as "under updation". This project trains a small model, [**Sanshodhan-4B**](https://huggingface.co/joserman/sanshodhan-4b) ("sanshodhan" is Hindi for amendment), that turns amendment text into edit operations. A deterministic engine applies them and a verifier checks the result before anything is committed. The output is a git history of Indian law with blame, diff and time travel, kept current by a bot.

## What exists at the end

| Deliverable | What it is |
|---|---|
| The law, in git | One repository per law, starting with the Constitution and 20 heavily amended central acts, with one commit per amendment |
| The reader | Website: read any act as it stood on any date, blame, diff between dates, permanent links for citing |
| Sanshodhan-4B and `amend` | The model on Hugging Face, plus a pip-installable command-line tool (apply, verify, lint) |
| Gazette watcher | A scheduled job that opens a pull request when a new amendment appears |
| Law linter | Reports of references to repealed law (IPC to BNS, CrPC to BNSS, Evidence Act to BSA) and broken cross-references: [the first covers 9 Acts](posts/old-citations-in-9-acts.md) |
| IndiaAmend-200 and write-up | A benchmark checked by machine and not yet by people, a paper, blog posts and a two-minute video |

Acceptance criteria for each one are in [DELIVERABLES.md](DELIVERABLES.md).

## Documents

| File | Contents |
|---|---|
| [PLAN.md](PLAN.md) | Phased implementation plan (M0 to M4), key decisions, data model, architecture, compute, legal checks, risks, and how this runs alongside lost-in-transcription |
| [KICKOFF.md](KICKOFF.md) | How M0 and M1 get built: file formats, commit format, reader data, tasks with done-when, and what needs you |
| [M2.md](M2.md) | How M2 gets built: the task format, the datasets and IndiaAmend-200, the baselines, the model, the gate, and what needs you |
| [DELIVERABLES.md](DELIVERABLES.md) | Every deliverable with its definition of done |
| [EXPECTED_RESULTS.md](EXPECTED_RESULTS.md) | Metrics, baselines, experiments, targets, and what you can still claim if a target is missed |

## Status

As of 31 Dec 2026:

| Milestone | Where it stands |
|---|---|
| M0, a proof by hand | Public; the hand checks are left |
| M1, the engine | Done |
| M2, the model | Done but for its gate, which too few test items can decide: [Sanshodhan-4B](https://huggingface.co/joserman/sanshodhan-4b) is published, tested as published, and compared with five other systems. [How it works, and how well](posts/teaching-a-small-model-to-patch-the-law.md) |
| M3, the Constitution and 20 Acts | Started: the whole Constitution is rebuilt, and public on the site with 53 Acts, each marked with its age and gaps |
| M4, live updates, the benchmark and the paper | Started: the watcher ([watcher/watch.py](watcher/watch.py)) looks for new Acts every day, and the benchmark has its [datasheet](eval/INDIAAMEND.md); its items are private until the reuse of the laws' text is cleared |

On IndiaAmend-200, 194 amendments to Indian law it wasn't trained on, the model gives exactly the right law for 69%, and for 41% of the hard half. The rule-based baseline gets 52% and 0%, Qwen3-32B without training gets 52% and 28%, and Claude Opus 5.6 gets 88% and 77%. Every answer still needs checking. The [model card](model/CARD.md) has the details.

**M0.** Its public part is done (KICKOFF.md tasks T1–T9): the Constitution's Preamble and Article 15, and the whole Right to Information Act, 2005 (14 commits, including seven Second Schedule notifications up to CERT-In in 2023), build into git repositories whose blame matches the official footnotes. They're public, and reader v0 reads, blames and diffs them on any date. Left for the M0 gate: the hand checks in [notes/m0-gate.md](notes/m0-gate.md).

- Reader: https://kurianjose7586.github.io/git-blame-the-constitution/ (paste a line from a law on the first page to see whether it is still the law; [reader/quote.js](reader/quote.js) checks it in your browser)
- [india-law/constitution](https://github.com/india-law/constitution) ([blame on Article 15](https://github.com/india-law/constitution/blame/main/part-iii/article-015.md))
- [india-law/rti-act](https://github.com/india-law/rti-act)

![Article 15 in the reader, with the years 1950, 1951, 2006 and 2019 beside the clauses written then](screenshots/article-15.jpg)

Build each repository and the reader's data, then serve the reader at http://localhost:8123:

```
uv run publish/build_repo.py history/rti-act.yaml out/rti-act
uv run publish/export.py out/rti-act reader/data/rti-act.json
python -m http.server 8123 --directory reader
```

The same two commands work for `constitution`.

**M1** is done, its gate met on "every difference explained" ([notes/results.md](notes/results.md)). It built the edit operations and executor (`engine/ops.py`), a regex baseline (`engine/baseline.py`), and a replay of M0's history through both, which reproduces 12 of its 16 amendments exactly and 15 word for word:

```
uv run engine/replay.py history/constitution.yaml history/rti-act.yaml
```

The whole current Constitution (the Preamble, 471 articles and the 12 Schedules) now parses from the Legislative Department's PDF into law files, with each of its 773 footnotes linked to the lines it covers and the amendment that made them. Every file's words match the source, the articles match the Constitution's own list of contents, and the Preamble and Article 15 come out identical to M0's hand-built files. From those footnotes, `engine/rebuild.py` rebuilds a silver history of the whole Constitution, 443 commits back to 1950; `git blame` works on every line, and its 1950 text is checked against M0's Article 15 and Preamble. The same parser, with `--act`, reproduces M0's RTI Act. All of this stays local until the permission requested under T10 arrives:

```
uv run ingest/pdf.py sources/coi-2026-09-10.pdf out/coi.txt
uv run engine/constitution.py out/coi.txt out/constitution-current
uv run engine/rebuild.py out/coi.txt out/constitution-silver.yaml
uv run publish/build_repo.py out/constitution-silver.yaml out/constitution-silver
```

T18 then rebuilt three more Acts from their amendments and checked them against official consolidations: the Insolvency and Bankruptcy Code to 2021, POCSO to 2019 and the Arbitration and Conciliation Act to 2021, every difference explained. Those replays gave **M2** ([M2.md](M2.md)) its first 75 checked examples of amending text and the edit operations it makes. From the downloads in `sources/` (hashes in `notes/sources.sha256`):

```
uv run model/build-replays.py
sh model/build-silver.sh
```

An audit on 24 Nov ([notes/audit-2026-11-24.md](notes/audit-2026-11-24.md)) found errors that gave wrong text without an error in the parser, the rebuild, the executor and the reader; they're fixed and tested, and `notes/results.md` restates the numbers they changed.

**The `amend` tool** applies an amending Act (a Gazette PDF or its text) to a folder of a law's files, and checks a law's repository commit by commit. It needs Python 3.12 or newer, and runs on a CPU without a model:

```
pip install git+https://github.com/KurianJose7586/git-blame-the-constitution
git clone https://github.com/india-law/rti-act
amend verify rti-act
amend apply rti-act amending-act.pdf result
amend lint rti-act
```

`apply` writes the amended law, the edit operations and a report to a new folder. A provision goes in whole or not at all, and the report lists what a person must do or check. `--model` asks Sanshodhan for what the rules can't do, from a server you run ([model card](model/CARD.md)). `lint` lists references to provisions the law doesn't have or to the repealed criminal laws, and gaps in its numbering. A scanned PDF needs Tesseract. In this repository, run it as `uv run python -m amend.cli`.

Tests: `uv run pytest` and `node --test reader/app.test.mjs reader/quote.test.mjs`.

## First week

1. Write the amendment history of Article 15 and the Preamble by hand as a YAML list, using India Code and the amending acts as sources.
2. Write the script that turns that YAML into a git repository, and a minimal page that renders blame and diff.
3. Pick the small act for M0 and draft the list of 20 acts. [PLAN.md](PLAN.md) has candidates for both, under M0 and M3.
4. Ask your mentor for a law-faculty contact. You'll need law students for review, and someone to confirm the reuse terms for Indian legal texts before the public launch.

## Licence

Copyright 2026 Kurian Jose. The code and documents are under the [Apache License 2.0](LICENSE). It doesn't cover the text of the laws and other official material in `history/`, `tests/` and elsewhere, which stays under its sources' own terms.

The model, [Sanshodhan-4B](https://huggingface.co/joserman/sanshodhan-4b), is under Apache 2.0 too.

## Links

- Concept mockup (private to you): https://claude.ai/artifact/TjPSty3edyvHhbFByaM7LT
- Sibling project: [../lost-in-transcription](../lost-in-transcription)
- India Code: https://www.indiacode.gov.in
- legislation.gov.uk (training data under the Open Government Licence): https://www.legislation.gov.uk
- Closest prior work, algorithmic legislative consolidation: https://arxiv.org/abs/2501.16794
