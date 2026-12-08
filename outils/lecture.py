# -*- coding: utf-8 -*-
"""Lectures graduées : exos/lecture.json, lu par l'appli (onglet HSK, « Lire avec le dictionnaire »).

Les textes se rédigent dans outils/lectures/*.txt (la source, dans l'ordre des noms de fichiers) ; les sens qui valent pour
tous les textes dans outils/lectures/sens.txt. construire en fait exos/lecture.json.

    py outils\\lecture.py verifier             contrôle les textes ; dit si exos/lecture.json est à jour
    py outils\\lecture.py construire           refait exos/lecture.json (rien n'est écrit s'il reste une erreur)
    py outils\\lecture.py mots <fichier.txt>   les mots encore sans sens, avec ceux du dictionnaire (pour rédiger)
    py outils\\lecture.py montrer <id>         un texte mot à mot : pinyin, sens, niveau (pour relire)

construire, mots et montrer demandent pypinyin (py -m pip install pypinyin). Un texte par bloc, de son « ## » au suivant ;
une ligne qui commence par un seul « # » est ignorée. Les mots de chaque phrase sont séparés par des espaces (la
ponctuation se détache d'elle-même) : ce découpage est celui que l'appli montre.

    ## lin-1 3 histoire                          (id, niveau HSK 3.0 visé : 2 à 5, genre : histoire, vie, lettre, chine)
    serie : 小林 在 北京 | Xiao Lin à Pékin         (une histoire suivie : ses épisodes dans l'ordre des fichiers)
    titre : 新 工作 | Un nouveau travail
    > 小林 今年 二十三 岁 ， 刚 从 大学 毕业 。 | Xiao Lin a vingt-trois ans ; elle vient de finir l'université.
    /                                             (un nouveau paragraphe)
    = *小林 [Xiǎo Lín] : Xiao Lin (prénom)        (un nom propre : * et son pinyin)
    = 刚 : tout juste (vient de)                  (le sens du mot dans ce texte)
    = 会#2 : savoir (faire)                       (un autre sens du même mot dans le texte : 会#2 dans la phrase)
    = 了 [liǎo] : finir                           ([pinyin] : remplace le pinyin automatique de ce mot dans le texte)
    ? 小林今年多大？ | Quel âge a Xiao Lin cette année ?
    - 二十三岁 | 23 ans                             (les réponses, la bonne d'abord : trois ou quatre)
    - 二十岁 | 20 ans
    - 二十五岁 | 25 ans

sens.txt : des lignes « = mot : sens » (et « = *nom [pinyin] : sens ») pour les mots qui n'ont qu'un sens possible : un mot du
dictionnaire défini une seule fois ou un mot absent du dictionnaire, pas dans MULTI ; un nom propre. Un texte peut toujours donner le sien.

Contrôles : chaque mot a son sens, chaque phrase sa traduction ; le pinyin de chaque mot tombe sur ses caractères ; les
caractères sont dans la police de l'appli ; au moins COVER_MIN % des mots (sans les noms propres) sont des listes HSK 3.0 du
niveau du texte ou d'en dessous (un nombre, ou un mot fait de tels mots, compte) ; les questions et leurs réponses n'emploient
que les caractères de ces listes et du texte. Remarques (pas des erreurs) : les mots hors du dictionnaire, la longueur.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILE = os.path.join(REPO, "exos", "lecture.json")
SRC = os.path.join(HERE, "lectures")
SENS = os.path.join(SRC, "sens.txt")
sys.path.insert(0, HERE)
import decks  # noqa: E402
import exos  # noqa: E402
import oral  # noqa: E402
import pinyin_auto  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

GENRES = {"histoire": "Une histoire suivie", "vie": "La vie de tous les jours", "lettre": "Lettres et messages", "chine": "La Chine"}
COVER_MIN = 95                                      # % of the words (names left out) from the lists of the text's level
LENGTH = (200, 700)                                 # Han characters: outside, a remark
ID = re.compile(r"^[a-z0-9-]+$")
# a word alone whose pinyin pypinyin takes from the next character (都会 dūhuì « métropole ») : its own reading
ALONE = {"都": "dōu"}
NUMERALS = set("零一二三四五六七八九十百千万亿两几半")
# words with several uses that a text must gloss itself (never sens.txt)
MULTI = set("""了 的 得 地 着 过 会 要 就 还 才 对 给 让 把 被 都 也 又 再 在 从 到 能 可以 想 觉得 说 看 打 开 走 上 下 来 去 回
起来 出来 过来 下来 上来 出去 回来 回去 起 出 进 过去 一下 点 点儿 一点儿 有点儿 一点 好 行 多 少 那么 这么 还是 或者 只 刚 刚才 正 做
用 跟 和 比 向 为 为了 以 而 所以 但是 可是 不过 一 不 没 没有 有 是 呢 吧 啊 呀 嘛 个 次 本 张 块 家 头 条 件 位 种 样 些 一些 大
小 长 老 高 白 红 发 意思 东西 事 事情 最后 先 以后 以前 中 里 外 前 后 边 面 半 两 二 真 太 特别 比较 挺 越 便 却 怎么 怎么样 什么
几 多少 谁 别 一定 一直 一边 好像 像 可能 感觉 叫 请 带 拿 送 收 放 留 生 活 成 当 作 算 管 接 下去 声 路 心 口 门 台 场 节 部 份
段 片 封 双 可 光 实在 本来 原来 全 整 差不多 好的 行了 算了 得了 号 坐 问题 关系 快 早 晚 完 第二""".split())


def read_lines(path):
    return io.open(path, encoding="utf-8-sig").read().splitlines()


# ---------- the dictionary and the levels ----------
_dic = {}


def dictionary():
    """{chars: [(pinyin, sense, list)]} from every row of decks/ that defines a word."""
    if not _dic:
        cfg = decks.load_config()
        for L in cfg["listes"]:
            sheet = decks.Sheet(os.path.join(decks.DECKS, L["fichier"]))
            for _, cells in sheet.rows:
                h, f = sheet.get(cells, "hanzi"), sheet.get(cells, "francais")
                if h and f:
                    _dic.setdefault(h, []).append((sheet.get(cells, "pinyin"), f, L["id"]))
    return _dic


_lv = {}


def levels():
    """{word: its lowest level in the lists HSK 3.0 (1 to 6)} (rows that define it or point to it)."""
    if not _lv:
        for n in range(1, 7):
            sheet = decks.Sheet(os.path.join(decks.DECKS, "hsk30-%d.tsv" % n))
            for _, cells in sheet.rows:
                h = sheet.get(cells, "hanzi").split(":")[-1].split("#")[0].strip()
                if h and h not in _lv:
                    _lv[h] = n
    return _lv


def font_chars():
    """The characters of the app's font (COVER in index.html)."""
    m = re.search(r'^const COVER = new Set\("([^"]+)"\)', io.open(os.path.join(REPO, "index.html"), encoding="utf-8").read(), re.M)
    return set(m.group(1)) if m else set()


