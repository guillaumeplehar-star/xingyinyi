# -*- coding: utf-8 -*-
"""Écoute et lecture du HSK 4 (3.0) : exos/exam4.json, lu par l'appli (onglet HSK).

    py outils\\exam4.py verifier              contrôle exos/exam4.json
    py outils\\exam4.py ajouter <lot.txt>     ajoute un lot rédigé (format ci-dessous), avec son pinyin
    py outils\\exam4.py completer             remplit le pinyin qui manque (après une correction à la main)
    py outils\\exam4.py sujets                compose les sujets de l'examen sur papier qui manquent (SUJETS)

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

Un sujet (« sujet ») : les exercices d'un examen sur papier, {id, t1…r5 (de ce fichier), phr, txt (ecrit4.json), rep, img, ask
(oral4.json), garde : 1 (ses questions ne sortent dans aucun exercice avant qu'il soit passé)}. Un sujet composé ne change plus :
son cahier est peut-être imprimé.

Contrôles : caractères du HSK 3.0, niveaux 1 à 4, nombre de répliques, de questions et de réponses, réponses différentes, mots
des niveaux 1 à 4 qui ne vont que dans une phrase, texte en double, pinyin et traductions, sujets (nombre de questions de
l'examen, aucune en commun). Code 1 s'il y a un problème.
"""
import io
import json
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
# a paper: how many questions each of its exercises has, part by part
SIZES = {"t1": [1] * 7, "t2": [1] * 7, "t3": [1] * 5, "t4": [2, 2, 2, 2, 2, 3], "r1": [5], "r2": [5], "r3": [1] * 8, "r4": [2, 2, 3], "r5": [3, 4]}
OTHERS = {"phr": ("ecrit4", 5), "txt": ("ecrit4", 1), "rep": ("oral4", 2), "img": ("oral4", 1), "ask": ("oral4", 2)}
# the papers: their writing and their speaking, chosen by hand (no subject twice); the rest by composing
SUJETS = {
    "sujet-1": {"phr": "lifa duche gangqin shangxin tuichi", "txt": "quartier", "rep": "001 009", "img": "parc", "ask": "002 003"},
    "sujet-2": {"phr": "paidui dazhen ditu jidong shoushi", "txt": "achat", "rep": "002 012", "img": "gare", "ask": "006 012"},
    "sujet-3": {"phr": "jiayouzhan qiao xingli haixiu yanchu", "txt": "aide", "rep": "014 018", "img": "demenagement", "ask": "013 017", "garde": 1},
    "sujet-4": {"phr": "kesou yaoshi jingzi chijing xiuli", "txt": "projet", "rep": "016 019", "img": "restaurant", "ask": "018 020", "garde": 1},
    "sujet-5": {"phr": "ca bao reng biye mianshi", "txt": "malade", "rep": "003 004", "img": "anniversaire", "ask": "004 008", "garde": 1},
    "sujet-6": {"phr": "kun la ganbei sanbu pingpang", "txt": "weekend", "rep": "005 006", "img": "cuisine", "ask": "005 007", "garde": 1},
}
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
                   "国家的话": "guo2jia1 de5 hua4", "丢了一样": "diu1 le5 yi2 yang4", "另一样": "ling4 yi2 yang4", "多得两件": "duo1 de2 liang3 jian4",
                   "去还一本": "qu4 huan2 yi4 ben3", "画展": "hua4zhan3", "游泳馆": "you2yong3guan3", "带上学生": "dai4 shang4 xue2sheng5", "学生证": "xue2sheng5zheng4",
                   "用不着": "yong4 bu5 zhao2", "看着手机": "kan4 zhe5 shou3ji1", "养不活": "yang3 bu5 huo2", "办公楼": "ban4gong1lou2", "来回": "lai2hui2",
                   "讲讲": "jiang3jiang5", "远远的": "yuan3yuan3 de5", "问问朋友": "wen4wen5 peng2you5"})
oral.WORDS.update({"周一": "zhou1yi1", "周二": "zhou1'er4", "周三": "zhou1san1", "周四": "zhou1si4", "周五": "zhou1wu3", "周六": "zhou1liu4",
                   "周日": "zhou1ri4", "带上": "dai4shang5", "前台": "qian2tai2", "小票": "xiao3piao4", "剩下": "sheng4xia5", "倒是": "dao4shi4",
                   "拿去": "na2qu5", "运动鞋": "yun4dong4xie2", "雨伞": "yu3san3", "大一号": "da4 yi2 hao4", "搬不动": "ban1bu5dong4",
                   "找到了": "zhao3dao4 le5", "说法语": "shuo1 fa3yu3", "弹得": "tan2 de5", "弹钢琴": "tan2 gang1qin2", "上不了": "shang4bu5liao3",
                   "放不下": "fang4bu5xia4", "容易脏": "rong2yi4 zang1", "跟着": "gen1zhe5", "左转": "zuo3zhuan3", "右转": "you4zhuan3"})
