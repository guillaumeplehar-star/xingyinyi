# -*- coding: utf-8 -*-
"""Exercices d'oral du HSK 4 (3.0) et conversations : exos/oral4.json, lu par l'appli (onglet HSK).

    py outils\\oral.py verifier              contrôle exos/oral4.json
    py outils\\oral.py ajouter <lot.txt>     ajoute un lot rédigé (format ci-dessous), avec son pinyin
    py outils\\oral.py completer             remplit le pinyin qui manque (après une correction à la main)
    py outils\\scenes.py                     dessine les images (à relancer après l'ajout d'une image)

ajouter et completer demandent pypinyin (py -m pip install pypinyin). Les parties : rep (听后复述 : un texte entendu, à
redire), img (看图说话 : une image à décrire), ask (回答问题 : une question), dia (une conversation). Un bloc par exercice, de
son « ## » au suivant ; chaque texte est suivi de « | » et de sa traduction ; une ligne qui commence par un seul « # » est
ignorée. Une image ou une conversation de même id remplace l'ancienne.

    ## rep
    上个周末，我和朋友去爬山。… | Le week-end dernier…

    ## ask
    你最喜欢哪个季节？为什么？ | Quelle saison préfères-tu ? Pourquoi ?
    plan : La saison / Le temps qu’il fait / Ce que tu fais        (les idées de la réponse)
    = 我最喜欢秋天。 | Je préfère l’automne.                        (la réponse modèle, une ligne par phrase)

    ## img pluie                                                    (id : le nom de la scène dans outils/scenes.py)
    nom : À l’arrêt de bus
    mots : 下雨 雨伞 等
    plan : … / …
    = … | …

    ## dia hotel 女                                                 (l'autre personne : 女 ou 男)
    nom : À l’hôtel
    zh : 在宾馆
    qui : Tu arrives dans un hôtel ; l’autre est la réceptionniste.
    but : Prendre ta chambre, puis régler un problème.
    女：您好！请问您订房间了吗？ | Bonjour ! Avez-vous réservé ?
    > Dis que tu as réservé sur Internet.                           (à l'élève : ce qu'il doit dire)
    = 我在网上订了一个房间。 | J’ai réservé une chambre sur Internet. (des réponses possibles, la première d'abord)
    > Dis que tu n’as pas réservé.                                  (un autre choix pour la même réplique)
    = 我没订，还有房间吗？ | Je n’ai pas réservé, reste-t-il une chambre ?
    + 女：有，请您选一间。 | Oui, choisissez.                        (ce que l'autre répond à ce choix seulement)
    女：请把护照给我看一下。 | Montrez-moi votre passeport.          (la suite, après tous les choix)

Contrôles : caractères du HSK 3.0, niveaux 1 à 4, et du HSK 1 à 3 (2.0) seulement (plus EXTRA), rubriques présentes,
conversation qui commence et finit par l'autre personne, pinyin et traductions présents, images dessinées.
Sortie : une ligne par problème ; code 1 s'il y en a.
"""
import io
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILE = os.path.join(REPO, "exos", "oral4.json")
sys.path.insert(0, HERE)
import exos  # noqa: E402
import pinyin_auto  # noqa: E402

