# -*- coding: utf-8 -*-
"""Écoute et lecture du HSK 4 (3.0) : exos/exam4.json, lu par l'appli (onglet HSK).

    py outils\\exam4.py verifier              contrôle exos/exam4.json
    py outils\\exam4.py ajouter <lot.txt>     ajoute un lot rédigé (format ci-dessous), avec son pinyin
    py outils\\exam4.py completer             remplit le pinyin qui manque (après une correction à la main)

ajouter et completer demandent pypinyin. Une question par bloc, une ligne vide entre deux blocs ; chaque texte est suivi de
« | » et de sa traduction. Les quatre réponses d'une question, sur une ligne : « > », la bonne d'abord (l'appli les mélange),
« ; » entre deux, « = » avant la traduction. Une question de même texte remplace l'ancienne.

    ## t1                                      (écoute 1 : dialogue de deux répliques, puis la question ; t2 : quatre répliques)
    男：你怎么又在吃药？ | Tu prends encore des médicaments ?
    女：感冒好了，就是还有点儿咳嗽。 | Le rhume est passé, je tousse juste un peu.
    问：女的怎么了？ | Qu’a la femme ?
    > 还在咳嗽 = elle tousse ; 发烧了 = elle a de la fièvre ; 头痛 = elle a mal à la tête ; 受伤了 = elle est blessée

    ## t3                                      (écoute 2 : un texte dit par 男 ou 女, une question ; t4 : deux ou trois questions)
    女：妈，我今天晚上要陪客人吃饭。… | Maman, ce soir je dîne avec un client. …
    问：… | …
    > …

    ## r1                                      (lecture 1 : cinq mots, cinq phrases ; r2 : cinq dialogues, « // » entre A et B)
    mots : 打扰 推迟 幽默 至少 味道
    对不起，（打扰）您一下。 | Excusez-moi de vous déranger.

    ## r3                                      (lecture 2 : un texte, une question ; r4 : un texte plus long, deux ou trois questions)
    很多人早上不吃早饭就去上班。… | Beaucoup de gens…
    ★ 不吃早饭的人： | Ceux qui ne prennent pas de petit-déjeuner :
    > …

    ## r5                                      (lecture 3 : un texte, les phrases à replacer entre （ ）, trois ou quatre)
    去年冬天，我和朋友去东北旅行。出发以前，我听说那里特别冷，（所以带了很多厚衣服）。… | L’hiver dernier…

Contrôles : caractères du HSK 3.0, niveaux 1 à 4, nombre de répliques, de questions et de réponses, réponses différentes, mots
des niveaux 1 à 4 qui ne vont que dans une phrase, texte en double, pinyin et traductions. Code 1 s'il y a un problème.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILE = os.path.join(REPO, "exos", "exam4.json")
sys.path.insert(0, HERE)
import gram  # noqa: E402, F401 (its words for the pinyin, and those of ecrit)
import exos  # noqa: E402
import oral  # noqa: E402

PARTS = ["t1", "t2", "t3", "t4", "r1", "r2", "r3", "r4", "r5"]
oral.WORDS.update({"太长": "tai4 chang2", "蓝色": "lan2se4", "下来": "xia4lai5", "留下来": "liu2 xia4lai5", "长大": "zhang3da4", "对面就是": "dui4mian4 jiu4 shi4",
                   "想法就是": "xiang3fa3 jiu4 shi4", "当作家": "dang1 zuo4jia1", "球赛": "qiu2sai4", "你好": "ni3 hao3",
                   "人为什么": "ren2 wei4shen2me5", "爸妈": "ba4ma1", "医学": "yi1xue2", "没收拾": "mei2 shou1shi5",
                   "国外": "guo2wai4", "楼下": "lou2xia4", "楼上": "lou2shang4", "休息室": "xiu1xi5shi4", "说话人": "shuo1hua4ren2",
                   "上下班": "shang4xia4ban1",
                   "不算最好": "bu2 suan4 zui4 hao3", "画得最好": "hua4 de5 zui4 hao3", "青菜": "qing1cai4", "咖啡厅": "ka1fei1ting1", "音乐会": "yin1yue4hui4",
                   "长跑": "chang2pao3", "饭后": "fan4hou4", "停电": "ting2dian4", "停水": "ting2shui3", "蛋糕店": "dan4gao1dian4", "只用": "zhi3 yong4",
                   "只看": "zhi3 kan4", "得跟": "dei3 gen1", "朋友们": "peng2you5men5", "好多了": "hao3 duo1 le5", "不安静": "bu4 an1jing4",
                   "常见面": "chang2 jian4mian4", "广播再说": "guang3bo1 zai4 shuo1", "各种各样": "ge4zhong3 ge4yang4", "带来自己": "dai4 lai2 zi4ji3",
                   "睡着了": "shui4zhao2 le5", "上百": "shang4bai3", "高层": "gao1ceng2", "只有五张": "zhi3 you3 wu3 zhang1", "热水澡": "re4shui3zao3",
                   "国家的话": "guo2jia1 de5 hua4", "丢了一样": "diu1 le5 yi2 yang4", "另一样": "ling4 yi2 yang4", "多得两件": "duo1 de2 liang3 jian4"})
oral.PROPER.update({"小张": "Xiǎo Zhāng", "老张": "Lǎo Zhāng", "小林": "Xiǎo Lín", "东方宾馆": "Dōngfāng bīnguǎn", "东北": "Dōngběi"})
oral.FIX += [("小吃不好吃", "bu hǎochī", "bù hǎochī"), ("她还是运动员", "háishi", "hái shì"), ("理想就是", "jiùshì", "jiù shì"), ("简单，就是", "jiùshì", "jiù shì"), ("洗过菜", "xǐ guò cài", "xǐ guo cài"), ("打过去", "dǎ guòqù", "dǎ guòqu")]


def load():
    return oral.load(FILE, PARTS)


def dump(data):
    oral.dump(data, FILE, PARTS)


def fill(it, lex):
    return gram.fill(it, lex)


def blank(line, where):
    """« 对不起，（打扰）您一下。 | … » -> the text without its （ ）, where each begins, what they hold."""
    t = exos.split_text(line.replace(" // ", "\n"), where)
    zh, at, held = t["zh"], [], []
    while True:
        m = re.search(r"（([^（）]+)）", zh)
        if not m:
            break
        at.append(m.start())
        held.append(m.group(1))
        zh = zh[:m.start()] + m.group(1) + zh[m.end():]
    if not at:
        raise ValueError("%s : rien entre （ ） : %s" % (where, zh))
    return {"zh": zh, "fr": t["fr"]}, at, held


def options(line, where):
    opts = []
    for o in line[2:].split(" ; "):
        if " = " not in o:
            raise ValueError("%s : « réponse = traduction » : %s" % (where, o))
        zh, fr = o.split(" = ", 1)
        opts.append({"zh": zh.strip(), "fr": fr.strip()})
    return opts


def parse(part, lines, where):
    if part in ("r1", "r2"):
        if not lines[0].startswith("mots : "):
            raise ValueError("%s : la première ligne donne les mots (mots : …)" % where)
        items = []
        for line in lines[1:]:
            t, at, held = blank(line, where)
            if len(held) != 1:
                raise ValueError("%s : un seul mot entre （ ） : %s" % (where, line))
            items.append({**t, "at": at[0], "mot": held[0]})
        return {"mots": lines[0][7:].split(), "items": items}
    if part == "r5":
        if len(lines) != 1:
            raise ValueError("%s : le texte tient sur une ligne : %s" % (where, lines[1]))
        t, at, held = blank(lines[0], where)
        return {**t, "at": at, "parts": held}
    said, qs = [], []
    for line in lines:
        ask = re.match(r"^(?:问：|★ )(.+)$", line)
        who = re.match(r"^(男|女)：(.+)$", line)
        if ask:
            qs.append({"q": exos.split_text(ask.group(1), where)})
        elif line.startswith("> "):
            if not qs or "opts" in qs[-1]:
                raise ValueError("%s : des réponses sans question : %s" % (where, line))
            qs[-1].update(opts=options(line, where), ans=0)
        elif who:
            said.append({"s": who.group(1), **exos.split_text(who.group(2), where)})
        elif part[0] == "t":
            raise ValueError("%s : qui parle ? 男： ou 女： : %s" % (where, line))
        else:
            said.append(exos.split_text(line, where))
    if not said or not qs or any("opts" not in q for q in qs):
        raise ValueError("%s : il faut un texte, une question et ses réponses" % where)
    one = part in ("t1", "t2", "t3", "r3")
    if len(qs) != 1 and one:
        raise ValueError("%s : une seule question" % where)
    body = {"dia": said} if part in ("t1", "t2") else {"t": said[0]} if part[0] == "t" else {"txt": said[0]}
    if part in ("t3", "t4"):
        body = {"s": said[0].get("s"), "t": {k: v for k, v in said[0].items() if k != "s"}}
    if part not in ("t1", "t2") and len(said) != 1:
        raise ValueError("%s : un texte sur une ligne" % where)
    return {**body, **(qs[0] if one else {"qs": qs})}


def read_batch(path):
    out, part, lines, name = [], None, [], os.path.basename(path)

    def close():
        if lines:
            out.append((part, parse(part, [x for _, x in lines], "%s, ligne %d" % (name, lines[0][0]))))
            lines.clear()
    for n, raw in enumerate(open(path, encoding="utf-8-sig"), 1):
        line = raw.strip()
        if line.startswith("##") or not line:
            close()
            if line:
                part = line[2:].strip()
                if part not in PARTS:
                    raise ValueError("%s, ligne %d : « %s » : ## %s" % (name, n, line, ", ## ".join(PARTS)))
        elif not line.startswith("#"):
            if part is None:
                raise ValueError("%s, ligne %d : « ## partie » manque" % (name, n))
            lines.append((n, line))
    close()
    return out


def body(it):
    """What tells an exercise from another: its first text."""
    if "items" in it:
        return it["items"][0]["zh"]
    return it["dia"][0]["zh"] if "dia" in it else (it.get("t") or it.get("txt") or it)["zh"]


def same(old, it):
    return body(old) == body(it)


def problems(data):
    out, known, met = [], oral.level_words(), {}
    for part, it, bad in oral.walk(data, PARTS, out):
        if body(it) in met:
            bad("même texte que %s" % met[body(it)])
        met[body(it)] = it["id"]
        for q in it.get("qs", [it] if "q" in it else []):
            zh = [o["zh"] for o in q.get("opts", [])]
            if len(zh) != 4 or len(set(zh)) != 4 or q.get("ans") not in (0, 1, 2, 3):
                bad("il faut quatre réponses différentes, dont la bonne : %s" % q.get("q", {}).get("zh"))
        if part in ("t1", "t2"):
            want = 2 if part == "t1" else 4
            if len(it["dia"]) != want or any(a["s"] == b["s"] for a, b in zip(it["dia"], it["dia"][1:])):
                bad("il faut %d répliques, 男 et 女 tour à tour" % want)
        if part in ("t3", "t4") and it.get("s") not in ("男", "女"):
            bad("qui parle ? 男： ou 女：")
        if part in ("t4", "r4") and len(it["qs"]) not in (2, 3):
            bad("il faut deux ou trois questions")
        if part in ("r1", "r2"):
            if len(it["mots"]) != 5 or sorted(x["mot"] for x in it["items"]) != sorted(it["mots"]):
                bad("il faut cinq mots, chacun dans une phrase")
            for x in it["items"]:
                if x["zh"][x["at"]:x["at"] + len(x["mot"])] != x["mot"]:
                    bad("le mot n'est pas à sa place : %s" % x["zh"])
                if part == "r2" and not re.match(r"^A：.+\nB：.+$", x["zh"]):
                    bad("un dialogue A puis B : %s" % x["zh"])
            odd = [m for m in it["mots"] if m not in known]
            if odd:
                bad("mots hors des listes 1 à 4 : %s" % " ".join(odd))
        if part == "r5":
            if len(it["parts"]) not in (3, 4) or len(set(it["parts"])) != len(it["parts"]):
                bad("il faut trois ou quatre phrases à replacer")
            for at, p in zip(it["at"], it["parts"]):
                if it["zh"][at:at + len(p)] != p:
                    bad("la phrase n'est pas à sa place : %s" % p)
    return out


if __name__ == "__main__":
    sys.exit(oral.cli(sys.modules[__name__], sys.argv[1:]))
