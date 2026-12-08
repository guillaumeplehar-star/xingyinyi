# 形音义 : flashcards HSK à trois faces

Chaque carte est un prisme à trois faces : 形 le caractère, 音 le pinyin, 义 le sens en français.
Une fois la carte tournée, une phrase d’exemple (例) apparaît dessous, écrite avec les seuls
caractères des niveaux 1 à 3, avec sa traduction à la demande ; son pinyin est sur la face 音,
où tu peux aussi l’écouter.

L’appli tourne sur l’iPhone, hors ligne, depuis l’écran d’accueil. Les listes de mots vivent dans
ce dossier, sur ton ordinateur : tu les modifies, tu publies avec git, et le téléphone se met à jour
tout seul. Ta progression, elle, reste sur l’appareil, ou passe d’un appareil à l’autre si tu les
synchronises (section 7). L’appli s’installe aussi sur l’ordinateur.

Ce que contient le dossier :

| Élément | Rôle |
|---|---|
| `index.html`, `sw.js`, `manifest.webmanifest`, icônes | l’appli |
| `decks/` | les listes de mots : c’est là que tu ajoutes et corriges des mots |
| `decks/decks.json` | la liste des listes : nom, fichier, active ou non ; leur ordre est celui du premier tour, tant que tu ne le changes pas dans Réglages › Listes |
| `outils/decks.py` | vérifier une liste, ajouter un mot, compléter le pinyin |
| `exos/hsk3.json`, `outils/exos.py` | les exercices au format du HSK 3 et les fiches sur l’ordre des mots (onglet HSK), et l’outil qui en ajoute |
| `exos/oral4.json`, `outils/oral.py`, `outils/scenes.py` | l’oral du HSK 4 (onglet HSK) et les conversations (onglet Pratique), l’outil qui en ajoute, les images |
| `exos/gram4.json`, `outils/gram.py` | les fiches de grammaire du HSK 4 (onglet HSK), l’outil qui en ajoute |
| `exos/mots4.json`, `outils/mots.py` | les mots qui se confondent et les classificateurs du HSK 4 (onglet HSK), l’outil qui en ajoute |
| `exos/exam4.json`, `outils/exam4.py` | l’écoute et la lecture du HSK 4 (onglet HSK), les sujets de l’examen sur papier, l’outil qui en ajoute |
| `exos/ecrit4.json`, `outils/ecrit.py`, `outils/scenes_ecrit.py` | l’atelier d’écriture du HSK 4 (onglet HSK), l’outil qui y ajoute des phrases et des textes, les images |
| `fonts/` | polices LXGW WenKai et Andika (licence libre, voir `fonts/OFL.txt`) |
| `CLAUDE.md`, `tests/`, `outils/version_appli.py` | pour faire évoluer l’appli avec Claude Code (section 9) |

Listes fournies : HSK 1 à 6 (2.0), les listes officielles HSK 2.0 de 2012, celles de l’examen de
novembre ; HSK 1 à 6 (3.0), le programme d’examen HSK 3.0 de 2026 ; Perso (vide, pour tes mots).
HSK 1 à 3 (2.0) sont actives au départ, les autres attendent dans Réglages (section 5). Les fiches
des listes HSK 4 à 6 et HSK 3.0 ont été rédigées puis relues une à une.

**Un mot n’existe qu’une fois** dans le dictionnaire (mêmes caractères, même pinyin, même sens) et
appartient à toutes les listes qui le contiennent : 爱 est dans HSK 1 (2.0) et dans HSK 1 (3.0),
avec une seule carte et une seule progression. Deux mots qui s’écrivent pareil mais se lisent
autrement (还 hái, 还 huán) ou n’ont pas le même sens (点 diǎn « heure », 点 diǎn « commander ») sont
deux mots. Les listes HSK sont figées ; tes listes à toi peuvent contenir des mots HSK et des mots
nouveaux.


## 1. Installation (une seule fois)

### 1.1 Préparer l’ordinateur