PARTS = ["rep", "img", "ask", "dia"]
EXTRA = set("王圣诞")                               # 王奶奶 ; 圣诞节, Noël
LISTS = ["hsk1", "hsk2", "hsk3", "hsk30-1", "hsk30-2", "hsk30-3", "hsk30-4"]
ID = re.compile(r"^[a-z0-9-]+$")
# words the lists don't have (numeric pinyin), proper names, and what the automatic pinyin gets wrong: (in the sentence,
# wrong, right)
WORDS = {"受不了": "shou4bu5liao3", "睡不着": "shui4bu5zhao2", "吃不下": "chi1bu5xia4", "听不懂": "ting1bu5dong3", "找不到": "zhao3bu5dao4", "打不开": "da3bu5kai1",
         "搬不完": "ban1bu5wan2", "要不要": "yao4 bu5 yao4", "能不能": "neng2 bu5 neng2", "可不可以": "ke3 bu5 ke3yi3", "好不好": "hao3 bu5 hao3", "有没有": "you3 mei5 you3",
         "难不难": "nan2 bu5 nan2", "远不远": "yuan3 bu5 yuan3", "多长时间": "duo1 chang2 shi2jian1", "一路平安": "yi2lu4 ping2'an1", "哪里哪里": "na3li5 na3li5",
         "差不多": "cha4bu5duo1", "地上": "di4shang5", "各地": "ge4di4", "当地": "dang1di4", "海边": "hai3bian1", "海鲜": "hai3xian1", "名言": "ming2yan2", "早饭": "zao3fan4",
         "房租": "fang2zu1", "房费": "fang2fei4", "水电费": "shui3dian4fei4", "家人": "jia1ren2", "笔记": "bi3ji4", "课本": "ke4ben3", "满头大汗": "man3tou2 da4han4",
         "新建": "xin1jian4", "有关系": "you3 guan1xi5", "从小事": "cong2 xiao3shi4", "说的话": "shuo1 de5 hua4", "有时间": "you3 shi2jian1", "下次要": "xia4 ci4 yao4", "最好吃": "zui4 hao3chi1", "都会": "dou1 hui4", "有时候": "you3 shi2hou5", "好处": "hao3chu4", "坏处": "huai4chu4", "十分钟": "shi2 fen1zhong1", "房子": "fang2zi5", "饭馆": "fan4guan3", "小学": "xiao3xue2", "小时候": "xiao3shi2hou5", "这样": "zhe4yang4", "那样": "na4yang4", "怎样": "zen3yang4", "以后": "yi3hou4", "女孩儿": "nü3hai2r5", "男孩儿": "nan2hai2r5", "女人": "nü3ren2", "人们": "ren2men5", "样子": "yang4zi5", "鞋子": "xie2zi5", "肚子": "du4zi5", "箱子": "xiang1zi5", "睡觉": "shui4jiao4", "不客气": "bu2 ke4qi5", "不好意思": "bu4 hao3yi4si5", "聊聊天儿": "liao2liao5tian1r5", "为什么": "wei4shen2me5", "看一看": "kan4 yi5 kan4", "一到": "yi2 dao4", "越来越": "yue4 lai2 yue4", "睡不好": "shui4 bu5 hao3", "火车站": "huo3che1zhan4", "火车票": "huo3che1piao4", "地铁站": "di4tie3zhan4", "咖啡店": "ka1fei1dian4", "健身房": "jian4shen1fang2",
         "远亲": "yuan3qin1", "近邻": "jin4lin2", "大学": "da4xue2", "外语": "wai4yu3", "父母": "fu4mu3", "好用": "hao3yong4", "电费": "dian4fei4", "树叶": "shu4ye4",
         "山水": "shan1shui3", "美食": "mei3shi2", "小吃": "xiao3chi1", "老城": "lao3cheng2", "不见": "bu2jian4", "天气预报": "tian1qi4 yu4bao4", "行李箱": "xing2li5xiang1"}
PROPER = {"上海": "Shànghǎi", "西安": "Xī'ān", "长城": "Chángchéng", "圣诞节": "Shèngdànjié", "王奶奶": "Wáng nǎinai", "小李": "Xiǎo Lǐ", "小王": "Xiǎo Wáng", "微信": "Wēixìn", "法语": "Fǎyǔ", "法国人": "Fǎguórén", "中国人": "Zhōngguórén"}
FIX = [("数学不好", "bu hǎo", "bù hǎo"), ("得去", " de qù", " děi qù"), ("尝尝", "cháng cháng", "chángchang"), ("问问", "wèn wen", "wènwen"), ("说说", "huō shuo", "huōshuo"), ("同事过去", "guòqù", "guòqu"),
       ("请一天假", "tiān jiǎ", "tiān jià"), ("搬过家", "bān guò", "bān guo"),
       ("运动过", "yùndòng guò", "yùndòng guo"), ("喂，", "Wèi,", "Wéi,"), ("嗯，", "N,", "Ǹg,"), ("……", "… …", "…"), ("两千四", "liǎng qiānsì", "liǎngqiān sì")]


