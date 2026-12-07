/* 形音义 : service worker.
   Réseau d’abord (4 s au plus), copie locale sinon : l’appli marche hors ligne et prend d’elle-même
   les listes de mots mises à jour dans decks/ dès qu’il y a du réseau. */
const VERSION = "422b433402";
const CACHE = "xingyinyi-" + VERSION;
const CORE = ["index.html", "manifest.webmanifest", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "icon-maskable-512.png"];
const EXTRA = ["fonts/andika-400-ext.woff2", "fonts/andika-400-latin.woff2", "fonts/andika-700-ext.woff2", "fonts/andika-700-latin.woff2", "fonts/wenkai.woff2", "decks/decks.json", "decks/perso.tsv", "decks/hsk3.tsv", "decks/hsk2.tsv", "decks/hsk1.tsv", "decks/hsk30-1.tsv", "decks/hsk30-2.tsv", "decks/hsk30-3.tsv", "decks/hsk4.tsv", "decks/hsk30-4.tsv", "decks/hsk5.tsv", "decks/hsk30-5.tsv", "decks/hsk6.tsv", "decks/hsk30-6.tsv", "exos/ecrit4.json", "exos/exam4.json", "exos/gram4.json", "exos/hsk3.json", "exos/mots4.json", "exos/oral4.json"];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(async cache => {
    await cache.addAll(CORE.map(u => new Request(u, { cache: "reload" })));
    await Promise.all(EXTRA.map(u => cache.add(new Request(u, { cache: "reload" })).catch(() => {})));
  }).then(() => self.skipWaiting()));
});

self.addEventListener("activate", event => {
  event.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith("xingyinyi-") && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

function keyOf(url) {
  const u = new URL(url);
  u.search = ""; u.hash = "";
  if (u.pathname.endsWith("/")) u.pathname += "index.html";
  return u.href;
}
function clean(res) {   // a redirected response cannot answer a page navigation
  return res.redirected ? res.blob().then(b => new Response(b, { status: res.status, statusText: res.statusText, headers: res.headers })) : res;
}

self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET" || new URL(req.url).origin !== self.location.origin) return;
  if (new URL(req.url).pathname.includes("/traits/")) return;   // the stroke order: kept by the app itself (traits-xingyinyi)
  const key = keyOf(req.url);
  const network = fetch(req.url, { cache: "no-cache", credentials: "same-origin" });
  // keep a copy of every good answer, even when it arrives after the 4 s fallback
  event.waitUntil(network.then(res => {
    if (!res.ok) return;
    const copy = res.clone();
    return caches.open(CACHE).then(cache => cache.put(key, copy));
  }).catch(() => {}));
  event.respondWith(answer(req, key, network));
});

async function answer(req, key, network) {
  const cached = await caches.open(CACHE).then(cache => cache.match(key));
  const net = network.then(res => (req.mode === "navigate" ? clean(res) : res));
  if (!cached) return net.catch(() => Response.error());
  return new Promise(resolve => {
    const timer = setTimeout(() => resolve(cached), 4000);
    net.then(res => { clearTimeout(timer); resolve(res.ok ? res : cached); },
             () => { clearTimeout(timer); resolve(cached); });
  });
}

/* The daily reminder (Réglages › Rappel chaque jour): the sync server sends it at the hour chosen, encrypted for this
   device ({title, body}); each one replaces the last (tag). Touching it opens the app on Réviser. */
self.addEventListener("push", event => {
  let m = {};
  try { m = (event.data && event.data.json()) || {}; } catch (e) {}
  event.waitUntil(showReminder(m));
});
function showReminder(m) {
  return self.registration.showNotification(String(m.title || "形音义"), {
    body: String(m.body || "C’est l’heure de réviser."), tag: "rappel", icon: "icon-192.png", badge: "icon-192.png", data: { view: "study" } });
}
self.addEventListener("notificationclick", event => {
  event.notification.close();
  event.waitUntil(openStudy());
});
async function openStudy() {
  // the app's window if it is open (it goes to Réviser: message « rappel »), otherwise a new one, which starts there
  const wins = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
  const w = wins.find(c => c.focused) || wins[0];
  if (!w) return self.clients.openWindow("./");
  w.postMessage({ rappel: true });
  return w.focus().catch(() => {});
}