oral.PROPER.update({"小张": "Xiǎo Zhāng", "老张": "Lǎo Zhāng", "小林": "Xiǎo Lín", "东方宾馆": "Dōngfāng bīnguǎn", "东北": "Dōngběi", "南京": "Nánjīng",
                    "李明": "Lǐ Míng", "张明": "Zhāng Míng", "王明": "Wáng Míng", "美国": "Měiguó", "小刚": "Xiǎo Gāng", "小红": "Xiǎo Hóng", "小月": "Xiǎo Yuè", "老李": "Lǎo Lǐ", "李老师": "Lǐ lǎoshī", "人民公园": "Rénmín gōngyuán", "马克": "Mǎkè", "云南": "Yúnnán", "老王": "Lǎo Wáng"})
oral.FIX += [("小吃不好吃", "bu hǎochī", "bù hǎochī"), ("她还是运动员", "háishi", "hái shì"), ("理想就是", "jiùshì", "jiù shì"), ("简单，就是", "jiùshì", "jiù shì"), ("洗过菜", "xǐ guò cài", "xǐ guo cài"), ("养过花", "yǎng guò huā", "yǎng guo huā"), ("吸过烟", "xī guò yān", "xī guo yān"), ("姓张", "xìng zhāng", "xìng Zhāng"), ("学生证", "xuésheng zhèng", "xuéshengzhèng"), ("打过去", "dǎ guòqù", "dǎ guòqu")]


def load():
    return oral.load(FILE, PARTS + ["sujet"])


def dump(data):
    oral.dump(data, FILE, PARTS + ["sujet"])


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


def count(it):
    """How many questions an exercise has."""
    return len(it.get("qs") or it.get("items") or it.get("parts") or [0])


def compose(data):
    """The papers of SUJETS that data has not: their exercises, the first ones no paper has, in the order of the file."""
    done = []
    for sid, S in SUJETS.items():
        if any(x["id"] == sid for x in data["sujet"]):
            continue
        it = {"id": sid}
        for k, sizes in SIZES.items():
            used = {i for x in data["sujet"] for i in x[k]}
            free, it[k] = [x for x in data[k] if x["id"] not in used], []
            for n in sizes:
                x = next((x for x in free if count(x) == n), None)
                if x is None:
                    raise ValueError("%s : plus assez d'exercices de %s" % (sid, k))
                free.remove(x)
                it[k].append(x["id"])
        for k in OTHERS:
            it[k] = ["%s-%s" % (k, x) for x in S[k].split()]
        if S.get("garde"):
            it["garde"] = 1
        data["sujet"].append(it)
        done.append(sid)
    return done


def paper_problems(data, out):
    """The papers: the exam's number of questions, exercises that exist, none in two papers."""
    files = {f: json.load(io.open(os.path.join(REPO, "exos", f + ".json"), encoding="utf-8")) for f, _ in OTHERS.values()}
    met = {}
    for S in data.get("sujet", []):
        for k, sizes in SIZES.items():
            by = {x["id"]: x for x in data[k]}
            got = [count(by[i]) if i in by else 0 for i in S.get(k, [])]
            if got != sizes:
                out.append("%s : %s : %s questions au lieu de %s" % (S["id"], k, got, sizes))
        for k, (f, n) in OTHERS.items():
            ids = {x["id"] for x in files[f][k]}
            if len(S.get(k, [])) != n or any(i not in ids for i in S.get(k, [])):
                out.append("%s : %s : il en faut %d de %s.json" % (S["id"], k, n, f))
        for k in list(SIZES) + list(OTHERS):
            for i in S.get(k, []):
                if i in met:
                    out.append("%s : %s est déjà dans %s" % (S["id"], i, met[i]))
                met[i] = S["id"]


def problems(data):
    out, known, met = [], oral.level_words(), {}
    paper_problems(data, out)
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
    if sys.argv[1:] == ["sujets"]:
        papers = load()
        print("sujets composés : %s" % (", ".join(compose(papers)) or "aucun ne manque"))
        dump(papers)
        sys.argv[1:] = ["verifier"]
    sys.exit(oral.cli(sys.modules[__name__], sys.argv[1:]))
