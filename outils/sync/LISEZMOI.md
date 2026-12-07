# Serveur de synchronisation

La mise en place, pas à pas, est dans le guide principal : `LISEZMOI.md`, section 7.4. Ce fichier
décrit le fonctionnement.

| Fichier | Rôle |
|---|---|
| `worker.mjs` | Le serveur : un Cloudflare Worker relié à une base D1 sous le nom `DB` et, pour la prononciation vérifiée en ligne, à Workers AI sous le nom `AI` ; pour le rappel chaque jour, les secrets `VAPID_PUBLIC` et `VAPID_PRIVATE` et un déclencheur Cron `*/15 * * * *`. À coller tel quel dans l’éditeur de Cloudflare. |
| `serveur_local.mjs` | Le même serveur sur l’ordinateur, la base D1 imitée par `node:sqlite` (Node 22.13 ou plus), Whisper et le service de notifications par des imitations : `node outils/sync/serveur_local.mjs [--port 8787] [--base fichier.sqlite] [--whisper "texte"] [--sans-ia] [--sans-vapid]`. Sert aux tests. |
| `cles_vapid.mjs` | Fabrique une paire de clés VAPID (`node outils/sync/cles_vapid.mjs`), à mettre en secrets du Worker. |

## Ce que garde le serveur

Une ligne par code commun : `docs (k, v, data, at)`. `k` est l’empreinte SHA-256 de
`"xingyinyi:" + code` (le code ne quitte jamais l’appareil), `v` un numéro de version, `data` le
document JSON partagé (progression, historique, mots, listes, corrections, réglages). Une copie de la
version remplacée va dans `copies (k, at, v, data)` si la dernière a plus de 20 heures ; 30 copies au
plus par code. Pour le rappel chaque jour : `rappels (ep, k, p256dh, auth, at, tz, origin, last, err, made)`, une ligne
par appareil abonné (son adresse de notification, ses clés de chiffrement, l’heure en minutes après minuit, son fuseau
horaire, l’origine du site, le jour du dernier envoi, la dernière erreur du service de notifications). Les tables se
créent au premier appel.

## Adresses

| Requête | Réponse |
|---|---|
| `GET /sante` | `"ok"` si la base répond |
| `GET /p/<clé>?have=<v>` | `{v, data}`, ou `{v}` seul si l’appareil a déjà la version `v`, ou `{v: 0, data: null}` |
| `PUT /p/<clé>` avec `{v, data}` | `{v: v + 1}` si le serveur en est toujours à `v` (`v = 0` : premier envoi), sinon **409** et `{v, data}` actuels |
| `GET /p/<clé>/copies` | `{copies: [{at, v, size}]}`, de la plus récente à la plus ancienne |
| `GET /p/<clé>/copies/<at>` | `{at, v, data}` |
| `GET /p/<clé>/rappel` | `{key}` : la clé publique VAPID, pour abonner l’appareil ; **403** code sans document ici, **501** pas de clés VAPID |
| `PUT /p/<clé>/rappel` avec `{sub, at, tz, old, plan}` | abonne l’appareil (`sub` : `{endpoint, keys: {p256dh, auth}}` ; `at` : minutes après minuit ; `tz` : fuseau ; `old` : son adresse d’avant, retirée ; `plan` : mis dans le document s’il est plus récent) : `{ok, at, tz, n}` ; **400** adresse, clés, heure ou fuseau illisibles, **403** déjà 10 appareils |
| `PUT /p/<clé>/rappel` avec `{endpoint, off: true}` | désabonne l’appareil : `{ok}` |
| `POST /p/<clé>/rappel/essai` avec `{endpoint, plan}` | le rappel, tout de suite : `{ok, status}` ; **404** pas abonné, **410** abonnement expiré (retiré), **502** refusé par le service de notifications |
| `POST /p/<clé>/ecoute` avec un WAV | `{text, sec, n, min}` : ce que Whisper a compris, la durée, les vérifications du code aujourd’hui, les minutes d’écoute qui restent au serveur aujourd’hui ; **400** pas un WAV PCM 16 bits, **403** code sans document ici, **413** plus de 130 secondes, **429** limite du jour, **501** pas de liaison `AI`, **502** Whisper n’a pas répondu |

Le serveur ne fusionne rien : le 409 évite seulement qu’un appareil écrase ce qu’un autre vient
d’envoyer. L’appli (`index.html`, section « sync between devices ») garde le dernier document reçu
ou envoyé (sa « base »), fusionne mot par mot ce qui a changé de chaque côté depuis, et renvoie le
résultat. Documents de 1,9 Mo au plus (D1 : 2 Mo par ligne).

## La prononciation vérifiée en ligne (Whisper)

