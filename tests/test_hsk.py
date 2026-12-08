# -*- coding: utf-8 -*-
"""Onglet HSK : les caractères à écrire à la main, l'oral, l'atelier d'écriture, les fiches de grammaire, les mots qui se confondent et les classificateurs, l'écoute et la lecture, l'examen sur papier (HSK 4, 3.0 ; micro simulé), la lecture avec le dictionnaire, les parties du HSK 3 (2.0) sans les images, en exercice
(corrigé à chaque question) et en examen blanc.

    py tests\\test_hsk.py

La voix est remplacée par une voix factice qui note ce qu'elle dit (deux voix : Tingting, une femme, et Li-Mu, un homme) ;
les attentes de l'examen blanc sont raccourcies (hsk.pace).
"""
import json
import math
import os
import re
import shutil
import struct
import sys
import tempfile
import unicodedata
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import check, fresh_copy, serve, new_page, wait_ready, shot, finish, nb, REPO, SORTIE  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

VOICE = """
window.__said = [];
(() => {
  const voices = [{ name: "Tingting", lang: "zh-CN" }, { name: "Li-Mu", lang: "zh-CN" }];
  const stub = { getVoices: () => voices, cancel() {}, addEventListener() {},
    speak(u) { __said.push({ text: u.text, voice: u.voice && u.voice.name, pitch: u.pitch }); setTimeout(() => u.onend && u.onend(), 15); } };
  Object.defineProperty(window, "speechSynthesis", { value: stub, configurable: true });
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
})();
"""
CUR = """() => { const r = state.hskRun, p = r.pages[r.i], it = hskItem(p);
  return { k: p.k, id: p.id, perm: p.perm || null, cands: p.cands || null, it, i: r.i, sec: r.sec, chk: r.chk.includes(r.i) }; }"""
DATA = json.load(open(os.path.join(REPO, "exos", "hsk3.json"), encoding="utf-8"))
# the exercises of the papers kept (exam on paper): in no practice before
EXAM4 = json.load(open(os.path.join(REPO, "exos", "exam4.json"), encoding="utf-8"))
KEPT = {i for S in EXAM4["sujet"] if S.get("garde") for k, v in S.items() if isinstance(v, list) for i in v}
LEC = json.load(open(os.path.join(REPO, "exos", "lecture.json"), encoding="utf-8"))["lec"]
# the themes where the text of a selector is under 4.5 : 1 on the page or around it
CONTRAST = """(sel) => {
  const root = document.documentElement, was = root.getAttribute('data-theme'), low = [], d = document.body.appendChild(document.createElement('div'));
  const lum = c => { const v = c.match(/[\\d.]+/g).slice(0, 3).map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  for (const t of LOOK.themes.slice(1)) {
    root.setAttribute('data-theme', t);
    for (const el of document.querySelectorAll(sel)) for (const k of ['--page', '--bg']) {
      d.style.background = `var(${k})`;
      const a = lum(getComputedStyle(el).color), b = lum(getComputedStyle(d).backgroundColor), r = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      if (r < 4.5) low.push([t, k, +r.toFixed(2)]);
    }
  }
  d.remove(); if (was === null) root.removeAttribute('data-theme'); else root.setAttribute('data-theme', was);
  return low; }"""
# said at once, then a whole wait to answer
PACE = "() => Object.defineProperty(hsk, 'pace', { configurable: true, get: () => (hsk.heard.startsWith('À toi') ? 1 : 0.002), set() {} })"
NOPACE = "() => Object.defineProperty(hsk, 'pace', { configurable: true, writable: true, value: 1 })"


def draw(page, cdp, strokes):
    """Strokes (medians: box of 1024, y up, baseline at 900) drawn with a finger on the HSK pad."""
    page.locator("#hsk-pad").scroll_into_view_if_needed()
    box = page.locator("#hsk-pad").bounding_box()
    for st in strokes:
        pts = [(box["x"] + (x / 1024) * box["width"], box["y"] + ((900 - y) / 1024) * box["height"]) for x, y in st]
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": pts[0][0], "y": pts[0][1]}]})
        for x, y in pts[1:]:
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def medians(page, ch):
    return page.evaluate("async (ch) => (await strokesOf(ch))[1]", ch)


def no_overflow(page, label):
    w = page.evaluate("() => [document.querySelector('#main').scrollWidth, document.querySelector('#main').clientWidth]")
    check(w[0] <= w[1], "no sideways scroll: " + label, w)


# the items of the tab Pratique (the others: the tab HSK); the item of each part
PRAC = {"lec", "dia", "tons", "dic", "ecoute"}
PART_ITEM = dict(**{k: "hsk3" for k in ("e2", "e3", "e4", "l1", "l2", "l3", "w1", "w2")}, hand="hand", dic="dic", dia="dia",
                 **{k: "gram" for k in ("gq", "gs", "gram")}, conf="mots", clf="mots",
                 **{k: "ex4" for k in ("t1", "t2", "t3", "t4", "r1", "r2", "r3", "r4", "r5")},
                 **{k: "wri" for k in ("phr", "txt", "ecr")}, **{k: "oral" for k in ("rep", "img", "ask", "oral")})
SHOWN = "#hsk-home:not([hidden]) :is(.hsk-part, [data-menu]), #hsk-run:not([hidden]), #hsk-read:not([hidden])"


def open_hsk(page, item=None, side=None):
    """The tab HSK (or Pratique: side "prac", or one of its items), on the page of an item if one is given
    (an exercise of the tab on screen stays)."""
    if not side and item is None:              # the tab of the exercise in progress
        side = page.evaluate("() => (state.hskRun && !state.hskRun.done ? sideOf(state.hskRun) : 'hsk')")
    side = side or ("prac" if item in PRAC else "hsk")
    page.click('.tab[data-view="%s"]' % side)
    page.wait_for_selector(SHOWN)
    if item is None or page.is_visible("#hsk-run"):
        return
    if page.is_visible("#hsk-read"):
        if item == "lec":
            return
        page.click('.tab[data-view="%s"]' % side)    # touched again: the sommaire
        page.wait_for_selector("#hsk-home:not([hidden]) [data-item]")
    if page.evaluate("(s) => hskAt[s]", side) == item:
        return
    if page.locator("#hsk-home [data-menu]").count():
        page.click("#hsk-home [data-menu]")
    page.click('#hsk-home [data-item="%s"]' % item)
    page.wait_for_selector("#hsk-home:not([hidden]) [data-menu], #hsk-read:not([hidden])")


def menu(page, side="hsk"):
    """The sommaire of a tab."""
    page.click('.tab[data-view="%s"]' % side)
    page.wait_for_selector(SHOWN)
    if page.locator("#hsk-home [data-item]").count() == 0 or page.locator("#hsk-home [data-menu]").count():
        page.click('.tab[data-view="%s"]' % side)
    page.wait_for_selector("#hsk-home:not([hidden]) [data-item]")


def last_results(page, side="hsk"):
    """The last results of a tab (its item Derniers résultats), then back to the page shown before."""
    was = page.evaluate("(s) => hskAt[s]", side)
    open_hsk(page, "log", side)
    text = page.inner_text("#hsk-home .hsk-log") if page.locator("#hsk-home .hsk-log").count() else ""
    if was and was != "log":
        open_hsk(page, was, side)
    return text


def start_part(page, k):
    open_hsk(page, PART_ITEM[k])
    page.click('.hsk-part[data-part="%s"]' % k)
    page.wait_for_selector("#hsk-run:not([hidden]) #hsk-page .hsk-n")


def right_single(page, c):
    """Clicks the right answer of a page with one question; returns its selector."""
    it = c["it"]
    sel = {"e2": '.hsk-opt[data-a="%s"]' % ("true" if it.get("ok") else "false"),
           "w2": '.hsk-kb [data-a="%s"]' % it.get("ch")}.get(c["k"], '.hsk-opt[data-a="%s"]' % it.get("ans"))
    page.click("#hsk-page " + sel)
    return sel


def bloc_order(blocs, zh):
    """The indices of the blocks that make the sentence zh (its final punctuation left out)."""
    order, rest = [], zh.rstrip("。？！")
    while rest:
        b = next(i for i, x in enumerate(blocs) if rest.startswith(x) and i not in order)
        order.append(b)
        rest = rest[len(blocs[b]):]
    return order


def put_blocs(page, order):
    for b in order:
        page.click('#hsk-page .bloc[data-in="%d"]' % b)


def wrong_single(page, c):
    it = c["it"]
    if c["k"] == "e2":
        page.click('#hsk-page .hsk-opt[data-a="%s"]' % ("false" if it["ok"] else "true"))
    else:
        page.click('#hsk-page .hsk-opt[data-a="%d"]' % ((it["ans"] + 1) % 3))


def by_hand(browser, errors):
    """HSK 4 (3.0): the characters to write by hand, with the real lists (decks/: the test's own have no HSK 3.0)."""
    site = fresh_copy("site-hsk-main")
    shutil.rmtree(os.path.join(site, "decks"))
    shutil.copytree(os.path.join(REPO, "decks"), os.path.join(site, "decks"))
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    page.goto(url)
    wait_ready(page)
    open_hsk(page, "hand")
    cdp = ctx.new_cdp_session(page)

    print("HSK 4 (3.0): the characters by hand")
    pool = page.evaluate("""() => {
        const P = handPool(), lv = w => Math.min(...LISTS.filter(L => /^hsk30-[1-4]$/.test(L.id) && L.words.includes(w)).map(L => +L.id.slice(-1)));
        const sets = Array.from({ length: 40 }, () => hskPick('hand', 10, 'h4'));
        return { per: ['h2', 'h3', 'h4'].map(g => handPool(g).length), chars: new Set(P.map(x => x.ch)).size,
                 level: P.every(x => x.at.length && x.at.every(([w, c]) => lv(w) <= HANDS.get(x.g).lv && [...w.h][c] === x.ch && w.e.includes(w.h))),
                 sets: sets.every(S => S.length === 10 && new Set(S.map(p => p.w)).size === 10 && S.every(p => hskItem(p) && 'hand:' + hskItem(p).ch === p.id)) }; }""")
    check(pool["per"] == [100, 150, 150] and pool["chars"] == 400, "the 400 characters of the syllabus, by level", pool)
    check(pool["level"], "each in the sentence of a word of its level or below (lists 3.0)", pool)
    moved = page.evaluate("""() => {
        const sig = () => handPool().map(x => x.id + ':' + x.at.map(([w, c]) => w.id + c).join()).join('|'), before = sig();
        state.settings.listOrder = ['hsk30-4', 'hsk30-3', ...LISTS.map(L => L.id).filter(id => !/^hsk30-[34]$/.test(id))]; rebuildDeck();
        const out = [LISTS[0].id, sig() === before];
        state.settings.listOrder = []; rebuildDeck();
        return out; }""")
    check(moved == ["hsk30-4", True], "the same characters and sentences whatever the order of the lists (HSK 4 first: 好, 对… still of level 1)", moved)
    check(pool["sets"], "ten characters of the level, each in the sentence of another word (40 sets)", pool)
    hands = nb(page.locator("#hsk-home .hsk-parts").first.inner_text())
    check(hands.count("réussis") == 3 and "0 sur 100 réussis" in hands and "0 sur 150 réussis" in hands, "the home: a row per level, none passed yet", hands)
    page.click('.hsk-part[data-part="hand"][data-g="h4"]')
    page.wait_for_selector("#hsk-pad")
    hole = page.evaluate("""() => { const it = hskItem(state.hskRun.pages[0]), q = document.querySelector('#hsk-page .hsk-w2').textContent;
        return [q.includes(it.ch), document.querySelector('#hsk-page .hsk-hole .py').textContent, it.py, document.querySelector('#hsk-page .hand-cue').textContent, it.w.p]; }""")
    check(not hole[0] and hole[1] == hole[2] and hole[4].replace(" ", "") in hole[3].replace(" ", ""), "the character hidden in its sentence, its syllable above, the word's pinyin and sense", hole)
    masked = page.evaluate("""() => { const it = handPool().flatMap(x => x.at.map(([w, c]) => ({ x, w, c }))).find(({ x, w }) => [...w.e].filter(c => c === x.ch).length > 1);
        const run = { kind: 'part', k: 'hand', pages: [{ k: 'hand', id: it.x.id, w: it.w.id, c: it.c }], ans: {}, i: 0, chk: [] };
        const d = document.createElement('div'); d.innerHTML = hskQHTML(run, run.pages[0], hskItem(run.pages[0])); return [it.x.ch, d.querySelector('.hsk-w2').textContent]; }""")
    check(masked[0] not in masked[1] and "□" in masked[1], "hidden wherever it is in the sentence", masked)
    check(page.locator("#hsk-cands").count() == 0, "from memory: no character offered")
    no_overflow(page, "by hand")
    page.click('[data-hsk="check"]')
    check("Écris d’abord" in page.inner_text("#toast") and page.evaluate("() => state.hskRun.chk.length") == 0, "Vérifier without a stroke: not an answer")
    ch = page.evaluate("() => hskItem(state.hskRun.pages[0]).ch")
    meds = medians(page, ch)
    draw(page, cdp, meds)
    check(nb(page.inner_text("#hsk-pad-hint")) in ("%d traits." % len(meds), "1 trait."), "the strokes counted", page.inner_text("#hsk-pad-hint"))
    shot(page, "hsk-main-question")
    page.click('[data-hsk="check"]')
    page.wait_for_selector("#hsk-page .hand-model .steps svg")
    say = nb(page.inner_text("#hsk-page .hand-say"))
    check(page.inner_text("#hsk-page .hsk-verdict") == "Juste" and say.startswith("Bien reconnu"), "the character drawn from memory: right, without a choice", say)
    check(page.locator(".hand-me polyline").count() == len(meds) and page.locator(".hand-model .steps svg").count() == len(meds) and page.locator(".ta.miss").count() == 0,
          "the drawing beside the model and its steps")
    no_overflow(page, "by hand, corrected")
    page.wait_for_timeout(300)
    page.reload()
    wait_ready(page)
    open_hsk(page)
    page.wait_for_selector("#hsk-page .hand-model .steps svg")
    check(page.locator(".hand-me polyline").count() == len(meds), "after a reload: the correction and the drawing still there")
    cdp = ctx.new_cdp_session(page)
    page.evaluate("() => { window.__print = 0; window.print = () => { window.__print++; }; }")

    page.click('[data-hsk="next"]')
    page.wait_for_selector("#hsk-pad")
    two = page.evaluate("() => { const it = hskItem(state.hskRun.pages[1]); return [it.ch, it.ch === '谈' ? '顺' : '谈']; }")
    draw(page, cdp, medians(page, two[1]))
    page.click('[data-hsk="check"]')
    page.wait_for_selector("#hsk-page .hand-model .steps svg")
    say = nb(page.inner_text("#hsk-page .hand-say"))
    check(page.inner_text("#hsk-page .hsk-verdict") == "Raté" and "« %s »" % two[1] in say, "another character: missed, the one it looks like said", (two, say))
    page.click('[data-hsk="count"]')
    check(page.inner_text("#hsk-page .hsk-verdict") == "Juste" and page.inner_text('[data-hsk="count"]') == "Compter faux", "Compter juste: the verdict overruled")
    page.click('[data-hsk="count"]')
    check(page.inner_text("#hsk-page .hsk-verdict") == "Raté", "Compter faux: back")

    page.click('[data-hsk="redo"]')
    page.wait_for_selector("#hsk-page .pad-ghost path")
    check("Repasse" in page.inner_text("#hsk-pad-hint"), "Le réécrire: the pad again, over the model")
    page.click('[data-hsk="ghost"]')
    page.wait_for_selector("#hsk-pad")
    check(page.locator(".pad-ghost").count() == 0 and "de mémoire" in page.inner_text("#hsk-pad-hint"), "the model hidden")
    draw(page, cdp, medians(page, two[0]))
    page.click('[data-hsk="recheck"]')
    page.wait_for_function("() => /Bien reconnu/.test(document.querySelector('#hsk-pad-hint').textContent)")
    check(page.inner_text("#hsk-page .hsk-verdict") == "Raté", "written again: judged, not counted")
    no_overflow(page, "by hand, written again")
    shot(page, "hsk-main-reecrit")

    page.click('[data-hsk="next"]')
    page.wait_for_selector("#hsk-pad")
    page.click('[data-hsk="idk"]')
    page.wait_for_selector("#hsk-page .hand-model .steps svg")
    check(page.inner_text("#hsk-page .hsk-verdict") == "Pas de réponse" and page.inner_text('[data-hsk="redo"]') == "L’écrire" and page.locator(".hand-me").count() == 0,
          "Je ne sais pas: the model, to write")

    # a stroke left out, seen on the model in red: the first character of the level with enough strokes
    miss = page.evaluate("""async () => { const S = await loadShapes(), out = [];
        for (const ch of '晨感输管篇量') { const m = S.by.get(ch); if (!m) continue; const M = medsOf(...m), J = judgeInk(S, M.slice(0, -2), ch); out.push([ch, J.ok, J.miss, J.n, J.want]); }
        return out; }""")
    check(all(not ok and m and n == w - 2 for _, ok, m, n, w in miss) and len(miss) >= 4, "strokes left out: refused, the missing ones named", miss)

    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate("() => state.hskLog[0]")
    check(e["k"] == "hand" and e["g"] == "h4" and e["ok"] == ["hand:" + ch] and len(e["ko"]) == 2, "the result kept, with its level", e)
    check(nb(page.inner_text('[data-hsk="again"]')) == "Encore 10 caractères", "Encore 10 caractères")
    page.click("#hsk-page .hsk-miss summary")
    page.wait_for_selector("#hsk-page .hsk-miss[open] .hand-model .steps svg")
    check(page.locator("#hsk-page .hsk-miss .hand-btns").count() == 0, "the corrections again at the end, with the drawings")
    nxt = page.evaluate("() => [0, 1, 2].map(() => hskPick('hand', 10, 'h4').map(p => p.id))")
    check(all(set(e["ko"]) <= set(s) and "hand:" + ch not in s for s in nxt), "the next set: those missed again, among new ones", nxt[0])
    page.click('[data-hsk="again"]')
    page.wait_for_selector("#hsk-pad")
    check(page.evaluate("() => state.hskRun.g") == "h4" and "HSK 4" in page.inner_text("#hsk-where"), "again: the same level")
    page.click("#hsk-stop")
    page.wait_for_selector('#hsk-home [data-hsk="sheets"]')
    hands = nb(page.locator("#hsk-home .hsk-parts").first.inner_text())
    check("1 sur 150 réussis" in hands and "1/3" in hands, "the home: one passed", hands)
    check("Caractères à la main · HSK 4" in nb(last_results(page)), "the last results name the level")

    page.click('[data-hsk="sheets"]')
    page.wait_for_selector('#sheet:not([hidden]) [data-ps="go"]')
    check("Ratés (2)" in nb(page.inner_text("#sheet-body")) and page.get_attribute('[data-ps="of"][data-v="ko"]', "aria-checked") == "true", "the sheets: those missed first")
    page.click('[data-ps="of"][data-v="h4"]')
    page.click('[data-ps="n"][data-v="50"]')
    check("5 pages" in nb(page.inner_text('[data-ps="go"]')) and len(page.inner_text(".hand-list").split()) == 50 and ch not in page.inner_text(".hand-list"),
          "a level, fifty characters: those passed last", page.inner_text('[data-ps="go"]'))
    shot(page, "hsk-feuilles")
    page.click('[data-ps="go"]')
    page.wait_for_function("() => window.__print === 1")
    pr = page.evaluate("""() => { const P = document.querySelector('#print'), r = P.querySelector('.ps');
        return [P.querySelectorAll('.ps').length, r.querySelectorAll('.ps-row svg').length, [...r.querySelectorAll('.ps-row svg')].filter(s => s.querySelector('use')).length,
                getComputedStyle(P).display, document.querySelector('#sheet').hidden]; }""")
    check(pr == [50, 11, 4, "none", True], "a line of eleven cells per character, four filled; on paper only", pr)
    page.emulate_media(media="print")
    pap = page.evaluate("() => ['#print', '.app'].map(s => getComputedStyle(document.querySelector(s)).display)")
    page.emulate_media(media="screen")
    check(pap == ["block", "none"], "printed: the sheets alone", pap)
    ctx.close()
    httpd.shutdown()


# the pinyin of a sentence of the dictation typed with digits: neutral without one (sep, as typed: " " or ""), or with 5 (five);
# f(syllable, k): its tone; 儿 glued after the digit (na3r)
DIGITS = """(S, sep = ' ', five = false, f = null) => S.map((x, k) => { const t = f ? f(x, k) : x.t, er = x.hz.length > 1 && x.hz.endsWith('儿');
  return (er ? x.b.slice(0, -1) : x.b).replace(/ü/g, 'v') + (t === 5 && !five ? '' : t) + (er ? 'r' : ''); }).join(sep)"""
DIC_CUR = "() => { const r = state.hskRun, p = r.pages[r.i], it = hskItem(p); return { id: p.id, i: r.i, zh: it.zh, py: it.py, chars: it.chars, write: it.write, S: dicSyls(it.zh, it.py).S }; }"


def dictation(browser, errors):
    """HSK 4 (3.0): the dictation, with the real lists (decks/: the test's own have no HSK 3.0) and the fake voice."""
    site = fresh_copy("site-hsk-dictee")
    shutil.rmtree(os.path.join(site, "decks"))
    shutil.copytree(os.path.join(REPO, "decks"), os.path.join(site, "decks"))
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    page.evaluate("() => { window.__rates = []; const s = speechSynthesis.speak; speechSynthesis.speak = u => { __rates.push(u.rate); s.call(speechSynthesis, u); }; }")
    open_hsk(page, "dic")
    cdp = ctx.new_cdp_session(page)

    print("HSK 4 (3.0): the dictation")
    pool = page.evaluate("""() => {
        const L = dicList(), lv = w => Math.min(...LISTS.filter(L => /^hsk30-[1-4]$/.test(L.id) && L.words.includes(w)).map(L => +L.id.slice(-1)));
        const han = s => [...s].filter(isHan).length, H = c => new Set([...HANDS.values()].filter(x => x.lv <= Math.max(2, c)).flatMap(x => [...x.chars]));
        const sets = Array.from({ length: 20 }, () => hskPick('dic', 10, 'dic2'));
        return { n: L.length, per: [1, 2, 3, 4].map(n => L.filter(x => x.lv === n).length), ids: new Set(L.map(x => x.id)).size === L.length,
                 size: L.every(x => han(x.w.e) >= 5 && han(x.w.e) <= 14 && x.id === 'dic:' + x.w.e), level: L.every(x => lv(x.w) === x.lv),
                 write: [1, 2, 3, 4].every(c => L.slice(0, 300).every(x => { const it = dicMake(x.w, c), S = H(c); return it.chars.every((ch, i) => S.has(ch) === it.write.includes(i)); })),
                 hand: dicPool('dic1').every(x => x.lv === 1 && dicMake(x.w, 1).write.length), all4: dicPool().length,
                 sets: sets.every(S => S.length === 10 && new Set(S.map(p => p.id)).size === 10 && S.every(p => { const it = hskItem(p); return it && it.id === p.id && p.c === 2 && L.find(x => x.id === p.id).lv === 2; })) }; }""")
    check(pool["n"] > 1000 and min(pool["per"]) > 100 and pool["ids"], "the sentences of the lists 3.0, each once, at each level", pool)
    check(pool["size"] and pool["level"], "five to fourteen characters, at the level of their word", pool)
    check(pool["write"], "by hand: the characters of the syllabus up to the level to write, the others given", pool)
    check(pool["hand"] and pool["sets"], "a level: its sentences only, ten distinct by set", pool)
    forms = page.evaluate("""() => { const dig = %s, bad = [];
        for (const x of dicList()) { const it = dicMake(x.w, 4), S = dicSyls(it.zh, it.py).S;
          for (const t of [it.py, dig(S), dig(S, '', true), dig(S, ' ', true).toUpperCase(), it.py.normalize('NFD')]) if (!dicJudge(it, t).ok) bad.push([it.zh, t]); }
        return bad.slice(0, 5); }""" % DIGITS)
    check(forms == [], "every sentence right typed with its tone marks, with digits (neutral bare or 5, apart or joined, capitals)", forms)
    rules = page.evaluate("""() => { const dig = %s, out = {};
        const find = pred => { for (const x of dicList()) { const it = dicMake(x.w, 4), S = dicSyls(it.zh, it.py).S, k = S.findIndex((s, i) => pred(s, i, S)); if (k >= 0) return { it, S, k }; } return null; };
        const run = (name, pred, f, text) => { const F = find(pred); if (!F) return; const t = text ? text(F) : dig(F.S, ' ', false, (x, k) => (k === F.k ? f(x) : x.t)), J = dicJudge(F.it, t);
          out[name] = { zh: F.it.zh, t, st: J.st[F.k], ok: J.ok, good: J.good, n: J.S.length, extra: J.extra, notes: J.notes.join(' | ') }; };
        run('yi', s => s.hz === '一' && s.t !== 1, () => 1);
        run('bu', s => s.hz === '不' && s.t === 2, () => 4);
        run('neutral', s => s.t === 5 && !/[一不]/.test(s.hz), () => 1);
        run('bare', s => s.t !== 5 && !/[一不]/.test(s.hz), () => 5);
        run('sandhi', (s, i, S) => s.t === 3 && S[i + 1] && S[i + 1].t === 3 && !/[一不]/.test(s.hz), () => 2);
        run('erApart', s => s.hz.length > 1 && s.hz.endsWith('儿'), null, F => dig(F.S).replace(/(\\S+)r(?=\\s|$)/, (m, a) => (m === dig([F.S[F.k]]) ? a + ' er' : m)));
        run('none', s => true, null, F => F.S.map(x => x.b).join(' '));
        run('missing', (s, i) => i === 1, null, F => dig(F.S.filter((_, i) => i !== 1)));
        run('extra', (s, i) => i === 0, null, F => dig(F.S) + ' ma5');
        run('other', (s, i) => i === 0 && s.b !== 'ta', null, F => dig([{ ...F.S[0], b: 'ta', hz: '他' }, ...F.S.slice(1)]));
        return out; }""" % DIGITS)
    yi, bu = rules.get("yi") or {}, rules.get("bu") or {}
    check(yi.get("st") == "tn" and "一 se lit avec son ton réel" in yi.get("notes", ""), "一 with its real tone: yī where it is yí or yì, a wrong tone, the rule said", yi)
    check(bu.get("st") == "tn" and "不 se lit bú devant un 4e ton" in bu.get("notes", ""), "不: bù where it is bú, a wrong tone, the rule said", bu)
    ne = rules.get("neutral") or {}
    check(ne.get("st") == "tn" and "Ton neutre" in ne.get("notes", ""), "a neutral tone given a tone: wrong, said", ne)
    ba = rules.get("bare") or {}
    check(ba.get("st") == "tn" and "sans chiffre ni accent compte comme ton neutre" in ba.get("notes", ""), "a syllable without its tone, beside others: neutral, so wrong", ba)
    sa = rules.get("sandhi") or {}
    check(sa.get("st") == "tn" and "Deux 3e tons de suite" in sa.get("notes", ""), "two 3rd tones: the first written 2, wrong (the pinyin keeps 3), said", sa)
    er = rules.get("erApart") or {}
    check(er.get("ok") and " er" in er.get("t", "") and "儿 se colle" in er.get("notes", ""), "儿 written apart: right, glued shown", er)
    no = rules.get("none") or {}
    check(not no.get("ok") and no.get("notes", "").startswith("Aucun ton noté") and "一 se lit" not in no.get("notes", ""), "no tone at all: not right, said once", no)
    mi, ex, ot = rules.get("missing") or {}, rules.get("extra") or {}, rules.get("other") or {}
    check(mi.get("st") == "miss" and mi.get("good") == mi.get("n", 0) - 1 and not mi.get("ok"), "a syllable left out", mi)
    check(ex.get("extra") == 1 and ex.get("good") == ex.get("n") and not ex.get("ok"), "a syllable in excess", ex)
    check(ot.get("st") == "ko" and ot.get("good") == ot.get("n", 0) - 1, "another syllable", ot)
    read = page.evaluate("() => ['na3r', 'lv4 nü3 jv2', 'lu:4', 'xi1an1', 'ni3hao3ma', 'zhe4rhen3', 'zhe4ren2'].map(t => dicRead(t).syl.map(x => x.b + x.t).join(' '))")
    check(read == ["nar3", "lü4 nü3 ju2", "lü4", "xi1 an1", "ni3 hao3 ma5", "zher4 hen3", "zhe4 ren2"], "what is typed read: 儿 after the digit, v and u: for ü, joined syllables", read)

    print("the dictation: the home")
    home = page.evaluate("""() => { const s = [...document.querySelectorAll('#hsk-home .section')].find(x => /Dictée/.test(x.querySelector('h2').textContent));
        return s && [s.querySelectorAll('.hsk-part[data-part="dic"][data-g]').length, !!s.querySelector('.btn[data-part="dic"]:not([data-g])'), s.querySelector('[data-dic][aria-checked="true"]').dataset.dic, s.innerText]; }""")
    check(home and home[0] == 4 and home[1] and home[2] == "main" and "0 sur" in nb(home[3]), "a row per level, all levels, by hand at first", home and home[:3])
    no_overflow(page, "dictation, the home")

    print("the dictation by hand")
    page.click('.hsk-part[data-part="dic"][data-g="dic1"]')
    page.wait_for_selector("#hsk-pad")
    page.wait_for_function("() => __said.length > 0")
    c = page.evaluate(DIC_CUR)
    check(page.evaluate("() => __said.length") == 1 and page.evaluate("() => __said[0].text") == c["zh"], "the sentence said as the page opens, once", page.evaluate("() => __said"))
    check("HSK 1" in nb(page.inner_text("#hsk-where")) and "Phrase 1 sur 10" in nb(page.inner_text("#hsk-page .hsk-n")), "the level, ten sentences", page.inner_text("#hsk-where"))
    cells = page.evaluate("() => [document.querySelectorAll('#hsk-page .dic-c.w').length, [...document.querySelectorAll('#hsk-page .dic-c.g, #hsk-page .dic-p')].map(x => x.textContent).join(''), document.querySelector('#hsk-page .dic-cells').textContent]")
    given = "".join(ch for i, ch in enumerate(c["chars"]) if i not in c["write"])
    check(cells[0] == len(c["write"]) and cells[1] == given and not any(c["chars"][i] in cells[2] for i in c["write"]), "the cells to write empty, the other characters and the punctuation given", (cells, c["zh"]))
    page.click('[data-hsk="d-slow"]')
    check(page.get_attribute('[data-hsk="d-slow"]', "aria-pressed") == "true" and page.evaluate("() => state.settings.hskDicLent"), "Plus lent: on")
    for k in range(3):
        page.click('[data-hsk="d-play"]')
    page.wait_for_function("() => __said.length === 4")
    rates = page.evaluate("() => __rates")
    check(rates[0] == 0.8 and all(r == 0.48 for r in rates[1:]), "heard again three times, slower", rates)
    check(page.is_disabled('[data-hsk="d-play"]') and "Plus d’écoute" in page.inner_text('[data-hsk="d-play"]'), "then no more", page.inner_text('[data-hsk="d-play"]'))
    page.click('[data-hsk="d-slow"]')
    check(not page.evaluate("() => state.settings.hskDicLent"), "Plus lent: off")
    no_overflow(page, "dictation by hand")
    page.click('[data-hsk="d-check"]')
    check("Écris d’abord" in page.inner_text("#toast") and page.evaluate("() => state.hskRun.chk.length") == 0, "Vérifier without a stroke: not an answer")
    for n, i in enumerate(c["write"]):
        if n:
            page.click('[data-hsk="d-next"]')
        check(page.get_attribute('#hsk-page .dic-c[data-n="%d"]' % n, "aria-current") == "true", "cell %d under way" % (n + 1)) if n < 2 else None
        draw(page, cdp, medians(page, c["chars"][i]))
    page.wait_for_timeout(100)
    inked = page.evaluate("() => [...document.querySelectorAll('#hsk-page .dic-c.w')].map(b => b.querySelectorAll('polyline').length)")
    check(all(inked) and len(inked) == len(c["write"]), "each drawing in its cell", inked)
    if len(c["write"]) > 1:
        check("Toutes les cases sont écrites" in nb(page.inner_text("#hsk-pad-hint")), "all written: said", page.inner_text("#hsk-pad-hint"))
    shot(page, "hsk-dictee-main")
    page.wait_for_timeout(900)
    page.reload()
    wait_ready(page)
    open_hsk(page)
    page.wait_for_selector("#hsk-pad")
    cdp = ctx.new_cdp_session(page)
    check(page.evaluate("() => [...document.querySelectorAll('#hsk-page .dic-c.w')].map(b => b.querySelectorAll('polyline').length)") == inked, "after a reload: the drawings still there")
    page.evaluate("() => { window.__rates = []; const s = speechSynthesis.speak; speechSynthesis.speak = u => { __rates.push(u.rate); s.call(speechSynthesis, u); }; }")
    page.click('[data-hsk="d-cell"][data-n="0"]')
    page.click('[data-hsk="d-check"]')
    page.wait_for_selector("#hsk-page .hsk-corr .hsk-verdict")
    check(page.inner_text("#hsk-page .hsk-verdict") == "Juste" and page.locator("#hsk-page .dic-c.ok").count() == len(c["write"]), "the characters drawn: right", page.inner_text("#hsk-page .hsk-corr"))
    corr = nb(page.inner_text("#hsk-page .dic-t"))
    check(c["zh"] in corr.replace("\n", "") and page.locator("#hsk-page .dic-t mark").count() == 0 and page.locator("#hsk-page .dic-h").count() == 0, "the sentence, its pinyin and translation, nothing marked", corr)
    check(not page.is_disabled('[data-hsk="d-play"]') and page.inner_text('[data-hsk="d-play"]').strip() == "Écouter", "corrected: heard as often as wanted")
    no_overflow(page, "dictation by hand, corrected")

    page.click('[data-hsk="next"]')
    page.wait_for_selector("#hsk-pad")
    c2 = page.evaluate(DIC_CUR)
    first = c2["chars"][c2["write"][0]]
    other = "谈" if first != "谈" else "顺"
    draw(page, cdp, medians(page, other))
    page.click('[data-hsk="d-check"]')
    page.wait_for_selector("#hsk-page .hand-model .steps svg")
    n2 = len(c2["write"])
    check(nb(page.inner_text("#hsk-page .hsk-verdict")) == "0 sur %d caractère%s" % (n2, "s" if n2 > 1 else ""), "another character, the others left empty: none right", page.inner_text("#hsk-page .hsk-verdict"))
    check(page.locator("#hsk-page .dic-h").count() == n2 and page.locator("#hsk-page .dic-t mark.dic-ko").count() == len({c2["chars"][i] for i in c2["write"]}) or page.locator("#hsk-page .dic-t mark.dic-ko").count() == n2,
          "each character missed marked in the sentence, beside its model", page.locator("#hsk-page .dic-h").count())
    say = nb(page.inner_text("#hsk-page .dic-h .hand-say"))
    check("« %s »" % other in say and page.locator("#hsk-page .dic-h .hand-me").count() == 1, "the drawing beside the model, the one it looks like said", say)
    shot(page, "hsk-dictee-main-corrigee")
    if n2 == 1:
        page.click('[data-hsk="d-count"]')
        check(page.inner_text("#hsk-page .hsk-verdict") == "Juste" and page.inner_text('[data-hsk="d-count"]') == "Compter faux", "Compter juste: the verdict overruled")
        page.click('[data-hsk="d-count"]')
        check(page.inner_text("#hsk-page .hsk-verdict") != "Juste", "Compter faux: back")
    else:
        page.click('[data-hsk="d-count"][data-n="0"]')
        check(nb(page.inner_text("#hsk-page .hsk-verdict")) == "1 sur %d caractères" % n2 and page.locator("#hsk-page .dic-c.ok").count() == 1, "Compter juste: one character more", page.inner_text("#hsk-page .hsk-verdict"))
        page.click('[data-hsk="d-count"][data-n="0"]')
        check(page.locator("#hsk-page .dic-c.ok").count() == 0, "Compter faux: back")

    page.click('[data-hsk="next"]')
    page.wait_for_selector("#hsk-pad")
    c3 = page.evaluate(DIC_CUR)
    page.click('[data-hsk="d-idk"]')
    page.wait_for_selector("#hsk-page .hand-model .steps svg")
    check(page.inner_text("#hsk-page .hsk-verdict") == "Pas de réponse" and page.locator("#hsk-page .dic-h").count() == len(c3["write"]) and page.locator("#hsk-page .hand-me").count() == 0,
          "Je ne sais pas: each character's model")
    page.click('[data-hsk="next"]')
    page.wait_for_selector("#hsk-pad")
    page.keyboard.press("Enter")
    check("Écris d’abord" in page.inner_text("#toast"), "Entrée: Vérifier")
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate("() => state.hskLog[0]")
    check(e["k"] == "dic" and e["g"] == "dic1" and e["ok"] == [c["id"]] and e["ko"] == [c2["id"], c3["id"]], "the result kept, with its level; the sentence not checked left out", e)
    check(nb(page.inner_text('[data-hsk="again"]')) == "Encore 10 phrases" and "Dictée · HSK 1" in nb(page.inner_text("#hsk-where")), "Encore 10 phrases", page.inner_text("#hsk-where"))
    page.click("#hsk-page .hsk-miss summary")
    page.wait_for_selector("#hsk-page .hsk-miss[open] .hand-model .steps svg")
    check(page.locator("#hsk-page .hsk-miss .hand-btns").count() == 0 and page.locator("#hsk-page .hsk-miss .oral-hear").count() == 2, "the corrections again at the end, to hear", page.locator("#hsk-page .hsk-miss .oral-hear").count())
    nxt = page.evaluate("() => [0, 1, 2].map(() => hskPick('dic', 10, 'dic1').map(p => p.id))")
    check(all(c["id"] not in s for s in nxt), "the next set: new sentences first", nxt[0][:3])
    page.click('#hsk-page [data-hsk="home"]')
    page.wait_for_selector("#hsk-home .hsk-part")
    row = nb(page.inner_text('.hsk-part[data-part="dic"][data-g="dic1"]'))
    check("1 sur" in row and "1/3" in row, "the home: one sentence right", row)

    print("the dictation in pinyin")
    page.click('[data-dic="py"]')
    check(page.evaluate("() => state.settings.hskDic") == "py" and page.get_attribute('[data-dic="py"]', "aria-checked") == "true", "En pinyin: chosen")
    check(page.evaluate("() => !('hskDic' in docOf(state).settings) && !('hskDicLent' in docOf(state).settings)"), "the way of writing, this device's own (not shared)")
    page.click('.btn[data-part="dic"]')
    page.wait_for_selector("#dic-py")
    page.wait_for_function("() => __said.length > 4")
    c = page.evaluate(DIC_CUR)
    check(page.evaluate("() => __said[__said.length - 1].text") == c["zh"] and page.locator("#hsk-page .dic-cells").count() == 0, "a sentence of any level, said; nothing of it shown")
    page.click('[data-hsk="d-check"]')
    check("Écris d’abord la phrase en pinyin" in nb(page.inner_text("#toast")), "Vérifier with nothing typed: not an answer")
    digits = page.evaluate("(S) => (%s)(S)" % DIGITS, c["S"])
    page.fill("#dic-py", digits)
    see = page.evaluate("() => document.querySelectorAll('#dic-see .t1, #dic-see .t2, #dic-see .t3, #dic-see .t4, #dic-see .t5').length")
    check(see == len(c["S"]), "what is typed shown as pinyin, a syllable each", (see, digits))
    shot(page, "hsk-dictee-pinyin")
    no_overflow(page, "dictation in pinyin")
    page.press("#dic-py", "Enter")
    page.wait_for_selector("#hsk-page .hsk-corr .hsk-verdict")
    check(page.inner_text("#hsk-page .hsk-verdict") == "Juste" and page.locator("#hsk-page .dic-errs").count() == 0, "typed with digits: right (Entrée)", (digits, page.inner_text("#hsk-page .hsk-corr")))
    page.click('[data-hsk="next"]')
    page.wait_for_selector("#dic-py")
    c2 = page.evaluate(DIC_CUR)
    page.fill("#dic-py", c2["py"])
    page.click('[data-hsk="d-check"]')
    page.wait_for_selector("#hsk-page .hsk-corr .hsk-verdict")
    check(page.inner_text("#hsk-page .hsk-verdict") == "Juste", "typed with tone marks: right", c2["py"])
    page.click('[data-hsk="next"]')
    page.wait_for_selector("#dic-py")
    c3 = page.evaluate(DIC_CUR)
    k = next(k for k, s in enumerate(c3["S"]) if s["t"] != 5 and not any(h in s["hz"] for h in "一不"))
    wrong = page.evaluate("([S, k]) => (%s)(S, ' ', false, (x, j) => (j === k ? x.t %% 4 + 1 : x.t))" % DIGITS, [c3["S"], k])
    page.fill("#dic-py", wrong)
    page.click('[data-hsk="d-check"]')
    page.wait_for_selector("#hsk-page .hsk-corr .hsk-verdict")
    n3 = len(c3["S"])
    errs = nb(page.inner_text("#hsk-page .dic-errs"))
    check(nb(page.inner_text("#hsk-page .hsk-verdict")) == "%d sur %d syllabes" % (n3 - 1, n3) and "ton faux" in errs and c3["S"][k]["hz"] in errs, "a wrong tone: the syllable named", (wrong, errs))
    check(page.locator("#hsk-page .dic-t mark.dic-tn").count() == len(c3["S"][k]["hz"]) and page.locator("#hsk-page .dic-t .hsk-py .dic-tn").count() == 1 and page.locator("#hsk-page .dic-mine .dic-tn").count() == 1,
          "marked in the sentence, its pinyin and the answer")
    shot(page, "hsk-dictee-pinyin-corrigee")
    page.evaluate("() => { state.settings.theme = 'dark'; applyLook(state.settings); }")
    shot(page, "hsk-dictee-pinyin-sombre")
    page.evaluate("() => { state.settings.theme = 'auto'; applyLook(state.settings); }")
    page.click('[data-hsk="next"]')
    page.wait_for_selector("#dic-py")
    page.fill("#dic-py", "wo3 shi4")
    page.wait_for_timeout(1000)
    page.reload()
    wait_ready(page)
    open_hsk(page)
    page.wait_for_selector("#dic-py")
    check(page.input_value("#dic-py") == "wo3 shi4", "after a reload: the text typed still there", page.input_value("#dic-py"))
    page.click('[data-hsk="d-idk"]')
    page.wait_for_selector("#hsk-page .hsk-corr .hsk-verdict")
    check(page.inner_text("#hsk-page .hsk-verdict") == "Pas de réponse" and page.locator("#hsk-page .dic-cells").count() == 0, "Je ne sais pas: the sentence")
    c4 = page.evaluate(DIC_CUR)
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate("() => state.hskLog[0]")
    check(e["k"] == "dic" and "g" not in e and e["ok"] == [c["id"], c2["id"]] and e["ko"] == [c3["id"], c4["id"]], "the result kept", e)
    norm = page.evaluate("() => normalizeState({ settings: { hskDic: 'x', hskDicLent: 'oui' } }).settings")
    check(norm.get("hskDic") == "main" and norm.get("hskDicLent") is True, "a way of writing unknown: by hand", norm)
    page.click('#hsk-page [data-hsk="home"]')
    page.wait_for_selector("#hsk-home .hsk-part")
    log = nb(last_results(page, "prac"))
    check("2/4" in nb(page.inner_text("#hsk-home")) and "Dictée" in log, "the home: the last result", log[:200])

    print("the dictation in the error notebook")
    today = page.evaluate("() => dayNum()")
    ko = page.evaluate("() => state.hskLog.filter(e => e.k === 'dic').flatMap(e => e.ko)")
    E = page.evaluate(ERRS, ko + [c["id"]])
    check(len(set(ko)) == 4 and all(E[q] and E[q]["b"] == 0 and E[q]["d"] == today + 1 for q in ko) and E[c["id"]] is None,
          "the sentences missed (by hand, in pinyin) enter the error notebook, due tomorrow; one right does not", E)
    page.evaluate(SHIFT, 1)
    open_hsk(page, "err")
    page.click('#err-box .err-group[data-err="dic"] summary')
    gist = nb(page.inner_text('#err-box .err-group[data-err="dic"]'))
    check("Dictée" in gist and page.locator('#err-box .err-group[data-err="dic"] li').count() == 4 and c3["zh"][:5] in gist, "the notebook: the sentences, by their start", gist)
    page.click('#err-box [data-part="err"]')
    page.wait_for_selector("#dic-py")
    run = page.evaluate("() => state.hskRun.pages.map(p => [p.k, p.c])")
    check(len(run) == 4 and all(x == ["dic", 4] for x in run), "Revoir: the four sentences, every character of the syllabus to write", run)
    check("Dictée · carnet d’erreurs" in nb(page.inner_text("#hsk-where")), "the part and the notebook on top", page.inner_text("#hsk-where"))
    first = None
    for n in range(4):
        page.wait_for_selector("#dic-py")
        d = page.evaluate(DIC_CUR)
        if n == 0:
            first = d["id"]
            page.fill("#dic-py", d["py"])
            page.click('[data-hsk="d-check"]')
        else:
            page.click('[data-hsk="d-idk"]')
        page.wait_for_selector("#hsk-page .hsk-corr .hsk-verdict")
        page.click('[data-hsk="next"]')
    page.wait_for_selector("#hsk-page .hsk-score")
    E = page.evaluate(ERRS, ko)
    check(E[first]["b"] == 1 and E[first]["d"] == today + 3 and all(E[q]["b"] == 0 and E[q]["n"] == 2 for q in ko if q != first),
          "right: its next step; missed again: back to its start", E)
    check(page.evaluate("() => errItem('dic:不是一句话') === null && errK('dic:不是一句话') === 'dic'"), "a sentence no longer in the lists: not asked")
    hand = page.evaluate("""() => { state.settings.hskDic = 'main'; const x = dicList().find(y => !dicMake(y.w, 4).write.length), R = x ? errItem(x.id) : 0;
        const y = dicList().find(z => dicMake(z.w, 4).write.length), S = errItem(y.id); state.settings.hskDic = 'py';
        return [R, S && S.it.c, S && hskPage('dic', S.it).c]; }""")
    check(hand[0] in (None, 0) and hand[1:] == [4, 4], "by hand: a sentence with nothing to write not asked; the others, every character to write", hand)
    page.click('#hsk-page [data-hsk="home"]')
    page.wait_for_selector("#hsk-home:not([hidden]) [data-menu]")

    print("the dictation without a voice")
    open_hsk(page, "dic")
    page.evaluate("() => { tts.ok = false; renderHskHome(); }")
    mute = page.evaluate("""() => { const s = [...document.querySelectorAll('#hsk-home .section')].find(x => /Dictée/.test(x.querySelector('h2').textContent));
        return [s.querySelectorAll('[data-part="dic"]').length, s.querySelectorAll('[data-part="hand"], [data-part="phr"]').length, s.innerText]; }""")
    check(mute[0] == 0 and mute[1] == 2 and "Pas de voix" in mute[2], "no voice: said, something else offered", mute)
    page.evaluate("() => hskStart('part', 'dic')")
    page.wait_for_selector("#hsk-page .hsk-n")
    check(page.locator("#dic-py, #hsk-pad, [data-hsk='d-check']").count() == 0 and "Pas de voix" in page.inner_text("#hsk-page") and page.locator('#hsk-page [data-part="hand"]').count() == 1,
          "a dictation begun without a voice: nothing to write, something else offered")
    page.click('#hsk-page [data-part="hand"]')
    page.wait_for_selector("#hsk-pad")
    check(page.evaluate("() => state.hskRun.k") == "hand", "the characters by hand instead")
    page.evaluate("() => { tts.ok = true; }")
    ctx.close()

    ctx, page = new_page(browser, errors, size=(1366, 768), mobile=False)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    open_hsk(page, "dic")
    page.click('[data-dic="py"]')
    page.click('.hsk-part[data-part="dic"][data-g="dic3"]')
    page.wait_for_selector("#dic-py")
    check(page.evaluate("() => document.activeElement && document.activeElement.id") == "dic-py", "on a computer: the field ready")
    shot(page, "hsk-dictee-ordinateur")
    ctx.close()
    httpd.shutdown()


