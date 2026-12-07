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

// the daily reminder: Web Push, encrypted for the device (RFC 8291) and signed (VAPID, RFC 8292), sent by the cron
console.log("Rappel");
const b64 = x => Buffer.from(x).toString("base64url");
const same = (x, y) => JSON.stringify(x) === JSON.stringify(y);
async function device() {                         // what a browser makes when it subscribes: a key pair and a secret
  const pair = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
  const pub = Buffer.from(await crypto.subtle.exportKey("raw", pair.publicKey)), auth = Buffer.from(crypto.getRandomValues(new Uint8Array(16)));
  return { priv: pair.privateKey, pub, auth, keys: { p256dh: b64(pub), auth: b64(auth) } };
}
async function hk(salt, ikm, info, n) {
  const key = await crypto.subtle.importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  return Buffer.from(await crypto.subtle.deriveBits({ name: "HKDF", hash: "SHA-256", salt, info }, key, n * 8));
}
async function open(body, dev) {                  // RFC 8291, as the device reads it
  const salt = body.subarray(0, 16), rs = body.readUInt32BE(16), idlen = body[20], as = body.subarray(21, 21 + idlen), ct = body.subarray(21 + idlen);
  const asKey = await crypto.subtle.importKey("raw", as, { name: "ECDH", namedCurve: "P-256" }, false, []);
  const secret = Buffer.from(await crypto.subtle.deriveBits({ name: "ECDH", public: asKey }, dev.priv, 256));
  const ikm = await hk(dev.auth, secret, Buffer.concat([Buffer.from("WebPush: info\0"), dev.pub, as]), 32);
  const cek = await hk(salt, ikm, Buffer.from("Content-Encoding: aes128gcm\0"), 16), nonce = await hk(salt, ikm, Buffer.from("Content-Encoding: nonce\0"), 12);
  const key = await crypto.subtle.importKey("raw", cek, "AES-GCM", false, ["decrypt"]);
  const plain = Buffer.from(await crypto.subtle.decrypt({ name: "AES-GCM", iv: nonce }, key, ct));
  let end = plain.length - 1;
  while (end > 0 && plain[end] === 0) end--;
  return { rs, idlen, delim: plain[end], msg: JSON.parse(plain.subarray(0, end).toString("utf8")) };
}
async function jwt(auth) {                        // RFC 8292: the token, its signature checked with the key it gives
  const m = /^vapid t=([\w-]+)\.([\w-]+)\.([\w-]+), k=([\w-]+)$/.exec(auth || "");
  if (!m) return { ok: false };
  const key = await crypto.subtle.importKey("raw", Buffer.from(m[4], "base64url"), { name: "ECDSA", namedCurve: "P-256" }, false, ["verify"]);
  const ok = await crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, key, Buffer.from(m[3], "base64url"), Buffer.from(m[1] + "." + m[2]));
  return { ok, k: m[4], head: JSON.parse(Buffer.from(m[1], "base64url")), claims: JSON.parse(Buffer.from(m[2], "base64url")) };
}
// the push services, played here: what the worker sends, and the answer each address gets
const pushed = [];
let answer = () => 201;
globalThis.fetch = async (url, init = {}) => {
  const st = answer(String(url));
  pushed.push({ url: String(url), method: init.method, headers: init.headers || {}, body: Buffer.from(init.body || []) });
  if (!st) throw new TypeError("fetch failed");
  return new Response(null, { status: st });
};
const vk = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
const VAPID = { VAPID_PUBLIC: b64(await crypto.subtle.exportKey("raw", vk.publicKey)), VAPID_PRIVATE: (await crypto.subtle.exportKey("jwk", vk.privateKey)).d };
const KR = "e".repeat(64);
env = { DB };
clock = Date.parse("2026-12-07T10:00:00Z");      // 11:00 in Paris
r = await call("PUT", "/p/" + KR, { v: 0, data: { cards: {} } });
check(r.status === 200, "a code for the reminder", r);
r = await call("GET", `/p/${KR}/rappel`);
check(r.status === 501 && /VAPID/.test(r.json.error) && r.cors === "*", "no VAPID keys: 501, a clear error", r.json);
check((await worker.scheduled({ scheduledTime: clock }, env, {})).sent === 0 && !pushed.length, "the cron without keys: nothing sent");
env = { DB, ...VAPID, VAPID_PRIVATE: "AAAA" };
check((await call("GET", `/p/${KR}/rappel`)).status === 500, "a private key that cannot be read: 500");
env = { DB, ...VAPID };
check((await call("GET", `/p/${"f".repeat(64)}/rappel`)).status === 403, "a code without a document: 403");
r = await call("GET", `/p/${KR}/rappel`);
check(r.status === 200 && r.json.key === VAPID.VAPID_PUBLIC, "GET: the public key, for the device to subscribe", r.json);
check((await call("DELETE", `/p/${KR}/rappel`)).status === 405 && (await call("GET", `/p/${KR}/rappel/essai`)).status === 405, "other methods: 405");
const A = await device(), B = await device();
const sub = (d, ep) => ({ endpoint: ep, keys: d.keys });
const EA = "https://push.test/appareil-a", EB = "https://web.push.test/appareil-b";
check((await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, "http://push.test/x"), at: 1140, tz: "Europe/Paris" })).status === 400, "an address in http: refused");
check((await call("PUT", `/p/${KR}/rappel`, { sub: { endpoint: EA, keys: { p256dh: "abc", auth: A.keys.auth } }, at: 1140, tz: "Europe/Paris" })).status === 400, "keys that cannot be read: refused");
check((await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, EA), at: 1440, tz: "Europe/Paris" })).status === 400, "an hour past midnight: refused");
check((await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, EA), at: 1140, tz: "Mars/Olympus" })).status === 400, "an unknown time zone: refused");
r = await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, EA), at: 19 * 60, tz: "Europe/Paris" });
check(r.status === 200 && r.json.ok && r.json.n === 1 && r.json.at === 1140, "a device subscribed, at 19:00 in Paris", r.json);
// the document as the app sends it: its plan (words to see; to review today, tomorrow…), what was done today
const day = Math.floor(Date.UTC(2026, 11, 7) / 864e5);
let cur = (await call("GET", "/p/" + KR)).json.v;
const docR = { cards: {}, log: { [day]: { n: 3, r: 10 } }, plan: { day, at: clock, voir: 340, due: [12, 15, 15, 20] } };
r = await call("PUT", "/p/" + KR, { v: cur, data: docR });
cur = r.json.v;
pushed.length = 0;
r = await call("POST", `/p/${KR}/rappel/essai`, { endpoint: EA });
check(r.status === 200 && r.json.ok && r.json.status === 201 && pushed.length === 1, "« Envoyer un essai »: sent now", r.json);
let P = pushed[0] || { headers: {}, body: Buffer.alloc(0) };
check(P.url === EA && P.method === "POST" && P.headers.TTL === "43200" && P.headers["Content-Encoding"] === "aes128gcm" && P.headers.Urgency === "normal",
  "to the device's address: POST, TTL, aes128gcm", { ...P, body: P.body.length });