Il te faut un compte GitHub gratuit (https://github.com/signup), git et, pour se connecter
facilement, l’outil `gh` de GitHub.

**Sur Mac**, ouvre le Terminal (Applications › Utilitaires) :

```sh
git --version          # si git manque, macOS propose de l’installer : accepte
brew install gh        # si tu as Homebrew ; sinon télécharge gh sur https://cli.github.com
```

**Sur Windows**, installe Git for Windows (https://git-scm.com) et utilise le terminal « Git Bash »
pour toutes les commandes de ce guide. Puis : `winget install --id GitHub.cli`.

Si c’est la première fois que tu utilises git sur cet ordinateur, présente-toi :

```sh
git config --global user.name "Guillaume"
git config --global user.email "ton-adresse@exemple.fr"
```

### 1.2 Mettre le dossier sous git

Décompresse `xingyinyi-appli.zip` (double-clic) et range le dossier `xingyinyi` où tu veux le
garder, par exemple dans Documents. Puis :

```sh
cd ~/Documents/xingyinyi
git init -b main
git add .
git commit -m "形音义 : première version"
```

### 1.3 Créer le dépôt sur GitHub et l’envoyer

```sh
gh auth login
```

Réponds : GitHub.com, HTTPS, « Authenticate Git with your GitHub credentials » : Yes,
« Login with a web browser ». Un code s’affiche ; colle-le dans la page qui s’ouvre. Ensuite :

```sh
gh repo create xingyinyi --public --source=. --remote=origin --push
```

Le dépôt est créé et tes fichiers sont envoyés.

> Sans `gh` : crée un dépôt vide sur https://github.com/new (nom `xingyinyi`, Public, sans
> README), puis `git remote add origin https://github.com/TON-IDENTIFIANT/xingyinyi.git` et
> `git push -u origin main`. Quand git demande un mot de passe, il faut un jeton d’accès
> (Settings › Developer settings › Personal access tokens) : c’est pour ça que `gh` est plus simple.

### 1.4 Publier avec GitHub Pages

Sur github.com, dans le dépôt `xingyinyi` : **Settings › Pages**, rubrique « Build and deployment » :
Source « Deploy from a branch », branche `main`, dossier `/ (root)`, puis **Save**.

Ou, depuis le Terminal, dans le dossier :

```sh
gh api -X POST "repos/{owner}/{repo}/pages" -f "source[branch]=main" -f "source[path]=/"
```

Une à deux minutes plus tard, l’appli est en ligne à l’adresse
`https://TON-IDENTIFIANT.github.io/xingyinyi/` (elle s’affiche aussi dans Settings › Pages).

Le dépôt doit rester public : c’est la condition de GitHub Pages gratuit. Les listes de mots sont
donc visibles par qui connaît l’adresse ; ta progression, elle, n’est jamais envoyée sur GitHub.

### 1.5 Installer sur l’iPhone

1. Ouvre l’adresse dans **Safari**.
2. Bouton Partager (le carré avec une flèche) › **Sur l’écran d’accueil** › Ajouter.
3. Lance l’appli une première fois depuis l’icône, avec du réseau : elle télécharge les listes
   et les polices. Ensuite elle marche aussi hors ligne.

Ouvre-la toujours depuis l’icône : l’appli de l’écran d’accueil garde sa propre progression,
séparée de Safari.

Pour la voix : Réglages de l’iPhone › Accessibilité › Contenu énoncé › Voix › Chinois (mandarin),
et télécharge une voix de bonne qualité.


## 2. Sur l’iPhone, au quotidien

- **Réviser** : touche la carte ou fais-la glisser pour la tourner. La face 形 montre déjà la
  phrase d’exemple en caractères, la face 音 la montre en pinyin (Affichage › Exemples) ; sur 音, **Mot** et
  **Phrase** lisent à voix haute le mot ou la phrase ; sur 形, **Traits** trace les caractères trait par
  trait dans leurs cases (touche de nouveau pour revoir le tracé) et **Décomposer** ouvre en bas chaque
  caractère décomposé, une case par trait. Dès que la carte a tourné, la phrase en
  caractères se découvre sous la carte (例) ; « Traduction » affiche sa traduction. Pendant la révision, le pinyin de
  la phrase n’est que sur la face 音 ; la fiche du mot (onglet Mots) montre tout.
  **Dire** (sur 音, pour un mot de deux à quatre syllabes) : dis le mot, l’appli juge tes tons (voir « Tes tons » plus bas).
  Note-toi ensuite : × **Raté** ou √ **Réussi** (au clavier : 1 et 2). Sous chaque bouton, l’appli
  écrit où ira le mot, par exemple « seau 0, fin de file » sous × et « seau 2, 3 jours » sous √.
  Sous la carte, une étiquette indique « Nouveau mot » ou le seau du mot.
  Le haut de l’écran compte les mots **à voir** (pas encore passés au premier tour) et les mots
  **à revoir** (ratés, ou dont le délai est écoulé). Comment avance la file : section 5.
- **＋** (en haut à droite, depuis n’importe quel écran) : créer une nouvelle fiche tout de suite.
- **Mots** : le dictionnaire. L’onglet **Toutes** montre, une seule fois chacun, les mots des
  listes que tu as choisi d’afficher (Réglages › Listes › Afficher), puis les mots qui ne sont dans
  aucune liste ; un onglet par liste, et **Sans liste**. La recherche (caractères, pinyin sans
  accents ou français) parcourt tout le dictionnaire, listes masquées comprises. Filtres
  d’avancement : À voir, En cours, Acquis (les deux derniers seaux). La fiche d’un mot indique ses
  listes, son seau et sa prochaine révision ; **Listes…** l’ajoute à une de tes listes ou l’en retire.
  **Tes tons** (mots de deux à quatre syllabes, s’il y a un micro) : **Dire le mot**, puis dis-le seul, près du micro,
  avec au besoin une petite pause entre les syllabes (moins d’une demi-seconde) ; l’enregistrement s’arrête de lui-même
  après le mot. L’appli mesure la hauteur de ta voix et la pose sur les tons attendus : les tons en couleur, épais, ta
  voix en trait fin par-dessus. Pour chaque syllabe : √ juste, ≈ presque (un 3e ton qui remonte devant un autre ton, ou un
  ton plein à la place d’un ton neutre), ? pas sûr (réécoute-toi avec **Ma voix** et compare avec **Écouter**), × faux,
  avec le ton entendu et celui attendu.
  Les règles sont comptées : deux 3e tons de suite (nǐ hǎo se dit ní hǎo), trois ou quatre 3e tons de suite (zhǎnlǎnguǎn
  se dit zhánlánguǎn ; selon le mot, le premier peut aussi rester bas : zhǐ láohǔ ; jamais deux 3e tons bas de suite :
  qǐ yǒu cǐ lǐ se dit qí yǒu cí lǐ ou qí yóu cí lǐ), le 3e ton bas devant un autre ton, le 2e ton qui peut s’aplatir
  entre un 1er ou un 2e ton et un ton plein, en parlant vite (dōngnánfēng), le ton neutre plus court et plus léger,
  dont la hauteur dépend du ton d’avant ; un ton plein à la place
  du ton neutre est faux seulement s’il fait un autre mot du dictionnaire (东西 dōngxi « chose », dōngxī
  « est et ouest »). Tout se passe sur le téléphone : rien n’est envoyé, l’enregistrement est oublié à la
  fermeture de la fiche. Le jugement se trompe parfois (voix très grave ou très aiguë, bruit, mot dit trop
  vite) : en cas de doute, fie-toi à ton oreille.
  En bas, l’**ordre des traits** de chaque caractère : une case par trait, le nouveau en couleur, et
  **Animer** pour voir le caractère se tracer. Ces données (3 Mo environ) se téléchargent une fois,
  en arrière-plan, puis restent sur le téléphone, hors ligne compris.
  Si la recherche ne trouve rien, **Créer la fiche « … »** ouvre le formulaire déjà rempli avec ce
  que tu as tapé.
  **Chercher en dessinant** : le crayon à côté du champ de recherche ouvre une case où dessiner un
  caractère au doigt (ou à la souris). L’ordre des traits et leur sens ne comptent pas, leurs proportions
  peu : après chaque trait, l’appli propose les dix caractères dont la forme ressemble le plus au dessin, du
  plus probable au moins probable ; **Plus de choix** en ajoute dix à chaque fois (cinquante au plus).
  Touche le bon : il s’ajoute à la recherche (une recherche en pinyin ou en français laisse sa place
  aux caractères), et la case se vide pour le caractère suivant. **Annuler le trait** retire le dernier
  trait, **Effacer** tout le dessin. Les formes viennent des données de l’ordre des traits (environ
  3 000 caractères, ceux des listes HSK) : hors ligne, elles doivent déjà être sur le téléphone ; sinon,
  rouvre le crayon une fois le réseau revenu.
  **Chercher par clé** : le bouton **部** montre les clés (部首) des caractères, rangées par nombre de
  traits, avec leurs formes simplifiées (讠, 钅, 纟…) et leurs formes de côté en petit (亻 pour 人, 氵 pour
  水…), une ligne par nombre de traits. Touche la clé : ses caractères viennent, un par ligne, du moins
  au plus de traits (le nombre de traits du caractère entier est au bout de la ligne, compté comme dans
  « Décomposer »), avec leur pinyin et le sens du caractère seul, ou à défaut des mots qui le contiennent.
  Touche le bon : il s’ajoute à la recherche, comme un caractère dessiné. Seuls les caractères des mots du
  dictionnaire sont proposés. Les clés viennent de la base Unihan d’Unicode.
- **Progrès** : mots passés, en tout et par liste, ce qu’il reste à voir au premier tour et quand
  il sera fini à ton rythme, le rythme à tenir avant l’examen, le nombre de mots dans chaque seau
  et les révisions prévues sur la semaine. C’est aussi là que tu lances un **apprentissage**, une **évaluation**, un
  **test complet**, un test **nouveau sens** ou un **entraînement libre** (section 5).
- **HSK** : seulement ce qui prépare l’examen, rangé dans un sommaire : le **plan du jour** jusqu’à l’examen, le
  **carnet d’erreurs**, qui fait revoir les questions ratées ; pour le HSK 4 (3.0), l’écoute et la lecture, l’écriture, l’oral, la grammaire, les mots qui se confondent et les
  classificateurs, les 400 caractères à savoir écrire à la main, un examen blanc sur papier ; pour le HSK 3, les questions partie
  par partie, des fiches sur l’ordre des mots avec leurs phrases à remettre dans l’ordre, un examen blanc chronométré ; les
  **Bilan** section par section, les derniers résultats (section 5, « Les exercices HSK »).
- **Pratique** : le reste, pour le plaisir et pour la langue : des **lectures** graduées et d’autres textes à lire avec le
  dictionnaire, des **conversations** où tu réponds de vive voix, **Tes tons** (dix mots au micro ou à l’oreille), la **dictée**,
  l’**écoute en continu** (tes mots et leurs phrases dits à voix haute, pour réviser en marchant) ; ses derniers résultats.
- **Affichage** : le **thème** (Automatique, qui suit le mode clair ou sombre de l’appareil, Cahier, Papier blanc,
  Sépia, Contraste élevé, Tableau noir, Nuit ; un aperçu montre l’effet), la **taille du texte** (petit à très grand :
  listes, fiches, réglages et textes de la carte ; l’en-tête et le menu gardent la leur), la **liste des mots
  compacte**, les **animations** (comme l’appareil, normales ou réduites : la carte tourne d’un coup), la **police
  des caractères** (Kai, manuscrite, celle de l’appli ; Hei, d’écran ; Song, d’imprimerie : ces deux-là viennent des
  polices de l’appareil), la **grille des cases** (田字格, 米字格 avec les diagonales, ou sans guides), le **pinyin en
  chiffres** (ni3 hao3), les **couleurs des tons** (celles de l’appli, de Pleco, de MDBG, ou aucune) et la phrase
  d’exemple (sur les faces, traduction ouverte d’office). Le thème, la taille du texte, les animations et la liste
  compacte et la police restent propres à chaque appareil ; le reste suit la synchronisation (section 7.3). Une police
  absente de l’appareil ne peut pas être choisie (Song n’existe pas sur l’iPhone).
- **Réglages** : les listes rangées en HSK 2.0, HSK 3.0 et Mes listes ; pour chaque liste, **Réviser** (elle entre dans la file) et **Afficher** (ses mots
  apparaissent dans Mots › Toutes) et l’ordre du premier tour (↑ et ↓) ; seaux et délais, nombre de mots par apprentissage et par évaluation, date de l’examen,
  publication sur GitHub, voix, mise à jour de l’appli (Appli › Vérifier), synchronisation des appareils, prononciation
  vérifiée en ligne (oral du HSK 4) et rappel chaque jour, sauvegarde.

Le premier tour suit l’ordre des listes actives : d’abord celles créées sur le téléphone (dont
« Ajoutés ici »), puis Perso, HSK 3, HSK 2 et HSK 1, dans l’ordre de `decks/decks.json`. Dans
chaque liste, les mots arrivent dans l’ordre des lignes du fichier (pour les listes HSK : du plus
fréquent au plus rare). Un mot de deux listes actives ne passe qu’une fois, avec la première.

**Changer l’ordre des listes** : dans Réglages › Listes, « Ordre du premier tour » numérote les listes de la
file et dit combien de mots chacune a encore à voir ; ↑ et ↓ font monter ou descendre une liste. La file
suit tout de suite (la carte à l’écran reste), et Mots et Progrès rangent les listes de la même façon. L’ordre
suit la synchronisation ; « Revenir à l’ordre des fichiers » reprend celui de `decks.json` (le bouton reste
tant que l’ordre est un autre, même avec une seule liste dans la file). Une liste coupée garde sa place pour le
jour où tu la remets dans la file, et une nouvelle liste se range après sa voisine dans les fichiers (une liste
créée sur le téléphone, après les autres listes du téléphone).


## 3. Ajouter ou corriger des mots depuis l’ordinateur

### Le format des listes

Chaque fichier `decks/*.tsv` contient un mot par ligne, colonnes séparées par une **tabulation** :

| Colonne | Contenu | Obligatoire |
|---|---|---|
| hanzi | le mot en caractères ; il sert d’identifiant | oui |
| pinyin | `túshūguǎn` ou `tu2shu1guan3` ; deux lectures : `zhǐ / zhī` | oui |
| francais | les sens, séparés par `;` | oui |
| note | remarque affichée sous les sens | non |
| audio | ce que la voix lit si le mot seul se lit mal (`还书` pour 还 huán) | non |
| exemple | phrase en caractères contenant le mot | non |
| exemple_pinyin | pinyin de la phrase | non |
| exemple_fr | traduction de la phrase | non |

Une ligne **sans traduction** ne crée pas de mot : elle renvoie à un mot défini dans une autre
liste. Pour mettre 图书馆 du HSK 3 dans ta liste Perso, écris seulement `图书馆` ; si plusieurs mots
s’écrivent ainsi, ajoute le pinyin (`还	huán`) ; pour deux homographes de même pinyin, écris
l’identifiant du mot (`hsk30-2:点`). `verifier` signale un renvoi qui ne mène à rien, et un mot
défini deux fois.

Les lignes qui commencent par `#` sont des commentaires. Un éditeur de texte comme VS Code (ou
TextEdit, qui ouvre ces fichiers en texte brut) convient. Évite Excel : en enregistrant, il abîme
souvent les caractères chinois. Si ton éditeur remplace les tabulations par des espaces, l’appli
s’en sort quand même, `verifier` te le signale et `completer` remet des tabulations.

### Le plus simple : la commande `ajouter`

Une fois pour toutes, installe le calcul automatique du pinyin :

```sh
python3 -m pip install pypinyin
```

(Sous Windows : `py` au lieu de `python3`.) Puis, depuis le dossier `xingyinyi` :

```sh
python3 outils/decks.py ajouter 打印 "imprimer" --exemple "我要打印这张照片。" --traduction "Je dois imprimer cette photo."
```

Le mot est ajouté à la fin de `decks/perso.tsv`, avec le pinyin du mot et celui de la phrase
calculés (relis-les : les caractères à plusieurs lectures demandent un coup d’œil). Pour une autre
liste : `--liste hsk3`. Pour donner le pinyin toi-même : `--pinyin da3yin4`.

Si tu as écrit des lignes à la main sans pinyin :

```sh
python3 outils/decks.py completer decks/perso.tsv
```

### Vérifier, puis publier

```sh
python3 outils/decks.py verifier
git add decks
git commit -m "Nouveaux mots"
git push
```

`verifier` signale les colonnes manquantes, les doublons, le pinyin mal formé (une apostrophe
oubliée dans `xī'ān`, par exemple), les phrases qui ne contiennent pas le mot et les caractères
d’exemple hors HSK 1-3.

Sur l’iPhone, attends une à deux minutes (le temps que GitHub publie), puis ouvre l’appli : elle
récupère les listes toute seule et affiche ce qui a changé (« Perso : 3 mots ajoutés »). Pour
forcer la vérification : Réglages › **Chercher une mise à jour des listes**.

### Corriger un mot

Modifie sa ligne dans le fichier et publie. Changer le pinyin, le français ou l’exemple garde la
progression du mot. Changer la colonne hanzi crée un nouveau mot (l’ancien disparaît des
révisions). Supprimer une ligne retire le mot ; si tu le remets plus tard, il retrouve sa progression.

Tu peux aussi corriger un mot sur le téléphone (Mots › le mot › Modifier) : la correction reste sur
le téléphone et prend le pas sur la liste. Reporte-la dans le fichier pour la garder partout.


## 4. Listes et mots créés sur le téléphone

### Créer, remplir, supprimer une liste

- Mots › **＋ Nouvelle liste** : donne-lui un nom (« Cours du mardi »). Elle s’ouvre aussitôt.
- Dans une liste du téléphone : **Ajouter un mot ici**, **Partager la liste**, **Renommer**,
  **Supprimer la liste** (ses mots restent dans le dictionnaire, avec leur progression).
- Le formulaire **Ajouter** (ou le bouton **＋** en haut de l’écran) a aussi un champ « Liste »,
  avec « Aucune liste » et « Nouvelle liste… ». Si le mot tapé est déjà dans le dictionnaire, le
  formulaire le montre avec **Ajouter celui-ci à la liste** : un mot n’est jamais écrit deux fois.
- Un mot HSK entre dans une de tes listes par sa fiche (Mots › le mot › **Listes…**). Les listes
  HSK, elles, ne changent pas ; Perso et les listes du dépôt qui ne sont pas HSK peuvent aussi
  recevoir des mots depuis le téléphone (en attente de publication).

Les listes du téléphone passent en tête du premier tour (sauf si tu changes l’ordre dans Réglages ›
Listes). Tant qu’elles ne sont pas publiées,
elles n’existent que sur ce téléphone.

### Publier depuis le téléphone, sans l’ordinateur

L’appli peut écrire elle-même dans ton dépôt GitHub : chaque liste du téléphone devient un fichier
`decks/<nom>.tsv` déclaré dans `decks.json`, les mots de « Ajoutés ici » vont dans `perso.tsv`, les
mots ajoutés à Perso ou retirés y sont reportés, les mots sans liste vont dans `mots.tsv`, et les
corrections faites sur des mots HSK sont reportées dans leur fichier. Un mot HSK n’y est écrit
qu’en renvoi (ses caractères). La progression est gardée. Il lui faut un **jeton d’accès** limité
à ce dépôt :

1. Sur github.com : avatar › **Settings** › **Developer settings** › **Personal access tokens** ›
   **Fine-grained tokens** › **Generate new token**.
2. Nom : `xingyinyi téléphone` ; expiration : un an ; **Repository access** : « Only select
   repositories » › `xingyinyi`.
3. **Permissions** › Repository permissions › **Contents** : « Read and write ». Rien d’autre.
4. **Generate token**, puis copie le jeton (`github_pat_…`) ; il ne s’affiche qu’une fois.
5. Dans l’appli : Réglages › **Publier depuis le téléphone** : le dépôt est déjà rempli, colle le
   jeton, **Connecter**.

Ensuite, **Publier sur GitHub** (dans Réglages, ou sous la liste de mots) envoie tout en un seul
commit. Avec le jeton, chaque liste des Réglages a aussi un bouton **Supprimer** qui la retire
du dépôt.

Le jeton reste dans l’appli, sur ce téléphone ; « Déconnecter » l’efface. S’il fuit, il ne donne
accès qu’au contenu de ce dépôt, et tu peux le révoquer sur la même page de GitHub.

**Important** : après une publication depuis le téléphone, lance `git pull` sur l’ordinateur
avant de modifier les listes, sinon `git push` sera refusé.

### Sans jeton

Mots › **Copier pour l’ordinateur** donne, pour chaque liste du téléphone, les lignes à coller et
le fichier où les mettre : `decks/perso.tsv` pour « Ajoutés ici » ; pour une autre liste, un
fichier créé avec `py outils\decks.py nouvelle-liste <id> "<nom>"` (la commande exacte est
affichée). Lance ensuite `py outils\decks.py completer` sur le fichier, puis publie avec git. À la
mise à jour suivante, ces mots passent dans la liste du dépôt du même nom en gardant leur
progression. Un mot créé sur le téléphone et présent dans deux de tes listes n’est écrit en entier
qu’une fois (l’autre liste y renvoie), et les mots que la liste du dépôt a déjà ne sont pas
répétés. Un mot corrigé sur le téléphone après la copie garde ta correction quand sa ligne arrive.

Un mot peut figurer dans plusieurs listes (par exemple un mot du HSK 3 dans ta liste « Cours du
mardi ») : il garde une seule carte. Un mot créé sur le téléphone qui a les caractères et le
pinyin d’un mot HSK devient ce mot HSK, avec sa progression ; un mot de mêmes caractères mais d’une
autre lecture (行 háng à côté de 行 xíng) reste un mot à part.

Réglages › Listes › **Supprimer du dépôt** retire une de tes listes du dépôt GitHub. Si elle
définit des mots, ils restent dans le dictionnaire (sans liste), avec leur progression, et les
autres listes qui les contiennent les gardent.

### Partager une liste avec quelqu’un d’autre

Dans une de tes listes : **Partager la liste**. L’appli prépare un petit fichier texte (quelques
centaines d’octets pour une liste de cent mots HSK : seuls leurs caractères y sont écrits ; un mot
qui n’est pas dans les listes HSK y est écrit en entier) et ouvre le menu de partage de l’iPhone
(Messages, AirDrop, mail…). L’autre personne l’ouvre dans son appli avec Mots › **Importer des
mots** › le fichier : la liste arrive comme une nouvelle liste de son téléphone, les mots qu’elle a
déjà ne sont pas écrits deux fois. Un mot noté autrement est reconnu : yīqǐ pour yìqǐ, le pinyin
en chiffres (na3r pour nǎr), et péngyǒu pour péngyou quand le sens est le même (东西 dōngxī « est et
ouest » reste un autre mot que 东西 dōngxi « chose »). Parmi deux homographes (花 « dépenser »,
花 « fleur »), l’import prend celui dont le sens correspond, et le signale quand il ne peut pas
choisir. Le formulaire ＋ suit la même règle.


## 5. Les seaux et la file

### Les seaux

L’appli range chaque mot dans un **seau**. Au départ, il y en a 7, numérotés de 0 à 6, chacun
avec son délai de retour :

| Seau | Le mot revient |
|---|---|
| 0 | quand tous les mots qui le précèdent dans la file sont passés |
| 1 | 1 jour après |
| 2 | 3 jours après |
| 3 | 1 semaine après |
| 4 | 2 semaines après |
| 5 | 1 mois après |
| 6 | 2 mois après |

Tous les mots commencent au seau 0. √ (Réussi) fait monter le mot d’un seau : un mot du seau 2
réussi passe au seau 3 et revient une semaine plus tard. Au dernier seau, il y reste et revient
tous les 2 mois. × (Raté) renvoie le mot au seau 0, à la fin de la file, quel que soit son seau.

### La file

Les mots passent un par un, comme dans une file d’attente :

1. **Le premier tour** : d’abord tous les mots des listes actives qui ne sont pas encore passés,
   dans l’ordre des listes puis des lignes (section 2). Pas de quota par jour : tu avances à ton
   rythme, et le premier tour reprend où tu t’es arrêté.
2. **Ensuite** : les mots ratés et ceux des seaux 1 à 6 dont le délai est écoulé, dans l’ordre où
   ils sont arrivés dans la file (le plus ancien d’abord). Un mot à revoir y entre le jour de son
   échéance, un mot raté au moment du ×. Un mot raté se remet donc au bout de la file : il revient
   quand tous les mots devant lui sont passés, dans la même séance s’il le faut.

Un mot ajouté plus tard à une liste active passe lui aussi par le premier tour, avant les révisions.
Quand la file est vide, l’écran « File terminée » indique combien de mots reviendront demain.

**Pour te concentrer sur le HSK 3** : dans Réglages › Listes, coupe **Réviser** pour HSK 1 et HSK 2. Sinon le
premier tour passe aussi par leurs 301 mots avant que les révisions commencent. Tu pourras les
réactiver plus tard : leurs mots entreront alors dans le premier tour, devant les révisions,
jusqu’à ce qu’ils soient tous passés. Pour seulement passer le HSK 3 d’abord, garde les trois listes et
monte-la en tête (Réglages › Listes › Ordre du premier tour, ↑).

### Changer les délais et le nombre de seaux

Dans Réglages › Seaux :

- **−** et **+** raccourcissent ou allongent le délai de chaque seau, de 1 jour à 1 an.
- **Ajouter un seau** en crée un après le dernier, avec un délai environ deux fois plus long
  (10 seaux au plus, du seau 0 au seau 9).
- **Retirer le seau N** supprime le dernier seau (le 6 au départ) ; ses mots descendent dans le
  seau précédent. Il reste toujours au moins deux seaux.
- **Revenir aux 7 seaux d’origine** rétablit les délais du tableau ci-dessus.

Les dates de retour des mots déjà rangés sont aussitôt recalculées, à partir de leur dernière
révision.

### L’évaluation

Progrès › **Faire une évaluation** (le même bouton apparaît à la fin de la file) : un contrôle
de 20 mots (par défaut) tirés dans tous les seaux, à tour de rôle pour que chaque seau soit
représenté, puis mélangés. Seuls les mots déjà vus des listes actives y entrent. Un mot raté
retourne au seau 0, à la fin de la file, comme un raté ordinaire ; un mot réussi garde son
seau et sa date de retour.

À la fin, l’appli affiche ton score, le résultat seau par seau et les mots ratés. **Arrêter**
termine l’évaluation en cours et montre les résultats déjà obtenus ; **Reprendre la file** te
ramène aux révisions. Le nombre de mots se règle dans Réglages › Évaluation (de 5 à 100, de 5
en 5).

### L’apprentissage

Progrès › **Apprendre 20 mots** (le même bouton apparaît sur les écrans de fin) : l’appli tire
au hasard 20 mots du seau 0 des listes actives (mots jamais vus ou ratés ; le nombre se règle
dans Réglages › Apprentissage, de 5 à 50). Ils passent par **tours** : à chaque tour, chacun des
20 mots passe une fois, dans un ordre tiré au hasard. Si tu en as raté au moins un, un nouveau tour
recommence avec les 20 mots, dans un nouvel ordre. Les tours ne touchent pas à tes seaux.

Quand tu as réussi les 20 mots dans un même tour, un **dernier passage** pose chaque mot une fois :
un mot réussi passe au seau 1 (il revient demain), un mot raté reste au seau 0, à la fin de la
file.

L’apprentissage est enregistré après chaque réponse. **Pause** l’interrompt, pendant les tours comme
pendant le dernier passage : l’écran « Apprentissage en pause » dit où tu en es (le tour, les mots
déjà vus et réussis). Tu le reprends plus tard, même après avoir fermé l’appli, avec **Reprendre
l’apprentissage** (dans Progrès ou sur les écrans de fin), au même tour et au même mot. Lancer une
évaluation, un test ou un entraînement pendant un apprentissage le met aussi en pause. Un mot réussi
ailleurs entre-temps (dans la file, pendant un test…) a quitté le seau 0 : il ne fait plus partie de
l’apprentissage quand tu le reprends.

Un seul apprentissage à la fois : pour en commencer un autre, **Abandonner l’apprentissage** d’abord
(tes seaux ne changent pas, sauf pour les mots déjà réussis au dernier passage, qui restent au
seau 1). Si l’appli se ferme au milieu d’un apprentissage sans pause (l’iPhone la ferme parfois en
arrière-plan), elle le reprend d’elle-même à la réouverture. Avec la synchronisation (section 7.3),
l’apprentissage passe d’un appareil à l’autre : commencé sur l’iPhone, tu le reprends sur
l’ordinateur au même tour et au même mot.

Chaque apprentissage terminé s’inscrit dans Progrès › Apprentissage, sous les boutons : la date, le
nombre de mots et de tours, le nombre de mots réussis au dernier passage ; touche une ligne pour voir
ses mots réussis et ratés. Les cent derniers sont gardés.

### Les sens connus

Un mot est connu **par le caractère**, **par le pinyin** ou **par la traduction** selon la face
d’où sa carte est partie quand tu l’as réussi (形, 音 ou 义 : c’est le réglage « D’abord » au-dessus
de la carte, ou le hasard). Un × lui fait perdre tous ses sens. Les sens connus s’affichent
dans la liste Mots (形音义, allumés quand le sens est connu), dans la fiche du mot, sous la carte
pendant la révision et dans Progrès › Sens connus. Les mots déjà au seau 1 ou plus avant cette
version comptent comme connus par la face de départ réglée à ce moment-là.

**Tester un nouveau sens** (Progrès › Sens connus) prend jusqu’à 20 mots (le nombre de
l’évaluation) connus dans un ou deux sens, ceux des seaux les plus élevés d’abord (au hasard parmi ceux
d’un même seau), et les pose dans chacun des sens qui leur manquent :
la carte part alors de la face à tester (le sélecteur « D’abord » la montre, sans changer ton réglage). Un √ ajoute ce sens sans toucher aux seaux ; un ×
renvoie le mot au seau 0, lui fait perdre tous ses sens, même ceux gagnés pendant ce test, et
retire ses autres sens du test Le bilan compte alors comme ratés les sens qu’il venait de gagner.

### Le test complet

Progrès › **Faire un test complet** (le même bouton apparaît sur les écrans de fin) : tu coches
les listes à tester (au départ, les listes actives ; cocher ici ne change pas les listes de la
file), puis l’appli te pose **tous** leurs mots, dans le désordre, y compris ceux que tu n’as
pas encore vus. Un mot raté retourne au seau 0, à la fin de la file ; un mot pas encore vu et
réussi passe directement au seau 1 (tu le connais déjà, inutile de le voir au premier tour) ;
les autres mots réussis gardent leur seau et leur date de retour.

Le test est enregistré après chaque réponse. **Pause** l’interrompt et montre les résultats
déjà obtenus ; tu peux le reprendre plus tard, même après avoir fermé l’appli, avec
**Reprendre le test** (dans Progrès ou sur les écrans de fin), ici ou sur un autre appareil
synchronisé (section 7.3). **Abandonner le test** l’arrête
pour de bon : les réponses déjà données restent comptées. À la fin, l’appli affiche ton score,
le résultat seau par seau (« Nouveaux » pour les mots pas encore vus) et les mots ratés.

### L’entraînement libre

**S’entraîner librement** (dans Progrès ou à la fin de la file) mélange les mots déjà vus des
listes actives (tous leurs mots s’il y en a moins de 5) : tes réponses ne changent rien aux
seaux. Un mot raté revient à la fin de l’entraînement. **Arrêter** ramène à la file.

### Les exercices HSK

Les onglets **HSK** et **Pratique** s’ouvrent sur un sommaire : une ligne par item, avec son nom chinois, ce qu’il contient
et où tu en es (questions faites ou réussies, examen en pause, textes lus…). Touche une ligne pour ouvrir sa page ;
**‹ HSK** ou **‹ Pratique**, en haut, ramène au sommaire. Chaque onglet rouvre l’item où tu étais la dernière fois, même
après avoir fermé l’appli ; touche l’onglet une deuxième fois pour revenir à son sommaire. Un seul exercice à la fois : si
un exercice de Pratique est en cours (une dictée, une conversation) et que tu en commences un dans HSK, l’appli demande
d’abord ; le premier s’arrête là et ses réponses comptent dans les résultats.

**Aujourd’hui** (le premier item de l’onglet HSK) : le plan du jour, jusqu’à l’examen. Il donne la date de l’examen
et les jours qui restent (sans date à venir, il te la demande d’abord : une date à peu près suffit, tu la changeras ensuite ;
c’est la même que dans Réglages › Examen), puis ce qu’il y a à faire, une ligne par tâche ; touche une ligne pour la
commencer. **Mots** : pendant le premier tour, le nombre de nouveaux mots à voir chaque jour pour avoir vu tous ceux des
listes actives deux mois avant l’examen (une semaine avant s’il ne reste que quatre mois ou moins), et ceux que tu as déjà
vus aujourd’hui ; une fois le premier tour fini, les mots à revoir. Touchée, la ligne ouvre Réviser. **Carnet d’erreurs** :
les questions ratées qui reviennent aujourd’hui. Puis un, deux ou trois exercices (à choisir en bas de la page), pris parmi
l’écoute, la lecture, l’écriture, l’oral, la grammaire, les mots qui se confondent et les caractères à la main : d’abord ce
que tu n’as pas travaillé depuis le plus longtemps, ou jamais, et ce que tu rates le plus, les quatre sections de l’examen
avant le reste ; dans chacun, la partie jamais faite ou la plus faible. Le plan se fait d’après tes réponses d’avant
aujourd’hui : il reste le même toute la journée, sur chaque appareil. Une tâche faite (une réponse de ce genre aujourd’hui,
ailleurs que dans le carnet) est cochée √ ; tout fait, **Un exercice de plus** ajoute le suivant. De temps en temps, le plan
propose aussi un **examen blanc** d’écoute et de lecture : toutes les six semaines tant que l’examen est à plus de six mois,
toutes les trois semaines ensuite, tous les dix jours dans les deux derniers mois ; à quatre mois de l’examen, un sujet sur
papier, tant qu’il en reste un que tu n’as pas passé.

**Bilan** (l’avant-dernier item de l’onglet HSK) : une tuile par section de l’examen (écoute, lecture, écriture, oral) avec
la part de bonnes réponses des 30 derniers jours, l’écart avec les 30 jours d’avant et, en barres, semaine par semaine sur
huit semaines (la semaine en cours en couleur ; à la souris, une barre survolée donne son chiffre). L’écriture et l’oral
comptent tes propres jugements. Dessous : les cinq derniers examens blancs ; chaque type de question qui a trois réponses
au moins, du plus faible au plus fort, sur ses 30 dernières réponses (touche une ligne pour t’y entraîner) ; les fiches de
grammaire et de mots qui se confondent où tu te trompes le plus, d’après ta dernière réponse à chaque phrase (touche une
fiche pour la relire). Toutes les réponses comptent : exercices, examens blancs, séries du carnet d’erreurs.

**Carnet d’erreurs** (le deuxième item de l’onglet HSK) : chaque question ratée dans les exercices y entre, quel que soit
l’exercice : grammaire, mots qui se confondent, classificateurs, écoute et lecture du HSK 4 et du HSK 3, caractères à la
main, dictée, ordre des mots, caractère d’après son pinyin, examens blancs, examen sur papier. Une phrase de dictée revient
avec tous les caractères à savoir écrire pour le HSK 4, même ratée dans une série d’un niveau plus bas. Une mauvaise réponse, une question laissée sans réponse ou « Je ne sais pas »
comptent comme ratées ; ce que tu juges toi-même (l’oral, les phrases et textes de l’écriture) n’y entre pas. Une question
ratée revient le lendemain, puis au bout de 3, de 7 et de 14 jours : réussie à chaque fois, elle sort du carnet ; ratée
de nouveau, elle reprend au début. **Revoir (n)** lance une série des questions du jour, toutes parties mélangées (20
environ), chacune corrigée tout de suite ; l’écran de fin dit ce qu’est devenue chaque question. Une question du carnet à
revoir, réussie dans un autre exercice, avance aussi d’une étape (réussie avant le jour où elle revient, juste après
sa correction, elle ne prouve pas grand-chose : rien ne change). La liste, par partie, montre chaque question, ses erreurs,
ses réussites et le jour où elle revient. Le carnet ne touche pas aux seaux des mots, et passe d’un appareil à l’autre
avec la synchronisation. À la première ouverture, il reprend le dernier résultat de chaque question déjà faite. Progrès en
donne un aperçu ; **Revoir** ou **Voir le carnet** y ouvre le carnet.

**HSK 4 (3.0) : écrire à la main** : les 400 caractères que le programme d’examen (HSK 考试大纲,
novembre 2025, liste 书写字) demande de savoir écrire à la main : 100 pour les niveaux 1 et 2, 150 pour
le niveau 3, 150 pour le niveau 4, ou **Tous mélangés**. Une série de dix : chaque caractère est caché
dans une phrase des listes HSK 3.0 de son niveau ou d’avant, avec son pinyin au-dessus, le pinyin du mot
et son sens. Tu l’écris de mémoire dans la case, puis **Vérifier** : l’appli ne propose rien à choisir,
elle compare ton dessin au caractère demandé, trait par trait, sans tenir compte de l’ordre des traits.
La correction montre ton dessin à côté du modèle (en rouge : les traits qui semblent manquer sur le modèle,
ceux de trop sur ton dessin), le caractère auquel il ressemble plus si ce n’est pas le bon, et l’ordre des
traits. L’appli peut se tromper : **Compter juste** ou **Compter faux** la corrige. **Le réécrire** rouvre
une case, avec le modèle en pâle à repasser ou caché, sans compter. **Je ne sais pas** montre le modèle à
écrire. Dans la série suivante reviennent d’abord les ratés (cinq au plus), parmi des caractères jamais
écrits ; chaque niveau compte les caractères réussis la dernière fois.

**Feuilles à imprimer** : des lignes de 田字格 pour t’entraîner au stylo, dix caractères par page A4 :
le pinyin, un mot, l’ordre des traits, le modèle, trois cases à repasser et sept vides. Choisis les
ratés ou un niveau (ceux que tu n’as pas encore réussis d’abord), puis combien. Le plus simple est
d’imprimer depuis l’ordinateur (ou « Enregistrer au format PDF »).

**Dictée** (onglet Pratique) : la voix de l’appareil dit une phrase, tu l’écris : l’écoute et l’écriture à la
fois. Les phrases sont les exemples des mots des listes HSK 3.0 (niveaux 1 à 4), de 5 à 14 caractères, chacune
rangée au niveau de son mot : choisis un niveau ou **Tous les niveaux**. Une série de dix, les phrases jamais
faites d’abord, puis celles ratées la dernière fois ; chaque niveau compte les phrases réussies. La phrase est
dite quand la page s’ouvre ; **Réécouter** la redit, trois fois au plus, et **Plus lent** la fait dire plus
lentement (le choix reste). Deux façons d’écrire, à choisir sur la page de la dictée (chaque appareil garde la sienne) :

- **À la main** : la phrase en cases. Les caractères à savoir écrire jusqu’au niveau choisi (ceux de « écrire à
  la main », niveaux 1 et 2 au moins) sont des cases vides, les autres et la ponctuation sont donnés. Touche une
  case (ou **Case suivante**) et écris son caractère dans le grand carré ; ton dessin s’affiche dans sa case.
  **Vérifier** juge chaque caractère comme « écrire à la main » ; la correction montre chaque caractère raté à
  côté de son modèle, et **Compter juste** corrige l’appli quand elle se trompe.
- **En pinyin** : toute la phrase avec les tons, en chiffres (`wo3 hen3 hao3`, `lv4` pour lǜ, rien ou 5 pour le
  ton neutre, `na3r` pour 哪儿, syllabes collées ou non) ou avec les accents ; ce que tu tapes s’affiche en pinyin
  dessous. **Entrée** ou **Vérifier** compare syllabe par syllabe avec le pinyin de la phrase, écrit comme dans les
  manuels : 一 et 不 avec leur ton réel (yí ge, bú shì), ton neutre sans accent, 儿 collé. Chaque faute est nommée
  (ton faux, autre syllabe, syllabe oubliée ou en trop), avec la règle quand elle sert (一, 不, ton neutre, deux
  3e tons de suite).

La correction donne la phrase en caractères, son pinyin et sa traduction, les fautes soulignées (en vagues : le
ton seulement). Sans voix chinoise sur l’appareil, pas de dictée : l’appli le dit et propose les caractères à la
main ou les phrases d’après une image.

**HSK 4 (3.0) : grammaire** : tous les points de grammaire du programme (p. 392 à 394) en 43 fiches, rangées par
famille : relier deux idées, construire la phrase, après le verbe, adverbes, prépositions et mots de l’écrit, nombres
et mesures, tournures de l’oral. Chaque fiche donne le schéma, la règle, des exemples à écouter et des fautes à
éviter, puis **S’entraîner** : quatre phrases où **choisir le mot** (la traduction guide), puis quatre phrases à
construire, au choix :

- **Remettre dans l’ordre** : l’appli corrige ;
- **Traduire** : tu dis la phrase, ou tu l’écris sur papier, tu la compares et tu juges (**Les mots** donne un coup
  de pouce).

**Toutes les règles mélangées** tire dix questions dans toutes les fiches, celles que tu n’as pas encore faites
d’abord, puis les ratées. La correction donne la phrase à écouter et **La règle**. Les phrases sont originales, avec
les caractères des niveaux 1 à 4 ; pour en ajouter : un lot au format décrit en tête de `outils/gram.py`, puis
`py outils\gram.py ajouter mon-lot.txt`.

**HSK 4 (3.0) : mots qui se confondent, classificateurs** : 53 groupes de caractères ou de mots qu’on mélange
facilement, en trois familles :

- **Caractères qui se ressemblent** : 已 et 己, 买 et 卖, 大, 太, 天 et 夫, 人, 入 et 八, 本, 末 et 未, 休 et 体… ;
- **Même son, ou presque** : 在 et 再, 做, 作, 坐 et 座, 那 et 哪, 带 et 戴, 道 et 到… ;
- **Sens proches** : 以后, 后来 et 然后, 又, 再 et 还, 刚 et 刚才, 一点儿 et 有点儿, 认识 et 知道, 会, 能 et
  可以, 的, 地 et 得, 二 et 两, 不 et 没…

et 31 classificateurs : pour compter les choses (一本书, 一辆车, 一件衣服, 一条裤子, 一张纸…) et les fois (次, 遍,
趟, 顿, 场). Chaque groupe a sa fiche : la différence, des exemples à écouter, une faute à éviter, puis
**S’entraîner** : ses phrases à compléter, en choisissant parmi deux à quatre mots (la traduction guide). La
correction dit **pourquoi** et donne **La fiche**. **Tous les mots mélangés** et **Tous les classificateurs
mélangés** tirent dix questions : celles ratées la dernière fois d’abord (cinq au plus), puis celles que tu n’as
jamais faites. Les phrases sont originales, avec les caractères des niveaux 1 à 4 ; pour en ajouter : un lot au
format décrit en tête de `outils/mots.py`, puis `py outils\mots.py ajouter mon-lot.txt`.

**HSK 4 (3.0) : écoute et lecture** : les questions 1 à 64 de l’examen, au format du sujet d’exemple officiel, partie par
partie (dix questions environ, celles que tu n’as pas encore faites d’abord, puis les ratées) :

| Partie | Ce que tu fais | Questions dans l’appli |
|---|---|---|
| 听力 1 (1 à 14) | un dialogue de deux, puis de quatre répliques, et une question | 140 |
| 听力 2 (15 à 32) | une personne parle : une question, puis deux ou trois sur le même texte | 172 |
| 阅读 1 (33 à 42) | cinq mots à placer dans cinq phrases, puis dans cinq dialogues | 120 |
| 阅读 2 (43 à 57) | un petit texte et une question, puis un texte plus long et deux ou trois questions | 143 |
| 阅读 3 (58 à 64) | un texte, trois ou quatre phrases à remettre à leur place | 70 |

À l’écoute, seules les réponses sont écrites, comme à l’examen. Une page de plusieurs questions se corrige d’un coup
(**Vérifier**) ; la correction donne le texte, la question et les réponses avec leur pinyin et leur traduction.
Sur l’ordinateur : A, B, C, D au clavier.

**Commencer un examen blanc** enchaîne les 64 questions, numérotées comme à l’examen : l’écoute au rythme de la voix
(chaque enregistrement une seule fois, 10 secondes par question), puis la lecture, 30 minutes, où tu vas d’une question
à l’autre. Quand un texte a plusieurs questions, **Question suivante** pose la suivante du même texte, et au clavier une
lettre répond à la question posée. Il se met en pause comme celui du HSK 3 ; chaque partie est notée sur 100. Le nombre de questions et les
30 minutes de lecture sont officiels ; l’écoute unique et les 10 secondes sont déduites des 20 minutes annoncées pour
32 questions. L’écriture blanche et l’oral blanc se font à part ; l’examen sur papier (plus bas) enchaîne tout.

Les textes et les questions sont originaux, avec les caractères des niveaux 1 à 4. Une partie est gardée pour l’examen sur papier
(sujets 3 à 6) : elle ne sort ici qu’une fois ces sujets passés. Pour en ajouter : un lot au format décrit en tête de
`outils/exam4.py`, puis `py outils\exam4.py ajouter mon-lot.txt`.

**Lectures** (onglet Pratique) : des textes à lire à ton rythme, avec le dictionnaire. D’abord les **lectures graduées**, écrites pour
toi : **Niveau 3** (pour lire vite et sans peiner), douze textes de 200 à 350 caractères environ, et **Niveau 4** (pour
apprendre), vingt-deux textes, dont dix plus longs, de 410 à 480 caractères environ. Une histoire suivie, *Xiao Lin à Pékin*
(une jeune diplômée qui arrive à Pékin : épisodes 1 à 6 au niveau 3, 7 à 18 au niveau 4), la vie de tous les jours, des
lettres et des messages, la Chine (la Grande Muraille, la fête de la Mi-Automne, le train à grande vitesse, le thé, le
téléphone dans la vie de tous les jours…). Au moins 95 % des mots de chaque texte viennent des listes HSK 3.0
de son niveau ou d’en dessous ; les autres sont soulignés de pointillés. Chaque mot y est découpé et expliqué à l’avance,
dans le sens qu’il a dans la phrase : touche-le, la bulle donne d’abord **Ici :** ce sens-là, avec le pinyin du texte
(« Nom propre », ou « Au-dessus du niveau 3 : mot du niveau 4 » quand il le faut), puis ce que dit le dictionnaire de
l’appli. **La phrase en français** y montre la traduction de la seule phrase où tu es ; l’interrupteur **Traduction**
met la sienne sous chaque phrase. **Ajouter à une liste**, pour un mot absent du dictionnaire, remplit tout le
formulaire : pinyin, sens, la phrase, son pinyin et sa traduction. Trois questions de compréhension après chaque texte,
quatre après les plus longs.

Pour écrire d’autres textes : un fichier dans `outils/lectures/` (format décrit en tête de `outils/lecture.py` ; les
sens qui valent partout dans `outils/lectures/sens.txt`), puis `py outils\lecture.py verifier` et
`py outils\lecture.py construire`, qui refait `exos/lecture.json` (`montrer <id>` pour relire un texte mot à mot).

Ensuite, **les textes des exercices**, rangés par genre (petits textes et
textes plus longs de la lecture, textes entiers de sa partie 3, textes de l’écoute, petits textes du HSK 3). Chaque
liste marque les textes déjà lus (**Lu**, avec le jour ; partagé par la synchronisation) ; **Lire un texte pas encore
lu** ouvre le premier. Les textes des sujets gardés pour l’examen sur papier n’y sont qu’une fois ces sujets passés.

Le texte s’affiche en grand, coupé en mots : à chaque caractère, le mot le plus long du dictionnaire de l’appli (toutes
les listes, tes mots compris), sinon le caractère seul. **Touche un mot** : une bulle donne ses caractères, son pinyin
et ses sens (parmi des homographes, celui que lit le pinyin du texte ; **Aussi** montre les autres), **Écouter**,
**Ajouter à une liste** (les mêmes interrupteurs que dans la fiche du mot) et **La fiche**. Un mot absent du
dictionnaire montre le pinyin du texte et les mots qui le contiennent ; **Ajouter à une liste** ouvre alors le
formulaire déjà rempli (caractères, pinyin, la phrase du texte et son pinyin) : il ne reste que le français. Quand le
découpage s’est trompé, **Mot plus long** y ajoute le caractère d’avant ou d’après. Touche le mot de nouveau, ailleurs,
ou Échap pour fermer la bulle.

Au-dessus du texte : **Pinyin** (au-dessus de chaque mot), **Traduction** (sous le texte) et **Écouter** (phrase par
phrase, la phrase lue surlignée ; **Arrêter**). Sous le texte, les questions de l’exercice, corrigées tout de suite
avec leur pinyin et leur traduction (elles ne comptent pas dans les résultats), puis **Texte suivant**. Au clavier :
Tab jusqu’au texte, les flèches de mot en mot, Entrée ouvre la bulle.

**Lire à voix haute** (au-dessus du texte, s’il y a un micro) : tu lis le texte toi-même, phrase par phrase. La phrase
à lire est soulignée et le micro s’ouvre ; lis-la, puis touche **Phrase suivante** : elle est gardée et la suivante
s’enregistre aussitôt (**J’ai fini** après la dernière). Le panneau reste en bas de l’écran pendant la lecture.
**Pause** arrête l’enregistrement en cours (rien n’est gardé de cette phrase) ; **Continuer** la reprend. Le micro
s’arrête aussi si rien n’est dit pendant 9 secondes, si tu touches **Écouter**, ouvres une fiche, changes d’onglet ou
quittes l’appli. Sous chaque phrase lue : **Ma voix** (ton enregistrement), **Le modèle** (la voix de l’appareil) et
**Relire** (cette phrase seule ; la lecture reprend ensuite là où elle était). Avec **Vérifier ma prononciation en ligne**
(plus bas), chaque phrase part aussi chez Whisper : sous elle, « √ Tout compris », ou la phrase marquée comme pour l’oral
(caractères oubliés, autres mots) avec ce que Whisper a écrit et le compte ; à la fin, ce qu’il a compris de tout le
texte et les phrases à relire (touche-en une : tu arrives sur son **Relire**). Les enregistrements restent en mémoire,
jamais enregistrés : ils sont oubliés quand tu quittes le texte.

**HSK 4 (3.0) : écriture** : les deux parties de l’examen. Choisis **Sur papier** (comme à l’examen : l’appli
donne le sujet et le temps, l’écran reste allumé) ou **Dans l’appli** (tu tapes, ou tu écris au doigt avec le clavier
manuscrit de l’iPhone).

| Partie | Ce que tu fais |
|---|---|
| 写作 第一部分 | une image et un mot : une phrase (40 images, cinq par série) |
| 写作 第二部分 | un sujet : un texte d’au moins 80 caractères (24 sujets, au hasard ou **Choisir le sujet du texte**) |

Pendant que tu écris : **Le mot** (pinyin et sens), **Des idées** (un plan, des mots, des tournures), **Pinyin et
traduction** du sujet, **La méthode** (mise en page, commencer, raconter, expliquer, finir, fautes fréquentes).
**J’ai fini** montre le modèle (**Dans les cases** : comme sur la feuille), l’emploi du mot, et des points à cocher ;
tu juges : **Réussi** ou **À refaire**. Les ratés reviennent une fois que tout est fait. Après un texte,
**Ses caractères à la main** fait écrire de mémoire ceux du modèle.

Un texte tapé (ou **recopié** après coup) est vérifié : le mot demandé, la longueur, les mots de liaison, la
ponctuation et des fautes fréquentes. L’appli ne voit que cela : une phrase sans remarque peut être fausse.
**Faire corriger** passe ta **photo** ou ton texte à Claude par le menu de partage (ou copie la demande, à coller) :
rien ne part sans toi, et la photo ne reste pas dans l’appli.

**Écriture blanche** : cinq images et un texte, questions 65 à 70, 25 minutes, sans aide ; le temps continue si le
téléphone s’éteint. **Rendre la copie** montre les modèles, question par question. **Feuille à imprimer** : cinq
réponses lignées et une grille de 20 cases par ligne (depuis l’ordinateur de préférence). Le nombre de questions et
les 25 minutes sont officiels ; les temps conseillés (2 minutes par phrase, 15 pour le texte) sont les miens, et la
vraie feuille-réponse peut être différente.

Les images, phrases et textes sont originaux, avec les caractères des niveaux 1 à 4. Pour en ajouter : un lot au
format décrit en tête de `outils/ecrit.py`, puis `py outils\ecrit.py ajouter mon-lot.txt`.

**HSK 4 (3.0) : oral** : les trois parties de l’examen, où tu parles vraiment. L’appli t’enregistre, puis
tu te réécoutes (**Ma voix**) à côté d’un modèle (**Le modèle**) et tu juges toi-même : **Réussi** ou **À
refaire**. Ta voix reste sur l’appareil, le temps de l’exercice (sauf avec la vérification en ligne,
plus bas) ; sans micro, parle à voix haute, le temps passe quand même.

| Partie | Ce que tu fais |
|---|---|
| 听后复述, redire un texte | tu entends un petit texte, tu le redis avec tes mots (40 secondes) |
| 看图说话, décrire une image | 3 minutes pour préparer, 2 minutes pour parler |
| 回答问题, répondre à une question | 3 min 30 pour préparer, 2 minutes pour parler |

**Des idées** donne un plan (et des mots pour l’image), **Pinyin et traduction** aide à comprendre la
question. **Oral blanc** enchaîne deux textes, une image et deux questions aux temps de l’examen
(environ 20 minutes), sans aide ; tu juges tout à la fin. Les temps de préparation et de parole viennent
d’un site de préparation : seuls le nombre de questions et les 20 minutes sont officiels.

**Conversations** (onglet Pratique) : 16 situations (hôtel, restaurant, taxi, médecin, logement, entretien…) où l’appli
joue l’autre personne et te dit en français ce que tu dois répondre, souvent avec un choix qui change la
suite. Le texte de l’autre est caché (**Voir le texte**). **Pas à pas** : après chaque réponse, tu
compares avec des réponses possibles. **D’une traite** : comme une vraie conversation, le micro s’ouvre
quand l’autre a fini et se ferme quand tu te tais ; si tu ne dis rien, l’autre te demande de répéter ; tu
réécoutes tout à la fin. **Arrêter** montre ce que tu as déjà dit.

**Vérifier ma prononciation en ligne** (Réglages › Synchroniser les appareils, coupé au départ ; il
demande un code commun et du réseau). Après chaque enregistrement de l’oral (texte redit, image,
question, réplique d’une conversation) et chaque phrase lue à voix haute (Pratique › Lectures), l’appli l’envoie au serveur de synchronisation, sur le compte
Cloudflare de Guillaume, où **Whisper** (la reconnaissance vocale d’OpenAI, que Cloudflare fait tourner)
l’écrit en caractères ; l’enregistrement n’y est pas gardé. Sous le modèle s’affiche alors **Ce que
Whisper a compris**, puis le texte attendu (pour une réplique : la réponse modèle la plus proche),
comparé caractère par caractère :

| Marque | Sens |
|---|---|
| fond rose, pointillés | caractère **oublié** : Whisper ne l’a pas entendu |
| souligné, un caractère au-dessus | **autre mot** : au-dessus, ce que Whisper a écrit à sa place |
| souligné en vague, un caractère au-dessus | **même syllabe, autre ton** (买 mǎi entendu 卖 mài) : vérifie ce ton |
| un caractère au-dessus, sans trait | **même son, autre caractère** (她 pour 他) : compté juste |
| barré, dans ce que Whisper a compris | **en trop** |

et le compte : « 62 caractères entendus sur 65 ». Redire un texte avec tes mots ou répondre autrement que
le modèle n’est pas une faute : regarde alors surtout la première ligne. Pour une image ou une question,
seule la première ligne s’affiche.

Whisper dit si tu es **compris**, pas si tes **tons** sont justes : il écrit le mot le plus probable et
corrige souvent un ton faux sans le dire. Pour les tons, **Dire** sur la face 音 d’une carte (Tes tons,
plus haut), qui juge sur l’appareil, sans rien envoyer. Le jugement **Réussi** ou **À refaire** reste le
tien. Hors ligne, sans code, ou si le serveur ne répond pas (le message le dit), rien d’autre ne change.

Ce qui part du téléphone : l’enregistrement seul (sans les silences du début et de la fin, en WAV 16 kHz,
deux minutes au plus) et l’empreinte du code commun, rien d’autre (ni le texte attendu, ni ta
progression). Le serveur ne garde que le nombre de vérifications du jour. Il en accepte 300 par jour et
par code, et 150 minutes d’écoute par jour en tout (l’offre gratuite de Cloudflare en couvre environ
200) ; au-delà, le message le dit, jusqu’au lendemain (1 h du matin, heure de Paris).

Les textes, questions, images et conversations sont originaux, avec les caractères des niveaux 1 à 4.
Pour en ajouter : un lot au format décrit en tête de `outils/oral.py`, puis
`py outils\oral.py ajouter mon-lot.txt`.

**Tes tons** (onglet Pratique) : dix mots de tes listes actives, de deux à quatre syllabes.
**Dire dix mots** : chaque mot s’affiche avec ses tons attendus ; tu le dis au micro et l’appli le juge comme
dans la fiche du mot. Seul ton premier essai compte (un « pas sûr » ne compte pas : recommence) ; **Mot suivant**
passe au mot d’après. **Dix mots à l’oreille** : la voix de l’appareil dit le mot sans le montrer ; tu choisis le ton
de chaque syllabe, écrite avec chacun des tons, puis **Vérifier** montre le mot. Deux 3e tons de suite : un 2e ton pour
le premier compte juste, c’est ce que tu entends. À la fin, ton score et les paires de tons de la série
(« 3e + 4e : 50 % ») ; sous les boutons, tes paires de tons les moins sûres, au micro et à l’oreille. Elles
reviennent plus souvent dans les séries suivantes. Les résultats sont partagés entre tes appareils synchronisés.

**Écoute en continu** (onglet Pratique) : pour réviser en marchant, l’appareil dans la poche, avec des écouteurs.
La voix dit chaque mot en chinois, laisse un temps pour retrouver son sens, le dit en français (avec une voix
française de l’appareil), puis la phrase d’exemple et sa traduction. Rien n’est noté : tes seaux ne bougent pas.
Trois choix, gardés d’une fois sur l’autre :

- **Quels mots** : **À revoir** (les mots ratés et ceux dont le jour est venu, dans l’ordre de la file), **Nouveaux**
  (les 20 prochains mots de ton premier tour : tu les entends avant de les apprendre), **Déjà vus** (tous les mots
  déjà vus de tes listes actives, au hasard). Le nombre de mots s’affiche à côté de chaque choix.
- **D’abord** : **Le chinois** (le mot, un temps, son sens) ou **Le français** (le sens, un temps pour dire le mot
  en chinois, puis le mot ; de même pour la phrase).
- **La phrase d’exemple** : **Avec sa traduction** ou **Sans**.

L’écran montre le mot au fur et à mesure qu’il est dit (tout le mot quand tu fais pause). **Pause** /
**Reprendre**, **‹ Précédent** (pendant un mot : le même mot depuis le début), **Suivant ›**, **Arrêter** ; à
l’ordinateur, Espace et les flèches gauche et droite. Changer de mots pendant l’écoute la reprend au début avec
les nouveaux. Quitter la page, l’onglet, ou commencer un exercice la met en pause. Le français est dit sans les
caractères chinois des définitions (« particule (我的书 = mon livre) » devient « particule ») et sans
abréviations (« qqch » devient « quelque chose »).

L’écran reste allumé tant que la voix parle. **Écran noir** l’assombrit entièrement et ignore les touches de la
poche ; appuie longuement (un peu moins d’une seconde) pour revenir. **Écran verrouillé, ce n’est pas sûr** : ça n’a
pas pu être essayé sur un iPhone, et Safari arrête souvent la voix d’une page quand l’écran se verrouille ou quand
l’appli passe en arrière-plan. Si c’est le cas chez toi, utilise **Écran noir** plutôt que le bouton de
verrouillage ; si la voix s’est arrêtée, elle reprend la phrase en cours quand tu reviens dans l’appli. Sans voix
française sur l’appareil, la page le dit et le français passe par la voix par défaut : ajoute-en une dans les
Réglages de l’iPhone › Accessibilité › Contenu énoncé › Voix › Français (Thomas ou Amélie, par exemple).

**HSK 4 (3.0) : examen sur papier** : l’examen complet, comme le jour même. Tu écris sur du papier, l’appli fait passer
l’épreuve :

| Épreuve | Temps | Ce que fait l’appli |
|---|---|---|
| Écoute (1 à 32) | 20 minutes environ | elle annonce chaque question, dit l’enregistrement une fois, laisse 10 secondes |
| Report | 5 minutes | tu recopies tes réponses de l’écoute sur la feuille-réponse |
| Lecture (33 à 64) | 30 minutes | elle prévient 5 minutes avant la fin |
| Écriture (65 à 70) | 25 minutes | de même |
| Oral | 20 minutes | l’oral blanc, avec les questions du sujet ; quand tu veux |

Touche un sujet, puis :

1. **Imprimer le cahier** (six pages environ) et **Imprimer la feuille-réponse** (deux pages : les lettres à cocher, les lignes
   et la grille de l’écriture), depuis l’ordinateur. Sans imprimante pour le cahier : **À l’écran**. Le **code** du cahier doit
   être celui que montre l’appli (il change si une question du sujet a été corrigée depuis).
2. **Commencer l’écoute**. L’écran reste allumé ; s’il s’éteint, l’écoute attend, le temps des autres épreuves continue.
   **Pause**, ou un autre onglet, arrête tout.
3. L’écrit terminé : **L’oral** (maintenant ou plus tard), **Mes réponses** (tu recopies les lettres de ta feuille ; au
   clavier, une lettre par question), **Ma copie** (à côté des modèles, avec une photo à faire corriger si tu veux).
4. **Voir le résultat** : l’écrit sur 300 (180 pour réussir), l’oral sur 100 (60 pour réussir), et les corrections.

Les temps, le nombre de questions et les notes pour réussir sont officiels ; le barème ne l’est pas : l’écoute et la lecture sont
ramenées sur 100, l’écriture compte 10 points par phrase réussie et 50 pour le texte, l’oral 20 par question. Tu peux
remplacer ces deux notes par celle que Claude ou un professeur t’a donnée.

Il y a six sujets, sans question commune. Les sujets 1 et 2 reprennent des questions qui sortent aussi dans les exercices
(la page de l’examen sur papier dit combien tu en as déjà vu) ; les sujets 3 à 6 sont **gardés** : leurs questions ne sortent nulle part avant.

La fin du sommaire de l’onglet **HSK** reprend l’examen du HSK 3 (format 2.0) sans ses questions à images (écoute,
partie 1). Ses huit parties :

| Partie | Ce que tu fais |
|---|---|
| 听力 2, vrai ou faux | tu entends une phrase ; une autre, écrite après ★, est-elle juste ? |
| 听力 3, dialogue court | deux répliques puis une question, entendues ; tu choisis la réponse A, B ou C |
| 听力 4, dialogue long | de même, avec quatre ou cinq répliques |
| 阅读 1, phrases qui vont ensemble | cinq phrases et leurs cinq réponses mélangées : une lettre par phrase |
| 阅读 2, mot à placer | six mots, cinq phrases ou petits dialogues à trou : un mot par trou, un mot reste |
| 阅读 3, petit texte | un texte court, une question après ★, trois réponses |
| 书写 1, ordre des mots | tu touches les blocs dans l’ordre de la phrase (touche un bloc placé pour le retirer) |
| 书写 2, caractère d’après son pinyin | un caractère des mots HSK 1 à 3, caché sous son pinyin dans la phrase d’exemple d’un mot qui le contient |

**Par partie** : dix questions, celles que tu n’as jamais faites d’abord, puis celles ratées la
dernière fois. Chacune est corrigée tout de suite : la bonne réponse, et tout le texte entendu ou
lu, avec son pinyin et sa traduction. À l’écoute, l’enregistrement passe une fois ; **Réécouter**
le repasse. **Arrêter** montre le résultat des questions déjà faites. Au clavier de l’ordinateur :
A, B, C (ou 1, 2, 3) pour répondre, Entrée pour la question suivante.

**Examen blanc** : les trois parties à la suite, avec les numéros du HSK (11 à 80). L’écoute passe
chaque enregistrement deux fois, laisse 8 secondes pour répondre, puis passe d’elle-même à la
question suivante. La lecture dure 30 minutes et l’écriture 15 : tu vas d’une question à l’autre,
la grille des numéros montre celles auxquelles tu as répondu, et **Finir la lecture** passe à
l’écriture sans attendre la fin du temps. Pas de correction avant la fin : chaque partie est alors
notée sur 100 (sans les 10 questions à images), il faut 180 points sur 300 pour réussir, et
**À revoir** déplie la correction de chaque question ratée. **Pause** arrête l’examen et son temps ;
il s’arrête aussi quand tu changes d’onglet ou quittes l’appli. **Reprendre l’examen blanc** le
continue, même après avoir fermé l’appli : à l’écoute, à la phrase où l’enregistrement s’est arrêté,
sans redire ce que tu as déjà entendu.

**Écriture, partie 2** : **À la main**, tu dessines le caractère dans la case, comme sur le papier
de l’examen, puis tu le touches parmi ceux que l’appli reconnaît (comme pour chercher en dessinant,
section 2) ; **Au clavier**, tu le choisis parmi des caractères qui se prononcent pareil, comme à
l’examen sur ordinateur, où l’on tape le pinyin. Les questions vont par caractère : les 617 caractères
des mots HSK 1 à 3 passent chacun une fois avant qu’un caractère déjà fait revienne (les ratés
d’abord), chaque fois dans la phrase d’un des mots qui le contiennent, et la ligne de la partie
compte les caractères faits.

**Ordre des mots** : une fiche par règle de grammaire, dans l’ordre où on les apprend : quand et où
avant le verbe, les questions, les adverbes, la négation et les verbes modaux, les prépositions,
plusieurs verbes à la suite, ce qui précise un nom, 了 过 着, 得, le résultat et la direction, la
durée et le nombre de fois, 把, 被, la comparaison, 是……的, les mots qui vont par deux et les verbes
séparables. Touche une règle : sa fiche montre une phrase type découpée en cases (en couleur, celles
de la règle), l’explication, des exemples à écouter avec leur pinyin et leur traduction, et les
fautes à éviter. **S’entraîner** lance dix phrases de cette règle à remettre dans l’ordre, celles
que tu n’as pas encore faites d’abord ; **La fiche** la rouvre pendant l’exercice, et à la
correction de toute phrase d’ordre des mots (examen blanc compris), **La règle** ouvre la sienne
(après un examen blanc, **S’entraîner** demande d’abord : les corrections de l’examen ne seraient plus
à l’écran, son score reste dans les résultats).
**Toutes les règles mélangées** reprend la partie 1 de l’écriture. Chaque règle garde son dernier
résultat et le nombre de ses phrases déjà faites.

L’écoute passe par les voix chinoises de l’appareil : une voix d’homme et une de femme s’il en a
deux, sinon la même voix plus grave ou plus aiguë. Sur l’iPhone, d’autres voix se téléchargent dans
Réglages › Accessibilité › Contenu énoncé › Voix › Chinois. La vitesse est celle de Réglages › Voix.
Une voix de synthèse lit parfois mal un caractère à plusieurs lectures (还, 得…) : la correction
donne le pinyin juste.

Les exercices ne changent rien aux seaux (les caractères à la main non plus). Les derniers résultats passent d’un appareil à l’autre
avec la synchronisation (section 7.3) ; l’exercice en cours reste sur l’appareil où il a commencé.

Les questions (360 au départ, dont 180 phrases à remettre dans l’ordre) et les 17 fiches sont
originales, écrites avec les seuls caractères des niveaux 1 à 3. Pour en ajouter, ou pour ajouter une
fiche et ses phrases, écris un lot dans le format décrit en tête de `outils/exos.py`, puis :

```powershell
py outils\exos.py ajouter mon-lot.txt
```

La commande ajoute le pinyin, contrôle tout (caractères, réponses, blocs, phrases en double, fiches)
et écrit dans `exos/hsk3.json` ; une fiche de même nom remplace l’ancienne. Publie ensuite comme pour
une liste.


## 6. Ajouter une liste (par exemple le nouveau HSK 3.0)

```sh
python3 outils/decks.py nouvelle-liste hsk30-3 "HSK 3.0 niveau 3"
```

Cette commande crée `decks/hsk30-3.tsv` avec la ligne d’en-tête et inscrit la liste dans
`decks/decks.json`. Remplis le fichier, vérifie, publie. À la main, une liste se déclare ainsi
dans `decks/decks.json` :

```json
{ "id": "hsk30-3", "nom": "HSK 3.0 niveau 3", "fichier": "hsk30-3.tsv", "actif": true }
```

| Champ | Sens |
|---|---|
| `id` | identifiant court, à ne plus changer : la progression y est attachée |
| `nom` | nom affiché dans l’appli |
| `fichier` | fichier de la liste dans `decks/` |
| `actif` | `false` pour garder une liste hors de la file ; quand tu changes cette valeur, elle l’emporte sur l’interrupteur Réviser du téléphone |
| `afficher` | `false` pour ne pas montrer ses mots dans Mots › Toutes (par défaut : affichée) ; même règle face à l’interrupteur Afficher |
| `fixe` | `true` pour une liste que le téléphone ne modifie pas (les listes HSK) ; ses mots restent corrigeables |
| `dictionnaire` | `true` pour un fichier de mots qui ne sont dans aucune liste (`mots.tsv`) |

L’ordre des listes dans `decks.json` est l’ordre du premier tour (après les listes du téléphone),
tant que tu ne l’as pas changé dans Réglages › Listes.
Les champs `mode` et `parJour` des anciennes versions (listes de rappel, mots par jour) ne servent
plus : un ancien fichier peut les garder, l’appli les ignore et `verifier` te signale que tu peux
les enlever. Un mot n’est défini qu’une fois (dans la première liste qui le contient) ; les autres
listes y renvoient par une ligne sans traduction (section 3). Les listes HSK 4 à 6 et HSK 3.0 sont
produites par `outils/hsk/` (voir `outils/hsk/LISEZMOI.md`).


## 7. Sauvegarder, ordinateur, appareils synchronisés

### 7.1 Sauvegarder

La progression est enregistrée sur chaque appareil. Réglages › **Exporter un fichier** l’enregistre
dans Fichiers (iCloud Drive, par exemple) ; « Restaurer » la recharge. Supprimer l’icône de
l’appli supprime aussi sa progression : exporte d’abord, ou synchronise (7.3). Une sauvegarde faite
avant le passage aux seaux se restaure aussi, mais tous ses mots repartent du seau 0 (voir section 8).

### 7.2 L’appli sur l’ordinateur

Ouvre l’adresse de l’appli (`https://TON-IDENTIFIANT.github.io/xingyinyi/`) dans **Edge** ou
**Chrome**, puis Réglages › Appli › **Installer sur cet ordinateur** (ou l’icône « Installer » au bout
de la barre d’adresse). L’appli s’ouvre alors dans sa propre fenêtre, depuis le menu Démarrer,
marche hors ligne et se met à jour comme sur l’iPhone. Sur un écran large, les sections passent dans
un menu à gauche ; en révision, la carte s’agrandit et l’exemple et les réponses se rangent à côté ;
dans Mots, la fiche d’un mot s’ouvre à côté de la liste, qui reste utilisable ; Progrès et Réglages
tiennent sur deux colonnes. Une fenêtre étroite reprend la mise en page du téléphone. À la souris, un
clic sur la **moitié droite** de la carte la tourne dans le sens 形 › 音 › 义, un clic sur la **moitié gauche**
dans l’autre sens (形 › 义 › 音) ; sur un écran tactile, un toucher tourne toujours dans le premier sens, et
glisser le doigt choisit le sens. Au clavier : **Espace** tourne la carte (**→** et **←** : les deux sens),
**1** et **2** notent × et √, **A** lit le mot, **E** la phrase.

### 7.3 Synchroniser l’iPhone et l’ordinateur

Chaque appareil a sa propre progression. Pour retrouver la même partout, donne-leur un **code
commun** (Réglages › **Synchroniser les appareils**) :

1. Sur l’iPhone : **Créer un code** propose un code de quatre syllabes et un nombre (par exemple
   `lan-shu-qiao-mei-58`) ; note-le. Puis **Utiliser ce code** : ta progression part sur le serveur.
2. Sur l’ordinateur : tape le même code (seuls lettres et chiffres comptent : majuscules, espaces et tirets non),
   puis **Utiliser ce code** : l’ordinateur reçoit la progression de l’iPhone, fusionnée avec la sienne.

Un code tapé que personne n’utilise encore est d’abord à confirmer (« Créer ce code ») : vérifie-le,
une faute de frappe ferait une seconde progression partagée.

Ensuite, tout est automatique : chaque appareil envoie ses réponses une vingtaine de secondes après,
et dès que tu passes à une autre appli ; si tu fermes l’appli juste après une réponse, elle part à la
prochaine ouverture. Il reçoit les réponses des autres à l’ouverture et quand tu y reviens. Sans réseau, il attend et envoie tout au retour de la connexion. **Synchroniser
maintenant** force l’échange.

Ce qui passe d’un appareil à l’autre : la progression de chaque mot, l’historique de Progrès, le
test complet et l’apprentissage en cours ou en pause, les apprentissages terminés, les
mots, listes et corrections créés sur un appareil, les réglages (listes actives et leur ordre, seaux, nombres de
mots, date de l’examen, grille, pinyin et couleurs des tons…), les résultats des exercices HSK, les séries de Tes tons, les textes lus et le carnet d’erreurs (une
question ratée d’un côté, réussie de l’autre : l’étape la plus avancée ; sortie du carnet d’un côté : sortie). Restent propres à chaque appareil : la voix
(prononciation automatique, vitesse), le thème, la taille du texte, la police, les animations, la liste compacte, la
vérification de la prononciation en ligne, la dictée à la main ou en pinyin et sa lenteur, le rappel chaque jour et le
jeton GitHub.

**En cas de conflit**, c’est-à-dire un mot travaillé sur les deux appareils entre deux
synchronisations, le mot garde sa progression **la plus avancée** (le seau le plus haut, puis la
révision la plus récente), et ses révisions s’additionnent. Un mot changé d’un seul côté prend
simplement ce côté, même s’il a été raté : rater un mot sur l’ordinateur le renvoie bien au seau 0
sur l’iPhone. Un réglage changé des deux côtés garde celui de l’appareil qui synchronise en second.
Un test complet avancé sur les deux appareils garde toutes les réponses ; un apprentissage avancé
sur les deux garde le plus avancé (le dernier passage, puis le tour le plus loin). Un test ou un
apprentissage abandonné ou terminé sur un appareil l’est aussi sur l’autre.

**Copies du serveur.** Le serveur garde une copie de la progression partagée par jour d’usage,
30 au plus. Réglages › Synchroniser les appareils › **Copies du serveur…** permet de revenir à l’une
d’elles, pour tous les appareils (ce qui a été fait depuis est perdu).

**Arrêter sur cet appareil** le détache du code : sa progression reste, celle du serveur aussi.
Attention : « Effacer toute la progression » et « Restaurer » valent pour tous les appareils
synchronisés ; pour repartir de zéro sur un seul, arrête d’abord la synchronisation sur celui-là.

**Rappel chaque jour.** Réglages › Synchroniser les appareils › **Rappel chaque jour** : une notification à
l’heure choisie (de quart d’heure en quart d’heure, à l’heure de l’appareil), même l’appli fermée, par exemple
« Aujourd’hui : 12 mots à revoir et 340 à voir. Carnet d’erreurs : 3 questions à revoir. » Ou, si tu as déjà
révisé : « Déjà 45 révisions aujourd’hui ; encore 3 mots à revoir et 340 à voir. » La toucher ouvre Réviser.
Il faut un code commun et, sur l’iPhone, l’appli installée sur l’écran d’accueil (iOS 16.4 ou plus) ; la
première fois, l’iPhone demande s’il peut afficher des notifications : réponds **Autoriser** (refusé par
erreur : Réglages de l’iPhone › Notifications › 形音义). **Envoyer un essai** la montre tout de suite. Le
rappel se règle appareil par appareil : l’allumer sur l’iPhone seulement suffit, il compte aussi ce que tu fais
sur l’ordinateur. Les nombres viennent de la progression partagée : chaque appareil y ajoute, quand il
l’envoie, le nombre de mots à voir et de mots à revoir pour les deux semaines à venir ; le serveur y lit aussi
le carnet d’erreurs. Un iPhone éteint ou sans réseau à l’heure du rappel le reçoit en se rallumant, jusqu’à
12 heures après. Ce que garde le serveur : l’adresse de notification de l’appareil (donnée par Apple), ses
clés de chiffrement, l’heure, le fuseau horaire et le jour du dernier envoi ; le message est chiffré pour
l’appareil, Apple le transmet sans pouvoir le lire. Arrêter la synchronisation coupe aussi le rappel.

Le code sert de clé : quiconque le connaît peut lire et changer ta progression. Préfère celui que
propose « Créer un code » à un mot facile à deviner. Le serveur ne reçoit jamais le code lui-même,
seulement son empreinte.

### 7.4 Mettre en place le serveur (une seule fois)

**C’est fait** : le serveur de cette appli tourne à l’adresse
`https://xingyinyi-sync.guillaume-plehar.workers.dev`, inscrite dans l’appli (constante `SYNC_URL`
de `index.html`). Les étapes ci-dessous servent à le refaire, sur un autre compte par exemple.

Le serveur est un petit programme (`outils/sync/worker.mjs`) qui tourne gratuitement chez
Cloudflare, avec une petite base de données (D1). L’offre gratuite (100 000 requêtes par jour,
500 Mo par base) dépasse de loin ce qu’il faut. Son adresse étant publique, le serveur n’accepte que
5 codes (variable `MAX_CODES` du programme, dans ses réglages, pour en permettre plus). Depuis l’ordinateur :

1. Crée un compte sur https://dash.cloudflare.com/sign-up (gratuit, sans carte bancaire).
2. **La base** : dans le menu de gauche, « Storage & Databases » › « D1 SQL Database » ›
   « Create » ; nom `xingyinyi` ; « Create ». Rien d’autre à y faire : le programme crée ses tables.
3. **Le programme** : « Compute (Workers) » › « Workers & Pages » › « Create » › « Start with Hello
   World! » ; nom `xingyinyi-sync` ; « Deploy ». Puis « Edit code » : efface tout, colle le contenu
   du fichier `outils/sync/worker.mjs` du dépôt, et « Deploy ».
4. **Relier les deux** : dans le programme `xingyinyi-sync`, onglet « Bindings » (ou « Settings » ›
   « Bindings ») › « Add binding » › « D1 database » ; « Variable name » : `DB` (en majuscules) ;
   base : `xingyinyi` ; « Add Binding », puis redéploie si Cloudflare le propose.
5. **Vérifier** : son adresse s’affiche sur la page du programme, du genre
   `https://xingyinyi-sync.TON-SOUS-DOMAINE.workers.dev`. Ouvre-la en y ajoutant `/sante` : la page
   doit afficher `"ok"`. Sinon, la liaison de l’étape 4 manque, ou son nom n’est pas `DB`.

Cette adresse (sans `/sante`) va dans la constante `SYNC_URL` de `index.html` (Claude Code s’en
charge) : il ne reste alors que le code à taper sur chaque appareil. Laissée vide, l’appli demande
l’adresse dans Réglages › Synchroniser les appareils.

**La prononciation vérifiée en ligne (Whisper)** demande deux choses de plus au programme : sa
nouvelle version, et une liaison à Workers AI, l’intelligence artificielle de Cloudflare (gratuite
jusqu’à 10 000 « neurons » par jour, environ 200 minutes de Whisper ; au-delà, sur l’offre gratuite,
Cloudflare refuse simplement jusqu’au lendemain). Une fois pour toutes :

6. **La nouvelle version** : dans le programme `xingyinyi-sync`, « Edit code » : efface tout, colle
   le contenu du fichier `outils/sync/worker.mjs` du dépôt, et « Deploy ». Pour le copier depuis
   PowerShell, à la racine du dépôt :

   ```powershell
   Get-Content outils\sync\worker.mjs -Raw -Encoding UTF8 | Set-Clipboard
   ```

7. **Relier Workers AI** : dans le programme, onglet « Bindings » (ou « Settings » › « Bindings ») ›
   « Add binding » › « Workers AI » ; « Variable name » : `AI` (en majuscules) ; « Add Binding »,
   puis redéploie si Cloudflare le propose. La base `DB` reste liée comme avant.
8. **Vérifier** : sur l’iPhone, Réglages › Synchroniser les appareils › **Vérifier ma prononciation en
   ligne**, puis un texte de l’oral (HSK › 听后复述). Sous le modèle doit apparaître « Ce que Whisper a
   compris ». Sinon, le message dit ce qui manque : « le serveur n’a pas encore cette fonction » (étape
   6), « le serveur n’a pas la liaison Workers AI » (étape 7, nom `AI`).

Les limites, pour ne pas dépasser l’offre gratuite, se règlent dans « Settings » › « Variables and
Secrets » du programme, comme `MAX_CODES` : `EAR_CALLS` (vérifications par jour et par code, 300 par
défaut) et `EAR_MIN` (minutes d’écoute par jour pour tout le serveur, 150 par défaut). Le tableau de
bord « AI » › « Workers AI » de Cloudflare montre ce qui a été utilisé.

**Le rappel chaque jour** demande trois choses de plus au programme : sa nouvelle version (étape 6, si
ce n’est pas déjà fait), deux clés pour signer les notifications (clés « VAPID », qui prouvent à Apple
qu’elles viennent bien de ton serveur), et un déclencheur qui le réveille tous les quarts d’heure (96 fois
par jour : l’offre gratuite en permet bien plus). Une fois pour toutes :

9. **Fabriquer les clés** : à la racine du dépôt (Node 22.13 ou plus) :

   ```powershell
   node outils\sync\cles_vapid.mjs
   ```

   Deux lignes s’affichent : `VAPID_PUBLIC` puis `VAPID_PRIVATE`, chacune suivie d’une longue suite de
   lettres et de chiffres. Garde la fenêtre ouverte jusqu’à l’étape 10. La clé privée ne va que dans
   Cloudflare : ni dans le dépôt, ni dans un message.
10. **Les mettre en secrets** : dans le programme `xingyinyi-sync`, « Settings » › « Variables and
    Secrets » › « Add » ; « Type » : « Secret » ; « Variable name » : `VAPID_PUBLIC` ; « Value » : la
    suite de la première ligne ; « Deploy ». De même pour `VAPID_PRIVATE`, avec la suite de la seconde
    ligne. Les noms s’écrivent en majuscules, avec le trait bas.
11. **Le déclencheur** : toujours dans « Settings », « Trigger Events » (selon la version du tableau de
    bord : « Triggers » › « Cron Triggers ») › « Add » › « Cron Triggers » ; choisis l’écriture « Cron »
    et tape `*/15 * * * *` (toutes les 15 minutes) ; « Add », puis « Deploy » si Cloudflare le propose.
12. **Vérifier** : publie l’appli, puis sur l’iPhone : Réglages › Appli › **Vérifier** (la nouvelle
    version), Réglages › Synchroniser les appareils › **Rappel chaque jour**, **Autoriser**, puis **Envoyer
    un essai** : la notification arrive en quelques secondes. Sinon, le message dit ce qui manque : « le
    serveur n’a pas encore cette fonction » (étape 6), « il manque les clés VAPID » (étape 10, noms en
    majuscules), « clés VAPID illisibles » (une clé mal copiée : refais les étapes 9 et 10). L’essai arrive
    mais pas le rappel à son heure : c’est le déclencheur (étape 11) ; l’onglet « Logs » du programme
    montre ses passages.

Facultatif : la variable `VAPID_SUBJECT` (ordinaire, pas secrète) donne aux services de notifications un
moyen de contact, sous la forme `https://…` ou `mailto:…` ; sans elle, le serveur donne l’adresse du site de
l’appli. Changer les clés oblige à couper puis rallumer le rappel sur chaque appareil.

Pour essayer sans Cloudflare, le même serveur tourne sur l’ordinateur (Node 22.13 ou plus) :
`node outils/sync/serveur_local.mjs`, adresse `http://localhost:8787` (la progression s’y perd à
l’arrêt, sauf avec `--base fichier.sqlite`). Son Whisper est factice : il rend toujours le même texte
(`--whisper "你好。"`). Il fabrique ses propres clés VAPID à chaque démarrage, et son service de notifications
aussi est factice : il garde ce qu’il reçoit, sans rien afficher (voir `outils/sync/LISEZMOI.md`).


## 8. Installer une nouvelle version de l’appli

Quand tu reçois une nouvelle version (un nouveau zip), copie ses fichiers par-dessus les tiens,
**sauf `decks/perso.tsv`** (et toute liste que tu as modifiée). Puis :

```sh
git add -A
git commit -m "Nouvelle version de l’appli"
git push
```

Sur l’iPhone, un bandeau « Nouvelle version de l’appli prête » apparaît : touche Recharger.
Tu peux aussi forcer la vérification : Réglages › Appli › **Vérifier** (listes et appli).

**Passage aux seaux.** La version qui introduit les seaux et la file remplace les anciennes
boîtes, les nouveaux mots par jour et les rappels HSK 1 et HSK 2. À la première ouverture après
cette mise à jour, un message te prévient : tous les mots repartent du seau 0 pour un nouveau
premier tour complet, dans l’ordre des listes. Le nombre de révisions et d’oublis de chaque mot
est gardé. C’est pareil si tu restaures une sauvegarde plus ancienne.


## 9. Faire évoluer l’appli avec Claude Code

Le fichier `CLAUDE.md` décrit l’appli pour Claude Code : il le lit tout seul au démarrage. Dans le
dossier du dépôt :

```sh
claude
```

Demande ce que tu veux changer. Avant de publier, fais lancer les tests (`py tests\test_seance.py`,
`py tests\test_seaux.py` et `py tests\test_listes.py`) puis `py outils\version_appli.py`, qui
prévient les téléphones qu’une nouvelle version existe.


## 10. En cas de souci

- **L’adresse github.io affiche une erreur 404** : attends deux minutes ; vérifie dans
  Settings › Pages que la publication est active, que le dépôt est public, et que `index.html`
  est bien à la racine du dépôt (pas dans un sous-dossier `xingyinyi/xingyinyi`).
- **`git push` refuse l’authentification** : `gh auth login`, puis `gh auth setup-git`.
- **`git push` est rejeté (« fetch first »)** : un fichier a été modifié directement sur
  github.com. Lance `git pull --rebase`, puis `git push`.
- **Le téléphone ne voit pas les nouveaux mots** : l’onglet Actions du dépôt doit montrer une
  publication terminée (coche verte). Ensuite Réglages › Chercher une mise à jour des listes ;
  le message indique un éventuel fichier introuvable. Vérifie aussi que la liste est active et
  rappelle-toi que le premier tour suit l’ordre des listes (Réglages › Listes), puis celui des lignes.
- **Les révisions ne commencent pas** : le premier tour n’est pas fini (Progrès indique combien
  de mots il reste à voir). Désactive les listes que tu ne veux pas parcourir maintenant, HSK 1
  et HSK 2 par exemple (section 5).
- **Pas de voix** : installe une voix chinoise dans les réglages de l’iPhone (voir 1.5).
- **Un caractère s’affiche dans une autre police** : il n’est pas dans la police intégrée (qui
  couvre tous les caractères du HSK 2.0 et du HSK 3.0) ; l’iPhone utilise alors sa police chinoise.


Polices : LXGW WenKai et Andika, sous SIL Open Font License 1.1 (`fonts/OFL.txt`).
Listes : HSK 2.0 officiel, révision de 2012. Traductions françaises et phrases d’exemple écrites
pour cette appli.
