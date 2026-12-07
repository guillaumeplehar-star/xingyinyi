# -*- coding: utf-8 -*-
"""Mots qui se confondent et classificateurs du HSK 4 (3.0) : exos/mots4.json, lu par l'appli (onglet HSK).

    py outils\\mots.py verifier              contrôle exos/mots4.json
    py outils\\mots.py ajouter <lot.txt>     ajoute un lot rédigé (format ci-dessous), avec son pinyin
    py outils\\mots.py completer             remplit le pinyin qui manque (après une correction à la main)

ajouter et completer demandent pypinyin. Les parties : mots (une fiche par groupe), conf (mots qui se confondent : caractères
qui se ressemblent, mots proches par le son ou par le sens), clf (classificateurs). Un bloc par groupe, de son « ## » au
suivant : la fiche (comme celles de outils/gram.py), puis ses questions. Une fiche de même id remplace l'ancienne ; une
question de même phrase remplace l'ancienne. Une ligne qui commence par un seul « # » est ignorée.

    ## conf yi-ji forme                     (conf ou clf ; l'id du groupe ; son rang dans l'accueil, un de GROUPS)
    tag : 已 · 己                           (en grand en haut de la fiche)
    nom : 已 « déjà » ou 己 « soi »
    schéma : *已 (déjà) / 经 | déjà          (facultatif ; comme dans outils/gram.py : * la case du groupe)
    Un paragraphe d'explication ; **gras** ; une ligne vide entre deux paragraphes.
    例 他已经走了。 | Il est déjà parti.     (deux exemples au moins)
    × 我自已去。 → 我自己去。 | 自己, soi-même.     (facultatif : une faute à éviter)
    ? 我（已）经吃过饭了。 | J’ai déjà mangé. | 己 | 已经, « déjà » ; 己 seulement dans 自己.
                                            (une question : la phrase avec le mot juste entre （ ）, sa traduction, les
                                            mots faux (un à trois), puis pourquoi, montré à la correction)

Une seule réponse possible : chaque mot faux doit rendre la phrase fausse, pas seulement moins bonne (pas de 个 parmi les
classificateurs faux, pas deux classificateurs que le nom accepte : 一把椅子 et 一张椅子).

Contrôles : caractères du HSK 3.0, niveaux 1 à 4 (plus EXTRA de oral.py et STUDIED, les caractères étudiés), rubriques,
trois questions au moins par groupe, deux à quatre mots différents (le juste d'abord), aucun mot faux qui redonne une autre
phrase, pinyin, traductions et explications. Code 1 s'il y a un problème.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILE = os.path.join(REPO, "exos", "mots4.json")
sys.path.insert(0, HERE)
import ecrit  # noqa: E402, F401 (its words for the pinyin)
import exos  # noqa: E402
import gram  # noqa: E402, F401 (its words for the pinyin)
import oral  # noqa: E402

PARTS = ["mots", "conf", "clf"]
# the rows of the home of each sort (their names: MOTS_GROUPS in index.html)
GROUPS = {"conf": ["forme", "son", "sens"], "clf": ["chose", "fois"]}
STUDIED = set("未圆")                               # characters of a group beyond the level 4: 未来 (wèilái), 圆 (yuán, rond)
oral.EXTRA = set(oral.EXTRA) | STUDIED
END = "。？！"
oral.WORDS.update({"再说一遍": "zai4 shuo1 yi2 bian4", "再说吧": "zai4 shuo1 ba5", "一场比赛": "yi4 chang3 bi3sai4", "一场考试": "yi4 chang3 kao3shi4", "穿不了": "chuan1 bu5 liao3",
                   "女士们": "nü3shi4men5", "先生们": "xian1sheng5men5", "牛肉": "niu2rou4", "鸡肉": "ji1rou4", "牛肉面": "niu2rou4mian4", "高高兴兴": "gao1gao1xing4xing4",
                   "星期一": "xing1qi1yi1", "星期二": "xing1qi1'er4", "我得好好": "wo3 dei3 hao3hao3", "国外": "guo2wai4", "说明天": "shuo1 ming2tian1",
                   "睡不着觉": "shui4 bu5 zhao2 jiao4", "运动鞋": "yun4dong4xie2", "口渴": "kou3ke3"})


def load():
    return oral.load(FILE, PARTS)


def dump(data):
    oral.dump(data, FILE, PARTS)


def fill(it, lex):
    return gram.fill(it, lex)


def read_batch(path):
    out, head, lines, qs = [], None, [], []

    def at(n):
        return "%s, ligne %d" % (os.path.basename(path), n)

    def close():
        if head is None:
            return
        k, gid, gr = head
        f = exos.parse_fiche("mots-" + gid, lines, at)
        out.append(("mots", {"id": f["id"], "k": k, "gr": gr, **{x: v for x, v in f.items() if x != "id" and (v or x in ("tag", "nom"))}}))
        for n, line in qs:
            bits = [x.strip() for x in line.split(" | ")]
            m = re.search(r"（([^（）]+)）", bits[0])
            if len(bits) != 4 or not m or not bits[2]:
                raise ValueError("%s : ? phrase avec （mot） | traduction | mots faux | pourquoi" % at(n))
            zh = bits[0]
            out.append((k, {"g": "mots-" + gid, "zh": zh[:m.start()] + m.group(1) + zh[m.end():], "at": m.start(), "mot": m.group(1),
                            "opts": [m.group(1)] + bits[2].split(), "fr": bits[1], "x": bits[3]}))
    for n, raw in enumerate(open(path, encoding="utf-8-sig"), 1):
        line = raw.strip()
        if line.startswith("##"):
            close()
            w = line[2:].split()
            if len(w) != 3 or w[0] not in GROUPS or not oral.ID.match(w[1]) or w[2] not in GROUPS[w[0]]:
                raise ValueError("%s : « %s » : ## conf <id> <%s> ou ## clf <id> <%s>" % (at(n), line, "|".join(GROUPS["conf"]), "|".join(GROUPS["clf"])))
            head, lines, qs = tuple(w), [], []
            continue
        if line.startswith("#"):
            continue
        if head is None:
            if line:
                raise ValueError("%s : « ## conf » ou « ## clf » manque" % at(n))
            continue
        if line.startswith("? "):
            qs.append((n, line[2:]))
        else:
            lines.append((n, line))
    close()
    return out


def same(old, it):
    """Is it a new version of old (the same sentence)?"""
    return old.get("zh") == it.get("zh") and old.get("g") == it.get("g")


def problems(data):
    out, chars = [], oral.level_chars()
    fiches, met = {f.get("id"): f for f in data["mots"]}, set()
    for part, it, bad in oral.walk(data, PARTS, out):
        if part == "mots":
            if it.get("k") not in GROUPS or it.get("gr") not in GROUPS.get(it.get("k"), []):
                bad("sorte ou groupe inconnu : %s %s" % (it.get("k"), it.get("gr")))
            for k, n in (("txt", 1), ("ex", 2)):
                if len(it.get(k, [])) < n:
                    bad("« %s » : il en faut %d au moins" % (k, n))
            if not it.get("tag") or not it.get("nom"):
                bad("« tag » ou « nom » manque")
            n = sum(1 for q in data.get(it.get("k"), []) if q.get("g") == it["id"])
            if n < 3:
                bad("%d question(s) : il en faut trois au moins" % n)
            continue
        f = fiches.get(it.get("g"))
        if not f or f.get("k") != part:
            bad("groupe inconnu, ou d'une autre sorte : %s" % it.get("g"))
        if it["zh"] in met:
            bad("phrase en double : %s" % it["zh"])
        met.add(it["zh"])
        if it["zh"][-1] not in END:
            bad("la phrase finit par 。, ？ ou ！ : %s" % it["zh"])
        if it["zh"][it["at"]:it["at"] + len(it["mot"])] != it["mot"]:
            bad("le mot n'est pas à sa place : %s" % it["zh"])
        if not 2 <= len(it["opts"]) <= 4 or len(set(it["opts"])) != len(it["opts"]) or it["opts"][0] != it["mot"]:
            bad("deux à quatre mots différents, le juste d'abord : %s" % it["opts"])
        odd = "".join(sorted({c for w in it["opts"] for c in w if exos.HAN.match(c) and c not in chars}))
        if odd:
            bad("mots hors des niveaux 1 à 4 : %s" % odd)
        if part == "clf" and "个" in it["opts"][1:]:
            bad("个 parmi les mots faux : il va presque partout")
        if not it.get("x"):
            bad("explication manquante : %s" % it["zh"])
    for part in PARTS[1:]:                          # a wrong word that makes another sentence of the file
        zhs = {x["zh"] for p in PARTS[1:] for x in data[p]}
        for it in data[part]:
            for o in it["opts"][1:]:
                if it["zh"][:it["at"]] + o + it["zh"][it["at"] + len(it["mot"]):] in zhs:
                    out.append("%s : le mot faux « %s » redonne une autre phrase du fichier" % (it["id"], o))
    return out


if __name__ == "__main__":
    sys.exit(oral.cli(sys.modules[__name__], sys.argv[1:]))