let o = await open(P.body, A).catch(e => ({ err: e.message }));
check(o.msg && o.rs === 4096 && o.idlen === 65 && o.delim === 2, "the device decrypts it (RFC 8291)", o);
check(o.msg && o.msg.title === "Révisions du jour" && o.msg.body === "Déjà 13\u00a0révisions aujourd’hui\u202f; encore 12\u00a0mots à revoir et 340 à voir.",
  "what it says: the plan of the document, what was done today", o.msg);
let J = await jwt(P.headers.Authorization);
check(J.ok && J.k === VAPID.VAPID_PUBLIC && J.head.alg === "ES256" && J.claims.aud === "https://push.test" && J.claims.exp > clock / 1000 &&
  J.claims.exp <= clock / 1000 + 86400 && J.claims.sub === "https://sync.test", "signed with the VAPID key (RFC 8292): audience, expiry within a day, subject", J);
check(!(await open(P.body, B).then(() => true, () => false)), "another device cannot read it");
check((await call("POST", `/p/${KR}/rappel/essai`, { endpoint: EB })).status === 404, "an address not subscribed: 404");
check((await call("POST", `/p/${K}/rappel/essai`, { endpoint: EA })).status === 404, "the address under another code: 404");
// a plan sent with the trial goes into the document if it is newer; the version stays
const before = (await call("GET", "/p/" + KR)).json;
r = await call("POST", `/p/${KR}/rappel/essai`, { endpoint: EA, plan: { day, at: clock - 1, voir: 1, due: [1] } });
o = await open(pushed[pushed.length - 1].body, A);
check(/encore 12 mots/.test(o.msg.body) && (await call("GET", "/p/" + KR)).json.data.plan.voir === 340, "an older plan: the document's stays", o.msg);
r = await call("POST", `/p/${KR}/rappel/essai`, { endpoint: EA, plan: { day, at: clock + 1, voir: 341, due: [2, "x", -4] } });
o = await open(pushed[pushed.length - 1].body, A);
const after = (await call("GET", "/p/" + KR)).json;
check(o.msg.body === "Déjà 13 révisions aujourd’hui ; encore 2 mots à revoir et 341 à voir." && after.v === before.v &&
  same(after.data.plan, { day, at: clock + 1, voir: 341, due: [2, 0, 0] }) && after.data.log[day].r === 10, "a newer plan: into the document, cleaned, the version unchanged", { msg: o.msg, plan: after.data.plan });