def level_chars(niv):
    return {c for w, n in levels().items() if n <= niv for c in w} | NUMERALS


# short forms that the lists give in a longer word (没 in 没有), the part of a separable word the sentence cuts (睡一觉)
ALIAS = {"没": "没有", "杯": "杯子", "话": "说话", "觉": "睡觉", "澡": "洗澡", "妈": "妈妈", "爸": "爸爸"}


def level_of(word):
    """Its lowest level in the lists HSK 3.0: its own, its long form's (ALIAS), else without a final 儿; None: not there."""
    lv = levels()
    for w in (word, ALIAS.get(word), word[:-1] if len(word) > 1 and word.endswith("儿") else None):
        if w and w in lv:
            return lv[w]
    return None


def known(word, niv):
    """A word of the lists up to niv (one of a higher level is not), a number, or, outside the lists, known words one after the other."""
    n = level_of(word)
    if n is not None:
        return n <= niv
    if all(c in NUMERALS for c in word):
        return True
    ok = [True] + [False] * len(word)               # (cut into known words: 下山, 那天, 星期一)
    for j in range(1, len(word) + 1):
        ok[j] = any(ok[i] and ((level_of(word[i:j]) or 9) <= niv or all(c in NUMERALS for c in word[i:j])) for i in range(max(0, j - 6), j))
    return ok[-1]


