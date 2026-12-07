// 形音义 : tests du serveur de synchronisation (outils/sync/worker.mjs), sans réseau : node tests/test_serveur_sync.mjs
import { DatabaseSync } from "node:sqlite";
import worker from "../outils/sync/worker.mjs";

const sql = new DatabaseSync(":memory:");
function statement(text, params = []) {
  return {
    bind: (...p) => statement(text, p),
    first: async () => sql.prepare(text).get(...params) ?? null,
    all: async () => ({ results: sql.prepare(text).all(...params) }),
    run: async () => ({ meta: { changes: Number(sql.prepare(text).run(...params).changes) } }),
    _now: () => (/^\s*select/i.test(text) ? { results: sql.prepare(text).all(...params), meta: {} } : { meta: { changes: Number(sql.prepare(text).run(...params).changes) } }),
  };
}
const DB = {
  prepare: t => statement(t),
  batch: async list => { sql.exec("BEGIN"); try { const o = list.map(s => s._now()); sql.exec("COMMIT"); return o; } catch (e) { sql.exec("ROLLBACK"); throw e; } },
};

let fails = 0, oks = 0;
function check(cond, label, detail) {
  if (cond) { oks++; console.log("  ok   " + label); }
  else { fails++; console.log("  ÉCHEC " + label + (detail === undefined ? "" : " : " + JSON.stringify(detail))); }
}
let clock = Date.parse("2026-10-21T08:00:00Z");
Date.now = () => clock;
let env = { DB };
async function call(method, path, body) {
  const res = await worker.fetch(new Request("https://sync.test" + path, { method, headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : typeof body === "string" ? body : JSON.stringify(body) }), env);
  const text = await res.text();
  let json = null; try { json = JSON.parse(text); } catch (e) {}
  return { status: res.status, json, cors: res.headers.get("Access-Control-Allow-Origin") };
}
const K = "a".repeat(64), K2 = "b".repeat(64);

check((await call("GET", "/sante")).json === "ok", "health: the base answers");
check((await worker.fetch(new Request("https://sync.test/sante"), {})).status === 500, "no D1 binding: a clear error");
const pre = await worker.fetch(new Request("https://sync.test/p/" + K, { method: "OPTIONS" }), env);
check(pre.status === 204 && pre.headers.get("Access-Control-Allow-Methods").includes("PUT"), "CORS preflight");
check((await call("GET", "/p/court")).status === 404, "a key that is not a SHA-256: refused");

let r = await call("GET", "/p/" + K);
check(r.status === 200 && r.json.v === 0 && r.json.data === null && r.cors === "*", "nothing yet: v 0, no data", r);
r = await call("PUT", "/p/" + K, { v: 0, data: { cards: { a: { b: 1 } } } });
const v1 = r.json && r.json.v;
check(r.status === 200 && v1 === clock, "first write: its version is the hour (ms)", r);
r = await call("PUT", "/p/" + K, { v: 0, data: { cards: { x: {} } } });
check(r.status === 409 && r.json.v === v1 && r.json.data.cards.a.b === 1, "a second « first write »: refused, with what the server has", r);
r = await call("GET", "/p/" + K);
check(r.json.v === v1 && r.json.data.cards.a.b === 1, "read back", r);
r = await call("GET", `/p/${K}?have=${v1}`);
check(r.json.v === v1 && !("data" in r.json), "already up to date: the version only", r);

r = await call("PUT", "/p/" + K, { v: v1, data: { cards: { a: { b: 2 } } } });
const v2 = r.json && r.json.v;
check(r.status === 200 && v2 === v1 + 1, "write on the right version, in the same millisecond: v + 1", r);
r = await call("PUT", "/p/" + K, { v: v1, data: { cards: { a: { b: 9 } } } });
check(r.status === 409 && r.json.v === v2 && r.json.data.cards.a.b === 2, "write on an old version: 409 and the current document", r);
check((await call("GET", "/p/" + K2)).json.v === 0, "another code: another document");

