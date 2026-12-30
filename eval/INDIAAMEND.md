# IndiaAmend-200: datasheet

A test set for turning Indian amending Acts into edit operations. Each item is one provision that amends a law, with the law before it, gold operations, and the law after.

**Status: not released.** The items are private until the reuse of the laws' text is cleared (DELIVERABLES.md 7). This datasheet and [`indiaamend-200.json`](indiaamend-200.json), which pins the items by ID and hash, hold no law text.

**No person has reviewed it.** Claude, an AI model, drafted many of the labels and read all of them. Treat it as machine-checked, not expert-checked.

## What is in it

| | Hard | Formulaic | All |
|---|---|---|---|
| Items | 94 | 100 | **194** |
| Constitution (Amendment) Acts | 17 | 6 | 23 |
| Motor Vehicles (Amendment) Act, 2019 | 19 | 19 | 38 |
| Companies (Amendment) Acts, 2017, 2019, 2020 | 10 | 24 | 34 |
| Waqf (Amendment) Act, 2025 | 13 | 13 | 26 |
| Competition (Amendment) Act, 2023 | 14 | 11 | 25 |
| Biological Diversity (Amendment) Act, 2023 | 12 | 9 | 21 |
| Information Technology (Amendment) Act, 2008 | 6 | 10 | 16 |
| Aadhaar and Other Laws (Amendment) Act, 2019, Part II | 2 | 8 | 10 |
| Negotiable Instruments (Amendment) Act, 2015 | 1 | 0 | 1 |

- **It has 194 items, not 200.** Only 94 usable hard ones were found. The name was kept.
- **"Formulaic" means our regular expressions get it right** (`engine/baseline.py`, at the commit in the manifest) and "hard" means they don't. So that baseline scores 100% and 0% on the two halves by construction. It isn't a claim about how unusual the drafting is: read for that, only 5 of the 194 aren't in stock language.
- **18 Acts supplied items,** out of 29 examined.
- **An item's fields:** `id`, `stratum`, `law`, `act`, `section`, `input` (the provision, then the law it can touch), `output` (gold operations, in the form of [`engine/ops.schema.json`](../engine/ops.schema.json)), `targets` (the provision IDs the input shows), `before` and `after` (the files it touches), `departure` and `note`. Inputs run from 294 to 56,370 characters, with a median of about 2,350.

## Where the text comes from

- **Amending Acts:** Gazette copies from the Legislative Department, India Code, PRS Legislative Research, IBBI, archive.org's mirror of the e-Gazette, and archived copies of ministries' sites. The IT (Amendment) Act, 2008 was only found as a scan; its text is a transcription checked against OCR.
- **The law before and after:** consolidated texts from India Code, WIPO Lex, UIDAI, the Tripura High Court and the Legislative Department. Where no consolidation from just before the Act exists, the earlier law was rebuilt from a later one's footnotes, with gaps filled from the Act as first printed.

## How it was made

1. The 29 Acts were chosen before any model was trained. None is used for training.
2. Each of their 560 amending provisions was replayed on the law before it and compared with the official text after it.
3. A provision was left out if it amends nothing, if the law before it was incomplete, or if the edit language can't express it (a Chapter's heading, for one). Each reason is in the manifest.
4. The rest were taken in one random order (seed 21) until each half was full or ran out.
5. Gold operations are the baseline's own for 87 items, and drafted by Claude for the other 107. Applied to the law before, every item's operations give its `after` text exactly.
6. `after` matches the official text, except in 34 items, all marked `departure`, where the consolidation differs from the Act's words and the Act wins.
7. The set was frozen on 4 December 2026, before any model was scored on it.

## How it was checked

Two Claude sub-agents took the parts of two readers. Each marked every provision's drafting from its text alone, then read its share of the laws before and after, 19 of them read by both.

- **They agreed on all 194 for drafting, and on all 19 shared items.** They are the same model, so this isn't the agreement of two people.
- **191 items stand and 3 are flagged.** They stay in, so that scores stay comparable:
  - Motor Vehicles s. 17 is a label error: a comma that the Act omits is left in.
  - Motor Vehicles s. 11 and Biological Diversity s. 38 each have a missing space from the PDF ("mayeither", "Ifany"), in the input and the gold alike.

## Scoring

A system is scored on the law it produces, not on matching the gold operations, since several sets of operations can be right. **Exact** is the main score: every file identical, character for character.

```
uv run eval/run.py regex out/indiaamend-200/items.jsonl --by stratum --runs 1
uv run eval/run.py my_system.py:answer out/indiaamend-200/items.jsonl --by stratum --save answers.jsonl
uv run eval/run.py saved:answers.jsonl out/indiaamend-200/items.jsonl --by stratum --runs 1
```

The last form scores saved answers again without running the system. Run that way on 31 December 2026, it gives the figures reported for every system:

| System | Hard | Formulaic | All |
|---|---|---|---|
| Regular expressions | 0% | 100% | 52% |
| Qwen3-32B, 4-bit, not trained for this, 5 examples | 28% | 74% | 52% |
| Sanshodhan on Qwen3-1.7B | 31% | 87% | 60% |
| [Sanshodhan-4B](https://huggingface.co/joserman/sanshodhan-4b) | 41% | 95% | 69% |
| Claude Haiku 5.5, 5 examples | 52% | 84% | 69% |
| Claude Opus 5.6, 5 examples | 77% | 99% | 88% |

## Limits

- **It may favour Claude,** which drafted 107 of the labels and read them all.
- **It is small.** One item is about half a point, and Acts differ in size, so a few of them weigh heavily: Motor Vehicles alone is a fifth.
- **It covers central Acts and the Constitution, in English, with amending Acts from 2003 to 2025.** It has no State laws, rules or regulations.
- **It tests the edit, not the search.** The input already shows the provisions the Act names.
- **These Acts and laws are public,** so a large general model may have seen them in training.
- **It isn't an official source of law or legal advice.**

## Licence

Not settled, as the set isn't released. The project's code is under Apache 2.0. The laws' text stays under its sources' terms; section 52(1)(q) of the Copyright Act, 1957 allows reproducing Acts, with conditions that haven't been checked by a lawyer for this set.