def speech_wav(path):
    """A voice for the fake microphone: 0.9 s of a tone, then 3.2 s of silence, again and again."""
    rate = 16000
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        tone = [int(9000 * math.sin(2 * math.pi * 220 * t / rate)) for t in range(int(rate * .9))]
        w.writeframes(struct.pack("<%dh" % len(tone), *tone) + bytes(2 * int(rate * 3.2)))


NO_MIC = "navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('no', 'NotAllowedError'));"
TURN = """() => { const it = hskItem(state.hskRun.pages[0]), t = it.tours[oral.at]; return { phase: oral.phase, at: oral.at, opts: t && t.o ? t.o.length : 0,
    me: oral.log.filter(x => x.me).length, them: oral.log.filter(x => x.them).map(x => x.them.zh) }; }"""


def speaking(p, errors):
    """HSK 4 (3.0): speaking and conversations, with a fake microphone (a tone, a silence)."""
    wav = os.path.join(SORTIE, "voix.wav")
    speech_wav(wav)
    site = fresh_copy("site-hsk-oral")
    httpd, url = serve(site)
    browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-audio-capture=" + wav])
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    print("HSK 4 (3.0): speaking")
    sys.path.insert(0, os.path.join(REPO, "outils"))
    import oral as tool
    data = tool.load()
    check(tool.problems(data) == [], "exos/oral4.json: no problem", tool.problems(data)[:3])
    check(len(data["rep"]) >= 20 and len(data["img"]) >= 10 and len(data["ask"]) >= 20 and len(data["dia"]) >= 16, "texts, pictures, questions, conversations")
    open_hsk(page, "dia")
    home = nb(page.inner_text("#hsk-home"))
    check(page.locator('.hsk-part[data-part="dia"]').count() == len(data["dia"]) and home.count("jamais faite") == len(data["dia"]) and page.locator('.hsk-part[data-part="rep"]').count() == 0,
          "Pratique › Conversations: the conversations, nothing of the test")
    no_overflow(page, "home, conversations")
    open_hsk(page, "oral")
    home = nb(page.inner_text("#hsk-home"))
    check("0 sur %d réussis" % sum(x["id"] not in KEPT for x in data["rep"]) in home and page.locator('.hsk-part[data-part="dia"]').count() == 0,
          "HSK › Oral: the three parts of the test, no conversation")
    no_overflow(page, "home, speaking")

    page.click('.hsk-part[data-part="rep"]')
    page.wait_for_selector('#hsk-page [data-hsk="o-speak"]')
    it = page.evaluate("() => hskItem(state.hskRun.pages[0])")
    said = page.evaluate("() => __said.map(x => x.text)")
    check(said == [it["t"]["zh"]] and it["t"]["zh"][:8] not in page.inner_text("#hsk-page"), "a text heard, not shown", said)
    page.click('[data-hsk="o-listen"]')
    page.wait_for_function("() => __said.length === 2")
    page.wait_for_selector('#hsk-page [data-hsk="o-speak"]')
    page.click('[data-hsk="o-speak"]')
    page.wait_for_selector("#oral-lv")
    page.wait_for_function("() => parseFloat((document.querySelector('#oral-lv').style.transform.match(/[0-9.]+/) || [0])[0]) > 0.1", timeout=10000)
    page.wait_for_timeout(600)                     # (a recording long enough to be checked)
    check(page.inner_text("#oral-t")[:2] == "0:" and int(page.inner_text("#oral-t")[2:]) >= 28, "forty seconds, the level of the voice", page.inner_text("#oral-t"))
    page.click('[data-hsk="o-done"]')
    page.wait_for_selector("#hsk-page .oral-rate")
    take = page.evaluate("() => { const t = [...oral.takes.values()][0]; return [oral.takes.size, !!t && t.sec > 0.2 && t.url.startsWith('blob:'), mic.stream]; }")
    check(take == [1, True, None], "recorded, the microphone released", take)
    check(it["t"]["zh"] in page.inner_text("#hsk-page") and page.locator(".oral-mine").count() == 1, "then the text, and one's own voice")
    page.click(".oral-mine")
    page.wait_for_function("() => oral.audio && !oral.audio.error && document.querySelector('.oral-mine.playing')")
    page.click('[data-hsk="o-rate"][data-v="0"]')
    check(page.inner_text("#hsk-page .hsk-verdict") == "À refaire", "judged by the learner")
    no_overflow(page, "a text said again")
    page.click('[data-hsk="next"]')
    page.wait_for_function("() => state.hskRun.i === 1 && document.querySelector('[data-hsk=\"o-speak\"]')")
    page.click('[data-hsk="o-speak"]')
    page.wait_for_selector("#oral-lv")
    page.click('.tab[data-view="words"]')
    page.wait_for_function("() => !mic.stream && !oral.tick")
    check(True, "another view: the microphone and the time stop")
    page.click('.tab[data-view="hsk"]')
    page.wait_for_selector('#hsk-page [data-hsk="o-speak"]')
    check(page.evaluate("() => oral.phase") == "ready", "back: the question again from its start")
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate("() => state.hskLog[0]")
    check(e["k"] == "rep" and e["ok"] == [] and len(e["ko"]) == 1 and "sur 1" in nb(page.inner_text(".hsk-score")), "the result kept", e)
    page.click('[data-hsk="home"]')

    page.click('.hsk-part[data-part="img"]')
    page.wait_for_selector(".oral-img")
    page.wait_for_function("() => document.querySelector('.oral-img').naturalWidth > 0")
    check(page.inner_text("#oral-t") in ("3:00", "2:59", "2:58") and page.locator(".oral-ideas").count() == 0, "a picture, three minutes to prepare", page.inner_text("#oral-t"))
    page.click('[data-hsk="o-ideas"]')
    check(page.locator(".oral-ideas ol li").count() >= 3 and page.locator(".oral-ideas .hsk-wd").count() >= 5 and page.inner_text("#oral-t")[1] == ":", "Des idées: a plan and words, the time going on")
    no_overflow(page, "a picture")
    shot(page, "hsk-oral-image")
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-home .hsk-part")
    page.click('.hsk-part[data-part="ask"]')
    page.wait_for_selector(".oral-q")
    q = page.evaluate("() => hskItem(state.hskRun.pages[0]).q")
    check(q["zh"] in page.inner_text(".oral-q") and nb(q["fr"])[:8] not in nb(page.inner_text(".oral-q")) and page.inner_text("#oral-t").startswith("3:"), "a question, 3 min 30 to prepare")
    page.click('[data-hsk="o-text"]')
    check(nb(q["fr"])[:8] in nb(page.inner_text(".oral-q")), "its pinyin and translation on demand")
    page.evaluate("() => { hsk.pace = 0.002; oralGo(); }")
    page.wait_for_function("() => !oral.tick")
    check(page.evaluate("() => oral.phase") == "prep", "a practice: the time up, the learner speaks when ready")
    page.evaluate("() => { hsk.pace = 1; }")
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-home .hsk-part")

    print("HSK 4 (3.0): conversations")
    open_hsk(page, "dia")
    page.evaluate("() => { __said.length = 0; hsk.pace = 0.05; }")
    page.click('.hsk-part[data-g="dia-hotel"]')
    page.wait_for_selector('[data-hsk="o-dia"]')
    d = page.evaluate("() => hskItem(state.hskRun.pages[0])")
    check("réceptionniste" in page.inner_text("#hsk-page"), "who one is, what to do")
    page.click('[data-hsk="o-dia"]')
    page.wait_for_selector('[data-hsk="o-pick"]')
    check(page.evaluate("() => __said.map(x => [x.text, x.voice])") == [[d["tours"][0]["zh"], "Tingting"]] and d["tours"][0]["zh"] not in page.inner_text("#hsk-page"),
          "the other speaks first (a woman's voice), its text hidden")
    page.click('[data-hsk="o-line"]')
    check(d["tours"][0]["zh"] in page.inner_text("#hsk-page"), "Voir le texte")
    check(page.locator('[data-hsk="o-pick"]').count() == 2, "two things to answer")
    page.click('[data-hsk="o-pick"][data-n="1"]')
    page.click('[data-hsk="o-turn"]')
    page.wait_for_selector('[data-hsk="o-turndone"]')
    page.wait_for_function("() => mic.stream")
    page.wait_for_timeout(300)
    page.click('[data-hsk="o-turndone"]')
    page.wait_for_selector("#hsk-page .oral-rate")
    opt = d["tours"][1]["o"][1]
    check(opt["r"][0]["zh"] in page.inner_text("#hsk-page") and page.locator(".oral-mine").count() == 1, "the answer, beside its model")
    page.click('[data-hsk="o-rate"][data-v="1"]')
    page.wait_for_selector('[data-hsk="o-turn"]')
    t = page.evaluate(TURN)
    check(t["them"] == [d["tours"][0]["zh"], opt["then"][0]["zh"], d["tours"][2]["zh"]], "the other answers to that choice, then goes on", t)
    turns = sum(1 for x in d["tours"] if x.get("o"))
    for n in range(1, turns):
        page.wait_for_function("() => oral.phase === 'you'")
        if page.evaluate(TURN)["opts"] > 1:
            page.click('[data-hsk="o-pick"][data-n="0"]')
        page.click('[data-hsk="o-turn"]')
        page.wait_for_selector('[data-hsk="o-turndone"]')
        page.click('[data-hsk="o-turndone"]')
        page.wait_for_selector("#hsk-page .oral-rate")
        page.click('[data-hsk="o-rate"][data-v="%d"]' % (0 if n == 2 else 1))
    page.wait_for_selector('[data-hsk="o-end"]')
    check(d["tours"][-1]["zh"] in page.inner_text("#hsk-page") and page.locator(".oral-rate").count() == turns, "the end: the whole conversation, each answer judged")
    no_overflow(page, "a conversation, the end")
    shot(page, "hsk-conversation-fin")
    page.click('[data-hsk="o-end"]')
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate("() => state.hskLog[0]")
    check(e["k"] == "dia" and e["g"] == "dia-hotel" and len(e["ok"]) == turns - 1 and e["ko"] == ["dia-hotel.2"], "the result kept, turn by turn", e)
    page.click('[data-hsk="home"]')
    check("%d/%d" % (turns - 1, turns) in page.inner_text('.hsk-part[data-g="dia-hotel"]') and "À l’hôtel" in last_results(page, "prac"), "the home: its last result")

    page.click('[data-talk="suite"]')
    page.click('.hsk-part[data-g="dia-taxi"]')
    page.wait_for_selector('[data-hsk="o-dia"]')
    page.click('[data-hsk="o-dia"]')
    page.wait_for_function("() => oral.log.filter(x => x.me).length >= 2", timeout=40000)
    t = page.evaluate(TURN)
    check(page.evaluate("() => oral.takes.size") >= 2 and len(t["them"]) >= 2 and page.evaluate("() => __said.slice(-1)[0].voice") == "Li-Mu",
          "all at once: the microphone opens by itself, closes at the silence, the other goes on (a man's voice)", t)
    page.click("#hsk-stop")
    page.wait_for_selector('[data-hsk="o-end"]')
    told = page.evaluate("() => oral.log.filter(x => x.me).length")
    check(page.locator(".oral-rate").count() == told and page.evaluate("() => mic.stream") is None, "Arrêter: what was said so far, heard again")
    page.click('[data-hsk="o-end"]')
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate("() => state.hskLog[0]")
    check(len(e["ok"]) == told and len(e["ok"]) + len(e["ko"]) == page.evaluate("() => diaTurns(HSK_BY.get('dia-taxi')).length"), "the turns not said count as missed", e)
    page.click('[data-hsk="home"]')
    page.evaluate("() => { let n = 0; mic.keep = mic.start; mic.start = async (l, quiet, idle) => { n++; setTimeout(n === 1 ? idle : quiet, 60); return true; }; }")
    page.click('.hsk-part[data-g="dia-medecin"]')
    page.wait_for_selector('[data-hsk="o-dia"]')
    page.click('[data-hsk="o-dia"]')
    page.wait_for_function("() => oral.log.filter(x => x.me).length >= 2", timeout=15000)
    t = page.evaluate(TURN)
    check("没听清楚" in t["them"][1] and sum("没听清楚" in x for x in t["them"]) == 1, "nothing said: the other asks again, once", t)
    page.evaluate("() => { mic.start = mic.keep; }")
    page.click("#hsk-stop")
    page.wait_for_selector('[data-hsk="o-end"]')
    page.click('[data-hsk="o-end"]')
    page.click('[data-hsk="home"]')
    page.click('[data-talk="pas"]')

    print("HSK 4 (3.0): mock speaking test")
    open_hsk(page, "oral")
    page.evaluate("() => { hsk.pace = 0.004; __said.length = 0; }")
    page.click('[data-part="oral"]')
    page.wait_for_selector('[data-hsk="o-end"]', timeout=40000)
    run = page.evaluate("() => state.hskRun.pages.map(p => p.k).join(' ')")
    check(run == "rep rep img ask ask" and page.evaluate("() => oral.takes.size") == 5, "two texts, a picture, two questions, each recorded, with the exam's times", run)
    check(page.evaluate("() => __said.length") == 2 and page.locator(".oral-item").count() == 5 and page.locator('.oral-rate .on[data-v="1"]').count() == 5, "each text heard once; all judged at the end")
    page.locator(".oral-item").nth(3).locator('[data-v="0"]').click()
    no_overflow(page, "mock speaking test, the end")
    page.click('[data-hsk="o-end"]')
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate("() => state.hskLog[0]")
    check(e["k"] == "oral" and len(e["ok"]) == 4 and len(e["ko"]) == 1 and e["ko"][0].startswith("ask-"), "its result kept", e)
    page.click('[data-hsk="home"]')
    check("Oral blanc" in last_results(page), "the last results name it")
    page.evaluate("() => { hsk.pace = 0.02; }")
    page.click('[data-part="oral"]')
    page.wait_for_function("() => state.hskRun.i === 2", timeout=20000)
    page.click("#hsk-stop")
    page.wait_for_selector('[data-hsk="o-end"]')
    check(page.locator(".oral-item").count() == 2, "Arrêter: the two texts already said")
    page.click('[data-hsk="o-end"]')
    page.wait_for_selector("#hsk-page .hsk-score")

    back = page.evaluate("""() => {
        const e = k => ({ start: { hand: 41, rep: 43, dia: 45 }[k], at: 46, k, ...(k === 'dia' ? { g: 'dia-taxi' } : {}), ok: [k + ':x'], ko: [] });
        state.hskLog = cleanHskLog([e('hand'), e('rep'), e('dia'), { start: 47, at: 48, k: 'exam', ok: ['e2-001'], ko: [], pts: [1, 2, 3] }]); state.cards = { a: { b: 1 } };
        const base = docOf(state), only = (m, ks) => Object.fromEntries(Object.entries(m).filter(([, x]) => ks.includes(x.k)));
        const old = { ...clone(base), hskLog: only(base.hskLog, ['hand', 'exam']) };   // a version from before the speaking
        const m = mergeDocs(base, clone(base), old), s = normalizeState({ v: 2, sched: 1, settings: { delays: [1, 3], hskTalk: 'x' }, hskLog: [e('dia')] });
        return [!!m.hskLog[41], !!m.hskLog[43], m.hskLog[45] && m.hskLog[45].g, s.settings.hskTalk, s.hskLog[0].g]; }""")
    check(back == [True, True, "dia-taxi", "pas", "dia-taxi"], "results dropped by an older version come back, kind by kind", back)
    ctx.close()

    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE + NO_MIC)
    page.goto(url)
    wait_ready(page)
    open_hsk(page, "oral")
    page.click('.hsk-part[data-part="rep"]')
    page.wait_for_selector('#hsk-page [data-hsk="o-speak"]')
    page.click('[data-hsk="o-speak"]')
    page.wait_for_selector(".oral-nomic")
    check("Micro refusé" in nb(page.inner_text(".oral-nomic")) and page.inner_text("#oral-t").startswith("0:"), "no microphone: said so, the time runs")
    page.click('[data-hsk="o-done"]')
    page.wait_for_selector("#hsk-page .oral-rate")
    check(page.locator(".oral-mine").count() == 0, "then the model, without a recording")
    ctx.close()
    browser.close()
    httpd.shutdown()


def whisper(url, **set):
    """The fake Whisper of the local server: set it (text, fail, wait, off), or read its calls."""
    from test_sync import local_json
    return local_json(url, "/__whisper", "PUT", set) if set else local_json(url, "/__whisper")


def speak_rep(page):
    """A text of the speaking test: heard, said into the fake microphone (a tone heard), « J'ai fini »."""
    page.click('.hsk-part[data-part="rep"]')
    page.wait_for_selector('#hsk-page [data-hsk="o-speak"]')
    page.click('[data-hsk="o-speak"]')
    page.wait_for_selector("#oral-lv")
    page.wait_for_function("() => parseFloat((document.querySelector('#oral-lv').style.transform.match(/[0-9.]+/) || [0])[0]) > 0.1", timeout=10000)
    page.wait_for_timeout(700)
    page.click('[data-hsk="o-done"]')
    page.wait_for_selector("#hsk-page .oral-rate")
    return page.evaluate("() => { const p = state.hskRun.pages[0]; return { id: p.id, t: hskItem(p).t }; }")


def end_rep(page, home=True):
    """The page judged if it is not (√), the exercise stopped, its result, back home."""
    if page.locator('[data-hsk="o-rate"]').count() and page.locator('.oral-rate .on').count() == 0:
        page.click('[data-hsk="o-rate"][data-v="1"]')
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-page .hsk-score")
    if home:
        page.click('[data-hsk="home"]')


