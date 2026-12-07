// 形音义 : serveur de synchronisation (Cloudflare Worker + base D1 liée sous le nom DB).
//
// Un document JSON par code commun, avec un numéro de version. L'appli fusionne elle-même les progressions ; le serveur
// ne fait que garder le document et refuser une écriture faite sur une version dépassée (409), ce qui évite qu'un
// appareil efface ce qu'un autre vient d'envoyer. Le code ne passe jamais en clair : l'appli envoie son empreinte
// SHA-256 (64 caractères hexadécimaux). Une copie du document est gardée au plus une fois par 20 heures, 30 copies au plus.
// Les versions sont des heures en millisecondes (jamais deux fois la même, même si la base est vidée puis recréée). Le nombre
// de codes est limité (MAX_CODES, 5 par défaut, réglable dans les variables du Worker) : l'adresse est publique.
//
// La prononciation vérifiée en ligne (réglage de l'appli, coupé au départ) : un enregistrement de l'oral, en WAV, passe par
// Whisper (Workers AI, liaison AI), qui rend le texte compris ; l'appli le compare au texte attendu. Seulement pour un code qui
// a déjà un document ici ; EAR_SEC secondes au plus ; par jour (UTC, l'heure du quota de Cloudflare), EAR_CALLS appels par
// code et EAR_MIN minutes d'écoute pour tout le serveur (variables du Worker, 300 et 150 par défaut : l'offre gratuite donne
// 10 000 « neurons » par jour, environ 214 minutes de Whisper). Rien n'est gardé, sauf le nombre d'appels et de secondes du jour.
//
// Le rappel chaque jour (réglage de l'appli installée, pour un code qui a un document ici) : une notification Web Push
// (RFC 8030), chiffrée pour l'appareil (RFC 8291, aes128gcm) et signée par les clés VAPID du serveur (RFC 8292 ; secrets
// VAPID_PUBLIC et VAPID_PRIVATE du Worker, `node outils/sync/cles_vapid.mjs` les fabrique ; VAPID_SUBJECT facultatif : sinon
// l'adresse du site de l'appli). Un déclencheur Cron (toutes les 15 minutes : « */15 * * * * ») l'envoie une fois par jour à
// chaque appareil abonné, à l'heure choisie dans son fuseau horaire, avec ce que dit le document du code : les mots à voir et
// à revoir (champ plan, que l'appli ajoute à chaque envoi), les révisions déjà faites, le carnet d'erreurs du HSK (errs). Un abonnement que
// le service de notifications ne connaît plus (404, 410) est retiré. Gardé ici : l'adresse d'envoi et les clés de chiffrement
// de chaque appareil abonné, l'heure, le fuseau, le jour du dernier envoi.
//
//   GET  /sante                      "ok" si la base répond
//   GET  /p/<clé>?have=<v>            {v, data} ({v} seul si l'appareil a déjà la version v ; {v: 0, data: null} si rien)
//   PUT  /p/<clé>   {v, data}         {v: nouvelle version} si le serveur en est toujours à v (0 : premier envoi), sinon
//                                     409 {v, data} ; 403 si le serveur a déjà MAX_CODES codes
//   GET  /p/<clé>/copies              {copies: [{at, v, size}]}, de la plus récente à la plus ancienne
//   GET  /p/<clé>/copies/<at>         {at, v, data}
//   POST /p/<clé>/ecoute   (un WAV)   {text, sec, n, min} : le texte compris, la durée, les appels du code aujourd'hui, les
//                                     minutes d'écoute qui restent au serveur aujourd'hui ; 400 (pas un WAV PCM 16 bits),
//                                     403 (code sans document), 413 (trop long), 429 (limite du jour), 501 (pas de liaison
//                                     AI), 502 (Whisper n'a pas répondu)
//   GET  /p/<clé>/rappel              {key} : la clé publique VAPID, pour abonner l'appareil ; 403 (code sans document), 501
//                                     (pas de clés VAPID)
//   PUT  /p/<clé>/rappel {sub, at, tz, old, plan}   abonne l'appareil : sub = son abonnement ({endpoint, keys: {p256dh,
//                                     auth}}), at l'heure en minutes après minuit (de 15 en 15), tz son fuseau (« Europe/Paris »),
//                                     old son adresse d'avant, retirée ; plan : celui de l'appareil, mis dans le document s'il est
//                                     plus récent ; {ok, at, tz, n : appareils abonnés pour ce code}
//   PUT  /p/<clé>/rappel {endpoint, off: true}   désabonne l'appareil ; {ok}
//   POST /p/<clé>/rappel/essai {endpoint, plan}   le rappel, tout de suite ; {ok, status} ; 404 (pas abonné), 410 (abonnement
//                                     expiré, retiré), 502 (refusé par le service de notifications)