def level_chars():
    """The characters of the words of the levels 1 to 4 (decks/)."""
    out = set(EXTRA)
    for name in LISTS:
        for line in io.open(os.path.join(REPO, "decks", name + ".tsv"), encoding="utf-8"):
            if line.strip() and not line.startswith(("#", "hanzi\t")):
                out |= set(c for c in line.split("\t")[0] if exos.HAN.match(c))
    return out


def load():
    data = json.load(io.open(FILE, encoding="utf-8")) if os.path.exists(FILE) else {"v": 1}
    for k in PARTS:
        data.setdefault(k, [])
    return data


def dump(data):
    # one exercise per line: a change shows as one line in git
    lists = []
    for k in PARTS:
        rows = ["  " + json.dumps(it, ensure_ascii=False, separators=(",", ":")) for it in data[k]]
        lists.append(' "%s": [' % k + ("\n" + ",\n".join(rows) + "\n " if rows else "") + "]")
    io.open(FILE, "w", encoding="utf-8", newline="\n").write('{"v": %d,\n' % data.get("v", 1) + ",\n".join(lists) + "\n}\n")


def texts(it):
    """Every text of an exercise: dicts with zh, py, fr."""
    if isinstance(it, dict):
        if "fr" in it and "zh" in it:
            yield it
        for v in it.values():
            yield from texts(v)
    elif isinstance(it, list):
        for v in it:
            yield from texts(v)


MARKS = "\u0304\u0301\u030c\u0300"   # the tones 1 to 4


def numeric(py, count, syllables):
    """'shēnghuó' (2 characters) -> ['sheng1', 'huo2']: the numeric syllables of a word, a space kept before the one after it."""
    out = []
    for w, word in enumerate(py.split()):
        for p, part in enumerate(re.split("['’]", word)):
            part = unicodedata.normalize("NFD", part.lower())
            plain, tones = "", []                   # the letters, the tone carried by each
            for c in part:
                if c in MARKS:
                    tones[-1] = MARKS.index(c) + 1
                elif c == "\u0308":
                    plain = plain[:-1] + "v"
                else:
                    plain, tones = plain + c, tones + [0]
            best = {0: []}
            for i in range(len(plain)):
                for j in range(i + 1, min(len(plain), i + 6) + 1):
                    if i in best and (plain[i:j] in syllables or (plain[i:j] == "r" and i)) and (j not in best or len(best[i]) + 1 < len(best[j])):
                        best[j] = best[i] + [(i, j)]
            for k, (i, j) in enumerate(best.get(len(plain), [])):
                out.append((" " if w and not p and not k else "") + plain[i:j] + str(max(tones[i:j]) or 5))
    return out if len(out) == count else None


def lexicon():
    """The lexicon of exos.py, and the words of the levels 1 to 4 with their pinyin."""
    lex = dict(exos.lexicon())
    syllables = set(io.open(os.path.join(HERE, "syllabes.txt"), encoding="utf-8").read().split())
    for name in LISTS + ["hsk4"]:
        for line in io.open(os.path.join(REPO, "decks", name + ".tsv"), encoding="utf-8"):
            c = line.rstrip("\r\n").split("\t")
            if not line.startswith("#") and len(c) > 2 and c[2].strip() and 2 <= len(c[0]) <= 4 and all(exos.HAN.match(x) for x in c[0]) and c[0] not in lex:
                syl = numeric(c[1], len(c[0]), syllables)
                if syl:
                    lex[c[0]] = syl
    for w, p in WORDS.items():
        lex[w] = pinyin_auto.numeric_syllables(p)
    for w, p in PROPER.items():
        lex[w] = ["x5"] * len(w)                    # (its pinyin is PROPER's)
    pinyin_auto.PROPER.update(PROPER)
    return lex


