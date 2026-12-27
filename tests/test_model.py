"""M2.md T26 and T27: the prompt, the grammar and the training sets, without a model."""
import io
import json
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

import pytest

import claude
import mix
import sanshodhan

SOURCE = """MODIFICATIONS OF ENACTMENTS
(2) In section 5(1), for “predeceased” substitute “failed to survive”.
---
s.4\t# 4. Earlier.
s.5\t# 5. Representation.
s.5(1)\t- (1) Where a person has predeceased the intestate, his issue take.
s.5(2)\t- (2) The issue's right is postponed."""


def test_targets_are_held_to_the_ids_shown():
    assert sanshodhan.ids(SOURCE) == ["s.4", "s.5", "s.5(1)", "s.5(2)", "s.4/heading", "s.5/heading"]
    enum = sanshodhan.schema(SOURCE)
    assert enum["$defs"]["target"] == {"enum": sanshodhan.ids(SOURCE)} and "enum" not in sanshodhan.SCHEMA["$defs"]["target"]
    assert "pattern" in sanshodhan.schema(SOURCE, "schema")["$defs"]["target"]
    assert "pattern" in sanshodhan.schema(SOURCE.split("---")[0] + "---\n")["$defs"]["target"]  # no law shown
    # a grammar holds an answer to the schema's order of keys: the required ones, then the options, as model/lex.py writes
    # the training answers. "to" before "new" forbade every "to" the model was taught to write after it (E5)
    for spec in sanshodhan.OPS.values():
        assert list(spec["properties"])[:len(spec["required"])] == spec["required"]
    chat = sanshodhan.messages(SOURCE, [("in", "[]")])
    assert [m["role"] for m in chat] == ["system", "user", "assistant", "user"] and chat[-1]["content"] == SOURCE
    assert "SUBSTITUTE_WORDS: target, old, new" in sanshodhan.INSTRUCTION


def test_the_system_asks_a_served_model_under_the_grammar(monkeypatch):
    seen = []

    class Server(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            too_long = len(seen) == 3
            answer = b"input too long" if too_long else json.dumps({"choices": [{"message": {"content": "[]"}}]}).encode()
            self.send_response(400 if too_long else 200)
            self.send_header("Content-Length", str(len(answer)))
            self.end_headers()
            self.wfile.write(answer)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("SANSHODHAN_URL", f"http://127.0.0.1:{server.server_port}/v1/")
    monkeypatch.setenv("SANSHODHAN_MODEL", "tiny")
    monkeypatch.setenv("SANSHODHAN_EXTRA", '{"seed": 7}')
    try:
        assert sanshodhan.system(SOURCE) == "[]"
        monkeypatch.setenv("SANSHODHAN_GRAMMAR", "none")
        sanshodhan.system(SOURCE)
        assert sanshodhan.system(SOURCE).startswith("refused: 400")  # scored as invalid, not a crash
    finally:
        server.shutdown()
        server.server_close()
    with pytest.raises(OSError):  # no server: the run stops rather than scoring every item invalid
        sanshodhan.system(SOURCE)
    (path, body), (_, free), _ = seen
    assert path == "/v1/chat/completions" and body["model"] == "tiny" and body["seed"] == 7 and body["temperature"] == 0
    assert body["response_format"]["json_schema"]["schema"]["$defs"]["target"]["enum"] == sanshodhan.ids(SOURCE)
    assert "response_format" not in free


def test_a_busy_host_is_asked_again_and_never_scored(monkeypatch, tmp_path):
    good = {"choices": [{"message": {"content": "[]"}}], "usage": {"cost": 0.1}}
    replies = [urllib.error.HTTPError("", 429, "", {}, io.BytesIO(b"busy")), {"error": "host down"}, good]

    def urlopen(request, timeout):
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(json.dumps(reply).encode())
    monkeypatch.setattr(sanshodhan.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(sanshodhan.time, "sleep", lambda s: None)
    for k, v in {"URL": "http://x/v1", "MODEL": "m", "USAGE": str(tmp_path / "u")}.items():
        monkeypatch.setenv(f"SANSHODHAN_{k}", v)
    assert sanshodhan.system(SOURCE) == "[]" and json.loads((tmp_path / "u").read_text()) == {"cost": 0.1}
    replies[:] = [{"error": "host down"}] * 4
    with pytest.raises(OSError):
        sanshodhan.system(SOURCE)
    replies[:] = [urllib.error.HTTPError("", 402, "", {}, io.BytesIO(b"no credit"))]
    with pytest.raises(OSError):
        sanshodhan.system(SOURCE)


def test_claude_gets_the_same_task(monkeypatch):
    monkeypatch.setenv("CLAUDE_MODEL", "m")
    body = claude.request(SOURCE, [("in", "[]")])
    assert body["system"].startswith(sanshodhan.INSTRUCTION) and body["messages"][-1] == {"role": "user", "content": SOURCE}
    schema = body["output_config"]["format"]["schema"]
    assert schema["$defs"]["target"]["enum"] == sanshodhan.ids(SOURCE)
    ops = schema["properties"]["operations"]["items"]["anyOf"]
    assert [o["properties"]["op"]["const"] for o in ops] == list(sanshodhan.OPS)
    assert all(list(o["properties"]) == list(sanshodhan.OPS[o["properties"]["op"]["const"]]["properties"]) for o in ops)
    assert not any(f'"{k}"' in json.dumps(schema) for k in ("oneOf", "pattern", "minLength", "title"))
    said = lambda stop, text: SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=text)])
    assert claude.output(said("end_turn", '{"operations": [{"op": "OMIT_NODE", "target": "s.5(2)"}]}')) == '[{"op": "OMIT_NODE", "target": "s.5(2)"}]'
    with pytest.raises(ValueError):  # cut off: invalid, not a crash later
        json.loads(claude.output(said("max_tokens", '{"operations": [')))


