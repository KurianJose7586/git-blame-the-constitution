"""Sanshodhan as a system for eval/run.py (M2.md T26, T27): an item's input in, its operations out, from a model
served behind an OpenAI-compatible API (vLLM on the DGX serves the 70B baseline and the fine-tune's LoRA alike),
decoded under engine/ops.schema.json with each target held to an ID the input shows (decision 2).

    SANSHODHAN_URL=http://localhost:8000/v1 SANSHODHAN_MODEL=sanshodhan-v0 \\
        uv run eval/run.py model/sanshodhan.py:system out/examples/uk-heldout.jsonl

SANSHODHAN_GRAMMAR is E5's switch: "enum" (the default: the schema, targets held to the input's IDs), "schema" (the
schema alone) or "none" (free text). SANSHODHAN_SHOTS=k, with SANSHODHAN_SHOTS_FROM a training file of model/mix.py's,
puts its first k examples in the prompt, as T26 gives the 70B model a few. SANSHODHAN_EXTRA is JSON merged into the
request ('{"chat_template_kwargs": {"enable_thinking": false}}' for a Qwen3), SANSHODHAN_KEY a bearer token.
SANSHODHAN_RETRIES=n (default 0) shows the model the engine's error when its answer doesn't apply to the law the input
shows, and asks again, up to n times; it uses nothing the input doesn't hold.
SANSHODHAN_USAGE=FILE adds each answer's token counts (and a hosted server's price) to FILE, a JSON record a line.
model/mix.py builds the training prompts with messages(), so training and evaluation see the same chat.
"""
import copy
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from ops import FILE_ID, OPS, SCHEMA, apply  # noqa: E402

INSTRUCTION = ("Turn the amending provision into edit operations on the law shown. The input is the provision, its "
               "heading's line first, then a line \"---\", then the law it can touch: one provision per line, after its "
               "ID and a tab. Answer with a JSON list of operations, each target an ID from the input:\n"
               + "\n".join(f"- {op}: {', '.join(spec['required'][1:])}" for op, spec in OPS.items()))


def messages(source, shots=()):
    """The chat a model sees for an item's input: model/mix.py trains on it, system() sends it."""
    out = [{"role": "system", "content": INSTRUCTION}]
    for s, o in shots:
        out += [{"role": "user", "content": s}, {"role": "assistant", "content": o}]
    return out + [{"role": "user", "content": source}]


def again(output, error):
    """The turns that ask for a rejected answer's correction: system() sends them, model/lessons.py trains on them."""
    return [{"role": "assistant", "content": output},
            {"role": "user", "content": f"The engine rejected that answer: {error}\nAnswer again with the whole JSON list "
                                        "of operations, corrected."}]


def ids(source):
    """The IDs a target may be: every line's in the law shown, and each file's /heading."""
    found = [line.split("\t", 1)[0] for line in source.split("\n---\n", 1)[-1].split("\n") if "\t" in line]
    return list(dict.fromkeys(found + [f"{m[1]}/heading" for i in found if (m := FILE_ID.match(i))]))


def schema(source, grammar="enum"):
    """engine/ops.schema.json, its target held to the input's IDs ("enum") or left to its pattern ("schema"). An
    input that shows no law keeps the pattern: an empty enum is a schema no server accepts."""
    out = copy.deepcopy(SCHEMA)
    if grammar == "enum" and (shown := ids(source)):
        out["$defs"]["target"] = {"enum": shown}
    return out


def law(source):
    """The files the input shows, rebuilt from its lines. A neighbour shown by its heading alone is only that."""
    files = {}
    for line in source.split("\n---\n", 1)[-1].split("\n"):
        i, tab, text = line.partition("\t")
        if tab and (m := FILE_ID.match(i)):
            kind, _, n = m[1].partition(".")
            number = re.fullmatch(r"(\d+)(.*)", n)
            name = {"s": "section", "art": "article", "sch": "schedule"}.get(kind, kind)
            files.setdefault(f"{name}-{int(number[1]):03d}{number[2].lower()}.md" if n else f"{name}.md", []).append(text)
    return {p: "\n".join([lines[0], "", *lines[1:]]) + "\n" for p, lines in files.items()}


def rejected(source, output):
    """Why the output doesn't apply to the law the input shows, in the engine's words; None if it does."""
    try:
        ops = json.loads(output)
        if not isinstance(ops, list) or not all(isinstance(op, dict) and isinstance(op.get("target"), str) for op in ops):
            return "not a list of operations"
        apply(law(source), ops)
    except ValueError as e:  # EditError and JSONDecodeError are both
        return str(e)


@lru_cache
def shots(path, k):
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()[:k]]
    return tuple((r["prompt"][-1]["content"], r["completion"][0]["content"]) for r in rows)


def ask(chat, source):
    env, grammar = os.environ, os.environ.get("SANSHODHAN_GRAMMAR", "enum")
    body = {"model": env["SANSHODHAN_MODEL"], "temperature": 0, "max_tokens": int(env.get("SANSHODHAN_MAX_TOKENS", 2048)),
            "messages": chat}
    if grammar != "none":
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "operations", "schema": schema(source, grammar)}}
    body |= json.loads(env.get("SANSHODHAN_EXTRA", "{}"))
    headers = {"Content-Type": "application/json"} | ({"Authorization": f"Bearer {env['SANSHODHAN_KEY']}"} if env.get("SANSHODHAN_KEY") else {})
    request = urllib.request.Request(env["SANSHODHAN_URL"].rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
    for wait in (5, 20, 60, None):  # a hosted server's busy spells
        try:
            with urllib.request.urlopen(request, timeout=1800) as response:
                answer = json.load(response)
            if "choices" in answer:
                break
            error = str(answer)[:300]  # OpenRouter reports a host's failure inside a 200
        except urllib.error.HTTPError as e:
            error = f"{e.code} {e.read()[:300]!r}"
            if e.code in (400, 413, 422):  # the server's refusal (an input past its context) scores as an invalid
                return f"refused: {error}"  # output; a server that isn't there, or won't serve us, stops the run
            if e.code != 429 and e.code < 500:
                raise OSError(error) from e
        if wait is None:
            raise OSError(f"no answer after 4 tries: {error}")
        time.sleep(wait)
    if env.get("SANSHODHAN_USAGE"):
        with open(env["SANSHODHAN_USAGE"], "a", encoding="utf-8") as f:
            f.write(json.dumps(answer.get("usage")) + "\n")
    return answer["choices"][0]["message"]["content"] or ""


def system(source):
    env, k = os.environ, int(os.environ.get("SANSHODHAN_SHOTS", 0))
    chat = messages(source, shots(env["SANSHODHAN_SHOTS_FROM"], k) if k else ())
    output = ask(chat, source)
    for _ in range(int(env.get("SANSHODHAN_RETRIES", 0))):
        if output.startswith("refused:") or not (error := rejected(source, output)):
            break
        chat += again(output, error)
        second = ask(chat, source)
        if second == output or second.startswith("refused:"):  # it won't move, or the chat is past the context
            break
        output = second
    return output
