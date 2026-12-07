# Serveur de synchronisation

La mise en place, pas à pas, est dans le guide principal : `LISEZMOI.md`, section 7.4. Ce fichier
décrit le fonctionnement.

| Fichier | Rôle |
|---|---|
| `worker.mjs` | Le serveur : un Cloudflare Worker relié à une base D1 sous le nom `DB` et, pour la prononciation vérifiée en ligne, à Workers AI sous le nom `AI`. À coller tel quel dans l’éditeur de Cloudflare. |
| `serveur_local.mjs` | Le même serveur sur l’ordinateur, la base D1 imitée par `node:sqlite` (Node 22.13 ou plus), Whisper par une réponse factice : `node outils/sync/serveur_local.mjs [--port 8787] [--base fichier.sqlite] [--whisper "texte"] [--sans-ia]`. Sert aux tests. |

## Ce que garde le serveur

Une ligne par code commun : `docs (k, v, data, at)`. `k` est l’empreinte SHA-256 de
`"xingyinyi:" + code` (le code ne quitte jamais l’appareil), `v` un numéro de version, `data` le
document JSON partagé (progression, historique, mots, listes, corrections, réglages). Une copie de la
version remplacée va dans `copies (k, at, v, data)` si la dernière a plus de 20 heures ; 30 copies au
plus par code. Les tables se créent au premier appel.

## Adresses

| Requête | Réponse |
|---|---|
| `GET /sante` | `"ok"` si la base répond |
| `GET /p/<clé>?have=<v>` | `{v, data}`, ou `{v}` seul si l’appareil a déjà la version `v`, ou `{v: 0, data: null}` |
| `PUT /p/<clé>` avec `{v, data}` | `{v: v + 1}` si le serveur en est toujours à `v` (`v = 0` : premier envoi), sinon **409** et `{v, data}` actuels |
| `GET /p/<clé>/copies` | `{copies: [{at, v, size}]}`, de la plus récente à la plus ancienne |
| `GET /p/<clé>/copies/<at>` | `{at, v, data}` |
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

## Tests

```powershell
node tests\test_serveur_sync.mjs      # le serveur seul, sans réseau
py tests\test_sync.py                 # deux appareils (téléphone et ordinateur) et le serveur local
py tests\test_hsk.py                  # entre autres, la prononciation vérifiée en ligne (Whisper factice)
```
