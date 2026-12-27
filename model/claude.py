"""Claude as a system for eval/run.py (M2.md T26): the prompt, the examples, the operations and the target IDs of
model/sanshodhan.py, through Anthropic's API.

    CLAUDE_MODEL=claude-haiku-5-5 uv run --with anthropic eval/run.py model/claude.py:system ITEMS --by stratum --runs 1

It signs in as the SDK does (ANTHROPIC_API_KEY, or `ant auth login`); SANSHODHAN_ANTHROPIC_KEY, if set, comes first, so
that a key for this need not be one that every other program on the machine picks up. SANSHODHAN_SHOTS, _SHOTS_FROM and
_USAGE work as in model/sanshodhan.py. No fallback to another model is asked for: a refusal scores as an invalid answer.
"""
import json
import os
from functools import lru_cache

import sanshodhan


def supported(node):
    """The schema less what the API's structured outputs don't take. engine/ops.py still checks every operation against
    the whole of it, so an answer this lets through and ops.schema.json doesn't scores as invalid."""
    if isinstance(node, dict):
        return {"anyOf" if k == "oneOf" else k: supported(v) for k, v in node.items()
                if not (k in ("pattern", "minLength", "$schema", "title") and not isinstance(v, dict))}
    return [supported(v) for v in node] if isinstance(node, list) else node


def request(source, shots=()):
    """The request for an item's input. The list goes in an object's one field: the API wants an object at the top."""
    schema = supported(sanshodhan.schema(source))
    defs = schema.pop("$defs")
    system, *chat = sanshodhan.messages(source, shots)
    if shots:  # the same for every item, so the API can reuse them at a tenth of the price or less
        chat[-2] = {"role": "assistant", "content": [{"type": "text", "text": chat[-2]["content"], "cache_control": {"type": "ephemeral"}}]}
    return {"model": os.environ["CLAUDE_MODEL"], "max_tokens": 32000, "messages": chat,
            "system": system["content"] + '\nGive the list as the "operations" field of a JSON object.',
            "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": {
                "type": "object", "additionalProperties": False, "required": ["operations"],
                "properties": {"operations": schema}, "$defs": defs}}}}


def output(message):
    """The answer as eval/run.py wants it; one that didn't finish is kept as it is, and scores as invalid."""
    text = next((b.text for b in reversed(message.content) if b.type == "text"), "")
    if message.stop_reason != "end_turn":
        return f"{message.stop_reason}: {text}"
    return json.dumps(json.loads(text)["operations"], ensure_ascii=False)


@lru_cache
def client():
    import anthropic
    key = os.environ.get("SANSHODHAN_ANTHROPIC_KEY")
    return anthropic.Anthropic(max_retries=6, **({"api_key": key} if key else {}))  # an error past them stops the run


def system(source):
    env, k = os.environ, int(os.environ.get("SANSHODHAN_SHOTS", 0))
    body = request(source, sanshodhan.shots(env["SANSHODHAN_SHOTS_FROM"], k) if k else ())
    for _ in range(2):  # the API's own advice for schema_enforcement_failed: ask once more
        with client().messages.stream(**body) as stream:
            message = stream.get_final_message()
        if env.get("SANSHODHAN_USAGE"):
            with open(env["SANSHODHAN_USAGE"], "a", encoding="utf-8") as f:
                f.write(json.dumps({"stop": message.stop_reason, **message.usage.to_dict()}) + "\n")
        if message.stop_reason != "schema_enforcement_failed":
            break
    return output(message)
