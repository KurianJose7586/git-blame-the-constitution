---
license: apache-2.0
base_model: Qwen/Qwen3-4B
library_name: peft
pipeline_tag: text-generation
language:
- en
tags:
- lora
- legal
- legislation
- india
---

# Sanshodhan-4B

Sanshodhan (Hindi for "amendment") turns the text of a law that amends another into edit operations a program can apply: "for the words 'thirty days', the words 'fifteen days' shall be substituted" becomes a `SUBSTITUTE_WORDS` on a named provision. It is a LoRA adapter for [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B), trained on UK and Indian legislation for [git blame the Constitution](https://github.com/KurianJose7586/git-blame-the-constitution), which rebuilds Indian law as a git history.

**It gets 69% of our Indian test set exactly right, and 41% of the hard half.** Every answer needs checking before anyone relies on it. A large general model does much better: Claude Opus 5.6 gets 88% and 77%.

## Results

Scores compare the law after the model's operations with the expected law. "Exact" means identical, character for character. "Right words" ignores punctuation, spacing and capitals. "Applies" means the engine could carry the answer out at all. This model's percentages are rounded down. One run on each set, one training seed, no retries, targets held to the provisions shown.

| Set | Items | Exact | Right words | Applies |
|---|---|---|---|---|
| IndiaAmend-200, all | 194 | 134 (69%) | 144 (74%) | 160 (82%) |
| IndiaAmend-200, hard | 94 | 39 (41%) | 48 (51%) | 61 (64%) |
| IndiaAmend-200, formulaic | 100 | 95 (95%) | 96 (96%) | 99 (99%) |
| UK held-out | 1,119 | 1,119 (100%) | 1,119 (100%) | 1,119 (100%) |
| Indian development set | 120 | 96 (80%) | 98 (81%) | 111 (92%) |

Exact on IndiaAmend-200, beside other systems given the same task:

| System | All (194) | Hard (94) | Formulaic (100) |
|---|---|---|---|
| Regular expressions | 52% | 0% | 100% |
| Qwen3-32B, 4-bit, not trained for this, 5 examples in the prompt | 52% | 28% | 74% |
| Sanshodhan on Qwen3-1.7B, our earlier model | 60% | 31% | 87% |
| **Sanshodhan-4B** | **69%** | **41%** | **95%** |
| Claude Haiku 5.5 | 69% | 52% | 84% |
| Claude Opus 5.6 | 88% | 77% | 99% |

How to read these:

- **Hard and formulaic are defined by the regular expressions**: formulaic items are the ones they get right, so their 0% and 100% hold by construction.
- **Against Claude Haiku 5.5** it is level over all, ahead on formulaic drafting and behind on hard drafting (39 items to 49, p = 0.053). Claude Opus 5.6 gets every hard item this model gets, and 33 more.
- **Against Qwen3-32B**, untrained and answering without thinking, it is ahead on both halves (hard: 39 items to 26, p = 0.004). A 32B trained for this task was not tested.
- **The UK 100% says little about hard cases.** That set is mostly stock drafting. None of its inputs or provisions are in the training data, but 2 items show law that a training example also shows.
- **The development set chose this model over the 1.7B**, so its 80% may flatter. 33 of its items also show law that some synthetic training examples were built on. IndiaAmend-200 did not choose it and shares no law text with the training data.
- **The labels aren't independent of Claude.** Claude drafted many of IndiaAmend-200's labels and read all of them; no lawyer or law student has reviewed them. This may favour the Claude models.
- No 70B open model was tested. The cost is roughly 8 GPU-seconds an item on a T4, estimated from a run that scored several sets at once.

IndiaAmend-200 is private for now, so these Indian figures can't yet be reproduced from outside.

## Input and output

The input is the amending provision, a line `---`, then the law it can touch: one provision per line, after its ID and a tab, marked up as the project's law files are. The project's `model/examples.py` builds these inputs.

```
Amendment of section 7.
In section 7 of the principal Act, in sub-section (1), for the words "thirty days", the words "fifteen days" shall be substituted.
---
s.7	# 7. Disposal of request
s.7(1)	- (1) The officer shall decide every request within thirty days of its receipt.
```

The correct answer to this made-up example is a JSON list:

```json
[{"op": "SUBSTITUTE_WORDS", "target": "s.7(1)", "old": "thirty days", "new": "fifteen days"}]
```

The eight operations and their fields are in [`engine/ops.schema.json`](https://github.com/KurianJose7586/git-blame-the-constitution/blob/main/engine/ops.schema.json).

## Use

Serve it with vLLM (scored with 0.36.0):

```
vllm serve Qwen/Qwen3-4B --enable-lora --lora-modules sanshodhan=joserman/sanshodhan-4b --max-lora-rank 16 --max-model-len 18432
```

Then ask it through the project's own code, which builds the prompt it was trained on and allows only provisions the input shows as targets:

```
git clone https://github.com/KurianJose7586/git-blame-the-constitution
cd git-blame-the-constitution
export SANSHODHAN_URL=http://localhost:8000/v1 SANSHODHAN_MODEL=sanshodhan
export SANSHODHAN_EXTRA='{"chat_template_kwargs": {"enable_thinking": false}}'
uv run python -c "import sys; sys.path.insert(0, 'model'); from sanshodhan import system; print(system(open('input.txt', encoding='utf-8').read()))"
```

The results above need all three: that prompt, thinking turned off, and the restricted targets.

## Limits

- **34 of the 194 Indian answers don't apply**, mostly because the words quoted aren't in the law or occur more than once. The engine rejects these, so they are visible.
- **Others apply and are wrong.** 16 of the 194 gave the wrong text without an error. Have a person compare the result with the amending Act.
- It sees only the law in its input. It doesn't find the provision being amended, or decide when a change takes effect.
- English only. It was tested on Indian central Acts, the Constitution of India and UK legislation, on inputs of up to about 13,500 tokens; it was trained on examples of up to 3,072.
- It is not an official source of law or legal advice.

## Training

35,472 examples in one pass, after leaving out 146 longer than 3,072 tokens. Before that cut:

| Data | Examples | Where it comes from |
|---|---|---|
| UK | 18,044 | legislation.gov.uk's amendments and dated versions, some through i.AI's Lex export; kept when the operations reproduce the later text |
| Synthetic | 10,000 | Random valid edits on parsed Indian laws, written in the style of Indian amending Acts |
| Lessons | 7,500 | Synthetic heading edits, slightly misquoted words, and wrong answers with their corrections |
| Indian | 74 | Real amendments to three Acts, checked against official consolidations |

LoRA rank 16, alpha 32, on all linear layers; learning rate 2e-4; effective batch 32; 16-bit floating point; seed 27; 1,109 steps, 16.8 hours on two T4s. TRL 1.20.0, transformers 5.27.1, PEFT 0.22.0. The recipe is [`model/kaggle-4b.ipynb`](https://github.com/KurianJose7586/git-blame-the-constitution/blob/main/model/kaggle-4b.ipynb). No output of Claude was used as training data.

## Licence

Apache 2.0, as Qwen3-4B is. The training data contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
