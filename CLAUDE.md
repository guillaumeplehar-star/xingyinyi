# 形音义 : guide pour Claude Code

Appli de flashcards pour le chinois : chaque carte est un prisme à trois faces, 形 caractère,
音 pinyin, 义 sens en français, plus une phrase d'exemple 例 sous la carte. Utilisateur : Guillaume,
francophone, qui a passé le HSK 3 (format HSK 2.0) le 29 novembre 2026 et prépare le HSK 4 (3.0), sur papier, avec l'oral. Usage principal sur
iPhone, appli installée depuis Safari sur l'écran d'accueil, hors ligne. Ordinateur sous Windows
(PowerShell). Réponds en français.

**Ce dépôt est le site publié** (GitHub Pages, branche `main`, racine). Pas de framework, pas de
compilation : `index.html` contient tout le HTML, le CSS et le JavaScript. C'est le fichier à modifier.

## Fichiers

| Chemin | Rôle |
|---|---|
| `index.html` | L'appli entière (environ 2 500 lignes). |
| `sw.js` | Service worker : réseau d'abord (4 s au plus), sinon copie locale ; garde l'appli hors ligne. Montre le rappel chaque jour (`push` : `showReminder`, étiquette `rappel`) et, touché, ouvre Réviser (`notificationclick` : `openStudy`, message `{rappel: true}` à la fenêtre ouverte). |
| `manifest.webmanifest`, `*.png` | Installation sur l'écran d'accueil. |
| `fonts/` | Sous-ensembles de LXGW WenKai (police `"WK"`, environ 3 040 caractères : HSK 2.0 niveaux 1-6 et HSK 3.0) et d'Andika (police `"AndikaX"`, latin). Licence OFL. |
| `decks/` | Les listes de mots : `decks.json` et un `.tsv` par liste. Source de vérité, modifiée par Guillaume, par toi, et par le téléphone (publication via l'API GitHub). |
| `outils/decks.py` | `verifier` (renvois, mots définis deux fois…), `ajouter`, `completer` (pinyin automatique, demande pypinyin), `nouvelle-liste`. |
| `exos/hsk3.json` | Exercices de l'onglet HSK, au format du HSK 3 (2.0) sans les images : parties `e2` (vrai ou faux), `e3`, `e4` (dialogues), `l1` (phrases qui vont ensemble, par 5), `l2` (mot à placer, 6 mots et 5 phrases), `l3` (petit texte), `w1` (ordre des mots ; `g` : la fiche de la phrase), `fiches` (ordre des mots, une par règle : `{id, tag, nom, schemas: [{slots: [[zh, rôle, 1 = la règle]], zh, py, fr}], txt, ex, pieges: [{ko, zh, py, fr}]}`) ; une question ou une fiche par ligne, chaque texte `{zh, py, fr}`. Questions originales, caractères HSK 1-3 seulement (plus 王). |
| `outils/exos.py` | `verifier` (structure, caractères, réponses, blocs, phrases en double, fiches : rubriques, cinq phrases au moins, `g` connu), `ajouter <lot.txt>` (lot rédigé au format décrit en tête du fichier, `## w1 <fiche>` et `## fiche <id>` compris, une fiche de même id remplacée : pinyin ajouté par `pinyin_auto`, contrôle, écriture de `exos/hsk3.json`), `completer` (pinyin manquant). Relire le pinyin produit (noms propres, 觉 de 睡觉, mots coupés). |
| `exos/oral4.json`, `outils/oral.py`, `outils/scenes.py` | Oral du HSK 4 (3.0) et conversations : `rep` (textes à redire), `img` (images, champ `svg`), `ask` (questions, `plan`, `m` la réponse modèle), `dia` (conversations : `s` la voix de l'autre, `tours` = ses répliques ou `{o: [{cue, r, then}]}`, ce que l'élève peut répondre et ce que l'autre dit à ce choix). `oral.py` : `verifier`, `ajouter <lot.txt>` (format en tête ; pinyin par `pinyin_auto` avec les mots des listes, `WORDS`, `PROPER`, `FIX` pour ses erreurs), `completer` ; caractères HSK 3.0 niveaux 1 à 4 seulement (plus `EXTRA`). `scenes.py` dessine les images (`SCENES`, `person`) et les écrit dans le fichier. |
| `exos/ecrit4.json`, `outils/ecrit.py`, `outils/scenes_ecrit.py` | Atelier d'écriture du HSK 4 (3.0) : `phr` (`svg`, `mot`, `sep` : verbe et objet séparables, `m` les phrases modèles, `note`), `txt` (`q`, `plan`, `mots` (dans les listes 1 à 4), `tours`, `m` le texte modèle, une phrase chacun ; `at` `/` nouveau paragraphe, `<` au bord, `>` à droite), `guide` (la méthode : `txt`, `ex`, `pieges`, `grid` un texte montré dans ses cases). `ecrit.py` et `oral.py` partagent `load`, `dump`, `walk` (contrôles communs) et `cli` (`verifier`, `ajouter`, `completer`) ; `scenes_ecrit.py` dessine ses images avec les outils de `scenes.py`. |
| `exos/gram4.json`, `outils/gram.py` | Grammaire du HSK 4 (3.0) : `gram` (fiches, comme `fiches` de `hsk3.json`, plus `gr` son groupe et `pts` les points du programme qu'elle couvre), `gq` (choisir le mot : `zh`, `at`, `mot`, `opts` le juste d'abord), `gs` (construire la phrase : `blocs`, `alt` tous les autres ordres justes) ; `g` = l'id de la fiche (`gram-…`). `gram.py` : `verifier` (dont `POINTS`, la liste officielle p. 392 à 394, toute dans une fiche), `ajouter <lot.txt>` (une phrase déjà là est remplacée), `completer`. |
| `exos/mots4.json`, `outils/mots.py` | Mots qui se confondent et classificateurs du HSK 4 (3.0) : `mots` (une fiche par groupe, comme celles de `gram4.json`, plus `k` la partie de ses questions et `gr` sa famille : `forme`, `son`, `sens` ; `chose`, `fois`), `conf` (caractères ou mots qui se confondent), `clf` (classificateurs) : `zh`, `at`, `mot`, `opts` (deux à quatre, le juste d'abord), `fr`, `x` (pourquoi, montré à la correction) ; `g` = l'id de la fiche (`mots-…`). `mots.py` : `verifier` (trois questions au moins par groupe, pas de 个 parmi les classificateurs faux, aucun mot faux qui redonne une autre phrase du fichier), `ajouter <lot.txt>` (format en tête ; une fiche ou une phrase déjà là est remplacée ; caractères des niveaux 1 à 4, plus `STUDIED`), `completer` ; ses corrections du pinyin dans `oral.WORDS`. |
| `exos/exam4.json`, `outils/exam4.py` | Écoute et lecture du HSK 4 (3.0) : `t1`, `t2` (dialogues de 2 ou 4 répliques : `dia`, `q`, `opts`, `ans`), `t3` (texte dit par `s` : `t`, une question), `t4` (`t`, `qs` : deux ou trois questions), `r1`, `r2` (comme `l2` de `hsk3.json`, cinq mots, cinq phrases ou dialogues), `r3` (`txt`, une question), `r4` (`txt`, `qs`), `r5` (`zh` le texte entier, `parts` les phrases à replacer, `at` leurs places). Quatre réponses, la juste d'abord (`ans` 0 : l'appli les mélange). `sujet` : les sujets de l'examen sur papier (`{id, t1…r5, phr, txt, rep, img, ask}` : ids de ce fichier, d'`ecrit4.json` et d'`oral4.json` ; `garde` : ses exercices ne sortent nulle part avant qu'il soit passé), composés une fois pour toutes. `exam4.py` : `verifier` (dont les sujets : `SIZES`, aucun exercice dans deux sujets), `ajouter <lot.txt>` (un texte déjà là est remplacé), `completer`, `sujets` (compose ceux de `SUJETS` qui manquent). |
| `exos/lecture.json`, `outils/lecture.py`, `outils/lectures/` | Lectures graduées (onglet Pratique, « Lectures ») : `lec`, un texte par entrée : `id` (`lec-…`), `niv` (3 ou 4), `genre` (`histoire`, `vie`, `lettre`, `chine`), `serie` et `ep` (une histoire suivie), `t` (titre), `s` (phrases : `w` les mots, `[caractères, pinyin, indice dans g]`, ou la ponctuation ; `py`, `fr`, `p` nouveau paragraphe), `g` (`[sens dans le texte, niveau]` : 0 dans celui du texte, sinon le sien, 9 hors des listes HSK 3.0, -1 nom propre), `qs` (questions, la bonne réponse d'abord), `n` (caractères), `cov` (% des mots du niveau). Source : `outils/lectures/*.txt` (un fichier par texte, format en tête de `lecture.py` : mots séparés par des espaces, `= mot : sens`, `#2` un autre sens, `[pinyin]` qui remplace le pinyin automatique) et `sens.txt` (sens communs ; `MULTI` : mots à expliquer dans chaque texte). `lecture.py` : `verifier`, `construire` (pinyin par `pinyin_auto`, `ALONE` pour un mot d'un caractère que pypinyin lit avec le suivant ; au moins `COVER_MIN` = 95 % des mots des listes HSK 3.0 du niveau ou d'en dessous ; questions avec ces caractères et ceux du texte), `mots <fichier>`, `montrer <id>`. Relire le pinyin (不 et 一 neutres d'un complément ou d'un verbe redoublé, 下来 xiàlai…). |
| `outils/hsk/` | Production des listes HSK 4-6 (2.0) et HSK 1-6 (3.0, programme 2026) : sources sous licence MIT, `inventaire.py`, `lots.py`, `revue.py`, `controle.py`, `assembler.py`, `consignes.md` (rédaction et relecture par agents), `LISEZMOI.md` ; `travail/` est ignoré par git. |
| `outils/pinyin_auto.py`, `lexique_*.tsv`, `syllabes.txt`, `caracteres_hsk1-3.txt` | Pinyin automatique aux conventions des manuels ; liste des caractères HSK 1-3. Lexiques : ton neutre noté 5 (`peng2you5` : une syllabe sans chiffre fait ignorer la ligne). `NOT_IN_SENTENCE`, `NOT_BEFORE` : mots du lexique qu'une phrase ne prend pas, ou pas devant certains caractères (把\|手机, 不好\|处理, 地\|道歉) ; à compléter quand un mot ajouté coupe une phrase de travers. |
| `outils/version_appli.py` | À lancer après toute modification de l'appli (voir plus bas). |
| `traits/`, `outils/traits.py` | Ordre des traits : `00.json`…`31.json` (caractère rangé par code % 32 → contours SVG des traits et lignes médianes, repère 1024 × 1024, y vers le haut, base à 900), `index.json` (version `v`), `ARPHICPL.TXT` (licence Arphic Public License, à garder telle quelle). Produits par `py outils\traits.py <graphics.txt>` depuis Make Me a Hanzi (github.com/skishore/makemeahanzi, fichier non gardé dans le dépôt) pour les caractères de `COVER`. |
| `outils/cles.py` | Clés (部首) des caractères pour la recherche par clé : lit la base Unihan d'Unicode (`Unihan.zip` et `CJKRadicals.txt` de unicode.org, non gardés dans le dépôt ; licence Unicode) et réécrit la ligne `const CLES = …;` de `index.html` pour les caractères de `COVER` et de `decks/` ; le nombre de traits d'un caractère vient de `traits/` (Unihan compte 艹, 辶… comme les formes anciennes : 草 10 au lieu de 9), sinon traits de la clé + traits restants. Formes de côté (`FORMS` : 亻 pour 人…) et traits des formes simplifiées (`STROKES` : 艹 3, 辶 3, 阝 2…) fixés dans l'outil. |
| `outils/sync/` | Serveur de synchronisation des appareils : `worker.mjs` (Cloudflare Worker + base D1 liée sous le nom `DB`, un document versionné par code, 409 sur une version dépassée, une copie par jour, 30 au plus ; `POST /p/<clé>/ecoute` : Whisper de Workers AI, liaison `AI`, pour la prononciation vérifiée en ligne, comptes du jour dans la table `ecoute`, limites `EAR_CALLS` et `EAR_MIN` ; rappel chaque jour : `GET`/`PUT /p/<clé>/rappel` (clé publique, abonnement, désabonnement), `POST /p/<clé>/rappel/essai`, table `rappels`, `scheduled` pour le déclencheur Cron `*/15 * * * *`, Web Push chiffré (RFC 8291, `pushBody`) et signé (VAPID, RFC 8292, `vapidAuth` ; secrets `VAPID_PUBLIC`, `VAPID_PRIVATE`, variable `VAPID_SUBJECT`) avec WebCrypto, texte `remindText` d'après `plan`, `log` et `errs` du document), `serveur_local.mjs` (le même avec `node:sqlite`, un Whisper factice, `--whisper`, `--sans-ia`, réglé par les tests sur `/__whisper`, des clés VAPID neuves, `--sans-vapid`, un faux service de notifications `/__push` et `/__cron` qui lance le déclencheur, pour les tests et pour essayer), `cles_vapid.mjs` (une paire de clés VAPID ; `makeVapid` aussi pour le serveur local et les tests), `LISEZMOI.md` (adresses ; mise en place : `LISEZMOI.md` principal, section 7.4). |
| `tests/` | Tests Playwright (`test_seance.py`, `test_seaux.py`, `test_listes.py`, `test_dico.py`, `test_affichage.py` (onglet Affichage), `test_dessin.py` (recherche en dessinant et par clé), `test_tons.py` (tons d'un mot dit, voix de synthèse, micro simulé ; la série de dix mots, au micro et à l'oreille), `test_hsk.py` (onglets HSK et Pratique : sommaires, pages, dernier item rouvert, exercice d'un onglet pendant l'autre ; voix factice ; les caractères à la main et la dictée sur les vraies listes de `decks/` ; l'oral avec un micro simulé par Chromium ; l'atelier d'écriture ; la grammaire ; les mots qui se confondent et les classificateurs ; l'écoute et la lecture ; l'examen sur papier ; le carnet d'erreurs ; le plan du jour et le Bilan ; la lecture avec le dictionnaire, les lectures graduées ; la prononciation vérifiée en ligne, serveur local et Whisper factice ; la lecture à voix haute, micro simulé et Whisper factice ; l'écoute en continu, voix françaises factices ; le lexique du pinyin automatique), `test_sync.py` deux appareils et le serveur local, avec le test, l'apprentissage et le carnet d'erreurs partagés, et un troisième pour le rappel chaque jour (Chromium complet, `channel="chromium"`, qui seul montre les notifications ; abonnement imité dans la page, message déchiffré, événement `push` par CDP), aides communes dans `commun.py`) et `test_serveur_sync.mjs` (le serveur seul, Node) ; `tests/donnees/decks` est une copie figée des listes d'origine, avec les anciens champs `mode`/`parJour` (ne pas la synchroniser avec `decks/` ni la modifier). |
| `LISEZMOI.md` | Guide de l'utilisateur, en français. À tenir à jour quand une fonction visible change. |

## Commandes (PowerShell : une commande par ligne, pas de `&&`)

```powershell
py -m http.server 8000                 # puis http://localhost:8000 (le service worker marche sur localhost)
py tests\test_seance.py                # séance complète, clair et sombre, hors ligne, migration (environ 2 min)
py tests\test_seaux.py                 # seaux, file, réglages des délais, évaluation, migration du planning
py tests\test_listes.py                # listes du téléphone, publication GitHub simulée (environ 1 min)
py tests\test_dico.py                  # dictionnaire : renvois, mot de plusieurs listes, Afficher, partage, publication
py tests\test_affichage.py             # Affichage : thèmes, taille du texte, police, grille, pinyin en chiffres, tons, animations
py tests\test_dessin.py                # Mots : caractère dessiné (reconnaissance sans ordre des traits ; vérification d'un dessin), au doigt et à la souris
py tests\test_tons.py                  # Tes tons : jugement des tons d'un mot de deux à quatre syllabes sur des voix de synthèse (aussi comme au téléphone), « Dire » et le panneau avec un micro simulé, la série de dix mots (Pratique › Tes tons)
py tests\test_hsk.py                   # HSK et Pratique : sommaires, plan du jour, Bilan, carnet d'erreurs, caractères à la main, dictée, grammaire, mots qui se confondent et classificateurs, écoute et lecture, examen sur papier, lecture avec le dictionnaire et à voix haute, écoute en continu, écriture, oral et conversations (HSK 4), prononciation vérifiée en ligne (serveur local, Whisper factice), chaque partie, fiches d'ordre des mots, examen blanc (pause, reprise, temps), synchronisation des résultats, hors ligne
py tests\test_sync.py                  # deux appareils synchronisés par le serveur local (demande Node 22.13 ou plus), rappel chaque jour
node tests\test_serveur_sync.mjs       # le serveur de synchronisation seul
node outils\sync\serveur_local.mjs     # le serveur de synchronisation sur http://localhost:8787
node outils\sync\cles_vapid.mjs        # les clés VAPID du rappel chaque jour, à mettre en secrets du Worker (LISEZMOI, section 7.4)
py outils\decks.py verifier            # contrôle de decks/
py outils\oral.py verifier             # contrôle de exos/oral4.json ; « ajouter <lot.txt> » pour des textes, questions, images ou conversations
py outils\ecrit.py verifier            # contrôle de exos/ecrit4.json ; « ajouter <lot.txt> » pour des phrases, des textes ou la méthode
py outils\gram.py verifier             # contrôle de exos/gram4.json ; « ajouter <lot.txt> » pour des fiches et leurs questions
py outils\mots.py verifier             # contrôle de exos/mots4.json ; « ajouter <lot.txt> » pour des mots qui se confondent ou des classificateurs
py outils\exam4.py verifier            # contrôle de exos/exam4.json ; « ajouter <lot.txt> » pour des questions d'écoute ou de lecture du HSK 4 ; « sujets » compose les sujets d'examen sur papier qui manquent
py outils\lecture.py verifier          # contrôle des lectures graduées (outils/lectures/) ; « construire » refait exos/lecture.json, « montrer <id> » un texte mot à mot
py outils\exos.py verifier             # contrôle de exos/hsk3.json ; « ajouter <lot.txt> » pour un nouveau lot de questions ou de fiches
py outils\version_appli.py             # après une modification de index.html, sw.js, des icônes ou des polices
py outils\traits.py <graphics.txt>     # refaire traits/ (ordre des traits), ARPHICPL.TXT à côté de graphics.txt
py outils\cles.py <dossier Unihan> <CJKRadicals.txt>   # refaire CLES (clés des caractères) dans index.html
```

Prérequis des tests (une fois) : `py -m pip install playwright pypinyin` puis
`py -m playwright install chromium`. Les tests s'arrêtent avec le code 1 en cas d'échec ou d'erreur
dans la console ; captures d'écran dans `tests/sortie/captures` (ignoré par git).

`version_appli.py` met à jour `const BUILD` (date affichée dans Réglages) et `VERSION` dans `sw.js`.
Sans lui, les téléphones gardent l'ancienne version en cache sans afficher « Nouvelle version prête ».
Il réécrit aussi `EXTRA` de `sw.js` (polices, fichiers de `decks.json`, `exos/*.json` : gardés hors ligne dès l'installation).
Une simple modification de `decks/` ou de `exos/` n'en a pas besoin : l'appli relit les listes à l'ouverture, et
les exercices à la première ouverture de l'onglet HSK ou Pratique (réseau d'abord).

Publier : `git add -A`, `git commit -m "…"`, `git push` ; GitHub Pages met une à deux minutes. Sur
l'iPhone : Réglages › Appli › Vérifier. Le téléphone peut lui aussi écrire dans le dépôt : fais
`git pull` avant de modifier `decks/`.

## Repères dans index.html

- **Affichage, avant le premier rendu** (`<script>` à la fin de `<head>`) : `LOOK` (valeurs permises : `themes`, `dark`,
  `text` (facteurs de taille), `zh`, `grid`, `tones`, `motion`), `applyLook(settings)` pose sur `<html>` `data-theme` (absent :
  Automatique), `data-mode` (`dark`/`light` effectif, pour les couleurs des tons), `--tz` et `data-text` (taille du texte),
  `data-zh`, `data-grid`, `data-tones`, `data-motion="reduce"` (choix d'Affichage ou de l'appareil : `reducedMotion()`),
  `data-compact`, et la couleur des `<meta name="theme-color">` ; lancé d'abord sur les réglages lus dans `xingyinyi.v2`, puis
  par `init`, `setLook`, `applyDoc`, `reloadState`, la restauration, et quand le mode clair ou sombre de l'appareil change.
- **Constantes du haut** : `EMBEDDED` (null ici ; servait à l'aperçu claude.ai), `COVER` (caractères
  présents dans la police), `SYLL` (421 syllabes, ü noté v), `LEGACY` (ordre officiel HSK 3 pour
  migrer la première version), `IS_PWA`, `XH` (hauteur d'x d'Andika), `BUILD`. Planning :
  `DELAYS = [1,3,7,14,30,60]` (délais par défaut des seaux 1 à 6, en jours), `DELAY_STEPS` (crans
  des boutons − / + des délais, de 1 à 365 jours), `MAX_BUCKETS = 10` (seaux 0 à 9 au plus),
  `SCHED = 1` (format du planning, enregistré dans l'état sous `sched`).
- **Pinyin** : `parsePinyin` accepte les accents (découpage en syllabes par programmation dynamique
  sur `SYLL` ; une syllabe interne ne commence jamais par a/o/e sans apostrophe ; le r du 儿 est
  collé) ou les chiffres (`tu2shu1guan3`). `pinyinHTML` produit des `<span class="t1…t5">` ;
  `fold()` sert à la recherche sans accents.
- **Stockage local** : `xingyinyi.v2` (état), `xingyinyi.v1` (première version, migrée par
  `normalizeState`), `xingyinyi.listes` (ancien cache de `decks/`, vidé : le cache est désormais dans Cache Storage,
  cache `listes-xingyinyi`, clé `__listes__.json` ; `readCache`/`writeCache` sont asynchrones ; sw.js ne vide que ses
  propres caches `xingyinyi-…`), `xingyinyi.github` (dépôt et jeton,
  jamais dans les sauvegardes), `xingyinyi.publie` (garde contre les fichiers d'avant une publication : Pages pas encore à jour, copie
  du service worker hors ligne ; voir Publication),
  cache `traits-xingyinyi` (paquets de `traits/`, gardés hors ligne ; sw.js laisse passer `traits/` sans y toucher) et
  `xingyinyi.traits` (version des paquets gardés), `xingyinyi.sync` (synchronisation : `{url, code, key = SHA-256 de
  "xingyinyi:" + code, at dernière réussite, err dernier échec, listsAt}`, jamais dans les sauvegardes) et `xingyinyi.sync-base`
  (`{v, doc}` : le dernier document échangé avec le serveur, base de la fusion), `xingyinyi.sync-pending` (empreintes
  `docHash` des derniers envois : un envoi reçu par le serveur dont la réponse s'est perdue devient la base, `ours`), `xingyinyi.avant-seaux` (`KEY_OLD` : copie brute de l'état d'avant les seaux, écrite une seule fois par
  `loadState` lors de la migration, lue par aucun code ; à garder pour pouvoir récupérer l'ancienne progression),
  `xingyinyi.rappel` (`RKEY` : le rappel chaque jour de cet appareil, `{on, at minutes après minuit, ep adresse de
  l'abonnement, key code auquel il est lié, tz, err}`, jamais dans les sauvegardes ni dans le document partagé),
  `xingyinyi.onglets` (`NAV_KEY` : l'item ouvert en dernier dans chacun des onglets HSK et Pratique, `hskAt` = `{hsk, prac}`,
  `null` : le sommaire ; propre à l'appareil, écrit par `navKeep`).
- **État** : `{v:2, sched:1, settings, cards, edits, custom, lists, tel, listEdits, sent, decks, log, moved, test, learn, learnLog, ended, hskLog, hskRun, errs, toneLog, lus}`
  (`hskLog`, `hskRun`, `errs` : onglet HSK, `cleanHskLog`, `cleanHskRun`, voir Exercices HSK ; `cleanErrs`, voir Carnet d'erreurs ; `toneLog` : séries de Tes tons,
  `cleanToneLog`, voir Tes tons ; `lus` : textes lus, voir Lecture avec le dictionnaire). `custom` :
  mots créés sur le téléphone (définitions, ids `u-…` ; `c` copié pour l'ordinateur, `m` corrigé, en ms) ; `lists` :
  listes du téléphone `{id, nom, ids}` ; `tel` : ids de « Ajoutés ici » ; `listEdits[id] = {add, del}` : mots ajoutés à
  une liste de decks/ non figée ou retirés, en attente de publication ; `sent[id]` : ids qu'une liste du téléphone a
  envoyés à sa jumelle (publication, « Copier pour l'ordinateur »), les seuls que `mergeTel` lui retire une fois
  arrivés. Un mot peut être dans plusieurs listes ou dans aucune. `normalizeState` migre l'ancien champ `l` des
  mots du téléphone (leur liste) vers ces `ids`.
  `settings` : `delays` (délai de chaque seau à partir du seau 1 ; `delays.length` = numéro du
  dernier seau, `topBucket()` ; 1 à 9 délais), `evalSize` (mots par évaluation et par test « nouveau sens »,
  20, de 5 à 100), `learnSize` (mots par apprentissage, 20, de 5 à 50),
  `startFace`, `autoAudio`, `rate`, `toneColors`, `exDetails` (traduction de l'exemple ouverte d'office
  sous la carte), `hskTalk` (conversations : `pas` à pas, d'une traite `suite`), `hskGram` (HSK 4, grammaire : `ordre` remettre dans l'ordre, `trad` traduire), `hskPen` (HSK 4, écriture : `papier`, `ecran` ; propre à l'appareil), `hskBook` (HSK 4, examen sur papier : le cahier `papier` imprimé ou à l'`ecran` ; propre à l'appareil), `hskHear` (HSK 4, oral : chaque enregistrement envoyé à Whisper, `hearSend` ; faux au départ, propre à l'appareil), `hskDic` (HSK 4, dictée : `main` à la main, `py` en pinyin ; propre à l'appareil), `hskDicLent` (dictée dite plus lentement ; propre à l'appareil), `hskPlan` (HSK › Aujourd'hui : exercices par jour en plus des mots et du carnet, `1` à `3`), `hskEcoute`, `hskEcFirst`, `hskEcPhrase` (Pratique › Écoute en continu : les mots, `EC_SRC` ; `zh` ou `fr` d'abord ; la phrase d'exemple `avec` ou `sans`), `exOnForm` (phrase sur les faces : caractères sur 形, pinyin sur 音 ; le nom est resté), `exam`, `hskWrite`
  (HSK, écriture partie 2 : `main` dessinée, `clavier` choisie parmi des homophones), `listOrder` (ids des listes dans l'ordre
  choisi dans Réglages › Listes, `[]` : celui des fichiers ; partagé par la synchronisation ; `inOrder`) ; Affichage :
  `theme` (`auto`, `light` Cahier, `paper`, `sepia`, `contrast`, `dark` Tableau noir, `night`), `textSize` (`s`, `m`, `l`,
  `xl`), `zhFont` (`kai`, `hei`, `song`), `grid` (`tian`, `mi`, `none`), `pinyinNum`, `tonePalette` (`app`, `pleco`, `mdbg` ;
  « Aucune » = `toneColors` faux), `motion` (`auto`, `full`, `reduce`), `compact` ; `normalizeState` remet une valeur inconnue
  à celle de `DEFAULTS`.
  `decks[id] = {on, cfgOn, show, cfgShow}` (interrupteurs Réviser et Afficher du téléphone ; `cfgOn`/`cfgShow` = derniers
  `actif`/`afficher` lus dans decks.json, qui l'emportent quand ils changent : `syncDeckSettings` ; `decks.sans.show` :
  mots sans liste dans Mots › Toutes). `log[jour] = {n premières vues,
  r autres révisions, p mots sortis du premier tour}` ; une évaluation ou un test n'y écrit rien.
  `test` : le test complet en cours ou `null` (`cleanTest`, appelé par `normalizeState`) : `{lists choisies,
  n mots au départ, queue mots restants (celui à l'écran compris, retiré seulement une fois noté), ok, ko :
  [id, seau avant la réponse, -1 = mot encore au premier tour], start (`newStart` : l'heure du début, jamais celle de
  l'apprentissage ni d'un fini ; le même test sur chaque appareil ; un test ou un apprentissage d'une version d'avant en
  reçoit un au chargement, `loadState`), at (dernière
  réponse)}`, enregistré après chaque réponse ; fini (dès la dernière réponse, dans `grade` : `study.res` le garde pour
  l'écran de fin) ou abandonné : `endTest`.
  `learn` : l'apprentissage en cours ou en pause, ou `null` (`cleanLearn`) : `{ids, got, round, check, queue (mots
  restants, celui à l'écran d'abord), res (réponses du dernier passage), start (comme le test), at (dernier changement),
  pause}`, écrit par `learnSave` (début, chaque réponse, `build(keep)` ; `at` ne change qu'avec le contenu, sinon la
  synchronisation repartirait sans fin) ; `pause` (propre à l'appareil, hors du document partagé) : en attente ici, pas
  repris au démarrage ; sinon repris au démarrage par `study.resumeLearn("start")` (`useLists` « first ») ; fini (une
  ligne dans `learnLog`, dès la dernière réponse du dernier passage : `closeLearn` dans `grade`), abandonné ou vidé :
  `endLearn`. Un seul à la fois. `learnLog` : les apprentissages finis, le
  plus récent d'abord, `{start, at (fin), rounds, ok, ko (ids réussis et ratés au dernier passage)}` (`cleanLearnLog`,
  `LEARN_LOG_MAX` = 100 ; Progrès suit `state.moved` pour un id changé). `ended` : `start` des apprentissages et des tests
  finis ou abandonnés (`noteEnded`, `ENDED_MAX` = 40), pour que la fusion des appareils ne les fasse pas revenir.
  Carte (absente = jamais vue) : `{b seau, d jour dû (seau ≥ 1 seulement), k clé de file =
  Date.now() au dernier × (seau 0 seulement ; seau 0 sans k = attend le premier tour), r nb de
  révisions, l oublis (× depuis un seau ≥ 1), t jour de la dernière révision, s jour de la
  première, kn sens connus : bits `1 << face` de départ des cartes réussies, 1 形 caractère, 2 音 pinyin, 4 义
  traduction ; un × le remet à 0}`. `normalizeState` donne `kn = 1 << startFace` (形 si « au hasard ») aux
  cartes de seau ≥ 1 dont `kn` manque ou vaut 0 (passées avant les sens, ou par une ancienne version encore ouverte). L'ancien champ `f` (jour du dernier raté) n'est plus écrit et `normalizeState` l'efface.
  Mot : `h` caractères, `p` pinyin, `f` sens (séparés par `;` ou `；` hors parenthèses : `senses`, pour la carte, Mots, la
  fiche, la recherche par clé, `senseKey`, `mergeTel`), `n` note, `s` texte lu par la voix,
  `e`, `ep`, `ef` (exemple, son pinyin, sa traduction), plus `id`, `home` (liste du fichier qui le définit, `null` pour
  un mot du téléphone, avec `phone: true`), `o` (ligne), `lists` (ses listes, dans l'ordre de `LISTS`).
- **Migrations** (`normalizeState`, aussi appelée par la restauration d'une sauvegarde) : état
  `xingyinyi.v1` (identifiants `h3-…`) ; `sched !== SCHED` (anciennes boîtes de Leitner et quotas
  par jour) : chaque carte repasse au seau 0 sans `d`, `r` et `l` gardés, et
  `migratedSched` (remis à `false` à chaque appel) déclenche un toast prioritaire au démarrage. La migration
  se reconnaît à l'absence de `sched` **et** de `settings.delays` : une ancienne version encore ouverte
  réécrit l'état sans `sched` mais garde `delays`, et ne doit pas relancer la migration. Elle retire aussi `settings.newPerDay` et
  `decks[*].perDay`/`cfgPer`, nettoie `delays` (`cleanDelays`), borne `evalSize` et ramène `b`
  dans [0, `delays.length`]. Une correction `s: ""` (bogue d'une version d'avant : la voix perdait son texte) est
  retirée ; le pinyin en chiffres d'un mot du téléphone (imports d'avant) est écrit avec les accents (`tidyPinyin`).
- **Identifiants** : `<id de liste>:<hanzi>` (`#2`… pour une autre définition des mêmes caractères dans le même
  fichier ; les lignes de renvoi ne comptent pas) ; mots
  créés sur le téléphone : `u-…` ; listes du téléphone : `p-…` ; `tel` = « Ajoutés ici ».
  **Ne jamais changer** le format des identifiants, les `id` de `decks.json` ni les clés de stockage :
  la progression serait perdue. Si un format doit évoluer, ajoute une migration dans `normalizeState`.
- **Listes et dictionnaire** (un mot n'apparaît qu'une fois : mêmes caractères, même pinyin, même sens) :
  `buildLists` (decks.json + `parseTSV`, alias de colonnes `COLMAP`, tolère les espaces à la place des
  tabulations) donne `BASE`, chaque fichier en `items` : `{def}` (ligne avec traduction : définit un mot, `out` si
  colonne `hors_liste`) ou `{ref}` (ligne sans traduction : renvoi par caractères, caractères + pinyin, ou id).
  Entrée de decks.json : `{id, nom, fichier, actif, afficher, fixe, dictionnaire}` (`afficher` vrai par défaut ;
  `fixe` : liste HSK, le téléphone ne la change pas ; `dictionnaire` : fichier de mots sans liste, pas dans `LISTS`) ;
  les anciens champs `mode` et `parJour` sont ignorés. `rebuildDeck` : `DEFS` (définitions d'origine, `original`),
  `DECK` (dictionnaire, corrections appliquées), `LISTS` (listes du téléphone puis `BASE`, ou l'ordre de `settings.listOrder` :
  `inOrder`, une liste qu'il ne connaît pas se range après sa voisine dans les fichiers, `fileLists` ; ordre du premier tour,
  des onglets de Mots, de Progrès, de `w.lists` ; `handAt` prend les listes HSK 3.0 par niveau, sans tenir compte de cet ordre),
  `L.words` (objets de `DECK`, sans doublon), `L.fileIds` (ids du fichier seul), `w.lists`, `BYID`, `LISTBYID`,
  `FIXED`. `resolveRef` (un mot d'une liste figée d'abord), `refText` (renvoi le plus court qui ne peut désigner aucun
  autre mot du dictionnaire, mots du téléphone compris : caractères seuls, puis avec le pinyin, sinon l'id), `pyKey` (lecture, accents
  ou chiffres), `wordIndex` (`deckIndex` : le même, gardé par `perDeck(f)` tant que `DECK` ne change pas ; `charWords` : caractère → mots). `deckOn`/`deckShown` (interrupteurs d'une liste), `onLine(w)` (mot d'une liste active :
  file, évaluation, apprentissage…), `mainList(w)` (sa première liste active : étiquette sous la carte, `listOf`),
  `shownWord`, `editable(L)` (pas figée), `setInList`/`inList`, `sameWords(h, p, not, loose)` (même lecture, sinon
  notée autrement : `sameReading`, 一/不 sans ton propre, `TONELESS` ; `loose` : un ton neutre vaut aussi tout ton, ce qui peut être
  un autre mot, à confirmer par le sens), `senseFits` (deux traductions ont un sens commun, `senseKey`), `bestSame(h, p, f)`
  (import et formulaire : la même lecture, parmi des homographes celui du même sens ; une lecture qui ne diffère que par
  un ton neutre seulement avec le même sens : 东西 dōngxī « est et ouest » n'est pas 东西 dōngxi), `tidyPinyin` (pinyin en
  chiffres écrit avec les accents : imports, `normalizeState`), `cellsOf`/`headerKeys` (lecture des lignes, partagée par `parseTSV`, `fileRows`, `applyEdit` ; un 汉字 seul
  n'est pas un en-tête).
- **Chargement** : `bootLists` (cache, puis `refreshLists` ; un fichier qui n'arrive pas garde sa copie d'avant) →
  `useLists(src, why)` → `syncDeckSettings`, `rebuildDeck`, `mergeTel` (rien avant le chargement des listes ; un mot du
  téléphone qui a maintenant sa ligne dans decks/ y passe : même lecture d'abord, dans le fichier de sa liste jumelle,
  Perso pour « Ajoutés ici », même nom sinon, liste où il a été ajouté, fichier dictionnaire, puis dans une liste figée ;
  sinon la seule ligne de ces caractères d'un tel fichier au même premier sens, si aucun autre mot n'a sa lecture (pinyin
  corrigé sur l'ordinateur). Corrigé ici après la copie (`m` > `c`), ses champs différents restent en corrections.
  `moveWord` déplace la carte (la plus avancée gagne, `cardAhead` ; noté dans `state.moved`, ancien id → nouvel id) et renomme l'id dans les listes, `listEdits`, `sent` et la séance
  (`renameInStudy`) ; quand tous les fichiers sont là (`listsWhole`), les ids disparus quittent les listes du téléphone
  et `listEdits.add`, et `settings.listOrder` les listes qui n'existent plus ; puis les listes du téléphone perdent les mots envoyés (`sent`) désormais dans leur jumelle, et
  `listEdits` ce que le fichier contient déjà),
  `dropSameEdits`, `rebuildDeck`, `study.build`.
  `diffLists` rédige le message « Listes mises à jour ».
- **Planning** (seaux et file, demandés par Guillaume) : seaux 0 à `topBucket()`, tout mot commence
  au seau 0, aucun quota par jour. `lineOf(today)` donne la file des listes actives : d'abord les
  mots `inPass` (pas de carte, ou seau 0 sans `k` : le premier tour), liste active par liste active dans l'ordre de
  `LISTS`, chacune dans son ordre, un mot de deux listes une seule fois ; ensuite les mots `missed` (seau 0 avec `k`) et `isDue` (seau ≥ 1, `d` ≤ aujourd'hui), triés
  par `lineKey` (`k` pour un raté, `dayStart(d)` pour un mot dû ; à égalité, `t`). Deux notes
  seulement : `applyGrade(id, ok, kind, face)` (`face` : face de départ, `study.curFace` ; √ allume son bit
  dans `kn`, × met `kn` à 0) ; × → seau 0, `k = Date.now()`, `l++` si le seau était
  ≥ 1, plus de `d` ; √ → seau b+1 (plafonné à `topBucket()`), `d` = aujourd'hui + `delayOf(b)`, plus
  de `k`. `kind` = `"eval"` (évaluation), `"test"` (test complet) ou `"sens"` (nouveau sens) : un √ ne touche ni au
  seau, ni à `d`, ni à `t`, sauf en test pour un mot `inPass`, qui passe au seau 1. Toujours `r++`, `s` à
  la première vue, `logAdd` (sauf en évaluation et en test). Autres aides : `bucketOf`, `delayOf`, `seen` (r > 0), `recomputeDue()`
  après un changement des délais ou du nombre de seaux (`d = t + délai`, seau plafonné), `bucketCounts()`
  (mots déjà passés des listes actives, par seau). La journée
  commence à 4 h (`dayNum`).
- **`study`** : `{queue, cur, mode, res}`. `mode` = `"line"` (la file : `build(keep)` la recalcule
  avec `lineOf`, et `next()` relit la file avant chaque carte : un mot raté se retrouve de lui-même au
  bout), `"free"` (`startFree` : mots vus des
  listes actives mélangés, tous s'il y en a moins de 5 ; aucun effet sur le planning ; un × remet
  le mot au bout), `"eval"` (`startEval` : `evalPick(evalSize)` tire à tour de rôle dans chaque seau
  parmi les mots vus des listes actives, puis mélange ; renvoie `false` avec un toast s'il n'y a
  rien ; `res = {ok, ko}` de paires `[id, seau avant]`), `"test"` (test complet : `testSheet` fait cocher
  les listes, actives au départ, sans toucher à `state.decks` ; `startTest(lists)` mélange tous leurs mots,
  vus ou non, dans `state.test` ; `resumeTest()` le reprend, même après un rechargement ; `res` = `state.test` ;
  `build(keep)` garde ses listes même désactivées et n'enregistre que si `testQueue` change la file ; `testQueue` : un mot
  d'une liste qui n'est pas arrivée attend, un mot disparu part une fois les listes d'ici complètes et à jour,
  `listsSettled`), `"learn"` (apprentissage :
  `startLearn` tire `learnSize` mots du seau 0 des listes actives, `learnPool` ; `study.learn = {ids, got, round,
  check}` ; tours sans `applyGrade` : chaque tour passe les `ids` une fois chacun, dans un ordre au hasard, √ → `got`
  (réussis dans ce tour) ; à la fin du tour, `endRound(last)` : tous dans `got` → `toCheck(last)` lance le dernier
  passage, noté comme la file (√ seau 1) ; sinon nouveau tour, `round + 1`, `got` vidé, nouvel ordre qui ne commence
  pas par la carte qu'on vient de voir, toast « Tour n : … » ; si la dernière carte d'un tour quitte les listes,
  `build(keep)` clôt le tour ; un mot sorti du seau 0 ailleurs entre-temps, sauf s'il a répondu au dernier passage, quitte
  l'apprentissage, `learnKeeps` ; « Pause » (`stop()`) : `pauseLearn` l'enregistre avec `pause`, `study.learn = null`
  (`learnLive()` faux) et l'écran de fin dit « Apprentissage en pause » (`learnText`) ; un autre mode lancé
  (`startFree`, `startEval`, `startSens`, `resumeTest`) le met aussi en pause, avec un toast ; `resumeLearn(why)` :
  `"start"`, `"resume"` (« Reprendre l'apprentissage » ; `startLearn` avec un apprentissage enregistré le reprend),
  `"follow"` (un autre appareil ou une autre fenêtre l'a fait avancer : la carte à l'écran reste si elle vient en premier ;
  pendant le délai d'une réponse, `busy`, seule la file change), `"back"` (de même, mais l'autre version est moins avancée :
  copie du serveur) ; tous ses mots partis : `endLearn`, toast ; un mot d'une liste pas encore là (`listsSettled()` faux :
  un fichier manque, ou un autre appareil a des listes plus récentes) : rien n'est retiré, `waitLearn(LEARN_WAIT)` met
  la séance sur l'écran de pause (« Reprendre » relit les listes, `refreshLists`, au plus toutes les 15 s) (aussi dans `build(keep)`), comme un autre apprentissage arrivé à sa place ; fini :
  `closeLearn` (`L.over`, `L.learnt`, ligne de `learnLog`) à la dernière réponse du dernier passage, sinon dans `showDone`
  (vidé) ; « Pause » sur un apprentissage déjà fini montre sa fin), `"sens"`
  (nouveau sens : `startSens`, `sensPick(evalSize)` : les mots des seaux les plus élevés d'abord, au hasard dans un même seau ; la file contient des objets `{id, face}`, lus par `qid` ;
  la carte part de `face`, que `redrawCurrent` garde ; × retire les autres sens du mot et fait passer ses √ du même
  test de `res.ok` à `res.ko` ; `spread` évite deux fois de suite le même mot, dans `sensPick` et après un × ; le
  sélecteur « D'abord » montre la face testée, verrouillé : `renderStartFace`). Note « i sur n » (test, sens, dernier
  passage) : n = réponses données + carte à l'écran + file. `stop()` (« Arrêter », « Pause »
  en test et en apprentissage) : une évaluation entamée montre ses résultats partiels, un test ou un apprentissage se
  met en pause (écran « Test en pause », « Apprentissage en pause »), sinon retour à la file (`res.cut` : questions restées sans réponse, « Test des sens arrêté »). `next()`
  prend un jeton `tok` : une carte encore en train de glisser (170 ms) n'est pas dessinée si une autre a été demandée entre-temps. `grade(g)` : 0 = ×, 1 = √ (touches
  1 et 2) ; il n'y a plus de 3e note.
- **Interface** : classe `Prism` (rotation 3D ; un clic de souris à gauche du milieu de `root` tourne en arrière, 形 义 音, à droite
  et au toucher en avant, 形 音 义 ; glisser et les flèches choisissent le sens ; `fit()` ajuste les tailles, `layout()` rétrécit la carte quand la hauteur manque avec un texte agrandi ; face 形 : cases 田字格 `.tzg`, phrase
  `.form-ex`, bouton `[data-trace-form]` « Traits » (`traceForm` : chaque caractère tracé dans sa case par un `traceSVG`
  posé sur la police, `.tz-tr`, la police cachée par `.tzg.tracing`) et `[data-steps]` « Décomposer » (`showSteps` :
  feuille avec `renderTraits` en révision, défilement jusqu'à `#sheet-traits` dans la fiche du mot) ; face 音 : pinyin du mot,
  phrase en pinyin `.sound-ex` par `markPinyin` qui souligne les syllabes du mot sans tenir compte des tons (syllabe de
  chaque caractère : `alignHan`, un 儿 collé en …r partage celle d'avant),
  boutons `[data-say]` « Mot » et `[data-say-ex]` « Phrase », ou « Écouter » seul sans exemple), bandeau 例
  (`slipHTML`, `renderSlip`, `revealSlip` ; en révision il montre la phrase en caractères et, sous
  « Traduction », sa traduction seulement ; la fiche du mot, mode `full`, y ajoute le pinyin), vues `study`/`words`/`progress`/`hsk`/`display`/`settings` (les onglets HSK et Pratique se partagent `#view-hsk` : voir Exercices HSK),
  bouton ＋ de l'en-tête (`#btn-new`) et recherche sans résultat → `addSheet` (`prefillFrom`),
  feuilles (`openSheet`, `wordSheet` qui indique le seau), `toast(msg, ms, hold)` (applique `frTypo` ; `hold` garde un message important
  à l'écran, le dernier message arrivé entre-temps s'affiche ensuite).
  Révision : `#counts` (`renderCounts` : « à voir » = `inPass`, « à revoir » ; « à évaluer » ou
  « en libre » ou « à tester » hors de la file), étiquettes `renderCardStatus` (« Nouveau mot », « Seau N », « raté »,
  `.chip.test` en évaluation et en test), indications `#gi0`/`#gi1` sous × et √ (`setActions`), `#free-note`
  et `#free-stop` (`renderModeNote`), écran de fin `showDone` (`#done-title`, `#done-text`,
  `#done-more` avec `evalSummary(res)` : score, résultat par seau (« Nouveaux » pour le seau -1 d'un test), mots ratés ; `#done-next` ; boutons
  `#done-back` « Reprendre la file » hors de la file, `#eval-start`, `#free-start`, `#learn-start`, `#done-test` : `renderDoneBtns`,
  aussi appelé par `build(keep)` quand les listes changent sous l'écran de fin).
  Boutons du test (`renderTestBtns`, `testBtnsHTML`, dans `#done-test` et `#test-box` de Progrès, avec
  `#test-info`) : `data-test` = `start`/`resume`/`drop` (confirmation `drop-yes`/`cancel`).
  Progrès (`renderProgress`) : `#seen-n` mots passés, `#projection` (reste du premier tour, rythme
  `passPace` tiré de `log.p`, rythme pour l'examen : premier tour fini deux mois avant, une semaine si l'examen est dans 120 jours ou moins, `passBefore`, `passWant` ; date avec l'année si elle n'est pas celle-ci, `yearDate`), `#decktable` (Liste, Passés, À voir), colonnes
  des seaux `#boxes`/`#boxes-axis` par `drawCols` (`--n` posé en JS ; seau 0 = mots ratés), boutons
  `#eval-go`/`#free-go`, `#eval-info`, `#forecast` (7 jours). Affichage (`renderDisplay`, `setLook`) : `#themes`
  (`THEME_NAMES`, nuancier `.swatch` dont chaque `.swp[data-swatch]` prend les jetons de son thème), `#look-sample` (aperçu :
  `cellsHTML`, `pinyinHTML`), choix `.seg.opt[data-look] [data-v]` et interrupteurs `.switch[data-look]` (un seul écouteur
  sur `#view-display` ; `data-look="tones"` : `none` coupe `toneColors` ; `#themes` dessiné une fois, le focus y reste ; la carte
  n'est redessinée que si `cardLook()` change ; une police absente de l'appareil, `fontHere` : son choix désactivé, `#zh-note`),
  `#sw-exform`, `#sw-ex`, `#tone-legend` (venus de
  Réglages › Cartes, devenu Voix). Pinyin en chiffres : `sylHTML`/`sylGap` (pour `pinyinHTML` et `markPinyin` : sans marque
  de ton, chiffre après la syllabe, rien pour le ton neutre, syllabes séparées). Taille du texte : toutes les tailles en
  px du `<style>` sont écrites `calc(Npx * var(--tz,1))` (`max(16px, …)` pour les champs), sauf l'en-tête et le menu ;
  `fit()` et `fitSlip` multiplient leurs tailles de départ par le facteur. Grille : `cellsHTML` met dans chaque case un
  `svg.mzg` (diagonales du 米字格). Réglages (`renderSettings`) :
  `#new-order`, `#list-order` (« Ordre du premier tour » : `orderLists` les listes de la file, `orderHTML`, boutons
  `data-lo` = `up`/`down` (`data-l` la liste : `moveList`, le focus reste sur la liste ; les ids de l'ordre absents d'ici, liste pas
  encore lue ou d'un autre appareil, gardent leur place) et `reset` (tant que l'ordre n'est pas celui des fichiers, même avec moins de
  deux listes dans la file) ; `setListOrder`), `#deck-settings`
  (`.switch[data-deck]`), seaux `#bucket-settings`
  (`bucketRowsHTML`, `button[data-delay][data-b]`, `stepDelay` sur `DELAY_STEPS`) et
  `#bucket-btns` (`bucketBtnsHTML`, `data-bk` = `add`/`remove`/`reset`), `#eval-minus`/`#eval-plus`.
  Mots (`renderWords`, `renderDeckTabs`) : onglet `all` « Toutes » (mots des listes affichées, une fois chacun, puis
  mots sans liste ; une recherche parcourt tout le dictionnaire), un onglet par liste, `sans` « Sans liste » ; lignes
  dessinées par paquets (`moreWords`, 150 puis 300, `IntersectionObserver` et bouton `[data-more]`), `wordRowHTML` ;
  `#listbar` pour une liste modifiable (`data-la` = `add`, `share`, `rename`, `delete`). Fiche du mot : ses listes,
  `data-act="lists"` (un interrupteur `data-inl` par liste modifiable). Formulaire : liste (modifiables, « Aucune
  liste », nouvelle) ; un mot déjà au dictionnaire est proposé (`data-take`) et un même mot refusé. Partage :
  `listFileText` (première ligne `# 形音义 : liste « nom »`, renvois pour les mots des listes figées, lignes complètes
  sinon), `shareList` (menu de partage, sinon téléchargement et copie) ; `importSheet` reconnaît ce format
  (`SHARED`) et `importShared` crée une liste du téléphone. Réglages : listes rangées par `deckGroupsHTML` (`DECK_GROUPS`, `listGroup` : HSK 2.0, HSK 3.0, chacune par niveau, autres
  listes figées, « Mes listes » avec les mots sans liste), `deckRowHTML` (interrupteurs
  `.switch[data-deck]` Réviser et `.switch[data-show]` Afficher), `freeRowHTML` (mots sans liste).
  Mots : filtres `data-f` (`new` = `inPass`, `known` = seau ≥ max(1, dernier − 1)), `meterHTML`, `knHTML`
  (形音义 allumés selon `kn`, aussi sous la carte et dans `#kn-counts` de Progrès), `knText` (fiche du mot).
  Progrès : sections Apprentissage (`#learn-go` caché tant qu'un apprentissage est enregistré, `#learn-info`, `#learn-box`,
  `#learn-hist` : `renderLearnHist`, les cinq derniers apprentissages finis puis les autres repliés, chacun s'ouvre sur ses
  mots) et Sens connus (`#kn-counts`, `#sens-go`, `#sens-info`) ; écran de fin : `#learn-start` ou `#done-learn`.
  `renderLearnStart` : `learnBtnsHTML` dans `#done-learn` et `#learn-box` (`data-learn` = `resume`, `drop`, confirmation
  `drop-yes`/`cancel`). Un seul bouton principal (`resumeLead`) : ce qui vient d'être mis en pause, sinon
  l'apprentissage, sinon le test, sinon `#done-back` ou `#eval-go`.
- **Écran d'ordinateur** (900 px de large et 500 de haut au moins : `WIDE = matchMedia(...)`, bloc CSS « computer screen » à
  la fin du `<style>` ; en dessous, et pour un téléphone couché, rien ne change) : `.app` en grille, `.top` en `display:
  contents` (`.brand` en haut du menu, `.top-r` compteurs et ＋), `.tabs` en menu à gauche (placé avant `<main>` dans la
  page pour l'ordre de tabulation, `order: 1` le garde en bas sur téléphone) ; révision : `#study-card` en grille (carte à
  gauche, `.status`, `#example`, `#actions` et `.keys` à droite), `studyRoom` ne retire que `.startface`, carte jusqu'à
  1100 px de large (sa colonne de la grille, 1116 px) et de la hauteur de la fenêtre (`maxW(room)` fonction, `room` = ce que
  rend `fill`, calculé une fois par `layout()`), `fit()` agrandit cellules, textes et boutons (`--ks`) avec `k` (rapport à
  `CARD_W` = 380, la largeur sur téléphone ; 1 sur téléphone) et réduit chaque texte trop grand par `shrink` (par moitiés :
  la taille que trouvait la boucle pas à pas, en quelques mises en page), la perspective de `.stage` suit `--pk` (largeur /
  `CARD_W`, posé par `layout()` ; sinon les faces de côté débordent ; `perspective: 1150px` d'abord pour un moteur sans
  `max()`) ; largeurs en variables sur `.app` : `--nav` (menu), `--side` (feuille), `--dock` (place prise par la fiche à côté
  de la liste) ; feuilles ouvertes à droite (`.panel`) ; la fiche du mot (`openSheet(…, beside)` : l'id du mot, seule
  `wordSheet` le donne) se range à côté de la liste dans Mots (`current`) si la fenêtre fait 1200 px (`DOCK`) : `setDock(id)`
  (`sheetWord`, `.sheet.dock`, `.app.docked` qui réduit `.app` de `--dock` : la barre de défilement de `main` reste visible ;
  sans voile ni `aria-modal`, ligne du mot marquée `aria-current`, le focus reste dans la liste, sur cette ligne si un clic
  ne l'y a pas mis, Safari) ; `showView` la ferme, `DOCK` qui ne tient plus la remet sous un voile (`setDock(null)`, le
  focus va dans la feuille). Progrès, Réglages et les sommaires de HSK et Pratique (`#hsk-home.menu` ; une page d'item, `.item`, 760 px au plus) en colonnes de 460 px
  (`column-width` ; groupes de Réglages en `<section class="sgroup">`), Mots en colonnes à partir de 1500 px. Un clic de
  souris sur un bouton de la révision (`#view-study`, écouteur à la capture : certains boutons arrêtent le clic) lui retire
  le focus (Espace tourne de nouveau la carte) ; Espace ou Entrée sur l'entrée courante du menu tourne la carte, sur une
  autre l'ouvre ; sans carte à l'écran (`#study-card` caché : écran de fin, chargement), les touches ne font rien.
- **Caractère dessiné** (Mots, crayon `#draw-open`, `#drawpad`), en deux passes : `shapeOf(strokes)` (forme d'un dessin sans
  ordre des traits : grille `SHAPE_G` × `SHAPE_G` × 4 orientations, longueur de trait par case, autour du centre de gravité de
  l'encre, chaque axe (surtout) à l'échelle de son propre étalement, flou, racine, longueur 1), puis `inkFit(A, B, its)`
  (dessin et modèle en 72 points le long de l'encre, `inkOf` : x, y, angle double, numéro du trait ; le modèle plié vers le
  dessin par un champ lisse, `its` fois, puis distance des points de chacun à l'autre ; réglages `FIT`) ; `rankChars(S, strokes,
  must)` (120 premiers au cosinus, triés par `inkFit` sans pli, les 40 premiers pliés), `judgeInk(S, strokes, ch)` (le dessin
  est-il `ch` ? `{ok, read, n, want, miss, extra, like, close}` : traits du modèle absents du dessin, traits du dessin en trop, caractère tout aussi proche (己 et 已), refusé de peu), `loadShapes()` (formes des ~3 040 caractères de `traits/`, médianes
  (gardées serrées, `packMeds`/`medsOf`, modèles `inkModel` faits au besoin), paquet par paquet dans `shapePacks`, gardés ; les paquets lus par `traitPack(n, false)`, sans rester en mémoire ;
  `shapesReady`, `shapesMissing` : un paquet absent est redemandé quand la case se rouvre, `padOpen` ; tout est refait quand
  `traits/` change de version), `guessChars(S, strokes, k)` (les k premiers de `rankChars`, petite pénalité par trait de plus
  ou de moins ; un trait sans longueur compte comme un point). Réglages choisis sur les médianes déformées de trois façons
  (traits au hasard, mélangés, retournés, liés ; main d'élève aux proportions fausses ; deux blocs décalés), jamais sur de
  vraies écritures : `test_dessin.py` mesure le résultat (le bon caractère premier, ou parmi les dix ; les 400 à écrire à la
  main jugés justes, leurs voisins et les traits oubliés refusés). Case `pad` en `<canvas>`
  (`#pad` ; un SVG rendait l'iPhone tout blanc dès le premier toucher) : `padInk` (canvas à la taille de la case en pixels de
  l'écran, encre du thème = `color` de `#pad`, trait de 2,4 % de la case), `padLine` (un trait en courbes lissées, ou pendant le
  geste sa seule partie nouvelle ; un point seul : un rond), `padDraw(c, P)` (tout redessiné ; aussi par un `ResizeObserver` et, au changement de
  thème, un `MutationObserver` sur `data-theme`/`data-mode`, pour `#pad` et `#hsk-pad`) ; `bindDraw(c, P, onEnd)` : les gestes,
  partagés avec la case de l'écriture du HSK (`hsk.pad`), la case mesurée au début de chaque trait ; `strokes` en fractions de la case ; `at` rend null si la case
  n'a pas de taille ; `touchmove` sans défilement (Safari) ; `strokes`, `cur`, `id` : un seul doigt à
  la fois, un `pointercancel` n'en laisse rien ; `seq`/`shown` : dernière proposition affichée), `padDraw`, `padGuess`
  (« Chargement… » tant que les formes ne sont pas prêtes), `padClear`, `padOpen`, `bindPad`. Un caractère touché remplace
  dans `#q` ce qui n'est pas en caractères et s'y ajoute (`searchAdd`, `renderWords`), la case se vide, le message le dit (au clavier, le
  focus revient sur la case). La case suit la grille d'Affichage (`.pad-box`, `svg.mzg`). `traitPack` abandonne une
  requête au bout de 20 s.
- **Caractère par sa clé** (Mots, bouton `#keys-open` 部, `#keypad`) : `CLES` (ligne écrite par `outils\cles.py` : `[numéro
  du Kangxi (' : forme simplifiée), formes montrées (la première en grand), traits de la clé, {traits du caractère : caractères}]`,
  triée par traits de la clé), `keysRender(at)` (pose `keyAt` ; null : les clés, une ligne `.kgroup` par nombre de traits
  (marque `.kt`, clés dans `.kkeys`), 阝 « 右 »/« 左 » ; sinon les caractères de la clé, `#keys-list.chars`, une ligne
  `.kline` chacun par `keyCharHTML` (règles communes avec `.wrow`, sans le mode compact ; `content-visibility` : les lignes
  cachées ne sont pas mises en page) : caractère, lectures (celles du mot qu'il fait seul d'abord, puis les plus fréquentes
  dans les mots qui le contiennent, syllabe par `alignHan` : un 儿 collé en …r n'en a pas, 这儿 zhèr donne zhè ; un ton venu
  du mot, neutre ou de 一/不 (`TONELESS`), n'est pas montré à côté de la même syllabe avec le sien ; sans majuscule), sens de
  ce mot seul pour la première lecture (`senses`, `zhWrap`), sinon les mots les plus courts qui le contiennent, nombre de
  traits ; du moins au plus de traits, les plus employés d'abord ; en colonnes sur l'ordinateur ; seulement les clés et
  caractères des mots de `DECK`), `keysOpen` (la case
  de dessin se ferme : un panneau à la fois), `bindKeys`. Un caractère choisi passe par `searchAdd` (comme un dessiné), puis
  les clés reviennent. Dessin : `guessChars(…, 50)` dans `pad.top`, `pad.n` montrés (10, puis 10 de plus par `#pad-more`).
- **Ordre des traits** (fiche du mot, `#sheet-traits`) : `renderTraits(el, mot)` (chaque caractère CJK une fois),
  `strokesOf(ch)` / `traitPack(n)` (mémoire, puis cache `traits-xingyinyi`, puis réseau), `traitHTML` (grande case avec
  la ligne médiane de chaque trait découpée par son contour, `.ta` ; une case par étape, `use.t-done`/`t-new`/`t-todo`),
  `traceTraits` (« Animer » : `strokeDashoffset` trait après trait, rien si mouvement réduit), `prefetchTraits` (5 s
  après le démarrage, en ligne : les 32 paquets, de nouveau quand `index.json` change de version).
- **Tes tons** (mot de deux à quatre syllabes dont la première a son ton, `toneWord` → `[t1, t2…]`, 0 = neutre ; seulement si
  `mic.ok()`) :
  bouton `[data-talk]` « Dire » de la face 音 (`showTones` : dans la fiche du mot, défile jusqu'à `#sheet-tones` et écoute ;
  sinon une feuille avec le seul panneau, qui écoute tout de suite) et `#sheet-tones` de la fiche du mot. Les boutons de la face
  音 restent sur une ligne : `.speaks.tight`, puis `.icons` (sans leurs mots), posés par `fit()`. `tonesPanel(el, w, go, onJudge)` :
  courbe `toneChartSVG(w, r)` (tons attendus épais `.tg` aux couleurs des tons, voix `.tv`, cinq niveaux de Chao), `.tone-msg`
  (aria-live), `.tone-res` (`toneVerdict` : une ligne par syllabe, `ok` √, `near` ≈, `unsure` ?, `ko` ×), boutons `data-tn` =
  `rec` (« Dire le mot », « Arrêter », « Recommencer »), `model` (voix de l'appareil), `mine` (l'enregistrement). `tonesRec`
  (`mic.start(…, { quiet: 8, pcm: true })` : fin 0,8 s après la voix, plus que la pause de 0,7 s de `toneSylls`, `TONE_MAX` au plus), `tonesEnd`, `tonesQuiet` (arrêt :
  `openSheet`, `closeSheet`, appli en arrière-plan), `tonesForget` (l'enregistrement oublié). État en mémoire `tones`
  (`onJudge` : la série qui attend le verdict). Série de dix mots (Pratique › Tes tons,
  `toneHomeHTML` ; `[data-drill]` = `say` au micro, désactivé sans `mic.ok()`, ou `ear` à l'oreille, sans `tts.ok`) : `drillOpen(k,
  ids)` (une feuille ; `ids` pour les tests, sinon `tonePick(k)` : `TONE_SET` mots des listes actives, sinon du dictionnaire, six
  au plus avec l'une des trois paires les moins justes, sous 80 % sur trois fois au moins), état en mémoire `drill` (`k`, `ids`,
  `i`, `start`, `w` résultats, `pick` tons choisis), `drillShow`, `drillClick` (`data-dr` = `hear`, `check`, `next`, `again`,
  `close` ; `data-ear`/`data-t` : le ton d'une syllabe, `toneSyl` la syllabe avec ce ton), `drillJudged` (au micro : le premier
  verdict sans `unsure`, `near` juste), à l'oreille juste = le ton écrit, ou 2 pour un 3 devant un 3, `drillEarHTML` ;
  `drillKeep` écrit la série dans `state.toneLog` à chaque mot (`cleanToneLog`, `TONE_LOG_MAX` = 100 : `{start, at, k, w:
  [[id, tons "30", syllabes justes "10"]]}`), `drillEndHTML` (score, `tonePairs(k, log)` de la série, mots), `pairName`
  (« 3e + 4e »), `tonePairsHTML`. `mic` :
  `opt.pcm` garde les échantillons par un AudioWorklet (`GRAB`, module chargé d'un Blob, vers un gain nul relié à la sortie),
  sinon `stop()` décode l'enregistrement (`decodeAudioData`) ; `stop()` rend `{url, sec, pcm: {data, rate}}`. Analyse, tout sur
  l'appareil : `pitchTrack` (YIN, son ramené vers 16 kHz, toutes les 10 ms, `db` ; une période deux ou trois fois plus longue
  nettement meilleure l'emporte : le micro d'un téléphone coupe les graves et laisse les harmoniques), `pitchClean` (demi-tons,
  sauts d'une ou deux octaves ou du triple de la hauteur rattrapés, médiane), `toneSylls(st, db, tones)` (le mot : la plus
  longue suite de voix, trous de 0,3 s, ou de 0,7 s entre deux syllabes, la pause d'un élève ; coupé en autant de syllabes que
  de tons là où le son faiblit : silence d'une consonne, la coupure portée au plus faible du son autour (`edge`) et sur les
  trames calmes (`quiet`), ou creux d'une nasale (`dip`) ; près de la fin attendue de chaque syllabe, un neutre plus court (`cutNeutral`) ; la meilleure coupure qui laisse à
  chaque syllabe sa longueur (`minSyl`, moins dans un mot plus long) et trois trames de voix ; pas une voix éraillée, qui reste
  dans sa syllabe), `sylCurve` (`TONE_FIT.k` points), `toneLevels(keys, k)` (niveaux de
  `TONE_SHAPE` ; neutre : `NEUTRAL_AT[ton d'avant]`, après un autre neutre un peu plus bas ; début de chaque syllabe tiré vers
  la fin de la précédente, `carry`), `toneFit` (droite niveaux → demi-tons, `u` borné), `toneReadings(ys, lens, tops)` (toutes
  les lectures, 30, 180 ou 1 080 ; pénalités de durée et de force d'un neutre par rapport au dernier ton plein, d'une voix trop
  resserrée `uLow`), `toneWants(t)` (3 + 3 → 2 + 3 ; dans une suite de trois ou quatre 3, ceux d'avant les deux derniers : 2
  ou 33, `toneLow` refusant deux 33 de suite ; 3 devant un ton → 33 ou 3, devant un neutre aussi 2 ; final 3 ou 33 ; 2 entre un
  1 ou un 2 et un ton plein : aussi 1), `toneJudge(x, rate, tones, soft)` (`sure` :
  la bonne lecture assez proche de la meilleure ; `unsure` ; `lost` : mot mal entendu ; `near` : 3e ton entier devant un ton,
  ton plein pour un neutre quand `soft[i]` = aucun autre mot, `toneTwins` : 东西 dōngxi et dōngxī). Réglages `TONE_SHAPE`,
  `TONE_FIT` choisis sur des voix de synthèse (`test_tons.py` : quatre voix, consonne sourde ou nasale, bruit, voix éraillée,
  fautes, deux à quatre syllabes ; comme au téléphone, `phoneWord` : voyelles, graves coupés, pièce, pauses entre les syllabes,
  hauteur poussée après une consonne) : y toucher demande de relancer ce test, qui mesure la part des mots justes acceptés et
  des fautes trouvées.
- **Caractères à la main** (HSK 4, 3.0 ; HSK › Caractères à la main, `handHomeHTML`) : partie `hand` (dans `HSK_ALL`, pas dans
  `HSK_KEYS` : ni examen blanc ni « Par partie »), `HANDS` (les 400 书写字 du programme de novembre 2025, vérifiés dans le PDF
  officiel : `h2` niveaux 1 et 2, `h3`, `h4`), `handPool(g)` (une question par caractère, id `"hand:" + caractère`, `at` : les
  mots des listes `hsk30-1`…`hsk30-4` de son niveau ou d'avant dont la phrase peut le cacher, `handAt` ; ces mots une fois chacun, au plus bas niveau : `hsk30Words`, aussi pour la dictée ; `g` l'id d'un texte
  modèle d'écriture : ses caractères, tous niveaux, cherchés à la demande), `handOrder` (ratés la dernière
  fois, cinq au plus, puis jamais écrits, autres ratés, réussis) ; page comme celles de `w2` (`w`, `c`), le caractère caché
  partout dans la phrase ; `handCheck` (`judgeInk` sur `hsk.pad`) : `run.ans` = le caractère (juste), celui lu ou `×`,
  `run.ink[question]` = `{s (traits en millièmes de la case), ok, n, want, read, miss, extra, like, close}` (`handInk`), gardés par
  `cleanHskRun` ; `handCorrHTML`/`handFill` (dessin et modèle `traitHTML` : `handCmpHTML`, partagé avec la dictée, comme `handVerdict` ; traits manquants `.ta.miss`), « Compter juste »
  `count`, « Le réécrire » `redo` (`hsk.redo`, `hsk.ghost` : modèle pâle `.pad-ghost`, `recheck` juge sans compter) ;
  `handBack` : un résultat des exercices du HSK 4 (`HSK_NEW`) qu'une version d'avant a retiré revient d'une autre copie
  (`mergeDocs`, `reloadState`), genre par genre, sauf après « Tout effacer » (`keptCards`). Feuilles : `handSheets` (choix), `handPrint` (`#print`, montré par `@media print`
  seulement, `HAND_PAGE` caractères par page A4, `HAND_CELLS` cases par ligne ; `window.print`).
- **Dictée** (HSK 4, 3.0 ; Pratique › Dictée, `dicHomeHTML`) : partie `dic` (dans `HSK_NEW`), `g` = un niveau de
  `DICS` (`dic1`…`dic4`) ou rien (tous). `dicList()` : les phrases d'exemple (`e`, `ep`, `ef`) des mots de `hsk30-1`…`hsk30-4`,
  de `DIC_MIN` à `DIC_MAX` caractères, chacune une fois, au niveau de son mot (le plus bas), id `"dic:" + la phrase`, `lo` le plus bas niveau de ses caractères de `HANDS`
  (`perDeck` ; `dicFit` garde d'une fois sur l'autre si une phrase et son pinyin s'alignent ; `dicById`) ;
  `dicPool(g)` (à la main : celles qui ont un caractère à écrire, `dicWrites`), `dicMake(w, c)` (`write` : places des caractères de `HANDS`
  jusqu'au niveau `c`, au moins 2 ; les autres et la ponctuation donnés), `dicItem(p)` (page `{k, id, w l'id du mot, c}`).
  Voix : `dicPlay` (dite à l'ouverture de la page, `dicLive` ; « Réécouter » `DIC_PLAYS` fois, en mémoire `dic.plays` ; « Plus lent »
  `settings.hskDicLent`, débit × 0,6) ; sans voix (`tts.ok` faux) : `dicMute`, rien à écrire. `settings.hskDic` (propre à l'appareil,
  choisi sur sa page, `hskSeg("dic", …)`, comme les autres choix des pages d'items : `HSK_SEG`) : `main`, chaque case dessinée sur `hsk.pad` (`dicPad` par `hskPadBind`, `dicStroke` : `handInk` dans
  `run.ink[id + "#" + n]`, n-ième case à écrire, `dic.n` la case en cours), jugée par `judgeInk` à « Vérifier » (`dicCheck`) :
  `run.ans[id]` = les caractères lus, un par case (`""` vide, `×` pas lu), « Compter juste » `d-count` ; `py`, le texte tapé
  (`run.txt`, `DIC_TXT`) devient `run.ans[id]` : `dicRead` (chiffres, 0 ou 5 et syllabe sans chiffre : neutre ; accents ; v et u: pour
  ü ; `r` après le chiffre : le 儿 collé), `dicSyls` (syllabes de `ep` et leurs caractères, `alignHan`), `dicJudge` (alignement au
  moindre coût : `ok`, `tn` ton faux, `ko` autre syllabe, `miss` oubliée, `ins` en trop ; un 儿 écrit à part compte collé ; `notes` :
  一, 不, ton neutre, syllabe sans ton, deux 3e tons, aucun ton), `dicRight`, `dicScore`. Correction : `dicCorrHTML` (phrase,
  pinyin, traduction, fautes marquées `.dic-tn`/`.dic-ko` ; à la main, chaque caractère raté à côté de son modèle, `handFill`).
  Actions `data-hsk="d-…"` : `dicAct`. Résultat dans `hskLog` comme les autres parties (`k` `"dic"`, `g` gardé par `hskG`).
- **Grammaire** (HSK 4, 3.0 ; HSK › Grammaire, `gramHomeHTML`) : `HSK_FICHES` contient les fiches d'ordre des mots (`k` `"w1"`) et celles de
  `exos/gram4.json` (`k` `"gram"`, rangées par `GRAM_GROUPS`), `ficheRow`, `hskFiche` (la même feuille). Parties `gq` (choisir
  le mot, `opts[0]` juste), `gs` (construire la phrase) et `gram` (`mix` : cinq de chaque, d'une fiche `run.g` ou de toutes ;
  `hskPool("gram", g)` les deux). `gs` : `BLOCS(p)` (blocs à remettre dans l'ordre, comme `w1`) ou, si la page a `m` `"trad"`
  (`settings.hskGram` quand elle est tirée), à traduire : `run.shown`, `hsk.hint`, `gramAct` (`g-show`, `g-hint`, `g-rate`),
  jugée par l'élève (1 ou 0). Le français est montré avant la réponse (il guide le choix), une fois seulement.
- **Mots qui se confondent, classificateurs** (HSK 4, 3.0 ; HSK › Mots qui se confondent, `motsHomeHTML`) : parties `conf` et `clf`
  (`MOTS`), `exos/mots4.json` ; ses fiches dans `HSK_FICHES` (`k` : leur partie ; `gr` : leur rangée, `MOTS_GROUPS`), `ficheRow`,
  `hskFiche` (la même feuille, « phrases à compléter »). Une question comme `gq` (`CHOOSE` : `opts[0]` juste, `hskRight`, `hskQHTML`, `hskCorrHTML`) : le
  français avant la réponse, les mots sur deux colonnes (`.mots-opts`), « Pourquoi » (`x`) et « La fiche » à la correction.
  `hskPick` : dix questions au plus, d'un groupe (`run.g`, gardé par `hskG`) ou de toute la partie, dans
  l'ordre de `handOrder` (ratées la dernière fois, cinq au plus, puis jamais faites, autres ratées, réussies), puis mélangées.
- **Écriture** (HSK 4, 3.0 ; HSK › Écriture, `wriHomeHTML`) : `WRIT` = `phr`, `txt` (`exos/ecrit4.json`), `ecr` (l'écriture blanche, `wriMock` :
  cinq `phr` et un `txt`, questions 65 à 70, `run.ends` 25 min qui courent aussi en arrière-plan). État dans `hskRun` :
  `txt` (question → texte tapé, `WRI_MAX` ; enregistré 800 ms après la frappe, `hskKeepSoon`, ou tout de suite, `hskKeep`, comme la dictée), `crit` (points cochés), `shown`
  (le modèle de la page est montré ; écriture blanche : la copie est rendue, `wriEnd`), `ans` 1 ou 0 (jugement de l'élève).
  En mémoire (`wri`) : photos (`wriForget` dans `hskFinish`), chronomètre (`wriOpen` garde la page quand on revient d'un autre
  onglet), verrou d'écran (`wriAwake`, par `awake(o, on)` comme l'écoute en continu, `WRI_AWAKE` 30 min au plus). `wriCheck` (texte tapé) : mot (`sep`), longueur, `WRI_LINK`
  (mots de liaison, soulignés dans les modèles par `wriMark`), `wriFaults` (`WRI_RULES`, `WRI_PAIRS` : des motifs sûrs ; les
  tests les passent sur toutes les phrases de l'appli et sur des phrases justes qui ressemblent à des fautes : toute nouvelle
  règle y ajoute les siennes). `wriGrid`/`wriCells` (texte dans les cases : deux vides, jamais un signe en début de ligne).
  `wriCut` : « Arrêter » demande avant de rendre une copie ou de perdre un texte pas jugé. `wriSend` (« Faire corriger ») :
  menu de partage au toucher (photo et `wriPrompt`), sinon copie ; un partage refusé le dit. `wriGuide` (la méthode),
  `wriPrint` (feuille-réponse, `printHTML`).
- **Écoute et lecture** (HSK 4, 3.0 ; HSK › Écoute et lecture, `examHomeHTML`) : parties `t1` à `t4` (section 0) et `r1` à `r5` (section 1),
  `exos/exam4.json`. Le moteur regarde la forme de la question plutôt que sa partie : `opts` et `q` (une question, corrigée
  tout de suite), `qs` (plusieurs sur une page : `hskAsk(it, j)`, `hskPerm(p, it, j)` sa part de `perm`, quatre par question),
  `items` (mots à placer), `parts` (phrases à replacer : `hskHoles`, réponse = l'indice de la phrase), `pairs` (`l1`) ;
  `hskQids` donne autant d'ids que de questions, `hskPick` vise un nombre de questions (pages entières) ou, à l'examen
  blanc, `sizes` (questions par page). Examen blanc `ex4` (`run.kind` `"exam"`, `run.k` `"ex4"` ; celui du HSK 3 a `run.k`
  `"e2"` et `"exam"` dans `hskLog`) : `HSK_EXAM` (nombre de sections), `hskExam(k)` (`EXAM3` ou `HSK_PARTS.ex4`),
  `hskSecs`, `hskLastSec`, `hskExamBox` (le bouton, ou la pause, avec `#hsk-confirm`). `hskListen` : une écoute seulement,
  `HSK4_WAIT` par question, une question après l'autre pour un texte qui en a plusieurs (`hsk.more` : « Question suivante » y
  passe, la page ne change qu'après la dernière ; au clavier, une lettre répond à la question posée) ; un texte long est dit
  phrase par phrase. `run.step` (`[page, question de la page, étape de hskSpeak]`, gardé par `cleanHskRun`) : un examen blanc
  (HSK 3 et 4) reprend là, sans redire ce qui a été entendu. `hskGone` (fichier pas arrivé) : l'examen attend, « Reprendre »
  désactivé, `renderHsk` le remet en pause.
- **Examen sur papier** (HSK 4, 3.0 ; HSK › Examen sur papier, `papHomeHTML`, partie `pap` : `run.kind` `"exam"`, `run.k` `"pap"`, `run.g` le sujet) :
  `papers()` (`HSK.sujet`), `papOf(g)`, `papPages(S)` (les 64 questions, l'ordre des réponses tiré de l'id par `papMix` : le même
  sur chaque appareil), `papHeld()` (exercices des sujets gardés pas encore passés : `hskPool` les écarte), `papCode` (quatre
  chiffres tirés de ce qui est imprimé), `papBook(S, sec)` (le cahier, imprimé par `papPrint` ou à l'écran), `papPrint(S,
  "cahier" | "feuille")` (`#print` ; la feuille-réponse finit par `wriSheetHTML`), `papSheet` (la feuille d'un sujet).
  Phases `run.ph` (`PAP_PH`, `PAP` : nom, minutes, texte, ce qui est dit) : `ecoute` (`hskListen`, `papIntro` annonce la partie et
  les numéros ; rien à toucher), `report` 5 min, `lecture` 30, `ecriture` 25 (`papGo`, `papNext`, « Passer » `p-go` avec
  confirmation ; `papTick` : cinq minutes avant la fin, dit une fois ; `papUp` : temps écoulé, vu plus de deux minutes après :
  la phase suivante attend en pause), puis `fin` (`papHubHTML` : l'oral, les réponses, la copie) et `saisie`
  (`papAnswersHTML`, `p-ans`, `papVal` : la valeur d'une lettre, `papKey` au clavier). Écran éteint (`hskPause(true)`) : seule
  l'écoute attend, le temps court (`wriAwake` garde l'écran allumé, `papLive`). L'oral et la copie : `papSub(k)`, un exercice
  `oral` ou `ecr` (copie rendue, `shown`) avec `back` = l'examen ; `papBack` y revient avec `run.marks` (10 par phrase, 50 le
  texte, 20 par question d'oral ; modifiables, `papMark`) ; arrêté sans rien de jugé, `hskFinish` y revient aussi. Résultat :
  `hskPoints` (écoute et lecture sur 100, `marks`), `papEndHTML` ; `hskLog` `k` `"pap"`, `g`, `pts` de quatre notes (`null` :
  pas passé), `papWritten`.
- **Lecture avec le dictionnaire** (Pratique › Lectures, `readHomeHTML` ; bloc « reading with the dictionary »
  avant `hskAnswer`, CSS `.rd-…`) : `READS` (genres : `r3`, `r4`, `r5`, `t3`, `t4` d'`exam4.json`, `l3` de `hsk3.json`), `rdPool(k)`
  (sans les textes de `papHeld()`), `rdText(k, it)` (`{zh, py, fr, s, qs}`, un texte de chaque forme). `#hsk-read` prend la place
  de la page : `readOn(home, fresh)` dans `renderHsk` (un exercice à l'écran le cache ; l'onglet HSK aussi, sans oublier le texte, que
  Pratique retrouve ; « ‹ Pratique » le ferme, `rdShut`), état en mémoire `rd` (`g` le genre,
  `id` le texte, `null` : la liste). `rdGo(g, id)` note `state.lus[id]` (ms ; `cleanLus`, `LUS_MAX` défini avant `loadState` ;
  partagé, `mergeDocs` garde le plus récent). Découpage : `rdCut` (à chaque caractère, le mot le plus long de `DECK`, `RD_LONG`,
  par `deckIndex()`, le `wordIndex()` gardé tant que `DECK` ne change pas, `perDeck` ; refait quand `DECK` change : `rdSig`), `rdLoad` (phrases `RD_SENT`, pinyin aligné caractère par
  caractère par `alignHan`, sinon `rd.pyl` : le pinyin sous chaque phrase ou sous le texte), `rdTextHTML` (`.rs` phrase, `.rg`
  groupe insécable, `button.rw[data-i]` mot avec `.rp` pinyin et `.rz`, `.rx` ponctuation ; un seul `tabindex` 0, flèches,
  `rdKey`). Bulle `#rd-pop` (`rdShow(i)`, `rdPopHTML`, `rdFill`, `rdPlace` : `position: fixed`, gardée dans `#main` ; `rdClose`) :
  `rdSpan(a, n)` (`{h, read, words}` : les mots de ces caractères, ceux que lit le pinyin du texte d'abord, `sameReading`),
  « Aussi » `pick`, « Dans » (mots qui contiennent un caractère inconnu), « Mot plus long » `grow`, interrupteurs `inl`
  (`setInList`), `rdAdd` (mot inconnu : `addSheet` avec `prefillFrom`, le pinyin et la phrase du texte). `rdListen` (« Écouter » :
  `hskSpeak` phrase par phrase, `rdMark` surligne `.rs.on`, `rdHush`), `rdQsHTML` (questions corrigées tout de suite, `rd.ans`,
  pas dans `hskLog`), `rdAct`, `bindRead`.
  Lectures graduées (`exos/lecture.json`, `HSK.lec`, dans `HSK_BY`) : `LECS` (`lec3`, `lec4` : genre, nom, niveau, ce qu'il
  est, son chinois ; avant `READS` sur la page Lectures, `rdLec`, `rdGenre`, `rdZh`), `LEC_GENRES`, `rdLecWhat` (série et épisode, sinon
  le genre : liste et titre `.rd-title`, `.rd-title-fr`). `rdText` rend `lec` (le texte lui-même) ; `rdLoad` passe alors à
  `rdLoadLec` (mots tels que le fichier les coupe, jamais `rdCut` ni « Mot plus long » ; pinyin de chaque mot aligné sur ses
  caractères, `rd.syl`), `rdHere()` (le mot du texte sous la bulle : `.rd-here` « Ici : » son sens dans la phrase, son
  niveau, puis le dictionnaire), `.rw.nw` (mot au-dessus du niveau, pointillés), `.rd-par` (paragraphe), `.rd-frl` (traduction
  de chaque phrase sous elle, `show-fr` ; pas de `#rd-fr`), « La phrase en français » (`data-rd="tr"`, `rd.tr`, `.rd-sent`),
  `rdAdd` y ajoute le pinyin du mot, son sens et la traduction de la phrase (`ef`).
  « Lire à voix haute » (bouton `data-rd="al"`, seulement si `mic.ok()` ; bloc « Lire à voix haute » après `rdMark`, actions
  `al…` : `alAct`, avant les actions de la bulle) : `rd.al` = `{s la phrase marquée (-1 : plus aucune), ph, why, one, tok, noMic}`
  (`ph` : `start` le micro s'ouvre, `rec`, `saving`, `idle` en pause (`why` « idle » : rien dit en 9 s ; `noMic`), `end` tout lu),
  `alList()` (phrases avec des caractères, `S.hn`), `alAt()`, `alNew` (à la première phrase pas encore lue), `alToggle`,
  `alRec(s)` (`.rs.al-now`, `alMark` ; `mic.start` avec `opt.pcm` = `hearOn()`, `AL_MAX` s au plus), `alNext` (« Phrase
  suivante » / « J'ai fini » : la prise dans `rd.takes`, phrase → `{url, sec}`, puis `hearSend(String(s), prise, [{zh, py}],
  "lu", rd.heard, alShow)` ; la suivante enregistrée aussitôt), `alQuiet(why)` (l'enregistrement en cours jeté, la lecture
  attend ; appelé par `hskQuiet`, `openSheet`, `visibilitychange`, `readOn`, `rdListen`, « Écouter » de la bulle), `alOne(s)`
  (« Relire » : `one` garde où en était la lecture), `alForget` (le texte quitté : `rdGo`, `rdShut`, `readOn`, « ← Les textes »,
  « ‹ Lectures »), `alClose`, `alPaint` (panneau `#rd-alp`, `position: sticky` en bas pendant la lecture, `.end` à la fin),
  `alPanelHTML`, `alSentInner(s)` (sous chaque phrase lue, `.rd-al[data-al]` : comparaison comme l'oral, `hearMarkHTML`,
  `hearSaidHTML`, « Ma voix » `takePlay`, « Le modèle » `alModel`, « Relire »), `alSum`/`alSumHTML` (`#al-sum` : caractères
  compris sur tout le texte, phrases « À relire » `al-see` → `alSee`, `hearKeyHTML`, `HEAR_NOTE`), `AL_OFF` (sans Whisper).
- **Oral et conversations** (HSK 4, 3.0 ; HSK › Oral, `oralHomeHTML` : `rep`, `img`, `ask`, l'oral blanc ; Pratique ›
  Conversations, `diaHomeHTML`) : `ORAL` = `rep`, `img`, `ask`, `dia` (`exos/oral4.json`, chargé
  par `hskLoad` avec les autres ; `HSK_PARTS[k].set` : questions d'un exercice), `oral` (une suite `rep rep img ask ask`,
  `oralMock`). Page en mémoire `oral` : `phase` (`listen`, `ready`, `prep`, `rec`, `saving`, `model`, `bilan`, `wait` après une
  mise en veille ; conversation : `intro`, `them`, `you`), `takes` (question → `{url, sec}`, enregistrements en mémoire seulement,
  `oralForget`), `log` et `at` (conversation) ; `oralOpen`/`oralGo` (une page s'ouvre), `oralTimer` (`ORAL_SEC`, `hsk.pace`),
  `oralListen`, `oralSpeak`, `oralDone`, `diaNext`, `diaSay`, `diaSpeak`, `diaDone`, `diaOn`, `oralCut` (« Arrêter » montre ce qui
  est dit), `oralStop` (appelé par `hskQuiet`). `mic` : un enregistrement à la fois (`MediaRecorder`, mp4 sur iPhone), niveau et
  fin de parole par un `AnalyserNode` (`onQuiet` : 1,8 s de silence après de la voix ; `onIdle` : rien en 9 s, l'autre
  redemande, `DIA_AGAIN` ; `opt.quiet` change ce délai, `opt.pcm` : voir Tes tons, et l'oral quand `hearOn()`), libéré après chaque prise (sinon l'iPhone
  baisse le son). Jugement de l'élève : `run.ans[q]` 1 ou 0
  (une conversation : `id.n`, n = le n-ième tour de l'élève, `diaTurns`), `run.g`/`hskLog[].g` = la conversation. Pas de
  reconnaissance vocale de l'appareil (indisponible dans une appli installée sur iPhone, et la voix partirait chez Apple ou
  Google) ; seuls les tons d'un mot de deux à quatre syllabes sont jugés sur l'appareil, d'après la hauteur de la voix (Tes tons).
- **Écoute en continu** (Pratique › Écoute en continu, `ecHomeHTML` ; bloc « listening on the go » après `dicHomeHTML`, CSS `.ec-…`) :
  la voix dit chaque mot, son sens en français, sa phrase d'exemple et sa traduction ; rien n'est noté (ni seaux, ni `log`, ni
  `hskLog`). État en mémoire `ec` (`st` : `""`, `play`, `pause`, `end` ; `ids` les mots, `i` le mot, `S` ses étapes, `j` l'étape,
  `tok` : une suite remplacée n'agit plus, `saying`, `u` l'énoncé en cours gardé (Safari perd la fin d'un énoncé oublié), `lock`
  et `ask` pour `awake`). `EC_SRC` (`revoir`, `nouveaux`, `vus` : nom, état dans le sommaire, état sans mot, texte sans mot, ce que
  c'est), `ecPool(src)` (`revoir` : `lineOf` sans les mots `inPass` ; `nouveaux` : les `EC_NEW` premiers `inPass` ; `vus` : les mots
  vus des listes actives, mélangés), `ecCount`. `ecSteps(w)` : `[1 français ou 0 chinois, texte, part (`w`, `f`, `e`, `ef`), pause
  après]` (`EC_GAP` après la question, `EC_STEP`, `EC_NEXT` après la dernière, × `hsk.pace`) ; `ecFr` (le français dit : sans
  parenthèse qui contient du chinois, sans chinois, abréviations `EC_ABBR` en entier ; l'affichage garde `senses`, `frTypo`).
  `frVoice()` (voix française par défaut de l'appareil, sinon de France, jamais une voix fantaisie `ELOQ`), `ecSay(texte, fr,
  fin)` (garde de temps si la fin se perd), `ecPlay` (étape après étape ; un mot disparu est sauté), `ecStart`, `ecHalt`,
  `ecPause` (appelé par `hskQuiet` : quitter la page, l'onglet, commencer un exercice), `ecResume`, `ecStop`, `ecEnd` (« Fin de
  l'écoute. »), `ecMove(d)` (en lecture, « Précédent » au milieu d'un mot le reprend), `ecSrc` (autres mots pendant l'écoute : elle
  repart avec eux), `ecAct` (`data-ec` = `go`, `toggle`, `prev`, `next`, `black`, `stop`), `ecKey` (Espace, ← →, rien de focalisé).
  L'appli en arrière-plan ne l'arrête pas : `visibilitychange` ne fait pas `hskSilence` pendant l'écoute, `renderHsk` ne fait
  pas `hskQuiet` sur sa page ; au retour, `ecWake` (verrou d'écran repris, `speechSynthesis.resume`, la ligne redite si rien ne
  parle). Écran allumé pendant la lecture : `ecAwake` → `awake(o, on)` (Wake Lock, partagé avec `wriAwake`). Affichage :
  `ecNowHTML` (le mot dévoilé au fil des étapes, tout en pause ; `.on` la ligne dite ; le mot souligné dans l'exemple, `markHead`,
  `markPinyin`), `ecBtnsHTML`, `ecPaint` (boutons redessinés seulement s'ils changent : le focus reste). Écran noir : `ecBlack(on)`
  (`#ec-black`, `role="dialog"`, une touche courte ne fait rien, appui de `EC_HOLD` puis lâcher, ou Échap, Entrée, Espace : retour,
  focus sur « Écran noir »), `ecBlackPaint`. Que l'iPhone continue de parler écran verrouillé n'a pas été vérifié.
- **Prononciation vérifiée en ligne** (réglage `hskHear`, Réglages › Synchroniser les appareils, `#hear-row`, `#sw-hear`,
  `renderHear` : désactivé sans code) : `hearOn()` (réglage, code de synchronisation, `navigator.onLine`) ; `oralSpeak` et
  `diaSpeak` demandent alors les échantillons (`opt.pcm`), et `oralDone`/`diaDone` appellent `hearSend(q, prise, textes
  attendus, partie, M = oral.heard, show = hearShow)` (`rep` : le texte ; `dia` : les réponses modèles `oral.o.r` ; `img`, `ask` :
  aucun ; `lu` : une phrase lue à voix haute, `rd.heard` et `alShow`, voir Lecture avec le dictionnaire) : les échantillons
  quittent la prise (lourds), `hearWav` (WAV 16 kHz, 16 bits, mono, silences du début et de la fin coupés, niveau relevé dix
  fois au plus, `HEAR_MAX` secondes), `hearCall` (`POST /p/<clé>/ecoute` du serveur de synchronisation par `serverCall`, comme `syncCall` et `remindCall`, requête simple sans
  `Content-Type` ; `HEAR_ERRORS` : 404 ou 405 = serveur pas redéployé, 501 = pas de liaison `AI`). `oral.heard` : question →
  `{st (wait, ok, err), text, err, want, kind, cmp}`, oublié avec les prises (`oralForget`) ; une réponse d'une prise remplacée
  n'agit plus. Affichage : `hearHTML(q)` (zone `aria-live` `[data-hear]`, sous le modèle de `rep`, `img`, `ask`, sous les
  réponses modèles d'un tour pas à pas, dans `oralBilan` et `oralCorrHTML`), `hearShow` (la remplit quand Whisper répond),
  `hearInner` (`hearOf` la comparaison gardée, `hearSaidHTML` ce qu'il a compris, avec `.h-x` en trop ; `hearMarkHTML` le texte attendu marqué : `.h-miss` oublié, `ruby.h-ko` autre mot,
  `.h-tone` même syllabe autre ton, `.h-same` même son, compté juste ; le compte, `hearGood` ; la légende, `hearKeyHTML` ; la note,
  `HEAR_NOTE` : compris, pas les tons ; une prise réentendue : `takePlay`). Comparaison : `hearCmp` (la réponse attendue la plus proche), `hearAlign` (distance d'édition sur les caractères,
  pinyin du texte attendu par `alignHan`), `hearRel` (`ok`, `same`, `tone`, `ko` ; 二 pour 两 juste), `hearReads` (lectures
  d'un caractère dans `DECK`), `hearNums`/`zhNum` (chiffres de Whisper en caractères). `run.ans` reste le jugement de
  l'élève.
- **Rappel chaque jour** (Réglages › Synchroniser les appareils, `#remind-row`, `#sw-remind`, `#remind-box` : heures et minutes
  `#remind-h`/`#remind-m` de 15 en 15, `#remind-status`, `[data-remind="test"]` ; `renderRemind`, `bindRemind`) : Web Push,
  sur iPhone seulement dans l'appli installée (iOS 16.4 ou plus), avec un code de synchronisation (`pushOK`). `remindOn` (le
  bouton : la permission demandée d'abord, pendant le toucher), `remindSub` (clé publique du serveur, `pushManager.subscribe`,
  un abonnement d'une autre clé refait ; `PUT /p/<clé>/rappel` avec l'adresse, ses clés, `at`, `tz`, l'adresse d'avant `old`,
  le plan), `remindOff` (le serveur prévenu, puis `unsubscribe` ; aussi par « Arrêter » de la synchronisation), `remindCheck`
  (6 s après le démarrage, réseau retrouvé, code changé une fois par code `remindTried` : abonnement disparu, autre adresse,
  autre code, autre fuseau ou erreur : `remindSub` de nouveau), `remindHour` (un changement pendant un échange part après,
  `remindPend`), `remindTest` (synchronise, puis `POST …/rappel/essai`), `remindCall` (404 « adresse inconnue » : serveur pas
  redéployé). Le texte, calculé par le serveur : `remindPlan(cards)` (`dueByDay`, comme les révisions prévues de Progrès ; `{day, at, voir, due}` : mots à voir des listes actives,
  `due[i]` mots à revoir le jour `day + i` au plus tard, ratés compris, 14 jours, `REMIND_DAYS` ; null avant les listes),
  ajouté à chaque document envoyé (`withPlan` dans `syncNow`) et retiré de chaque document reçu (`planLess` dans `checkDoc`) :
  ce n'est jamais un changement à fusionner, `docOf` et `mergeDocs` l'ignorent ; aussi envoyé avec l'abonnement et l'essai (le
  serveur le garde s'il est plus récent). Le serveur lit aussi `log[jour]` et `errs` (carnet d'erreurs, jour dû `d`). Message
  `{rappel: true}` de sw.js (notification touchée) : `showView("study")`.
- **Onglets HSK et Pratique** (un seul `#view-hsk` : `current` vaut `"hsk"` pour les deux, `hskSide` = `"hsk"` ou `"prac"` dit
  lequel est montré ; bouton `data-view="prac"`, `showView("prac")`, `aria-label` de la vue) : HSK n'a que ce qui prépare l'examen,
  Pratique les lectures, les conversations, Tes tons, la dictée et l'écoute en continu. `HSK_ITEMS[côté]` : les items, `{id, g (4 ou 3 : leur titre
  dans le sommaire), zh, nom, d, page(seen) (le HTML de la page), st(seen) → [grand, petit] (où il en est), hot}` ; HSK : `today`,
  `err`, `ex4`, `wri`, `oral`, `gram`, `mots`, `hand`, `pap`, `hsk3` (par partie), `fiches` (ordre des mots), `exam3`, `bil`, `log` (voir
  Aujourd'hui et Bilan ; la date de l'examen, `examWhen`, sous le titre HSK 4) ; Pratique : `lec`, `dia`, `tons`, `dic`, `ecoute`, `log`
  (`logHTML(côté)` : les résultats de ses parties, `hskLogOf`, une ligne par `logRow`). `hskMenuHTML(côté, seen)` (le
  sommaire, `button.hsk-part[data-item]`), `renderHskHome` (le sommaire ou la page de `hskAt[hskSide]`, sous « ‹ HSK » /
  « ‹ Pratique » `[data-menu]` ; un `#hsk-confirm` ajouté si la page n'en a pas), `hskOpen(id)` (null : le sommaire ; le focus sur
  « ‹ … », ou de retour sur la ligne de l'item), `tabTouched(v)` (l'onglet déjà montré, touché : son sommaire, sauf un exercice
  à l'écran). Un seul `state.hskRun` : son côté vient de sa partie, `PRAC_PARTS` (`dic`, `dia`), `sideOf(run)`, `hskMine(run)`
  (l'exercice est de l'onglet montré : sinon il ne s'affiche pas, ses touches, sa voix, son chronomètre ne font rien : `hskLive`,
  `papLive`, `hskClock`, `hskKey`), `hskShown()`. `hskBegin` demande d'abord si un examen est en pause (il serait perdu) ou si un
  exercice de l'autre onglet est en cours (`data-end` : `hskFinish(true)` l'enregistre sans rien dessiner, puis le nouveau
  commence) ; `hskStart` d'un exercice de l'autre onglet (la dictée sans voix propose les caractères à la main) y passe, sur son
  item (`HSK_ITEM_OF`).
- **Exercices HSK** (`#view-hsk` : `#hsk-home`, `#hsk-run` avec `#hsk-where`, `#hsk-clock`, `#hsk-stop`,
  `#hsk-page`) : le HSK 3 (2.0) sans les images (écoute, partie 1). `HSK_PARTS` (par partie : section `sec` 0 écoute, 1
  lecture, 2 écriture, nom chinois et français, `n` questions à l'examen, `first` son premier numéro au HSK, `group` : plusieurs
  questions par page ; `self` : jugé par l'élève, `mock` : les parties qu'un examen blanc du HSK 4 enchaîne, `min`
  ses minutes, `mix` : les parties qu'un exercice mélange), `hskOf(g)` (ce que nomme un `g` : fiche, niveau, conversation, sujet), `hskLive(ks)` (la page à l'écran si elle
  est d'une de ces parties), `HSK_KEYS` (défini avant `loadState`), `HSK_SECS` (temps : lecture 30 min, écriture
  15, écoute au rythme de la voix ; `Oral` pour l'examen sur papier). `hskLoad` (`exos/hsk3.json`, `oral4.json`, `ecrit4.json`, `gram4.json`, `exam4.json`, `mots4.json` une fois, `HSK`, `HSK_BY` par id, `HSK_FICHES` ; `hskGap` : un fichier
  manque, redemandé à l'ouverture de l'onglet). `hskSaved` enregistre sans synchroniser (`save(true)` : `hskRun` est propre à l'appareil). `w2` vient des listes
  `hsk1`-`hsk3` : `w2Words`, `w2Make(w, c)` (le c-ième caractère du mot caché dans sa phrase, sa syllabe par `alignHan` sur
  `ep` ; ni un 儿 collé ni le caractère d'avant, une seule syllabe : le 儿 de 儿子 oui), `w2Chars` (une question par
  caractère, id `"w2:" + caractère`, `at` : les mots dont la phrase peut le cacher ; gardé tant que `DECK` ne change pas),
  `w2Same` (homophones au ton près, pour « Au clavier » : ceux des phrases, puis ceux du dictionnaire). Une page `{k, id, perm (ordre des
  réponses ou des blocs à l'écran), w, c, cands}` (`hskPage(k, it, used)` ; `w2` : `w` le mot de la phrase, tirée au hasard
  parmi les mots que `used` n'a pas déjà dans la série, sinon le caractère attend une autre série ; une page d'avant, id `"w2:" + id du mot`, reste lisible par `hskItem`), ses questions `hskQids` (`id`, ou `id.0`…`id.4`), `hskItem`.
  `hskPick(k, n, g)` : jamais posées d'abord, puis ratées la dernière fois (`hskSeen`, d'après `hskLog`), au hasard entre égales
  (`g` : les phrases `w1` de la fiche `g` seulement, `hskPool(k, g)`).
  Réponses dans `run.ans` (`e2` booléen, `e3`/`e4`/`l3` indice de la réponse d'origine, `l1` indice de la paire, `l2` le mot,
  `w1` les indices des blocs dans l'ordre choisi, `w2` le caractère ; `""` : « Je ne sais pas ») ; `hskRight` (`w1` : la
  phrase ou une de ses `alt`, sans ponctuation finale), `hskTally`, `hskPoints` (chaque section sur 100). `state.hskRun`
  (`cleanHskRun` ; propre à l'appareil, hors du document partagé, gardé par `stateFromDoc` et par `reloadState` quand l'onglet
  HSK est à l'écran) : `kind` `part` (dix questions, `HSK_PRACTICE`, chacune corrigée tout de suite, `chk` ; `l1`, `l2`, `w1`
  par « Vérifier ») ou `exam` (`hskStart` : toutes les parties dans l'ordre du HSK ; écoute : chaque enregistrement deux fois,
  `HSK_WAIT` pour répondre, question suivante d'elle-même ; lecture et écriture : `ends`, `hskClock` chaque seconde, page
  libre dans la section, grille `.hsk-sheet` (classe `fait`, pas `done`, déjà prise), « Finir la lecture » `hskNextSec`) ;
  `hskPause` (examen seulement : `left`, au moins 1 ms) quand on quitte l'onglet (`showView`) ou l'appli (`visibilitychange`),
  `hskResume`, `hskFinish` (une ligne de `hskLog`, `done` : `renderHskEnd`, corrections repliées). `hskSpeak` (voix de
  l'appareil : `hskVoices`, homme `MALE_VOICE`, femme `tts.voice` ; sans l'une, l'autre plus grave ou plus aiguë par
  `pitch` ; `said` garde les énoncés, une garde de temps si leur fin se perd), `hskListen` (examen deux fois, exercice une,
  « Réécouter »), `hsk.tok` (une page ou un enregistrement remplacé n'agit plus), `hskQuiet`, `hsk.pace` (facteur de toutes
  les attentes : les tests le réduisent). Sans voix (`tts.ok` faux), le texte s'affiche. `renderHsk(fresh)` (`fresh` : page
  qui s'ouvre, son enregistrement part ; sinon redessinée après une réponse, le focus clavier gardé), `renderHskHome`,
  `renderHskPage`, `hskQHTML`, `hskNavHTML`, `hskCorrHTML` (texte entendu ou lu avec `hskT` : pinyin et traduction ligne à
  ligne ; mots de `l2` par `hskWordsHTML`/`hskWord`), `hskAnswer` (`l1`/`l2` : une lettre ne va qu'à une phrase), `hskAct`
  (`data-hsk`), `hskKey` (A, B, C ou 1, 2, 3 ; Entrée), `bindHsk`. `hskLog` (`cleanHskLog`, `HSK_LOG_MAX` = 200) :
  `{start, at, k (partie ou "exam"), g, ok, ko, pts}`. Les exercices ne touchent pas aux seaux. Ordre des mots : item
  `fiches` (`fichesHTML`, `.hsk-part[data-fiche]` ; `hskStats(k, g)` : questions d'une partie ou phrases d'une
  fiche, faites, dernier résultat, `hskScore` ; « Toutes les règles mélangées » = `w1`), `hskFiche(id)` (feuille : `tag`,
  schémas en cases `.slot` (`.on` : la règle), `txt` par `hskFr` (`zhWrap` et `**gras**`), exemples écoutés (`data-fsay`),
  fautes `.fiche-trap`, « S'entraîner » `data-fgo` → `hskBegin("part", "w1", g)`, ou « Retour à l'exercice » pendant un
  exercice ; après un examen blanc fini, une confirmation `#fiche-confirm` d'abord : ses corrections partiraient ; titre
  de la feuille par `hskFr`) ; `run.g` et `hskLog[].g` (`w1` et les exercices du HSK 4 qui en ont un : `hskG`, pour `cleanHskRun`/`cleanHskLog` ;
  `fichesBack` : un `g` qu'une version d'avant les fiches a retiré revient d'une autre copie du même résultat, dans
  `mergeDocs`, `stateFromDoc` et `reloadState`), `hskWhere(run)` (en-tête de tout exercice : la fiche, sinon la partie),
  bouton « La fiche » (`data-fiche`) pendant l'exercice et à la fin (« Encore 10 questions » si la fiche a disparu : la
  partie entière), « La règle » dans la correction de toute phrase `w1` qui a un `g`.
- **Aujourd'hui et Bilan** (HSK › Aujourd'hui, premier item du sommaire, `planHTML`, `planSt` ; HSK › Bilan, avant-dernier,
  `bilanHTML`, `bilanSt`) : chaque réponse de `hskLog` compte pour sa partie, `qPart(q)` (le début de son id ; aussi `errK`) :
  `hskAnswers(de, à)` (partie → `[{ok, at}]`, les plus récentes d'abord), `ansOf`, `rateOf(réponses, n)`, `pctOf`. `PLAN_AREAS` :
  les domaines du HSK 4 (`ecoute`, `lecture`, `ecrit`, `oral` : `main`, une section de l'examen, `self` jugé par l'élève ; `gram`,
  `confus`, `hand`), leurs parties `ks` (`go` : ce qu'un exercice du jour commence, sinon l'une d'elles). `planToday()` : les tâches
  du jour, `mots` (`planWords` : pendant le premier tour, `want` nouveaux mots par jour (`passWant`, null sans date) et `p` vus
  aujourd'hui (`log[jour].p`) ; ensuite les mots à revoir), `err` (questions dues du carnet, ou une série faite aujourd'hui), puis
  les `settings.hskPlan` premiers domaines de `planAreas` (plus `planMore`, « Un exercice de plus », en mémoire, pour le jour) :
  d'après les réponses d'avant aujourd'hui seulement (le plan ne change pas de la journée), score = jours depuis la dernière
  réponse (30 au plus, 30 si jamais) + 7 × la part ratée des `PLAN_RATE` dernières, × 0,7 hors des sections ; `go` : la partie
  jamais faite, sinon la plus faible, sinon la plus ancienne ; fait = une réponse du domaine aujourd'hui, hors du carnet. Examen
  blanc (`mock`) : le dernier `ex4` ou `pap`, un tous les `planMock(jours avant l'examen)` (42, 21 ou 10) ; sur papier à 120 jours
  ou moins s'il reste un sujet. `planRow` (`data-pa` = `mots`, `more` : `planAct` ; `data-part` ; `data-task` le domaine ;
  classe `fait`), `#plan-exam` (la date de l'examen, `settings.exam`, comme Réglages › Examen ; en haut sans date à venir,
  `examDay`), `hskSeg("plan", …)`. Bilan : une tuile `.bil-tile[data-sec]` par section (bonnes réponses des 30 derniers jours,
  écart avec les 30 d'avant, barres `.bil-spark` des `PLAN_WEEKS` semaines, `role="img"` et leur texte), les cinq derniers examens
  blancs (`logRow`), les parties de `BIL_KS` qui ont trois réponses au moins, de la plus faible (`.bil-types`, barre `.bil-bar`,
  `data-part`), les fiches (`gq`, `gs`, `conf`, `clf` : `g`) où la dernière réponse de chaque phrase (`hskSeen`) est le plus souvent
  fausse (`data-fiche`).
- **Carnet d'erreurs** (HSK › Carnet d'erreurs, deuxième item du sommaire, après Aujourd'hui : `errHomeHTML`, `#err-box`, classe `quiet` sans rien à revoir ; Progrès :
  `#errs-glance`, `renderErrGlance`, qui ouvre cet item) : `state.errs[question] = {b étape (0 à ERR_OUT), d jour où elle revient, n erreurs, at
  dernier changement}` (`ERR_DAYS` = 1, 3, 7, 14 jours ; `b` = `ERR_OUT` sans `d` : sortie, gardée pour que la fusion ne la
  fasse pas revenir), ids des questions de `hskQids` (`id.j` sur une page de groupe, `w2:` et `hand:` + caractère, `dic:` + phrase). Constantes
  et `cleanErrs`, `errsFrom` (premier remplissage, d'après le dernier résultat de chaque question de `hskLog`, dans
  `normalizeState`) avant `loadState` ; `errK(q)` la partie d'une question, `null` hors de `ERR_PARTS` (parties jugées par
  l'ordinateur, dictée, `conf` et `clf` compris ; une nouvelle partie dont `hskPage`/`errItem` savent refaire la page s'y ajoute ;
  une phrase de dictée revient au niveau 4, `c` = 4 : tous ses caractères à savoir écrire, puisqu'elle a pu être ratée dans une série de
  tous les niveaux ; à la main, une phrase sans caractère à écrire n'est pas posée). `errNote(ok, ko)` (dans
  `hskFinish`, tout exercice) : un raté (mauvaise réponse, rien, « Je ne sais pas ») entre ou revient à l'étape 0, dû le
  lendemain ; un réussi dû passe à l'étape suivante, sort après la dernière ; réussi avant d'être dû : rien. Partie `err`
  (`HSK_PARTS.err`, dans `HSK_NEW` pour `handBack`) : `hskStart` prend `errPages()` (dus, les plus anciens d'abord, une page
  par question ou groupe, `ERR_SET` = 20 questions environ, mélangées ; `errItem(q)` : la page d'une question, `null` si elle
  ne peut pas être posée ici : fichier pas arrivé, disparue, sujet gardé `papHeld`), chaque page corrigée tout de suite ;
  `errEndHTML` (écran de fin : ce qu'est devenue chaque question), `errAgainHTML` (« Revoir encore »). `errNow()` (`{all, due, next, today}`), `errGist` (la question en une ligne),
  `errWhen`. Synchronisation : `errs` dans `docOf`, `stateFromDoc` (`has`), `reloadState` (fenêtre d'une version d'avant),
  `mergeDocs` (`mergeMap` et `errBoth` : l'étape la plus avancée, puis `d`, puis `at` ; `n` additionné depuis la base).
- **Synchronisation des appareils** (Réglages › `#sync-box`, `renderSync`, `renderSyncStatus`, `syncJoin`, `copiesSheet`) :
  `docOf(state)` donne le document partagé (pris comme après un rechargement, `normalizeState` : ce qu'il complète n'est pas
  un changement ; tout sauf `DEVICE_SETTINGS` = `autoAudio`, `rate`, `theme`, `textSize`, `motion`, `compact`, `zhFont`, `hskPen`, `hskBook`, `hskHear`, `hskDic`, `hskDicLent`, et sauf la `pause` de l'apprentissage (`sansPause`), le jeton GitHub ; `custom`, `lists`,
  `learnLog`, `hskLog` et `toneLog` (par `start`) en maps par id ; `lus` ; `listsAt` ; pas `hskRun`), `stateFromDoc` l'inverse (un champ absent du document, version
  d'avant ou copie du serveur, garde celui de l'appareil ; un apprentissage venu d'ailleurs est en pause ici), `applyDoc` l'applique (`recomputeDue` si les délais changent, `mergeTel`,
  `afterDeckChange`). `mergeDocs(base, ici, serveur)` : `mergeMap` (une clé changée d'un seul côté prend ce côté, même plus
  bas, suppression comprise ; changée des deux côtés : la règle de la collection, même à valeur égale), `mergeCard` (la
  progression la plus avancée, `cardAhead` : seau, puis `d`, `t`, `r` ; `r` et `l` additionnés depuis la base ; remise à zéro
  d'un côté et révision de l'autre : la carte reste), `mergeDay` (historique additionné), réglages absents d'un document (version d'avant) comptés à leur valeur de `DEFAULTS`, `mergeSet` (ids des listes : ajout
  ou retrait d'un côté), apprentissage et test (`run` : changé d'un seul côté, ce côté ; des deux, `learnBoth`, le plus
  avancé : dernier passage, puis tour, puis moins de mots restants, puis `at`, ou `testBoth`, toutes les réponses gardées,
  celles d'ici d'abord, et les mots que personne n'a passés ; le côté qui a déjà toutes les réponses de l'autre est pris
  tel quel, sinon deux fenêtres s'échangeraient l'ordre sans fin ; deux `start` différents : `laterRun`, le plus récent ;
  abandonné d'un côté et avancé de l'autre : il reste, sauf si son `start` est dans `ended`, union des deux côtés),
  `learnLog`, `hskLog` et `toneLog` (union, `capLog` ; `fichesBack` pour `g`), `errs` (`errBoth`, voir Carnet d'erreurs), `lus` (par texte, le plus récent), un champ absent d'un document (version d'avant) compté comme inchangé (`field`),
  réglages : ceux de l'appareil qui fusionne ; sans base (premier code sur un appareil) : maximum,
  union, réglages du côté le plus avancé. `syncNow` : sans changement ici, `GET ?have=v` ; sinon `PUT {v de la base}` ; un 409
  apporte le document du serveur, fusion, nouvel envoi ; les changements faits pendant l'échange restent (`mergeDocs(local, now,
  …)`) ; `checkDoc` refuse un document d'une version plus récente (`SYNC_FMT`, `SCHED`) et retire son `plan` (rappel chaque jour). `syncSoon(ms, dirty)` (jamais plus
  tard qu'une synchronisation déjà prévue) : `save()` (20 s), démarrage (`useLists` « first »), retour au premier plan,
  réseau retrouvé ; mise en arrière-plan : tout de suite si un changement attend. `listsBehind()` (un autre appareil a des
  listes de decks/ plus récentes, `listsAt`) : `mergeTel` ne retire pas les ids inconnus ni les `listEdits`, `dropSameEdits` et
  `syncDeckSettings` attendent, et l'appli relit ses listes. `SYNC_URL` : adresse du serveur, https://xingyinyi-sync.guillaume-plehar.workers.dev
  (vide : champ dans Réglages ; `test_sync.py` la remplace par le serveur local dans ses copies du site). Ordinateur : `beforeinstallprompt` → `#install-row` « Installer sur cet ordinateur » ; carte plus grande
  (`maxW` de `Prism` peut être une fonction). Revue : `codeKey` (seuls lettres
  et chiffres du code comptent ; un code tapé inconnu du serveur demande « Créer ce code », sauf celui de `syncMade`),
  `renameDoc` (les renommages `moved` appliqués à la base et aux deux côtés avant la fusion), `still()` (« Arrêter » ou un
  autre code pendant l'échange : rien n'est réécrit), `reloadState` (une autre fenêtre a enregistré : écouteur `storage`,
  `lastSaved`, et au début de `syncNow`), `listsSig`/`listsH` (empreinte du contenu des listes : `listsBehind` exige un
  contenu différent et plus récent ; `noteLists` avant `applyDoc`), `tel` fusionné en trois voies (ordre stable),
  `followShared(before)` (après `applyDoc` et `reloadState`, avant `afterDeckChange` : l'apprentissage ou le test à l'écran
  suit l'état ; fini ou abandonné ailleurs : retour à la file avec un toast ; `study.res` relié au nouveau `state.test`),
  `reloadState` garde, pour l'apprentissage ou le test à l'écran, le plus avancé des deux fenêtres (une fenêtre d'une
  version d'avant, état sans `learnLog`, ne touche ni à eux ni à l'historique) ; `showDone` ne remonte le défilement que
  dans Réviser, et `followShared` ne redessine un écran de pause que s'il a changé, manifeste `launch_handler` focus-existing. Serveur : versions = heure en ms
  (jamais réutilisées), `MAX_CODES` (5 par défaut, 403 au-delà), documents de 1 Mo au plus.
- **Publication** : `publishGitHub` (API Git Data, un seul commit : trees, commits, refs ; jeton à
  accès fin, permission Contents en lecture et écriture ; nouvelles entrées de decks.json sans
  `mode`) : listes du téléphone dans leur jumelle (lignes complètes pour les mots du téléphone, renvois pour les
  autres), `listEdits` (renvois ajoutés ou retirés ; un mot défini dans le fichier et retiré reçoit `hors_liste`), mots
  du téléphone sans liste dans le fichier dictionnaire (`mots.tsv`, créé au besoin), corrections (`applyEdit` ne compte
  que les lignes de définition) ; `fileRows`/`idsOfFile` lisent le fichier distant ; `pendingCount` compte tout cela (sans les
  mots que la jumelle a déjà ni les ids disparus). « Copier pour l'ordinateur » (`exportRows`) écrit comme la
  publication : un mot du téléphone en entier une fois, un renvoi ailleurs, rien de ce que la jumelle a déjà ; il note
  `sent` et `c`.
  Un mot du téléphone n'est écrit en entier qu'une fois par publication (`placed` : les autres fichiers renvoient à son
  futur id) ; un mot marqué `hors_liste` remis dans sa liste perd son x (`revive`). « Supprimer du dépôt » d'une liste
  qui définit des mots la change en fichier dictionnaire (ses renvois retirés), sinon efface son fichier.
  Puis `stalePages` (garde `xingyinyi.publie` : empreintes des fichiers publiés, `""` pour decks.json, et de ceux
  d'avant, du dépôt et du téléphone) refuse sans limite de temps toute version qui a un fichier d'avant (Pages en
  retard, copie du service worker hors ligne) ; une version changée depuis sur l'ordinateur passe après 15 minutes,
  et toute version lors d'une vérification à la main, en ligne, après 15 minutes.

## Conventions

- Textes de l'interface en français, tutoiement, majuscule en début de phrase seulement.
  Typographie : espace fine insécable (constante `NB`) avant `: ; ! ?`, apostrophe `’`,
  guillemets « », nombre et nom liés par une espace insécable (`plural`). Les listes de `decks/` écrivent
  souvent une espace ordinaire : sens, note et traduction de l'exemple passent par `frTypo` à l'affichage
  (`senseItems`, note de la face 义, `slipHTML`, `wordRowHTML`), jamais dans les données.
- Couleurs des tons (`--t1` rouge, `--t2` orange, `--t3` bleu, `--t4` violet, `--t5` gris ; Pleco et MDBG par
  `[data-tones]`, clairs ou sombres selon `[data-mode]`, plus foncés pour Sépia et Contraste élevé), thèmes par jetons CSS : `:root` (Cahier, cahier d'écolier),
  `prefers-color-scheme` sur `:root:not([data-theme])` (Tableau noir automatique), un bloc `:root[data-theme="…"]` par thème
  (`dark` tableau noir, `paper`, `sepia`, `contrast`, `night`), chacun aussi pour `[data-swatch="…"]`. Toute nouvelle couleur
  passe par un jeton défini dans chacun de ces blocs ; texte courant (`--ink`, `--pencil`, `--faint`, `--accent`, tons de chaque
  palette) d'au moins 4,5 : 1 sur `--page` et `--bg` (`--grid` et `--pen` : traits, cadres, marques). Seule exception : l'écran noir
  de l'écoute en continu (`.ec-black`), noir avec un texte gris dans tous les thèmes.
- Polices : `--zh` (WenKai, `--zh-kai` ; `--zh-hei` et `--zh-song` selon Affichage, polices de l'appareil) pour le chinois,
  `--ui` (Andika : a et g à une boucle, comme à l'école) ; le nom de l'appli reste en WenKai. Une taille de police passe par
  `calc(Npx * var(--tz,1))` (taille du texte), sauf dans l'en-tête et le menu.
  Un mot dont un caractère manque à la police prend la classe `.sysfont` (`covered()`).
- Phrases d'exemple : contenant le mot, avec les seuls caractères du niveau du mot ou en dessous (HSK 1-3 pour
  `decks/hsk1-3.tsv`, `outils/caracteres_hsk1-3.txt` ; `outils/hsk/controle.py` pour les autres) ; pinyin des manuels
  (tons neutres, 一 et 不 avec leur ton réel, 儿 collé).
- iPhone : pas de `alert`/`confirm`/`prompt` (confirmations dans la page), champs en 16 px au moins
  (sinon Safari zoome), zones de sécurité `env(safe-area-inset-*)`, cibles tactiles d'au moins 34 px,
  animations réduites respectées (`[data-motion="reduce"]` en CSS, `reducedMotion()` en JS : l'appareil ou Affichage).
- JavaScript sans dépendance ni bibliothèque externe, dans `index.html`. Pas de `console.log` laissé.
- Messages et sorties des outils Python en UTF-8 (ils forcent `reconfigure`) ; commandes affichées en
  syntaxe Windows (`py outils\…`).

## Vérifier un changement

1. `py tests\test_seance.py` (dont l'écran d'ordinateur, 1366 × 768), `py tests\test_seaux.py`, `py tests\test_listes.py`, `py tests\test_dico.py`, `py tests\test_affichage.py`, `py tests\test_dessin.py`, `py tests\test_tons.py`, `py tests\test_hsk.py` et, si la
   synchronisation change, `py tests\test_sync.py` et `node tests\test_serveur_sync.mjs` ; ajoute un test
   pour toute nouvelle fonction. Tout changement du planning (seaux, file, évaluation, migration)
   passe par `tests/test_seaux.py` (l'ordre des listes aussi : `run_order`).
2. Regarde le résultat : captures dans `tests/sortie/captures`, ou `py -m http.server 8000` avec les
   outils de développement du navigateur en mode iPhone (390 × 844), en clair et en sombre.
3. Si le format des cartes ou du planning change encore : incrémente `SCHED` et écris la migration
   dans `normalizeState` (les sauvegardes restaurées y passent aussi).
4. `py outils\version_appli.py`, mise à jour de `LISEZMOI.md` si l'usage change, puis commit et push.

## Idées en attente

Aucune pour l'instant.