def hearing(p, errors):
    """HSK 4 (3.0): the pronunciation checked online by Whisper, through the local sync server (a fake Whisper), with a fake
    microphone: off at first (nothing sent), the text understood beside the text expected, a turn of a conversation, the
    server without Workers AI, offline, without a code."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from test_sync import start_server
    srv, SURL = start_server()
    wav = os.path.join(SORTIE, "voix.wav")
    speech_wav(wav)
    site = fresh_copy("site-hsk-whisper")
    httpd, url = serve(site)
    browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-audio-capture=" + wav])
    mine = []                                       # (the server's 501, without Workers AI, is expected)
    ctx, page = new_page(browser, mine)
    ctx.add_init_script(VOICE)
    try:
        page.goto(url)
        wait_ready(page)
        print("HSK 4 (3.0): pronunciation checked online (Whisper)")
        page.click('.tab[data-view="settings"]')
        check(page.get_attribute("#sw-hear", "aria-checked") == "false" and page.is_disabled("#sw-hear") and "code commun" in nb(page.inner_text("#hear-info")),
              "Réglages: off, and only with a code of sync")
        info = nb(page.inner_text("#hear-info"))
        check("Cloudflare" in info and "Guillaume" in info and "pas tes tons" in info, "it says where the voice goes, and what Whisper judges", info)
        page.evaluate("""async (u) => { writeSyncCfg({ url: u, code: 'test-whisper-42', key: await sha256('xingyinyi:testwhisper42'), at: 0, err: '', listsAt: 0, listsH: '' });
            for (let i = 0; i < 200 && syncBusy; i++) await new Promise(r => setTimeout(r, 50)); await syncNow(true); renderSettings(); }""", SURL)
        check(page.evaluate("() => !!syncCfg().at") and not page.is_disabled("#sw-hear") and page.get_attribute("#sw-hear", "aria-checked") == "false",
              "a code: the switch can be turned on, still off")
        print("  off")
        page.evaluate("() => { const s = mic.start; mic.start = function (...a) { window.__micopt = a[3] || {}; return s.apply(this, a); }; }")
        open_hsk(page, "oral")
        check("reste sur l’appareil" in page.inner_text("#hsk-home"), "the home: the voice stays on the device")
        r = speak_rep(page)
        page.wait_for_timeout(400)
        check(page.locator(".hear").count() == 0 and whisper(SURL)["calls"] == 0 and page.evaluate("() => window.__micopt.pcm") is False,
              "off: nothing sent, the samples not even gathered")
        end_rep(page)

        print("  on: a text said again")
        page.click('.tab[data-view="settings"]')
        page.click("#sw-hear")
        check(page.evaluate("() => state.settings.hskHear") and page.get_attribute("#sw-hear", "aria-checked") == "true" and
              not page.evaluate("() => 'hskHear' in docOf(state).settings"), "on, for this device only (not in the shared document)")
        open_hsk(page, "oral")
        check("Whisper" in page.inner_text("#hsk-home"), "the home says the recordings go to Whisper")
        whisper(SURL, text="", wait=600)
        r = speak_rep(page)
        zh = r["t"]["zh"]
        hz = [i for i, c in enumerate(zh) if han(c)]
        check(len(hz) > 20, "a text of more than 20 characters", zh)
        page.wait_for_selector(".hear")
        check("Whisper écoute" in page.inner_text(".hear"), "while Whisper listens: said so", page.inner_text(".hear"))
        page.wait_for_function("() => !document.querySelector('.hear').textContent.includes('écoute')")
        check("Rien de compris" in page.inner_text(".hear"), "nothing understood: said so", page.inner_text(".hear"))
        # what Whisper « understood » now: two characters left out, one heard as another, one more at the end
        heard = zh[:hz[1]] + zh[hz[3]:hz[8]] + "龘" + zh[hz[8] + 1:] + "啊"
        whisper(SURL, text=heard)
        page.click('[data-hsk="o-open"]')            # « Recommencer »: said again
        page.wait_for_selector('#hsk-page [data-hsk="o-speak"]')
        page.click('[data-hsk="o-speak"]')
        page.wait_for_function("() => parseFloat((document.querySelector('#oral-lv').style.transform.match(/[0-9.]+/) || [0])[0]) > 0.1", timeout=10000)
        page.wait_for_timeout(700)
        page.click('[data-hsk="o-done"]')
        page.wait_for_selector(".hear .hear-score")
        w = whisper(SURL)
        last = w["last"] or {}
        check(w["calls"] == 2 and last.get("language") == "zh" and last.get("rate") == 16000 and 0.5 < last.get("sec", 0) < 4,
              "the recording sent as a WAV of 16 kHz, its silence cut, Chinese asked", w)
        txt = nb(page.inner_text(".hear"))
        n = len(hz)
        marks = [page.locator(".hear .hear-cmp .h-miss").count(), page.locator(".hear .hear-cmp ruby.h-ko").count(), page.locator(".hear .hear-said .h-x").count()]
        check(marks == [2, 1, 1] and page.locator(".hear .hear-key .zh").count() == 3, "the characters left out, the one heard as another, the one too many; their key", marks)
        check("龘" in page.inner_text(".hear ruby.h-ko rt") and ("%d caractères entendus sur %d" % (n - 3, n)) in txt, "what Whisper wrote above it; the count", txt[:300])
        check("pas si tes tons sont justes" in txt and "Tes tons" in txt and "oublié" in txt and "en trop" in txt, "the key, and what Whisper does not judge")
        check(page.evaluate("(q) => state.hskRun.ans[q]", r["id"]) is None and page.locator(".oral-rate").count() == 1, "the learner still judges")
        no_overflow(page, "a text said again, checked by Whisper")
        shot(page, "hsk-oral-whisper")
        page.locator(".hear").screenshot(path=os.path.join(SORTIE, "captures", "hsk-oral-whisper-detail.png"))
        page.click('[data-hsk="o-rate"][data-v="1"]')
        check(page.locator(".hear .hear-score").count() == 1 and page.evaluate("(q) => state.hskRun.ans[q]", r["id"]) == 1, "judged: the comparison stays")
        dark = page.evaluate(CONTRAST, ".hear .hsk-lbl, .hear .hear-note, .hear .h-miss, .hear rt")
        check(dark == [], "the comparison readable in every theme", dark)
        end_rep(page)

        print("  the comparison")
        u = page.evaluate("""() => [hearRel('她', '他'), hearRel('卖', '买'), hearRel('龘', '我'), hearRel('二', '两'), hearRel('的', '得'),
            hearAlign([...'我去卖东西'], { zh: '我去买东西。', py: 'Wǒ qù mǎi dōngxi.' }).chars.map(x => x.k).join(' '),
            hearNums('我有2个，3.5公里，50%，2026年，105个', '二零二六'), zhNum(10), zhNum(1010)]""")
        check(u == ["same", "tone", "ko", "ok", "same", "ok ok tone ok ok", "我有二个，三点五公里，百分之五十，二零二六年，一百零五个", "十", "一千零一十"],
              "same sound, same syllable with another tone, another character; figures in characters", u)
        wv = page.evaluate("""() => { const r = 48000, d = new Float32Array(r * 3);
            for (let i = r; i < r * 1.5; i++) d[i] = 0.05 * Math.sin(2 * Math.PI * 200 * i / r);
            const w = hearWav({ data: d, rate: r }), v = new DataView(w);
            return [v.getUint32(24, true), (w.byteLength - 44) / 32000, Math.max(...new Int16Array(w.slice(44))), hearWav({ data: new Float32Array(r), rate: r })]; }""")
        check(wv[0] == 16000 and 1.0 < wv[1] < 1.2 and 15500 < wv[2] < 17000 and wv[3] is None, "the WAV: 16 kHz, the silence around cut, the level raised (ten times at most); silence: nothing", wv)

        print("  a conversation, step by step")
        d = page.evaluate("() => HSK_BY.get('dia-hotel')")
        model = d["tours"][1]["o"][1]["r"][0]["zh"]
        whisper(SURL, text=model)
        open_hsk(page, "dia")
        page.click('.hsk-part[data-g="dia-hotel"]')
        page.click('[data-hsk="o-dia"]')
        page.wait_for_selector('[data-hsk="o-pick"]')
        page.click('[data-hsk="o-pick"][data-n="1"]')
        page.click('[data-hsk="o-turn"]')
        page.wait_for_function("() => parseFloat(((document.querySelector('#oral-lv') || {}).style || { transform: '' }).transform.match(/[0-9.]+/) || [0]) > 0.1", timeout=10000)
        page.wait_for_timeout(700)
        page.click('[data-hsk="o-turndone"]')
        page.wait_for_selector(".dia-you .hear .hear-score")
        m = sum(1 for c in model if han(c))
        txt = nb(page.inner_text(".dia-you .hear"))
        check(("%d caractères entendus sur %d" % (m, m)) in txt and "réponse modèle" in txt and page.locator(".hear :is(.h-miss,.h-ko,.h-tone,.h-x)").count() == 0,
              "the turn understood as its model: all heard", txt[:200])
        page.click('[data-hsk="o-rate"][data-v="1"]')
        page.wait_for_selector('[data-hsk="o-turn"], [data-hsk="o-pick"]')
        page.click("#hsk-stop")
        page.wait_for_selector('[data-hsk="o-end"]')
        check(page.locator(".dia .hear .hear-score").count() == 1, "the end of the conversation: beside the turn")
        page.click('[data-hsk="o-end"]')
        page.wait_for_selector("#hsk-page .hsk-score")
        page.click('[data-hsk="home"]')

        print("  a server without Workers AI, offline, without a code")
        open_hsk(page, "oral")
        whisper(SURL, off=True)
        calls = whisper(SURL)["calls"]
        speak_rep(page)
        page.wait_for_function("() => document.querySelector('.hear') && document.querySelector('.hear').textContent.includes('impossible')")
        check("liaison Workers AI" in nb(page.inner_text(".hear")) and page.locator(".oral-rate").count() == 1 and whisper(SURL)["calls"] == calls,
              "no Workers AI: said so, the learner judges as before", page.inner_text(".hear"))
        end_rep(page)
        whisper(SURL, text="你好。")
        ctx.set_offline(True)
        page.evaluate("() => { window.__fetches = 0; const f = window.fetch; window.fetch = (...a) => { if (String(a[0]).includes('/ecoute')) window.__fetches++; return f(...a); }; }")
        speak_rep(page)
        page.wait_for_timeout(500)
        check(page.locator(".hear").count() == 0 and page.evaluate("() => window.__fetches") == 0, "offline: nothing sent, nothing shown")
        ctx.set_offline(False)
        end_rep(page)
        page.evaluate("() => { writeSyncCfg(null); writeBase(0, null); }")
        speak_rep(page)
        page.wait_for_timeout(500)
        check(page.locator(".hear").count() == 0 and page.evaluate("() => window.__fetches") == 0, "without a code: nothing sent")
        end_rep(page, False)
        page.click('.tab[data-view="settings"]')
        check(page.is_disabled("#sw-hear") and page.get_attribute("#sw-hear", "aria-checked") == "false", "Réglages: the switch waits for a code")
    finally:
        errors.extend(e for e in mine if not re.search(r"501|Not Implemented|ERR_INTERNET_DISCONNECTED|Failed to fetch|net::", e))
        ctx.close()
        browser.close()
        httpd.shutdown()
        srv.terminate()


def al_rec(page, s=None):
    """« Lire à voix haute »: the sentence marked (s) recorded, a voice heard (a tone of the fake microphone)."""
    page.wait_for_function("(s) => rd.al && rd.al.ph === 'rec' && (s === null || rd.al.s === s)", arg=s, timeout=10000)
    page.wait_for_function("() => parseFloat(((document.querySelector('#oral-lv') || {}).style || { transform: '' }).transform.match(/[0-9.]+/) || [0]) > 0.1", timeout=10000)
    page.wait_for_timeout(700)


def aloud(p, errors):
    """Pratique › Lectures, « Lire à voix haute »: a text read sentence by sentence into the fake microphone, each sentence kept and
    sent to the fake Whisper of the local server (or not, the setting off), what it understood under each sentence, « Pause »,
    « Relire » one sentence alone, the summary at the end, « Ma voix », « Le modèle », the recording stopped by another tab, all
    forgotten with the text, the microphone refused."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from test_sync import start_server
    srv, SURL = start_server()
    wav = os.path.join(SORTIE, "voix.wav")
    speech_wav(wav)
    site = fresh_copy("site-hsk-voixhaute")
    httpd, url = serve(site)
    browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-audio-capture=" + wav])
    mine = []                                       # (the server's 501, without Workers AI, is expected)
    ctx, page = new_page(browser, mine)
    ctx.add_init_script(VOICE)
    panel = lambda: nb(page.inner_text("#rd-alp"))
    try:
        page.goto(url)
        wait_ready(page)
        print("Pratique: reading aloud")
        page.evaluate("""async (u) => { writeSyncCfg({ url: u, code: 'test-voix-haute', key: await sha256('xingyinyi:testvoixhaute'), at: 0, err: '', listsAt: 0, listsH: '' });
            for (let i = 0; i < 200 && syncBusy; i++) await new Promise(r => setTimeout(r, 50)); await syncNow(true); }""", SURL)
        page.evaluate("() => { const s = mic.start; mic.start = function (...a) { window.__micopt = a[3] || {}; return s.apply(this, a); }; }")
        open_hsk(page, "lec")
        check("Lire à voix haute" in nb(page.inner_text("#hsk-home")), "the home says the texts can be read aloud")
        page.click('[data-rd-g="r3"]')
        page.wait_for_selector("#hsk-read .rd-list")
        tid = page.evaluate("""() => { for (const it of rdPool('r3')) { rdGo('r3', it.id); const L = alList();
            if (L.length >= 3 && L.length <= 4 && L.every(s => !/\\d/.test(rd.sents[s].zh)) && L.slice(0, 2).every(s => [...rd.sents[s].zh].filter(isHan).length >= 6)) return it.id; } return null; }""")
        check(tid, "a text of three or four sentences")
        page.click('#hsk-read [data-rd="list"]')
        page.click('#hsk-read .rd-list [data-rd-id="%s"]' % tid)
        page.wait_for_selector("#rd-text .rw")
        sents = page.evaluate("() => alList().map(s => [s, rd.sents[s].zh])")
        n, S = len(sents), [s for s, _ in sents]
        size = lambda z: sum(1 for c in z if han(c))
        check(page.locator('#hsk-read [data-rd="al"]').count() == 1 and page.is_hidden("#rd-alp") and page.locator("#rd-text .rd-al:not(:empty)").count() == 0,
              "« Lire à voix haute »: its button, nothing else yet")

        print("  without Whisper")
        page.click('#hsk-read [data-rd="al"]')
        al_rec(page, S[0])
        st = page.evaluate("() => [document.querySelector('#rd-text .rs.al-now').dataset.s, window.__micopt.pcm]")
        check(st == [str(S[0]), False] and "Phrase 1 sur %d" % n in panel() and page.get_attribute('#hsk-read [data-rd="al"]', "aria-pressed") == "true",
              "the first sentence marked and recorded; Whisper off: the samples not gathered", st)
        no_overflow(page, "reading aloud, a sentence recorded")
        shot(page, "lecture-voix-haute-enregistre")
        page.click('#rd-alp [data-rd="al-next"]')
        al_rec(page, S[1])
        under = nb(page.inner_text('[data-al="%d"]' % S[0]))
        check(page.locator('[data-al="%d"] [data-rd="al-mine"]' % S[0]).count() == 1 and "Whisper" not in under and whisper(SURL)["calls"] == 0 and "Phrase 2 sur %d" % n in panel(),
              "« Phrase suivante »: the sentence kept (« Ma voix »), nothing sent, the next one recorded at once", under)
        page.click('#rd-alp [data-rd="al-pause"]')
        page.wait_for_function("() => rd.al.ph === 'idle'")
        check(page.evaluate("() => !mic.stream") and "En pause" in panel() and "Vérifier ma prononciation en ligne" in panel() and "Continuer" in panel(),
              "« Pause »: the microphone released; how to have Whisper check the reading", panel())
        page.click('#rd-alp [data-rd="al-close"]')
        check(page.is_hidden("#rd-alp") and page.locator("#rd-text .rs.al-now").count() == 0 and page.evaluate("() => document.activeElement.dataset.rd") == "al",
              "« Fermer »: the panel hidden, the focus back on its button")

        print("  Whisper")
        page.evaluate("() => { state.settings.hskHear = true; save(); }")
        page.click('#hsk-read [data-rd="list"]')
        page.click('#hsk-read .rd-list [data-rd-id="%s"]' % tid)
        page.wait_for_selector("#rd-text .rw")
        check(page.locator("#rd-text .rd-al:not(:empty)").count() == 0, "the text opened again: its recordings forgotten")
        whisper(SURL, text=sents[0][1])
        page.click('#hsk-read [data-rd="al"]')
        al_rec(page, S[0])
        check(page.evaluate("() => window.__micopt.pcm") is True, "Whisper on: the samples gathered")
        page.click('#rd-alp [data-rd="al-next"]')
        page.wait_for_selector('[data-al="%d"] .al-ok' % S[0])
        check("Tout compris" in nb(page.inner_text('[data-al="%d"]' % S[0])), "a sentence read right: « Tout compris »")
        z1 = sents[1][1]
        hz = [i for i, c in enumerate(z1) if han(c)]
        whisper(SURL, text=z1[:hz[1]] + z1[hz[2]:hz[3]] + "龘" + z1[hz[3] + 1:])   # a character left out, another heard as 龘
        al_rec(page, S[1])
        page.click('#rd-alp [data-rd="al-next"]')
        el = '[data-al="%d"]' % S[1]
        page.wait_for_selector(el + " .hear-cmp")
        txt, m = nb(page.inner_text(el)), size(z1)
        marks = [page.locator(el + " .hear-cmp .h-miss").count(), page.locator(el + " .hear-cmp ruby.h-ko").count()]
        check(marks == [1, 1] and "龘" in page.inner_text(el + " ruby.h-ko rt") and "%d caractères compris sur %d" % (m - 2, m) in txt and "Whisper a écrit" in txt,
              "a sentence with two mistakes: the character left out, the one heard as another, what Whisper wrote, the count", (marks, txt[:200]))
        s2 = S[2]
        al_rec(page, s2)
        whisper(SURL, text=z1)
        page.click('[data-rd="al-one"][data-s="%d"]' % S[1])   # « Relire » while the next one is recorded
        al_rec(page, S[1])
        check("relue seule" in panel() and "J’ai fini" in panel() and "Annuler" in panel(), "« Relire »: that sentence alone", panel())
        page.click('#rd-alp [data-rd="al-next"]')
        page.wait_for_selector(el + " .al-ok")
        check(page.evaluate("() => [rd.al.s, rd.al.ph]") == [s2, "idle"] and "En pause" in panel() and page.locator(el + " .hear-cmp").count() == 0,
              "read again right: « Tout compris »; the reading waits where it was", page.evaluate("() => [rd.al.s, rd.al.ph]"))
        page.click('#rd-alp [data-rd="al-go"]')
        good = size(sents[0][1]) + m
        for k, (s, z) in enumerate(sents[2:]):
            last = k == n - 3
            hz = [i for i, c in enumerate(z) if han(c)]
            whisper(SURL, text=z[:hz[0]] + z[hz[0] + 1:] if last else z)
            good += size(z) - (1 if last else 0)
            al_rec(page, s)
            if last:
                check("J’ai fini" in panel(), "the last sentence: « J’ai fini »")
            page.click('#rd-alp [data-rd="al-next"]')
        page.wait_for_selector("#rd-alp.end #al-sum")
        page.wait_for_function("() => !document.querySelector('#al-sum').textContent.includes('écoute encore')")
        tot = sum(size(z) for _, z in sents)
        summ = panel()
        check("Texte lu jusqu’au bout" in summ and "Whisper a compris %d caractères sur %d" % (good, tot) in summ and "À relire" in summ
              and page.locator('#al-sum [data-rd="al-see"]').count() == 1 and "oublié" in summ, "the end: what Whisper understood of the whole text, the sentence to read again, the key", summ[:300])
        check(page.locator("#rd-text .rs.al-now").count() == 0 and page.evaluate("() => !mic.stream") and page.locator('#rd-text [data-rd="al-mine"]').count() == n,
              "nothing marked, the microphone released, each sentence with « Ma voix »")
        w = whisper(SURL)
        check(w["calls"] == n + 1 and (w["last"] or {}).get("language") == "zh" and (w["last"] or {}).get("rate") == 16000, "each recording sent, Chinese asked", w)
        page.click('#al-sum [data-rd="al-see"]')
        check(page.evaluate("() => document.activeElement.dataset.rd + ':' + document.activeElement.dataset.s") == "al-one:%d" % S[-1], "« phrase n »: the focus on its « Relire »")
        page.click('[data-rd="al-mine"][data-s="%d"]' % S[0])
        check(page.evaluate("() => !!oral.audio && oral.audio.src.startsWith('blob:')"), "« Ma voix »: the recording heard")
        page.evaluate("() => { __said.length = 0; }")
        page.click('[data-rd="al-model"][data-s="%d"]' % S[1])
        page.wait_for_function("() => __said.length > 0")
        check(page.evaluate("() => __said[0].text") == z1 and page.evaluate("() => !oral.audio"), "« Le modèle »: the sentence said by the voice, the recording stopped")
        page.wait_for_function("() => !rd.playing && !document.querySelector('#rd-text .rs.on')")
        no_overflow(page, "reading aloud, the end")
        check(page.evaluate(CONTRAST, ".rd-al .hear-note, .rd-al .al-said, .rd-al rt, #rd-alp .hear-note, #rd-alp .al-num, #rd-alp .hear-score") == [], "readable in every theme")
        shot(page, "lecture-voix-haute")
        page.locator("#rd-alp").screenshot(path=os.path.join(SORTIE, "captures", "lecture-voix-haute-bilan.png"))
        page.evaluate("() => { const r = document.documentElement; r.dataset.theme = 'dark'; r.dataset.mode = 'dark'; }")
        page.locator('[data-al="%d"]' % S[-1]).scroll_into_view_if_needed()
        shot(page, "lecture-voix-haute-sombre")
        page.evaluate("() => applyLook(state.settings)")

        print("  errors, leaving")
        whisper(SURL, off=True)
        page.click('#rd-alp [data-rd="al-again"]')
        al_rec(page, S[0])
        page.click('#rd-alp [data-rd="al-next"]')
        page.wait_for_function("(s) => document.querySelector(`[data-al=\"${s}\"]`).textContent.includes('Pas vérifiée')", arg=S[0])
        check("liaison Workers AI" in nb(page.inner_text('[data-al="%d"]' % S[0])), "no Workers AI: the sentence not checked, said so")
        al_rec(page, S[1])
        page.click('.tab[data-view="study"]')
        check(page.evaluate("() => !mic.stream && rd.al.ph === 'idle'"), "another tab: the recording stopped, the reading waits")
        open_hsk(page, "lec")
        check("En pause" in panel(), "back: still there, waiting", panel())
        page.click('#hsk-read [data-rd="list"]')
        check(page.evaluate("() => !rd.al && !rd.takes.size && !rd.heard.size && !mic.stream"), "the text left: its recordings forgotten")
        page.click('#hsk-read .rd-list [data-rd-id="%s"]' % tid)
        page.wait_for_selector("#rd-text .rw")
        page.evaluate("() => { " + NO_MIC + " }")
        page.click('#hsk-read [data-rd="al"]')
        page.wait_for_function("() => rd.al && rd.al.ph === 'idle' && rd.al.noMic")
        check("Micro refusé" in panel(), "the microphone refused: said so", panel())
    finally:
        errors.extend(e for e in mine if not re.search(r"501|Not Implemented", e))
        ctx.close()
        browser.close()
        httpd.shutdown()
        srv.terminate()


RIGHT = ["我想喝一点儿热水。", "下午我去公园，和朋友一起打球。", "星期二只有一节课。", "周二本来要开会。", "他老是很忙。", "他真是很聪明。", "我喜欢安静的工作环境。", "这是一个奇怪的问题。",
         "谢谢你热情的帮助。", "吃饭得用筷子。", "他说的很好，我同意。", "一个月同学们都很忙。", "他不但没有生气，反而笑了。", "房租占的比重很大。", "他比我高很多。", "最重要的是很努力。", "这件事不有趣吗？",
         "我们见面以后去吃饭。", "我八点三十分到，3.5公里。", "他是很好的老师。", "虽然很累，却很高兴。", "我认识小李，和他很熟。", "他高兴的时候喜欢唱歌。", "这个星期二本书都没看。"]
FAULTS = {"我毕业了北京大学。": "毕业", "昨天我见面了老朋友。": "见面", "他帮忙我搬家。": "帮", "今天是很冷。": "是", "我有二个姐姐。": "两", "他比我很高。": "比", "我睡觉了八个小时。": "睡",
          "他跑步得很快。": "跑步", "我感兴趣中国文化。": "感兴趣", "他高兴的说。": "地", "虽然很累，所以我很高兴。": "虽然", "我很忙,他不忙.": "ponctuation", "天气越来越很冷。": "越来越", "我一点儿累。": "有点儿",
          "三个孩子们在玩儿。": "们", "我不有钱。": "没有", "他跑的很快。": "得", "他跟她结婚了她。": "结婚", "无论多忙，我休息。": "无论"}


def writing(browser, errors):
    """HSK 4 (3.0): the writing workshop (a sentence from a picture and a word, a text, a mock test, the method, the sheet)."""
    site = fresh_copy("site-hsk-ecrit")
    shutil.rmtree(os.path.join(site, "decks"))
    shutil.copytree(os.path.join(REPO, "decks"), os.path.join(site, "decks"))
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    ctx.add_init_script("window.__shared = []; window.__print = 0; window.print = () => { __print++; }; navigator.share = d => { __shared.push({ text: d.text, files: (d.files || []).length }); return window.__refuse ? Promise.reject(Object.assign(new Error('x'), { name: 'NotAllowedError' })) : Promise.resolve(); }; navigator.canShare = () => true;")
    page.goto(url)
    wait_ready(page)
    print("HSK 4 (3.0): writing")
    sys.path.insert(0, os.path.join(REPO, "outils"))
    import ecrit as tool
    import scenes_ecrit
    data = tool.load()
    check(tool.problems(data) == [], "exos/ecrit4.json: no problem", tool.problems(data)[:3])
    check(len(data["phr"]) >= 40 and len(data["txt"]) >= 24 and len(data["guide"]) >= 9, "pictures, subjects, method")
    check(all(it["svg"] == scenes_ecrit.svg(it["id"][4:]) for it in data["phr"]), "the pictures are those of the tool")
    open_hsk(page, "wri")
    home = nb(page.inner_text("#hsk-home"))
    check(all("0 sur %d réussis" % sum(x["id"] not in KEPT for x in data[k]) in home for k in ("phr", "txt")) and "Écriture blanche" in home, "the home: the two parts of the test, the mock test")
    no_overflow(page, "home, writing")

    # the checks of a text typed: nothing said of the models nor of right sentences, the faults of the method found
    said = page.evaluate("""([right, faults]) => ({
        models: [...HSK.phr, ...HSK.txt].flatMap(it => [it.m.map(t => t.zh).join(''), ...it.m.map(t => t.zh), ...(it.tours || []).map(t => t.zh)]).concat(HSK.guide.flatMap(g => [...(g.ex || []), ...(g.pieges || [])].map(t => t.zh)))
            .filter(s => wriFaults(s).length).map(s => [s, wriFaults(s)]),
        others: [...HSK.rep.map(x => x.t.zh), ...HSK.img.concat(HSK.ask).flatMap(x => x.m.map(t => t.zh)), ...DECK.map(w => w.e)].filter(s => s && wriFaults(s).length).map(s => [s, wriFaults(s)]),
        right: right.filter(s => wriFaults(s).length).map(s => [s, wriFaults(s)]),
        faults: Object.entries(faults).filter(([s, w]) => !wriFaults(s).some(f => f[1].includes(w))).map(([s]) => [s, wriFaults(s)]),
        pieges: HSK.guide.flatMap(g => g.pieges || []).filter(t => !wriFaults(t.ko).length).map(t => t.ko) })""", [RIGHT, FAULTS])
    check(said["models"] == [], "no fault found in the models", said["models"][:4])
    check(said["others"] == [], "nor in the sentences of the app (%s)" % "oral, examples", said["others"][:4])
    check(said["right"] == [], "nor in right sentences that look like faults", said["right"])
    check(said["faults"] == [], "the faults of learners are found", said["faults"])
    check(said["pieges"] == ["我吃饭在饭馆。"], "the mistakes of the method too (but the place after the verb)", said["pieges"])
    words = page.evaluate("""() => { const p = { k: 'phr' }, it = m => HSK.phr.find(x => x.mot === m), ok = (m, s) => wriCheck(p, it(m), s)[0][0];
        return [ok('排队', '我排了半个小时的队。'), ok('散步', '我们散散步吧。'), ok('吃惊', '他吃了一惊。'), ok('地图', '我在地铁里看图书。'), ok('理发', '他去理发。'), ok('理发', '他去剪头。')]; }""")
    check(words == ["ok", "ok", "ok", "ko", "ok", "ko"], "the word of the picture, split in two only when it can be", words)
    grid = page.evaluate("""() => { const L = s => wriGrid([{ s }]).map(r => r.join('|')), x = '好'.repeat(17);
        return { a: L('你好，我是他。'), b: L(x + '吗？是'), c: wriGrid([{ s: '王老师：', at: '<' }, { s: '你好！' }, { s: '李明', at: '>' }]).map(r => r.join('')), last: wriGrid([{ s: '李明', at: '>' }])[0].indexOf('李'),
                 d: wriCells('2026年……好'), n: HSK.txt.every(it => wriGrid(wriParas(it.m)).every(r => r.length === 20 && !/^[，。！？：；、]/.test(r[0]))),
                 own: wriOwn('小王：\\n你好！\\n小李').map(p => p.at) }; }""")
    check(grid["a"] == ["||你|好|，|我|是|他|。" + "|" * 11], "the cells: two empty ones first", grid["a"])
    check(grid["b"] == ["||" + "好|" * 17 + "吗？", "是" + "|" * 19], "a sign never begins a line: it shares the last cell", grid["b"])
    check(grid["c"] == ["王老师：", "你好！", "李明"] and grid["last"] == 17 and grid["own"] == ["<", "", ">"], "a letter: the name at the edge, the signature at the right", grid)
    check(grid["d"] == ["20", "26", "年", "…", "…", "好"], "two digits in a cell, …… in two", grid["d"])
    check(grid["n"], "no sign begins a line, twenty cells a line, in every model")

    # five sentences on paper
    page.click('.hsk-part[data-part="phr"]')
    page.wait_for_selector(".wri-mot")
    it = page.evaluate("() => hskItem(state.hskRun.pages[0])")
    body = page.inner_text("#hsk-page")
    check(page.inner_text(".wri-mot") == it["mot"] and it["m"][0]["zh"] not in body and page.locator("#wri-txt").count() == 0 and "1 sur 5" in body, "a picture, a word, no model, no box: on paper")
    check(page.evaluate("() => { const i = document.querySelector('.oral-img'); return i.complete && i.naturalWidth > 0; }"), "the picture is drawn")
    page.wait_for_function("() => document.querySelector('#wri-t').textContent >= '0:01'")
    page.click('[data-hsk="w-mot"]')
    check(page.locator(".oral-ideas .hsk-wd").count() == 1, "the word explained")
    page.click('.tab[data-view="words"]')
    page.click('.tab[data-view="hsk"]')
    check(page.inner_text("#wri-t") >= "0:01" and page.locator(".oral-ideas .hsk-wd").count() == 1, "another view and back: the time goes on, the help stays open")
    page.click('#hsk-page [data-hsk="w-guide"]')
    page.wait_for_selector(".wri-topic")
    check(page.locator(".wri-topic").count() == len(data["guide"]) and page.locator(".wri-topic[open] .wri-grid i").count() >= 100, "the method, the first topic open with its cells")
    no_overflow(page, "method")
    shot(page, "hsk_ecrit_methode")
    page.keyboard.press("Escape")
    page.click('[data-hsk="w-done"]')
    body = page.inner_text("#hsk-page")
    check(all(t["zh"] in body for t in it["m"]) and page.locator(".wri-crit [role=checkbox]").count() == 4, "done: the model sentences, the points to check")
    no_overflow(page, "sentence, correction")
    shot(page, "hsk_ecrit_phrase")
    page.click('.wri-crit [data-n="1"]')
    page.click('[data-hsk="w-send"]')
    check("photo" in page.inner_text("#toast") and page.evaluate("() => __shared.length") == 0, "nothing to send: said so")
    png = os.path.join(SORTIE, "feuille.png")
    page.screenshot(path=png)
    page.set_input_files("#wri-file", png)
    page.wait_for_selector(".wri-photo")
    check(page.get_attribute('.wri-crit [data-n="1"]', "aria-checked") == "true", "a photo of the sheet; the point ticked stays")
    page.click('[data-hsk="w-send"]')
    sent = page.evaluate("() => __shared")
    check(len(sent) == 1 and sent[0]["files"] == 1 and it["mot"] in sent[0]["text"] and "sur la photo" in sent[0]["text"], "handed over with the photo", sent)
    page.evaluate("() => { window.__refuse = 1; document.querySelector('#toast').textContent = ''; }")
    page.click('[data-hsk="w-send"]')
    page.wait_for_function("() => /copi/i.test(document.querySelector('#toast').textContent)")
    check(True, "a share refused: said so")
    page.evaluate("() => { window.__refuse = 0; }")
    page.click('[data-hsk="w-rate"][data-v="1"]')
    check("2 sur 5" in page.inner_text("#hsk-page") and page.locator(".wri-photo").count() == 0, "judged: the next picture")
    page.click('[data-hsk="w-done"]')
    page.click('[data-hsk="w-rate"][data-v="0"]')
    page.click("#hsk-stop")
    page.wait_for_selector(".hsk-score")
    log = page.evaluate("() => state.hskLog[0]")
    check(log["k"] == "phr" and len(log["ok"]) == 1 and len(log["ko"]) == 1 and page.locator("#hsk-page .hsk-miss").count() == 1, "stopped after two: their result, the one to see again", log)
    page.click('[data-hsk="home"]')

    # typed in the app; kept after a reload; stopped: asked first
    page.click('[data-pen="ecran"]')
    page.click(".wri-list summary")
    page.click('[data-part="txt"][data-g="txt-train"]')
    page.wait_for_selector("#wri-txt")
    mine = "去年夏天，我一个人坐火车去北京。那天路上堵车，我差点儿没赶上火车。我见面了一个朋友。"
    page.fill("#wri-txt", mine)
    check("37 caractères sur 80" in nb(page.inner_text("#wri-count")) and page.locator("#wri-check").count() == 0, "typed: counted, not judged yet", page.inner_text("#wri-count"))
    page.click('[data-hsk="w-idees"]')
    check("Des tournures" in page.inner_text("#hsk-page") and page.input_value("#wri-txt") == mine, "the ideas; the text stays")
    no_overflow(page, "text, ideas")
    page.click('[data-hsk="w-fr"]')
    check("Raconte".lower() in page.inner_text(".wri-qfr").lower() and page.input_value("#wri-txt") == mine, "the question translated")
    page.wait_for_function("() => (JSON.parse(localStorage['xingyinyi.v2']).hskRun.txt || {})['txt-train']")
    page.reload()
    wait_ready(page)
    open_hsk(page)
    check(page.input_value("#wri-txt") == mine, "a reload: the text is still there")
    page.click("#hsk-stop")
    page.wait_for_selector("#wri-confirm .confirm")
    page.click('[data-hsk="w-go"]')
    check(page.input_value("#wri-txt") == mine and page.locator("#wri-confirm .confirm").count() == 0, "« Arrêter » asks before a text is lost")
    page.click('[data-hsk="w-done"]')
    checks = nb(page.inner_text("#wri-check"))
    check("il en manque 43" in checks and "见面 ne prend pas" in checks and page.locator("#wri-own-grid .wri-grid i").count() == 60, "the model shown: the text checked, in its cells", checks)
    page.click('[data-hsk="w-send"]')
    sent = page.evaluate("() => __shared[__shared.length - 1]")
    check(mine in sent["text"] and sent["files"] == 0, "handed over with the text")
    page.click('[data-hsk="w-grid"]')
    check(page.locator(".oral-hear ~ .wri-grid i").count() == 120, "the model in its cells")
    shot(page, "hsk_ecrit_texte")
    no_overflow(page, "text, correction")
    page.click('[data-hsk="w-grid"]')
    check(page.locator(".oral-model mark").count() >= 2, "its linking words marked")
    page.click('[data-hsk="w-rate"][data-v="0"]')
    page.focus("#hsk-page details.hsk-miss summary")
    check(page.evaluate("() => document.activeElement.tagName") == "SUMMARY", "the fold has the focus")
    page.keyboard.press("Enter")
    check(page.locator(".hsk-score").count() == 0 and page.locator("#hsk-page details.hsk-miss[open]").count() == 1, "Entrée opens a fold, it does not leave the page")
    page.click('[data-hsk="next"]')
    page.wait_for_selector(".hsk-score")
    log = page.evaluate("() => state.hskLog[0]")
    check(log["k"] == "txt" and log["g"] == "txt-train" and log["ko"] == ["txt-train"], "the subject chosen is in the results", log)
    model = page.evaluate("() => [...new Set(HSK_BY.get('txt-train').m.flatMap(t => [...t.zh]).filter(isHan))]")
    page.click('#hsk-page [data-part="hand"]')
    page.wait_for_selector("#hsk-pad")
    run = page.evaluate("() => ({ k: state.hskRun.k, g: state.hskRun.g, chars: state.hskRun.pages.map(p => hskItem(p).ch) })")
    check(run["k"] == "hand" and run["g"] == "txt-train" and len(run["chars"]) == 10 and all(c in model for c in run["chars"]) and "Un voyage en train" in page.inner_text("#hsk-where"), "the characters of the model, by hand", run)
    page.click("#hsk-stop")
    check(page.evaluate("() => [handPool().length, handPool('h4').length]") == [400, 150], "the 400 characters are still the 400")

    # the mock test: five pictures and a text, 25 minutes
    page.click('[data-pen="papier"]')
    page.click('[data-part="ecr"]')
    page.wait_for_selector(".hsk-sheet")
    info = page.evaluate("() => ({ ks: state.hskRun.pages.map(p => p.k), min: Math.round((state.hskRun.ends - Date.now()) / 60e3), sheet: [...document.querySelectorAll('.hsk-sheet button')].map(b => b.textContent) })")
    check(info["ks"] == ["phr"] * 5 + ["txt"] and info["min"] == 25 and info["sheet"] == ["65", "66", "67", "68", "69", "70"], "a mock test: 65 to 70, 25 minutes", info)
    check(page.locator('#hsk-page :is([data-hsk="w-mot"], [data-hsk="w-idees"], [data-hsk="w-guide"])').count() == 0, "without help")
    page.click('[data-go="5"]')
    check("Question 70" in page.inner_text("#hsk-page") and page.locator('[data-hsk="next"]:not(:disabled)').count() == 0, "from a question to another")
    no_overflow(page, "mock test")
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-sec-confirm .confirm")
    check("24 minutes" in nb(page.inner_text("#hsk-sec-confirm")) and not page.evaluate("() => state.hskRun.shown"), "« Arrêter » asks before the copy is handed in")
    page.click('[data-hsk="seccancel"]')
    page.evaluate("() => { state.hskRun.ends = Date.now() - 1; hskClock(); }")
    page.wait_for_selector(".wri-crit")
    check(page.evaluate("() => state.hskRun.shown && state.hskRun.i === 0 && !state.hskRun.ends"), "the time is up: the copy is handed in, the models shown")
    page.click("#hsk-stop")
    page.wait_for_selector("#wri-confirm .confirm")
    page.click('[data-hsk="w-go"]')
    check(page.evaluate("() => !!state.hskRun && state.hskRun.shown"), "a copy not judged yet is not thrown away")
    page.set_input_files("#wri-file", png)
    page.wait_for_selector(".wri-photo")
    page.click('[data-hsk="w-send"]')
    sent = page.evaluate("() => __shared[__shared.length - 1].text")
    check(all(n in sent for n in ("65. ", "69. ", "70. ")), "one photo, the six questions")
    for k in range(6):
        check(page.locator(".wri-photo").count() == 1, "the sheet beside question %d" % (65 + k))
        page.click('[data-hsk="w-rate"][data-v="%d"]' % (k % 2))
    page.wait_for_selector(".hsk-score")
    log = page.evaluate("() => state.hskLog[0]")
    check(log["k"] == "ecr" and len(log["ok"]) == 3 and len(log["ko"]) == 3, "its result", log)
    page.click('[data-hsk="home"]')
    check("Écriture blanche" in last_results(page), "in the results")

    # the sheet on paper; an old copy of the app; the exercise cleaned
    page.evaluate("() => { document.querySelector('#toast').textContent = ''; }")
    page.click('[data-hsk="w-print"]')
    page.wait_for_function("() => __print === 1")
    check(page.locator("#print .wp-l").count() == 5 and page.locator("#print .wp-r i").count() == 220, "the answer sheet to print")
    page.wait_for_function("() => /ordinateur/.test(document.querySelector('#toast').textContent)", timeout=8000)
    check(True, "better from the computer: said so")
    page.emulate_media(media="print")
    box = page.evaluate("() => { const r = document.querySelector('#print').getBoundingClientRect(), g = document.querySelector('.wp-r').getBoundingClientRect(); return [r.width > 0, getComputedStyle(document.querySelector('.app')).display]; }")
    check(box == [True, "none"], "alone on the paper", box)
    page.emulate_media(media="screen")
    res = page.evaluate("""() => {
        const run = x => cleanHskRun({ kind: 'part', k: 'txt', pages: [{ k: 'txt', id: 'txt-ami' }], ...x });
        const a = run({ txt: { 'txt-ami': 'x'.repeat(3000), b: 3 }, shown: 1, crit: { 'txt-ami': [1, 'a'], z: [] }, g: 'txt-ami' });
        const e = (k, start) => ({ start, at: start, k, ok: ['q'], ko: [] }), keep = { 41: e('phr', 41), 43: e('ecr', 43) };
        return { n: a.txt['txt-ami'].length, keys: Object.keys(a.txt), shown: a.shown, crit: a.crit, g: a.g, none: [run({}).txt, run({}).crit, run({}).shown],
                 back: Object.keys(handBack({ 7: e('hand', 7) }, keep, true)), pen: normalizeState({ v: 2, sched: 1, settings: { delays: [1], hskPen: 'x' } }).settings.hskPen, dev: 'hskPen' in docOf(state).settings }; }""")
    check(res["n"] == 2000 and res["keys"] == ["txt-ami"] and res["shown"] is True and res["crit"] == {"txt-ami": [1]} and res["g"] == "txt-ami" and res["none"] == [{}, {}, False], "an exercise read again is cleaned", res)
    check(res["back"] == ["7", "41", "43"] and res["pen"] == "papier" and not res["dev"], "the results survive an older version; paper or screen is each device's own", res)

    # a file that did not arrive is asked for again; offline
    page.evaluate("() => { HSK = null; const f = window.fetch; window.__gap = 1; window.fetch = (u, o) => (window.__gap && /ecrit4/.test(u) ? Promise.resolve(new Response('', { status: 404 })) : f(u, o)); }")
    page.click('.tab[data-view="words"]')
    open_hsk(page, "wri")
    off = page.locator('.hsk-part[data-part="phr"]').is_disabled()
    open_hsk(page, "oral")
    check(off and page.locator('.hsk-part[data-part="rep"]').is_enabled(), "the writing file missing: its exercises wait (not the others)")
    page.evaluate("() => { window.__gap = 0; }")
    page.click('.tab[data-view="words"]')
    open_hsk(page, "wri")
    page.wait_for_selector('.hsk-part[data-part="phr"]:not(:disabled)')
    check(True, "asked for again when the view opens")

    # the computer
    ctx2, wide = new_page(browser, errors, size=(960, 700), mobile=False)
    ctx2.add_init_script(VOICE)
    wide.goto(url)
    wait_ready(wide)
    open_hsk(wide, "wri")
    wide.click('[data-hsk="w-guide"]')
    wide.wait_for_selector(".wri-topic[open] .wri-grid")
    wide.wait_for_timeout(400)
    fit = wide.evaluate("() => [...document.querySelectorAll('.wri-grid i')].filter(i => i.textContent).every(i => { const r = document.createRange(); r.selectNodeContents(i.firstChild); return r.getBoundingClientRect().width <= i.clientWidth + 1; }) && document.querySelectorAll('.wri-grid .two small').length > 0")
    check(fit, "every character fits in its cell, even two in one")
    shot(wide, "hsk_ecrit_ordinateur")
    ctx2.close()
    ctx.close()
    httpd.shutdown()


