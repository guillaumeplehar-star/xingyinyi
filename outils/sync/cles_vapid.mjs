// 形音义 : fabrique les clés VAPID du rappel chaque jour (notifications Web Push), à mettre en secrets du Worker.
//
//   node outils/sync/cles_vapid.mjs
//
// Écrit deux lignes : VAPID_PUBLIC (la clé publique, 65 octets en base64url, que l'appli reçoit du serveur) et VAPID_PRIVATE
// (la clé privée, 32 octets en base64url, qui signe chaque envoi : elle ne doit aller que dans les secrets du Worker). Une
// nouvelle paire chaque fois : la changer oblige chaque appareil à couper puis rallumer son rappel.

const pair = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
const pub = Buffer.from(await crypto.subtle.exportKey("raw", pair.publicKey)).toString("base64url");
const priv = (await crypto.subtle.exportKey("jwk", pair.privateKey)).d;
process.stdout.write(`VAPID_PUBLIC  ${pub}\nVAPID_PRIVATE ${priv}\n`);
