# -*- coding: utf-8 -*-
"""Onglet HSK : les caractères à écrire à la main et l'oral (HSK 4, 3.0 ; micro simulé), les parties du HSK 3 (2.0) sans les images, en exercice
(corrigé à chaque question) et en examen blanc.

    py tests\\test_hsk.py

La voix est remplacée par une voix factice qui note ce qu'elle dit (deux voix : Tingting, une femme, et Li-Mu, un homme) ;
les attentes de l'examen blanc sont raccourcies (hsk.pace).
"""
import json
import math
import os
import shutil
import struct
import sys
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


def open_hsk(page):
    page.click('.tab[data-view="hsk"]')
    page.wait_for_selector("#hsk-home .hsk-part, #hsk-run:not([hidden])")


def start_part(page, k):
    open_hsk(page)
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
    open_hsk(page)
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
    check("Caractères à la main · HSK 4" in nb(page.inner_text("#hsk-home .hsk-log")), "the last results name the level")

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
    open_hsk(page)
    home = nb(page.inner_text("#hsk-home"))
    check("0 sur 20 réussis" in home and page.locator('.hsk-part[data-part="dia"]').count() == len(data["dia"]) and home.count("jamais faite") == len(data["dia"]),
          "the home: the three parts of the test, the conversations")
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
    check("%d/%d" % (turns - 1, turns) in page.inner_text('.hsk-part[data-g="dia-hotel"]') and "À l’hôtel" in page.inner_text("#hsk-home .hsk-log"), "the home: its last result")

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
    check("Oral blanc" in page.inner_text("#hsk-home .hsk-log"), "the last results name it")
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
    open_hsk(page)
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


def main():
    site = fresh_copy("site-hsk")
    httpd, url = serve(site)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        by_hand(browser, errors)
        speaking(p, errors)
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
        open_hsk(page)
        parts = page.evaluate("() => HSK_KEYS.filter(k => document.querySelector('.hsk-part[data-part=' + k + ']')).length")
        check(parts == 8, "eight parts (the listening without its pictures)", parts)
        check(page.locator(".hsk-part[data-fiche]").count() == len(fiches), "a row per fiche of word order", page.locator(".hsk-part[data-fiche]").count())
        rows = nb(page.evaluate("() => document.querySelector('.hsk-part[data-part=e2]').closest('ul').innerText"))
        check("0 sur 30 faites" in rows and "Caractère d’après son pinyin" in rows, "each part with its questions done", rows[:200])
        check("Examen le" in nb(page.inner_text("#hsk-home")), "the exam's date and the days left", page.inner_text("#hsk-home")[:300])
        no_overflow(page, "home")
        shot(page, "hsk-accueil")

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
        check(f["tag"] in page.inner_text("#hsk-home .hsk-log"), "the last results name the fiche", page.inner_text("#hsk-home .hsk-log")[:200])
        w1row = nb(page.inner_text('.hsk-part[data-part="w1"]'))
        own = page.evaluate("() => { const e = state.hskLog.find(e => e.k === 'w1' && !e.g); return e.ok.length + '/' + (e.ok.length + e.ko.length); }")
        check(own in w1row and "2 sur %d faites" % len(DATA["w1"]) in w1row, "writing 1: its own last score, every sentence done", w1row)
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

        none = nb(page.locator("#hsk-home .hsk-parts").first.inner_text())
        check(none.count("listes 3.0 absentes") == 3 and page.locator('.hsk-part[data-part="hand"]:disabled').count() == 3, "by hand without the lists 3.0: said so", none)

        print("mock exam")
        page.evaluate("() => { hsk.pace = 0.002; __said.length = 0; }")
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
        open_hsk(page)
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
        page.wait_for_selector("#hsk-home .hsk-log")
        check("Examen blanc" in page.inner_text("#hsk-home .hsk-log") and "/300" in page.inner_text("#hsk-home .hsk-log"), "the last results")
        # a mock exam paused, S’entraîner on a fiche: asked first, then the fiche’s sentences (data-g)
        page.click('#hsk-home [data-hsk="exam"]')
        page.wait_for_selector("#hsk-page .hsk-n")
        page.click('.tab[data-view="words"]')
        open_hsk(page)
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
        open_hsk(page)
        cols = page.evaluate("() => getComputedStyle(document.querySelector('#hsk-home')).columnWidth")
        check(cols == "460px", "the home in columns on a computer", cols)
        shot(page, "hsk-ordinateur")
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
