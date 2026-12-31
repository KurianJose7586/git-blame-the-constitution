# Teaching a small model to patch the law

*31 December 2026*

Parliament amends a law by describing the edit in English:

> In section 7 of the principal Act, in sub-section (1), for the words "thirty days", the words "fifteen days" shall be substituted.

That is a patch. Someone still has to apply it, and in India that is mostly done by hand. I'm building [a tool that does it](https://github.com/KurianJose7586/git-blame-the-constitution) and keeps the result in git, so you can run `git blame` on a section and see which Act wrote each line.

This post covers three parts of it: the model that reads the patch, the checks that catch its mistakes, and a linter that finds citations of laws that no longer exist.

## The model never writes the law

It would be easy to hand a language model a section and an amendment and ask for the new section. The trouble is that it could change a word nobody asked it to, and you'd have to read everything to notice.

So the model only writes edit operations:

```json
[{"op": "SUBSTITUTE_WORDS", "target": "s.7(1)", "old": "thirty days", "new": "fifteen days"}]
```

There are eight kinds. Ordinary code applies them, and it refuses rather than guesses. If "thirty days" isn't in section 7(1), or is there twice, nothing happens and you get an error.

## Regular expressions get you half way

Amending Acts are formulaic, so I started with regular expressions. On amending Acts I hadn't read while writing them, they got 52% of provisions exactly right.

I then fine-tuned Qwen3-4B on about 35,000 examples. Half are real amendments from UK legislation, which publishes its changes as data. The rest are mostly synthetic edits to Indian laws. Only 74 are real Indian amendments. It trained on free Kaggle GPUs in under 17 hours.

The test set is 194 real Indian amendments the model never trained on. "Exact" means the resulting law matches character for character. The hard half is the part the regular expressions get wrong.

| System | All 194 | Hard half |
|---|---|---|
| Regular expressions | 52% | 0% (by definition) |
| Qwen3-32B, not trained for this | 52% | 28% |
| **Sanshodhan-4B, my model** | **69%** | **41%** |
| Claude Haiku 5.5 | 69% | 52% |
| Claude Opus 5.6 | 88% | 77% |

Training a 4B model did more than using an untrained one eight times its size. It didn't beat the best large model, which is well ahead. What the small one offers is open weights that run on your own hardware, with no text sent anywhere.

Two cautions. Claude drafted many of the test set's answers and checked all of them, which may favour the Claude models, and no lawyer has reviewed them. And 69% means you have to check every answer.

## Most mistakes are loud

Of the 194 answers, 134 are right. Another 34 fail to apply, so you know about them. **The dangerous ones are the 26 that apply and are wrong,** and 10 of those differ only in punctuation or spacing.

A second set of checks looks for those. Does the edit touch a provision the Act doesn't name? Do the clause numbers still run in order? Is every phrase the Act quotes used in some operation? When I damaged correct edits on purpose, this caught 98.8% of the damage with no false alarms. A model's own mistakes are harder than that. On one real Act, it wrote 11 provisions and one was wrong, and the report told me to check that provision without saying what the problem was.

## The linter: laws that cite dead laws

On 1 July 2024 the Indian Penal Code, the Code of Criminal Procedure and the Evidence Act were replaced. Other Acts still cite the old ones by section number. Section 424 of the Companies Act, for example, points to sections 193, 196 and 228 of the Penal Code. Those are now sections 229, 233 and 267 of the Bharatiya Nyaya Sanhita.

**This isn't an error in the law.** The General Clauses Act reads the old reference as the new one. But you have to know which section that is.

To say so, I needed a table from old sections to new. The official one can't be reused without permission, so I made one by comparing the wording of the six laws. It differs from the official table in 2 of 1,339 places, and it's [free to use](https://github.com/KurianJose7586/git-blame-the-constitution/blob/main/eval/repealed.json).

The full list for 9 Acts is in [the linter report](old-citations-in-9-acts.md).

The linter also finds references that lead nowhere. The 2026 amendment to the Insolvency and Bankruptcy Code omits section 74. But section 54P still explains how to read the references inside section 74.

How far can you trust it? I had Claude check all 202 flags on 13 laws:

- **Citations of the old codes: 90 of 91 right.**
- **Everything else: 86 of 111.** Most of the wrong ones come from my own reading of the PDFs, which had lost a section or a clause.

On three laws it had never seen, only 54% of all its flags were right, again because of badly extracted PDFs. That is short of the 90% I wanted.

## What I'd tell someone starting this

- **The PDFs are the hard part.** Words split in two, footnotes land mid-sentence, and one official copy prints a section with no dash after its heading, which hid it from me for a month.
- **Have the model write edits, not text.** Most failures then announce themselves.
- **Check against something you didn't make.** Official consolidations disagree with each other, and sometimes with the Act.

The model is [on Hugging Face](https://huggingface.co/joserman/sanshodhan-4b), and the code is [on GitHub](https://github.com/KurianJose7586/git-blame-the-constitution). It's unofficial, and none of it is legal advice.