def fill(it, lex):
    n = 0
    for t in texts(it):
        if not t.get("py"):
            py = exos.pinyin_of(t["zh"], lex)
            for zh, bad, good in FIX:
                if zh in t["zh"]:
                    py = py.replace(bad, good)
            py = re.sub("«[ \u00a0\u202f]+(.)", lambda m: "« " + m.group(1).upper(), py)
            t["py"] = py
            n += 1
    return n


def read_batch(path):
    out, cur = [], None
    for num, raw in enumerate(io.open(path, encoding="utf-8-sig"), 1):
        line, where = raw.strip(), "ligne %d" % num
        if line.startswith("##"):
            w = line[2:].split()
            part = w[0] if w else ""
            if part not in PARTS or (part == "dia" and (len(w) != 3 or w[2] not in "女男" or not ID.match(w[1]))) or (part == "img" and (len(w) != 2 or not ID.match(w[1]))) or (part in ("rep", "ask") and len(w) != 1):
                raise ValueError("%s : « %s » : ## rep, ## ask, ## img <id> ou ## dia <id> 女|男" % (where, line))
            cur = {"part": part, "it": {}}
            if part in ("img", "dia"):
                cur["it"]["id"] = "%s-%s" % (part, w[1])
            if part == "dia":
                cur["it"].update(nom="", zh="", qui="", but="", s=w[2], tours=[])
            out.append(cur)
            continue
        if not line or line.startswith("#"):
            continue
        if cur is None:
            raise ValueError("%s : « ## partie » manque avant le premier exercice" % where)
        part, it = cur["part"], cur["it"]
        key = re.match(r"^(nom|zh|qui|but|mots|plan) : (.+)$", line)
        if key:
            v = key.group(2).strip()
            it[key.group(1)] = v.split() if key.group(1) == "mots" else [x.strip() for x in v.split(" / ")] if key.group(1) == "plan" else v
        elif part == "rep":
            it["t"] = exos.split_text(line, where)
        elif part in ("ask", "img"):
            if line.startswith("= "):
                it.setdefault("m", []).append(exos.split_text(line[2:], where))
            elif part == "ask":
                it["q"] = exos.split_text(line, where)
            else:
                raise ValueError("%s : %s" % (where, line))
        else:
            tours, said = it["tours"], re.match(r"^(女|男)：(.+)$", line)
            if said:
                if said.group(1) != it["s"]:
                    raise ValueError("%s : l'autre personne est « %s »" % (where, it["s"]))
                tours.append(exos.split_text(said.group(2), where))
                continue
            if line.startswith("> "):
                if not tours or "o" not in tours[-1]:
                    tours.append({"o": []})
                tours[-1]["o"].append({"cue": line[2:].strip(), "r": []})
                continue
            opt = tours[-1]["o"][-1] if tours and "o" in tours[-1] else None
            m = re.match(r"^\+ %s：(.+)$" % it["s"], line)
            if opt is None or not (line.startswith("= ") or m):
                raise ValueError("%s : %s" % (where, line))
            if m:
                opt.setdefault("then", []).append(exos.split_text(m.group(1), where))
            else:
                opt["r"].append(exos.split_text(line[2:], where))
    return [(c["part"], c["it"]) for c in out]


