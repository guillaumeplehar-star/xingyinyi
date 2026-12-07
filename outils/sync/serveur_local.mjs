// 形音义 : le serveur de synchronisation (worker.mjs) sur cet ordinateur, pour les tests et pour essayer sans Cloudflare.
// La base D1 est imitée par node:sqlite (Node 22.13 ou plus), Whisper (Workers AI) par une réponse factice.
//
//   node outils/sync/serveur_local.mjs [--port 8787] [--base fichier.sqlite] [--whisper "texte"] [--sans-ia]
//
// L'adresse à donner à l'appli est alors http://localhost:8787. Sans --base, la base est en mémoire. Whisper factice : il
// rend le texte de --whisper (« 你好。 » sans lui) quel que soit l'enregistrement ; --sans-ia : pas de liaison AI. Les
// tests le règlent pendant qu'il tourne (adresses de ce serveur seulement, pas du Worker) :
//   PUT /__whisper {text, fail, wait, off}   text : le texte rendu ; fail : un message d'erreur (Whisper en panne) ; wait :
//                                            sa réponse attend autant de ms ; off : pas de liaison AI. Rien : les réglages du départ
//   GET /__whisper                           {calls, last} : nombre d'appels, et le dernier ({model, task, language, bytes,
//                                            rate, sec, prompt})
// Les limites du jour se règlent comme sur Cloudflare, par les variables d'environnement EAR_CALLS, EAR_MIN (et MAX_CODES).

import http from "node:http";
import { DatabaseSync } from "node:sqlite";
import worker from "./worker.mjs";

const arg = (name, dflt) => { const i = process.argv.indexOf(name); return i > 0 ? process.argv[i + 1] : dflt; };
const port = +arg("--port", 8787), file = arg("--base", ":memory:");
const sql = new DatabaseSync(file);

// the part of the D1 API the worker uses
function statement(text, params = []) {
  return {
    bind: (...p) => statement(text, p),
    first: async () => sql.prepare(text).get(...params) ?? null,
    all: async () => ({ results: sql.prepare(text).all(...params), success: true }),
    run: async () => { const r = sql.prepare(text).run(...params); return { success: true, meta: { changes: Number(r.changes) } }; },
    _now: () => { const st = sql.prepare(text); return /^\s*select/i.test(text) ? { results: st.all(...params), meta: {} } : { meta: { changes: Number(st.run(...params).changes) } }; },
  };
}
const DB = {
  prepare: text => statement(text),
  batch: async list => {                   // D1 runs a batch as one transaction
    sql.exec("BEGIN");
    try { const out = list.map(s => s._now()); sql.exec("COMMIT"); return out; }
    catch (e) { sql.exec("ROLLBACK"); throw e; }
  },
};

// a fake Whisper: what it gives back is set by --whisper or PUT /__whisper; it reads the WAV it is given, as Cloudflare would
const START = { text: arg("--whisper", "你好。"), fail: "", wait: 0, off: process.argv.includes("--sans-ia") };
const ear = { ...START, calls: 0, last: null };
const AI = {
  async run(model, input) {
    const b = Buffer.from(String(input && input.audio || ""), "base64");
    if (b.length < 44 || b.toString("latin1", 0, 4) !== "RIFF" || b.toString("latin1", 8, 12) !== "WAVE") throw new Error("audio illisible");
    const rate = b.readUInt32LE(24), bytes = b.length;
    ear.calls++;
    ear.last = { model, task: input.task, language: input.language, prompt: input.initial_prompt, bytes, rate, sec: Math.round((bytes - 44) / (rate * 2) * 100) / 100 };
    if (ear.wait) await new Promise(ok => setTimeout(ok, ear.wait));
    if (ear.fail) throw new Error(ear.fail);
    return { text: ear.text, word_count: 1, transcription_info: { language: "zh", duration: ear.last.sec } };
  },
};

http.createServer(async (req, res) => {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  const body = chunks.length ? Buffer.concat(chunks) : undefined;
  if (req.url === "/__whisper") {                // the fake Whisper, set by the tests
    if (req.method === "PUT") {
      let set = {};
      try { set = JSON.parse(body ? body.toString("utf8") : "{}") || {}; } catch (e) {}
      Object.assign(ear, START, set);
    }
    res.writeHead(200, { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*" });
    res.end(JSON.stringify({ calls: ear.calls, last: ear.last, text: ear.text, fail: ear.fail, off: ear.off }));
    return;
  }
  const request = new Request(`http://localhost:${port}${req.url}`, {
    method: req.method, headers: req.headers, body: ["GET", "HEAD", "OPTIONS"].includes(req.method) ? undefined : body });
  const env = { DB, ...(ear.off ? {} : { AI }) };
  for (const k of ["MAX_CODES", "EAR_CALLS", "EAR_MIN"]) if (process.env[k]) env[k] = process.env[k];
  const out = await worker.fetch(request, env);
  res.writeHead(out.status, Object.fromEntries(out.headers));
  res.end(Buffer.from(await out.arrayBuffer()));
}).listen(port, "127.0.0.1", () => console.log(`serveur de synchronisation : http://localhost:${port} (base ${file}${ear.off ? ", sans Whisper" : ", Whisper factice"})`));
