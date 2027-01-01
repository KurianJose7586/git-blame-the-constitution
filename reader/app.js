// The reader (KICKOFF.md, T6), built to design/language.md. Reads data/<law>.json (contract 4). All state lives
// in the URL hash, so every view is a permanent link: #/<law>/<file>@<date> to read, @<from>..<to> to compare,
// ?view=blame for the latest text with every change opened, and ?published to go by the date a change was passed.

import { began, check, ended } from "./quote.js";

export function versionAt(law, file, date, mode = "in_force") {
  let hit = null;
  for (const v of file.versions) {
    const d = mode === "in_force" ? began(law, v) : law.commits[v.commit][mode];
    if (d && d <= date) hit = v; // export.py guarantees in-force dates run in commit order
  }
  return hit;
}

export function parseRoute(hash) {
  const [path, query = ""] = decodeURIComponent(hash).replace(/^#\/?/, "").split("?");
  const [law = "", ...rest] = path.split("/");
  const [file = "", dates = ""] = rest.join("/").split("@");
  const day = (d) => (/^\d{4}-\d{2}-\d{2}$/.test(d) ? d : null); // anything else could carry markup
  const [from, date] = dates.includes("..") ? dates.split("..").map(day) : [null, day(dates)];
  const q = new URLSearchParams(query);
  const view = from ? "diff" : q.get("view") === "blame" ? "blame" : "read";
  return { law, file, date, from, view, mode: q.has("published") ? "enacted" : "in_force" };
}

export function route({ law, file, date, from, view, mode }) {
  let h = `#/${law}`;
  if (file) h += `/${file}`;
  if (view === "diff") h += `@${from}..${date}`;
  else if (date && view !== "blame") h += `@${date}`;
  const q = [view === "blame" && "view=blame", mode === "enacted" && "published"].filter(Boolean);
  return q.length ? `${h}?${q.join("&")}` : h;
}

// Comparing. Both levels (a provision's lines, a line's words) use the same longest-common-subsequence walk.
// chunks() returns runs of {same} or {gone, come}. ponytail: O(n·m) table, fine for a provision's length.
const key = (w) => w.trim();
export function chunks(a, b) {
  const n = a.length, m = b.length;
  const t = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
    t[i][j] = key(a[i]) === key(b[j]) ? t[i + 1][j + 1] + 1 : Math.max(t[i + 1][j], t[i][j + 1]);
  const out = [];
  const run = (kind) => (kind in (out.at(-1) ?? {}) ? out.at(-1) : (out.push(kind === "same" ? { same: [] } : { gone: [], come: [] }), out.at(-1)));
  for (let i = 0, j = 0; i < n || j < m;) {
    if (i < n && j < m && key(a[i]) === key(b[j])) { run("same").same.push(b[j++]); i++; }
    else if (j >= m || (i < n && t[i + 1][j] >= t[i][j + 1])) run("gone").gone.push(a[i++]);
    else run("gone").come.push(b[j++]);
  }
  return out;
}

// Word changes inside a line. One or two unchanged words between two changes are folded into the change:
// "of as five may years be" can't be read, "a term of five years → such term as may be" can.
export function wordDiff(a, b) {
  const parts = chunks(a.match(/\S+\s*/g) ?? [], b.match(/\S+\s*/g) ?? []), out = [];
  parts.forEach((p, i) => {
    const last = out.at(-1), folded = p.same && p.same.length < 3 && last && i < parts.length - 1;
    if (last?.gone && (p.gone || folded)) { last.gone.push(...(p.gone ?? p.same)); last.come.push(...(p.come ?? p.same)); }
    else out.push(p.same ? p : { gone: [...p.gone], come: [...p.come] });
  });
  return out;
}
const share = (d) => { // how much of the two lines survived, 0 to 1
  const kept = d.reduce((s, p) => s + (p.same?.length ?? 0), 0);
  return (2 * kept) / (d.reduce((s, p) => s + (p.gone?.length ?? 0) + (p.come?.length ?? 0), 0) + 2 * kept || 1);
};

// Two versions as {same: lines} and {gone, come, words} hunks. `words` holds the word changes when a line was
// reworded; it is null when the passage was replaced as a whole, which reads better as before and after.
export function hunks(before, after) {
  const out = [];
  let at = 0;
  const add = (gone, come, words = null) => { out.push({ gone, come, words, at }); at += come.length; };
  for (const h of chunks(before, after)) {
    if (h.same) { out.push({ same: h.same, at }); at += h.same.length; continue; }
    const pairs = [];
    let from = 0;
    h.gone.forEach((g, i) => {
      for (let j = from; j < h.come.length; j++) {
        const words = wordDiff(plain(g), plain(h.come[j]));
        if (share(words) >= 0.5) { pairs.push({ i, j, words }); from = j + 1; return; }
      }
    });
    if (!pairs.length || pairs.length < Math.min(h.gone.length, h.come.length)) { add(h.gone, h.come); continue; }
    let i = 0, j = 0; // one side is fully paired: reworded lines, with whole lines added or removed between them
    for (const p of [...pairs, { i: h.gone.length, j: h.come.length }]) {
      if (p.i > i || p.j > j) add(h.gone.slice(i, p.i), h.come.slice(j, p.j));
      if (p.words) add([h.gone[p.i]], [h.come[p.j]], p.words);
      i = p.i + 1; j = p.j + 1;
    }
  }
  return out;
}

export const lines = (text) => (text ?? "").split("\n").filter((l) => l.trim());

// Which commit wrote each line of version k. The export has git's own answer for the latest text; earlier
// versions are worked out here by carrying each unchanged line forward.
export function authors(file, k) {
  if (k === file.versions.length - 1 && file.blame?.length)
    return file.versions[k].text.split("\n").flatMap((l, n) => (l.trim() ? [file.blame[n]] : []));
  let old = [], who = [];
  for (const v of file.versions.slice(0, k + 1)) {
    const now = lines(v.text), next = [];
    let i = 0;
    for (const c of chunks(old, now)) {
      if (c.same) { next.push(...who.slice(i, i + c.same.length)); i += c.same.length; }
      else { next.push(...c.come.map(() => v.commit)); i += c.gone.length; }
    }
    [old, who] = [now, next];
  }
  return who;
}

const TODAY = new Date(Date.now() + 5.5 * 36e5).toISOString().slice(0, 10); // the date in India (UTC+5:30)
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const fmt = (d) => d
  ? new Date(d + "T00:00:00Z").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
  : "a date not known";
const shift = (d, days) => new Date(Date.parse(d) + days * 864e5).toISOString().slice(0, 10);
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const and = (xs) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs.at(-1)}`);

// Names. Headings in capitals ("RIGHT TO INFORMATION AND …") are shown in title case.
const SMALL = new Set("a an and as at by for in of on or the to".split(" "));
const caps = (s) => (/[a-z]/.test(s) ? s : s.toLowerCase().replace(/[a-z]+/g, (w, i) => (i && SMALL.has(w) ? w : w[0].toUpperCase() + w.slice(1)))
  .replace(/\b(Part|Chapter) ([ivxlc]+[a-z]?)\b/gi, (_, k, n) => `${k} ${n.toUpperCase()}`));
const actName = (c) => c.act.replace(/^Notification No\. (.+), dated (.+)$/, "Notification $1 of $2")
  .replace(/^The Constitution \((.+)\) Act, (\d{4})$/, "$1, $2").replace(/^The /, "");
const theAct = (c) => (c.instrument === "notification" || /^Act \d/.test(c.act) ? "" : "the ") + actName(c);
const id = (f) => f.path.slice(0, -3);
const latest = (f) => [...f.versions].reverse().find((v) => v.text)?.text ?? "";
function naming(f) { // "# 8. Exemption from disclosure." → {no: "8", kind: "section", title: "Exemption from disclosure"}
  const slug = id(f).split("/").pop(), first = latest(f).split("\n")[0];
  const m = first.match(/^# (?:(\d+[A-Z]*)\. )?(.*?)\.?$/);
  const title = m ? caps(m[2]) : slug[0].toUpperCase() + slug.slice(1).replace(/-/g, " ");
  return { no: m?.[1] ?? "", kind: slug.match(/^(article|section)-/)?.[1] ?? "", title };
}
const shortName = (f) => { const n = naming(f); return n.no && n.kind ? `${n.kind} ${n.no}` : n.title.replace(/^The /, "the "); };

const isOriginal = (law, i) => law.commits[i].act === law.commits[0].act;
const when = (c) => c.in_force ?? c.enacted ?? c.placed;
const year = (c) => when(c)?.slice(0, 4) ?? "?";
const took = (c) => (c.in_force ? `took effect ${fmt(c.in_force)}${c.retrospective ? " (backdated)" : ""}` : "not in effect yet");
// A rebuilt law's commits have `placed`, and often only one of the two dates.
const passedTook = (c) => "placed" in c && !(c.enacted && c.in_force) ? (c.in_force ? `T${took(c).slice(1)}.`
  : c.enacted ? `Passed ${fmt(c.enacted)}. Our source doesn't say when each section took effect.`
  : c.placed ? "Our source gives no exact date." : "It had not taken effect when our copy was made.") : `${c.instrument === "notification" ? "Issued" : "Passed"} ${fmt(c.enacted)}, ${c.enacted && c.enacted === c.in_force ? "took effect the same day" : took(c)}.`;