r = await call("PUT", "/p/" + KR, { v: after.v, data: docR });
cur = r.json.v;
// the cron, every 15 minutes
const cron = async t => { clock = Date.parse(t); pushed.length = 0; return worker.scheduled({ scheduledTime: clock }, env, { waitUntil() {} }); };
r = await cron("2026-12-07T17:45:00Z");
check(r.due === 0 && !pushed.length, "18:45 in Paris: not yet", r);
r = await cron("2026-12-07T18:00:00Z");
check(r.due === 1 && r.sent === 1 && pushed.length === 1 && pushed[0].url === EA, "19:00 in Paris: the reminder", r);
o = await open(pushed[0].body, A);
check(/encore 12\u00a0mots à revoir/.test(o.msg.body), "today's plan", o.msg);
r = await cron("2026-12-07T18:15:00Z");
check(r.due === 0 && !pushed.length, "once a day", r);
r = await cron("2026-12-08T18:15:00Z");
o = r.sent === 1 ? await open(pushed[0].body, A) : {};
check(o.msg && o.msg.body === "Aujourd’hui\u202f: 15\u00a0mots à revoir et 340 à voir.", "a cron missed: the next one sends it; the next day of the plan", o.msg || r);
// the HSK error notebook of the document (errs: question -> {b, d day due, n, at}; out of it: no d)
r = await call("PUT", "/p/" + KR, { v: cur, data: { ...docR, errs: { "e2-001": { b: 0, d: day + 1, n: 1, at: 1 }, "t1-004": { b: 2, d: day + 2, n: 2, at: 1 },
  "r3-002": { b: 1, d: day + 9, n: 1, at: 1 }, "w1-010": { b: 4, n: 3, at: 1 } } } });