def grammar(browser, errors):
    """HSK 4 (3.0): the fiches of grammar (word to choose, sentence in order or translated, every rule mixed)."""
    site = fresh_copy("site-hsk-gram")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    print("HSK 4 (3.0): grammar")
    sys.path.insert(0, os.path.join(REPO, "outils"))
    import gram as tool
    data = tool.load()
    check(tool.problems(data) == [], "exos/gram4.json: no problem, every point of the syllabus in a fiche", tool.problems(data)[:3])
    check(len(tool.POINTS) >= 160 and len(set(tool.POINTS)) == len(tool.POINTS), "the points of the syllabus", len(tool.POINTS))
    check(all(len(it["opts"]) == 4 for it in data["gq"]), "four words to choose among")
    open_hsk(page, "gram")
    home = nb(page.inner_text("#hsk-home"))
    check("%d fiches" % len(data["gram"]) in home and page.locator(".gram-group").count() == len(tool.GROUPS) and "Relier deux idées 0 sur 11 fiches" in home.replace("\n", " "), "the home: the groups of fiches")
    check(page.locator('.gram-group [data-fiche]').count() == len(data["gram"]) and page.locator('.hsk-part[data-fiche]').count() == len(data["gram"]), "every fiche in a group, those of word order apart")
    no_overflow(page, "home, grammar")
    wide = page.evaluate("""() => { const out = []; for (const f of HSK_FICHES.values()) if (f.k === 'gram') { hskFiche(f.id); const b = document.querySelector('.panel') || document.querySelector('#sheet');
        if (b.scrollWidth > b.clientWidth + 1) out.push(f.id); closeSheet(); } return out; }""")
    check(wide == [], "no fiche too wide for a phone", wide)

    # a fiche, then its questions
    page.click(".gram-group summary >> nth=0")
    page.click('[data-fiche="gram-jishi"]')
    page.wait_for_selector(".fiche-schema")
    body = nb(page.inner_text("#sheet"))
    check("即使" in body and "8 phrases à compléter ou à construire" in body and page.locator(".fiche-trap").count() == 2, "the fiche: its pattern, its mistakes, its questions")
    shot(page, "hsk_gram_fiche")
    page.click("[data-fgo]")
    page.wait_for_selector("#hsk-page .hsk-opt")
    run = page.evaluate("() => ({ k: state.hskRun.k, g: state.hskRun.g, ks: state.hskRun.pages.map(p => p.k), gs: state.hskRun.pages.every(p => hskItem(p).g === 'gram-jishi') })")
    check(run["k"] == "gram" and run["g"] == "gram-jishi" and run["ks"] == ["gq"] * 4 + ["gs"] * 4 and run["gs"], "its eight questions: words to choose, then sentences", run)
    c = page.evaluate(CUR)
    text = page.inner_text("#hsk-page")
    check(c["it"]["zh"] not in text and c["it"]["fr"].split(" ")[0] in text and page.locator(".hsk-opt").count() == 4, "the word hidden, the French that guides")
    wrong = [o for o in c["perm"] if o != 0][0]
    page.keyboard.press("abcd"[c["perm"].index(wrong)])
    page.wait_for_selector(".hsk-verdict.ko")
    text = page.inner_text("#hsk-page")
    check(c["it"]["zh"] in text and c["it"]["opts"][wrong] in page.inner_text(".hsk-yours") and page.locator('.hsk-corr [data-fiche="gram-jishi"]').count() == 1, "wrong (by its letter): the sentence, the word chosen, the rule")
    check(text.count(c["it"]["fr"]) == 1, "the French once")
    page.click('[data-hsk="o-say"]')
    page.wait_for_function("() => __said.length > 0")
    check(page.evaluate("() => __said[__said.length - 1].text") == c["it"]["zh"], "the sentence heard")
    for _ in range(3):
        page.click('[data-hsk="next"]')
        page.click('#hsk-page .hsk-opt[data-a="0"]')
    page.click('[data-hsk="next"]')
    c = page.evaluate(CUR)
    check(c["k"] == "gs" and page.locator(".hsk-pool .bloc").count() == len(c["it"]["blocs"]) and c["it"]["fr"] in nb(page.inner_text("#hsk-page")), "a sentence to put in order")
    put_blocs(page, bloc_order(c["it"]["blocs"], c["it"]["zh"]))
    page.click('[data-hsk="check"]')
    check(page.inner_text(".hsk-verdict") == "Juste", "in order: right")
    page.click('[data-hsk="next"]')
    put_blocs(page, list(range(len(page.evaluate(CUR)["it"]["blocs"])))[::-1])
    page.click('[data-hsk="check"]')
    check(page.inner_text(".hsk-verdict") == "Raté", "backwards: wrong")
    page.reload()
    wait_ready(page)
    open_hsk(page)
    page.wait_for_selector(".hsk-verdict")
    check(page.evaluate("() => state.hskRun.chk.length") == 6 and page.locator(".hsk-verdict.ko").count() == 1, "a reload: the exercise goes on")
    page.click("#hsk-stop")
    page.wait_for_selector(".hsk-score")
    log = page.evaluate("() => state.hskLog[0]")
    check(log["k"] == "gram" and log["g"] == "gram-jishi" and len(log["ok"]) == 4 and len(log["ko"]) == 2, "its result", log)
    page.click('#hsk-page > .btnrow [data-fiche="gram-jishi"]')
    page.wait_for_selector(".fiche-schema")
    page.keyboard.press("Escape")
    page.click('[data-hsk="home"]')
    home = nb(page.inner_text("#hsk-home")).replace("\n", " ")
    check("Relier deux idées 1 sur 11 fiches" in home and "即使" in last_results(page), "counted in its group, in the results")

    # every right order is accepted; a right word is never among the wrong ones
    res = page.evaluate("""() => {
        const seg = (it, s) => { const bare = hskBare(s), out = []; const go = (rest, left) => { if (!rest) return !left.length; for (const b of left) if (rest.startsWith(it.blocs[b])) { out.push(b); if (go(rest.slice(it.blocs[b].length), left.filter(x => x !== b))) return true; out.pop(); } return false; }; return go(bare, it.blocs.map((_, i) => i)) ? out : null; };
        const bad = [];
        for (const it of HSK.gs) for (const s of [it.zh, ...(it.alt || [])]) { const a = seg(it, s); if (!a || !hskRight({ k: 'gs', id: it.id }, 0, a)) bad.push(s); }
        const twice = HSK.gq.filter(it => it.opts.slice(1).some(o => HSK.gq.some(x => x !== it && x.zh === it.zh.slice(0, it.at) + o + it.zh.slice(it.at + it.mot.length)))).map(it => it.zh);
        return { bad, twice }; }""")
    check(res["bad"] == [], "every right order can be made of the blocks", res["bad"][:4])
    # (the subject before or after the conjunction, in the first part or the second, the time or the topic first)
    others = ["她即使很累，也坚持锻炼。", "即使生气了，你也不要大声说话。", "他无论遇到什么问题，都很冷静。", "既然有事，你就先走吧。", "你既然有事，就先走吧。", "他由于工作太忙，很久没回老家了。",
              "你要是不想去，就告诉我。", "要是不想去，你就告诉我。", "我要是有时间，就去学钢琴。", "要是有时间，我就去学钢琴。", "找不到钥匙，于是我给妻子打了电话。", "他甚至累得不想说话。",
              "不是我不想帮你，而是没有办法。", "没睡好，加上感冒了，所以他特别累。", "他由于生病，不得不请假。", "我三天没睡好，困死了。", "来不及告诉我，她就走了。", "你现在还来得及报名。",
              "这件事我从来没听说过。", "走了以后，她再也没回来过。", "对他的表现大家十分满意。", "跑完步，他一脸都是汗。", "不明白的话，你问老师就是了。", "究竟是谁做的这件事？", "我去年去了北京两趟。"]
    refused = page.evaluate("""(l) => l.filter(s => !HSK.gs.some(it => {
        const perms = a => (a.length < 2 ? [a] : a.flatMap((x, i) => perms([...a.slice(0, i), ...a.slice(i + 1)]).map(r => [x, ...r])));
        const a = [...hskBare(s)].sort().join('') === [...it.blocs.join('')].sort().join('') ? perms(it.blocs.map((_, i) => i)).find(o => o.map(i => it.blocs[i]).join('') === hskBare(s)) : null;
        return a && hskRight({ k: 'gs', id: it.id }, 0, a); }))""", others)
    check(refused == [], "the other right orders of a sentence are right too", refused)
    check(res["twice"] == [], "no wrong word makes another sentence of the fiches", res["twice"])

    # translated, every rule mixed
    page.click('[data-gram="trad"]')
    page.click('.hsk-part[data-part="gram"], [data-part="gram"]')
    page.wait_for_selector("#hsk-page .hsk-opt")
    run = page.evaluate("() => ({ ks: state.hskRun.pages.map(p => p.k + (p.m || '')), gs: new Set(state.hskRun.pages.map(p => hskItem(p).g)).size, g: state.hskRun.g, seen: state.hskRun.pages.some(p => [...state.hskLog[0].ok, ...state.hskLog[0].ko].includes(p.id)) })")
    check(run["ks"] == ["gq"] * 5 + ["gstrad"] * 5 and run["gs"] > 3 and run["g"] is None and not run["seen"], "every rule mixed: ten questions never done, those to translate too", run)
    check(page.locator('#hsk-page [data-fiche]').count() == 0, "no fiche to look at before the answer")
    for _ in range(5):
        page.click('#hsk-page .hsk-opt[data-a="0"]')
        page.click('[data-hsk="next"]')
    c = page.evaluate(CUR)
    text = nb(page.inner_text("#hsk-page"))
    check(c["it"]["fr"] in text and c["it"]["zh"] not in text and page.locator(".hsk-pool").count() == 0, "a sentence to translate: the French alone")
    page.click('[data-hsk="g-hint"]')
    check(page.locator(".hsk-pool span.bloc").count() == len(c["it"]["blocs"]), "its words on demand")
    page.click('[data-hsk="g-show"]')
    check(c["it"]["zh"] in page.inner_text("#hsk-page"), "then the sentence")
    page.reload()
    wait_ready(page)
    open_hsk(page)
    page.wait_for_selector('[data-hsk="g-rate"]')
    check(page.locator('[data-hsk="g-rate"]').count() == 2, "a reload: still there to be judged")
    page.click('[data-hsk="g-rate"][data-v="1"]')
    check("Question 7" in page.inner_text("#hsk-page") and page.locator('[data-hsk="g-rate"]').count() == 0, "judged: the next one, hidden again")
    for k in range(4):
        page.click('[data-hsk="g-show"]')
        page.click('[data-hsk="g-rate"][data-v="%d"]' % (k % 2))
    page.wait_for_selector(".hsk-score")
    log = page.evaluate("() => state.hskLog[0]")
    check(log["k"] == "gram" and "g" not in log and len(log["ok"]) == 8 and len(log["ko"]) == 2, "its result", log)
    no_overflow(page, "grammar, results")
    page.click('[data-hsk="home"]')
    check("8/10 la dernière fois" in nb(page.inner_text("#hsk-home")), "the last time, in the home")
    res = page.evaluate("""() => {
        const e = (k, start, g) => ({ start, at: start, k, g, ok: ['q'], ko: [] });
        const L = cleanHskLog([e('gram', 5, 'gram-ji'), e('gq', 6, 'x')]), run = cleanHskRun({ kind: 'part', k: 'gram', g: 'gram-ji', pages: [{ k: 'gs', id: 'gs-001', m: 'trad', perm: [1, 0] }, { k: 'gs', id: 'gs-002', m: 'x' }] });
        return { log: L.map(x => [x.k, x.g || null]), run: [run.g, run.pages[0].m, run.pages[1].m || null], set: normalizeState({ v: 2, sched: 1, settings: { delays: [1], hskGram: 'x' } }).settings.hskGram, doc: docOf(state).settings.hskGram,
                 back: Object.keys(handBack({ 7: e('phr', 7) }, { 41: e('gram', 41) }, true)) }; }""")
    check(res["log"] == [["gq", None], ["gram", "gram-ji"]] and res["run"] == ["gram-ji", "trad", None] and res["set"] == "ordre" and res["doc"] == "trad" and res["back"] == ["7", "41"], "results and exercise cleaned; the choice is shared", res)
    ctx.close()
    httpd.shutdown()


def words(browser, errors):
    """HSK 4 (3.0): words that are mixed up and measure words (a fiche per group, ten questions, those missed first)."""
    site = fresh_copy("site-hsk-mots")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    print("HSK 4 (3.0): words mixed up, measure words")
    sys.path.insert(0, os.path.join(REPO, "outils"))
    import mots as tool
    data = tool.load()
    check(tool.problems(data) == [], "exos/mots4.json: no problem", tool.problems(data)[:3])
    sorts = {k: [f for f in data["mots"] if f["k"] == k] for k in ("conf", "clf")}
    per = {f["id"]: sum(1 for x in data[f["k"]] if x["g"] == f["id"]) for f in data["mots"]}
    check(len(sorts["conf"]) >= 30 and len(sorts["clf"]) >= 25 and min(per.values()) >= 3, "30 groups of words, 25 measure words, three questions each at least",
          {k: len(v) for k, v in sorts.items()})
    check(all(2 <= len(it["opts"]) <= 4 and it["x"] and it["fr"] and it["py"] for k in ("conf", "clf") for it in data[k]), "two to four words, the French, why, the pinyin")
    open_hsk(page, "mots")
    box = page.locator('.section:has([data-part="conf"])')
    text = nb(box.inner_text()).replace("\n", " ")
    check("(%d groupes)" % len(sorts["conf"]) in text and "Caractères qui se ressemblent 0 sur %d fiches" % sum(1 for f in sorts["conf"] if f["gr"] == "forme") in text and "Pour compter les fois" in text,
          "the home: its groups", text[:300])
    check(box.locator('.mots-groups[data-mots="conf"] details').count() == 3 and box.locator('.mots-groups[data-mots="clf"] details').count() == 2 and box.locator(".hsk-part[data-fiche]").count() == len(data["mots"]),
          "a row per group, in its sort")
    no_overflow(page, "home, words")
    wide = page.evaluate("""() => { const out = []; for (const f of HSK_FICHES.values()) if (MOTS.includes(f.k)) { hskFiche(f.id); const b = document.querySelector('.panel') || document.querySelector('#sheet');
        if (b.scrollWidth > b.clientWidth + 1) out.push(f.id); closeSheet(); } return out; }""")
    check(wide == [], "no fiche too wide for a phone", wide)
    res = page.evaluate("""() => ({ right: [...HSK.conf, ...HSK.clf].filter(it => !hskRight({ k: it.id.split('-')[0], id: it.id }, 0, 0) || hskRight({ k: it.id.split('-')[0], id: it.id }, 0, 1)).map(it => it.id),
        log: cleanHskLog([{ start: 5, at: 5, k: 'conf', g: 'mots-yi-ji', ok: ['conf-001'], ko: [] }, { start: 6, at: 6, k: 'clf', g: 'mots-ben-shu', ok: [], ko: ['clf-001'] }]).map(e => [e.k, e.g]),
        run: cleanHskRun({ kind: 'part', k: 'clf', g: 'mots-ben-shu', pages: [{ k: 'clf', id: 'clf-001', perm: [1, 0, 3, 2] }] }).g })""")
    check(res["right"] == [] and res["log"] == [["clf", "mots-ben-shu"], ["conf", "mots-yi-ji"]] and res["run"] == "mots-ben-shu", "the first word right, the others wrong; the group kept", res)

    # a group: its fiche, then its questions
    g = "mots-yi-ji"
    n = per[g]
    page.click('.mots-groups[data-mots="conf"] summary >> nth=0')
    page.click('[data-fiche="%s"]' % g)
    page.wait_for_selector(".fiche-schema")
    body = nb(page.inner_text("#sheet"))
    check("已 · 己" in body and "%d phrases à compléter" % n in body and page.locator(".fiche-ex").count() >= 2 and page.locator(".fiche-trap").count() == 1, "the fiche: the difference, examples, a mistake, its questions", body[:200])
    shot(page, "hsk_mots_fiche")
    page.click("[data-fgo]")
    page.wait_for_selector("#hsk-page .hsk-opt")
    run = page.evaluate("() => ({ k: state.hskRun.k, g: state.hskRun.g, ks: state.hskRun.pages.map(p => p.k), gs: state.hskRun.pages.every(p => hskItem(p).g === '%s') })" % g)
    check(run["k"] == "conf" and run["g"] == g and run["ks"] == ["conf"] * min(n, 10) and run["gs"], "the questions of the group", run)
    check("已 · 己" in page.inner_text("#hsk-where"), "the group at the top", page.inner_text("#hsk-where"))
    c = page.evaluate(CUR)
    text = nb(page.inner_text("#hsk-page"))
    check(c["it"]["zh"] not in text and c["it"]["fr"] in text and page.locator(".mots-opts .hsk-opt").count() == len(c["it"]["opts"]), "the word hidden, the French, the words to choose")
    check(page.locator("#hsk-page [data-fiche]").count() == 1 and page.locator('#hsk-page > .btnrow [data-fiche="%s"]' % g).count() == 1, "the fiche at hand, below")
    no_overflow(page, "a word to choose")
    shot(page, "hsk_mots_question")
    wrong = [o for o in c["perm"] if o != 0][0]
    page.keyboard.press("abcd"[c["perm"].index(wrong)])
    page.wait_for_selector(".hsk-verdict.ko")
    text = nb(page.inner_text("#hsk-page"))
    check(c["it"]["zh"] in text and c["it"]["opts"][wrong] in page.inner_text(".hsk-yours") and "Pourquoi" in text and nb(page.inner_text(".mots-why")) == nb(page.evaluate("(s) => frTypo(s)", c["it"]["x"])).replace("**", ""),
          "wrong (by its letter): the sentence, the word chosen, why", text[:300])
    check(text.count(c["it"]["fr"]) == 1 and page.locator('.hsk-corr [data-fiche="%s"]' % g).count() == 1 and page.locator("#hsk-page mark").inner_text() == c["it"]["mot"], "the French once, the word marked, the fiche")
    shot(page, "hsk_mots_correction")
    missed = c["id"]
    for _ in range(min(n, 10) - 1):
        page.click('[data-hsk="next"]')
        page.click('#hsk-page .hsk-opt[data-a="0"]')
        check(page.inner_text("#hsk-page .hsk-verdict") == "Juste", "the first word of opts: right")
    page.click('[data-hsk="next"]')
    page.wait_for_selector(".hsk-score")
    log = page.evaluate("() => state.hskLog[0]")
    check(log["k"] == "conf" and log["g"] == g and log["ko"] == [missed] and len(log["ok"]) == min(n, 10) - 1, "its result", log)
    check(page.locator('#hsk-page [data-hsk="again"]').inner_text() == "Recommencer" and page.locator('#hsk-page > .btnrow [data-fiche="%s"]' % g).count() == 1, "again, the fiche")
    no_overflow(page, "words, results")
    page.click('[data-hsk="home"]')
    text = nb(page.inner_text("#hsk-home")).replace("\n", " ")
    log = last_results(page)
    check("Caractères qui se ressemblent 1 sur" in text and "已 · 己" in log and "Mots qui se confondent" in log, "counted in its group, in the results")

    # measure words, all mixed: ten; those missed come back first
    page.click('[data-part="clf"]')
    page.wait_for_selector("#hsk-page .hsk-opt")
    first = page.evaluate("() => ({ g: state.hskRun.g, ids: state.hskRun.pages.map(p => p.id), ks: state.hskRun.pages.map(p => p.k), gs: new Set(state.hskRun.pages.map(p => hskItem(p).g)).size })")
    check(first["g"] is None and first["ks"] == ["clf"] * 10 and first["gs"] > 3, "all mixed: ten measure words of several groups", first)
    check("Classificateurs" in page.inner_text("#hsk-where"), "the part at the top")
    bad = []
    for i in range(10):
        c = page.evaluate(CUR)
        if i < 3:
            page.click('#hsk-page .hsk-opt[data-a="1"]')
            bad.append(c["id"])
        else:
            page.click('#hsk-page .hsk-opt[data-a="0"]')
        page.click('[data-hsk="next"]')
    page.wait_for_selector(".hsk-score")
    check(sorted(page.evaluate("() => state.hskLog[0].ko")) == sorted(bad) and page.locator('#hsk-page [data-hsk="again"]').inner_text() == "Encore 10 questions", "three missed; ten more")
    page.click('#hsk-page [data-hsk="again"]')
    page.wait_for_selector("#hsk-page .hsk-opt")
    ids = page.evaluate("() => state.hskRun.pages.map(p => p.id)")
    check(set(bad) <= set(ids) and not (set(first["ids"]) - set(bad)) & set(ids), "those missed again, then new ones; none passed", ids)
    page.click("#hsk-stop")

    print("words in the error notebook")
    page.wait_for_selector("#hsk-home:not([hidden]) [data-menu], #hsk-page [data-hsk='home']")
    if page.locator("#hsk-page [data-hsk='home']").is_visible():
        page.click("#hsk-page [data-hsk='home']")
    today = page.evaluate("() => dayNum()")
    E = page.evaluate(ERRS, [missed] + bad)
    check(all(E[q] and E[q]["b"] == 0 and E[q]["d"] == today + 1 for q in [missed] + bad), "the words missed enter the error notebook, due tomorrow", E)
    page.evaluate(SHIFT, 1)
    open_hsk(page, "err")
    groups = page.evaluate("() => [...document.querySelectorAll('#err-box .err-group')].map(d => [d.dataset.err, d.querySelectorAll('li').length])")
    check(groups == [["conf", 1], ["clf", 3]], "a list for each, in the order of the home", groups)
    page.click('#err-box [data-part="err"]')
    page.wait_for_selector("#hsk-page .hsk-opt")
    ks = page.evaluate("() => state.hskRun.pages.map(p => p.k).sort()")
    check(ks == ["clf", "clf", "clf", "conf"], "Revoir: the four questions", ks)
    for n in range(4):
        c = page.evaluate(CUR)
        if n == 0:
            check(nb(page.inner_text("#hsk-where")).endswith("· carnet d’erreurs") and page.locator(".mots-opts .hsk-opt").count() == len(c["it"]["opts"]),
                  "asked as in its part, the notebook on top", page.inner_text("#hsk-where"))
        page.click('#hsk-page .hsk-opt[data-a="0"]')
        page.wait_for_selector("#hsk-page .hsk-verdict")
        page.click('[data-hsk="next"]')
    page.wait_for_selector(".hsk-score")
    E = page.evaluate(ERRS, [missed] + bad)
    check(all(E[q]["b"] == 1 and E[q]["d"] == today + 3 for q in [missed] + bad), "passed: the next step, back in 3 days", E)
    ctx.close()
    httpd.shutdown()


def lexicon():
    """The lexicon of the automatic pinyin: each syllable is a reading of its character (no 严格 yang2 e2)."""
    print("the lexicon of the automatic pinyin")
    sys.path.insert(0, os.path.join(REPO, "outils"))
    import exos as tool
    import oral
    from pypinyin import pinyin, Style
    flat = lambda x: "".join(c for c in x.strip().lower() if not c.isdigit()).replace("ü", "v").replace("u:", "v")  # noqa: E731
    bad = []
    for w, syls in tool.lexicon().items():
        for ch, x in zip(w, syls):
            if ch not in "儿嗯" and flat(x) not in {flat(r) for r in pinyin(ch, style=Style.TONE3, heteronym=True)[0]}:
                bad.append((w, syls))
                break
    check(bad == [], "each syllable is a reading of its character", bad[:5])
    import pinyin_auto
    lost = []
    for name in ("lexique_hsk.tsv", "lexique_complements.tsv"):
        with open(os.path.join(REPO, "outils", name), encoding="utf-8-sig") as fh:
            for line in fh:
                c = line.rstrip("\n").split("\t")
                if line.strip() and not line.startswith("#") and (len(c) < 2 or ("," not in c[1] and len(pinyin_auto.numeric_syllables(c[1])) != len(c[0]))):
                    lost.append(line.strip())
    check(lost == [], "no line of the lexicon ignored (a neutral tone written 5)", lost[:5])
    lex = tool.lexicon()
    said = {zh: pinyin_auto.sentence_pinyin(zh, lex) for zh in ("运动有很多好处。", "快走吧，来不及了！", "那天是我们结婚十年的日子。", "我把手机忘在家里了。", "这件事不好处理。",
                                                                "水有三种形态：固态、液态和气态。", "他不好意思地道歉。", "这本书记录了他的一生。", "我们将就这个问题进行讨论。")}
    want = ["hǎochu", "láibují", "rìzi", "bǎ shǒujī", "bù hǎo chǔlǐ", "hé qì", "de dàoqiàn", "shū jìlù", "jiāng jiù"]
    check(all(w in p for w, p in zip(want, said.values())), "the neutral tones of the lexicon, and no word across another (把|手机, 不好|处理)", said)
    with open(os.path.join(REPO, "outils", "syllabes.txt"), encoding="utf-8") as fh:
        syl = set(fh.read().split())
    got = [oral.numeric(p, 2, syl) for p in ("yángé", "zérèn", "gèrén", "nǚ'ér", "fāng'àn", "rènao")]
    check(got == [["yan2", "ge2"], ["ze2", "ren4"], ["ge4", "ren2"], ["nv3", "er2"], ["fang1", "an4"], ["re4", "nao5"]], "a syllable inside a word never begins by a, o, e", got)