let c = await call("GET", `/p/${K}/copies`);
check(c.json.copies.length === 1 && c.json.copies[0].v === v1, "the version replaced is kept as a copy", c.json);
clock += 3600e3;
r = await call("PUT", "/p/" + K, { v: v2, data: { cards: { a: { b: 3 } } } });
let v = r.json.v;
check(v === clock, "later: the version is the hour again", r.json);
c = await call("GET", `/p/${K}/copies`);
check(c.json.copies.length === 1, "no second copy within 20 hours", c.json);
for (let i = 0; i < 35; i++) { clock += 21 * 3600e3; v = (await call("PUT", "/p/" + K, { v, data: { cards: { a: { b: 4 + i } } } })).json.v; }
c = await call("GET", `/p/${K}/copies`);
check(c.json.copies.length === 30 && c.json.copies[0].at > c.json.copies[29].at, "one copy a day, 30 at most, the newest first", c.json.copies.length);
const one = await call("GET", `/p/${K}/copies/${c.json.copies[0].at}`);
check(one.json.v === c.json.copies[0].v && one.json.data.cards.a.b === 37, "a copy, read back: the version before the last", one.json);
check((await call("GET", `/p/${K}/copies/12345`)).status === 404, "a copy that is not there: 404");

check((await call("PUT", "/p/" + K, "pas du json")).status === 400, "bad JSON: 400");
check((await call("PUT", "/p/" + K, { v: -1, data: {} })).status === 400, "bad version: 400");
check((await call("PUT", "/p/" + K, { v: 1, data: [1] })).status === 400, "data must be an object: 400");
check((await call("PUT", "/p/" + K, { v, data: { big: "x".repeat(1000001) } })).status === 413, "too big: 413");
check((await call("DELETE", "/p/" + K)).status === 405, "other methods: 405");

// the base emptied (a new D1, a mistake): the versions never come back, so no device takes an old one for the current
const old = v;
sql.exec("DELETE FROM docs");
clock += 1000;
r = await call("PUT", "/p/" + K, { v: old, data: { cards: {} } });
check(r.status === 409 && r.json.v === 0, "the server lost the document: an old version is refused (nothing there)", r.json);
r = await call("PUT", "/p/" + K, { v: 0, data: { cards: { z: { b: 1 } } } });
check(r.status === 200 && r.json.v > old, "written again: a version above every one of before", [r.json.v, old]);

// the address is public: a limited number of codes
env = { DB, MAX_CODES: "2" };
check((await call("PUT", "/p/" + K2, { v: 0, data: { cards: {} } })).status === 200, "a second code");
r = await call("PUT", "/p/" + "c".repeat(64), { v: 0, data: { cards: {} } });
check(r.status === 403 && /complet/.test(r.json.error), "a third code with MAX_CODES = 2: 403, server full", r.json);
r = await call("PUT", "/p/" + K2, { v: 0, data: { cards: {} } });
check(r.status === 409, "a code already there still gets its 409 when full", r.status);

