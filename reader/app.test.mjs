// node --test reader/app.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { authors, hunks, parseRoute, route, versionAt } from "./app.js";

// The Preamble's real dates (the 42nd Amendment was enacted on 18 Dec 1976 and came into force on
// 3 Jan 1977), plus a later amendment whose commencement isn't known.
const law = { commits: [
  { enacted: "1949-11-26", in_force: "1950-01-26" },
  { enacted: "1976-12-18", in_force: "1977-01-03" },
  { enacted: "2023-08-11", in_force: null },
] };
const file = { versions: [{ commit: 0, text: "1950" }, { commit: 1, text: "1977" }, { commit: 2, text: "not notified" }] };
const text = (date, mode) => versionAt(law, file, date, mode)?.text ?? null;

test("as in force on a date", () => {
  assert.equal(text("1950-01-25"), null);
  assert.equal(text("1977-01-02"), "1950");
  assert.equal(text("1977-01-03"), "1977");
  assert.equal(text("2026-11-21"), "1977"); // an unknown commencement is never shown as in force
});

test("a rebuilt law's versions carry their own dates", () => { // publish/silver.py
  const old = { commits: [{ enacted: "1860-10-06", in_force: null, placed: "1860-10-06" }, { in_force: null, placed: "1951-01-01" }, { in_force: null, placed: null }] };
  const f = { versions: [{ commit: 0, text: "a", from: "1860-10-06" }, { commit: 1, text: "b", from: "1951-01-01" }, { commit: 2, text: "c", from: null }] };
  assert.deepEqual(["1860-10-05", "1900-01-01", "2026-01-01"].map((d) => versionAt(old, f, d)?.text), [undefined, "a", "b"]);
});

test("as published on a date", () => {
  assert.equal(text("1949-11-26", "enacted"), "1950");
  assert.equal(text("1976-12-20", "enacted"), "1977");
  assert.equal(text("2026-11-21", "enacted"), "not notified");
});

test("routes round-trip", () => {
  for (const h of [
    "#/constitution",
    "#/constitution/part-iii/article-015@2006-01-20",
    "#/constitution/preamble@1950-01-26..2026-11-21?published",
    "#/constitution/preamble?view=blame",
  ]) assert.equal(route(parseRoute(h)), h);
});

test("a date that isn't a date is dropped", () => {
  assert.equal(parseRoute('#/c/p@"><img src=x onerror=alert(1)>').date, null);
  assert.equal(parseRoute("#/c/p@%22%3E%3Cx%3E").date, null); // as location.hash gives it
  assert.equal(parseRoute('#/c/p@"><x>..2020-01-01').from, null);
  assert.equal(parseRoute('#/c/p@2020-01-01.."><x>').date, null);
});

const text13 = (n) => ["(1) The Chief shall hold office for a term of five years from the date he enters upon his office and shall not be eligible to be appointed again:", "(3) an oath", ...(n
  ? ["(5) The salaries shall be such as may be prescribed:", "  Provided that they shall not be varied:", "  Provided further that earlier appointees keep the old rules."]
  : ["(5) The salaries and allowances payable to—", "  (a) the Chief shall be the same as the Chief Election Commissioner;", "  (b) another shall be the same as an Election Commissioner:", "  Provided that any pension shall be deducted:"])];

test("a reworded line shows its words, a replaced passage is shown whole", () => {
  const after = text13(1);
  after[0] = after[0].replace("a term of five years from the date he enters upon his office", "such term as may be prescribed");
  const [first, same, last] = hunks(text13(0), after);
  assert.deepEqual(first.words.filter((p) => p.gone).map((p) => [p.gone.join(""), p.come.join("")]),
    [["a term of five years from the date he enters upon his office ", "such term as may be prescribed "]]);
  assert.deepEqual(same.same, ["(3) an oath"]);
  assert.equal(last.words, null);
  assert.deepEqual([last.gone.length, last.come.length, last.at], [4, 3, 2]);
});

test("a line added beside a reworded one is told apart from it", () => {
  const hs = hunks(["one two three four"], ["one two three five", "something else entirely new"]);
  assert.deepEqual(hs.map((h) => [h.gone.length, h.come.length, !!h.words]), [[1, 1, true], [0, 1, false]]);
});

test("each line of an earlier version keeps the commit that wrote it", () => {
  const f = { versions: [{ commit: 0, text: "a\n\nb\n" }, { commit: 1, text: "a\nB\nc" }, { commit: 2, text: null }, { commit: 3, text: "a" }], blame: [3] };
  assert.deepEqual(authors(f, 0), [0, 0]);
  assert.deepEqual(authors(f, 1), [0, 1, 1]);
  assert.deepEqual(authors(f, 2), []);
  assert.deepEqual(authors(f, 3), [3]);
});