def listening_reading(browser, errors):
    """HSK 4 (3.0): listening and reading, part by part, then their mock exam (its pause, its score)."""
    site = fresh_copy("site-hsk-exam4")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    print("HSK 4 (3.0): listening and reading")
    sys.path.insert(0, os.path.join(REPO, "outils"))
    import exam4 as tool
    data = tool.load()
    check(tool.problems(data) == [], "exos/exam4.json: no problem", tool.problems(data)[:3])
    PARTS = ["t1", "t2", "t3", "t4", "r1", "r2", "r3", "r4", "r5"]
    open_hsk(page, "ex4")
    home = page.locator('.section:has([data-part="t1"])')
    check(home.locator(".hsk-part").count() == 9 and [b.get_attribute("data-part") for b in home.locator(".hsk-part").all()] == PARTS, "nine parts, in the exam's order")
    row = nb(page.inner_text('.hsk-part[data-part="t4"]'))
    check("0 sur %d faites" % sum(len(it["qs"]) for it in data["t4"] if it["id"] not in KEPT) in row, "each with its questions, not its texts", row)
    no_overflow(page, "home, HSK 4")

    def line_of(it):                                  # what is said of a page
        return "".join(d["zh"] for d in it["dia"]) if "dia" in it else it["t"]["zh"]

    for name, lot in (("a line without its speaker", "## t1\n你好。 | a\n女：你好。 | b\n问：怎么了？ | c\n> 好 = a ; 不好 = b ; 大 = c ; 小 = d\n"),
                      ("a text to fill on two lines", "## r5\n我（很好），你（不好），他（也好）。 | a\n天（很热）。 | b\n"),
                      ("two words in a sentence", "## r1\nmots : 打扰 推迟 幽默 至少 味道\n对不起，（打扰）您（至少）。 | a\n"),
                      ("answers twice", "## r3\n天气很好。 | a\n★ 天气： | b\n> 好 = a ; 不好 = b ; 大 = c ; 小 = d\n> 好 = a ; 多 = b ; 大 = c ; 小 = d\n")):
        path = os.path.join(tempfile.mkdtemp(), "lot.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(lot)
        try:
            tool.read_batch(path)
            said = "read"
        except ValueError as e:
            said = str(e)
        check("ligne " in said, "a batch refused, its line named: " + name, said)
    bad = json.loads(json.dumps(data))
    bad["r3"][0]["txt"]["zh"] = "你穿红色的更适合。"
    check(any("适合" in x for x in tool.problems(bad)), "适合 without what it suits is refused")

    print("HSK 4: listening")
    start_part(page, "t1")
    res = page.evaluate("() => { hskListen(state.hskRun.pages[0], hskItem(state.hskRun.pages[0])); const was = hsk.heard; document.querySelector('#hsk-page .hsk-opt').click(); return [was, hsk.heard, document.querySelector('#hsk-heard').textContent]; }")
    check(res == ["Écoute…", "", ""], "answered while it plays: the recording stops, its label too", res)
    page.click("#hsk-stop")
    page.click('[data-hsk="home"]')
    page.evaluate("() => { __said.length = 0; }")
    start_part(page, "t2")
    c = page.evaluate(CUR)
    page.wait_for_function("() => __said.length >= 5")
    said = page.evaluate("() => __said")
    check([x["text"] for x in said[:5]] == [d["zh"] for d in c["it"]["dia"]] + ["问：" + c["it"]["q"]["zh"]] and said[0]["voice"] == ("Li-Mu" if c["it"]["dia"][0]["s"] == "男" else "Tingting"), "four lines, then the question, each with its voice")
    check(page.locator(".hsk-opt").count() == 4 and sorted(c["perm"]) == [0, 1, 2, 3] and c["it"]["q"]["zh"] not in page.inner_text("#hsk-page"), "four answers, the question heard only")
    wrong = next(o for o in c["perm"] if o != c["it"]["ans"])
    page.keyboard.press("abcd"[c["perm"].index(wrong)])
    page.wait_for_selector(".hsk-corr")
    corr = page.inner_text(".hsk-corr")
    check("Raté" in corr and all(d["zh"] in corr for d in c["it"]["dia"]) and all(o["zh"] in corr for o in c["it"]["opts"]) and c["it"]["q"]["zh"] in corr, "corrected at once: the dialogue, the question, the answers")
    page.click("#hsk-stop")
    page.click('[data-hsk="home"]')
    page.evaluate("() => { __said.length = 0; }")
    start_part(page, "t3")
    c = page.evaluate(CUR)
    page.wait_for_function("() => __said.length && __said[__said.length - 1].text.startsWith('问：')")
    said = page.evaluate("() => __said")
    check("".join(x["text"] for x in said[:-1]) == c["it"]["t"]["zh"] and said[-1]["text"] == "问：" + c["it"]["q"]["zh"] and max(len(x["text"]) for x in said) <= 60, "a text said a sentence at a time, then its question", [x["text"] for x in said])
    check(len({x["voice"] for x in said[:-1]}) == 1 and said[0]["voice"] == ("Li-Mu" if c["it"]["s"] == "男" else "Tingting"), "in its voice")
    right_single(page, c)
    check("Juste" in page.inner_text(".hsk-corr") and c["it"]["t"]["zh"] in page.inner_text(".hsk-corr"), "right")
    page.click("#hsk-stop")
    page.click('[data-hsk="home"]')
    page.evaluate("() => { __said.length = 0; }")
    start_part(page, "t4")
    run = page.evaluate("() => state.hskRun.pages.map(p => hskQids(p).length)")
    check(sum(run) >= 10 and sum(run[:-1]) < 10, "ten questions or a little more, whole texts", run)
    c = page.evaluate(CUR)
    n = len(c["it"]["qs"])
    page.wait_for_function("(n) => __said.filter(x => x.text.startsWith('问：')).length === n", arg=n)
    check(page.locator(".hsk-mq").count() == n and page.locator(".hsk-opt").count() == 4 * n and c["it"]["qs"][0]["q"]["zh"] not in page.inner_text("#hsk-page"), "every question heard, their answers on the page")
    check(nb(page.inner_text("#hsk-page .hsk-n")).startswith("Questions 1 à %d sur %d" % (n, sum(run))), "numbered by question", page.inner_text("#hsk-page .hsk-n"))
    page.click('.hsk-opt[data-q="0"][data-a="0"]')
    check(page.locator(".hsk-corr").count() == 0, "not corrected before the whole page")
    page.keyboard.press("abcd"[c["perm"][4:8].index(1)])   # by letter: the first question without an answer
    ans = page.evaluate("() => state.hskRun.ans")
    check(ans == {c["id"] + ".0": 0, c["id"] + ".1": 1}, "an answer per question (the second by its letter)", ans)
    page.click('[data-hsk="check"]')
    page.wait_for_selector(".hsk-corr")
    corr = page.inner_text(".hsk-corr")
    check(("1 sur %d" % n) in nb(corr) and c["it"]["t"]["zh"] in corr and all(q["q"]["zh"] in corr for q in c["it"]["qs"]), "checked together: the text, every question")
    check(page.locator('.hsk-opt.ok').count() == n and page.locator(".hsk-opt.ko").count() == 1, "the right answers, the wrong one")
    no_overflow(page, "t4")
    shot(page, "hsk4-ecoute-texte")
    page.click("#hsk-stop")
    log = page.evaluate("() => state.hskLog[0]")
    check(log["k"] == "t4" and log["ok"] == [c["id"] + ".0"] and len(log["ko"]) == n - 1, "its result, by question", log)
    page.click('[data-hsk="home"]')

    print("HSK 4: reading")
    for k in ("r1", "r2"):
        start_part(page, k)
        c = page.evaluate(CUR)
        it = c["it"]
        check(page.locator(".hsk-bank.words > span").count() == 5 and page.locator(".hsk-letters").count() == 5 and (page.locator(".hsk-gq br").count() == 5) == (k == "r2"), k + ": five words, five sentences or dialogues")
        for j, x in enumerate(it["items"]):
            page.click('.hsk-letters [data-q="%d"][data-a="%s"]' % (j, x["mot"] if j != 1 else it["items"][0]["mot"]))
        ans = page.evaluate("() => state.hskRun.ans")
        check(c["id"] + ".0" not in ans and ans[c["id"] + ".1"] == it["items"][0]["mot"], "a word goes to one place only")
        page.click('[data-hsk="check"]')
        check("3 sur 5" in nb(page.inner_text(".hsk-corr")) and page.locator(".hsk-corr mark").count() == 5, "checked together")
        no_overflow(page, k)
        page.click("#hsk-stop")
        page.click('[data-hsk="home"]')
    start_part(page, "r3")
    c = page.evaluate(CUR)
    text = page.inner_text("#hsk-page")
    check(c["it"]["txt"]["zh"] in text and "★" + c["it"]["q"]["zh"] in text.replace("★ ", "★") and page.locator(".hsk-opt").count() == 4, "r3: a text, a question, four answers")
    right_single(page, c)
    check("Juste" in page.inner_text(".hsk-corr"), "right")
    page.click("#hsk-stop")
    page.click('[data-hsk="home"]')
    start_part(page, "r4")
    c = page.evaluate(CUR)
    text = page.inner_text("#hsk-page")
    check(c["it"]["txt"]["zh"] in text and all(q["q"]["zh"] in text for q in c["it"]["qs"]), "r4: the text and every question")
    page.click('.hsk-opt[data-q="1"][data-a="2"]')
    page.click('.hsk-opt[data-q="1"][data-a="0"]')       # another answer
    check(page.evaluate("() => Object.entries(state.hskRun.ans)") == [[c["id"] + ".1", 0]], "an answer changed")
    page.click('[data-hsk="check"]')
    check(("1 sur %d" % len(c["it"]["qs"])) in nb(page.inner_text(".hsk-corr")), "a question left out is missed")
    no_overflow(page, "r4")
    check(page.evaluate(CONTRAST, "#hsk-page .hsk-mq .num") == [], "the numbers of the questions can be read in every theme", page.evaluate(CONTRAST, "#hsk-page .hsk-mq .num"))
    shot(page, "hsk4-lecture-texte")
    page.click("#hsk-stop")
    page.click('[data-hsk="home"]')
    start_part(page, "r5")
    c = page.evaluate(CUR)
    it, n = c["it"], len(c["it"]["parts"])
    body = page.inner_text("#hsk-page .hsk-text")
    low = page.evaluate(CONTRAST, "#hsk-page .hsk-blank .num, #hsk-page .hsk-gq .num")
    check(low == [], "those of the holes too", low)
    check(page.locator(".hsk-text .hsk-blank").count() == n and not any(x in body for x in it["parts"]) and page.locator(".hsk-bank li").count() == n, "r5: the text with its holes, the sentences to place")
    page.click('.hsk-letters [data-q="0"][data-a="1"]')
    check(it["parts"][1] in page.inner_text("#hsk-page .hsk-text") and page.locator(".hsk-bank .used").count() == 1, "a sentence placed shows in the text")
    page.click('.hsk-letters [data-q="1"][data-a="1"]')
    check(page.evaluate("() => Object.entries(state.hskRun.ans)") == [[c["id"] + ".1", 1]], "then moved")
    page.click('.hsk-letters [data-q="0"][data-a="2"]')
    page.click('[data-hsk="check"]')
    corr = page.inner_text(".hsk-corr")
    check(("1 sur %d" % n) in nb(corr) and page.locator(".hsk-corr mark").count() == n and it["parts"][2] in page.inner_text(".hsk-yours"), "checked: the whole text, the sentences marked, the one put wrong")
    no_overflow(page, "r5")
    shot(page, "hsk4-lecture-phrases")
    page.click("#hsk-stop")
    miss = page.inner_text("#hsk-page .hsk-miss summary")
    check(miss.startswith("1–%d." % n) and it["zh"][:8] in miss, "in the list to see again", miss)
    page.click('[data-hsk="home"]')

    # every question: an answer is right, the others are not
    res = page.evaluate("""() => { const bad = [];
        for (const k of HSK_PARTS.ex4.mock) for (const it of HSK[k]) {
            const p = hskPage(k, it), ids = hskQids(p);
            ids.forEach((q, j) => {
                const all = it.items ? it.mots : it.parts ? it.parts.map((_, x) => x) : hskPerm(p, it, j);
                if (all.length < 3 || all.filter(a => hskRight(p, j, a)).length !== 1) bad.push(q);
            });
            const d = document.createElement('div'), run = { kind: 'part', k, pages: [p], ans: {}, i: 0, chk: [0] };
            d.innerHTML = hskQHTML(run, p, it); if (/undefined|NaN|\\[object/.test(d.textContent)) bad.push('text ' + it.id);
        } return bad; }""")
    check(res == [], "every question has one right answer on screen, every correction is whole", res[:5])
    res = page.evaluate("""() => { const X = Array.from({ length: 30 }, () => HSK_PARTS.ex4.mock.map(k => hskPick(k, HSK_PARTS[k].n, undefined, HSK_PARTS[k].sizes).flatMap(hskQids).length).join());
        return [...new Set(X)]; }""")
    check(res == ["7,7,5,13,5,5,8,7,7"], "the mock exam: 64 questions, as many per part as in the exam", res)

    print("HSK 4: the mock exam")
    page.evaluate("() => { hsk.pace = 0.002; __said.length = 0; }")
    page.click('#hsk-home [data-hsk="exam4"]')
    page.wait_for_selector("#hsk-page .hsk-n")
    run = page.evaluate("() => ({ kind: state.hskRun.kind, k: state.hskRun.k, ks: state.hskRun.pages.map(p => p.k).join(' '), q: state.hskRun.pages.flatMap(hskQids).length })")
    check(run["kind"] == "exam" and run["k"] == "ex4" and run["q"] == 64 and run["ks"].startswith("t1 " * 7 + "t2 " * 7 + "t3 " * 5 + "t4 " * 6 + "r1 r2 " + "r3 " * 8 + "r4 r4 r4 r5 r5"), "64 questions in the order of the exam", run)
    check("examen blanc" in nb(page.inner_text("#hsk-where")) and nb(page.inner_text("#hsk-page .hsk-n")) == "Question 1", "numbered from 1")
    c = page.evaluate(CUR)
    right_single(page, c)
    check(page.locator(".hsk-corr").count() == 0 and page.locator('[data-hsk="replay"]').count() == 0, "no correction, no replay")
    page.wait_for_function("() => state.hskRun.i === 1", timeout=10000)
    texts = [x["text"] for x in page.evaluate("() => __said")][:3]
    check(texts == [d["zh"] for d in c["it"]["dia"]] + ["问：" + c["it"]["q"]["zh"]], "the recording once, then the next question by itself", texts)
    # a text with several questions: the text, a question, time to answer, the next one; then the exam pauses there
    page.evaluate("() => { hskQuiet(); hsk.pace = 0.02; __said.length = 0; state.hskRun.i = state.hskRun.pages.findIndex(p => p.k === 't4'); renderHsk(true); }")
    page.wait_for_function("() => hsk.heard.startsWith('À toi')")
    c = page.evaluate(CUR)
    asked = [x["text"] for x in page.evaluate("() => __said") if x["text"].startswith("问：")]
    check(len(asked) == 1 and nb(page.inner_text("#hsk-page .hsk-n")) == "Questions 20 à 21", "the text and its first question, then time to answer", asked)
    page.wait_for_function("() => __said.filter(x => x.text.startsWith('问：')).length === 2")
    check(page.evaluate("() => state.hskRun.pages[state.hskRun.i].id") == c["id"], "its second question on the same page")
    page.wait_for_function("(id) => state.hskRun.pages[state.hskRun.i].id !== id", arg=c["id"])
    page.evaluate("() => { hsk.pace = 1; }")
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-home .hsk-part")
    box = nb(page.locator('.section:has([data-part="t1"])').inner_text())
    check("Examen blanc en pause : écoute, question 22" in box and page.locator('[data-hsk="exam4"]').count() == 0 and page.locator('[data-hsk="resume"]').count() == 1, "paused, in its section", box[:400])
    page.reload()
    wait_ready(page)
    open_hsk(page, "exam3")
    page.click('[data-hsk="exam"]')
    check("sera abandonné" in page.inner_text("#hsk-confirm"), "another mock exam asks first")
    page.click('#hsk-confirm [data-hsk="cancel"]')
    menu(page)
    row = nb(page.inner_text('#hsk-home [data-item="ex4"]'))
    check("examen en pause" in row, "the sommaire: the exam paused", row)
    open_hsk(page, "ex4")
    page.click('[data-hsk="resume"]')
    check(nb(page.inner_text("#hsk-page .hsk-n")).startswith("Questions 22"), "taken up where it was")
    # the reading: timed, free, every answer right but one
    page.evaluate("() => hskNextSec()")
    page.wait_for_selector("#hsk-clock:not([hidden])")
    check(page.inner_text("#hsk-clock")[:2] in ("30", "29") and nb(page.inner_text("#hsk-page .hsk-n")) == "Questions 33 à 37", "the reading: 30 minutes, from 33", page.inner_text("#hsk-clock"))
    check(page.locator(".hsk-sheet button").all_inner_texts() == ["33–37", "38–42"] + [str(x) for x in range(43, 51)] + ["51–52", "53–54", "55–57", "58–60", "61–64"], "the sheet, as in the exam", page.locator(".hsk-sheet button").all_inner_texts())
    while True:
        c = page.evaluate(CUR)
        it = c["it"]
        if "items" in it:
            for j, x in enumerate(it["items"]):
                page.click('.hsk-letters [data-q="%d"][data-a="%s"]' % (j, x["mot"]))
        elif "parts" in it:
            for j in range(len(it["parts"])):
                page.click('.hsk-letters [data-q="%d"][data-a="%d"]' % (j, j))
        elif "qs" in it:
            for j in range(len(it["qs"])):
                page.click('.hsk-opt[data-q="%d"][data-a="0"]' % j)
        elif c["perm"] and page.evaluate("() => hskNums(state.hskRun, state.hskRun.i)[0]") == 43:
            wrong_single(page, c)
        else:
            right_single(page, c)
        if page.locator('[data-hsk="next"]:not(:disabled)').count() == 0:
            break
        page.click('[data-hsk="next"]')
    no_overflow(page, "exam 4, reading")
    shot(page, "hsk4-examen")
    check(page.locator(".hsk-sheet .fait").count() == 15 and page.inner_text('[data-hsk="secdone"]') == "Finir l’examen", "every question answered; the reading is the last section")
    page.click('[data-hsk="secdone"]')
    page.wait_for_selector(".hsk-score")
    end = nb(page.inner_text("#hsk-page"))
    log = page.evaluate("() => state.hskLog[0]")
    check(log["k"] == "ex4" and log["pts"] == [3, 97] and len(log["ok"]) == 32 and len(log["ko"]) == 32, "its result: a section over 100 each", log)
    check("sur 200" in end and "Réussi" not in end and "Écriture" not in end and "l’écriture blanche" in end and page.locator("table.dt tr").count() == 3, "the end: two sections, no pass mark")
    shot(page, "hsk4-examen-fin")
    page.click('[data-hsk="home"]')
    open_hsk(page, "log")
    res = nb(page.inner_text(".hsk-log li >> nth=0"))
    check("Examen blanc HSK 4" in res and "100/200" in res and "écoute 3, lecture 97" in res, "in the results", res)
    page.reload()
    wait_ready(page)
    check(page.evaluate("() => state.hskLog[0]")["pts"] == [3, 97], "kept")
    # a text with several questions: « Question suivante » and the keyboard go with the question asked
    open_hsk(page)
    page.evaluate(PACE)
    page.evaluate("() => { hskStart('exam', 'ex4'); hskQuiet(); __said.length = 0; state.hskRun.i = state.hskRun.pages.findIndex(p => p.k === 't4'); renderHsk(true); }")
    page.wait_for_function("() => hsk.heard === 'À toi de répondre à la question 20…'")
    c = page.evaluate(CUR)
    page.click('#hsk-page [data-hsk="next"]')
    page.wait_for_function("() => hsk.heard === 'À toi de répondre à la question 21…'")
    asked = [x["text"] for x in page.evaluate("() => __said") if x["text"].startswith("问：")]
    check(page.evaluate(CUR)["id"] == c["id"] and asked == ["问：" + q["q"]["zh"] for q in c["it"]["qs"]], "« Question suivante »: the next question of the text, not the next page", asked)
    page.keyboard.press("b")
    ans = page.evaluate("() => state.hskRun.ans")
    check(ans == {c["id"] + ".1": c["perm"][5]}, "a letter answers the question asked, the one before left out", ans)
    page.keyboard.press("c")
    check(page.evaluate("() => state.hskRun.ans") == {c["id"] + ".1": c["perm"][6]}, "then another answer to it")
    # a pause (and a reload): taken up there, what was heard is not said again
    page.click("#hsk-stop")
    page.reload()
    wait_ready(page)
    open_hsk(page, "ex4")
    page.evaluate(PACE)
    page.click('[data-hsk="resume"]')
    page.wait_for_function("() => hsk.heard === 'À toi de répondre à la question 21…'")
    check(page.evaluate("() => __said.length") == 0 and page.evaluate(CUR)["id"] == c["id"], "after a pause: time to answer, nothing said again", page.evaluate("() => __said"))
    page.click('#hsk-page [data-hsk="next"]')
    check(page.evaluate(CUR)["id"] != c["id"] and nb(page.inner_text("#hsk-page .hsk-n")).startswith("Questions 22"), "after its last question: the next page")
    page.evaluate(NOPACE)
    page.evaluate("() => { state.hskRun.step = null; __said.length = 0; renderHsk(true); }")
    page.wait_for_function("() => __said.length === 2")
    before = [x["text"] for x in page.evaluate("() => __said")]
    page.click("#hsk-stop")
    page.evaluate("() => { __said.length = 0; }")
    page.click('[data-hsk="resume"]')
    page.wait_for_function("() => __said.length === 1")
    check(page.evaluate("() => __said[0].text") == before[1], "paused in the middle of a text: from the sentence cut", before)
    page.click("#hsk-stop")
    check(page.evaluate("() => { const c = cleanHskRun({ ...state.hskRun, step: [3, -1, 2] }), d = cleanHskRun({ ...state.hskRun, step: ['x'] }); return [c.step, 'step' in d, cleanHskRun(state.hskRun).step.length]; }") == [[3, 0, 2], False, 3], "read again: where it is, cleaned")
    # its questions do not arrive: the exam waits, nothing is lost
    page.evaluate("() => { HSK = null; const f = window.fetch; window.__gap = 1; window.fetch = (u, o) => (window.__gap && /exam4/.test(u) ? Promise.resolve(new Response('', { status: 404 })) : f(u, o)); }")
    page.click('.tab[data-view="words"]')
    open_hsk(page, "ex4")
    box = page.locator('.section:has([data-part="t1"])')
    check(box.locator('[data-hsk="resume"]').is_disabled() and "ne sont pas arrivées" in nb(box.inner_text()) and box.locator('[data-hsk="drop"]').is_enabled(), "exam4.json missing: the exam cannot be taken up, it waits", nb(box.inner_text())[:300])
    res = page.evaluate("() => { const r = state.hskRun; r.pause = false; r.sec = 1; r.ends = Date.now() - 5; renderHsk(true); return [state.hskRun === r, r.pause, r.left > 0, Object.keys(r.ans).length]; }")
    check(res == [True, True, True, 1], "nor its time run out: its answers are kept", res)
    page.evaluate("() => { window.__gap = 0; }")
    page.click('.tab[data-view="words"]')
    open_hsk(page, "ex4")
    page.wait_for_selector('[data-hsk="resume"]:not(:disabled)')
    check(True, "its questions there again: it can be taken up")
    # a page whose question is gone
    res = page.evaluate("""() => Object.fromEntries(['t4', 'r1', 'r4', 'r5', 'l1', 'l2'].map(k => [k, HSK[k].map(it => {
        const p = hskPage(k, it), n = hskQids(p).length; HSK_BY.delete(it.id); const m = hskQids(p).length; HSK_BY.set(it.id, it); return n === m; }).every(Boolean)]))""")
    check(all(res.values()), "a question gone: its page still counts as many", res)
    page.evaluate("() => { hskStart('exam', 'ex4'); hskNextSec(); HSK_BY.delete(state.hskRun.pages[state.hskRun.pages.length - 1].id); renderHskPage(false); }")
    page.click('#hsk-page [data-hsk="secdone"]')
    check("28 questions sont" in nb(page.inner_text("#hsk-sec-confirm")), "only those that can be answered are left", nb(page.inner_text("#hsk-sec-confirm")))
    page.evaluate("() => { state.hskRun = null; HSK = null; renderHsk(); }")
    page.wait_for_selector("#hsk-home .hsk-part")
    # the time up in the reading: the exam is over
    page.evaluate("() => { hskStart('exam', 'ex4'); hskNextSec(); state.hskRun.ans = { x: 1 }; state.hskRun.ends = Date.now() - 5; hskClock(); }")
    page.wait_for_selector(".hsk-score")
    check("l’examen est fini" in page.inner_text("#toast"), "time up: the exam is over")
    # no voice: the text instead
    page.click('[data-hsk="home"]')
    page.evaluate("() => { tts.ok = false; hskStart('part', 't4'); }")
    c = page.evaluate(CUR)
    check(c["it"]["t"]["zh"] in page.inner_text("#hsk-page .hsk-text") and c["it"]["qs"][1]["q"]["zh"] in page.inner_text("#hsk-page .hsk-text"), "without a voice: the text and its questions")
    ctx.close()
    httpd.shutdown()


def paper(browser, errors):
    """HSK 4 (3.0): the exam on paper (the papers, the booklet and the sheet printed, its phases, the answers copied, its result)."""
    site = fresh_copy("site-hsk-papier")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    print("HSK 4 (3.0): the exam on paper")
    sys.path.insert(0, os.path.join(REPO, "outils"))
    import exam4 as tool
    data = tool.load()
    check(len(data["sujet"]) == 6 and sum(S.get("garde", 0) for S in data["sujet"]) == 4, "six papers, four kept")
    twice = json.loads(json.dumps(data))
    twice["sujet"][1]["r3"][0] = twice["sujet"][0]["r3"][0]
    twice["sujet"][2]["t4"].pop()
    bad = tool.problems(twice)
    check(any("déjà dans" in x for x in bad) and any("t4" in x and "au lieu de" in x for x in bad), "an exercise in two papers, a question missing: refused", bad[:3])
    open_hsk(page, "pap")
    get = "() => papers().map(S => ({ id: S.id, code: papCode(papOf(S.id)), pages: papPages(papOf(S.id)) }))"
    first = page.evaluate(get)
    check(all(sum(page.evaluate("(p) => hskQids(p).length", x) for x in S["pages"]) == 64 for S in first) and len({S["code"] for S in first}) == 6, "64 questions each, a code each", [S["code"] for S in first])
    lets = [p["perm"].index(0) for S in first for p in S["pages"] if p["k"] in ("t1", "t2", "t3", "r3")]
    check(all(lets.count(n) >= len(lets) / 8 for n in range(4)), "the right answer at every letter", [lets.count(n) for n in range(4)])
    page.reload()
    wait_ready(page)
    open_hsk(page, "wri")
    check(page.evaluate(get) == first, "always the same, its code too")

    # the papers kept: in no practice
    res = page.evaluate("""() => { const kept = papHeld(), seen = new Set();
        for (let i = 0; i < 40; i++) for (const k of [...HSK_PARTS.ex4.mock, 'phr', 'txt', 'rep', 'img', 'ask']) for (const p of hskPick(k, HSK_PARTS[k].n, undefined, HSK_PARTS[k].sizes)) seen.add(p.id);
        for (const k of [...HSK_PARTS.ex4.mock, 'phr', 'txt', 'rep', 'img', 'ask']) for (const it of hskPool(k)) seen.add(it.id);
        return { n: kept.size, met: [...seen].filter(x => kept.has(x)), open: [...seen].length }; }""")
    check(res["n"] == len(KEPT) and res["met"] == [], "the questions of the papers kept are in no practice", res)
    check(page.locator(".wri-list [data-part='txt']").count() == sum(t["id"] not in KEPT for t in json.load(open(os.path.join(REPO, "exos", "ecrit4.json"), encoding="utf-8"))["txt"]), "nor in the list of subjects")
    open_hsk(page, "pap")
    home = page.locator('.section:has([data-suj="sujet-1"])')
    text = nb(home.inner_text())
    check(home.locator("[data-suj]").count() == 6 and "sujets 3, 4, 5 et 6 sont gardés" in text and text.count("Gardé") == 4 and text.count("jamais passé") == 6, "the home: six papers", text[:500])
    one = nb(page.evaluate("""() => { const was = state.hskLog;
        state.hskLog = cleanHskLog(['sujet-3', 'sujet-4', 'sujet-5'].map((g, i) => ({ start: 7 + i, at: 7 + i, k: 'pap', g, ok: ['t1-x'], ko: [], pts: [50, 50, null, null] })).concat(was));
        const h = papHomeHTML(new Set()); state.hskLog = was; return h; }"""))
    check("Le sujet 6 est gardé pour la fin : ses questions" in one and one.count("Gardé") == 1, "one paper kept: said in the singular", one[:600])
    no_overflow(page, "home, papers")

    # printed
    page.evaluate("() => { window.__prints = 0; window.print = () => { window.__prints++; }; }")
    page.click('[data-suj="sujet-2"]')
    page.wait_for_selector("#pap-seg .seg")
    sheet = nb(page.inner_text("#sheet-body"))
    code = next(S["code"] for S in first if S["id"] == "sujet-2")
    check(code in sheet and "Commencer l’écoute" in sheet, "a paper: its code, what to print, begin")
    page.click('[data-pp="cahier"]')
    page.wait_for_function("() => __prints === 1")
    S2 = next(S for S in data["sujet"] if S["id"] == "sujet-2")
    by = {x["id"]: x for k in tool.PARTS for x in data[k]}
    pr = page.evaluate("() => ({ n: [...document.querySelectorAll('#print [data-n]')].map(x => +x.dataset.n), text: document.querySelector('#print').textContent, pics: document.querySelectorAll('#print .pb-pic svg').length })")
    check(pr["n"] == [n for n in range(1, 71) if not 58 <= n <= 64] and all("（%d）" % n in pr["text"] for n in range(58, 65)) and pr["pics"] == 5, "the booklet: the questions 1 to 70, five pictures", pr["n"])
    heard = [d["zh"] for k in ("t1", "t2") for i in S2[k] for d in by[i]["dia"]] + [by[i]["t"]["zh"] for k in ("t3", "t4") for i in S2[k]] + [q["q"]["zh"] for i in S2["t4"] for q in by[i]["qs"]]
    check(not any(h in pr["text"] for h in heard) and all(by[i]["txt"]["zh"] in pr["text"] for i in S2["r3"] + S2["r4"]) and "Code" in pr["text"] and code in pr["text"], "what is heard is not printed, what is read is; its code")
    ok = page.evaluate("""() => { const S = papOf('sujet-2'), bad = []; papPages(S).forEach((p, i) => { const it = HSK_BY.get(p.id), ns = hskNums({ kind: 'exam', k: 'pap', pages: papPages(S) }, i);
        if (it.opts || it.qs) ns.forEach((n, j) => { const li = [...document.querySelectorAll(`#print .pb-q[data-n="${n}"] .pb-o .zh`)].map(x => x.textContent), x = hskAsk(it, j); if (li.join() !== [0, 1, 2, 3].map(l => x.opts[papVal(p, it, j, l)].zh).join()) bad.push(n); });
        if (it.items) { const bank = [...document.querySelectorAll('#print .pb-bank')].find(b => b.textContent.includes(it.mots[0])); if ([...bank.querySelectorAll('.zh')].map(x => x.textContent).join() !== [0, 1, 2, 3, 4].map(l => papVal(p, it, 0, l)).join()) bad.push(p.id); } });
        return bad; }""")
    check(ok == [], "the letters printed are those the app corrects", ok)
    page.click('[data-pp="feuille"]')
    page.wait_for_function("() => __prints === 2")
    pa = page.evaluate("() => [...document.querySelectorAll('#print .pa-q')].map(x => [x.querySelector('b').textContent, x.querySelectorAll('i').length])")
    sizes = [len(by[i]["parts"]) for i in S2["r5"]]
    check([int(a) for a, _ in pa] == list(range(1, 65)) and [n for _, n in pa] == [4] * 32 + [5] * 10 + [4] * 15 + [sizes[0]] * sizes[0] + [sizes[1]] * sizes[1] and page.locator("#print .wp-r i").count() == 220, "the answer sheet: 64 lines of letters, then the writing", pa[-9:])
    page.emulate_media(media="print")
    check(page.locator("#print .pa").is_visible() and not page.locator("#view-hsk").is_visible(), "alone on the paper")
    page.emulate_media(media="screen")

    # the listening, the booklet on the screen
    page.click('[data-book="ecran"]')
    check(page.evaluate("() => [state.settings.hskBook, 'hskBook' in docOf(state).settings]") == ["ecran", False], "the booklet on the screen: this device's own choice")
    page.evaluate(PACE)
    page.evaluate("() => { __said.length = 0; }")
    page.click("[data-pgo]")
    page.wait_for_function("() => hsk.heard === 'À toi de répondre…'")
    said = [x["text"] for x in page.evaluate("() => __said")]
    d1 = by[S2["t1"][0]]
    check("三十二题" in said[0] and said[2:] == ["第1题。"] + [d["zh"] for d in d1["dia"]] + ["问：" + d1["q"]["zh"]], "announced, then the first recording, once", said)
    check(page.locator(".pap-book .pb-g.on").count() == 1 and page.locator(".pap-book .pb-g.on [data-n='1']").count() == 1 and page.locator(".pap-book [data-n]").count() == 32 and nb(page.inner_text(".pap-now")) == "Question 1 sur 32", "the booklet on the screen, the question marked")
    check(page.locator('#hsk-page [data-hsk="next"], #hsk-page [data-hsk="p-go"], #hsk-page [data-a]').count() == 0, "nothing to answer, nothing to skip")
    no_overflow(page, "on paper, listening")
    shot(page, "hsk4-papier-ecoute")
    page.evaluate("() => { hskQuiet(); state.hskRun.i = state.hskRun.pages.findIndex(p => p.k === 't4'); __said.length = 0; renderHsk(true); }")
    page.wait_for_function("() => hsk.heard === 'À toi de répondre à la question 20…'")
    said = [x["text"] for x in page.evaluate("() => __said")]
    check(said[0] == "第20到21题。" and said[-1] == "第20题：" + by[S2["t4"][0]]["qs"][0]["q"]["zh"], "a text with two questions: their numbers said", said)
    page.evaluate("() => hskPause(true)")                 # the screen goes off
    check(page.evaluate("() => state.hskRun.pause") and "en pause : sujet 2, écoute, question 20" in nb(page.inner_text("#hsk-home")), "the screen off while it listens: it waits")
    page.reload()
    wait_ready(page)
    open_hsk(page, "pap")
    page.evaluate(PACE)
    page.evaluate("() => { __said.length = 0; }")
    page.click('[data-hsk="resume"]')
    page.wait_for_function("() => hsk.heard === 'À toi de répondre à la question 20…'")
    check(page.evaluate("() => __said.length") == 0 and page.evaluate("() => [state.hskRun.g, state.hskRun.ph]") == ["sujet-2", "ecoute"], "taken up there after a reload, nothing said again")
    page.evaluate("() => { hskQuiet(); state.hskRun.i = state.hskRun.pages.findLastIndex(p => p.k === 't4'); state.hskRun.step = null; hsk.heard = ''; __said.length = 0; Object.defineProperty(hsk, 'pace', { configurable: true, get: () => 0.002, set() {} }); renderHsk(true); }")
    page.wait_for_function("() => state.hskRun.ph === 'report'")
    page.evaluate(NOPACE)

    # the timed phases
    page.evaluate("() => { hskTime(state.hskRun); renderHsk(true); }")
    page.wait_for_function("() => document.querySelector('#pap-t').textContent.length > 3")
    check(page.inner_text("#pap-t") in ("5:00", "4:59") and "Report" in page.inner_text(".pap-steps [aria-current]") and page.locator(".pap-book").count() == 0, "after the listening: five minutes to copy the answers", page.inner_text("#pap-t"))
    page.click('[data-hsk="p-go"]')
    check("Il reste 4 minutes" in nb(page.inner_text("#pap-confirm")), "before its time: asked first", nb(page.inner_text("#pap-confirm")))
    page.evaluate("() => { __said.length = 0; }")
    page.click('[data-hsk="p-go-yes"]')
    page.wait_for_function("() => __said.length > 0")
    check(page.evaluate("() => [state.hskRun.ph, __said[0].text.startsWith('阅读考试现在开始')]") == ["lecture", True] and page.locator(".pap-book .pb-bank").count() == 2, "the reading, said; its questions on the screen")
    no_overflow(page, "on paper, reading")
    shot(page, "hsk4-papier-lecture")
    page.evaluate("() => hskPause(true)")
    check(page.evaluate("() => state.hskRun.pause") is False and page.evaluate("() => !!papLive()"), "the screen off: the reading's time goes on")
    page.evaluate("() => { __said.length = 0; state.hskRun.ends = Date.now() + 299500; hskClock(); hskClock(); }")
    check(page.evaluate("() => __said.filter(x => x.text.includes('五分钟')).length") == 1 and "Encore 5 minutes" in nb(page.inner_text("#toast")), "five minutes left: said once")
    page.click('.tab[data-view="words"]')
    open_hsk(page, "pap")
    check("sujet 2, lecture, encore 5 minutes" in nb(page.inner_text("#hsk-home")), "another view: it waits, its time too")
    page.click('[data-hsk="resume"]')
    page.evaluate("() => { state.hskRun.ends = Date.now() - 1000; hskClock(); }")
    check(page.evaluate("() => state.hskRun.ph") == "ecriture" and page.locator(".pap-book .pb-pic svg").count() == 5 and "lecture finie" in page.inner_text("#toast"), "its time up: the writing, its pictures")
    no_overflow(page, "on paper, writing")
    shot(page, "hsk4-papier-ecriture")
    page.evaluate("() => { const r = state.hskRun; r.ph = 'lecture'; r.ends = Date.now() - 3600e3; hskClock(); }")
    check(page.evaluate("() => [state.hskRun.ph, state.hskRun.pause, Math.round(state.hskRun.left / 60e3)]") == ["ecriture", True, 25], "seen an hour later: the writing has not begun")
    page.click('[data-hsk="resume"]')
    page.evaluate("() => { state.hskRun.ends = Date.now() - 1000; hskClock(); }")
    check(page.evaluate("() => state.hskRun.ph") == "fin" and "pose ton stylo" in page.inner_text("#toast"), "the end of the written exam")
    no_overflow(page, "on paper, what is left")

    # the writing and the speaking: exercises that come back here
    page.click('[data-hsk="p-ecr"]')
    page.wait_for_selector(".wri-mot")
    check(page.evaluate("() => [state.hskRun.k, state.hskRun.shown, state.hskRun.back.g, state.hskRun.pages.map(p => p.id).join()]") == ["ecr", True, "sujet-2", ",".join(S2["phr"] + S2["txt"])], "the copy beside the models, its own questions")
    page.click("#hsk-stop")
    page.click('[data-hsk="w-stop"]')
    page.wait_for_selector(".pap-ph")
    check(page.evaluate("() => [state.hskRun.k, state.hskRun.ph, state.hskRun.marks.ecr]") == ["pap", "fin", None], "stopped before anything is judged: back to the exam")
    page.click('[data-hsk="p-ecr"]')
    for n in range(6):
        page.click('[data-hsk="w-rate"][data-v="%d"]' % (0 if n == 1 else 1))
    page.wait_for_selector(".hsk-score")
    check(page.locator('#hsk-page [data-hsk="again"]').count() == 0 and page.locator('#hsk-page [data-part]').count() == 0, "judged: on to the exam, nothing else")
    page.reload()
    wait_ready(page)
    open_hsk(page)
    page.click('[data-hsk="home"]')
    page.wait_for_selector(".pap-m")
    check(page.evaluate("() => [state.hskRun.k, state.hskRun.marks.ecr]") == ["pap", 90] and page.input_value('[data-mark="ecr"]') == "90", "after a reload too: its mark, 10 a sentence, 50 the text")
    page.fill('[data-mark="ecr"]', "72")
    check(page.evaluate("() => state.hskRun.marks.ecr") == 72, "a mark of one's own")
    page.click('[data-hsk="p-oral"]')
    page.wait_for_selector("#hsk-page .hsk-n")
    page.click("#hsk-stop")
    page.wait_for_selector(".pap-ph")
    check(page.evaluate("() => [state.hskRun.k, state.hskRun.marks.oral]") == ["pap", None], "the speaking stopped at once: back to the exam too")
    page.evaluate("() => { hsk.pace = 0.002; }")
    page.click('[data-hsk="p-oral"]')
    page.wait_for_selector('[data-hsk="o-end"]', timeout=20000)
    check(page.evaluate("() => state.hskRun.pages.map(p => p.id).join()") == ",".join(S2["rep"] + S2["img"] + S2["ask"]), "the speaking test of the paper")
    page.click('[data-hsk="o-rate"][data-v="0"] >> nth=0')
    page.click('[data-hsk="o-end"]')
    page.wait_for_selector(".hsk-score")
    page.click('[data-hsk="home"]')
    page.wait_for_selector('[data-mark="oral"]')
    check(page.evaluate("() => state.hskRun.marks") == {"ecr": 72, "oral": 80}, "its mark, 20 a question")

    # the answers copied
    page.click('[data-hsk="p-saisie"]')
    check(page.locator(".pap-a").count() == 64 and "0 sur 64" in nb(page.inner_text("#pap-n")), "64 lines of letters to copy")
    low = page.evaluate(CONTRAST, "#hsk-page .pap-q .num")
    check(low == [], "their numbers can be read", low)
    no_overflow(page, "on paper, the answers")
    keys = page.evaluate("""() => { const r = state.hskRun; return r.pages.flatMap(p => { const it = hskItem(p); return hskQids(p).map((q, j) => [...papLetters(p, it)].findIndex((_, n) => hskRight(p, j, papVal(p, it, j, n)))); }); }""")
    check(min(keys) == 0 and max(keys) == 4 and len(keys) == 64, "a right letter for every question", keys)
    keys[0] = (keys[0] + 1) % 4                          # two wrong ones
    keys[40] = (keys[40] + 1) % 5
    for n in keys[:40]:
        page.keyboard.press("abcde"[n])
    rows = page.locator(".pap-a")
    for i in range(40, 63):
        rows.nth(i).locator("button").nth(keys[i]).click()
    check("63 sur 64" in nb(page.inner_text("#pap-n")), "copied with the keyboard, then by touch", page.inner_text("#pap-n"))
    b = rows.nth(5).locator("button").nth(keys[5])
    b.click()
    off = page.evaluate("() => papDone(state.hskRun)")
    b.click()
    check(off == 62 and page.evaluate("() => papDone(state.hskRun)") == 63, "touched again: taken back")
    shot(page, "hsk4-papier-reponses")
    page.click('[data-hsk="p-fin"]')
    check("63/64" in nb(page.inner_text("#hsk-page")), "what is copied is kept")
    page.click('[data-hsk="p-end"]')
    check("1 réponse n’est pas recopiée : elle comptera" in nb(page.inner_text("#pap-confirm")), "an answer not copied: said", nb(page.inner_text("#pap-confirm")))
    page.click('[data-hsk="p-no"]')
    page.click('[data-hsk="p-end"]')
    page.click('[data-hsk="p-end-yes"]')
    page.wait_for_selector(".hsk-score")
    end = nb(page.inner_text("#hsk-page"))
    log = page.evaluate("() => state.hskLog[0]")
    check(log["k"] == "pap" and log["g"] == "sujet-2" and log["pts"] == [97, 94, 72, 80] and len(log["ok"]) == 61 and len(log["ko"]) == 3, "its result, four marks", log)
    check("263" in end and "sur 300" in end and "Écrit réussi" in end and "Oral réussi" in end and page.locator("table.dt tr").count() == 5 and page.locator(".hsk-miss").count() == 3, "the end: over 300, the speaking apart, what to see again", end[:300])
    no_overflow(page, "on paper, the end")
    shot(page, "hsk4-papier-fin")
    page.click('[data-hsk="home"]')
    open_hsk(page, "log")
    last = nb(page.inner_text(".hsk-log li >> nth=0"))
    open_hsk(page, "pap")
    check("Examen sur papier · sujet 2" in last and "263/300" in last and "oral 80 : réussi" in last and "263/300" in nb(page.inner_text('[data-suj="sujet-2"]')), "in the results, beside the paper", last)
    page.click('[data-suj="sujet-2"]')
    check(page.evaluate("() => state.hskLog.filter(e => e.k === 'oral' || e.k === 'ecr').length") == 2, "the speaking and the writing too")
    page.keyboard.press("Escape")
    page.reload()
    wait_ready(page)
    check(page.evaluate("() => state.hskLog[0].pts") == [97, 94, 72, 80], "kept")

    # a paper kept is released once done; not done: no mark
    open_hsk(page)
    res = page.evaluate("""() => { const before = papHeld().has('t1-022');
        hskStart('exam', 'pap', 'sujet-4'); const r = state.hskRun; hskQuiet(); r.ph = 'fin'; r.ans['t1-022'] = 0; hskFinish();
        return { before, after: papHeld().has('t1-022'), three: papHeld().has('t1-015'), pts: state.hskLog[0].pts, end: document.querySelector('#hsk-page').textContent }; }""")
    check(res["before"] and not res["after"] and res["three"] and res["pts"][2:] == [None, None] and "sur 200" in res["end"] and "pas passé" in res["end"], "a paper kept, done: its questions are released; no writing, no speaking: no mark", res["pts"])
    page.click('[data-hsk="home"]')
    open_hsk(page, "log")
    check("/200" in nb(page.inner_text(".hsk-log li >> nth=0")), "over 200 then")
    open_hsk(page, "pap")
    res = page.evaluate("""() => { const run = { kind: 'exam', k: 'pap', g: 'sujet-1', ph: 'lecture', marks: { ecr: 140, oral: 'x' }, pages: papPages(papOf('sujet-1')), start: 5 };
        const a = cleanHskRun(run), b = cleanHskRun({ kind: 'part', k: 'oral', pages: [{ k: 'rep', id: 'rep-001' }], back: run }), c = cleanHskRun({ ...run, ph: 'x', marks: null }), d = cleanHskRun({ kind: 'part', k: 'oral', pages: [{ k: 'rep', id: 'rep-001' }], back: { kind: 'part', k: 't1', pages: [{ k: 't1', id: 't1-001' }] } });
        const e = { start: 9, at: 9, k: 'pap', g: 'sujet-1', ok: ['q'], ko: [], pts: [1, 2, null, 300] };
        return { g: a.g, ph: a.ph, m: a.marks, back: b.back.k + b.back.g, odd: [c.ph, c.marks], none: 'back' in d, pts: cleanHskLog([e])[0].pts, kept: Object.keys(handBack({ 7: { start: 7, at: 7, k: 't1', ok: ['q'], ko: [] } }, { 9: e }, true)) }; }""")
    check(res == {"g": "sujet-1", "ph": "lecture", "m": {"ecr": 100, "oral": None}, "back": "papsujet-1", "odd": ["ecoute", {"ecr": None, "oral": None}], "none": False, "pts": [1, 2, None, 100], "kept": ["7", "9"]}, "read again: cleaned; an older version does not lose its result", res)
    # dropped
    page.evaluate("() => { hskStart('exam', 'pap', 'sujet-1'); hskPause(); }")
    check(page.locator("[data-suj]").count() == 0 and page.locator('[data-hsk="resume"]').count() == 1, "paused: its box instead of the papers")
    page.click('[data-hsk="drop"]')
    page.click('[data-hsk="drop-yes"]')
    check(page.locator("[data-suj]").count() == 6 and page.evaluate("() => state.hskRun") is None, "dropped: the papers again")
    # without a voice
    page.evaluate("() => { tts.ok = false; }")
    page.click('[data-suj="sujet-1"]')
    check(page.locator("[data-pgo]").is_disabled() and "Pas de voix" in nb(page.inner_text("#sheet-body")), "without a voice: it cannot begin here")
    ctx.close()
    # the same paper on the computer
    ctx, page = new_page(browser, errors, size=(1280, 800), mobile=False)
    page.goto(url)
    wait_ready(page)
    open_hsk(page)
    check(page.evaluate(get) == first, "the same paper, the same code on the computer")
    ctx.close()
    httpd.shutdown()


SHIFT = "(days) => { for (const x of Object.values(state.errs)) { if (x.d !== undefined) x.d -= days; x.at -= days * 864e5; } save(); }"   # days go by
ERRS = "(ids) => Object.fromEntries(ids.map(q => [q, state.errs[q] ? { ...state.errs[q] } : null]))"


def notebook(browser, errors):
    """The error notebook: a miss enters it (not what the learner judges), comes back the next day, moves on when passed (in a
    series or in any exercise, when due), goes out after the last step; a series mixes the parts; the notebook of a state from
    before it is made of its results; the home and Progrès."""
    site = fresh_copy("site-hsk-carnet")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    page.evaluate("() => { hsk.pace = 0.002; }")
    today = page.evaluate("() => dayNum()")

    print("error notebook: empty")
    page.click('.tab[data-view="progress"]')
    check(page.is_hidden("#errs-glance"), "Progrès: nothing about the notebook while it is empty")
    menu(page)
    first = page.locator("#hsk-home [data-item]").nth(1)
    check(first.get_attribute("data-item") == "err" and "vide" in nb(first.inner_text()), "the notebook in the sommaire of HSK, after the plan of the day: empty", nb(first.inner_text()))
    open_hsk(page, "err")
    box = nb(page.inner_text("#err-box"))
    check(page.evaluate("() => document.querySelector('#hsk-home .section') === document.querySelector('#err-box')"), "its page: the notebook")
    check("Vide" in box and page.locator("#err-box.quiet").count() == 1 and page.locator('#err-box [data-part="err"]').count() == 0,
          "empty: quiet, no button", box)

    print("error notebook: a miss enters it")
    start_part(page, "e3")
    c = page.evaluate(CUR)
    wrong_single(page, c)
    page.wait_for_selector("#hsk-page .hsk-corr")
    page.click('#hsk-page [data-hsk="next"]')
    page.wait_for_function("() => state.hskRun.i === 1")
    c2 = page.evaluate(CUR)
    right_single(page, c2)
    page.wait_for_selector("#hsk-page .hsk-corr")
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate(ERRS, [c["id"], c2["id"]])
    x = e[c["id"]]
    check(x and x["b"] == 0 and x["d"] == today + 1 and x["n"] == 1 and x["at"] > 0 and e[c2["id"]] is None,
          "a question missed enters, due tomorrow; one passed does not", e)
    end = nb(page.inner_text("#hsk-page .err-end"))
    check("Carnet d’erreurs : 1 question ratée, à revoir demain" in end, "the end of the exercise says it", end)
    page.click('#hsk-page [data-hsk="home"]')
    page.click('[data-hskw="clavier"]')
    page.click('.hsk-part[data-part="w2"]')
    page.wait_for_selector("#hsk-page .hsk-kb")
    w2 = page.evaluate(CUR)
    page.click('#hsk-page [data-hsk="idk"]')
    page.wait_for_selector("#hsk-page .hsk-corr")
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-page .hsk-score")
    check(page.evaluate("(q) => !!state.errs[q] && state.errs[q].b === 0", w2["id"]), "« Je ne sais pas » enters too", w2["id"])
    judged = page.evaluate("""() => { errNote([], ['phr-lifa', 'txt-ami', 'rep-001', 'img-pluie', 'ask-001', 'dia-hotel.0', 'w2:hsk1:爱', 'zz-001']);
        return ['phr-lifa', 'txt-ami', 'rep-001', 'img-pluie', 'ask-001', 'dia-hotel.0', 'w2:hsk1:爱', 'zz-001'].filter(q => q in state.errs); }""")
    check(judged == [], "what the learner judges (speaking, writing), and what is not a question of a part, stays out", judged)
    page.click('#hsk-page [data-hsk="home"]')
    open_hsk(page, "err")
    page.wait_for_selector("#err-box")
    box = nb(page.inner_text("#err-box"))
    check("Rien à revoir aujourd’hui : 2 questions dans le carnet, la prochaine revient demain." in box and page.locator("#err-box.quiet").count() == 1
          and page.locator('#err-box [data-part="err"]').count() == 0, "not due yet: quiet, when the next one comes back", box)
    page.click('.tab[data-view="progress"]')
    check(page.is_visible("#errs-glance") and "2 questions dans le carnet" in nb(page.inner_text("#errs-info")) and page.inner_text("#errs-go") == "Voir le carnet",
          "Progrès: the notebook at a glance", page.inner_text("#errs-glance"))

    print("error notebook: the next day, a series")
    page.evaluate(SHIFT, 1)
    page.click("#errs-go")
    page.wait_for_selector("#err-box")
    check(page.evaluate("() => current") == "hsk" and page.evaluate("() => state.hskRun") is None and page.get_attribute('.tab[data-view="hsk"]', "aria-current") == "page",
          "Voir le carnet: the tab HSK, its notebook")
    box = nb(page.inner_text("#err-box"))
    check("2 questions à revoir aujourd’hui, 2 questions dans le carnet." in box and page.locator("#err-box.quiet").count() == 0
          and page.inner_text('#err-box [data-part="err"]') == "Revoir (2)", "due: Revoir (2)", box)
    groups = page.evaluate("() => [...document.querySelectorAll('#err-box .err-group')].map(d => [d.dataset.err, d.querySelectorAll('li').length])")
    check(groups == [["e3", 1], ["w2", 1]], "a list by part", groups)
    page.click('#err-box .err-group[data-err="w2"] summary')
    item = nb(page.inner_text('#err-box .err-group[data-err="w2"] li'))
    check(w2["it"]["ch"] in item and "1 erreur" in item and "à revoir aujourd’hui" in item, "each question: what it is, its misses, when it comes back", item)
    shot(page, "hsk-carnet")
    low = page.evaluate(CONTRAST, "#err-box .err-list small, #err-box .err-now")
    check(not low, "the notebook's texts readable in every theme", low)
    page.click('#err-box [data-part="err"]')
    page.wait_for_selector("#hsk-run:not([hidden]) #hsk-page .hsk-n")
    run = page.evaluate("() => ({ k: state.hskRun.k, kind: state.hskRun.kind, ids: state.hskRun.pages.map(p => p.id).sort() })")
    check(run == {"k": "err", "kind": "part", "ids": sorted([c["id"], w2["id"]])}, "Revoir: a series of the questions due", run)
    check("carnet d’erreurs" in nb(page.inner_text("#hsk-where")), "the series says it on top", page.inner_text("#hsk-where"))
    for n in range(2):
        cur = page.evaluate(CUR)
        if cur["k"] == "e3":
            right_single(page, cur)
        else:
            wrong = next(x for x in cur["cands"] if x != cur["it"]["ch"]) if len(cur["cands"]) > 1 else None
            if wrong:
                page.click('#hsk-page .hsk-kb [data-a="%s"]' % wrong)
            else:
                page.click('#hsk-page [data-hsk="idk"]')
        page.wait_for_selector("#hsk-page .hsk-corr")
        check(page.evaluate("() => state.hskRun.chk.includes(state.hskRun.i)"), "each page corrected at once (%s)" % cur["k"])
        page.click('#hsk-page [data-hsk="next"]')
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate(ERRS, [c["id"], w2["id"]])
    check(e[c["id"]]["b"] == 1 and e[c["id"]]["d"] == today + 3 and e[c["id"]]["n"] == 1, "passed: the next step, back in 3 days", e[c["id"]])
    check(e[w2["id"]]["b"] == 0 and e[w2["id"]]["d"] == today + 1 and e[w2["id"]]["n"] == 2, "missed again: back to its start, due tomorrow", e[w2["id"]])
    end = nb(page.inner_text("#hsk-page .err-end"))
    check("1 question ratée, à revoir demain" in end and "1 question réussie avance d’une étape" in end, "the end of the series says what moved", end)
    check(page.evaluate("() => state.hskLog[0].k") == "err" and page.locator('#hsk-page [data-hsk="again"]').count() == 0,
          "the series in the results; nothing due left: no « Revoir encore »")
    page.click('#hsk-page [data-hsk="home"]')
    check("Carnet d’erreurs" in last_results(page), "the last results name the notebook")

    print("error notebook: out after the last step")
    page.evaluate("(q) => { Object.assign(state.errs[q], { b: 3, d: dayNum() }); save(); renderHsk(); }", c["id"])
    page.click('#err-box [data-part="err"]')
    page.wait_for_selector("#hsk-page .hsk-n")
    check(page.evaluate("() => state.hskRun.pages.map(p => p.id)") == [c["id"]], "only what is due today")
    right_single(page, page.evaluate(CUR))
    page.wait_for_selector("#hsk-page .hsk-corr")
    page.click('#hsk-page [data-hsk="next"]')
    page.wait_for_selector("#hsk-page .hsk-score")
    x = page.evaluate(ERRS, [c["id"]])[c["id"]]
    check(x == {"b": 4, "n": 1, "at": x["at"]}, "passed at the last step: out of the notebook (kept as out, for the sync)", x)
    check("1 question en sort" in nb(page.inner_text("#hsk-page .err-end")), "the end says it goes out", page.inner_text("#hsk-page .err-end"))
    page.click('#hsk-page [data-hsk="home"]')
    check("1 question dans le carnet" in nb(page.inner_text("#err-box")), "no more counted", page.inner_text("#err-box"))

    print("error notebook: passed in another exercise")
    q1, q2 = DATA["e2"][0]["id"], DATA["e2"][1]["id"]
    page.evaluate("""([q1, q2]) => { state.errs[q1] = { b: 1, d: dayNum(), n: 2, at: 5 }; state.errs[q2] = { b: 1, d: dayNum() + 2, n: 1, at: 5 };
        state.hskRun = { kind: 'part', k: 'e2', start: Date.now(), at: 0, pages: [q1, q2].map(id => ({ k: 'e2', id })), ans: {}, i: 0, chk: [], sec: 0, ends: 0, left: 0, pause: false, done: false };
        save(); renderHsk(true); }""", [q1, q2])
    for n in range(2):
        right_single(page, page.evaluate(CUR))
        page.wait_for_selector("#hsk-page .hsk-corr")
        page.click('#hsk-page [data-hsk="next"]')
    page.wait_for_selector("#hsk-page .hsk-score")
    e = page.evaluate(ERRS, [q1, q2])
    check(e[q1]["b"] == 2 and e[q1]["d"] == today + 7 and e[q2] == {"b": 1, "d": today + 2, "n": 1, "at": 5},
          "a practice: due and passed, it moves on; not due yet, nothing changes", e)
    page.click('#hsk-page [data-hsk="home"]')

    print("error notebook: a series mixes the parts")
    G = json.load(open(os.path.join(REPO, "exos", "gram4.json"), encoding="utf-8"))
    l1 = DATA["l1"][0]["id"]
    free = lambda k: next(x["id"] for x in EXAM4[k] if x["id"] not in KEPT)
    due = [DATA["e4"][0]["id"], l1 + ".1", l1 + ".3", G["gq"][0]["id"], G["gs"][0]["id"], DATA["w1"][0]["id"], free("t1"), free("r4") + ".1",
           free("r5") + ".0", "w2:" + w2["it"]["ch"]]
    kept = next(iter(KEPT)) if KEPT else None
    mix = page.evaluate("""([due, kept]) => {
        state.errs = {}; for (const q of [...due, ...(kept ? [kept] : [])]) state.errs[q] = { b: 0, d: dayNum(), n: 1, at: 1 };
        save(); renderHsk();
        const pages = errPages(), set = Array.from({ length: 30 }, (_, i) => 'e3-' + String(i + 1).padStart(3, '0'));
        state.errs = {}; for (const q of set) state.errs[q] = { b: 0, d: dayNum() - 1, n: 1, at: 1 };
        const big = errPages().length; state.errs = {}; for (const q of due) state.errs[q] = { b: 0, d: dayNum(), n: 1, at: 1 }; save();
        return { pages: pages.map(p => p.k + ' ' + p.id), big, kept: kept ? pages.some(p => kept.startsWith(p.id)) : false }; }""", [due, kept])
    ks = sorted({p.split(" ")[0] for p in mix["pages"]})
    check(len(mix["pages"]) == 9 and ks == ["e4", "gq", "gs", "l1", "r4", "r5", "t1", "w1", "w2"],
          "one page per question due (the two of a page of reading 1 on one), of every part", mix["pages"])
    check(not mix["kept"], "not the exercises of a paper kept for the exam on paper")
    check(mix["big"] == 20, "a series takes 20 questions at most", mix["big"])
    page.evaluate("() => { renderHsk(); }")
    check(page.inner_text('#err-box [data-part="err"]') == "Revoir (10)", "Revoir (10)", page.inner_text("#err-box"))
    page.click('#err-box [data-part="err"]')
    page.wait_for_selector("#hsk-page .hsk-n")
    check(nb(page.inner_text("#hsk-page .hsk-n")).endswith("sur %d" % page.evaluate("() => state.hskRun.pages.reduce((s, p) => s + hskQids(p).length, 0)")),
          "numbered through the series", page.inner_text("#hsk-page .hsk-n"))
    for n in range(9):                                  # every page answered: « Je ne sais pas », or checked empty
        cur = page.evaluate(CUR)
        if page.locator('#hsk-page [data-hsk="idk"]').count():
            page.click('#hsk-page [data-hsk="idk"]')
        elif page.locator('#hsk-page [data-hsk="check"]').count():
            page.click('#hsk-page [data-hsk="check"]')
        elif page.locator('#hsk-page [data-hsk="g-show"]').count():
            page.click('#hsk-page [data-hsk="g-show"]')
            page.click('#hsk-page [data-hsk="g-rate"][data-v="0"]')
        else:                                       # a wrong answer (grammar: the right word is the first)
            page.click('#hsk-page .hsk-opt:not([data-a="%s"])' % (0 if cur["k"] == "gq" else cur["it"]["ans"]))
        if cur["k"] != "gs" or not page.evaluate("() => state.hskRun.done"):
            page.wait_for_function("(i) => state.hskRun.done || state.hskRun.chk.includes(i) || state.hskRun.i > i", arg=cur["i"])
        if not page.evaluate("() => state.hskRun.done") and page.evaluate("(i) => state.hskRun.i === i", cur["i"]):
            page.click('#hsk-page [data-hsk="next"]')
    page.wait_for_selector("#hsk-page .hsk-score")
    n_ko = page.evaluate("() => state.hskLog[0].ko.length")
    e = page.evaluate("() => Object.values(state.errs).filter(x => x.b === 0 && x.n === 2).length")
    check(n_ko >= 10 and e == 10, "every question of the series missed: back to its start", (n_ko, e))
    others = page.evaluate("() => Object.entries(state.errs).filter(([q, x]) => x.n === 1).map(([q]) => q).sort()")
    check(len(others) == n_ko - 10 and all(q.startswith((l1, free("r4"), free("r5"))) for q in others),
          "the other questions of their pages, missed, enter it", others)
    page.click('#hsk-page [data-hsk="home"]')

    print("error notebook: from the results of before")
    old = page.evaluate("""() => {
        const log = [{ start: 9, at: dayStart(dayNum() - 2) + 3600e3, k: 'e2', ok: ['e2-001'], ko: ['e2-002'] },
                     { start: 8, at: 8e11, k: 'exam', ok: ['e2-002'], ko: ['e2-001', 'e3-005', 'w2:hsk1:爱'], pts: [1, 2, 3] },
                     { start: 7, at: 7e11, k: 'oral', ok: [], ko: ['rep-001', 'img-pluie'] },
                     { start: 6, at: 6e11, k: 'l1', ok: [], ko: ['l1-001.3', 'e2-002'] },
                     { start: 5, at: 5e11, k: 'hand', g: 'h3', ok: [], ko: ['hand:把'] }];
        const s = normalizeState({ v: 2, sched: 1, settings: { delays: [1, 3] }, hskLog: log });
        const again = normalizeState({ ...JSON.parse(JSON.stringify(s)), hskLog: log, errs: {} });
        return { errs: s.errs, again: again.errs, at: dayNum(log[0].at) }; }""")
    E = old["errs"]
    check(sorted(E) == ["e2-002", "e3-005", "hand:把", "l1-001.3"], "the questions whose last answer was missed (not what the learner judges, nor an old id)", sorted(E))
    check(E["e2-002"]["n"] == 2 and E["e2-002"]["d"] == old["at"] + 1 and E["e2-002"]["b"] == 0, "due the day after its last miss, its misses counted", E["e2-002"])
    check(old["again"] == {}, "made once: an empty notebook stays empty")
    page.evaluate("""() => { const raw = JSON.parse(localStorage.getItem(KEY)); delete raw.errs;
        raw.hskLog = [{ start: 3, at: Date.now() - 3 * 864e5, k: 'e4', ok: [], ko: ['e4-002'] }]; localStorage.setItem(KEY, JSON.stringify(raw)); }""")
    page.reload()
    wait_ready(page)
    open_hsk(page, "err")
    check(page.evaluate("() => Object.keys(state.errs)") == ["e4-002"] and page.inner_text('#err-box [data-part="err"]') == "Revoir (1)",
          "the app updated: its notebook made of the results kept", page.evaluate("() => state.errs"))
    kept = page.evaluate("""() => { const was = clone(state.errs), raw = JSON.parse(localStorage.getItem(KEY)); delete raw.errs;
        raw.hskLog = []; reloadState(JSON.stringify(raw)); return [same(state.errs, was), 'errs' in docOf(state)]; }""")
    check(kept == [True, True], "another window of a version from before: the notebook stays; shared by the sync", kept)
    page.click('.tab[data-view="progress"]')
    check(page.inner_text("#errs-go") == "Revoir (1)" and "1 question à revoir aujourd’hui" in nb(page.inner_text("#errs-info")), "Progrès: Revoir (1)")
    page.locator("#errs-glance").scroll_into_view_if_needed()
    shot(page, "hsk-carnet-progres")
    page.click("#errs-go")
    page.wait_for_selector("#hsk-run:not([hidden]) #hsk-page .hsk-n")
    check(page.evaluate("() => state.hskRun.k === 'err' && state.hskRun.pages[0].id === 'e4-002'"), "Progrès › Revoir: the series in the HSK view")
    page.click("#hsk-stop")
    ctx.close()
    httpd.shutdown()


def han(c):
    return "㐀" <= c <= "鿿" or "豈" <= c <= "﫿"


def greedy(zh, keys):
    """The words of a text, each the longest of the dictionary that begins there (a character alone when none)."""
    out, i = [], 0
    while i < len(zh):
        if not han(zh[i]):
            i += 1
            continue
        n = 1
        for m in range(min(8, len(zh) - i), 1, -1):
            s = zh[i:i + m]
            if all(han(c) for c in s) and s in keys:
                n = m
                break
        out.append(zh[i:i + n])
        i += n
    return out


def bare(s):
    """Pinyin without its tones, its spaces, its punctuation."""
    s = unicodedata.normalize("NFD", s or "").replace("ü", "u")
    return "".join(c for c in s if c.isalpha() and not unicodedata.combining(c)).lower().replace("ü", "u")


def inside(page, sel):
    """Is the box of sel inside main's (the bars apart) and the window's."""
    return page.evaluate("""(sel) => { const r = document.querySelector(sel).getBoundingClientRect(), M = document.querySelector('#main').getBoundingClientRect();
      return r.width > 0 && r.left >= M.left - 0.5 && r.right <= M.right + 0.5 && r.top >= M.top - 0.5 && r.bottom <= M.bottom + 0.5 && r.right <= innerWidth && r.bottom <= innerHeight; }""", sel)


def reading(browser, errors):
    """Reading with the dictionary: the texts by genre (not those of the papers kept), a text in words (the longest of the
    dictionary), the bubble of a word (its pinyin and senses, its voice, a list, its sheet, a longer word), a word not in the
    dictionary (the form filled in), the pinyin and the translation, the voice sentence by sentence, the questions, the texts read."""
    site = fresh_copy("site-hsk-lecture")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    print("HSK: reading with the dictionary")
    open_hsk(page, "lec")
    GENRES = ["r3", "r4", "r5", "t3", "t4", "l3"]
    check([b.get_attribute("data-rd-g") for b in page.locator("#hsk-home [data-rd-g]").all()] == ["lec3", "lec4"] + GENRES, "a row per genre of text, in the home, the graded texts first")
    r3 = [it for it in EXAM4["r3"] if it["id"] not in KEPT]
    check(len(r3) < len(EXAM4["r3"]) and "0/%d" % len(r3) in nb(page.inner_text('[data-rd-g="r3"]')), "a genre counts its texts, not those of the papers kept", nb(page.inner_text('[data-rd-g="r3"]')))
    pooled = set(page.evaluate("() => READS.flatMap(([k]) => rdPool(k).map(it => it.id))"))
    check(not pooled & KEPT and len(pooled) == sum(1 for k in GENRES[:5] for it in EXAM4[k] if it["id"] not in KEPT) + len(DATA["l3"]),
          "every text but those of the papers kept, in every genre", sorted(pooled & KEPT)[:3])
    shot(page, "hsk-lecture-accueil")

    page.click('[data-rd-g="r3"]')
    page.wait_for_selector("#hsk-read .rd-list")
    check(page.is_hidden("#hsk-home") and page.is_visible("#hsk-read"), "the reader in the place of the home")
    ids = [b.get_attribute("data-rd-id") for b in page.locator("#hsk-read .rd-list [data-rd-id]").all()]
    check(ids == [it["id"] for it in r3], "the list: the genre's texts, in their order, those of the papers kept apart", ids[:3])
    check(page.evaluate("() => document.activeElement.dataset.rd") == "home", "the focus on « ‹ Lectures »")
    no_overflow(page, "reading, the list")
    keys = set(page.evaluate("() => [...wordIndex().keys()]"))

    # a text with a word the dictionary does not have (the test lists: HSK 1 to 3)
    T = next(it for it in r3 if any(w not in keys for w in greedy(it["txt"]["zh"], keys)))
    zh, py = T["txt"]["zh"], T["txt"]["py"]
    page.click('#hsk-read .rd-list [data-rd-id="%s"]' % T["id"])
    page.wait_for_selector("#rd-text .rw")
    words = page.evaluate("() => [...document.querySelectorAll('#rd-text .rw .rz')].map(x => x.textContent)")
    check(words == greedy(zh, keys), "the text cut by the longest words of the dictionary, a character alone else", words[:12])
    check(any(len(w) > 1 for w in words) and page.evaluate("() => document.querySelector('#rd-text').innerText.replace(/\\s/g, '')") == zh,
          "words of several characters, and the whole text", words[:6])
    check(page.evaluate("(id) => !!state.lus[id] && 'lus' in docOf(state)", T["id"]), "the text marked read, shared")
    check(page.locator("#rd-text .rw").first.evaluate("b => { const r = b.getBoundingClientRect(); return r.width >= 34 && r.height >= 34; }"), "a word: a target of 34 px at least")

    print("  the bubble of a word")
    i = words.index(next(w for w in words if len(w) > 1 and w in keys))
    W = page.evaluate("(i) => { const p = rd.words[i], w = rdSpan(p.a, p.n).words[0]; return { id: w.id, h: w.h, p: w.p, s: w.s || w.h, f: frTypo(senses(w.f)[0]), py: pinyinText(w.p) }; }", i)
    page.click('#rd-text .rw[data-i="%d"]' % i)
    page.wait_for_selector("#rd-pop:not([hidden])")
    pop = nb(page.inner_text("#rd-pop"))
    check(W["h"] in pop and W["py"] in pop and nb(W["f"]) in pop, "the bubble: the word, its pinyin, its sense", pop[:120])
    check(page.get_attribute('#rd-text .rw[data-i="%d"]' % i, "aria-expanded") == "true" and page.evaluate("() => document.activeElement.id") == "rd-pop",
          "the word expanded, the focus in the bubble")
    check(inside(page, "#rd-pop"), "the bubble inside the screen")
    page.evaluate("() => { __said.length = 0; }")
    page.click('#rd-pop [data-rd="hear"]')
    check(page.evaluate("() => __said.map(x => x.text)") == [W["s"]], "« Écouter »: the word", page.evaluate("() => __said"))
    page.click('#rd-pop [data-rd="lists"]')
    page.wait_for_selector('#rd-pop [data-rd="inl"][data-l="perso"]')
    page.click('#rd-pop [data-rd="inl"][data-l="perso"]')
    page.wait_for_function("(id) => inList('perso', id)", arg=W["id"])
    check(page.get_attribute('#rd-pop [data-rd="inl"][data-l="perso"]', "aria-checked") == "true" and W["id"] in page.evaluate("() => state.listEdits.perso.add")
          and "Perso" in nb(page.inner_text("#rd-pop")), "« Ajouter à une liste »: the word in Perso, as from its sheet (listEdits)")
    check(page.evaluate("() => document.activeElement.dataset.l") == "perso" and page.is_visible("#rd-pop"), "the bubble stays, the focus on the switch")
    page.click('#rd-pop label[for]:has-text("Perso")')
    page.wait_for_function("(id) => !inList('perso', id)", arg=W["id"])
    check(True, "its name touched: out of Perso again")
    page.click('#rd-pop [data-rd="sheet"]')
    page.wait_for_selector("#sheet:not([hidden])")
    check(page.inner_text("#sheet-title") == W["h"] and page.is_hidden("#rd-pop"), "« La fiche »: the word's sheet")
    page.keyboard.press("Escape")
    page.wait_for_selector("#sheet", state="hidden")
    check(page.is_visible("#rd-text"), "the sheet closed: the text still there")

    last = len(words) - 1
    page.click('#rd-text .rw[data-i="%d"]' % last)
    page.wait_for_selector("#rd-pop:not([hidden])")
    check(inside(page, "#rd-pop"), "the bubble of the last word inside the screen too")
    page.click("#rd-text .rw[data-i=\"%d\"]" % last)
    check(page.is_hidden("#rd-pop"), "the word touched again: the bubble closed")
    page.click('#rd-text .rw[data-i="0"]')
    page.wait_for_selector("#rd-pop:not([hidden])")
    grow = page.locator('#rd-pop [data-rd="grow"]').last
    want = grow.locator(".zh").inner_text().strip()
    grow.click()
    check(page.inner_text("#rd-pop-h") == want and page.locator("#rd-text .rw.sel").count() >= 2, "« Mot plus long »: with the next character", want)
    page.click("#hsk-read .hsk-where")
    check(page.is_hidden("#rd-pop"), "a tap elsewhere closes the bubble")

    print("  a word not in the dictionary")
    u = next(n for n, w in enumerate(words) if w not in keys)
    page.click('#rd-text .rw[data-i="%d"]' % u)
    page.wait_for_selector("#rd-pop:not([hidden])")
    check("Pas dans le dictionnaire" in nb(page.inner_text("#rd-pop")), "the bubble says so", nb(page.inner_text("#rd-pop"))[:100])
    reading_of = page.evaluate("(u) => { const p = rd.words[u]; return [rdRead(p.a, p.n), rd.sents[p.s].zh, rd.sents[p.s].py]; }", u)
    page.click('#rd-pop [data-rd="lists"]')
    page.wait_for_selector("#sheet:not([hidden]) #wform")
    form = page.evaluate("() => ['h', 'p', 'e', 'ep'].map(k => document.querySelector('#f-' + k).value)")
    check(form[0] == words[u] and form[1] == reading_of[0] and bare(form[1]) and form[2] == reading_of[1].strip() and words[u] in form[2] and form[3],
          "« Ajouter à une liste »: the form, filled in from the text (characters, pinyin, the sentence and its pinyin)", form)
    check(page.evaluate("() => document.activeElement.id") == "f-f", "the focus on its French")
    page.fill("#f-f", "mot de la lecture")
    page.click('#wform button[type="submit"]')
    page.wait_for_selector("#sheet", state="hidden")
    check(page.evaluate("(h) => state.custom.some(w => w.h === h && w.f === 'mot de la lecture')", words[u]), "the word added to the dictionary")
    page.wait_for_function("(u) => !!deckIndex().get(rd.words[u].t)", arg=u)
    page.click('#rd-text .rw[data-i="%d"]' % page.evaluate("(h) => rd.words.findIndex(p => p.t === h)", words[u]))
    page.wait_for_selector("#rd-pop:not([hidden])")
    check("mot de la lecture" in page.inner_text("#rd-pop"), "touched again: its sense")
    page.keyboard.press("Escape")

    print("  pinyin, translation, voice, questions")
    page.click('#hsk-read [data-rd="py"]')
    check(page.get_attribute('#hsk-read [data-rd="py"]', "aria-checked") == "true" and page.is_visible("#rd-text .rp"), "« Pinyin »: above the words")
    rps = page.evaluate("() => [...document.querySelectorAll('#rd-text .rp')].map(x => x.textContent).join('')")
    check(bare(rps) == bare(py), "the text's pinyin, lined up on its characters", (rps[:40], py[:40]))
    no_overflow(page, "reading, the pinyin")
    page.click('#hsk-read label.rd-sw:has-text("Traduction")')
    check(page.is_visible("#rd-fr") and nb(T["txt"]["fr"][:30]) in nb(page.inner_text("#rd-fr")), "« Traduction »: its label too")
    page.evaluate("() => { __said.length = 0; }")
    page.click('#hsk-read [data-rd="say"]')
    check(page.inner_text('#hsk-read [data-rd="say"]').strip() == "Arrêter", "« Écouter »: « Arrêter » then")
    page.wait_for_selector("#rd-text .rs.on")
    check(True, "the sentence heard marked")
    sents = page.evaluate("() => rd.sents.filter(S => S.hn).map(S => S.zh)")
    page.wait_for_function("(n) => __said.length >= n && !document.querySelector('#rd-text .rs.on')", arg=len(sents), timeout=20000)
    check(page.evaluate("() => __said.map(x => x.text)") == sents and "".join(sents) == zh, "the text said sentence by sentence", len(sents))
    check(page.inner_text('#hsk-read [data-rd="say"]').strip() == "Écouter", "then « Écouter » again")
    page.evaluate("() => { __said.length = 0; }")
    page.click('#hsk-read [data-rd="say"]')
    page.click('#hsk-read [data-rd="say"]')
    page.wait_for_timeout(900)
    check(len(page.evaluate("() => __said")) <= 1 and not page.locator("#rd-text .rs.on").count(), "« Arrêter » stops it")
    page.click('#rd-qs [data-rd="ans"][data-o="%d"]' % T["ans"])
    check(page.inner_text("#rd-qs .hsk-verdict").strip() == "Juste" and page.locator('#rd-qs [data-rd="ans"]:disabled').count() == len(T["opts"]),
          "the question after the reading, corrected at once")
    check(nb(T["q"]["fr"]) in nb(page.inner_text("#rd-qs")), "its translation then")
    shot(page, "hsk-lecture-texte")

    print("  keyboard, screen reader")
    page.focus('#rd-text .rw[data-i="0"]')
    page.keyboard.press("ArrowRight")
    check(page.evaluate("() => document.activeElement.dataset.i") == "1", "→ : the next word")
    page.keyboard.press("Enter")
    page.wait_for_selector("#rd-pop:not([hidden])")
    check(page.get_attribute("#rd-pop", "role") == "dialog" and page.evaluate("() => document.activeElement.id") == "rd-pop", "Entrée: the bubble, a dialog with the focus")
    page.keyboard.press("Escape")
    check(page.is_hidden("#rd-pop") and page.evaluate("() => document.activeElement.dataset.i") == "1", "Échap: closed, the focus back on the word")
    check(page.evaluate("() => [...document.querySelectorAll('#rd-text .rw')].filter(b => b.tabIndex === 0).length") == 1, "one word in the tab order")

    print("  the texts read, another genre, the papers")
    page.click('#hsk-read [data-rd="list"]')
    page.wait_for_selector("#hsk-read .rd-list")
    row = page.locator('#hsk-read .rd-list [data-rd-id="%s"]' % T["id"])
    check("Lu" in row.inner_text() and page.evaluate("() => document.activeElement.dataset.rdId") == T["id"], "the list: the text marked « Lu », the focus on it")
    page.click('#hsk-read [data-rd="home"]')
    page.wait_for_selector("#hsk-home:not([hidden])")
    check("1/%d" % len(r3) in nb(page.inner_text('[data-rd-g="r3"]')), "the home: one text read")
    t4 = next(it for it in EXAM4["t4"] if it["id"] not in KEPT)
    page.click('[data-rd-g="t4"]')
    page.click('#hsk-read .rd-list [data-rd-id="%s"]' % t4["id"])
    page.wait_for_selector("#rd-text .rw")
    check(page.locator("#rd-qs .hsk-mq").count() == len(t4["qs"]), "a text heard: its questions written", page.locator("#rd-qs .hsk-mq").count())
    page.evaluate("() => { __said.length = 0; }")
    page.click('#hsk-read [data-rd="say"]')
    page.wait_for_function("() => __said.length > 0")
    check(page.evaluate("() => __said[0].voice") == ("Li-Mu" if t4["s"] == "男" else "Tingting"), "said by its voice", page.evaluate("() => __said[0]"))
    page.click('#hsk-read [data-rd="next"]')
    page.wait_for_function("(id) => rd.id !== id", arg=t4["id"])
    n = len(page.evaluate("() => __said"))
    page.wait_for_timeout(900)
    check(page.evaluate("() => !rd.playing") and len(page.evaluate("() => __said")) == n, "« Texte suivant »: the voice stops")
    r5 = next(it for it in EXAM4["r5"] if it["id"] not in KEPT)
    page.evaluate("(id) => rdGo('r5', id)", r5["id"])
    check(page.evaluate("() => [...document.querySelectorAll('#rd-text .rz, #rd-text .rx')].map(x => x.textContent).join('')") == r5["zh"] and not page.locator("#rd-qs .hsk-mq").count(),
          "a text of sentences to place: whole, without questions")
    page.click('#rd-text .rw[data-i="0"]')
    page.evaluate("() => { state.settings.theme = 'dark'; applyLook(state.settings); }")
    if page.get_attribute('#hsk-read [data-rd="py"]', "aria-checked") != "true":
        page.click('#hsk-read [data-rd="py"]')
    page.click('#rd-text .rw[data-i="2"]')
    page.wait_for_selector("#rd-pop:not([hidden])")
    check(page.evaluate(CONTRAST, ".rd-pop-meta, .rd-chips > span, #rd-text .rz") == [], "its texts readable in every theme")
    shot(page, "hsk-lecture-sombre")
    page.evaluate("() => { state.settings.theme = 'auto'; state.settings.textSize = 'xl'; applyLook(state.settings); }")
    last = page.evaluate("() => rd.words.length - 1")
    page.click('#rd-text .rw[data-i="%d"]' % last)
    page.wait_for_selector("#rd-pop:not([hidden])")
    check(inside(page, "#rd-pop"), "the largest text: the bubble inside the screen")
    no_overflow(page, "reading, the largest text")
    shot(page, "hsk-lecture-grand")
    page.evaluate("() => { state.settings.textSize = 'm'; applyLook(state.settings); }")
    page.click('.tab[data-view="study"]')
    page.click('.tab[data-view="prac"]')
    check(page.is_visible("#rd-text") and page.is_hidden("#rd-pop"), "back to Pratique: the text again, the bubble closed")
    held = page.evaluate("() => rdPool('r3').length")
    page.evaluate("() => { state.hskLog = cleanHskLog([{ start: 5, at: 5, k: 'pap', g: 'sujet-3', ok: ['t1-x'], ko: [], pts: [50, 50, null, null] }, ...state.hskLog]); }")
    check(page.evaluate("() => rdPool('r3').length") > held, "a paper kept, once passed: its texts come")
    page.click('#hsk-read [data-rd="list"]')
    page.evaluate("() => hskBegin('part', 'l3')")
    page.wait_for_selector("#hsk-run:not([hidden]) #hsk-page .hsk-n")
    check(page.is_hidden("#hsk-read") and page.evaluate("() => hskSide") == "hsk" and page.get_attribute('.tab[data-view="hsk"]', "aria-current") == "page",
          "an exercise of the HSK begun from Pratique: the tab HSK, the reader hidden")
    page.click("#hsk-stop")
    page.wait_for_selector("#hsk-home:not([hidden]) .hsk-part")
    check(page.is_hidden("#hsk-read") and page.locator('#hsk-home [data-part="l3"]').count() == 1, "the exercise stopped: its part, in the tab HSK")
    page.click('.tab[data-view="prac"]')
    page.wait_for_selector("#hsk-read:not([hidden]) .rd-list")
    check(page.is_hidden("#hsk-home"), "back to Pratique: the list of texts again")
    merged = page.evaluate("""() => { const d = docOf(state), m = mergeDocs({ ...d, lus: { a: 1, b: 1 } }, { ...d, lus: { a: 1, b: 4, c: 2 } }, { ...d, lus: { a: 3, b: 6 } });
      return [m.lus, normalizeState({ v: 2, lus: { x: 5, y: 'z', w: -3 } }).lus]; }""")
    check(merged == [{"a": 3, "b": 6, "c": 2}, {"x": 5}], "the texts read: merged (the latest), cleaned", merged)
    page.evaluate("() => save()")
    page.reload()
    wait_ready(page)
    check(page.evaluate("(id) => storageOK && !!state.lus[id]", T["id"]), "after a reload: the state read again, the text still marked read")
    ctx.close()

    ctx, page = new_page(browser, errors, size=(1366, 768), mobile=False)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    open_hsk(page, "lec")
    page.click('[data-rd-g="l3"]')
    page.click('#hsk-read .rd-list [data-rd-id="%s"]' % DATA["l3"][0]["id"])
    page.wait_for_selector("#rd-text .rw")
    page.click('#rd-text .rw[data-i="1"]')
    page.wait_for_selector("#rd-pop:not([hidden])")
    w = page.evaluate("() => document.querySelector('#hsk-read').getBoundingClientRect().width")
    check(w <= 760 and inside(page, "#rd-pop"), "a computer: the text 760 px wide at most, the bubble inside", w)
    shot(page, "hsk-lecture-ordinateur")
    ctx.close()
    httpd.shutdown()


def graded(browser, errors):
    """The graded texts (exos/lecture.json): a row per level, a series and its episodes, the text cut as written in the file, a
    word's sense here then the dictionary's, the words above the level marked, a name, each sentence's translation (under it, or
    in the bubble), the file's pinyin, a word not in the dictionary added with its sense, the questions, the texts read."""
    site = fresh_copy("site-hsk-gradue")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    print("HSK: graded texts")
    open_hsk(page, "lec")
    by = {n: [t for t in LEC if t["niv"] == n] for n in (3, 4)}
    check(len(by[3]) >= 12 and len(by[4]) >= 12 and len({t["id"] for t in LEC}) == len(LEC), "twelve texts of each level at least", {n: len(v) for n, v in by.items()})
    for n in (3, 4):
        row = nb(page.inner_text('[data-rd-g="lec%d"]' % n))
        check("Niveau %d" % n in row and "0/%d" % len(by[n]) in row, "a row per level, its texts counted", row)
    home = nb(page.inner_text("#hsk-home"))
    check(home.index("Lectures graduées") < home.index("Les textes des exercices"), "the graded texts first, then those of the exercises")

    page.click('[data-rd-g="lec3"]')
    page.wait_for_selector("#hsk-read .rd-list")
    ids = [b.get_attribute("data-rd-id") for b in page.locator("#hsk-read .rd-list [data-rd-id]").all()]
    check(ids == [t["id"] for t in by[3]], "the list: the texts of the level, in the file's order", ids[:3])
    T = by[3][0]
    first = nb(page.inner_text('#hsk-read .rd-list [data-rd-id="%s"]' % T["id"]))
    check(T["t"]["zh"] in first and "%s, épisode 1" % T["serie"]["fr"] in first, "a row: its title, its series and its episode", first)
    page.click('#hsk-read .rd-list [data-rd-id="%s"]' % T["id"])
    page.wait_for_selector("#rd-text .rw")
    check(page.inner_text(".rd-title") == T["t"]["zh"] and T["t"]["fr"] in nb(page.inner_text(".rd-title-fr")), "the text: its title, in Chinese and in French")
    toks = [w for S in T["s"] for w in S["w"] if isinstance(w, list)]
    words = page.evaluate("() => [...document.querySelectorAll('#rd-text .rw .rz')].map(x => x.textContent)")
    check(words == [w[0] for w in toks], "the text cut as written in the file", words[:8])
    whole = "".join(w[0] if isinstance(w, list) else w for S in T["s"] for w in S["w"])
    check(page.evaluate("() => document.querySelector('#rd-text').innerText.replace(/\\s/g, '')") == whole.replace(" ", ""), "the whole text, the translations hidden")
    check(page.locator("#rd-text .rd-par").count() == sum(1 for S in T["s"] if S.get("p")) > 0 and not page.locator("#rd-fr").count(), "its paragraphs; no translation of the whole text")
    above = [w[0] for w in toks if T["g"][w[2]][1] > 0]
    marked = page.evaluate("() => [...document.querySelectorAll('#rd-text .rw.nw .rz')].map(x => x.textContent)")
    check(marked == above and above, "the words above the level marked, those only", marked)
    check(page.evaluate("(id) => !!state.lus[id]", T["id"]), "the text marked read")

    print("  the bubble: here, then the dictionary")
    i = next(n for n, w in enumerate(toks) if w[0] == "岁")
    here = T["g"][toks[i][2]][0]
    page.click('#rd-text .rw[data-i="%d"]' % i)
    page.wait_for_selector("#rd-pop:not([hidden])")
    pop = nb(page.inner_text("#rd-pop"))
    check("Ici : " + nb(here) in pop and "Dans le dictionnaire" in pop and pop.index("Ici") < pop.index("Dans le dictionnaire") and "an (âge)" in pop,
          "a word of the dictionary: its sense here first, then the dictionary's", pop[:160])
    check(page.locator("#rd-pop .rd-here").count() == 1 and inside(page, "#rd-pop"), "inside the screen")
    page.click('#rd-text .rw[data-i="0"]')
    page.wait_for_selector("#rd-pop:not([hidden])")
    check("Nom propre" in nb(page.inner_text("#rd-pop")) and T["g"][toks[0][2]][1] == -1, "a name: said so", nb(page.inner_text("#rd-pop"))[:120])
    u = next(n for n, w in enumerate(toks) if w[0] == "毕业")
    S = next(S for S in T["s"] if any(isinstance(w, list) and w[0] == "毕业" for w in S["w"]))
    page.click('#rd-text .rw[data-i="%d"]' % u)
    page.wait_for_selector("#rd-pop:not([hidden])")
    pop = nb(page.inner_text("#rd-pop"))
    check("Ici : " + nb(T["g"][toks[u][2]][0]) in pop and "Au-dessus du niveau 3 : mot du niveau 4." in pop and "Pas dans le dictionnaire" in pop,
          "a word above the level, not in the dictionary: its sense here, its level", pop[:200])
    check(not page.locator("#rd-pop .rd-sent").count(), "the sentence's translation hidden")
    page.click('#rd-pop [data-rd="tr"]')
    page.wait_for_selector("#rd-pop .rd-sent")
    check(nb(page.inner_text("#rd-pop .rd-sent")) == nb(page.evaluate("(s) => frTypo(s)", S["fr"])) and page.get_attribute('#rd-pop [data-rd="tr"]', "aria-expanded") == "true"
          and page.evaluate("() => document.activeElement.dataset.rd") == "tr", "« La phrase en français »: the sentence's translation, the focus kept")
    page.click('#rd-pop [data-rd="tr"]')
    check(not page.locator("#rd-pop .rd-sent").count(), "touched again: hidden")
    page.click('#rd-pop [data-rd="lists"]')
    page.wait_for_selector("#sheet:not([hidden]) #wform")
    form = page.evaluate("() => ['h', 'p', 'f', 'e', 'ep', 'ef'].map(k => document.querySelector('#f-' + k).value)")
    check(form == ["毕业", toks[u][1], T["g"][toks[u][2]][0], "".join(w[0] if isinstance(w, list) else w for w in S["w"]), S["py"], S["fr"]],
          "« Ajouter à une liste »: the form filled in from the file (its pinyin, its sense here, the sentence and its translation)", form)
    page.click('#wform button[type="submit"]')
    page.wait_for_selector("#sheet", state="hidden")
    check(page.evaluate("() => state.custom.some(w => w.h === '毕业' && w.p === 'bìyè')"), "the word added to the dictionary")
    page.wait_for_function("() => !!deckIndex().get('毕业')")
    page.click('#rd-text .rw[data-i="%d"]' % u)
    page.wait_for_selector("#rd-pop:not([hidden])")
    check("Dans le dictionnaire" in nb(page.inner_text("#rd-pop")) and page.locator('#rd-pop [data-rd="sheet"]').count() == 1 and not page.locator('#rd-pop [data-rd="grow"]').count(),
          "touched again: in the dictionary; never « Mot plus long » (cut as written)")
    page.keyboard.press("Escape")

    print("  pinyin, translation, questions")
    page.click('#hsk-read [data-rd="py"]')
    rps = page.evaluate("() => [...document.querySelectorAll('#rd-text .rp')].map(x => x.textContent)")
    check(len(rps) == len(toks) and all(bare(a) == bare(w[1]) for a, w in zip(rps, toks)), "« Pinyin »: each word's, from the file", rps[:6])
    check(page.locator("#rd-text .rp span.t3").count() > 0, "in tones")
    page.click('#hsk-read label.rd-sw:has-text("Traduction")')
    frl = page.evaluate("() => [...document.querySelectorAll('#rd-text .rd-frl')].filter(x => x.offsetHeight).map(x => x.textContent)")
    check(len(frl) == sum(1 for S in T["s"] if S["fr"]) and nb(frl[0]) == nb(page.evaluate("(s) => frTypo(s)", T["s"][0]["fr"])), "« Traduction »: each sentence's under it", frl[:2])
    no_overflow(page, "graded text, pinyin and translation")
    check(page.locator("#rd-qs .hsk-mq").count() == len(T["qs"]) >= 2, "its questions", page.locator("#rd-qs .hsk-mq").count())
    for j, q in enumerate(T["qs"]):
        page.click('#rd-qs [data-rd="ans"][data-j="%d"][data-o="%d"]' % (j, q["ans"]))
    check(page.locator("#rd-qs .hsk-verdict.ok").count() == len(T["qs"]), "each corrected at once")
    page.click('#rd-text .rw[data-i="%d"]' % i)
    page.wait_for_selector("#rd-pop:not([hidden])")
    page.click('#rd-pop [data-rd="tr"]')
    check(page.evaluate(CONTRAST, ".rd-here, .rd-frl, .rd-sent, .rd-title-fr, #rd-text .rz") == [], "its texts readable in every theme")
    shot(page, "hsk-lecture-graduee")
    page.keyboard.press("Escape")
    page.click('#hsk-read [data-rd="next"]')
    page.wait_for_function("(id) => rd.id === id", arg=by[3][1]["id"])
    check(page.inner_text(".rd-title") == by[3][1]["t"]["zh"] and "épisode 2" in nb(page.inner_text(".rd-title-fr")), "« Texte suivant »: the next episode")
    page.click('#hsk-read [data-rd="list"]')
    page.wait_for_selector("#hsk-read .rd-list")
    check(page.locator("#hsk-read .rd-list .rd-lu").count() == 2, "the list: two texts « Lu »")
    page.click('#hsk-read [data-rd="home"]')
    page.wait_for_selector("#hsk-home:not([hidden])")
    check("2/%d" % len(by[3]) in nb(page.inner_text('[data-rd-g="lec3"]')), "the home: two texts read")

    print("  every text")
    bad = page.evaluate("""(L) => L.map(t => {
      rdGo('lec' + t.niv, t.id);
      const w = t.s.flatMap(S => S.w.filter(x => Array.isArray(x)));
      const ok = rd.id === t.id && rd.words.length === w.length && rd.words.every((p, j) => p.t === w[j][0] && p.py && p.g && p.g[0])
        && rd.syl.every(k => k != null) && rd.sents.length === t.s.length && document.querySelectorAll('#rd-qs .hsk-mq').length === t.qs.length;
      return ok ? null : t.id; }).filter(Boolean)""", LEC)
    check(bad == [], "every text read: its words, their pinyin lined up and their sense, its questions", bad)
    t4 = by[4][0]
    page.evaluate("(id) => rdGo('lec4', id)", t4["id"])
    check(page.inner_text(".rd-title") == t4["t"]["zh"] and page.evaluate("() => rd.T.lec.niv") == 4, "a text of level 4")
    page.reload()
    wait_ready(page)
    check(page.evaluate("(L) => L.every(id => !!state.lus[id])", [t["id"] for t in LEC]), "after a reload: the texts read kept")
    ctx.close()
    httpd.shutdown()


def menus(browser, errors):
    """The tabs HSK and Pratique: a sommaire, then a page per item; the last item opened again; an exercise of one tab while
    another begins in the other."""
    site = fresh_copy("site-hsk-sommaire")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    print("the sommaires of HSK and Pratique")
    menu(page)
    ids = [b.get_attribute("data-item") for b in page.locator("#hsk-home [data-item]").all()]
    check(ids == ["today", "err", "ex4", "wri", "oral", "gram", "mots", "hand", "pap", "hsk3", "fiches", "exam3", "bil", "log"],
          "HSK: fourteen items, the plan of the day and the notebook first, the Bilan and the results last", ids)
    heads = [nb(h) for h in page.locator("#hsk-home h2").all_inner_texts()]
    check(any("HSK 4 (3.0)" in h for h in heads) and any("HSK 3 (2.0)" in h for h in heads), "grouped by level", heads)
    text = nb(page.inner_text("#hsk-home"))
    check(not any(w in text for w in ("Lectures", "Dictée", "Tes tons", "Conversations")), "nothing of Pratique in the tab HSK", text[:400])
    rows = {i: nb(page.inner_text('#hsk-home [data-item="%s"]' % i)) for i in ids}
    check("vide" in rows["err"] and "jamais passé" in rows["exam3"] and "listes 3.0 absentes" in rows["hand"] and "aucun" in rows["log"] and "faites" in rows["hsk3"]
          and "fait" in rows["today"] and "rien en 30 jours" in rows["bil"],
          "each item says where it is", rows)
    check(page.get_attribute('.tab[data-view="hsk"]', "aria-current") == "page" and page.get_attribute("#view-hsk", "aria-label") == "HSK", "the tab HSK")
    no_overflow(page, "the sommaire of HSK")
    shot(page, "hsk-sommaire")
    page.click('#hsk-home [data-item="gram"]')
    page.wait_for_selector("#hsk-home [data-menu]")
    check(nb(page.inner_text("#hsk-home [data-menu]")) == "‹ HSK" and page.evaluate("() => document.activeElement.dataset.menu") == "" and page.locator(".gram-group").count() > 0
          and page.locator("#hsk-home [data-item]").count() == 0, "an item: its page alone, « ‹ HSK », the focus on it")
    page.click("#hsk-home [data-menu]")
    page.wait_for_selector("#hsk-home [data-item]")
    check(page.evaluate("() => document.activeElement.dataset.item") == "gram", "back: the sommaire, the focus on the item")
    page.click('#hsk-home [data-item="gram"]')
    page.wait_for_selector("#hsk-home [data-menu]")

    page.click('.tab[data-view="prac"]')
    page.wait_for_selector("#hsk-home [data-item]")
    ids = [b.get_attribute("data-item") for b in page.locator("#hsk-home [data-item]").all()]
    check(ids == ["lec", "dia", "tons", "dic", "ecoute", "log"], "Pratique: six items", ids)
    check(page.get_attribute('.tab[data-view="prac"]', "aria-current") == "page" and page.get_attribute('.tab[data-view="hsk"]', "aria-current") is None
          and page.get_attribute("#view-hsk", "aria-label") == "Pratique", "the tab Pratique")
    rows = {i: nb(page.inner_text('#hsk-home [data-item="%s"]' % i)) for i in ids}
    check("lus" in rows["lec"] and "faites" in rows["dia"] and "aucune série" in rows["tons"] and "listes 3.0 absentes" in rows["dic"] and "rien à revoir" in rows["ecoute"]
          and "aucun" in rows["log"],
          "each item says where it is", rows)
    no_overflow(page, "the sommaire of Pratique")
    shot(page, "pratique-sommaire")
    page.click('#hsk-home [data-item="tons"]')
    page.wait_for_selector("#hsk-home [data-drill]")
    check(nb(page.inner_text("#hsk-home [data-menu]")) == "‹ Pratique", "« ‹ Pratique »")
    w = page.evaluate("() => [...document.querySelectorAll('.tabs .tab')].map(t => t.getBoundingClientRect().width)")
    check(len(w) == 7 and min(w) >= 34 and page.evaluate("() => document.querySelector('.tabs').scrollWidth <= document.querySelector('.tabs').clientWidth"),
          "seven tabs on a phone, none too narrow", w)

    print("the last item opened again")
    page.click('.tab[data-view="words"]')
    page.click('.tab[data-view="hsk"]')
    page.wait_for_selector("#hsk-home [data-menu]")
    check(page.locator(".gram-group").count() > 0, "HSK again: Grammaire, opened last")
    page.click('.tab[data-view="prac"]')
    page.wait_for_selector("#hsk-home [data-menu]")
    check(page.locator("#hsk-home [data-drill]").count() > 0, "Pratique again: Tes tons")
    page.reload()
    wait_ready(page)
    page.click('.tab[data-view="hsk"]')
    page.wait_for_selector("#hsk-home [data-menu]")
    check(page.locator(".gram-group").count() > 0 and page.evaluate("() => JSON.parse(localStorage.getItem('xingyinyi.onglets'))") == {"hsk": "gram", "prac": "tons"},
          "after a reload too (kept on the device)")
    check(page.evaluate("() => Object.keys(docOf(state)).some(k => /onglet|hskAt/.test(k))") is False, "not shared by the sync")
    page.click('.tab[data-view="hsk"]')
    page.wait_for_selector("#hsk-home [data-item]")
    check(page.locator("#hsk-home [data-menu]").count() == 0, "the tab touched again: the sommaire")

    print("an exercise of one tab, another begun in the other")
    open_hsk(page, "dia")
    page.click('.hsk-part[data-g="dia-hotel"]')
    page.wait_for_selector('#hsk-run:not([hidden]) [data-hsk="o-dia"]')
    page.click('.tab[data-view="hsk"]')
    page.wait_for_selector("#hsk-home:not([hidden]) [data-item]")
    check(page.is_hidden("#hsk-run") and page.evaluate("() => state.hskRun.k") == "dia" and page.locator("#hsk-clock:not([hidden])").count() == 0,
          "the tab HSK: its own pages, the conversation kept")
    page.keyboard.press("a")
    check(page.evaluate("() => Object.keys(state.hskRun.ans).length") == 0, "the keys do nothing to the conversation")
    open_hsk(page, "hsk3")
    page.click('.hsk-part[data-part="e2"]')
    page.wait_for_selector('#hsk-confirm [data-hsk="begin-yes"]')
    say = nb(page.inner_text("#hsk-confirm"))
    check("onglet Pratique (conversation)" in say and "s’arrêtera là" in say, "asked first", say)
    page.click('#hsk-confirm [data-hsk="cancel"]')
    check(page.locator("#hsk-confirm .confirm").count() == 0 and page.evaluate("() => state.hskRun.k") == "dia", "Annuler: the conversation kept")
    page.click('.tab[data-view="prac"]')
    page.wait_for_selector('#hsk-run:not([hidden]) [data-hsk="o-dia"]')
    check(True, "Pratique: the conversation where it was")
    page.evaluate("() => { const r = state.hskRun; r.chk = [0]; r.ans[hskQids(r.pages[0])[0]] = 1; save(); }")
    page.click('.tab[data-view="hsk"]')
    page.click('.hsk-part[data-part="e2"]')
    page.click('#hsk-confirm [data-hsk="begin-yes"]')
    page.wait_for_selector("#hsk-run:not([hidden]) #hsk-page .hsk-n")
    e = page.evaluate("() => state.hskLog[0]")
    check(page.evaluate("() => state.hskRun.k") == "e2" and e["k"] == "dia" and e["g"] == "dia-hotel" and e["ok"] == ["dia-hotel.0"],
          "Commencer: the conversation logged, the exercise begun", e)
    page.click("#hsk-stop")
    page.click('.tab[data-view="prac"]')
    page.wait_for_selector("#hsk-home:not([hidden]) [data-g='dia-hotel']")
    check("1/" in nb(page.inner_text('.hsk-part[data-g="dia-hotel"]')) and "À l’hôtel" in last_results(page, "prac") and "À l’hôtel" not in last_results(page),
          "its result in the results of Pratique, not in those of HSK")
    ctx.close()
    httpd.shutdown()


# results seeded in hskLog for the plan and the Bilan: [days ago, the part, right answers, wrong ones, its questions' part if not it, pts]
SEED = """(rows) => {
  const T = d => dayStart(dayNum() - d) + 36e6, used = window.__used || (window.__used = {});
  const take = (k, n) => { const a = HSK[k].filter(x => k !== 'gq' || x.g).slice(used[k] || 0, (used[k] || 0) + n).map(x => x.id); used[k] = (used[k] || 0) + n; return a; };
  state.hskLog = rows.map(([d, k, ok, ko, q, pts]) => ({ start: T(d) - 6e5, at: T(d), k, ok: take(q || k, ok), ko: take(q || k, ko), ...(pts ? { pts } : {}) }))
    .concat(state.hskLog).sort((a, b) => b.at - a.at);
  save(); renderHskHome(); }"""
PLAN_ROWS = "() => [...document.querySelectorAll('#hsk-home .plan-list .hsk-part')].map(b => [b.dataset.task, b.dataset.part || b.dataset.pa, b.classList.contains('fait')])"
ISO = "(n) => new Date((dayNum() + n) * 864e5).toISOString().slice(0, 10)"


def plan_bilan(browser, errors):
    """HSK › Aujourd'hui (the plan of the day until the exam) and Bilan (where the learner stands, section by section)."""
    site = fresh_copy("site-hsk-plan")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(VOICE)
    page.goto(url)
    wait_ready(page)
    print("the plan of the day")
    menu(page)
    row = nb(page.inner_text('#hsk-home [data-item="today"]'))
    check("0/3" in row and "fait" in row and page.locator('#hsk-home [data-item="today"].hot').count() == 1, "in the sommaire: what is done of the day", row)
    open_hsk(page, "today")
    page.wait_for_selector('#hsk-home .plan-list [data-task="ecoute"]')
    text = nb(page.inner_text("#hsk-home"))
    check(page.evaluate(PLAN_ROWS) == [["mots", "mots", False], ["ecoute", "t1", False], ["lecture", "r1", False]],
          "nothing done yet: the words, then the first two sections of the exam", page.evaluate(PLAN_ROWS))
    check("Choisis la date de l’examen" in text and "Avec la date de l’examen" in text and page.locator("#hsk-home .plan > .plan-date #plan-exam").count() == 1,
          "the exam's date passed: asked first", text[:300])
    page.fill("#plan-exam", page.evaluate(ISO, 300))
    page.wait_for_selector("#hsk-home .plan-set #plan-exam")
    text, W = nb(page.inner_text("#hsk-home")), page.evaluate("() => planWords(dayNum())")
    check(page.evaluate("() => dayOfISO(state.settings.exam) - dayNum()") == 300 and "dans 300 jours" in text and page.evaluate("() => document.activeElement.id") == "plan-exam",
          "the date chosen here: kept, the days left, the focus on the field", text[:200])
    check(W["want"] == math.ceil(W["left"] / 241) and "%d nouveaux mots par jour" % W["want"] in text and "deux mois avant" in text and "0/%d" % W["want"] in text,
          "the new words a day: the first pass over two months before the exam", [W, text[:400]])

    page.evaluate(SEED, [[40, "t1", 2, 8], [10, "t1", 5, 5], [2, "r3", 8, 0], [1, "gq", 1, 3]])
    check(page.evaluate(PLAN_ROWS) == [["mots", "mots", False], ["ecrit", "phr", False], ["oral", "rep", False]],
          "never done first: writing and speaking, before listening (ten days ago) and reading (two days ago)", page.evaluate(PLAN_ROWS))
    check("Aucune réponse encore" in nb(page.inner_text('#hsk-home [data-task="ecrit"]')), "why: no answer yet", page.inner_text('#hsk-home [data-task="ecrit"]'))
    page.click('#hsk-home [data-plan="3"]')
    check(page.evaluate("() => state.settings.hskPlan") == "3" and page.evaluate(PLAN_ROWS)[3][0] == "confus" and page.evaluate("() => document.activeElement.dataset.plan") == "3",
          "three exercises a day: the words that look alike next (the other parts weigh less), the focus on the choice", page.evaluate(PLAN_ROWS))
    page.evaluate(SEED, [[0, "phr", 1, 0]])
    rows = page.evaluate(PLAN_ROWS)
    check([r[0] for r in rows] == ["mots", "ecrit", "oral", "confus"] and [r[2] for r in rows] == [False, True, False, False]
          and "√" in page.inner_text('#hsk-home [data-task="ecrit"]') and "Fait : 1 sur 4" in nb(page.inner_text("#hsk-home .plan-sum")),
          "a sentence written today: done, the plan the same all day", rows)
    page.click('#hsk-home [data-task="confus"]')
    page.wait_for_selector("#hsk-run:not([hidden]) #hsk-page .hsk-n")
    check(page.evaluate("() => state.hskRun.k") == "conf", "a row touched: its exercise begins")
    page.click("#hsk-stop")
    open_hsk(page, "today")
    page.click('#hsk-home [data-plan="1"]')
    page.evaluate("() => { const t = dayNum(); state.log[t] = { n: 0, r: 0, p: planWords(t).want }; save(); renderHskHome(); }")
    text = nb(page.inner_text("#hsk-home"))
    check([r[2] for r in page.evaluate(PLAN_ROWS)] == [True, True] and "Tout est fait pour aujourd’hui" in text and page.locator('#hsk-home [data-pa="more"]').count() == 1,
          "the new words seen, the exercise done: all done, one more offered", page.evaluate(PLAN_ROWS))
    page.click('#hsk-home [data-pa="more"]')
    check([r[0] for r in page.evaluate(PLAN_ROWS)] == ["mots", "ecrit", "oral"] and page.evaluate("() => document.activeElement.dataset.task") == "oral",
          "« Un exercice de plus »: the next one, the focus on it", page.evaluate(PLAN_ROWS))
    page.click('#hsk-home [data-pa="mots"]')
    check(page.evaluate("() => current") == "study", "Mots: to Réviser")

    print("the mock exams in the plan")
    open_hsk(page, "today")
    mock = nb(page.inner_text("#hsk-home .plan-mock"))
    check("Examen blanc" in mock and "aucun" in mock and page.locator('#hsk-home .plan-mock [data-item="ex4"]').count() == 1, "none passed: a mock exam", mock)
    page.evaluate(SEED, [[20, "ex4", 4, 6, "t2", [40, 50]]])
    check(page.locator("#hsk-home .plan-mock").count() == 0, "the last twenty days ago, the exam in 300 days: one every six weeks, not yet")
    page.fill("#plan-exam", page.evaluate(ISO, 100))
    check(page.locator("#hsk-home .plan-mock").count() == 0, "in 100 days: every three weeks, not yet")
    page.fill("#plan-exam", page.evaluate(ISO, 50))
    mock = nb(page.inner_text("#hsk-home .plan-mock"))
    check("Examen sur papier" in mock and "dix jours" in mock and page.locator('#hsk-home .plan-mock [data-item="pap"]').count() == 1, "in 50 days: every ten days, on paper", mock)
    page.click('#hsk-home .plan-mock [data-item="pap"]')
    page.wait_for_selector("#hsk-home [data-suj]")
    check(page.evaluate("() => hskAt.hsk") == "pap", "its button: the exam on paper")
    no_overflow(page, "the plan")
    open_hsk(page, "today")
    shot(page, "hsk-plan")

    print("the Bilan")
    menu(page)
    check(re.search(r"58 %\s+en 30 jours", nb(page.inner_text('#hsk-home [data-item="bil"]'))), "in the sommaire: the right answers of 30 days (19 of 33)", page.inner_text('#hsk-home [data-item="bil"]'))
    open_hsk(page, "bil")
    tiles = {t.get_attribute("data-sec"): nb(t.inner_text()) for t in page.locator("#hsk-home .bil-tile").all()}
    check(list(tiles) == ["ecoute", "lecture", "ecrit", "oral"], "a tile per section of the exam", list(tiles))
    check(tiles["ecoute"].startswith("Écoute") and "45 %" in tiles["ecoute"] and "+25 points" in tiles["ecoute"] and "100 %" in tiles["lecture"] and "le mois d’avant : rien" in tiles["lecture"]
          and "d’après toi" in tiles["ecrit"] and "—" in tiles["oral"] and "rien encore" in tiles["oral"], "the rate of 30 days, against the 30 before", tiles)
    spark = page.evaluate("""() => [...document.querySelectorAll('.bil-spark')].slice(0, 2).map(s => [s.querySelectorAll('i').length, s.getAttribute('role'), s.getAttribute('aria-label'), [...s.querySelectorAll('i')].map(i => i.className)])""")
    check(spark[0][0] == 8 and spark[0][1] == "img" and "semaine du" in spark[0][2] and spark[0][3][-1] == "none" and spark[1][3][-1] == "now",
          "week by week: eight bars, said too, the current week marked", spark)
    types = page.evaluate("() => [...document.querySelectorAll('#hsk-home .bil-types [data-part]')].map(b => b.dataset.part)")
    check(types == ["gq", "t1", "t2", "r3"], "the parts with three answers at least, from the weakest (the mock exam's answers count for their part)", types)
    check("Examen blanc HSK 4" in nb(page.inner_text("#hsk-home .hsk-log")), "the mock exams", page.inner_text("#hsk-home .hsk-log"))
    fiche = page.evaluate("() => document.querySelector('#hsk-home [data-fiche]').dataset.fiche")
    check(fiche.startswith("gram-") and "ratées" in nb(page.inner_text("#hsk-home [data-fiche]")), "the fiches where the answers went wrong", fiche)
    page.click("#hsk-home [data-fiche]")
    page.wait_for_selector(".fiche-schema")
    check(fiche in page.evaluate("() => [...HSK_FICHES.keys()]") and page.locator("#sheet .fiche-schema").count() > 0, "a fiche touched: its sheet")
    page.keyboard.press("Escape")
    page.wait_for_selector("#sheet", state="hidden")
    no_overflow(page, "the Bilan")
    shot(page, "hsk-bilan")
    ctx.close()
    httpd.shutdown()


# the voices of a device with French ones too: a novelty voice first (not taken), then Thomas
EC_VOICE = """
window.__said = [];
(() => {
  const voices = [{ name: "Tingting", lang: "zh-CN" }, { name: "Eddy (français (France))", lang: "fr-FR" }, { name: "Thomas", lang: "fr-FR" }, { name: "Amélie", lang: "fr-CA" }];
  const stub = { getVoices: () => voices, cancel() {}, addEventListener() {},
    speak(u) { __said.push({ text: u.text, voice: u.voice && u.voice.name, lang: u.lang }); setTimeout(() => u.onend && u.onend(), 15); } };
  Object.defineProperty(window, "speechSynthesis", { value: stub, configurable: true });
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
})();
"""


def listening(browser, errors):
    """Pratique › Écoute en continu: the words to review, the new ones, those seen; each word said in Chinese and its sense in a
    French voice, its example and the example's translation, as it is said shown on the page; the French first; without the
    example; pause, the word before and after, the keyboard; paused by another tab, not by the app hidden; other words chosen
    while it plays; the black screen left by a long press; the end said."""
    site = fresh_copy("site-hsk-ecoute")
    httpd, url = serve(site)
    ctx, page = new_page(browser, errors)
    ctx.add_init_script(EC_VOICE)
    said = lambda: page.evaluate("() => __said.map(x => [x.text, x.lang, x.voice])")
    st = lambda: page.evaluate("() => [ec.st, ec.i, ec.j]")
    page.goto(url)
    wait_ready(page)
    print("Pratique: listening on the go")
    cases = page.evaluate("""() => [ecFr('particule de détermination (我的书 = mon livre)'), ecFr('connaître (qqn), reconnaître'), ecFr('trop (太…了)'),
        ecFr('fig. lumière ; adj. clair'), ecFr('ne… pas (action passée : 我没有去 = je n’y suis pas allé)'), ecFr('heure (三点 = 3 h) ; un peu ; point')]""")
    check(cases == ["particule de détermination", "connaître (quelqu’un), reconnaître", "trop", "au figuré lumière; adjectif clair", "ne… pas",
                    "heure; un peu; point"], "the French said without its Chinese, the abbreviations in full", cases)
    check(page.evaluate("() => frVoice().name") == "Thomas", "a French voice of France, not a novelty one")

    open_hsk(page, "ecoute")
    home = nb(page.inner_text("#hsk-home"))
    check("Aucun mot à revoir aujourd’hui" in home and page.is_disabled('#ec-btns [data-ec="go"]') and "Pas de voix française" not in home,
          "nothing to review yet: « Écouter » off", home[:500])
    page.click('#hsk-home [data-ecsrc="nouveaux"]')
    check(page.is_enabled('#ec-btns [data-ec="go"]') and "20" in nb(page.inner_text('[data-ecsrc="nouveaux"]')), "the next 20 new words")
    page.click('#hsk-home [data-ecsrc="revoir"]')
    ids = page.evaluate("""() => { const t = dayNum(), L = lineOf(t).map(id => BYID.get(id)).filter(w => w.e && w.ef && senses(w.f).length).slice(0, 3);
        L.forEach((w, n) => { state.cards[w.id] = { b: 1, d: t - 1, r: 1, t: t - 2 - n, s: t - 9, kn: 1 }; }); save(); renderHskHome(); return ecPool('revoir'); }""")
    words = page.evaluate("(ids) => ids.map(id => { const w = BYID.get(id); return { zh: w.s || w.h, h: w.h, f: ecFr(senses(w.f).join(' ; ')), e: w.e, ef: ecFr(w.ef) }; })", ids)
    check(len(ids) == 3 and "3" in nb(page.inner_text('[data-ecsrc="revoir"]')), "three words due", ids)

    page.evaluate("() => { hsk.pace = 1; __said.length = 0; }")
    page.click('#ec-btns [data-ec="go"]')
    page.wait_for_function("() => __said.length === 1 && !ec.saying")
    w = words[0]
    check(said() == [[w["zh"], "zh-CN", "Tingting"]], "the word first, in Chinese", said())
    check(page.locator("#ec-now .ec-w").count() == 1 and page.locator("#ec-now .ec-f, #ec-now .ec-e").count() == 0
          and "Mot 1 sur 3" in nb(page.inner_text("#ec-now")), "shown as it is said: the word, not yet its sense", page.inner_text("#ec-now"))
    page.click('#ec-btns [data-ec="toggle"]')
    check(st()[0] == "pause" and nb(page.inner_text('#ec-btns [data-ec="toggle"]')) == "Reprendre"
          and page.evaluate("() => document.activeElement.dataset.ec") == "toggle", "« Pause »: the focus stays on its button")
    check(page.locator("#ec-now .ec-f, #ec-now .ec-e, #ec-now .ec-ef").count() == 3 and w["h"] in page.inner_text("#ec-now"), "paused: the whole word shown")
    marks = page.evaluate("() => [...document.querySelectorAll('#ec-now .ec-e mark')].map(m => [m.closest('.zh') ? 'zh' : 'py', getComputedStyle(m).backgroundColor, getComputedStyle(m).textDecorationLine])")
    check(len(marks) >= 2 and {m[0] for m in marks} == {"zh", "py"} and all(m[1] == "rgba(0, 0, 0, 0)" and "underline" in m[2] for m in marks),
          "the word underlined in its example, as on the card", marks)
    page.wait_for_timeout(300)
    check(len(said()) == 1, "paused: nothing more said", said())
    no_overflow(page, "the listening")
    shot(page, "ecoute-pause")
    low = page.evaluate(CONTRAST, ".ec-set .seg .num, .ec-ef, .ec-e .py, .ec-now .hsk-n")
    check(low == [], "its texts readable in every theme", low)

    page.evaluate("() => { hsk.pace = 0.01; }")
    page.click('#ec-btns [data-ec="toggle"]')
    page.wait_for_function("() => ec.st === 'end'")
    want = [[w["zh"], "zh-CN", "Tingting"]] + [x for w in words for x in ([[w["f"], "fr-FR", "Thomas"], [w["e"], "zh-CN", "Tingting"], [w["ef"], "fr-FR", "Thomas"]]
            if w is words[0] else [[w["zh"], "zh-CN", "Tingting"], [w["f"], "fr-FR", "Thomas"], [w["e"], "zh-CN", "Tingting"], [w["ef"], "fr-FR", "Thomas"]])]
    check(said()[:-1] == want, "back where it was: its sense; each word, its sense in French, its example, its translation", said())
    check(said()[-1] == ["Fin de l’écoute.", "fr-FR", "Thomas"], "the end said", said()[-1:])
    check("Écoute finie : 3 mots" in nb(page.inner_text("#ec-now")) and page.locator('#ec-btns [data-ec="go"]').count() == 1, "the end: « Recommencer »")

    print("Pratique: listening, the French first, without the example")
    page.click('#hsk-home [data-ecfirst="fr"]')
    page.click('#hsk-home [data-ecex="sans"]')
    page.evaluate("() => { __said.length = 0; }")
    page.click('#ec-btns [data-ec="go"]')
    page.wait_for_function("() => ec.st === 'end'")
    check(said()[:-1] == [x for w in words for x in [[w["f"], "fr-FR", "Thomas"], [w["zh"], "zh-CN", "Tingting"]]], "its sense, then the word; no example", said())

    print("Pratique: listening, the word before and after, the keyboard")
    page.evaluate("() => { hsk.pace = 1; __said.length = 0; }")
    page.click('#ec-btns [data-ec="go"]')
    page.wait_for_function("() => __said.length === 1 && !ec.saying")
    check(page.locator("#ec-now .ec-f").count() == 1 and page.locator("#ec-now .ec-w").count() == 0, "the French first: the word hidden while you look for it")
    page.click('#ec-btns [data-ec="next"]')
    page.wait_for_function("() => __said.length === 2 && !ec.saying")
    check(st()[:2] == ["play", 1] and said()[-1] == [words[1]["f"], "fr-FR", "Thomas"], "« Suivant »: the next word", said())
    page.click('#ec-btns [data-ec="prev"]')
    page.wait_for_function("() => __said.length === 3 && !ec.saying")
    check(st()[:2] == ["play", 1] and said()[-1] == [words[1]["f"], "fr-FR", "Thomas"], "« Précédent » once it has begun: the same word again", said())
    page.evaluate("() => document.activeElement.blur()")
    page.keyboard.press(" ")
    check(st()[0] == "pause", "Space: pause")
    page.keyboard.press("ArrowLeft")
    check(st()[:2] == ["pause", 0] and words[0]["h"] in page.inner_text("#ec-now"), "←: the word before, shown whole")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowRight")
    check(st()[0] == "end", "→ after the last word: the end")
    page.click('#ec-btns [data-ec="go"]')
    page.wait_for_function("() => __said.length && !ec.saying && ec.i === 0")
    page.evaluate("() => document.activeElement.blur()")
    page.keyboard.press("ArrowRight")
    check(st()[:2] == ["play", 1], "→ while it plays: the next word")

    print("Pratique: listening, another tab, the app hidden")
    page.click('.tab[data-view="study"]')
    n = len(said())
    page.wait_for_timeout(300)
    check(st()[0] == "pause" and len(said()) == n, "another tab: paused, silent")
    menu(page, "prac")
    check("en pause" in nb(page.inner_text('#hsk-home [data-item="ecoute"]')), "the sommaire: paused")
    open_hsk(page, "ecoute")
    check(nb(page.inner_text('#ec-btns [data-ec="toggle"]')) == "Reprendre", "its page again: « Reprendre »")
    page.evaluate("() => { hsk.pace = 0.01; }")
    page.click('#ec-btns [data-ec="toggle"]')
    page.evaluate("() => { Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }")
    n = len(said())
    page.wait_for_function("(n) => __said.length > n + 1 || ec.st === 'end'", arg=n)
    check(st()[0] in ("play", "end"), "the app hidden: the voice goes on", st())
    page.evaluate("() => { Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }")
    page.click('#ec-btns [data-ec="stop"]')

    print("Pratique: listening, other words while it plays, the black screen")
    page.evaluate("() => { hsk.pace = 1; __said.length = 0; }")
    page.click('#ec-btns [data-ec="go"]')
    page.wait_for_function("() => __said.length === 1 && !ec.saying")
    page.click('#hsk-home [data-ecsrc="vus"]')
    page.wait_for_function("() => __said.length === 2")
    check(st()[:2] == ["play", 0] and sorted(page.evaluate("() => ec.ids")) == sorted(ids) and page.evaluate("() => document.activeElement.dataset.ecsrc") == "vus",
          "« Déjà vus » while it plays: those words, from the first", st())
    page.click('#ec-btns [data-ec="black"]')
    check(page.is_visible("#ec-black") and page.evaluate("() => document.activeElement.id") == "ec-black", "the black screen, over everything")
    shot(page, "ecoute-ecran-noir")
    page.mouse.click(195, 420)
    page.wait_for_timeout(400)
    check(page.is_visible("#ec-black") and "plus longtemps" in nb(page.inner_text("#ec-black")), "a touch: still black", page.inner_text("#ec-black"))
    page.mouse.move(195, 420)
    page.mouse.down()
    page.wait_for_timeout(900)
    check("Lâche" in nb(page.inner_text("#ec-black")), "held: « Lâche l’écran »")
    page.mouse.up()
    page.wait_for_selector("#ec-black", state="detached")
    check(st()[0] == "play" and page.evaluate("() => document.activeElement.dataset.ec") == "black", "let go: back, the voice still on, the focus on « Écran noir »", st())
    page.click('#ec-btns [data-ec="black"]')
    page.keyboard.press("Escape")
    check(page.locator("#ec-black").count() == 0, "Échap: back")
    page.click('#ec-btns [data-ec="stop"]')
    check(st()[0] == "" and page.locator('#ec-btns [data-ec="go"]').count() == 1, "« Arrêter »: « Écouter » again")
    page.evaluate("() => { const r = document.documentElement; r.dataset.theme = 'dark'; r.dataset.mode = 'dark'; hsk.pace = 1; }")
    page.click('#ec-btns [data-ec="go"]')
    page.wait_for_function("() => __said.length && ec.j >= 1 && !ec.saying")
    shot(page, "ecoute-sombre")
    page.click('#ec-btns [data-ec="stop"]')
    ctx.close()
    httpd.shutdown()


def main():
    site = fresh_copy("site-hsk")
    httpd, url = serve(site)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        menus(browser, errors)
        plan_bilan(browser, errors)
        notebook(browser, errors)
        by_hand(browser, errors)
        dictation(browser, errors)
        speaking(p, errors)
        hearing(p, errors)
        aloud(p, errors)
        listening(browser, errors)
        writing(browser, errors)
        grammar(browser, errors)
        words(browser, errors)
        lexicon()
        listening_reading(browser, errors)
        paper(browser, errors)
        reading(browser, errors)
        graded(browser, errors)
        ctx, page = new_page(browser, errors)
        ctx.add_init_script(VOICE)
        page.goto(url)
        wait_ready(page)

        print("data")
        counts = {k: len(DATA[k]) for k in ("e2", "e3", "e4", "l1", "l2", "l3", "w1")}
        check(all(counts[k] >= 10 for k in ("e2", "e3", "e4", "l3")) and counts["l1"] >= 2 and counts["l2"] >= 2 and counts["w1"] >= 5,
              "exos/hsk3.json holds a mock exam at least", counts)
        fiches = DATA["fiches"]
        per = {f["id"]: sum(1 for x in DATA["w1"] if x.get("g") == f["id"]) for f in fiches}
        check(len(fiches) >= 15 and min(per.values()) >= 5, "fiches of word order, five sentences each at least", per)

        print("home")
        page.evaluate("() => { state.settings.exam = new Date((dayNum() + 10) * 864e5).toISOString().slice(0, 10); save(); }")
        menu(page)
        check("Examen le" in nb(page.inner_text("#hsk-home")), "the exam's date and the days left, in the sommaire", page.inner_text("#hsk-home")[:300])
        open_hsk(page, "hsk3")
        parts = page.evaluate("() => HSK_KEYS.filter(k => document.querySelector('.hsk-part[data-part=' + k + ']')).length")
        check(parts == 8, "eight parts (the listening without its pictures)", parts)
        rows = nb(page.evaluate("() => document.querySelector('.hsk-part[data-part=e2]').closest('ul').innerText"))
        check("0 sur 30 faites" in rows and "Caractère d’après son pinyin" in rows, "each part with its questions done", rows[:200])
        no_overflow(page, "home")
        shot(page, "hsk-accueil")
        open_hsk(page, "fiches")
        check(page.locator(".hsk-part[data-fiche]").count() == len(fiches), "a row per fiche of word order", page.locator(".hsk-part[data-fiche]").count())
        open_hsk(page, "exam3")
        check(page.locator('#hsk-home [data-hsk="exam"]').count() == 1, "the mock exam: its button")

        print("practice: true or false")
        start_part(page, "e2")
        c = page.evaluate(CUR)
        page.wait_for_function("() => __said.length > 0")
        said = page.evaluate("() => __said")
        check(said[0]["text"] == c["it"]["t"]["zh"], "the sentence is heard (once in a practice)", said[:2])
        check(c["it"]["q"]["zh"] in page.inner_text("#hsk-page") and c["it"]["t"]["zh"] not in page.inner_text("#hsk-page"),
              "the statement shown, the sentence heard only")
        right_single(page, c)
        page.wait_for_selector("#hsk-page .hsk-corr")
        corr = page.inner_text("#hsk-page .hsk-corr")
        check("Juste" in corr and c["it"]["t"]["zh"] in corr and c["it"]["t"]["fr"].split(" ")[0] in corr,
              "corrected at once: what was heard, its pinyin and translation", corr[:200])
        check(page.locator("#hsk-page .hsk-py span.t1, #hsk-page .hsk-py span.t2, #hsk-page .hsk-py span.t3, #hsk-page .hsk-py span.t4").count() > 0, "the pinyin in tones")
        ok_n = 1
        for n in range(9):
            page.click('#hsk-page [data-hsk="next"]')
            page.wait_for_function("(i) => state.hskRun.i === i", arg=n + 1)
            c = page.evaluate(CUR)
            if n % 2:
                right_single(page, c)
                ok_n += 1
            else:
                wrong_single(page, c)
            page.wait_for_selector("#hsk-page .hsk-corr")
        check("Raté" in page.inner_text("#hsk-page .hsk-corr") or "Juste" in page.inner_text("#hsk-page .hsk-corr"), "each answer corrected")
        check(nb(page.inner_text('#hsk-page [data-hsk="next"]')) == "Voir le résultat", "the last question leads to the result")
        page.click('#hsk-page [data-hsk="next"]')
        page.wait_for_selector("#hsk-page .hsk-score")
        check(page.inner_text("#hsk-page .hsk-score b") == str(ok_n), "the score of the practice", page.inner_text("#hsk-page .hsk-score"))
        log = page.evaluate("() => state.hskLog[0]")
        check(log["k"] == "e2" and len(log["ok"]) == ok_n and len(log["ko"]) == 10 - ok_n, "the result kept (questions passed and missed)", log)
        check(page.locator("#hsk-page details.hsk-miss").count() == 10 - ok_n, "the questions missed, with their correction",
              page.locator("#hsk-page details.hsk-miss").count())
        page.click('#hsk-page [data-hsk="home"]')
        page.wait_for_selector("#hsk-home .hsk-part")
        row = nb(page.inner_text('.hsk-part[data-part="e2"]'))
        check(("%d/10" % ok_n) in row and "10 sur 30 faites" in row, "the part shows its last score", row)
        page.click('.hsk-part[data-part="e2"]')
        page.wait_for_selector("#hsk-page .hsk-n")
        firsts = page.evaluate("() => state.hskRun.pages.map(p => p.id)")
        check(not set(firsts) & set(log["ok"] + log["ko"]), "the questions never asked come first", firsts)
        page.click("#hsk-stop")                       # stopped before any answer: nothing kept
        page.wait_for_selector("#hsk-home .hsk-part")
        check(page.evaluate("() => state.hskRun === null && state.hskLog.length === 1"), "a practice stopped before its first answer leaves nothing")

        print("practice: a dialogue, its voices")
        page.evaluate("() => { __said.length = 0; }")
        start_part(page, "e3")
        c = page.evaluate(CUR)
        n_lines = len(c["it"]["dia"]) + 1
        page.wait_for_function("(n) => __said.length >= n", arg=n_lines)
        said = page.evaluate("() => __said")
        dia = c["it"]["dia"]
        check([s["text"] for s in said[:n_lines]] == [d["zh"] for d in dia] + ["问：" + c["it"]["q"]["zh"]], "the dialogue, then its question", said)
        check(all(s["voice"] == ("Li-Mu" if d["s"] == "男" else "Tingting") for s, d in zip(said, dia)), "a man's voice and a woman's", said)
        opts = page.locator("#hsk-page .hsk-opt").all_inner_texts()
        check([o.split("\n")[0].strip() for o in opts] == ["A", "B", "C"] and sorted(o.split("\n")[-1].strip() for o in opts) == sorted(x["zh"] for x in c["it"]["opts"]),
              "three answers lettered A, B, C, in another order", opts)
        wrong_single(page, c)
        page.wait_for_selector("#hsk-page .hsk-corr")
        check(page.locator('#hsk-page .hsk-opt.ok[data-a="%d"]' % c["it"]["ans"]).count() == 1 and page.locator("#hsk-page .hsk-opt.ko").count() == 1,
              "the right answer marked, and the one given")
        corr = page.inner_text("#hsk-page .hsk-corr")
        check("Raté" in corr and dia[0]["s"] + "：" + dia[0]["zh"] in corr and "问：" in corr, "the dialogue in the correction", corr[:300])
        page.evaluate("() => { __said.length = 0; }")
        page.click('#hsk-page [data-hsk="replay"]')
        page.wait_for_function("(n) => __said.length >= n", arg=n_lines)
        check(page.evaluate("() => __said[0].text") == dia[0]["zh"], "Écouter: the dialogue again")
        no_overflow(page, "dialogue")
        shot(page, "hsk-dialogue-corrige")
        page.click("#hsk-stop")                       # stopped after one answer: its result is kept
        page.wait_for_selector("#hsk-page .hsk-score")
        check(page.evaluate("() => state.hskLog[0].k === 'e3' && state.hskLog[0].ko.length === 1 && !state.hskLog[0].ok.length"), "Arrêter: the questions answered count")
        page.click('#hsk-page [data-hsk="home"]')

        print("practice: reading, part 1")
        start_part(page, "l1")
        c = page.evaluate(CUR)
        check(page.locator("#hsk-page .hsk-gq").count() == 5 and page.locator("#hsk-page .hsk-bank li").count() == 5, "five sentences, five answers")
        perm = c["perm"]
        # the letter of pair 1 on sentence 0 then on sentence 1: it leaves sentence 0
        page.click('#hsk-page .hsk-letters [data-q="0"][data-a="1"]')
        page.click('#hsk-page .hsk-letters [data-q="1"][data-a="1"]')
        a = page.evaluate("() => state.hskRun.ans")
        check(a.get(c["id"] + ".1") == 1 and (c["id"] + ".0") not in a, "a letter goes to one sentence only", a)
        check(page.locator("#hsk-page .hsk-bank li.used").count() == 1, "the letter used is dimmed")
        for j in (0, 2, 3):                           # sentences 0 to 3 right (1 already is), the last one left without an answer
            page.click('#hsk-page .hsk-letters [data-q="%d"][data-a="%d"]' % (j, j))
        page.click('#hsk-page [data-hsk="check"]')
        page.wait_for_selector("#hsk-page .hsk-corr")
        check(nb(page.inner_text("#hsk-page .hsk-verdict")).startswith("4 sur 5"), "corrected together: 4 sur 5", page.inner_text("#hsk-page .hsk-verdict"))
        check(page.locator("#hsk-page .hsk-letters button.ok").count() == 5, "the right letter of each sentence shown")
        no_overflow(page, "reading 1")
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-page .hsk-score")
        page.click('#hsk-page [data-hsk="home"]')

        print("practice: reading, part 2")
        start_part(page, "l2")
        c = page.evaluate(CUR)
        it = c["it"]
        check(page.locator("#hsk-page .hsk-bank.words > span").count() == 6, "six words lettered A to F")
        for j, x in enumerate(it["items"]):
            page.click('#hsk-page .hsk-letters [data-q="%d"][data-a="%s"]' % (j, x["mot"]))
        blank = page.inner_text("#hsk-page .hsk-gq .hsk-blank")
        check(blank == it["items"][0]["mot"], "the word chosen fills the blank", blank)
        dialogue = any("\n" in x["zh"] for x in it["items"])
        check(not dialogue or page.locator("#hsk-page .hsk-gq br").count() > 0, "a dialogue on two lines")
        page.click('#hsk-page [data-hsk="check"]')
        page.wait_for_selector("#hsk-page .hsk-corr")
        corr = page.inner_text("#hsk-page .hsk-corr")
        check(nb(page.inner_text("#hsk-page .hsk-verdict")).startswith("5 sur 5") and "Les mots" in corr, "all right; the six words with their meaning", corr[-300:])
        check(page.locator("#hsk-page .hsk-corr mark").count() >= 5, "the word marked in each sentence")
        no_overflow(page, "reading 2")
        shot(page, "hsk-mot-a-placer")
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-page .hsk-score")
        page.click('#hsk-page [data-hsk="home"]')

        print("practice: words in order")
        alt = next(x for x in DATA["w1"] if x.get("alt"))
        page.evaluate("""(id) => { const it = HSK_BY.get(id), perm = [...it.blocs.keys()].reverse();
            state.hskRun = { kind: 'part', k: 'w1', start: Date.now(), at: 0, pages: [{ k: 'w1', id, perm }], ans: {}, i: 0, chk: [], sec: 2, ends: 0, left: 0, pause: false, done: false };
            renderHsk(true); }""", alt["id"])
        target = alt["alt"][0].rstrip("。？！")
        order = bloc_order(alt["blocs"], target)       # the blocks of the other right order
        put_blocs(page, order[:2])
        page.click('#hsk-page .hsk-line .bloc[data-out="1"]')   # taken back out
        check(page.evaluate("() => state.hskRun.ans[state.hskRun.pages[0].id]") == order[:1], "a block taken back out of the sentence")
        put_blocs(page, order[1:])
        check(page.inner_text("#hsk-page .hsk-line").replace("\n", "") == target, "the blocks make the sentence", page.inner_text("#hsk-page .hsk-line"))
        page.click('#hsk-page [data-hsk="check"]')
        page.wait_for_selector("#hsk-page .hsk-corr")
        check(page.inner_text("#hsk-page .hsk-verdict") == "Juste" and "Juste aussi" in page.inner_text("#hsk-page .hsk-corr"),
              "another right order is right too", page.inner_text("#hsk-page .hsk-corr")[:200])
        shot(page, "hsk-ordre")
        page.click('#hsk-page [data-hsk="next"]')
        page.wait_for_selector("#hsk-page .hsk-score")
        page.click('#hsk-page [data-hsk="home"]')

        print("word order: a fiche, then its sentences")
        open_hsk(page, "fiches")
        f = next(x for x in fiches if x["id"] == "ba")
        mine = {x["id"] for x in DATA["w1"] if x.get("g") == "ba"}
        page.click('.hsk-part[data-fiche="ba"]')
        page.wait_for_selector("#sheet:not([hidden]) .fiche")
        body = nb(page.inner_text("#sheet-body"))
        check(nb(page.inner_text("#sheet-title")) == f["nom"], "the fiche's name on top", page.inner_text("#sheet-title"))
        check(page.locator("#sheet-title .zhi").first.inner_text() in f["nom"], "the Chinese of its name in the Chinese font", page.inner_html("#sheet-title"))
        check(page.locator("#sheet-body .slot").count() == sum(len(s["slots"]) for s in f["schemas"]) and page.locator("#sheet-body .slot.on").count() >= 1,
              "its pattern in boxes, the rule's marked", page.locator("#sheet-body .slot").count())
        check(page.locator("#sheet-body .fiche-ex").count() == len(f["ex"]) and f["ex"][0]["py"].split(" ")[0] in body and f["ex"][0]["fr"].split(" ")[0] in body,
              "its examples with their pinyin and translation", body[:200])
        check(page.locator("#sheet-body .fiche-trap").count() == len(f["pieges"]) and page.locator("#sheet-body .fiche-trap s").first.inner_text() == f["pieges"][0]["ko"],
              "its mistakes, struck out, then right")
        check(page.locator("#sheet-body .fiche-p .zhi").count() > 0, "the Chinese of its text in the Chinese font")
        page.evaluate("() => { __said.length = 0; }")
        page.click("#sheet-body .fiche-ex [data-fsay]")
        check(page.evaluate("() => __said.map(s => s.text)") == [f["ex"][0]["zh"]], "an example heard", page.evaluate("() => __said"))
        no_overflow(page, "fiche")
        shot(page, "hsk-fiche")
        page.click('#sheet-body [data-fgo="ba"]')
        page.wait_for_selector("#hsk-run:not([hidden]) #hsk-page .hsk-pool")
        run = page.evaluate("() => ({ g: state.hskRun.g, ids: state.hskRun.pages.map(p => p.id), k: state.hskRun.k })")
        check(run["g"] == "ba" and run["k"] == "w1" and set(run["ids"]) <= mine and len(run["ids"]) == min(10, len(mine)),
              "S’entraîner: ten sentences of this fiche only", run)
        check(f["tag"] in page.inner_text("#hsk-where"), "the fiche on top of the practice", page.inner_text("#hsk-where"))
        page.click('#hsk-page [data-fiche="ba"]')        # the fiche again, from the exercise
        page.wait_for_selector("#sheet:not([hidden]) .fiche")
        check(page.locator('#sheet-body [data-fgo=""]').inner_text() == "Retour à l’exercice", "from the exercise: back to it")
        page.click('#sheet-body [data-fgo=""]')
        check(page.is_hidden("#sheet") and page.evaluate("() => state.hskRun.i") == 0, "the exercise where it was")
        c = page.evaluate(CUR)
        put_blocs(page, bloc_order(c["it"]["blocs"], c["it"]["zh"]))
        page.click('#hsk-page [data-hsk="check"]')
        page.wait_for_selector("#hsk-page .hsk-corr")
        check(page.inner_text("#hsk-page .hsk-verdict") == "Juste" and page.locator('#hsk-page .hsk-rule [data-fiche="ba"]').count() == 1,
              "corrected, with the rule to see again")
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-page .hsk-score")
        e = page.evaluate("() => state.hskLog[0]")
        check(e["k"] == "w1" and e.get("g") == "ba" and e["ok"] == [c["id"]] and not e["ko"], "the result kept with its fiche", e)
        check(page.locator('#hsk-page [data-hsk="again"]').inner_text() == "Recommencer" and page.locator('#hsk-page [data-fiche="ba"]').count() == 1,
              "at the end: Recommencer, La fiche")
        page.click('#hsk-page [data-hsk="again"]')
        page.wait_for_selector("#hsk-page .hsk-pool")
        again = page.evaluate("() => ({ g: state.hskRun.g, first: state.hskRun.pages.map(p => p.id) })")
        check(again["g"] == "ba" and c["id"] not in again["first"], "Recommencer: the same fiche, the sentence done last", again)
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-home .hsk-part")
        row = nb(page.inner_text('.hsk-part[data-fiche="ba"]'))
        check("1/1" in row and ("1 sur %d faites" % len(mine)) in row, "the fiche shows its last score", row)
        log = last_results(page)
        check(f["tag"] in log, "the last results name the fiche", log[:200])
        open_hsk(page, "hsk3")
        w1row = nb(page.inner_text('.hsk-part[data-part="w1"]'))
        own = page.evaluate("() => { const e = state.hskLog.find(e => e.k === 'w1' && !e.g); return e.ok.length + '/' + (e.ok.length + e.ko.length); }")
        check(own in w1row and "2 sur %d faites" % len(DATA["w1"]) in w1row, "writing 1: its own last score, every sentence done", w1row)
        open_hsk(page, "fiches")
        page.click('#hsk-home [data-part="w1"].btn')    # every rule mixed
        page.wait_for_selector("#hsk-page .hsk-pool")
        check(page.evaluate("() => state.hskRun.g === undefined && state.hskRun.k === 'w1'"), "Toutes les règles mélangées: writing 1")
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-home .hsk-part")

        print("practice: a character from its pinyin, on the keyboard")
        # one question per character of the HSK 1-3 words, in the sentence of one of them
        pool = page.evaluate("""() => {
            const P = hskPool('w2'), ids = new Set(P.map(x => x.id)), chars = new Set(w2Words().flatMap(w => [...w.h]));
            const er = P.find(x => x.ch === '儿'), sets = Array.from({ length: 40 }, () => hskPick('w2', 10));
            const w = w2Words().find(w => [...w.h].length === 2 && w2Make(w, 1)), old = hskItem({ k: 'w2', id: 'w2:' + w.id, c: 1 });
            return { n: P.length, ids: ids.size, chars: chars.size, missing: [...chars].filter(c => !ids.has('w2:' + c)).join(''),
                     er: er ? er.at.map(([w]) => w.h).sort() : [], glued: P.some(x => x.at.some(([w, c]) => /儿$/.test(w.h) && w.h !== '女儿' && c === [...w.h].length - 1)),
                     sets: sets.map(set => [set.length, new Set(set.map(p => p.id)).size, new Set(set.map(p => p.w)).size].join()).filter(x => x !== '10,10,10'),
                     right: sets.flat().every(p => { const it = hskItem(p); return it && it.w.id === p.w && 'w2:' + it.ch === p.id && it.ch === [...it.w.h][p.c]; }),
                     old: !!old && old.ch === [...w.h][1] }; }""")
        check(pool["n"] == pool["ids"] and pool["n"] >= pool["chars"] - 2, "writing 2: one question per character of the words", pool)
        check("儿子" in pool["er"] and not pool["glued"], "儿 asked where it is a syllable (儿子), never glued (一会儿)", pool["er"])
        check(not pool["sets"] and pool["right"], "ten characters, each in the sentence of another word (40 sets)", pool["sets"][:5])
        check(pool["old"], "a page from before (the word's id) still read")
        open_hsk(page, "hsk3")
        page.click('[data-hskw="clavier"]')
        check(page.evaluate("() => state.settings.hskWrite") == "clavier", "Au clavier chosen")
        page.click('.hsk-part[data-part="w2"]')
        page.wait_for_selector("#hsk-page .hsk-kb")
        c = page.evaluate(CUR)
        it = c["it"]
        hole = page.inner_text("#hsk-page .hsk-hole .py")
        check(it["ch"] in c["cands"] and len(set(c["cands"])) == len(c["cands"]) <= 6 and it["zh"][it["at"]] == it["ch"] and it["ch"] in it["w"]["h"],
              "the character of the word hidden, among others", c["cands"])
        # a character alone with its syllable in the sentences: others said the same from the dictionary (here a word made up)
        far = page.evaluate("""() => {
            const x = w2Chars().map(x => w2Make(...x.at[0])).find(m => w2Same(m.py, m.ch).length === 1);
            if (!x) return 'none';
            const keep = DECK; DECK = [...DECK, { id: 'x:龘', h: '龘', p: x.py }];
            const r = w2Same(x.py, x.ch); DECK = keep; w2Sounds = null; return r; }""")
        check(far == "none" or (len(far) == 2 and "龘" in far), "au clavier: homophones from the dictionary when the sentences have none", far)
        check(hole == it["py"] and page.inner_text("#hsk-page .hsk-hole .ch") == "", "its syllable above the empty hole", hole)
        right_single(page, c)
        page.wait_for_selector("#hsk-page .hsk-corr")
        check(page.inner_text("#hsk-page .hsk-verdict") == "Juste" and it["w"]["h"] in page.inner_text("#hsk-page .hsk-corr"), "right; the word in the correction")
        page.click('#hsk-page [data-hsk="next"]')
        page.click('#hsk-page [data-hsk="idk"]')
        page.wait_for_selector("#hsk-page .hsk-corr")
        check(page.inner_text("#hsk-page .hsk-verdict") == "Pas de réponse", "Je ne sais pas: no answer")
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-page .hsk-score")
        e = page.evaluate("() => state.hskLog[0]")
        check(e["ok"] == ["w2:" + it["ch"]] and len(e["ko"]) == 1 and e["ko"][0].startswith("w2:") and len(e["ko"][0]) == 4,
              "the result kept by character", e)
        page.click('#hsk-page [data-hsk="home"]')
        row = nb(page.inner_text('.hsk-part[data-part="w2"]'))
        check(("2 sur %d caractères" % pool["n"]) in row, "writing 2 counts its characters", row)
        nxt = page.evaluate("() => hskPick('w2', 10).map(p => p.id)")
        check(not set(nxt) & set(e["ok"] + e["ko"]), "the characters done come after those not done yet", nxt)

        print("practice: a character from its pinyin, by hand")
        page.click('[data-hskw="main"]')
        page.click('.hsk-part[data-part="w2"]')
        page.wait_for_selector("#hsk-pad")
        c = page.evaluate(CUR)
        ch = c["it"]["ch"]
        meds = medians(page, ch)
        cdp = ctx.new_cdp_session(page)
        draw(page, cdp, meds)
        page.wait_for_function("(n) => hsk.pad.strokes.length === n && document.querySelectorAll('#hsk-cands [data-a]').length > 0", arg=len(meds), timeout=20000)
        cands = page.evaluate("() => [...document.querySelectorAll('#hsk-cands [data-a]')].map(b => b.dataset.a)")
        check(ch in cands, "the character drawn is among those offered", (ch, cands))
        ink = page.evaluate("""() => { const c = document.querySelector('#hsk-pad'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
            let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i]) n++; return n; }""")
        check(ink > 100, "the strokes drawn on the pad", ink)
        no_overflow(page, "writing by hand")
        shot(page, "hsk-caractere-main")
        if ch in cands:
            page.click('#hsk-cands [data-a="%s"]' % ch)
            page.wait_for_selector("#hsk-page .hsk-corr")
            check(page.inner_text("#hsk-page .hsk-verdict") == "Juste", "the character chosen is right")
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-page .hsk-score")
        page.click('#hsk-page [data-hsk="home"]')

        open_hsk(page, "hand")
        none = nb(page.locator("#hsk-home .hsk-parts").first.inner_text())
        check(none.count("listes 3.0 absentes") == 3 and page.locator('.hsk-part[data-part="hand"]:disabled').count() == 3, "by hand without the lists 3.0: said so", none)

        print("mock exam")
        open_hsk(page, "exam3")
        page.evaluate("() => { __said.length = 0; }")
        # everything at once, but time to answer question 11 (a click can come after a wait of 16 ms)
        page.evaluate("() => Object.defineProperty(hsk, 'pace', { configurable: true, get: () => (state.hskRun && state.hskRun.i === 0 && hsk.heard.startsWith('À toi') ? 0.2 : 0.002), set() {} })")
        page.click('#hsk-home [data-hsk="exam"]')
        page.wait_for_selector("#hsk-page .hsk-n")
        run = page.evaluate("() => state.hskRun.pages.map(p => p.k).join(' ')")
        check(run.count("e2") == 10 and run.count("e3") == 10 and run.count("e4") == 10 and run.count("l1") == 2 and run.count("l2") == 2
              and run.count("l3") == 10 and run.count("w1") == 5 and run.count("w2") == 5, "70 questions in the order of the exam", run)
        check(nb(page.inner_text("#hsk-page .hsk-n")) == "Question 11", "numbered as in the HSK (from 11)", page.inner_text("#hsk-page .hsk-n"))
        c = page.evaluate(CUR)
        right_single(page, c)                         # question 11 right
        check(page.locator("#hsk-page .hsk-corr").count() == 0 and page.locator('#hsk-page [data-hsk="replay"]').count() == 0,
              "no correction, no replay in a mock exam")
        page.wait_for_function("() => state.hskRun.i >= 1", timeout=10000)
        texts = [s["text"] for s in page.evaluate("() => __said")]
        check(texts[:2] == [c["it"]["t"]["zh"]] * 2, "each recording twice, then the next question by itself", texts[:3])
        page.wait_for_function("() => state.hskRun.sec === 1", timeout=60000)
        check(page.evaluate("() => { const r = state.hskRun, p = r.pages[0]; return hskRight(p, 0, r.ans[p.id]); }"), "question 11: its answer kept")
        page.evaluate(NOPACE)
        page.evaluate("() => { hsk.pace = 1; state.hskRun.ends = Date.now() + 25 * 60e3; hskClock(); }")
        page.wait_for_selector("#hsk-clock:not([hidden])")
        check(page.inner_text("#hsk-clock").startswith("2"), "the reading's time left", page.inner_text("#hsk-clock"))
        check(nb(page.inner_text("#hsk-page .hsk-n")) == "Questions 41 à 45", "the reading from 41", page.inner_text("#hsk-page .hsk-n"))
        check(page.locator("#hsk-page .hsk-sheet button").count() == 14 and page.locator('#hsk-page [data-hsk="prev"]').is_disabled(),
              "the sheet of the reading's questions", page.locator("#hsk-page .hsk-sheet button").count())
        c = page.evaluate(CUR)
        for j in range(5):
            page.click('#hsk-page .hsk-letters [data-q="%d"][data-a="%d"]' % (j, j))
        check(page.locator("#hsk-page .hsk-sheet button.fait").count() == 1, "the page answered marked on the sheet")
        page.click('#hsk-page .hsk-sheet [data-go="%d"]' % (c["i"] + 4))   # a text of reading 3
        c = page.evaluate(CUR)
        check(c["k"] == "l3", "a question of the sheet opened", c["k"])
        right_single(page, c)
        no_overflow(page, "exam, reading")
        shot(page, "hsk-examen-lecture")
        # leaving the view pauses the exam, a reload keeps it
        page.click('.tab[data-view="words"]')
        paused = page.evaluate("() => [state.hskRun.pause, state.hskRun.left > 20 * 60e3, state.hskRun.ends]")
        check(paused[0] and paused[1] and paused[2] == 0, "another view: the exam waits, its time too", paused)
        page.reload()
        wait_ready(page)
        page.evaluate("() => { hsk.pace = 1; }")
        open_hsk(page, "exam3")
        check(page.locator('#hsk-home [data-hsk="resume"]').count() == 1 and "Examen blanc en pause" in nb(page.inner_text("#hsk-home")),
              "after a reload: Reprendre l’examen blanc")
        page.click('#hsk-home [data-hsk="resume"]')
        page.wait_for_selector("#hsk-page .hsk-n")
        c2 = page.evaluate(CUR)
        check(c2["id"] == c["id"] and page.evaluate("() => state.hskRun.ends > Date.now() + 20 * 60e3"), "the same question, the time going on", c2["id"])
        page.click('#hsk-page [data-hsk="secdone"]')
        page.wait_for_selector("#hsk-sec-confirm .confirm")
        check("sans réponse" in page.inner_text("#hsk-sec-confirm"), "unanswered questions: asked first")
        page.click('#hsk-page [data-hsk="secdone-yes"]')
        page.wait_for_function("() => state.hskRun.sec === 2")
        check(nb(page.inner_text("#hsk-page .hsk-n")) == "Question 71", "the writing from 71", page.inner_text("#hsk-page .hsk-n"))
        c = page.evaluate(CUR)
        put_blocs(page, bloc_order(c["it"]["blocs"], c["it"]["zh"]))
        page.evaluate("() => { state.hskRun.ends = Date.now() + 1500; }")
        page.wait_for_function("() => state.hskRun.done", timeout=10000)
        page.wait_for_selector("#hsk-page .hsk-score")
        e = page.evaluate("() => state.hskLog[0]")
        check(e["k"] == "exam" and len(e["pts"]) == 3 and len(e["ok"]) + len(e["ko"]) == 70, "the mock exam kept, its three notes", e.get("pts"))
        check(page.inner_text("#hsk-page .hsk-score b") == str(sum(e["pts"])) and "sur 300" in page.inner_text("#hsk-page .hsk-score"), "the score over 300")
        check(len(e["ok"]) >= 8, "the answers given count (11, 41-45, a text, 71)", len(e["ok"]))
        check(page.locator("#hsk-page table.dt tr").count() == 4 and page.locator("#hsk-page details.hsk-miss").count() > 10,
              "a line per section, the questions missed")
        no_overflow(page, "exam, end")
        shot(page, "hsk-examen-fin")
        # a fiche from the end of a mock exam (La règle): S’entraîner asks first, the corrections would go
        page.evaluate("() => hskFiche('ba')")
        page.wait_for_selector("#sheet:not([hidden]) .fiche")
        page.click('#sheet-body [data-fgo="ba"]')
        page.wait_for_selector("#fiche-confirm .confirm")
        check(page.evaluate("() => state.hskRun.kind === 'exam' && state.hskRun.done"), "S’entraîner after a mock exam: asked first")
        page.click('#fiche-confirm [data-fgo=""]')       # Revoir les corrections
        check(page.is_hidden("#sheet") and page.locator("#hsk-page details.hsk-miss").count() > 10, "Revoir les corrections: the end of the exam as it was")
        page.evaluate("() => hskFiche('ba')")
        page.wait_for_selector("#sheet:not([hidden]) .fiche")
        page.click('#sheet-body [data-fgo="ba"]')
        page.click('#fiche-confirm [data-fgo="ba"]')
        page.wait_for_selector("#hsk-page .hsk-pool")
        check(page.evaluate("() => state.hskRun.kind === 'part' && state.hskRun.g === 'ba'"), "then the fiche’s sentences")
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-home:not([hidden]) [data-menu]")
        log = last_results(page)
        check("Examen blanc" in log and "/300" in log, "the last results")
        # a mock exam paused, S’entraîner on a fiche: asked first, then the fiche’s sentences (data-g)
        page.click('#hsk-home [data-hsk="exam"]')
        page.wait_for_selector("#hsk-page .hsk-n")
        page.click('.tab[data-view="words"]')
        open_hsk(page, "fiches")
        page.click('.hsk-part[data-fiche="ba"]')
        page.wait_for_selector("#sheet:not([hidden]) .fiche")
        page.click('#sheet-body [data-fgo="ba"]')
        page.wait_for_selector('#hsk-confirm [data-hsk="begin-yes"]')
        check(page.evaluate("() => state.hskRun.kind === 'exam' && state.hskRun.pause"), "a mock exam paused: asked first")
        page.click('#hsk-confirm [data-hsk="begin-yes"]')
        page.wait_for_selector("#hsk-page .hsk-pool")
        check(page.evaluate("() => state.hskRun.kind === 'part' && state.hskRun.k === 'w1' && state.hskRun.g === 'ba'"), "Commencer: the fiche’s sentences",
              page.evaluate("() => [state.hskRun.kind, state.hskRun.k, state.hskRun.g]"))
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-home .hsk-part")
        # the end of a fiche gone since (exos/hsk3.json changed): « Encore 10 questions », the whole part
        gone = page.evaluate("""() => { hskStart('part', 'w1', 'ba'); const run = state.hskRun; run.g = 'disparue'; run.ans[run.pages[0].id] = []; run.chk = [0]; hskFinish();
            const b = document.querySelector('#hsk-page [data-hsk="again"]'), label = b.textContent; b.click();
            const out = [label, state.hskRun.g === undefined, state.hskRun.k]; state.hskLog = state.hskLog.filter(e => e.g !== 'disparue'); save(); return out; }""")
        check(gone == ["Encore 10 questions", True, "w1"], "a fiche gone: Encore 10 questions, the whole part", gone)
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-home .hsk-part")

        print("storage and sync")
        merged = page.evaluate("""() => {
            const a = { start: 11, at: 12, k: 'e2', ok: ['e2-001'], ko: [] }, b = { start: 13, at: 14, k: 'exam', ok: [], ko: ['e2-002'], pts: [10, 20, 30] };
            const base = docOf(state), l = { ...clone(base), hskLog: { ...base.hskLog, 11: a } }, r = { ...clone(base), hskLog: { ...base.hskLog, 13: b } };
            const m = mergeDocs(base, l, r), old = clone(r); delete old.hskLog;
            const kept = mergeDocs(base, l, old);       // a device of a version from before: the results stay
            return [Object.keys(m.hskLog).includes('11') && Object.keys(m.hskLog).includes('13'), stateFromDoc(m, state).hskLog.some(e => e.start === 13),
                    !!kept.hskLog[11], 'hskRun' in docOf(state)]; }""")
        check(merged == [True, True, True, False], "results merged from both devices; the exercise in progress stays here", merged)
        clean = page.evaluate("""() => { const s = normalizeState({ v: 2, sched: 1, settings: { delays: [1, 3], hskWrite: 'x' },
            hskLog: [{ start: 5, k: 'zz', ok: ['a'] }, { start: 6, k: 'e2', ok: ['e2-001'], ko: [] }, { start: 7, k: 'exam', ok: [], ko: ['x'], pts: [500, 'a'] }],
            hskRun: { kind: 'part', pages: [{ k: 'nope', id: 'x' }] } });
            return [s.hskLog.length, s.hskLog.find(e => e.k === 'exam').pts, s.hskRun, s.settings.hskWrite]; }""")
        check(clean == [2, [100, 0, 0], None, "main"], "normalizeState cleans the results and the exercise", clean)
        kept = page.evaluate("""() => { const s = normalizeState({ v: 2, sched: 1, settings: { delays: [1, 3] },
            hskLog: [{ start: 5, k: 'w1', g: 'ba', ok: ['w1-002'], ko: [] }, { start: 6, k: 'e2', g: 'ba', ok: ['e2-001'], ko: [] }],
            hskRun: { kind: 'part', k: 'w1', g: 'ba', pages: [{ k: 'w1', id: 'w1-002', perm: [1, 0, 2, 3] }] } });
            return [s.hskLog.find(e => e.k === 'w1').g, 'g' in s.hskLog.find(e => e.k === 'e2'), s.hskRun.g]; }""")
        check(kept == ["ba", False, "ba"], "the fiche kept in the results and the exercise (writing 1 only)", kept)
        # a version from before the fiches drops g (its cleanHskLog): it comes back from another copy of the same result
        back = page.evaluate("""() => {
            const e = { start: 21, at: 22, k: 'w1', g: 'ba', ok: ['w1-002'], ko: [] }, mixed = { start: 23, at: 24, k: 'w1', ok: [], ko: ['w1-003'] };
            const strip = m => Object.fromEntries(Object.entries(m).map(([k, { g, ...x }]) => [k, x]));
            state.hskLog = cleanHskLog([e, mixed, ...state.hskLog]); save();
            const base = docOf(state), old = { ...clone(base), hskLog: strip(base.hskLog) };
            const m = mergeDocs(base, clone(base), old), m2 = mergeDocs(old, old, clone(base));
            const s = stateFromDoc(old, state).hskLog;
            const raw = JSON.parse(localStorage.getItem(KEY)); raw.hskLog = raw.hskLog.map(({ g, ...x }) => x); reloadState(JSON.stringify(raw));
            const out = [m.hskLog[21].g, m2.hskLog[21].g, s.find(x => x.start === 21).g, state.hskLog.find(x => x.start === 21).g,
                         'g' in m.hskLog[23] || 'g' in state.hskLog.find(x => x.start === 23)];
            state.hskLog = state.hskLog.filter(x => x.start !== 21 && x.start !== 23); save(); return out; }""")
        check(back == ["ba", "ba", "ba", "ba", False], "the fiche of a result dropped by an older version comes back (merge, document, other window)", back)

        hand = page.evaluate("""() => {
            const e = { start: 31, at: 32, k: 'hand', g: 'h3', ok: ['hand:把'], ko: [] };
            const s = normalizeState({ v: 2, sched: 1, settings: { delays: [1, 3] }, hskLog: [e],
                hskRun: { kind: 'part', k: 'hand', g: 'h3', pages: [{ k: 'hand', id: 'hand:把', w: 'x', c: 0 }], ans: { 'hand:把': '×' }, chk: [0],
                          ink: { 'hand:把': { s: [[1, 2, 'a', 3], [4]], ok: 0, n: 2, want: 7, read: 5, miss: [1, 'x'], extra: null }, bad: 3 } } });
            // a version from before the characters by hand drops their results: they come back; « Tout effacer » takes them off
            state.hskLog = cleanHskLog([e, ...state.hskLog]); save();
            const strip = m => Object.fromEntries(Object.entries(m).filter(([, x]) => x.k !== 'hand'));
            const base = docOf(state), old = { ...clone(base), hskLog: strip(base.hskLog) }, none = { ...clone(base), hskLog: {}, cards: {} };
            base.cards = old.cards = { a: { b: 1 }, b: { b: 1 } };
            const m = mergeDocs(base, clone(base), old), m2 = mergeDocs(base, old, clone(base)), m3 = mergeDocs(base, clone(base), none);
            const raw = JSON.parse(localStorage.getItem(KEY)); raw.hskLog = raw.hskLog.filter(x => x.k !== 'hand'); reloadState(JSON.stringify(raw));
            const out = [s.hskLog[0].g, s.hskRun.g, s.hskRun.ink['hand:把'], Object.keys(s.hskRun.ink), !!m.hskLog[31], !!m2.hskLog[31], !!m3.hskLog[31], state.hskLog.some(x => x.start === 31)];
            state.hskLog = state.hskLog.filter(x => x.start !== 31); save(); return out; }""")
        check(hand[:2] == ["h3", "h3"] and hand[2] == {"s": [[1, 2, 3]], "ok": False, "n": 2, "want": 7, "read": "", "miss": [1], "extra": []} and hand[3] == ["hand:把"],
              "by hand: the level and the drawing kept, cleaned", hand)
        check(hand[4:] == [True, True, False, True], "the results by hand dropped by an older version come back; « Tout effacer » takes them off", hand)

        print("dark theme, computer")
        page.evaluate("() => { state.settings.theme = 'dark'; applyLook(state.settings); }")
        start_part(page, "l3")
        shot(page, "hsk-texte-sombre")
        page.click("#hsk-stop")
        page.wait_for_selector("#hsk-home .hsk-part")
        open_hsk(page, "fiches")
        page.click('.hsk-part[data-fiche="bi"]')
        page.wait_for_selector("#sheet:not([hidden]) .fiche")
        shot(page, "hsk-fiche-sombre")
        page.keyboard.press("Escape")
        page.evaluate("() => { state.settings.theme = 'auto'; applyLook(state.settings); }")
        ctx.close()

        ctx, page = new_page(browser, errors, size=(1366, 768), mobile=False)
        ctx.add_init_script(VOICE)
        page.goto(url)
        wait_ready(page)
        menu(page)
        cols = page.evaluate("() => getComputedStyle(document.querySelector('#hsk-home')).columnWidth")
        check(cols == "460px", "the sommaire in columns on a computer", cols)
        shot(page, "hsk-ordinateur")
        open_hsk(page, "hsk3")
        w = page.evaluate("() => [getComputedStyle(document.querySelector('#hsk-home')).columnWidth, document.querySelector('#hsk-home').getBoundingClientRect().width]")
        check(w[0] == "auto" and w[1] <= 760, "an item: one column, 760 px wide at most", w)
        page.click('.hsk-part[data-part="e4"]')
        page.wait_for_selector("#hsk-page .hsk-opt")
        page.keyboard.press("b")
        page.wait_for_selector("#hsk-page .hsk-corr")
        check(page.evaluate("() => state.hskRun.ans[state.hskRun.pages[0].id]") == page.evaluate("() => state.hskRun.pages[0].perm[1]"), "B on the keyboard answers B")
        page.keyboard.press("Enter")
        page.wait_for_function("() => state.hskRun.i === 1")
        check(True, "Entrée: the next question")
        w = page.evaluate("() => document.querySelector('#hsk-run').getBoundingClientRect().width")
        check(w <= 760, "the question no wider than 760 px", w)
        shot(page, "hsk-ordinateur-dialogue")

        print("offline")
        page.evaluate("() => navigator.serviceWorker.ready")
        page.wait_for_timeout(1500)
        ctx.set_offline(True)
        page.reload()
        wait_ready(page)
        open_hsk(page)
        page.wait_for_selector("#hsk-page .hsk-n, #hsk-home .hsk-part", timeout=10000)
        check(page.evaluate("() => !!HSK && HSK_BY.size > 100"), "the questions there offline")
        ctx.close()
        browser.close()
    httpd.shutdown()
    finish(errors)


if __name__ == "__main__":
    main()