// the pronunciation checked online: a recording through Whisper (Workers AI), for the codes of the server only
console.log("Whisper");
function wav(sec, { rate = 16000, bits = 16, tag = 1 } = {}) {
  const n = Math.round(sec * rate), b = Buffer.alloc(44 + 2 * n);
  b.write("RIFF", 0, "latin1"); b.writeUInt32LE(36 + 2 * n, 4); b.write("WAVE", 8, "latin1");
  b.write("fmt ", 12, "latin1"); b.writeUInt32LE(16, 16); b.writeUInt16LE(tag, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(rate, 24);
  b.writeUInt32LE(rate * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(bits, 34); b.write("data", 36, "latin1"); b.writeUInt32LE(2 * n, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.round(8000 * Math.sin(2 * Math.PI * 220 * i / rate)), 44 + 2 * i);
  return b;
}
const runs = [];
let reply = { text: "我想喝一点儿热水。" };
const AI = { async run(model, input) { runs.push({ model, ...input, audio: Buffer.from(input.audio, "base64") }); if (reply.fail) throw new Error(reply.fail); return { text: reply.text }; } };
async function hear(key, body, e = { DB, AI }) {
  const res = await worker.fetch(new Request(`https://sync.test/p/${key}/ecoute`, { method: "POST", body }), e);
  let json = null; try { json = JSON.parse(await res.text()); } catch (x) {}
  return { status: res.status, json, cors: res.headers.get("Access-Control-Allow-Origin") };
}
clock = Date.parse("2026-12-07T10:00:00Z");
const pre2 = await worker.fetch(new Request(`https://sync.test/p/${K}/ecoute`, { method: "OPTIONS" }), { DB, AI });
check(pre2.status === 204 && pre2.headers.get("Access-Control-Allow-Methods").includes("POST"), "CORS: POST allowed");
r = await hear(K, wav(1.5), { DB });
check(r.status === 501 && /AI/.test(r.json.error) && r.cors === "*", "no AI binding: 501, a clear error", r.json);
r = await hear("d".repeat(64), wav(1.5));
check(r.status === 403 && /inconnu/.test(r.json.error) && !runs.length, "a code without a document here: 403, Whisper not called", r.json);
r = await hear(K, wav(1.5));
check(r.status === 200 && r.json.text === "我想喝一点儿热水。" && r.json.sec === 1.5 && r.json.n === 1 && r.json.min === 149, "a recording: the text understood, its length, the calls of the day", r.json);
const ran = runs[0] || {};
check(ran.model === "@cf/openai/whisper-large-v3-turbo" && ran.language === "zh" && ran.task === "transcribe" && ran.vad_filter === true &&
  /普通话/.test(ran.initial_prompt) && ran.audio.equals(wav(1.5)), "Whisper: large-v3-turbo, Chinese, the WAV in base64, a prompt in simplified characters", { ...ran, audio: ran.audio && ran.audio.length });
check((await worker.fetch(new Request(`https://sync.test/p/${K}/ecoute`), { DB, AI })).status === 405, "GET: 405");
check((await hear(K, Buffer.from("pas un wav du tout, pas un wav du tout, pas un wav du tout"))).status === 400, "not a WAV: 400");
check((await hear(K, wav(1, { bits: 8 }))).status === 400 && (await hear(K, wav(1, { tag: 3 }))).status === 400, "not PCM of 16 bits: 400");
check((await hear(K, wav(0.1))).status === 400, "too short: 400");
r = await hear(K, wav(131));
check(r.status === 413 && runs.length === 1, "more than 130 s: 413, Whisper not called", r.json);
check((await hear(K, wav(60, { rate: 44100 }))).status === 413, "too big (60 s at 44.1 kHz): 413");
r = await hear(K, wav(2, { rate: 8000 }));
check(r.status === 200 && r.json.sec === 2 && r.json.n === 2, "another rate (8 kHz): read as it is", r.json);
reply = { text: " 以下是普通话的句子。 " };
check((await hear(K, wav(1))).json.text === "", "nothing said, the prompt given back: no text");
reply = { fail: "4006: daily free allocation used up" };
r = await hear(K, wav(1));
check(r.status === 502 && /4006/.test(r.json.error), "Whisper fails: 502, its message", r.json);
reply = { text: "好。" };
// the limits of the day: calls per code, minutes for the whole server
const lim = { DB, AI, EAR_CALLS: "5", EAR_MIN: "3" };
r = await hear(K, wav(1), lim);
check(r.status === 200 && r.json.n === 5, "the fifth call of the day", r.json);
r = await hear(K, wav(1), lim);
check(r.status === 429 && /5 vérifications/.test(r.json.error) && r.json.n === 5, "the sixth: 429, the calls of the code used up", r.json);
const n0 = runs.length;
r = await hear(K2, wav(120), lim);
check(r.status === 200 && r.json.min === 0, "another code: 2 min more", r.json);
r = await hear(K2, wav(60), lim);
check(r.status === 429 && /3 minutes/.test(r.json.error) && runs.length === n0 + 1, "then over the minutes of the server: 429, Whisper not called", r.json);
clock += 86400e3;
r = await hear(K, wav(1), lim);
check(r.status === 200 && r.json.n === 1, "the next day (UTC): the counts start again", r.json);
clock += 3 * 86400e3;
await hear(K, wav(1), lim);
check(sql.prepare("SELECT count(DISTINCT jour) AS n FROM ecoute").get().n === 1, "the counts of old days dropped");
check(!sql.prepare("SELECT * FROM ecoute").all().some(x => Object.keys(x).some(c => !["jour", "k", "n", "sec"].includes(c))), "nothing kept but counts");

console.log(`\n${oks} ok, échecs : ${fails || "aucun"}`);
process.exit(fails ? 1 : 0);
