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
  ]).catch(e => { ready = null; throw e; });
  return ready;
}
const current = (db, k) => db.prepare("SELECT v, data FROM docs WHERE k = ?").bind(k).first();
const docText = row => `{"v":${row.v},"data":${row.data}}`;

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
function base64(buf) {
  const u = new Uint8Array(buf);
  let s = "";
  for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
  return btoa(s);
}
async function ear(req, env, k) {
  // what Whisper understood of a recording, for a code the server knows, within the limits of the day
  if (!env.AI) return send({ error: "reconnaissance vocale non liée (liaison Workers AI, variable AI)" }, 501);
  if (!(await env.DB.prepare("SELECT 1 AS x FROM docs WHERE k = ?").bind(k).first()))
    return send({ error: "code inconnu du serveur : synchronise d’abord cet appareil" }, 403);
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

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (!env.DB) return send({ error: "base D1 non liée (variable DB)" }, 500);
    const url = new URL(req.url), path = url.pathname.replace(/\/+$/, "");
    try {
      await tables(env.DB);
      if (path === "/sante" && req.method === "GET") return send('"ok"');
      const m = /^\/p\/([0-9a-f]{64})(\/copies(?:\/(\d{1,16}))?|\/ecoute)?$/.exec(path);
      if (!m) return send({ error: "adresse inconnue" }, 404);
      const k = m[1];

      if (m[2] === "/ecoute") return req.method === "POST" ? await ear(req, env, k) : send({ error: "méthode refusée" }, 405);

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
};