const MAX = 1000000;                 // taille maximale d'un document (D1 : 2 Mo par ligne ; un dictionnaire entier révisé : 0,6 Mo)
const COPY_EVERY = 20 * 3600e3, COPIES = 30;
const EAR_MODEL = "@cf/openai/whisper-large-v3-turbo";
const EAR_SEC = 130;                 // secondes au plus par enregistrement (l'oral du HSK 4 : deux minutes de parole au plus)
const EAR_BYTES = EAR_SEC * 32000 + 4096;   // en WAV 16 kHz, 16 bits, mono
// une phrase en caractères simplifiés guide Whisper vers eux (sans elle, il écrit parfois en traditionnels) ; jamais le
// texte attendu, qu'il recopierait même mal prononcé
const EAR_PROMPT = "以下是普通话的句子。";
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, PUT, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Access-Control-Max-Age": "86400",
};
const send = (body, status = 200) => new Response(typeof body === "string" ? body : JSON.stringify(body),
  { status, headers: { ...CORS, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });

let ready = null;                    // les tables, créées une fois par instance
function tables(db) {
  if (!ready) ready = db.batch([
    db.prepare("CREATE TABLE IF NOT EXISTS docs (k TEXT PRIMARY KEY, v INTEGER NOT NULL, data TEXT NOT NULL, at INTEGER NOT NULL)"),
    db.prepare("CREATE TABLE IF NOT EXISTS copies (k TEXT NOT NULL, at INTEGER NOT NULL, v INTEGER NOT NULL, data TEXT NOT NULL, PRIMARY KEY (k, at))"),
    db.prepare("CREATE TABLE IF NOT EXISTS ecoute (jour TEXT NOT NULL, k TEXT NOT NULL, n INTEGER NOT NULL, sec REAL NOT NULL, PRIMARY KEY (jour, k))"),
    db.prepare("CREATE TABLE IF NOT EXISTS rappels (ep TEXT PRIMARY KEY, k TEXT NOT NULL, p256dh TEXT NOT NULL, auth TEXT NOT NULL, at INTEGER NOT NULL, " +
      "tz TEXT NOT NULL, origin TEXT NOT NULL, last TEXT NOT NULL, err TEXT NOT NULL, made INTEGER NOT NULL)"),
  ]).catch(e => { ready = null; throw e; });
  return ready;
}
const current = (db, k) => db.prepare("SELECT v, data FROM docs WHERE k = ?").bind(k).first();
const docText = row => `{"v":${row.v},"data":${row.data}}`;
const known = (db, k) => db.prepare("SELECT 1 AS x FROM docs WHERE k = ?").bind(k).first();   // a code that has a document
const UNKNOWN = "code inconnu du serveur : synchronise d’abord cet appareil";

function wavInfo(buf) {
  // a WAV of PCM, 16 bits, one or two channels: {sec, rate}, or null
  const b = new DataView(buf), str = (o, n) => String.fromCharCode(...new Uint8Array(buf, o, n));
  if (buf.byteLength < 44 || str(0, 4) !== "RIFF" || str(8, 4) !== "WAVE") return null;
  let fmt = null, data = 0;
  for (let o = 12; o + 8 <= buf.byteLength;) {
    const id = str(o, 4), size = b.getUint32(o + 4, true);
    if (id === "fmt " && size >= 16 && o + 24 <= buf.byteLength)
      fmt = { tag: b.getUint16(o + 8, true), ch: b.getUint16(o + 10, true), rate: b.getUint32(o + 12, true), bits: b.getUint16(o + 22, true) };
    if (id === "data") { data = Math.min(size, buf.byteLength - o - 8); break; }
    o += 8 + size + (size & 1);
  }
  if (!fmt || fmt.tag !== 1 || fmt.bits !== 16 || fmt.ch < 1 || fmt.ch > 2 || fmt.rate < 8000 || fmt.rate > 48000 || !data) return null;
  return { sec: data / (fmt.rate * fmt.ch * 2), rate: fmt.rate };
}
const B64 = new TextEncoder().encode("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/");
function base64(buf) {
  // a recording in base64, by a table (btoa over a string of its bytes takes twice the CPU time, and a request has little)
  const u = new Uint8Array(buf), n = u.length, out = new Uint8Array(Math.ceil(n / 3) * 4);
  let i = 0, j = 0;
  for (; i + 2 < n; i += 3) {
    const x = (u[i] << 16) | (u[i + 1] << 8) | u[i + 2];
    out[j++] = B64[x >> 18]; out[j++] = B64[(x >> 12) & 63]; out[j++] = B64[(x >> 6) & 63]; out[j++] = B64[x & 63];
  }
  if (i < n) {                                     // one or two bytes left: padded with =
    const two = i + 1 < n, x = (u[i] << 16) | ((two ? u[i + 1] : 0) << 8);
    out[j++] = B64[x >> 18]; out[j++] = B64[(x >> 12) & 63]; out[j++] = two ? B64[(x >> 6) & 63] : 61; out[j++] = 61;
  }
  return new TextDecoder().decode(out);
}
async function ear(req, env, k) {
  // what Whisper understood of a recording, for a code the server knows, within the limits of the day
  if (!env.AI) return send({ error: "reconnaissance vocale non liée (liaison Workers AI, variable AI)" }, 501);
  if (!(await known(env.DB, k))) return send({ error: UNKNOWN }, 403);
  if (+(req.headers.get("Content-Length") || 0) > EAR_BYTES) return send({ error: "enregistrement trop long" }, 413);
  const buf = await req.arrayBuffer();
  if (buf.byteLength > EAR_BYTES) return send({ error: "enregistrement trop long" }, 413);
  const wav = wavInfo(buf);
  if (!wav) return send({ error: "il faut un enregistrement WAV (PCM, 16 bits)" }, 400);
  if (wav.sec > EAR_SEC) return send({ error: "enregistrement trop long" }, 413);
  if (wav.sec < 0.2) return send({ error: "enregistrement trop court" }, 400);
  const now = Date.now(), day = new Date(now).toISOString().slice(0, 10), old = new Date(now - 2 * 86400e3).toISOString().slice(0, 10);
  const calls = Math.max(1, +env.EAR_CALLS || 300), secs = Math.max(1, +env.EAR_MIN || 150) * 60, sec = Math.round(wav.sec * 100) / 100;
  // the call counted before Whisper runs, if the limits of the day allow it (two calls at once cannot both take the last place)
  const out = await env.DB.batch([
    env.DB.prepare("INSERT INTO ecoute (jour, k, n, sec) SELECT ?, ?, 1, ? WHERE (SELECT coalesce(sum(sec), 0) FROM ecoute WHERE jour = ?) + ? <= ? " +
      "AND (SELECT coalesce(max(n), 0) FROM ecoute WHERE jour = ? AND k = ?) < ? ON CONFLICT (jour, k) DO UPDATE SET n = n + 1, sec = sec + excluded.sec")
      .bind(day, k, sec, day, sec, secs, day, k, calls),
    env.DB.prepare("DELETE FROM ecoute WHERE jour < ?").bind(old),
  ]);
  const used = async () => {
    const r = await env.DB.prepare("SELECT (SELECT coalesce(max(n), 0) FROM ecoute WHERE jour = ? AND k = ?) AS n, (SELECT coalesce(sum(sec), 0) FROM ecoute WHERE jour = ?) AS sec")
      .bind(day, k, day).first();
    return { n: r ? r.n : 0, min: Math.max(0, Math.floor((secs - (r ? r.sec : 0)) / 60)) };
  };
  if (!(out[0] && out[0].meta && out[0].meta.changes === 1)) {
    const u = await used();
    return send({ error: u.n >= calls ? `limite du jour atteinte : ${calls} vérifications par code (variable EAR_CALLS du Worker)`
      : `limite du jour atteinte : ${Math.round(secs / 60)} minutes d’écoute pour le serveur (variable EAR_MIN du Worker)`, ...u }, 429);
  }
  let res;
  try { res = await env.AI.run(EAR_MODEL, { audio: base64(buf), task: "transcribe", language: "zh", vad_filter: true, initial_prompt: EAR_PROMPT }); }
  catch (e) { return send({ error: "Whisper n’a pas répondu : " + (e && e.message || e) }, 502); }
  let text = String((res && res.text) || "").trim();
  if (text.replace(/[\s。.]/g, "") === EAR_PROMPT.replace(/。/g, "")) text = "";   // (nothing said: the prompt given back)
  return send({ text, sec, ...(await used()) });
}

/* the daily reminder: Web Push, encrypted (RFC 8291) and signed (VAPID, RFC 8292) with WebCrypto alone */
const REMIND_TTL = 12 * 3600;        // seconds a reminder waits for a device that is off (then the push service drops it)
const REMIND_LATE = 60;              // minutes after the hour chosen during which a reminder not sent yet still goes (a cron missed)
const REMIND_SUBS = 10;              // devices subscribed per code at most
const NB = " ", NBSP = " ";
const b64u = {
  enc: buf => base64(buf).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""),
  dec: s => Uint8Array.from(atob(String(s).replace(/-/g, "+").replace(/_/g, "/") + "===".slice((String(s).length + 3) % 4)), c => c.charCodeAt(0)),
};
const utf8 = s => new TextEncoder().encode(s);
const cat = (...a) => { const out = new Uint8Array(a.reduce((n, x) => n + x.length, 0)); let o = 0; for (const x of a) { out.set(x, o); o += x.length; } return out; };
async function hkdf(salt, ikm, info, n) {
  const key = await crypto.subtle.importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "HKDF", hash: "SHA-256", salt, info }, key, n * 8));
}
async function pushBody(sub, text) {
  // the message encrypted for one device (RFC 8291, aes128gcm, a single record): salt, record size, the server's key of
  // the moment, then the text and its delimiter, encrypted
  const ua = b64u.dec(sub.p256dh), auth = b64u.dec(sub.auth);
  const uaKey = await crypto.subtle.importKey("raw", ua, { name: "ECDH", namedCurve: "P-256" }, false, []);
  const as = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
  const asPub = new Uint8Array(await crypto.subtle.exportKey("raw", as.publicKey));
  const secret = new Uint8Array(await crypto.subtle.deriveBits({ name: "ECDH", public: uaKey }, as.privateKey, 256));
  const ikm = await hkdf(auth, secret, cat(utf8("WebPush: info\0"), ua, asPub), 32);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const cek = await hkdf(salt, ikm, utf8("Content-Encoding: aes128gcm\0"), 16), nonce = await hkdf(salt, ikm, utf8("Content-Encoding: nonce\0"), 12);
  const key = await crypto.subtle.importKey("raw", cek, "AES-GCM", false, ["encrypt"]);
  const data = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv: nonce }, key, cat(utf8(text), new Uint8Array([2]))));
  const head = new Uint8Array(21);
  head.set(salt); new DataView(head.buffer).setUint32(16, 4096); head[20] = asPub.length;
  return cat(head, asPub, data);
}
let vapidKey = null;                 // [the secrets, {pub, key}]: imported once per instance
async function vapid(env) {
  // the server's VAPID keys (secrets of the Worker), or null without them; throws if they cannot be read
  const pub = String(env.VAPID_PUBLIC || "").trim(), priv = String(env.VAPID_PRIVATE || "").trim();
  if (!pub || !priv) return null;
  if (vapidKey && vapidKey[0] === pub + " " + priv) return vapidKey[1];
  const p = b64u.dec(pub);
  if (p.length !== 65 || p[0] !== 4) throw new Error("VAPID_PUBLIC");
  const key = await crypto.subtle.importKey("jwk", { kty: "EC", crv: "P-256", x: b64u.enc(p.slice(1, 33)), y: b64u.enc(p.slice(33)), d: priv, ext: true },
    { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  vapidKey = [pub + " " + priv, { pub, key }];
  return vapidKey[1];
}
async function vapidAuth(v, endpoint, sub) {
  // RFC 8292: a token signed for the push service of this address, good for 12 hours
  const part = x => b64u.enc(utf8(JSON.stringify(x)));
  const head = part({ typ: "JWT", alg: "ES256" }) + "." + part({ aud: new URL(endpoint).origin, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub });
  const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, v.key, utf8(head));
  return `vapid t=${head}.${b64u.enc(sig)}, k=${v.pub}`;
}
async function pushTo(row, msg, env, v) {
  // one notification to one device: the push service's answer (201: taken), 0 if it did not answer
  try {
    const subject = String(env.VAPID_SUBJECT || "").trim() || row.origin;
    const res = await fetch(row.ep, { method: "POST", body: await pushBody(row, JSON.stringify(msg)), headers: {
      Authorization: await vapidAuth(v, row.ep, subject), TTL: String(REMIND_TTL), Urgency: "normal",
      "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream" } });
    return res.status;
  } catch (e) { return 0; }
}
function localOf(t, tz) {
  // the date (2026-12-07), the minute of the day and the day number (days since 1970) at the moment t in the time zone tz
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(new Date(t)).map(x => [x.type, x.value]));
  return { date: `${p.year}-${p.month}-${p.day}`, min: (+p.hour % 24) * 60 + +p.minute, day: Math.floor(Date.UTC(+p.year, +p.month - 1, +p.day) / 864e5) };
}
const plural = (n, one, many) => n + NBSP + (n > 1 ? many : one);
function carnetDue(doc, day) {
  // the questions of the HSK error notebook to take up again by this day: doc.errs (question id -> {b step, d day due, n, at};
  // no d once out of the notebook), if the document has it
  const E = doc && doc.errs;
  if (!E || typeof E !== "object" || Array.isArray(E)) return 0;
  return Object.values(E).filter(e => e && typeof e === "object" && Number.isFinite(e.d) && e.d <= day).length;
}
function remindText(doc, t, tz) {
  // what the reminder says, from the shared document. The app adds its plan at each sending: the words to see (first pass)
  // and, for the day it was made and the next ones, the words to review by then (due), counted on the active lists. The
  // app's day starts at 4:00 (dayNum); log: what was already done today; the error notebook, if the document has one.
  const day = localOf(t - 4 * 3600e3, tz).day, P = doc && doc.plan, L = doc && doc.log && doc.log[day];
  const i = P && Number.isInteger(P.day) && Array.isArray(P.due) ? day - P.day : -1;
  const done = L ? (+L.n || 0) + (+L.r || 0) : 0, carnet = carnetDue(doc, day);
  let body;
  if (i >= 0 && i < P.due.length) {
    const rev = Math.max(0, +P.due[i] || 0), see = Math.max(0, +P.voir || 0);
    const what = [rev ? plural(rev, "mot", "mots") + " à revoir" : "", see ? (rev ? see : plural(see, "mot", "mots")) + " à voir" : ""].filter(Boolean).join(" et ");
    body = what ? (done ? `Déjà ${plural(done, "révision", "révisions")} aujourd’hui${NB}; encore ${what}.` : `Aujourd’hui${NB}: ${what}.`)
      : done ? `Révisions du jour faites (${plural(done, "carte", "cartes")}).` : `Rien à revoir aujourd’hui${NB}: une évaluation, ou une nouvelle liste${NB}?`;
  } else body = done ? `Déjà ${plural(done, "révision", "révisions")} aujourd’hui.` : "C’est l’heure de réviser.";
  if (carnet) body += ` Carnet d’erreurs${NB}: ${plural(carnet, "question", "questions")} à revoir.`;
  return { title: "Révisions du jour", body };
}
function cleanPlan(p) {
  // the plan an app sends with a subscription or a trial ({day, at, voir, due}), or null
  if (!p || typeof p !== "object" || !Number.isInteger(p.day) || !Array.isArray(p.due) || p.due.length > 60) return null;
  const n = x => (Number.isFinite(+x) && +x >= 0 ? Math.round(+x) : 0);
  return { day: p.day, at: Number.isFinite(p.at) ? p.at : Date.now(), voir: n(p.voir), due: p.due.map(n) };
}
async function docOfCode(env, k) {
  // what remindText reads of a code's document: its plan, its days, its error notebook (SQLite takes them out: the whole
  // document, up to 1 MB, would be parsed for so little); null without one
  try {
    const row = await env.DB.prepare("SELECT json_extract(data, '$.plan') AS plan, json_extract(data, '$.log') AS log, json_extract(data, '$.errs') AS errs FROM docs WHERE k = ?").bind(k).first();
    const of = t => (typeof t === "string" ? JSON.parse(t) : null);
    return row ? { plan: of(row.plan), log: of(row.log), errs: of(row.errs) } : null;
  } catch (e) { return null; }
}
const gone = status => status === 404 || status === 410;     // the push service no longer knows this device
async function remind(req, env, k, test) {
  // GET: the public key; PUT: subscribe or unsubscribe a device; POST …/essai: the reminder now
  let v;
  try { v = await vapid(env); } catch (e) { return send({ error: "clés VAPID illisibles (secrets VAPID_PUBLIC et VAPID_PRIVATE du Worker)" }, 500); }
  if (!v) return send({ error: "rappel pas installé sur le serveur : il manque les clés VAPID (secrets VAPID_PUBLIC et VAPID_PRIVATE du Worker)" }, 501);
  if (test ? req.method !== "POST" : !["GET", "PUT"].includes(req.method)) return send({ error: "méthode refusée" }, 405);
  if (!(await known(env.DB, k))) return send({ error: UNKNOWN }, 403);
  if (req.method === "GET") return send({ key: v.pub });
  const text = await req.text();
  let body = null;
  try { body = text.length < 8192 ? JSON.parse(text) : null; } catch (e) {}
  if (!body || typeof body !== "object") return send({ error: "JSON illisible" }, 400);
  // the plan of the device that subscribes or tries, into the document if it is newer than the one there (a document
  // written by a version from before the reminder has none); the version does not change: the apps leave the plan out
  const plan = cleanPlan(body.plan);
  if (plan) await env.DB.prepare("UPDATE docs SET data = json_set(data, '$.plan', json(?)) WHERE k = ? AND coalesce(json_extract(data, '$.plan.at'), 0) < ?")
    .bind(JSON.stringify(plan), k, plan.at).run();
  if (test) {
    const row = await env.DB.prepare("SELECT * FROM rappels WHERE ep = ? AND k = ?").bind(String(body.endpoint || ""), k).first();
    if (!row) return send({ error: "cet appareil n’est pas abonné au rappel sur le serveur" }, 404);
    const status = await pushTo(row, remindText(await docOfCode(env, k), Date.now(), row.tz), env, v);
    if (gone(status)) {
      await env.DB.prepare("DELETE FROM rappels WHERE ep = ?").bind(row.ep).run();
      return send({ error: "abonnement expiré : coupe puis rallume le rappel", status }, 410);
    }
    if (status < 200 || status > 299) return send({ error: status ? `le service de notifications a refusé l’envoi (${status})` : "le service de notifications ne répond pas", status }, 502);
    return send({ ok: true, status });
  }
  if (body.off) {
    await env.DB.prepare("DELETE FROM rappels WHERE ep = ? AND k = ?").bind(String(body.endpoint || ""), k).run();
    return send({ ok: true });
  }
  const s = body.sub, keys = s && s.keys, ep = String((s && s.endpoint) || ""), at = body.at, tz = String(body.tz || "");
  if (ep.length > 1024 || !(/^https:\/\/[^/]+\//.test(ep) || (env.PUSH_TEST && /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?\//.test(ep))))
    return send({ error: "adresse d’abonnement refusée" }, 400);
  try {
    const ua = b64u.dec(keys.p256dh), auth = b64u.dec(keys.auth);
    if (ua.length !== 65 || auth.length < 16) throw new Error();
    await crypto.subtle.importKey("raw", ua, { name: "ECDH", namedCurve: "P-256" }, false, []);
  } catch (e) { return send({ error: "clés d’abonnement illisibles" }, 400); }
  if (!Number.isInteger(at) || at < 0 || at >= 1440) return send({ error: "heure illisible (minutes après minuit)" }, 400);
  let L;
  try { L = localOf(Date.now(), tz); } catch (e) { return send({ error: "fuseau horaire inconnu" }, 400); }
  const n = await env.DB.prepare("SELECT count(*) AS n FROM rappels WHERE k = ? AND ep <> ? AND ep <> ?").bind(k, ep, String(body.old || "")).first();
  if (n && n.n >= REMIND_SUBS) return send({ error: `déjà ${REMIND_SUBS} appareils abonnés pour ce code` }, 403);
  // an hour already past today: the first reminder tomorrow; one already sent today is not sent again
  const origin = /^https?:\/\/[^/\s]+$/.test(req.headers.get("Origin") || "") ? req.headers.get("Origin") : new URL(req.url).origin;
  const list = [env.DB.prepare("INSERT INTO rappels (ep, k, p256dh, auth, at, tz, origin, last, err, made) VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', ?) " +
    "ON CONFLICT (ep) DO UPDATE SET k = excluded.k, p256dh = excluded.p256dh, auth = excluded.auth, at = excluded.at, tz = excluded.tz, " +
    "origin = excluded.origin, last = max(rappels.last, excluded.last), err = ''")
    .bind(ep, k, String(keys.p256dh), String(keys.auth), at, tz, origin, L.min >= at ? L.date : "", Date.now())];
  if (body.old && body.old !== ep) list.push(env.DB.prepare("DELETE FROM rappels WHERE ep = ? AND k = ?").bind(String(body.old), k));
  await env.DB.batch(list);
  return send({ ok: true, at, tz, n: (n ? n.n : 0) + 1 });
}
async function remindAll(env, t) {
  // the cron: each device whose hour has come today (in its time zone) and that has not had today's reminder yet
  if (!env.DB) return { due: 0, sent: 0 };
  await tables(env.DB);
  let v = null;
  try { v = await vapid(env); } catch (e) {}
  if (!v) return { due: 0, sent: 0 };
  const { results } = await env.DB.prepare("SELECT * FROM rappels").all();
  const due = [];
  for (const row of results || []) {
    let L;
    try { L = localOf(t, row.tz); } catch (e) { continue; }
    if (row.last !== L.date && L.min >= row.at && L.min < row.at + REMIND_LATE) due.push([row, L]);
  }
  // the documents read once per code, the pushes sent together, what they did written in one batch
  const docs = new Map(await Promise.all([...new Set(due.map(([row]) => row.k))].map(async k => [k, await docOfCode(env, k)])));
  const got = await Promise.all(due.map(([row]) => pushTo(row, remindText(docs.get(row.k), t, row.tz), env, v)));
  let sent = 0;
  const writes = due.map(([row, L], i) => {
    const status = got[i];
    if (gone(status)) return env.DB.prepare("DELETE FROM rappels WHERE ep = ?").bind(row.ep);
    if (status >= 200 && status < 300) { sent++; return env.DB.prepare("UPDATE rappels SET last = ?, err = '' WHERE ep = ?").bind(L.date, row.ep); }
    return env.DB.prepare("UPDATE rappels SET err = ? WHERE ep = ?").bind(String(status || "pas de réponse"), row.ep);   // tried again at the next cron
  });
  if (writes.length) await env.DB.batch(writes);
  return { due: due.length, sent };
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (!env.DB) return send({ error: "base D1 non liée (variable DB)" }, 500);
    const url = new URL(req.url), path = url.pathname.replace(/\/+$/, "");
    try {
      await tables(env.DB);
      if (path === "/sante" && req.method === "GET") return send('"ok"');
      const m = /^\/p\/([0-9a-f]{64})(\/copies(?:\/(\d{1,16}))?|\/ecoute|\/rappel(\/essai)?)?$/.exec(path);
      if (!m) return send({ error: "adresse inconnue" }, 404);
      const k = m[1];

      if (m[2] === "/ecoute") return req.method === "POST" ? await ear(req, env, k) : send({ error: "méthode refusée" }, 405);
      if (m[2] && m[2].startsWith("/rappel")) return await remind(req, env, k, !!m[4]);

      if (m[2]) {                    // the daily copies
        if (req.method !== "GET") return send({ error: "méthode refusée" }, 405);
        if (m[3]) {
          const row = await env.DB.prepare("SELECT at, v, data FROM copies WHERE k = ? AND at = ?").bind(k, +m[3]).first();
          return row ? send(`{"at":${row.at},"v":${row.v},"data":${row.data}}`) : send({ error: "copie introuvable" }, 404);
        }
        const { results } = await env.DB.prepare("SELECT at, v, length(data) AS size FROM copies WHERE k = ? ORDER BY at DESC").bind(k).all();
        return send({ copies: results || [] });
      }

      if (req.method === "GET") {
        const row = await current(env.DB, k);
        if (!row) return send({ v: 0, data: null });
        if (url.searchParams.get("have") === String(row.v)) return send({ v: row.v });
        return send(docText(row));
      }

      if (req.method === "PUT") {
        if (+(req.headers.get("Content-Length") || 0) > 2 * MAX) return send({ error: "document trop gros" }, 413);
        const text = await req.text();
        if (text.length > 2 * MAX) return send({ error: "document trop gros" }, 413);
        let body;
        try { body = JSON.parse(text); } catch (e) { return send({ error: "JSON illisible" }, 400); }
        if (!body || !Number.isInteger(body.v) || body.v < 0 || !body.data || typeof body.data !== "object" || Array.isArray(body.data))
          return send({ error: "il faut {v, data}" }, 400);
        const data = JSON.stringify(body.data), now = Date.now(), v = Math.max(body.v + 1, now);
        if (data.length > MAX) return send({ error: "document trop gros" }, 413);
        let res;
        if (body.v === 0) {
          res = await env.DB.prepare("INSERT INTO docs (k, v, data, at) SELECT ?, ?, ?, ? WHERE (SELECT count(*) FROM docs) < ? ON CONFLICT (k) DO NOTHING")
            .bind(k, v, data, now, +env.MAX_CODES || 5).run();
        } else {
          // the version about to be replaced is kept as a copy if the last copy is older than COPY_EVERY
          const out = await env.DB.batch([
            env.DB.prepare("INSERT OR IGNORE INTO copies (k, at, v, data) SELECT k, ?, v, data FROM docs WHERE k = ? AND v = ? " +
              "AND NOT EXISTS (SELECT 1 FROM copies WHERE k = ? AND at > ?)").bind(now, k, body.v, k, now - COPY_EVERY),
            env.DB.prepare("UPDATE docs SET v = ?, data = ?, at = ? WHERE k = ? AND v = ?").bind(v, data, now, k, body.v),
            env.DB.prepare("DELETE FROM copies WHERE k = ? AND at NOT IN (SELECT at FROM copies WHERE k = ? ORDER BY at DESC LIMIT ?)").bind(k, k, COPIES),
          ]);
          res = out[1];
        }
        if (res && res.meta && res.meta.changes === 1) return send({ v });
        const row = await current(env.DB, k);       // someone wrote in between: here is what the server has now
        if (!row && body.v === 0) return send({ error: "serveur complet : il a déjà tous les codes qu’il accepte (MAX_CODES)" }, 403);
        return send(row ? docText(row) : { v: 0, data: null }, 409);
      }
      return send({ error: "méthode refusée" }, 405);
    } catch (e) {
      if (/no such table/i.test(String(e && e.message))) ready = null;   // the base was emptied: the tables again next time
      return send({ error: "erreur du serveur : " + (e && e.message || e) }, 500);
    }
  },
  // the cron trigger (every 15 minutes): the daily reminders whose hour has come
  scheduled(event, env, ctx) {
    const job = remindAll(env, (event && event.scheduledTime) || Date.now());
    if (ctx && ctx.waitUntil) ctx.waitUntil(job.catch(() => {}));
    return job;
  },
};
