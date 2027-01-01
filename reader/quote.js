// "Is this still the law?" Finds a pasted quote in every version of every provision, and says whether the version
// it fits best is today's. Runs in the reader's browser: the pasted text is never sent anywhere.

// The day a version is read from. A rebuilt law (publish/silver.py) gives each version its own; otherwise it's its commit's.
export const began = (law, v) => v.from ?? law.commits[v.commit].in_force;
export const ended = (law, day) => !!law.ended && law.ended.on <= day;

// Words, compared without case, punctuation or hyphens, each keeping the text it came from. "…" marks an omission.
const WORD = /\u2026|\.{3,}|[\p{L}\p{N}]+(?:['’][\p{L}]+|[-‐‑]\s*[\p{L}\p{N}]+)*/gu;
export function tokens(text) {
  const s = text.normalize("NFKC").replace(/\u00ad/g, ""), ms = [...s.matchAll(WORD)];
  return ms.map((m, i) => {
    const open = i === 0 && /[("“]$/.test(s.slice(0, m.index)) ? 1 : 0;
    return { w: m[0].toLowerCase().replace(/[^\p{L}\p{N}]/gu, ""), raw: s.slice(m.index - open, ms[i + 1]?.index) };
  });
}
// Pasted from India Code, amended words come as "1[(j) information …]". The marks aren't the law's.
const clean = (t) => t.replace(/\b\d{1,3}\[/g, " ").replace(/[[\]]/g, " ").replace(/\*{3,}/g, " ");

// A version's words. Titles and labels such as "(j)" may be left out of a quote, so skipping them is free.
const cache = new WeakMap();
const grams = (ws) => new Set(ws.slice(2).map((w, i) => `${ws[i]} ${ws[i + 1]} ${w}`));
function version(v) {
  if (!cache.has(v)) {
    const ts = (v.text ?? "").replaceAll("[earlier words not recorded]", "").split("\n").filter((l) => l.trim()).flatMap((l, line) => {
      const body = l.replace(/^ *- |^# /, ""), label = body.match(/^(\(\w+\)|\d+[A-Z]*\.) /)?.[1];
      return tokens(body.replace(/\*/g, "")).map((t, i) => ({ ...t, line, free: l.startsWith("# ") || (!!label && i === 0) }));
    });
    cache.set(v, { ts, grams: grams(ts.filter((t) => !t.free).map((t) => t.w)) });
  }
  return cache.get(v);
}

// A version as one plain string of the same words, for a quick look before version() reads it word by word.
// Most lines are the same in every version, so each is made plain once.
const plains = new Map(), flats = new WeakMap();
function plain(l) {
  if (!plains.has(l)) plains.set(l, l.replace("[earlier words not recorded]", "").toLowerCase()
    .replace(/^ *- (?:(?:\(\w+\)|\d+[a-z]*\.) )?/, "").replace(/[*\u00ad]/g, "")
    .replace(/([\p{L}\p{N}])(?:[-‐‑]\s*|['’])(?=[\p{L}\p{N}])/gu, "$1").replace(/[^\p{L}\p{N}]+/gu, " ").trim());
  return plains.get(l);
}
const flat = (v) => flats.get(v) ?? (flats.set(v, (v.text ?? "").split("\n").map(plain).filter(Boolean).join(" ")), flats.get(v));

// The best local alignment of a quote with a version: +3 a shared word, −2 a word only in the quote, −1 one only in the law.
export function align(q, ts) {
  const n = q.length, m = ts.length, W = m + 1, S = new Int32Array((n + 1) * W);
  const skipQ = (i) => (q[i].w ? 2 : 0), skipL = (i, j) => (ts[j].free || (i && !q[i - 1].w) ? 0 : 1);
  let top = 0, at = 0;
  for (let i = 1; i <= n; i++) for (let j = 1; j <= m; j++) {
    const k = i * W + j;
    S[k] = Math.max(0, q[i - 1].w && q[i - 1].w === ts[j - 1].w ? S[k - W - 1] + 3 : 0, S[k - W] - skipQ(i - 1), S[k - 1] - skipL(i, j - 1));
    if (S[k] > top) { top = S[k]; at = k; }
  }
  const ops = [];
  let i = Math.floor(at / W), j = at % W;
  const end = i;
  while (i && j && S[i * W + j] > 0) {
    const k = i * W + j;
    if (q[i - 1].w && q[i - 1].w === ts[j - 1].w && S[k] === S[k - W - 1] + 3) ops.push({ q: q[--i], t: ts[--j] });
    else if (S[k] === S[k - W] - skipQ(i - 1)) { if (q[--i].w) ops.push({ q: q[i] }); }
    else { const free = !skipL(i, j - 1); j--; if (!free) ops.push({ t: ts[j] }); }
  }
  return { score: top, before: q.slice(0, i).filter((t) => t.w), after: q.slice(end).filter((t) => t.w), ops: ops.reverse() };
}

// The words of a citation. If anything else stands before the match, it counts as a difference: "Within 30 days …"
// or "Despite section 9 …" changes what the law says.
const CITE = /^(sections?|sec|ss?|subsection|articles?|art|clause|act|preamble|of|the|right|to|information|rti|constitution|india|says|states|reads|provides|that|\d+[a-z]{0,2}|[a-z]|[ivx]+)$/;
const MIN = 4, MAX = 600;

// → {kind: "short" | "long" | "none"}, or the best place: {law, file, kind, k, ops, off, matched, also}. kind is
//   now     its best fit is today's text (off = how many words differ; 0 is an exact quote)
//   old     it fits version k better than today's; version k+1 is what changed it
//   pending it fits a version that has been passed but isn't in effect
export function check(text, laws, today) {
  const q = tokens(clean(text)), size = q.filter((t) => t.w).length;
  if (size < MIN) return { kind: "short", min: MIN };
  if (size > MAX) return { kind: "long", max: MAX };
  const ws = q.map((t) => t.w); // with and without anything that looks like a label
  const want = [...new Set([...grams(ws), ...grams(ws.filter((w) => !/^(\d+|[a-z]|[ivx]+)$/.test(w)))])];
  // Reading every word of every law takes seconds, so first look for a dozen of the quote's phrases in the plain text.
  const few = want.filter((_, i) => i % Math.ceil(want.length / 12) === 0);
  const likely = laws.flatMap((law) => law.files.filter((f) => !f.path.endsWith("README.md")).map((file) => ({ law, file,
    n: Math.max(...file.versions.map((v) => few.reduce((s, g) => s + flat(v).includes(g), 0))) })))
    .filter((c) => c.n).sort((a, b) => b.n - a.n).slice(0, 60);
  const near = likely.map(({ law, file }) => ({ law, file,
    hits: Math.max(...file.versions.map((v) => want.reduce((s, g) => s + version(v).grams.has(g), 0))) }))
    .filter((c) => c.hits).sort((a, b) => b.hits - a.hits).slice(0, 8); // ponytail: 8 closest provisions get the full comparison
  const found = near.map(({ law, file }) => {
    const live = (v) => { const d = began(law, v); return !!d && d <= today; };
    const fits = file.versions.map((v) => align(q, version(v).ts)), ks = file.versions.map((_, k) => k);
    const best = (list) => Math.max(0, ...list.map((k) => fits[k].score));
    const now = ks.filter((k) => live(file.versions[k])), wait = ks.filter((k) => !live(file.versions[k]));
    const kind0 = best(wait) > best(now) ? "pending" : "", pool = kind0 ? wait : now;
    const k = pool.findLast((k) => fits[k].score === best(pool)), fit = fits[k];
    if (!fit) return null;
    const intro = /^(s|sec|art|preamble|clause|\d)/.test(fit.before[0]?.w) && fit.before.every((t) => CITE.test(t.w)) ? fit.before.length : 0; // "Section 8(1)(j) of the RTI Act says"
    const matched = fit.ops.filter((o) => o.q && o.t).length;
    const off = fit.ops.length - matched + fit.before.length - intro + fit.after.length;
    if (matched < MIN || matched / (size - intro) < 0.6) return null;
    return { law, file, k, kind: kind0 || (k === now.at(-1) ? "now" : "old"), next: now[now.indexOf(k) + 1], today: now.at(-1),
      score: fit.score, ops: fit.ops, before: intro ? [] : fit.before, after: fit.after, off, matched,
      lines: new Set(fit.ops.filter((o) => o.q && o.t).map((o) => o.t.line)) };
  }).filter(Boolean).sort((a, b) => b.score - a.score || (b.kind === "now") - (a.kind === "now") || ended(a.law, today) - ended(b.law, today));
  if (!found.length) return { kind: "none" };
  return { ...found[0], also: found.slice(1).filter((f) => f.score === found[0].score) };
}