cur = r.json.v;
await call("POST", `/p/${KR}/rappel/essai`, { endpoint: EA });
o = await open(pushed[pushed.length - 1].body, A);
check(o.msg.body === "Aujourd’hui : 15 mots à revoir et 340 à voir. Carnet d’erreurs : 1 question à revoir.", "the error notebook: the questions due by today", o.msg);
clock = Date.parse("2026-12-09T09:00:00Z");
await call("POST", `/p/${KR}/rappel/essai`, { endpoint: EA });
o = await open(pushed[pushed.length - 1].body, A);
check(/Carnet d’erreurs : 2 questions à revoir\.$/.test(o.msg.body), "a day later: two", o.msg);
r = await call("PUT", "/p/" + KR, { v: cur, data: docR });
cur = r.json.v;
clock = Date.parse("2026-12-08T18:15:00Z");
// a time already past today: from tomorrow; the same device again keeps its day
r = await call("PUT", `/p/${KR}/rappel`, { sub: sub(B, EB), at: 18 * 60, tz: "Europe/Paris" });
check(r.json.n === 2, "a second device, at 18:00", r.json);
r = await cron("2026-12-08T18:30:00Z");
check(r.due === 0, "subscribed after its hour: nothing today", r);
await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, EA), at: 20 * 60, tz: "Europe/Paris" });
r = await cron("2026-12-08T19:00:00Z");
check(r.due === 0, "an hour moved later after today's reminder: not twice", r);
r = await cron("2026-12-09T17:00:00Z");
check(r.due === 1 && pushed[0].url === EB, "the next day: the second device at its hour", r);
// another time zone, a plan too old, nothing done
await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, EA), at: 8 * 60, tz: "America/New_York" });
r = await cron("2026-12-30T13:00:00Z");
o = r.sent ? await open(pushed[0].body, A) : {};
check(r.due === 1 && o.msg && o.msg.body === "C’est l’heure de réviser.", "8:00 in New York; a plan of three weeks ago: a plain reminder", o.msg || r);
// a device the push service no longer knows, a service that fails
answer = url => (url === EB ? 410 : 201);
r = await cron("2026-12-31T17:00:00Z");
check(r.sent === 0 && !sql.prepare("SELECT 1 FROM rappels WHERE ep = ?").get(EB), "410: the subscription removed", r);
answer = () => 503;
r = await cron("2026-12-31T13:00:00Z");
check(r.due === 1 && r.sent === 0 && sql.prepare("SELECT err FROM rappels WHERE ep = ?").get(EA).err === "503", "503: kept, the error noted", r);
answer = () => 0;
check((await call("POST", `/p/${KR}/rappel/essai`, { endpoint: EA })).status === 502, "no answer to « Envoyer un essai »: 502");
answer = () => 201;
r = await cron("2026-12-31T13:15:00Z");
check(r.sent === 1 && sql.prepare("SELECT err FROM rappels WHERE ep = ?").get(EA).err === "", "tried again at the next cron", r);
answer = () => 404;
r = await call("POST", `/p/${KR}/rappel/essai`, { endpoint: EA });
check(r.status === 410 && !sql.prepare("SELECT 1 FROM rappels").get(), "« Envoyer un essai » to an expired subscription: 410, removed", r.json);
answer = () => 201;
// a new address replaces the old one; unsubscribe; at most REMIND_SUBS devices
await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, EA), at: 1140, tz: "Europe/Paris" });
r = await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, EA + "-2"), at: 1140, tz: "Europe/Paris", old: EA });
check(r.json.n === 1 && sql.prepare("SELECT ep FROM rappels").all().map(x => x.ep).join() === EA + "-2", "a new address: the old one removed", r.json);
r = await call("PUT", `/p/${KR}/rappel`, { endpoint: EA + "-2", off: true });
check(r.json.ok && !sql.prepare("SELECT 1 FROM rappels").get(), "unsubscribed");
for (let i = 0; i < 10; i++) await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, EA + i), at: 1140, tz: "Europe/Paris" });
r = await call("PUT", `/p/${KR}/rappel`, { sub: sub(A, EA + "x"), at: 1140, tz: "Europe/Paris" });
check(r.status === 403, "an eleventh device: 403", r.json);
check(sql.prepare("SELECT * FROM rappels").all().every(x => Object.keys(x).join() === "ep,k,p256dh,auth,at,tz,origin,last,err,made"), "kept: the subscriptions, their hour and their day");

console.log(`\n${oks} ok, échecs : ${fails || "aucun"}`);
process.exit(fails ? 1 : 0);
