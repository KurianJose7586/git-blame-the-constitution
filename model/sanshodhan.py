"""Sanshodhan as a system for eval/run.py (M2.md T26, T27): an item's input in, its operations out, from a model
served behind an OpenAI-compatible API (vLLM on the DGX serves the 70B baseline and the fine-tune's LoRA alike),
decoded under engine/ops.schema.json with each target held to an ID the input shows (decision 2).

    SANSHODHAN_URL=http://localhost:8000/v1 SANSHODHAN_MODEL=sanshodhan-v0 \\
        uv run eval/run.py model/sanshodhan.py:system out/examples/uk-heldout.jsonl

SANSHODHAN_GRAMMAR is E5's switch: "enum" (the default: the schema, targets held to the input's IDs), "schema" (the
schema alone) or "none" (free text). SANSHODHAN_SHOTS=k, with SANSHODHAN_SHOTS_FROM a training file of model/mix.py's,
puts its first k examples in the prompt, as T26 gives the 70B model a few. SANSHODHAN_EXTRA is JSON merged into the
request ('{"chat_template_kwargs": {"enable_thinking": false}}' for a Qwen3), SANSHODHAN_KEY a bearer token.
model/mix.py builds the training prompts with messages(), so training and evaluation see the same chat.
"""
import copy
import json
import os
import sys
import urllib.error
import urllib.request
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from ops import FILE_ID, OPS, SCHEMA  # noqa: E402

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


@lru_cache
def shots(path, k):
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()[:k]]
    return tuple((r["prompt"][-1]["content"], r["completion"][0]["content"]) for r in rows)


def system(source):
    env = os.environ
    grammar, k = env.get("SANSHODHAN_GRAMMAR", "enum"), int(env.get("SANSHODHAN_SHOTS", 0))
    body = {"model": env["SANSHODHAN_MODEL"], "temperature": 0, "max_tokens": int(env.get("SANSHODHAN_MAX_TOKENS", 2048)),
            "messages": messages(source, shots(env["SANSHODHAN_SHOTS_FROM"], k) if k else ())}
    if grammar != "none":
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "operations", "schema": schema(source, grammar)}}
    body |= json.loads(env.get("SANSHODHAN_EXTRA", "{}"))
    headers = {"Content-Type": "application/json"} | ({"Authorization": f"Bearer {env['SANSHODHAN_KEY']}"} if env.get("SANSHODHAN_KEY") else {})
    request = urllib.request.Request(env["SANSHODHAN_URL"].rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            return json.load(response)["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:  # the server's refusal (an input past its context) scores as an invalid
        return f"refused: {e.code} {e.read()[:300]!r}"  # output; a server that isn't there still stops the run
