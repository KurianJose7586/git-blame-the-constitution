// node --test reader/quote.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { check, tokens } from "./quote.js";

const law = { law: "x", title: "X", commits: [
  { act: "X", enacted: "2005-06-15", in_force: "2005-10-12" },
  { act: "Y", enacted: "2023-08-11", in_force: "2025-11-13" },
  { act: "Z", enacted: "2026-01-01", in_force: null },
], files: [
  { path: "section-008.md", versions: [
    { commit: 0, text: "# 8. Exemption from disclosure.\n\n- (1) There shall be no obligation to give any citizen,—\n  - (i) cabinet papers of the Council;\n  - (j) information which relates to personal information the disclosure of which has no relationship to any public activity:\n  - *Provided that* it shall not be denied to any person.\n" },
    { commit: 1, text: "# 8. Exemption from disclosure.\n\n- (1) There shall be no obligation to give any citizen,—\n  - (i) cabinet papers of the Council;\n  - (j) information which relates to personal information;\n" }] },
  { path: "section-009.md", versions: [
    { commit: 0, text: "# 9. Officers.\n\n- The officer shall hold office for five years from the date of entry.\n" },
    { commit: 1, text: "# 9. Officers.\n\n- The officer shall, if fit and willing, hold office for five years from the date of entry.\n" },
    { commit: 2, text: "# 9. Officers.\n\n- The officer shall hold office during the pleasure of the President alone.\n" }] },
  { path: "section-010.md", versions: [
    { commit: 0, text: "# 10. Fees.\n\n- The fee for each request is payable in cash or by banker's cheque.\n" }, { commit: 1, text: null }] },
] };
const ask = (t, day = "2026-12-31") => { const r = check(t, [law], day); return [r.kind, r.file?.path.slice(8, 11), r.off]; };

test("today's words, however they were pasted", () => {
  for (const t of [
    "cabinet papers of the Council; (j) information which relates to personal information;",
    "CABINET PAPERS OF THE COUNCIL information which relates to per-\nsonal information", // no label, a word split over two lines
    "Section 8(1)(j) of the RTI Act says: information which relates to personal information",
    "1[(j) information which relates to personal information;]", // India Code's marks
    "There shall be no obligation … cabinet papers of the Council",
  ]) assert.deepEqual(ask(t), ["now", "008", 0], t);
});

test("words that have been replaced, cut or added to are old", () => {
  assert.deepEqual(ask("information the disclosure of which has no relationship to any public activity"), ["old", "008", 0]);
  assert.deepEqual(ask("The officer shall hold office for five years"), ["old", "009", 0]); // new words were put in the middle
  assert.deepEqual(ask("The fee for each request is payable in cash"), ["old", "010", 0]); // the section was removed
});

test("before the change took effect they were the law", () => {
  assert.deepEqual(ask("information the disclosure of which has no relationship to any public activity", "2025-11-12"), ["now", "008", 0]);
});

test("a misquote is not called old, and says how many words differ", () => {
  assert.deepEqual(ask("There shall be no duty to give any citizen cabinet papers of the Council"), ["now", "008", 2]); // duty for obligation
  assert.equal(ask("cabinet papers of the Council are open")[2], 2);
});

test("passed but not in effect", () => assert.deepEqual(ask("shall hold office during the pleasure of the President"), ["pending", "009", 0]));

test("not here, too short, too long", () => {
  assert.equal(ask("Whoever commits murder shall be punished with death or imprisonment for life")[0], "none");
  assert.equal(ask("personal information")[0], "short");
  assert.equal(ask("")[0], "short");
  assert.equal(ask("word ".repeat(601))[0], "long");
});

test("a word keeps the text it came from", () => assert.equal(tokens("(1) Don’t, sub-section").map((t) => t.raw).join(""), "(1) Don’t, sub-section"));

test("only a citation may stand before a quote unremarked", () => {
  for (const t of ["Section 8(1)(j) of the Right to Information Act, 2005 states that", "s. 8(1)", "Preamble of the Constitution of India:"])
    assert.deepEqual(ask(`${t} there shall be no obligation to give any citizen`), ["now", "008", 0], t);
  for (const t of ["Within 30 days", "Despite section 9", "Except as this Act says,", "No"])
    assert.ok(ask(`${t} there shall be no obligation to give any citizen`)[2] > 0, t);
});