def word_level(word, niv):
    """0: known at niv; else its level (9: outside the lists HSK 3.0)."""
    return 0 if known(word, niv) else level_of(word) or 9


# ---------- reading the texts ----------
GLOSS = re.compile(r"^= (\*)?(\S+?)(?: \[([^\]]+)\])? : (.+)$")


def split_text(line, where):
    if " | " not in line:
        raise ValueError("%s : « | traduction » manque : %s" % (where, line))
    a, b = line.split(" | ", 1)
    return a.strip(), b.strip()


def tokens(zh):
    """'小林 今年， 刚 。' -> ['小林', '今年', '，', '刚', '。']: words (Han, with #n) and punctuation, one per mark."""
    out = []
    for piece in zh.split():
        m = re.match(r"^([^㐀-鿿]*)([㐀-鿿]+(?:#\d+)?)?([^㐀-鿿]*)$", piece)
        if not m:
            raise ValueError("deux mots collés : %s (sépare-les par une espace)" % piece)
        out.extend(m.group(1))
        if m.group(2):
            out.append(m.group(2))
        out.extend(m.group(3))
    return out


def is_word(t):
    return bool(exos.HAN.match(t[:1]))


def bare(t):
    return t.split("#")[0]


def read_glosses(lines, where):
    out = {}
    for num, line in lines:
        m = GLOSS.match(line)
        if not m:
            raise ValueError("%s, ligne %d : « = mot : sens » : %s" % (where, num, line))
        key = m.group(2)
        if key in out:
            raise ValueError("%s, ligne %d : « %s » a déjà un sens" % (where, num, key))
        out[key] = {"name": bool(m.group(1)), "py": m.group(3), "f": m.group(4).strip()}
    return out


def read_sources():
    """The texts of outils/lectures/*.txt, in the order of the files: [(file, text)]."""
    texts = []
    for name in sorted(os.listdir(SRC)):
        if not name.endswith(".txt") or name == "sens.txt":
            continue
        cur = None
        for num, raw in enumerate(read_lines(os.path.join(SRC, name)), 1):
            line, where = raw.strip(), "%s, ligne %d" % (name, num)
            if line.startswith("##"):
                w = line[2:].split()
                if len(w) != 3 or not ID.match(w[0]) or w[1] not in "2345" or len(w[1]) != 1 or w[2] not in GENRES:
                    raise ValueError("%s : « ## <id> <niveau 2 à 5> <%s> »" % (where, " | ".join(GENRES)))
                cur = {"file": name, "id": "lec-" + w[0], "niv": int(w[1]), "genre": w[2], "s": [], "gl": [], "qs": [], "par": False}
                texts.append(cur)
                continue
            if not line or (line.startswith("#") and not line.startswith("##")):
                continue
            if cur is None:
                raise ValueError("%s : « ## <id> <niveau> <genre> » manque avant le premier texte" % where)
            try:
                if line == "/":
                    cur["par"] = True
                elif line.startswith("> "):
                    zh, fr = split_text(line[2:], where)
                    cur["s"].append({"w": tokens(zh), "fr": fr, "p": cur["par"] and bool(cur["s"])})
                    cur["par"] = False
                elif line.startswith("= "):
                    cur["gl"].append((num, line))
                elif line.startswith("? "):
                    q, fr = split_text(line[2:], where)
                    cur["qs"].append({"q": {"zh": q, "fr": fr}, "opts": []})
                elif line.startswith("- "):
                    if not cur["qs"]:
                        raise ValueError("%s : une réponse avant sa question" % where)
                    zh, fr = split_text(line[2:], where)
                    cur["qs"][-1]["opts"].append({"zh": zh, "fr": fr})
                else:
                    m = re.match(r"^(serie|titre) : (.+)$", line)
                    if not m:
                        raise ValueError("%s : ligne inattendue : %s" % (where, line))
                    zh, fr = split_text(m.group(2), where)
                    cur[m.group(1)] = {"w": tokens(zh), "fr": fr}
            except ValueError as e:
                raise ValueError(str(e) if str(e).startswith(name) else "%s : %s" % (where, e))
    for t in texts:
        t["gl"] = read_glosses(t["gl"], "%s (%s)" % (t["file"], t["id"]))
    return texts