// The day before a change against the day it took effect; by the date passed if it isn't in effect yet.
const compareLink = (law, file, c) => {
  const v = file.versions.find((v) => law.commits[v.commit] === c), d = began(law, v) ?? when(c);
  return d && route({ law: law.law, file: id(file), view: "diff", from: shift(d, -1), date: d, mode: began(law, v) ? "in_force" : "enacted" });
};
// What a reader must know about a law rebuilt from a copy's footnotes, in a sentence or two.
const gone = (law) => `Repealed on ${longDate(law.ended.on)}. ${law.ended.by[0].toUpperCase()}${law.ended.by.slice(1)} replaced it.`;
const limits = (law) => `The newest change in our copy is from ${longDate(law.upto)}. Anything later is missing.${law.warn ? ` ${law.warn}` : ""}`;

// The law files use a small Markdown subset: "# heading", nested "- " lists for depth, "*emphasis*".
const inline = (s) => esc(s).replace(/\*(.+?)\*/g, "<em>$1</em>");
const parse = (l) => {
  const m = l.match(/^( *)- (.*)$/), body = m ? m[2] : l.replace(/^# /, "");
  const n = m && body.match(/^(\(\w+\)|\d+[A-Z]*\.) (.*)$/);
  return { depth: m ? m[1].length / 2 : 0, label: n?.[1] ?? "", text: n ? n[2] : body };
};
function plain(l) { const p = parse(l); return p.text.replace(/\*/g, ""); }
// A line with no label of its own (a proviso) hangs under the text of the labelled line before it.
function paras(ls, body = (l) => inline(parse(l).text)) {
  let depth = -1;
  return ls.map((l) => {
    const p = parse(l);
    if (p.label) depth = p.depth;
    return `<p${depth < 0 ? ' class="flat"' : ` style="--d:${depth}"`}>${p.label ? `<b>${esc(p.label)}</b>` : ""}${body(l)}</p>`;
  }).join("");
}
const marked = (h) => paras(h.come, () => h.words.map((p) => p.same ? esc(p.same.join(""))
  : `${p.gone.length ? `<del>${esc(p.gone.join("").trimEnd())}</del> ` : ""}${p.come.length ? `<ins>${esc(p.come.join("").trimEnd())}</ins> ` : ""}`).join(""));
const verb = (h) => (h.words ? "Words changed" : !h.gone.length ? "Added" : !h.come.length ? "Removed" : "Replaced");
const labelOf = (ls) => parse(ls[0]).label.replace(/\.$/, "") || (/^\W*Provided/.test(plain(ls[0])) ? "a proviso" : "a passage");

const cache = {};
const load = (law) => (cache[law] ??= fetch(`data/${encodeURIComponent(law)}.json`).then((r) => {
  if (!r.ok) throw new Error(`This site has no law called “${law}”.`);
  return r.json();
}).catch((e) => { delete cache[law]; throw e; }));

// One run of lines written by the same commit: the year on the spine, the text, and who wrote it.
function segments(law, file, k) {
  const ls = lines(file.versions[k].text), who = authors(file, k), out = [];
  ls.forEach((l, n) => {
    if (l.startsWith("# ")) return; // the page's title
    if (out.at(-1)?.c === who[n]) out.at(-1).lines.push(l);
    else out.push({ c: who[n], lines: [l] });
  });
  return out;
}
function wrote(law, file, s) { // the hunks of commit s.c that wrote this run
  const k = file.versions.findIndex((v) => v.commit === s.c);
  return hunks(lines(file.versions[k - 1]?.text), lines(file.versions[k]?.text)).filter((h) => h.come?.some((l) => s.lines.includes(l)));
}
const words = (h) => new Set(h.map(verb)).size === 1 ? verb(h[0]) : "Changed";
const said = (c) => `${c.text ? `<h3>${c.footnote ? "The footnote says" : c.section ? `Section ${esc(c.section)} says` : "The amending words"}</h3><blockquote>${esc(c.text)}</blockquote>` : ""}
  ${c.gazette ? `<p class="muted">${esc(c.gazette)}</p>` : ""}<p><a class="act" href="${esc(c.source)}">Source</a></p>`;

function segment(law, file, s, n, open) {
  const c = law.commits[s.c], amd = !isOriginal(law, s.c);
  if (!amd) return `<section class="seg" data-c="${s.c}"><div class="yr"><button class="y" type="button" aria-label="${year(c)}, original text. Show details">${year(c)}</button></div>
    <div class="tx law">${paras(s.lines)}</div></section>`;
  const hs = wrote(law, file, s), did = hs.length ? words(hs) : "Changed", link = compareLink(law, file, c);
  const was = hs.filter((h) => h.gone.length);
  return `<section class="seg amd" data-c="${s.c}" id="s${n}">
    <div class="yr"><button class="y" type="button" aria-expanded="${open}" aria-controls="m${n}" aria-label="${year(c)}, ${did.toLowerCase()}. Show details">${year(c)}</button></div>
    <div class="tx law">${paras(s.lines)}</div>
    <div class="side"><div class="why"><h3>${did} by ${esc(theAct(c))}</h3><p>${passedTook(c)}</p>
      <button class="act tog" type="button" aria-expanded="${open}" aria-controls="m${n}">${toggleText(open, was.length, c)}</button></div>
      <div class="said"${open ? "" : " hidden"}>${said(c)}</div></div>
    <div class="more" id="m${n}" data-was="${was.length}"${open ? "" : " hidden"}>${was.map((h) => h.words
      ? `<div class="pane is"><h3>What changed</h3><div class="law">${marked(h)}</div></div>`
      : `<div class="pane was"><h3>${c.in_force ? `Until ${fmt(shift(c.in_force, -1))} it said` : "It said"}</h3><div class="law">${paras(h.gone)}</div></div>`).join("")
      || `<p class="muted">There was nothing here before.</p>`}
      ${link ? `<p><a class="act" href="${esc(link)}">See the whole ${esc(naming(file).kind || "text")} before and after</a></p>` : ""}</div></section>`;
}
const toggleText = (open, was, c) => (open ? "Close" : was ? "What it said before" : c.footnote ? "The footnote" : "The amending words");

function wire(app, law) { // tapping a passage, its year or its link shows who wrote it, and keeps that on screen
  const show = (el) => el.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" });
  const toggle = (seg, open) => {
    const more = seg.querySelector(".more");
    seg.querySelector(".said").hidden = more.hidden = !(open ?? more.hidden);
    seg.querySelectorAll("[aria-expanded]").forEach((b) => b.setAttribute("aria-expanded", !more.hidden));
    seg.querySelector(".tog").textContent = toggleText(!more.hidden, +more.dataset.was, law.commits[seg.dataset.c]);
    if (!more.hidden) show(seg.querySelector(".why"));
  };
  const original = (seg, p) => {
    const c = law.commits[seg.dataset.c], was = p.nextElementSibling;
    app.querySelectorAll(".orig").forEach((e) => e.remove());
    if (was?.className === "orig") return;
    p.insertAdjacentHTML("afterend", `<div class="orig" role="status"><b>Original text.</b> Part of ${esc(c.act)}. ${passedTook(c)}${law.rebuilt ? " Our copy notes no change here." : ""} <a href="${esc(c.source)}">Source</a></div>`);
    show(p.nextElementSibling);
  };
  app.querySelectorAll(".seg[data-c]").forEach((seg) => {
    const amd = seg.classList.contains("amd"), ps = [...seg.querySelectorAll(".tx p")];
    seg.querySelector(".tx").onclick = (e) => {
      const p = e.target.closest(".tx p");
      if (!p || getSelection().toString()) return;
      amd ? toggle(seg) : original(seg, p);
    };
    const y = seg.querySelector(".y");
    // The year stays in view down a long passage, so its note goes under the paragraph level with it.
    y.onclick = () => (amd ? toggle(seg) : original(seg, ps.find((p) => p.getBoundingClientRect().bottom > y.getBoundingClientRect().top) ?? ps.at(-1)));
    if (amd) seg.querySelector(".tog").onclick = () => toggle(seg);
  });
  app.querySelectorAll("[data-jump]").forEach((b) => {
    b.onclick = () => {
      const seg = $(`#s${b.dataset.jump}`);
      toggle(seg, true);
      seg.scrollIntoView({ block: "start" });
      seg.querySelector(".y").focus({ preventScroll: true });
    };
  });
}

// ---------------------------------------------------------------- pages

// "Is this still the law?" What a pasted quote's best fit (quote.js) means, in the site's words.
const longDate = (d) => new Date(d + "T00:00:00Z").toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
const named = (f) => shortName(f).replace(/^Preamble$/, "the Preamble");
const where = (r) => `${named(r.file)} of ${r.law.law === "constitution" ? "the Constitution" : `the ${r.law.title.replace(/^The /, "")}`}`;
const placeLink = (r, text, extra = {}) => `<a href="${esc(route({ law: r.law.law, file: id(r.file), ...extra }))}">${text}</a>`;
const covers = (laws) => and(laws.map((law) => { // a law with only a few provisions here says which
  const fs = law.files.filter((f) => !f.path.endsWith("/README.md"));
  return fs.length < 5 ? `${and(fs.map(named))} of ${law.law === "constitution" ? "the Constitution" : `the ${law.title.replace(/^The /, "")}`}` : `the ${law.title.replace(/^The /, "")}`;
}));
const asQuoted = (r) => `${r.before.length ? `<del>${esc(r.before.map((t) => t.raw).join("").trimEnd())}</del> ` : ""}${r.ops.map((o) => (!o.t ? `<del>${esc(o.q.raw.trimEnd())}</del> ` : !o.q ? `<ins>${esc(o.t.raw.trimEnd())}</ins> ` : esc(o.t.raw))).join("")}${r.after.length ? ` <del>${esc(r.after.map((t) => t.raw).join("").trimEnd())}</del>` : ""}`;

function verdict(r, laws) {
  const box = (y, amd, body) => `<div class="seg${amd ? " amd" : ""}"><div class="yr"><span>${y}</span></div><div class="ans">${body}</div></div>`;
  if (r.kind === "short") return box("?", false, `<h2>Paste a few more words.</h2><p>It takes at least ${r.min} words to find the right line.</p>`);
  if (r.kind === "long") return box("?", false, `<h2>That's a lot of law.</h2><p>Paste up to ${r.max} words at a time, about one section.</p>`);
  if (r.kind === "none") return box("?", false, `<h2>Not found here.</h2><p>That doesn't mean it isn't the law. This site only has ${laws.length > 5 ? `${laws.length} laws` : esc(covers(laws))} so far.</p>`);
  const { law, file } = r, vs = file.versions, ls = lines(vs[r.k].text), mine = [...r.lines].sort((a, b) => a - b).map((n) => ls[n]);
  const also = r.also.length ? `<p class="muted">The same words ${r.also.length > 1 ? "are also in" : r.also[0].kind === "now" ? "are also in" : "were also in"} ${and(r.also.map((a) => placeLink(a, esc(where(a))) + (a.kind === "old" ? " until it changed" : ended(a.law, TODAY) ? " (repealed)" : "")))}.</p>` : "";
  const differ = `${plural(r.off, "word")} ${r.off === 1 ? "differs" : "differ"}`;
  const check = `<div class="pane is"><h3>Your text, corrected</h3><p class="quote">${asQuoted(r)}</p></div><p class="muted">Struck-out words are yours but not the law's. Underlined words are missing from yours.</p>`;
  const over = ended(law, TODAY), limit = law.rebuilt ? `<p class="muted">${over ? esc(gone(law)) : `${esc(limits(law))} <a href="${esc(law.official)}">Our source</a>`}</p>` : "";
  if (r.kind === "old") {
    const c = law.commits[vs[r.next].commit], d = began(law, vs[r.next]), now = lines(vs[r.today].text), day = c.in_force || !("placed" in c) ? `on ${longDate(d)}` : `in or around ${year(c)}`;
    const hs = hunks(ls, now).filter((h) => h.gone?.some((l) => mine.includes(l)));
    const later = r.next === r.today ? "" : `<p>It has changed again since, most recently in ${began(law, vs[r.today]).slice(0, 4)}. What you see below is ${law.rebuilt ? "the newest text we have" : "today's text"}.</p>`;
    return box(year(c), true, `<h2>No. This changed ${day}${over ? ", and the whole Act has since been repealed" : ""}.</h2>
      <p>It was in ${placeLink(r, esc(where(r)), { view: "blame" })}, changed by ${esc(theAct(c))}. ${passedTook(c)}</p>${later}${limit}
      ${hs.map((h) => (h.words ? `<div class="pane is"><h3>What changed</h3><div class="law">${marked(h)}</div></div>`
        : `<div class="cols"><div class="pane was"><h3>Until ${fmt(shift(d, -1))}</h3><div class="law">${paras(h.gone)}</div></div>
        <div class="pane is"><h3>${over ? "When it was repealed" : law.rebuilt ? "The newest text we have" : "The law now"}</h3><div class="law">${h.come.length ? paras(h.come) : `<p class="flat">Removed. Nothing replaced it.</p>`}</div></div></div>`)).join("")}
      ${r.off ? `<p class="muted">Your copy isn't exact either: ${differ} from the earlier text.</p>` : ""}${also}
      <p class="acts"><a class="act" href="${esc(compareLink(law, file, c))}">See the whole ${esc(naming(file).kind || "text")} before and after</a> <a class="act" href="${esc(c.source)}">Source</a></p>`);
  }
  if (r.kind === "pending") {
    const c = law.commits[vs[r.k].commit];
    return box("–", false, `<h2>Not yet. This is passed, but not in effect.</h2><p>It's in ${placeLink(r, esc(where(r)), { date: c.enacted, mode: "enacted" })}, by ${esc(theAct(c))}. ${passedTook(c)}</p>${r.off ? check : ""}${also}`);
  }
  const who = authors(file, r.k), by = [...new Set([...r.lines].map((n) => who[n]))].sort((a, b) => a - b).at(-1), c = law.commits[by], amd = !isOriginal(law, by);
  return box(year(c), amd, `<h2>${r.off ? `Almost. ${differ[0].toUpperCase()}${differ.slice(1)} from ${law.rebuilt ? "our copy" : "today's law"}.` : over ? "Not any more. The whole Act was repealed." : law.rebuilt ? "Yes, as far as our copy goes." : "Yes. These words are in the law today."}</h2>
    <p>${r.off ? "The closest match is in" : "They're in"} ${placeLink(r, esc(where(r)), amd ? { view: "blame" } : {})}. ${amd ? "" : law.rebuilt ? "Our copy notes no change to them." : `${c.in_force ? `In effect since ${fmt(c.in_force)}` : "Part of the original text"}, and not changed since.`}</p>
    ${amd ? `<p><b>Be careful with older copies.</b> The passage was last changed ${c.in_force ? `on ${longDate(c.in_force)}` : `in or around ${year(c)}`} by ${esc(theAct(c))}, so the words around yours may differ.</p>` : ""}${limit}
    ${r.off ? check : ""}${also}
    <p class="acts">${placeLink(r, `Read ${esc(shortName(file))}`, {}).replace("<a ", '<a class="act" ')} <a class="act" href="${esc(c.source)}">Source</a></p>`);
}

// Real old wording to try, taken from the data itself.
const TRY = [["constitution", "preamble", /./, "The Preamble of 1950"], ["rti-act", "chapter-ii/section-008", /personal information/, "Section 8 from an old RTI guide"], ["rti-act", "chapter-iii/section-013", /Chief Information Commissioner shall hold office/, "How long the RTI chief serves"]];
function wireCheck(names) {
  const box = $("#q"), out = $("#ans");
  let turn = 0;
  const run = async (scroll) => {
    const mine = ++turn, text = box.value;
    if (text.trim() && names.length > 5) out.innerHTML = `<p class="muted">Reading ${names.length} laws…</p>`;
    let html = "";
    if (text.trim()) try {
      const laws = await Promise.all(names.map(load)); // ponytail: every law on the first check (4 MB zipped); an index of phrases if that grows
      await new Promise((r) => setTimeout(r)); // let the line above be drawn
      html = verdict(check(text, laws, TODAY), laws);
    } catch { html = `<p class="error">The laws didn't load. Check your connection and try again.</p>`; }
    if (mine !== turn) return;
    out.innerHTML = html;
    if (scroll && out.innerHTML) out.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" });
  };
  $("#ask").onsubmit = (e) => { e.preventDefault(); run(true); };
  box.onpaste = () => setTimeout(() => run(true)); // after the pasted text is in the box
  box.oninput = () => { if (!box.value.trim()) run(); };
  $("#try").innerHTML = TRY.flatMap(([l, , , label], n) => (names.includes(l) ? [`<button type="button" class="act" data-n="${n}">${esc(label)}</button>`] : [])).join("");
  $("#try").onclick = async (e) => {
    const [l, f, has] = TRY[e.target.dataset?.n] ?? [];
    if (!l) return;
    const v = (await load(l)).files.find((x) => id(x) === f)?.versions[0];
    const line = lines(v?.text).filter((x) => !x.startsWith("# ") && has.test(x)).map((x) => `${parse(x).label} ${plain(x)}`.trim());
    if (line.length) { box.value = l === "constitution" ? line.join("\n") : line[0]; run(true); }
  };
}

async function home(app) {
  const r = await fetch("data/laws.json");
  if (!r.ok) throw new Error("No laws exported yet. Run publish/export.py.");
  const laws = (await r.json()).map((l) => ({ ...l, y: l.law === "constitution" ? "1950" : l.title.match(/\d{4}$/)?.[0] ?? "" })).sort((a, b) => a.y - b.y);
  app.innerHTML = `<div class="w hd"><h1>Is this still the law?</h1>
      <p class="lede">Laws get rewritten a few words at a time, and old copies stay around. Paste a line to see if it still says that.</p></div>
    <form class="band" id="ask"><div class="w quotebox"><label for="q">A line from the law</label>
      <textarea id="q" rows="4" maxlength="20000" placeholder="From a PDF, a textbook, a notice…"></textarea>
      <button class="go">Check it</button><p class="state">Your text stays on this device.</p></div></form>
    <div class="w tryit"><span>Or try an old one:</span><span id="try"></span></div>
    <div class="w spine" id="ans" aria-live="polite"></div>
    <section class="w sec"><h2>Or read the law as it stood on any day</h2><p class="lede" style="margin-top:0">See who changed each line, when it took effect, and what it said before.</p></section>
    <nav class="w spine laws" aria-label="Laws">${laws.map((l) => `<div class="seg"><div class="yr"><span>${l.y}</span></div><a href="#/${esc(l.law)}">${esc(l.title)}</a><small id="has-${esc(l.law)}">${l.ended?.on <= TODAY ? `Repealed on ${longDate(l.ended.on)}` : l.upto ? `Changes up to ${longDate(l.upto)}` : ""}</small></div>`).join("")}</nav>
    <div id="eg"></div>
    <section class="w sec"><h2>Every change has two dates</h2><div class="pair">
      <p><b>Passed</b> is the day the President signed the amending Act, or the government issued the notification.</p>
      <p><b>Took effect</b> is the day the new words began to apply. That can be years later, or an earlier day if the change was backdated.</p></div></section>`;
  wireCheck(laws.map((l) => l.law));
  for (const l of laws) if (l.only) load(l.law).then((law) => { const el = $(`#has-${l.law}`); if (el) el.textContent = `Only ${and(law.files.map(named))} so far`; });
  // One real change, drawn by the same code as the section pages.
  const law = laws.some((l) => l.law === "rti-act") && await load("rti-act");
  if (!law) return;
  const file = law.files.find((f) => id(f) === "chapter-ii/section-008");
  const segs = file ? segments(law, file, file.versions.length - 1) : [], n = segs.findIndex((s) => !isOriginal(law, s.c));
  if (n < 0 || !$("#eg")) return;
  $("#eg").innerHTML = `<section class="w sec"><h2>How to read a page</h2><p class="lede" style="margin-top:0">The column shows the year each passage was written. Bright yellow means it changed after the law was first passed. This one is from section 8 of the Right to Information Act, which lists what the government may refuse to tell you. Clauses (a) to (i) are left out here.</p></section>
    <div class="w spine" style="margin-top:24px">${n ? segment(law, file, { ...segs[0], lines: segs[0].lines.slice(0, 1) }, 0) : ""}${segment(law, file, segs[n], n, true)}</div>
    <p class="w"><a class="act" href="#/rti-act/chapter-ii/section-008">Read all of section 8</a></p>`;
  wire($("#eg"), law);
}

function contents(app, law) {
  const groups = new Map();
  for (const f of law.files) {
    const folder = f.path.includes("/") ? f.path.slice(0, f.path.lastIndexOf("/")) : f.path.startsWith("schedule") ? "~" : "";
    if (!groups.has(folder)) groups.set(folder, { title: folder === "~" ? "Schedules" : "", files: [] });
    if (f.path.endsWith("/README.md")) groups.get(folder).title = lines(latest(f)).map((l) => caps(l.replace(/^# /, ""))).join(". ");
    else groups.get(folder).files.push(f);
  }
  if (groups.has("first-schedule")) groups.get("first-schedule").title = "The First Schedule"; // the Civil Procedure Code's Orders
  groups.get("~")?.files.sort((a, b) => a.path.localeCompare(b.path, "en", { numeric: true }));
  // Parts in the order of their first provision ("part-ix" isn't before "part-v"); a Part before its Chapters; Schedules last.
  const place = (folder) => (folder === "" ? -1 : folder === "~" ? 1e6 : Math.min(9e5, ...law.files.filter((f) => f.path.startsWith(`${folder}/`)).map((f) => +(f.path.match(/(?:article|section)-(\d+)/)?.[1] ?? 9e5))));
  const sorted = [...groups].map(([k, g]) => [place(k), k, g]).sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : 1)).map(([, , g]) => g);
  const files = [...groups.values()].flatMap((g) => g.files);
  const changes = (f) => f.versions.filter((v) => !isOriginal(law, v.commit)).length;
  const row = (f) => {
    const { no, title } = naming(f), n = changes(f), gone = f.versions.at(-1).text === null;
    return `<li><a href="${esc(route({ law: law.law, file: id(f) }))}"><b>${esc(no)}</b><span class="n">${esc(title)}</span>${n ? `<small>${gone ? "Removed" : `Changed ${n === 1 ? "once" : `${n} times`}`}</small>` : ""}</a></li>`;
  };
  const block = (fs) => { // runs of provisions last written in the same year share one cell of the spine
    const runs = [];
    for (const f of fs) {
      const c = law.commits[f.versions.at(-1).commit], y = year(c), amd = changes(f) > 0;
      if (runs.at(-1)?.y === y && runs.at(-1).amd === amd) runs.at(-1).fs.push(f);
      else runs.push({ y, amd, fs: [f] });
    }
    return runs.map((r) => `<div class="seg${r.amd ? " amd" : ""}"><div class="yr"><span>${r.y}</span></div><ul class="rows">${r.fs.map(row).join("")}</ul></div>`).join("");
  };
  const acts = new Map(); // an amending Act is one entry, however many commits it took
  law.commits.forEach((c, i) => {
    if (isOriginal(law, i)) return;
    if (!acts.has(c.act)) acts.set(c.act, { c, is: [] });
    acts.get(c.act).is.push(i);
  });
  const newest = [...acts.values()].sort((a, b) => (b.c.in_force ?? b.c.placed ?? "9999").localeCompare(a.c.in_force ?? a.c.placed ?? "9999"));
  const changed = files.filter(changes).length;
  app.innerHTML = `<div class="w hd"><h1>${esc(law.title)}</h1>
      <p class="lede">${changed ? `${changed} of its ${plural(files.length, "part")} on this site ${changed === 1 ? "has" : "have"} changed since ${year(law.commits[0])}. The bright years mark them.` : `Nothing here has changed since ${year(law.commits[0])}.`}</p>${law.rebuilt ? `
      ${ended(law, TODAY) ? `<p class="note"><b>${esc(gone(law))}</b> We keep it here because older cases still use it.</p>` : ""}
      <p class="note">We worked this history out from the footnotes in <a href="${esc(law.official)}">one printed copy</a>, and nobody has checked it all against the Gazette. ${esc(limits(law))}${law.gaps ? " Where the footnotes don't give the old wording, you'll see “[earlier words not recorded]”." : ""}</p>` : ""}
      ${newest.length ? `<p class="acts"><button class="act" id="to-changes" type="button">Go to the ${plural(newest.length, "amendment")}</button></p>` : ""}</div>
    <div class="w spine">${sorted.map((g) => `<section class="group">${g.title ? `<h2>${esc(g.title)}</h2>` : ""}${block(g.files)}</section>`).join("")}</div>
    ${newest.length ? `<section class="w spine group" id="changes" tabindex="-1"><h2>Every amendment, newest first</h2>
      ${newest.map(({ c, is }) => `<div class="seg amd"><div class="yr"><span>${year(c)}</span></div><div class="ev"><h3>${esc(actName(c))}</h3><p class="muted">${passedTook(c)}</p>
        <p class="acts">${is.flatMap((i) => law.files.filter((f) => f.versions.some((v) => v.commit === i)).map((f) => {
          const href = compareLink(law, f, law.commits[i]) || route({ law: law.law, file: id(f) });
          return `<a class="act" href="${esc(href)}">What it changed in ${esc(shortName(f))}</a>`;
        })).join("")}</p></div></div>`).join("")}</section>` : ""}`;
  if (newest.length) $("#to-changes").onclick = () => { $("#changes").scrollIntoView(); $("#changes").focus({ preventScroll: true }); };
}

function header(law, file, acts) {
  const { no, kind, title } = naming(file);
  return `<div class="w hd"><p class="up"><a href="#/${esc(law.law)}">${esc(law.title)}</a>${no && kind ? `, ${kind} ${esc(no)}` : ""}</p>
    <h1>${esc(title)}</h1><p class="acts">${acts}</p></div>`;
}
const modes = (r, law) => law.rebuilt ? "<span>in effect on</span>" : `<select id="mode" aria-label="Which date counts"><option value="in_force">in effect on</option><option value="enacted"${r.mode === "enacted" ? " selected" : ""}>passed by</option></select>`;

function read(app, law, file, r) {
  const every = r.view === "blame", date = r.date || TODAY;
  const v = every ? file.versions.at(-1) : versionAt(law, file, date, r.mode); // ?view=blame is the latest text passed
  const k = file.versions.indexOf(v), c = v && law.commits[v.commit], first = law.commits[file.versions[0].commit];
  const start = began(law, file.versions[0]) ?? when(first);
  const to = (d, mode = r.mode) => route({ law: law.law, file: id(file), view: "read", date: d, mode });
  const segs = v?.text ? segments(law, file, k) : [], amended = segs.map((s, n) => [s, n]).filter(([s]) => !isOriginal(law, s.c));
  const of = (x) => (r.mode === "in_force" ? began(law, x) : law.commits[x.commit].enacted), dated = file.versions.filter(of);
  const now = every ? "The latest text, " : date === TODAY ? (ended(law, TODAY) ? "The text when it was repealed, " : law.rebuilt ? "The newest text we have, " : "Today’s text, ") : `The text on ${fmt(date)}, `;
  const status = !v
    ? r.mode === "in_force" && versionAt(law, file, date, "enacted")
      ? `<b>Passed, but not in effect on ${fmt(date)}.</b> <a href="${esc(to(date, "enacted"))}">Read it as passed</a>`
      : `<b>This did not exist on ${fmt(date)}.</b> ${start ? `<a href="${esc(route({ ...r, view: "read", date: start }))}">Go to the first version</a>` : ""}`
    : !v.text ? `<b>Removed</b> by ${esc(theAct(c))}. ${passedTook(c)}`
    : isOriginal(law, v.commit) ? `<b>${now}the original text.</b> ${passedTook(c)}`
    : `<b>${now}as last changed by ${esc(theAct(c))}.</b> ${passedTook(c)}`;
  app.innerHTML = header(law, file, `
      ${amended.length ? `<a class="act" href="${esc(route({ ...r, view: every ? "read" : "blame", date: every ? null : r.date }))}">${every ? "Close changes" : "Open changes"}</a>` : ""}
      <a class="act" href="${esc(route({ ...r, view: "diff", from: start ?? TODAY, date }))}">Compare two dates</a>
      <button class="act" id="cite" type="button">Copy link</button>`) + `
    <div class="band"><div class="w">
      <div class="ask"><span>The law</span>${modes(r, law)}<input type="date" id="date" aria-label="Date" value="${esc(date)}" max="${TODAY}">${date === TODAY ? "" : `<a class="act" href="${esc(to(null))}">Go to today</a>`}</div>
      <nav class="vers" aria-label="Versions of this text">${dated.map((x, i) => {
        const end = dated[i + 1] ? of(dated[i + 1]) : TODAY, amd = !isOriginal(law, x.commit);
        return `<a href="${esc(to(of(x)))}" class="${amd ? "amd" : ""}" style="--days:${Math.max(1, Math.round((Date.parse(end) - Date.parse(of(x))) / 864e5))}"${x === v ? ' aria-current="true"' : ""} aria-label="From ${"placed" in law.commits[x.commit] && !law.commits[x.commit].in_force ? of(x).slice(0, 4) : fmt(of(x))}, ${amd ? `changed by ${esc(actName(law.commits[x.commit]))}` : "the original text"}">${of(x).slice(0, 4)}</a>`;
      }).join("")}${r.mode === "in_force" && dated.length < file.versions.length ? `<a class="wait amd" href="${esc(to(TODAY, "enacted"))}">Not in effect yet</a>` : ""}</nav>
      <p class="state">${status}${law.rebuilt && date > law.upto ? ` ${esc(ended(law, date) ? gone(law) : limits(law))}` : ""}</p></div></div>
    ${amended.length ? `<div class="w jump"><span>Changed since ${year(first)}:</span>${amended.map(([s, n]) => `<button type="button" data-jump="${n}">${esc(labelOf(s.lines))}</button>`).join("")}</div>` : ""}
    <div class="w spine">${segs.map((s, n) => segment(law, file, s, n, every)).join("")}</div>`;
  wire(app, law);
  $("#date").onchange = (e) => e.target.value && go(to(e.target.value));
  if ($("#mode")) $("#mode").onchange = (e) => go(to(date, e.target.value));
  $("#cite").onclick = (e) => navigator.clipboard.writeText(location.href.split("#")[0] + (every ? location.hash : to(date)))
    .then(() => { e.target.textContent = "Link copied"; }, () => { e.target.textContent = "Couldn't copy. Use the address bar"; });
}

function compare(app, law, file, r) {
  r = { ...r, date: r.date || TODAY }; // "@1950-01-26.." compares with today
  const [va, vb] = [r.from, r.date].map((d) => versionAt(law, file, d, r.mode));
  const [ka, kb] = [va, vb].map((v) => file.versions.indexOf(v));
  const hs = hunks(lines(va?.text), lines(vb?.text)), who = vb?.text ? authors(file, kb) : [];
  const by = (h) => { // the commit that wrote the new lines, or the first one to drop the old
    if (h.come.length && kb >= ka) return who[h.at];
    return file.versions.slice(ka + 1, kb + 1).find((v) => !lines(v.text).includes(h.gone[0]))?.commit;
  };
  const changed = hs.filter((h) => !h.same), day = (d) => (d === TODAY ? `${fmt(d)}, today` : fmt(d));
  const wc = (ls) => plural(ls.reduce((n, l) => n + (plain(l).match(/\S+/g)?.length ?? 0), 0), "word");
  const body = (ls) => ls.filter((l) => !l.startsWith("# ")), label = (l) => parse(l).label;
  const rows = hs.map((h) => {
    if (h.same) {
      const ls = body(h.same), top = Math.min(...ls.filter(label).map((l) => parse(l).depth)), tops = ls.filter((l) => parse(l).depth === top).map(label).filter(Boolean);
      return ls.length ? `<div class="seg"><div class="yr"></div><details class="same"><summary>${tops.length ? esc(tops.length > 3 ? `${tops[0]} to ${tops.at(-1)}` : and(tops)) : plural(ls.length, "paragraph")}: no change</summary><div class="law">${paras(ls)}</div></details></div>` : "";
    }
    const i = by(h), c = i === undefined ? null : law.commits[i], amd = i !== undefined && !isOriginal(law, i);
    const pane = (cls, d, ls, none) => `<div class="pane ${cls}"><h3>${day(d)}${ls.length ? ` <span class="muted">${wc(ls)}</span>` : ""}</h3>${ls.length ? `<div class="law">${paras(ls)}</div>` : `<p class="muted">${none}</p>`}</div>`;
    return `<div class="seg amd"><div class="yr"><span>${c ? year(c) : ""}</span></div><div class="cmp">
      <h3>${esc([label((h.come.length ? h.come : h.gone)[0]), verb(h)].filter(Boolean).join(" "))}${amd ? ` by ${esc(theAct(c))}` : ""}</h3>
      <div class="cols${h.words ? " one" : ""}">${h.words ? `<div class="pane is"><div class="law">${marked(h)}</div></div>`
        : pane("was", r.from, h.gone, "Nothing here yet") + pane("is", r.date, h.come, "Nothing here now")}</div>
      ${c ? `<p class="by muted">${passedTook(c)}</p>` : ""}${amd && c.text ? `<details><summary>${c.footnote ? "The footnote" : "The amending words"}</summary>${said(c)}</details>` : ""}</div></div>`;
  }).join("");
  app.innerHTML = header(law, file, `<a class="act" href="${esc(route({ law: law.law, file: id(file), view: "read", date: r.date === TODAY ? null : r.date, mode: r.mode }))}">Read the full text</a>`) + `
    <div class="band"><div class="w"><div class="ask"><span>Compare the law</span>${modes(r, law)}<input type="date" id="from" aria-label="Earlier date" value="${esc(r.from)}" max="${TODAY}"><span>with</span><input type="date" id="to" aria-label="Later date" value="${esc(r.date)}" max="${TODAY}"></div>
      <p class="state"><b>${changed.length ? `${plural(changed.length, "passage")} differ${changed.length === 1 ? "s" : ""}.` : va || vb ? "The text is the same on both dates." : "There was no text on either date."}</b>${changed.some((h) => h.words) ? " Struck-out words were removed and underlined words were added." : ""}</p></div></div>
    <div class="w spine">${rows}</div>`;
  if ($("#mode")) $("#mode").onchange = (e) => go(route({ ...r, mode: e.target.value }));
  $("#from").onchange = (e) => e.target.value && go(route({ ...r, from: e.target.value }));
  $("#to").onchange = (e) => e.target.value && go(route({ ...r, date: e.target.value }));
}

async function render() {
  const app = $("#app");
  const focused = document.activeElement?.id;
  try {
    const r = parseRoute(location.hash); // throws on a malformed escape such as "%E0"
    if (!r.law) {
      document.title = "git blame the Constitution";
      $("#official").href = "https://www.indiacode.gov.in";
      return await home(app);
    }
    const law = await load(r.law);
    $("#official").href = law.official;
    if (!r.file) {
      document.title = law.title;
      return contents(app, law);
    }
    const file = law.files.find((f) => id(f) === r.file);
    if (!file) throw new Error(`${law.title} has nothing at “${r.file}”.`);
    document.title = `${naming(file).title} · ${law.title}`;
    ({ read, blame: read, diff: compare })[r.view](app, law, file, r);
  } catch (e) {
    app.innerHTML = `<p class="w error">${esc(e.message)} <a href="#/">See all the laws</a></p>`;
  } finally {
    if (focused) document.getElementById(focused)?.focus();
  }
}

function go(hash) {
  history.replaceState(null, "", hash);
  render();
}

if (typeof document !== "undefined") {
  // A followed link opens at the top; Back returns to where the reader was; changing the date stays put.
  const seen = {}, page = (h) => h.split(/[@?]/)[0];
  let at = location.hash, followed = false;
  addEventListener("click", (e) => {
    if (e.target.closest?.('a[href^="#"]')) { seen[location.hash] = scrollY; followed = true; }
  });
  addEventListener("hashchange", async () => {
    const same = page(at) === page(location.hash), y = followed ? 0 : seen[location.hash] ?? 0;
    at = location.hash; followed = false;
    await render();
    if (!same) scrollTo(0, y);
  });
  render();
}
