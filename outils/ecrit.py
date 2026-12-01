# -*- coding: utf-8 -*-
"""Atelier d'écriture du HSK 4 (3.0) : exos/ecrit4.json, lu par l'appli (onglet HSK).

    py outils\\ecrit.py verifier              contrôle exos/ecrit4.json
    py outils\\ecrit.py ajouter <lot.txt>     ajoute un lot rédigé (format ci-dessous), avec son pinyin
    py outils\\ecrit.py completer             remplit le pinyin qui manque (après une correction à la main)
    py outils\\scenes_ecrit.py                dessine les images (à relancer après l'ajout d'une phrase)

ajouter et completer demandent pypinyin. Les parties : phr (写作 第一部分 : une image et un mot, une phrase à écrire), txt
(写作 第二部分 : un texte d'au moins 80 caractères), guide (la méthode, une fiche par « ## »). Chaque texte est suivi de « | » et
de sa traduction ; une ligne qui commence par un seul « # » est ignorée. Un bloc de même id remplace l'ancien.

    ## phr lifa 理发 sep                    (id : le nom de la scène dans outils/scenes_ecrit.py ; le mot ; sep : un verbe et son
                                            objet, qui peuvent se séparer, 理了一次发)
    nom : Chez le coiffeur
    note : 理发 contient déjà son objet…    (comment le mot s'emploie)
    = 他的头发太长了，所以今天去理发。 | Ses cheveux…      (deux phrases modèles au moins, avec le mot)

    ## txt ami
    nom : Un bon ami
    ? 介绍一位你的好朋友。 | présente un de tes bons amis.  (« 请写一篇不少于80字的短文， » est ajouté, sauf s'il commence par 请)
    plan : Qui c'est / Son caractère / Un souvenir / Aujourd'hui
    mots : 性格 活泼
    ~ 我们是……的时候认识的。 | Nous nous sommes connus quand…     (tournures à réutiliser)
    = 我最好的朋友叫小李。 | Ma meilleure amie…    (le texte modèle, une phrase par ligne ; « =/ » : nouveau paragraphe,
                                                   « =< » : au bord de la feuille, « => » : à droite, pour une lettre)

    ## guide debut
    nom : Commencer
    grid : ami                                     (facultatif : le texte modèle montré dans ses cases)
    p : Un paragraphe en français.
    = 我最喜欢的动物是大熊猫。 | Mon animal préféré est le panda.
    - 今天是很冷。 => 今天很冷。 | Pas de 是 devant un adjectif.     (faute => juste | explication)

Contrôles : caractères du HSK 3.0, niveaux 1 à 4 (plus EXTRA de oral.py), mot présent dans ses phrases modèles, textes modèles
de 85 à 130 caractères, rubriques, pinyin et traductions, images dessinées. Code 1 s'il y a un problème.
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILE = os.path.join(REPO, "exos", "ecrit4.json")
sys.path.insert(0, HERE)
import exos  # noqa: E402
import oral  # noqa: E402

PARTS = ["phr", "txt", "guide"]
ASK, ASK_FR = "请写一篇不少于80字的短文，", "Écris un texte d’au moins 80 caractères : "
MIN, MAX = 85, 130
oral.WORDS.update({"八十字": "ba1shi2 zi4", "一遍": "yi2 bian4", "一个人": "yi2 ge5 ren2", "排队": "pai2dui4", "毕业": "bi4ye4", "害羞": "hai4xiu1", "吃惊": "chi1jing1",
                   "干杯": "gan1bei1", "散步": "san4bu4", "散散步": "san4san5bu4", "吸烟": "xi1yan1", "加班": "jia1ban1", "出差": "chu1chai1", "免费": "mian3fei4", "招呼": "zhao1hu5",
                   "星期六": "xing1qi1liu4", "听听": "ting1ting5", "谈谈": "tan2tan5", "球迷们": "qiu2mi2men5", "观众们": "guan1zhong4men5", "邻居们": "lin2ju1men5",
                   "停车位": "ting2che1wei4", "一路上": "yi2lu4shang5", "全家人": "quan2 jia1 ren2", "一家人": "yi4 jia1 ren2", "最好的": "zui4 hao3 de5", "短文": "duan3wen2",
                   "少于": "shao3yu2", "长着": "zhang3 zhe5", "过去了": "guo4qu5 le5", "不便宜": "bu4 pian2yi5", "还给我": "hai2 gei3 wo3", "得先去": "dei3 xian1 qu4", "我得了": "wo3 de2 le5",
                   "一样也": "yi2 yang4 ye3", "下雪": "xia4xue3"})
oral.PROPER.update({"王老师": "Wáng lǎoshī", "李明": "Lǐ Míng", "北京大学": "Běijīng Dàxué"})


def load():
    return oral.load(FILE, PARTS)


def dump(data):
    oral.dump(data, FILE, PARTS)


def fill(it, lex):
    n = 0
    for t in oral.texts(it):
        if not t.get("py"):
            one = {"zh": t["zh"].replace("80字", "八十字"), "fr": "x"}
            oral.fill(one, lex)
            t["py"] = re.sub(r"^… (\w)", lambda m: "… " + m.group(1).lower(), one["py"])
            n += 1
    return n


def read_batch(path):
    out, cur = [], None
    for num, raw in enumerate(io.open(path, encoding="utf-8-sig"), 1):
        line, where = raw.strip(), "ligne %d" % num
        if line.startswith("##"):
            w = line[2:].split()
            if not w or w[0] not in PARTS or len(w) not in ((3, 4) if w[0] == "phr" else (2,)) or not oral.ID.match(w[1]) or w[3:] not in ([], ["sep"]):
                raise ValueError("%s : « %s » : ## phr <id> <mot> [sep], ## txt <id> ou ## guide <id>" % (where, line))
            cur = {"part": w[0], "it": {"id": "%s-%s" % (w[0], w[1])}}
            if w[0] == "phr":
                cur["it"].update(mot=w[2], **({"sep": True} if w[3:] else {}))
            out.append(cur)
            continue
        if not line or line.startswith("#"):
            continue
        if cur is None:
            raise ValueError("%s : « ## partie » manque" % where)
        part, it = cur["part"], cur["it"]
        key = re.match(r"^(nom|note|plan|mots|grid|p) : (.+)$", line)
        if key:
            k, v = key.group(1), key.group(2).strip()
            if k == "p":
                it.setdefault("txt", []).append(v)
            else:
                it[k] = v.split() if k == "mots" else [x.strip() for x in v.split(" / ")] if k == "plan" else "txt-" + v if k == "grid" else v
        elif line.startswith("? ") and part == "txt":
            q = exos.split_text(line[2:], where)
            it["q"] = q if q["zh"].startswith("请") else {"zh": ASK + q["zh"], "fr": ASK_FR + q["fr"]}
        elif line.startswith("~ ") and part == "txt":
            it.setdefault("tours", []).append(exos.split_text(line[2:], where))
        elif line.startswith("- ") and part == "guide":
            ko, rest = line[2:].split(" => ", 1)
            it.setdefault("pieges", []).append({"ko": ko.strip(), **exos.split_text(rest, where)})
        else:
            m = re.match(r"^=([/<>]?) (.+)$", line)
            if not m or (m.group(1) and part != "txt"):
                raise ValueError("%s : %s" % (where, line))
            t = exos.split_text(m.group(2), where)
            if m.group(1):
                t["at"] = m.group(1)
            it.setdefault("ex" if part == "guide" else "m", []).append(t)
    return [(c["part"], c["it"]) for c in out]


def problems(data):
    out, words = [], oral.level_words()
    for part, it, bad in oral.walk(data, PARTS, out):
        if not it.get("nom"):
            bad("« nom » manque")
        if part == "phr":
            if len(it.get("m", [])) < 2 or not it.get("note"):
                bad("il faut deux phrases modèles et une note")
            for t in it.get("m", []):
                if it["mot"] not in t["zh"]:
                    bad("%s n'est pas dans : %s" % (it["mot"], t["zh"]))
            if it.get("sep") and len(it["mot"]) != 2:
                bad("sep : un mot de deux caractères")
            if not it.get("svg"):
                bad("image pas encore dessinée (py outils\\scenes_ecrit.py)")
        if part == "txt":
            if not it.get("q") or len(it.get("plan", [])) < 3 or len(it.get("mots", [])) < 4 or not it.get("tours"):
                bad("« ? », « plan » (trois idées), « mots » (quatre) ou « ~ » manque")
            for w in it.get("mots", []):            # (the app shows the pinyin and the sense of a word of its lists)
                if w not in words:
                    bad("mot absent des listes : %s" % w)
            n = sum(len(exos.HAN.findall(t["zh"])) for t in it.get("m", []))
            if not MIN <= n <= MAX:
                bad("texte modèle de %d caractères (de %d à %d)" % (n, MIN, MAX))
        if part == "guide":
            if not (it.get("txt") or it.get("ex") or it.get("pieges")):
                bad("fiche vide")
            if it.get("grid") and it["grid"] not in {x.get("id") for x in data["txt"]}:
                bad("grid : texte inconnu")
    return out


if __name__ == "__main__":
    sys.exit(oral.cli(sys.modules[__name__], sys.argv[1:], "phr", "scenes_ecrit"))