def read_global():
    if not os.path.exists(SENS):
        return {}
    lines = [(n, x.strip()) for n, x in enumerate(read_lines(SENS), 1) if x.strip() and not x.startswith("#")]
    return read_glosses(lines, "sens.txt")


# ---------- building ----------
def lex_with(names):
    lex = oral.lexicon()
    pinyin_auto.PROPER.update(names)
    for w in names:
        lex[w] = ["x5"] * len(w)
    return lex


def build(texts, glob, out, notes):
    """The texts as the app reads them; out: the problems, notes: the remarks."""
    dic, fonts = dictionary(), font_chars()
    for k, g in glob.items():
        w = bare(k)
        if k != w:
            out.append("sens.txt : « %s » : un second sens n'a sa place que dans un texte" % k)
        elif g["name"]:
            continue
        elif w in MULTI:
            out.append("sens.txt : « %s » a plusieurs emplois : son sens se donne dans chaque texte" % w)
        elif len(dic.get(w, [])) > 1:
            out.append("sens.txt : « %s » est défini %d fois dans le dictionnaire : son sens se donne dans chaque texte" % (w, len(dic[w])))
        elif g["py"]:
            out.append("sens.txt : « %s » : pas de pinyin à part, sauf pour un nom propre" % w)
    names = {bare(k): g["py"] for src in [glob] + [t["gl"] for t in texts] for k, g in src.items() if g["name"] and g["py"]}
    lex = lex_with(names)
    seen, series, res = set(), {}, []
    for t in texts:
        tid = t["id"]

        def bad(msg, tid=tid):
            out.append("%s : %s" % (tid, msg))
        if tid in seen:
            bad("identifiant en double")
        seen.add(tid)
        if not t.get("titre"):
            bad("« titre » manque")
        if len(t["s"]) < 5:
            bad("il faut au moins cinq phrases")
        gl, used, table, keys = t["gl"], set(), [], {}

        def gloss_of(tok):
            g = gl.get(tok) or (glob.get(tok) if "#" not in tok else None)
            return g
        words = [x for S in t["s"] for x in S["w"] if is_word(x)]
        for tok in words:
            g = gloss_of(tok)
            if not g:
                bad("« %s » n'a pas de sens" % tok)
                continue
            if tok in gl:
                used.add(tok)
            if tok not in keys:
                w = bare(tok)
                lv = -1 if g["name"] else word_level(w, t["niv"])
                keys[tok] = len(table)
                table.append([g["f"], lv])
        for k in gl:
            if k not in used:
                bad("« %s » a un sens mais n'est dans aucune phrase" % k)
        # the pinyin, word by word (a pinyin given: in its place)
        sents = []
        for S in t["s"]:
            ws = [bare(x) for x in S["w"]]
            zh = "".join(ws)
            fix = {i: (gloss_of(x) or {}).get("py") or ALONE[bare(x)] for i, x in enumerate(S["w"])
                   if is_word(x) and ((gloss_of(x) or {}).get("py") or bare(x) in ALONE)}
            try:
                per = pinyin_auto.sentence_pinyin(zh, lex, ws, True, fix)
            except AssertionError:
                bad("phrase illisible : %s" % zh)
                continue
            row, mine = [], {}
            for i, (tok, w, p) in enumerate(zip(S["w"], ws, per)):
                if not is_word(tok):
                    row.append(tok)
                    continue
                if not (gloss_of(tok) or {}).get("name"):
                    p = p.replace(" ", "")              # (a word in one piece: bìyè, not bì yè)
                if oral.numeric(p, len(w), decks.SYLLABLES) is None:
                    bad("pinyin « %s » : il ne tombe pas sur « %s »" % (p, w))
                row.append([w, p, keys.get(tok, 0)])
                mine[i] = p
            py = quotes(pinyin_auto.sentence_pinyin(zh, lex, ws, override=mine))   # (the sentence: its words' own)
            if len(S["w"]) > 1 and (gloss_of(S["w"][0]) or {}).get("name") and S["w"][1] == "：":
                py = speaker(py)
            sents.append({"w": row, "py": py, "fr": S["fr"], **({"p": 1} if S["p"] else {})})
            if not S["fr"]:
                bad("traduction manquante : %s" % zh)
        # characters, level
        allzh = "".join(bare(x) for S in t["s"] for x in S["w"])
        for part in ("titre", "serie"):
            if t.get(part):
                allzh += "".join(t[part]["w"])
        odd = sorted({c for c in allzh if exos.HAN.match(c) and c not in fonts})
        if odd:
            bad("caractères absents de la police de l'appli : %s" % "".join(odd))
        han = sum(1 for c in "".join(bare(x) for S in t["s"] for x in S["w"]) if exos.HAN.match(c))
        counted = [x for x in words if not (gloss_of(x) or {}).get("name")]
        ok = [x for x in counted if known(bare(x), t["niv"])]
        cov = round(100 * len(ok) / len(counted)) if counted else 0
        if counted and 100 * len(ok) < COVER_MIN * len(counted):
            new = sorted({bare(x) for x in counted if not known(bare(x), t["niv"])})
            bad("%d %% des mots seulement sont du niveau %d ou d'en dessous (au moins %d %%) ; au-dessus : %s" % (cov, t["niv"], COVER_MIN, " ".join(new)))
        if not LENGTH[0] <= han <= LENGTH[1]:
            notes.append("%s : %d caractères (%d à %d d'habitude)" % (tid, han, LENGTH[0], LENGTH[1]))
        outside = sorted({bare(x) for x in words if len(bare(x)) > 1 and bare(x) not in dic and not (gloss_of(x) or {}).get("name") and not all(c in NUMERALS for c in bare(x))})
        if outside:
            notes.append("%s : hors du dictionnaire : %s" % (tid, " ".join(outside)))
        # the questions
        qchars = level_chars(t["niv"]) | set(allzh)
        qs = []
        if not 1 <= len(t["qs"]) <= 4:
            bad("il faut une à quatre questions")
        for q in t["qs"]:
            if not 3 <= len(q["opts"]) <= 4:
                bad("trois ou quatre réponses par question : %s" % q["q"]["zh"])
            for x in [q["q"]] + q["opts"]:
                odd = sorted({c for c in x["zh"] if exos.HAN.match(c) and c not in qchars})
                if odd:
                    bad("caractères hors du niveau dans une question : %s (%s)" % ("".join(odd), x["zh"]))
                x["py"] = quotes(exos.pinyin_of(x["zh"], lex))
                if not x["fr"]:
                    bad("traduction manquante : %s" % x["zh"])
            if len({x["zh"] for x in q["opts"]}) != len(q["opts"]):
                bad("deux réponses identiques : %s" % q["q"]["zh"])
            qs.append({"q": q["q"], "opts": q["opts"], "ans": 0})
        it = {"id": tid, "niv": t["niv"], "genre": t["genre"]}
        if t.get("serie"):
            sz = "".join(t["serie"]["w"])
            series[sz] = series.get(sz, 0) + 1
            it["serie"] = {"zh": sz, "py": pinyin_auto.sentence_pinyin(sz, lex, t["serie"]["w"]), "fr": t["serie"]["fr"]}
            it["ep"] = series[sz]
        if t.get("titre"):
            tz = "".join(t["titre"]["w"])
            it["t"] = {"zh": tz, "py": quotes(pinyin_auto.sentence_pinyin(tz, lex, t["titre"]["w"])), "fr": t["titre"]["fr"]}
        it.update(s=sents, g=table, qs=qs, n=han, cov=cov)
        res.append(it)
    return res