def problems(data):
    chars, out, seen = level_chars(), [], set()

    def bad(it, msg):
        out.append("%s : %s" % (it.get("id", "?"), msg))
    for part in PARTS:
        for it in data[part]:
            iid = it.get("id", "")
            if not iid.startswith(part + "-") or iid in seen:
                bad(it, "identifiant manquant, en double ou d'une autre partie")
            seen.add(iid)
            for t in texts(it):
                odd = "".join(sorted({c for c in t["zh"] if exos.HAN.match(c) and c not in chars}))
                if odd:
                    bad(it, "caractères hors des niveaux 1 à 4 : %s (%s)" % (odd, t["zh"]))
                if not t.get("fr"):
                    bad(it, "traduction manquante : %s" % t["zh"])
                if not t.get("py"):
                    bad(it, "pinyin manquant : %s" % t["zh"])
            if part == "rep" and not it.get("t"):
                bad(it, "texte manquant")
            if part in ("ask", "img") and (len(it.get("plan", [])) < 3 or len(it.get("m", [])) < 5):
                bad(it, "il faut un plan (trois idées) et une réponse modèle (cinq phrases)")
            if part == "ask" and not it.get("q"):
                bad(it, "question manquante")
            if part == "img":
                if not it.get("nom") or not it.get("mots"):
                    bad(it, "« nom » ou « mots » manque")
                odd = "".join(sorted({c for c in "".join(it.get("mots", [])) if c not in chars}))
                if odd:
                    bad(it, "mots hors des niveaux 1 à 4 : %s" % odd)
                if not it.get("svg"):
                    bad(it, "image pas encore dessinée (py outils\\scenes.py)")
            if part == "dia":
                tours = it.get("tours", [])
                for k in ("nom", "zh", "qui", "but"):
                    if not it.get(k):
                        bad(it, "« %s » manque" % k)
                if not tours or "o" in tours[0] or "o" in tours[-1]:
                    bad(it, "la conversation commence et finit par l'autre personne")
                if sum(1 for t in tours if "o" in t) < 5:
                    bad(it, "il faut au moins cinq réponses de l'élève")
                for t in tours:
                    for o in t.get("o", []):
                        if not o.get("cue") or not o.get("r"):
                            bad(it, "un choix sans consigne ou sans réponse possible")
    return out


def cmd_verifier():
    data = load()
    out = problems(data)
    for line in out:
        print(line)
    print("%s : %s ; %s" % (os.path.relpath(FILE, REPO), ", ".join("%s %d" % (k, len(data[k])) for k in PARTS),
                            "aucun problème" if not out else "%d problème(s)" % len(out)))
    return 1 if out else 0


def cmd_ajouter(path):
    import scenes
    data, lex, n = load(), lexicon(), 0
    for part, it in read_batch(path):
        if part in ("rep", "ask"):
            nums = [int(x["id"][4:]) for x in data[part]]
            it = {"id": "%s-%03d" % (part, max(nums, default=0) + 1), **it}
        fill(it, lex)
        if part == "img" and it["id"][4:] in scenes.SCENES:
            it["svg"] = scenes.svg(it["id"][4:])
        at = next((i for i, x in enumerate(data[part]) if x["id"] == it["id"]), None)
        if at is None:
            data[part].append(it)
        else:
            data[part][at] = it
        n += 1
    out = problems(data)
    for line in out:
        print(line)
    if out:
        print("rien n'est écrit : corrige le lot, puis relance")
        return 1
    dump(data)
    print("%s : %d exercice(s) ajouté(s) ou remplacé(s)" % (os.path.relpath(FILE, REPO), n))
    return 0


def cmd_completer():
    data, lex = load(), lexicon()
    n = sum(fill(it, lex) for k in PARTS for it in data[k])
    dump(data)
    print("pinyin rempli : %d texte(s)" % n)
    return cmd_verifier()


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["verifier"]:
        sys.exit(cmd_verifier())
    if args[:1] == ["ajouter"] and len(args) == 2:
        sys.exit(cmd_ajouter(args[1]))
    if args == ["completer"]:
        sys.exit(cmd_completer())
    print(__doc__)
    sys.exit(2)