Avec le réglage « Vérifier ma prononciation en ligne » (Réglages › Synchroniser les appareils, propre à
chaque appareil, coupé au départ), l’appli envoie chaque enregistrement de l’oral du HSK 4 à
`POST /p/<clé>/ecoute` : le son seul, en WAV PCM 16 bits, mono, 16 kHz, sans les silences du début et de la
fin (`hearWav`), dans une requête simple (pas d’en-tête `Content-Type`, donc pas de requête préalable
CORS). Le serveur vérifie que le code a un document (la même clé que la synchronisation), la taille (130
secondes au plus), puis compte l’appel avant de le passer à Whisper :
`env.AI.run("@cf/openai/whisper-large-v3-turbo", {audio: <le WAV en base64>, task: "transcribe",
language: "zh", vad_filter: true, initial_prompt: "以下是普通话的句子。"})`. La phrase d’amorce, en
caractères simplifiés, l’empêche d’écrire en traditionnels ; le texte attendu n’est jamais envoyé
(Whisper le recopierait, même mal prononcé). L’appli compare elle-même le texte rendu au texte attendu.

Rien n’est gardé que les comptes du jour : `ecoute (jour, k, n, sec)`, le jour en UTC (l’heure à laquelle
Cloudflare remet son quota à zéro), effacés après deux jours. Limites, dans les variables du Worker :
`EAR_CALLS` vérifications par jour et par code (300 par défaut), `EAR_MIN` minutes d’écoute par jour
pour tout le serveur (150 par défaut). Whisper large-v3-turbo coûte 46,63 « neurons » par minute
d’enregistrement, et l’offre gratuite en donne 10 000 par jour : environ 214 minutes.

Le serveur local remplace Whisper par une réponse factice : le texte de `--whisper` (« 你好。 » sans
lui), `--sans-ia` pour l’essayer sans liaison. Les tests la règlent pendant qu’il tourne :
`PUT /__whisper {text, fail, wait, off}` (le texte rendu, une erreur, une attente en ms, pas de liaison) ;
`GET /__whisper` donne le nombre d’appels et le dernier (langue, taux d’échantillonnage, durée). Ces
deux adresses n’existent que sur le serveur local.

## Le rappel chaque jour (Web Push)

Avec le réglage « Rappel chaque jour » (Réglages › Synchroniser les appareils, propre à chaque appareil), l’appli abonne
l’appareil aux notifications (`pushManager.subscribe` avec la clé publique VAPID du serveur) et donne au serveur son
adresse de notification (chez Apple pour un iPhone : `https://web.push.apple.com/…`), ses clés de chiffrement, l’heure
choisie et son fuseau horaire. Le déclencheur Cron (`scheduled`, toutes les 15 minutes) envoie à chaque appareil dont
l’heure est venue, dans son fuseau, et qui n’a pas encore eu le rappel du jour (jusqu’à une heure après, si un passage a
manqué) un message `{title, body}` :

- chiffré pour l’appareil (RFC 8291, `aes128gcm` : clé éphémère ECDH P-256, HKDF, AES-128-GCM ; un seul bloc de 4 096
  octets au plus) : le service de notifications ne peut pas le lire ;
- signé par le serveur (VAPID, RFC 8292 : un jeton ES256 pour l’origine du service, valable 12 heures, et la clé publique
  dans l’en-tête `Authorization: vapid t=…, k=…`) ; `TTL` de 12 heures : un appareil éteint le reçoit en se rallumant ;
- tout avec WebCrypto, sans bibliothèque.

Le texte vient du document du code : `plan` (`{day, at, voir, due}`, ajouté par l’appli à chaque document qu’elle envoie et
retiré de chaque document qu’elle reçoit : ce n’est jamais un changement à fusionner ; `due[i]` = mots à revoir le jour
`day + i` au plus tard, sur 14 jours), `log[jour]` (révisions déjà faites), `errs` (le carnet d’erreurs du HSK : les questions
dont le jour dû `d` est passé). Le jour de l’appli commence à 4 h, dans le fuseau de l’appareil. Un plan absent ou trop
ancien : « C’est l’heure de réviser. » Un appareil que le service ne connaît plus (404, 410) est retiré ; une autre erreur
est notée et le prochain passage réessaie.

Clés : `node outils/sync/cles_vapid.mjs` écrit `VAPID_PUBLIC` (point P-256 non compressé, 65 octets, base64url) et
`VAPID_PRIVATE` (32 octets, base64url) ; le format est celui de `web-push generate-vapid-keys`. `VAPID_SUBJECT`
(facultatif, `https://…` ou `mailto:…`) : sans lui, l’origine du site d’où l’appareil s’est abonné.

Le serveur local fabrique ses clés à chaque démarrage (ou prend celles des variables d’environnement ; `--sans-vapid` :
aucune) et accepte des adresses en `http://localhost` (variable `PUSH_TEST`). Adresses du serveur local seulement :
`POST /__push/<nom>` (le faux service de notifications : garde l’envoi et répond 201, ou ce qui a été demandé),
`GET /__push` (`{got: [{to, at, status, headers, body}], key}`), `PUT /__push {status: {<nom>: 410}, clear}`,
`POST /__cron {at}` (le déclencheur, comme s’il était l’heure `at`, en ms : `{due, sent}`).

## Tests

```powershell
node tests\test_serveur_sync.mjs      # le serveur seul, sans réseau
py tests\test_sync.py                 # deux appareils (téléphone et ordinateur) et le serveur local ; un troisième pour le rappel chaque jour
py tests\test_hsk.py                  # entre autres, la prononciation vérifiée en ligne (Whisper factice)
```