def quotes(py):
    """« Běijīng… » as oral.fill: one space after «, a capital when it opens what is said (after « : » or at the start);
    ‘jī’ and (Dì’èr…) without spaces inside."""
    py = re.sub("(^|: )«[   ]+(.)", lambda m: m.group(1) + "« " + m.group(2).upper(), py)
    py = re.sub("«[   ]+", "« ", py)
    py = re.sub("([‘(]) +", lambda m: m.group(1), py)
    return re.sub(" +([’)])", lambda m: m.group(1), py)


def speaker(py):
    """A line of a chat (« 小雨 ： … »): a capital after the name and its colon."""
    return re.sub("^([^:]+: )(.)", lambda m: m.group(1) + m.group(2).upper(), py)


def dump(items, path=FILE):
    rows = ["  " + json.dumps(it, ensure_ascii=False, separators=(",", ":")) for it in items]
    return '{"v": 1,\n "lec": [' + ("\n" + ",\n".join(rows) + "\n " if rows else "") + "]\n}\n"


# ---------- commands ----------
def collect():
    out, notes = [], []
    try:
        texts, glob = read_sources(), read_global()
    except ValueError as e:
        return None, [str(e)], notes
    return build(texts, glob, out, notes), out, notes


def show(items, out, notes):
    for line in notes:
        print("remarque : " + line)
    for line in out:
        print(line)
    if items is not None:
        cov = [it["cov"] for it in items]
        print("%s : %d texte(s) (%s) ; %s" % (os.path.relpath(FILE, REPO), len(items),
                                              ", ".join("niveau %d : %d" % (n, sum(1 for it in items if it["niv"] == n)) for n in sorted({it["niv"] for it in items})),
                                              "aucun problème" if not out else "%d problème(s)" % len(out)) + (" ; mots du niveau : %d à %d %%" % (min(cov), max(cov)) if cov else ""))


