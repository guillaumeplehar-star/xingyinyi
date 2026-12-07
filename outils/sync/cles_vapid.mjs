// 形音义 : fabrique les clés VAPID du rappel chaque jour (notifications Web Push), à mettre en secrets du Worker.
//
//   node outils/sync/cles_vapid.mjs
//
// Écrit deux lignes : VAPID_PUBLIC (la clé publique, 65 octets en base64url, que l'appli reçoit du serveur) et VAPID_PRIVATE
// (la clé privée, 32 octets en base64url, qui signe chaque envoi : elle ne doit aller que dans les secrets du Worker). Une
// nouvelle paire chaque fois : la changer oblige chaque appareil à couper puis rallumer son rappel.

import { pathToFileURL } from "node:url";

export async function makeVapid() {                // a new pair: {VAPID_PUBLIC, VAPID_PRIVATE} (also for serveur_local.mjs and the tests)
  const pair = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
  return { VAPID_PUBLIC: Buffer.from(await crypto.subtle.exportKey("raw", pair.publicKey)).toString("base64url"),
    VAPID_PRIVATE: (await crypto.subtle.exportKey("jwk", pair.privateKey)).d };
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const k = await makeVapid();
  process.stdout.write(`VAPID_PUBLIC  ${k.VAPID_PUBLIC}\nVAPID_PRIVATE ${k.VAPID_PRIVATE}\n`);
}
