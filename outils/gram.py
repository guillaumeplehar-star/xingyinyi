# -*- coding: utf-8 -*-
"""Fiches de grammaire du HSK 4 (3.0) : exos/gram4.json, lu par l'appli (onglet HSK).

    py outils\\gram.py verifier              contrôle exos/gram4.json
    py outils\\gram.py ajouter <lot.txt>     ajoute un lot rédigé (format ci-dessous), avec son pinyin
    py outils\\gram.py completer             remplit le pinyin qui manque (après une correction à la main)

ajouter et completer demandent pypinyin. Les parties : gram (une fiche), gq (choisir le mot), gs (construire la phrase). Une
fiche de même id remplace l'ancienne ; ses questions s'ajoutent (une question de même phrase remplace l'ancienne).

    ## fiche jishi                          (comme les fiches de outils/exos.py, plus « groupe » et « points »)
    groupe : relier                         (un des groupes de GROUPS)
    tag : 即使……，也……
    nom : Même si : 即使, 就是
    points : 即使……，也…… ; 就是……，也……   (les points du programme officiel qu'elle couvre, écrits comme dans POINTS)
    schéma : *即使 (même si) / 下雨， / 我 (sujet) / *也 (quand même) / 去 | Même s’il pleut, j’irai.
    Un paragraphe d'explication ; **gras** ; une ligne vide entre deux paragraphes.
    例 即使很晚，他也要写完作业。 | Même s’il est tard, il finit ses devoirs.
    × 即使下雨，我去。 → 即使下雨，我也去。 | 即使 appelle 也.

    ## gq jishi                             (le mot juste entre （ ）, puis les mots faux ; la traduction guide le choix)
    （即使）你不说，我也知道。 | Même si tu ne le dis pas, je le sais. | 因为 既然 为了

    ## gs jishi                             (les blocs dans le bon ordre ; « ou » : un autre ordre juste, tous ceux qui existent :
                                            sujet avant ou après la conjonction, dans la première ou la seconde partie, moment
                                            avant ou après le sujet, thème en tête)
    即使 / 很累， / 她 / 也 / 坚持锻炼。 | Même fatiguée, elle continue à faire du sport.
    ou 她即使很累，也坚持锻炼。

Contrôles : caractères du HSK 3.0, niveaux 1 à 4, rubriques, quatre questions de chaque sorte au moins par fiche, un seul mot
juste, blocs qui redonnent la phrase, pinyin et traductions, et tous les points de grammaire du programme du HSK 4 (POINTS)
dans une fiche au moins. Code 1 s'il y a un problème.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILE = os.path.join(REPO, "exos", "gram4.json")
sys.path.insert(0, HERE)
import ecrit  # noqa: E402, F401 (its words for the pinyin)
import exos  # noqa: E402
import oral  # noqa: E402

PARTS = ["gram", "gq", "gs"]
GROUPS = ["relier", "phrase", "verbe", "adv", "prep", "nombre", "oral"]   # (their names: GRAM_GROUPS in index.html)
# the grammar of the level 4 in the syllabus (HSK 考试大纲, November 2025, pages 392 to 394), in its order
POINTS = """敢 ; 各 ; 各位 ; 各种 ; 任何 ; 此 ; 打 ; 袋 ; 棵 ; 台 ; 幅 ; 脸、手、盒、屋子、桌子 ; 场 ; 顿 ; 趟 ; 十分 ; 更加 ; 稍 ; 稍微 ; 尤其 ; 多么 ; 共 ; 全 ; 光 ; 仅 ; 仅仅 ; 至少 ;
按时 ; 从来 ; 赶紧 ; 赶快 ; 已 ; 忽然 ; 将 ; 将要 ; 从 ; 本来 ; 重新 ; 往往 ; 偶尔 ; 再次 ; 老 ; 故意 ; 互相 ; 相互 ; 却 ; 也许 ; 恐怕 ; 才4 ; 就5 ; 并1 ; 还4 ; 竟然 ; 究竟 ; 正好 ; 到底 ; 难道 ;
千万 ; 确实 ; 只好 ; 差（一）点儿 ; 自 ; 当 ; 由1 ; 随着 ; 等1 ; 将（介词） ; 由2 ; 叫 ; 让 ; 由于1 ; 对于 ; 与1 ; 作为 ; 按 ; 按照 ; 并2 ; 而1 ; 与2 ; 此外 ; 而2 ; 既然 ; 甚至 ; 不过 ; 并且 ;
不光 ; 不仅 ; 另外 ; 要是 ; 因此 ; 由于2 ; 加上 ; 等2 ; 者 ; 之 ; 就是 ; 啊 ; 嗯 ; 数词+形容词+量词 ; 一A一B ; 无A无B ; 有A有B ; 来得及/来不及 ; 有的是 ; 说不定 ; 不怎么 ; 就是说/这就是说 ;
一+量词+比+一+量词 ; 在……方面 ; 够……的 ; 拿……来说 ; 再也不/没…… ; 怎么都/也+不/没…… ; 为了……而…… ; 动词+一X是一X ; （没）有什么（好）X的 ; X是X，Y是Y ; X也得X，不X也得X ; X就是了 ; 还X呢 ;
你X你的吧 ; 让/叫你X你就X ; 说什么/怎么（着）也得X ; X就X（点儿）吧 ; X是X ; 形容词/心理动词+死了/厉害 ; 动词+得/不+了 ; 难道……吗？ ; 由疑问代词构成的反问句 ;
主语+把+宾语+动词（+一/了）+动词 ; 主语+把+宾语+动词+了 ; 主语+把+宾语+动词+动量补语/时量补语 ; 主语+把+宾语+状语+动词 ; 主语+叫/让+宾语+动词+其他成分 ;
主语+表扬/批评+宾语1+动词+宾语2 ; 主语+收/选+宾语1+做/当/为+宾语2 ; 主语+使/让+人称代词+动词短语 ; A不如B（+形容词） ; 跟……相比 ; 用双重否定表示强调 ;
不是……，而是…… ; 既……，又/也…… ; 一方面……，另一方面…… ; 首先……，其次…… ; 首先……，然后…… ; ……，于是…… ; ……，甚至…… ; 不仅/不光……，还/而且…… ; ……，并且…… ;
连……也/都……，……更…… ; 不是……，就是…… ; 尽管……，但是/可是…… ; ……，然而…… ; ……，不过…… ; ……X是X，就是/不过…… ; ……，否则…… ; 要是……，就…… ; 要是……，（就）……，否则…… ;
不管……，都/也…… ; 无论……，都/也…… ; 既然……，就…… ; （由于）……，因此…… ; ……，好…… ; 即使……，也…… ; 就是……，也…… ; 无标记的紧缩复句 ; 不……也…… ;
数词+来+量词 ; 用“大约、左右、前后”表示概数 ; 小数、分数、百分数、倍数的表示法"""
POINTS = [p.strip() for p in POINTS.replace("\n", " ").split(" ; ")]
END = "。？！"
oral.WORDS.update({"你得早": "ni3 dei3 zao3", "得重新": "dei3 chong2xin1", "得回": "dei3 hui2", "好听清楚": "hao3 ting1 qing1chu5", "一生气": "yi4 sheng1qi4", "作文": "zuo4wen2",
                   "同学们": "tong2xue2men5", "同事们": "tong2shi4men5", "班长": "ban1zhang3", "他的话": "ta1 de5 hua4", "医生的话": "yi1sheng1 de5 hua4", "不如你": "bu4ru2 ni3",
                   "不得不": "bu4de2bu4", "赶不上": "gan3 bu5 shang4", "到底": "dao4di3", "说不定": "shuo1bu5ding4", "老年人": "lao3nian2ren2", "年轻人": "nian2qing1ren2", "无关": "wu2guan1",
                   "来个人": "lai2 ge5 ren2", "不同意": "bu4 tong2yi4", "一场足球": "yi4 chang3 zu2qiu2", "有的是": "you3de5shi4", "人为了": "ren2 wei4le5", "时候好用": "shi2hou5 hao3 yong4",
                   "受伤": "shou4shang1", "大声": "da4sheng1", "讲话": "jiang3hua4", "报名": "bao4ming2", "会议室": "hui4yi4shi4", "会说": "hui4 shuo1", "外国人": "wai4guo2ren2", "出错": "chu1cuo4",
                   "修不好": "xiu1 bu5 hao3", "打破": "da3po4", "听课": "ting1ke4", "难吃": "nan2chi1",
                   **{w: p for w, p in (("去不了", "qu4 bu5 liao3"), ("来不了", "lai2 bu5 liao3"), ("吃不了", "chi1 bu5 liao3"), ("拿不了", "na2 bu5 liao3"), ("忘不了", "wang4 bu5 liao3"), ("好不了", "hao3 bu5 liao3"),
                                        ("看不了", "kan4 bu5 liao3"), ("参加不了", "can1jia1 bu5 liao3"), ("吃得了", "chi1 de5 liao3"), ("拿得了", "na2 de5 liao3"), ("写得了", "xie3 de5 liao3"), ("做得了", "zuo4 de5 liao3"))}})
oral.PROPER.update({"春节": "Chūnjié", "长城": "Chángchéng", "法国": "Fǎguó", "王经理": "Wáng jīnglǐ", "汉语": "Hànyǔ"})
oral.FIX.append(("也得", "yě de ", "yě děi "))


def load():
    return oral.load(FILE, PARTS)


def dump(data):
    oral.dump(data, FILE, PARTS)


def fill(it, lex):
    todo = [t for t in oral.texts(it) if not t.get("py")]
    n = oral.fill(it, lex)
    for t in todo:                                  # 去不去: the 不 of a question without its tone
        t["py"] = re.sub(r"(?<!\S)(\S+) b[ùú] (?=\1)", r"\1 bu ", t["py"])
    return n


def read_batch(path):
    out, part, fid, lines = [], None, None, []

    def at(n):
        return "%s, ligne %d" % (os.path.basename(path), n)

    def close():
        if part != "gram" or not lines:
            return
        extra, rest = {}, []
        for n, line in lines:
            m = re.match(r"^(groupe|points) : (.+)$", line)
            if m:
                extra[m.group(1)] = m.group(2).strip()
            else:
                rest.append((n, line))
        f = exos.parse_fiche("gram-" + fid, rest, at)
        f["gr"] = extra.get("groupe", "")
        f["pts"] = [p.strip() for p in extra.get("points", "").split(" ; ") if p.strip()]
        out.append(("gram", f))
    for n, raw in enumerate(open(path, encoding="utf-8-sig"), 1):
        line = raw.strip()
        if line.startswith("##"):
            close()
            w = line[2:].split()
            if len(w) != 2 or w[0] not in ("fiche", "gq", "gs") or not oral.ID.match(w[1]):
                raise ValueError("%s : « %s » : ## fiche <id>, ## gq <id> ou ## gs <id>" % (at(n), line))
            part, fid, lines = "gram" if w[0] == "fiche" else w[0], w[1], []
            continue
        if line.startswith("#"):
            continue
        if part is None and line:
            raise ValueError("%s : « ## fiche » manque" % at(n))
        if part == "gram":
            lines.append((n, line))
        elif part == "gq" and line:
            out.append(("gq", parse_choice(line, "gram-" + fid, at(n))))
        elif part == "gs" and line.startswith("ou "):
            out[-1][1].setdefault("alt", []).append(line[3:].strip())
        elif part == "gs" and line:
            out.append(("gs", {"g": "gram-" + fid, **exos.parse_block("w1", [line], at(n))}))
    close()
    return out


def parse_choice(line, g, where, extra=(), form="phrase avec （mot） | traduction | mots faux"):
    """A word to choose (grammar, outils/mots.py): « phrase avec （mot） | traduction | mots faux », then the fields extra:
    {g, zh, at, mot, opts (the right one first), fr, …extra}."""
    bits = [x.strip() for x in line.split(" | ")]
    m = re.search(r"（([^（）]+)）", bits[0])
    if len(bits) != 3 + len(extra) or not m or not bits[2]:
        raise ValueError("%s : %s" % (where, form))
    zh = bits[0]
    return {"g": g, "zh": zh[:m.start()] + m.group(1) + zh[m.end():], "at": m.start(), "mot": m.group(1),
            "opts": [m.group(1)] + bits[2].split(), "fr": bits[1], **dict(zip(extra, bits[3:]))}


def check_choice(it, bad, chars, lo):
    """A word to choose: at its place, lo to four different words (the right one first), all of the levels 1 to 4 (chars)."""
    if it["zh"][it["at"]:it["at"] + len(it["mot"])] != it["mot"]:
        bad("le mot n'est pas à sa place : %s" % it["zh"])
    if not lo <= len(it["opts"]) <= 4 or len(set(it["opts"])) != len(it["opts"]) or it["opts"][0] != it["mot"]:
        bad("%s mots différents, le juste d'abord : %s" % ("deux à quatre" if lo == 2 else "trois ou quatre", it["opts"]))
    odd = "".join(sorted({c for w in it["opts"] for c in w if exos.HAN.match(c) and c not in chars}))
    if odd:
        bad("mots hors des niveaux 1 à 4 : %s" % odd)


def same(old, it):
    """Is it a new version of old (the same sentence)?"""
    return old.get("zh") == it.get("zh") and old.get("g") == it.get("g")


def problems(data):
    out, chars = [], oral.level_chars()
    fiches, met = {f.get("id") for f in data["gram"]}, set()
    for part, it, bad in oral.walk(data, PARTS, out):
        if part == "gram":
            if it.get("gr") not in GROUPS:
                bad("groupe inconnu : %s" % it.get("gr"))
            for k, n in (("schemas", 1), ("txt", 1), ("ex", 2), ("pieges", 0)):
                if len(it.get(k, [])) < n:
                    bad("« %s » : il en faut %d au moins" % (k, n))
            if not it.get("tag") or not it.get("nom"):
                bad("« tag » ou « nom » manque")
            for p in it.get("pts", []):
                if p not in POINTS:
                    bad("point inconnu du programme : %s" % p)
            for k in ("gq", "gs"):
                n = sum(1 for q in data[k] if q.get("g") == it["id"])
                if n < 4:
                    bad("%d question(s) %s : il en faut quatre au moins" % (n, k))
            continue
        if it.get("g") not in fiches:
            bad("fiche inconnue : %s" % it.get("g"))
        if (part, it["zh"]) in met:
            bad("phrase en double : %s" % it["zh"])
        met.add((part, it["zh"]))
        if it["zh"][-1] not in END:
            bad("la phrase finit par 。, ？ ou ！ : %s" % it["zh"])
        if part == "gq":
            check_choice(it, bad, chars, 3)
        else:
            if "".join(it["blocs"]) != it["zh"].rstrip(END) or len(it["blocs"]) < 4:
                bad("quatre blocs au moins, qui redonnent la phrase : %s" % it["zh"])
            for a in it.get("alt", []):
                if sorted(a.rstrip(END)) != sorted(it["zh"].rstrip(END)):
                    bad("« ou » : pas les mêmes caractères : %s" % a)
    for p in POINTS:
        if not any(p in f.get("pts", []) for f in data["gram"]):
            out.append("programme : aucune fiche pour « %s »" % p)
    return out


if __name__ == "__main__":
    sys.exit(oral.cli(sys.modules[__name__], sys.argv[1:]))