def test_a_rejected_answer_is_asked_again_with_the_engines_error(monkeypatch):
    op = lambda old: json.dumps([{"op": "SUBSTITUTE_WORDS", "target": "s.5(1)", "old": old, "new": "failed to survive"}])
    assert sanshodhan.rejected(SOURCE, op("predeceased")) is None
    assert "not found" in sanshodhan.rejected(SOURCE, op("Predeceased"))
    assert sanshodhan.rejected(SOURCE, op("x")[:-3]) and sanshodhan.rejected(SOURCE, "{}")  # cut off; not a list
    answers, chats = [], []
    monkeypatch.setattr(sanshodhan, "ask", lambda chat, source: chats.append(list(chat)) or answers.pop(0))
    answers[:] = [op("Predeceased"), op("predeceased")]
    assert sanshodhan.system(SOURCE) == op("Predeceased") and len(chats) == 1  # off by default
    monkeypatch.setenv("SANSHODHAN_RETRIES", "2")
    answers[:] = [op("Predeceased"), op("predeceased")]
    assert sanshodhan.system(SOURCE) == op("predeceased") and "'Predeceased' not found" in chats[-1][-1]["content"]
    answers[:] = [op("Predeceased"), "refused: 400"]
    assert sanshodhan.system(SOURCE) == op("Predeceased")  # a refused retry keeps the first answer
    answers[:] = [op("Predeceased")] * 3
    assert sanshodhan.system(SOURCE) == op("Predeceased") and len(answers) == 1  # the same again: no third try


def test_training_sets_leave_out_held_out_instruments_and_duplicates(monkeypatch):
    out, held = "ukpga/2001/1", next(f"uksi/2020/{n}" for n in range(1, 999) if mix.held_out(f"uksi/2020/{n}"))
    one = lambda act, section="s/1", **kw: {"act": act, "section": section, "law": "ukpga/1990/1", "input": "x", "output": "[]", **kw}
    files = {"uk-versions.jsonl": [one(out), one(held)], "uk.jsonl": [one(out), one(out, "s/2"), one(held, "s/2")],
             "ibc.jsonl": [one("2018-amendment", law="ibc")], "arbitration.jsonl": [], "pocso.jsonl": [],
             "synthetic.jsonl": [one("", half="template"), one("", half="paraphrase")]}
    monkeypatch.setattr(mix, "rows", lambda name: files[name])
    got = mix.sources()
    assert [(k, r["section"]) for k, r in got["uk"]] == [(out, "s/1")]
    assert [(k, r["section"]) for k, r in got["uk-rebuilt"]] == [(out, "s/2")]  # s/1 is official already
    assert [k for k, _ in got["silver"]] == ["ibc/2018-amendment"] and len(got["synthetic"]) == 1


def test_lengths_are_counted_in_tokens_not_dict_keys():
    train = pytest.importorskip("train", reason="model/train.py needs trl, peft and datasets")

    class Tokenizer:  # apply_chat_template with return_dict=False gives the token IDs
        def apply_chat_template(self, chat, tokenize, return_dict):
            assert tokenize and return_dict is False
            return " ".join(m["content"] for m in chat).split()

    record = {"prompt": [{"role": "user", "content": "a b c"}], "completion": [{"role": "assistant", "content": "[]"}]}
    assert train.tokens(Tokenizer(), record) == 4


def test_lessons_misquote_misplace_and_edit_headings():
    import random

    import lessons
    good = json.dumps([{"op": "SUBSTITUTE_WORDS", "target": "s.5(1)", "old": "predeceased", "new": "failed to survive"}])
    rng, wrong = random.Random(0), []
    while len(wrong) < 5:
        if made := lessons.misquote(rng, SOURCE, good):
            wrong.append(made)
    for source, copied in wrong:  # the provision and the wrong answer share the slip; the law and the gold don't
        assert "“predeceased”" not in source and source.split("---")[1] == SOURCE.split("---")[1]
        assert "not found" in sanshodhan.rejected(source, copied) and sanshodhan.rejected(source, good) is None
    heading = json.dumps([{"op": "SUBSTITUTE_NODE", "target": "s.5/heading", "block": "Survival."}])
    assert sanshodhan.rejected(SOURCE, heading) is None
    assert "needs a number and a heading" in sanshodhan.rejected(SOURCE, lessons.misplace(rng, SOURCE, heading))
    law = {f"section-00{n}.md": f"# {n}. {name}.\n\n- (1) The Board may make regulations for the purposes of this Act.\n"
           for n, name in ((1, "Powers of the Board"), (2, "Fees payable to officers"), (3, "Appeals"))}
    for source, output in lessons.headings(rng, law, 10):
        assert json.loads(output)[0]["target"].endswith("/heading") and "heading" in source