def cmd_verifier():
    items, out, notes = collect()
    show(items, out, notes)
    if items is not None and not out:
        now = io.open(FILE, encoding="utf-8").read() if os.path.exists(FILE) else ""
        if now != dump(items):
            print("exos\\lecture.json n'est pas à jour : py outils\\lecture.py construire")
            return 1
    return 1 if out else 0


def cmd_construire():
    items, out, notes = collect()
    show(items, out, notes)
    if out:
        print("rien n'est écrit : corrige, puis relance")
        return 1
    io.open(FILE, "w", encoding="utf-8", newline="\n").write(dump(items))
    return 0


def cmd_mots(path):
    """The words of a file's texts without a sense yet, with the dictionary's."""
    texts, glob, dic = read_sources(), read_global(), dictionary()
    name = os.path.basename(path)
    for t in texts:
        if t["file"] != name:
            continue
        missing = []
        for S in t["s"]:
            for x in S["w"]:
                if is_word(x) and x not in t["gl"] and ("#" in x or x not in glob) and x not in missing:
                    missing.append(x)
        print("## %s (%d sans sens)" % (t["id"], len(missing)))
        for x in missing:
            w = bare(x)
            ds = dic.get(w, [])
            lv = level_of(w)
            print("= %s : %s    # %s%s" % (x, " || ".join("%s %s" % (p, f) for p, f, _ in ds) or "—", "niveau %d" % lv if lv else "hors des listes 3.0",
                                          "" if known(w, t["niv"]) else " (au-dessus)"))


def cmd_montrer(tid):
    items, out, notes = collect()
    for it in items or []:
        if it["id"] != tid and it["id"] != "lec-" + tid:
            continue
        print("%s — niveau %d, %s, %d caractères, %d %% du niveau" % (it["id"], it["niv"], it["genre"], it["n"], it["cov"]))
        print("  %s  %s  %s" % (it["t"]["zh"], it["t"]["py"], it["t"]["fr"]))
        for S in it["s"]:
            print("\n" + ("¶ " if S.get("p") else "") + "".join(x[0] if isinstance(x, list) else x for x in S["w"]))
            print("  " + S["py"])
            print("  " + S["fr"])
            for x in S["w"]:
                if isinstance(x, list):
                    f, lv = it["g"][x[2]]
                    print("    %s %s — %s%s" % (x[0], x[1], f, {0: "", -1: " (nom)"}.get(lv, " [niveau %s]" % lv if lv < 9 else " [hors des listes]")))
        for q in it["qs"]:
            print("\n? %s  %s  %s" % (q["q"]["zh"], q["q"]["py"], q["q"]["fr"]))
            for o in q["opts"]:
                print("  - %s  %s  %s" % (o["zh"], o["py"], o["fr"]))
        return 0
    for line in out:
        print(line)
    print("texte inconnu : %s" % tid)
    return 1


def main(args):
    if args == ["verifier"]:
        return cmd_verifier()
    if args == ["construire"]:
        return cmd_construire()
    if len(args) == 2 and args[0] == "mots":
        return cmd_mots(args[1]) or 0
    if len(args) == 2 and args[0] == "montrer":
        return cmd_montrer(args[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
