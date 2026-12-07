# -*- coding: utf-8 -*-
"""Mots › dessiner un caractère (et le chercher par sa clé) : reconnaissance sans ordre des traits (formes tirées de traits/), mesurée sur des
dessins faits des traits des caractères eux-mêmes, déformés, dans le désordre, à l'envers et parfois liés, puis d'une main
d'élève (proportions fausses, crochets oubliés, traits courbés) ; vérification d'un dessin contre le caractère demandé (les 400
à écrire à la main : justes, voisins, traits oubliés) ; dessin au
doigt (téléphone) et à la souris (ordinateur) ; la proposition touchée s'ajoute à la recherche ; annuler un trait,
effacer ; plus de choix (du plus probable au moins probable) ; hors ligne sans les formes ; recherche par clé (部首,
rangées par traits, caractères du dictionnaire seulement) ; mise en page.
Lancer depuis la racine du dépôt :  py tests\\test_dessin.py
"""
import json

from playwright.sync_api import sync_playwright

from commun import check, serve, fresh_copy, new_page, wait_ready, shot, finish, nb

# key panel helpers: a character's line [pinyin, sense or words, strokes] (the hidden ", " before each taken off), the key of
# a character shown, elements each below the one before
KEYS = """const kline = b => ['.p', '.f', '.ks'].map(s => b.querySelector(s).textContent.replace(/^, /, ''));
    const show = ch => keysRender(CLES.findIndex(k => Object.values(k[3]).some(cs => cs.includes(ch))));
    const below = els => els.every((e, i) => !i || e.getBoundingClientRect().top >= els[i - 1].getBoundingClientRect().bottom - 1);"""

# The medians of every 7th character, drawn as a hand would (the same distortions as when the recognizer was tuned):
# each stroke moved and resized a little, the whole stretched, sheared and turned, the points wobbling; then the strokes
# shuffled, a third of them reversed, some joined to the one before. level 0: only the order, directions and joins.
QUALITY = """async (level) => {
  const S = await loadShapes(), meds = [];
  for (let n = 0; n < TPACKS; n++) { const d = await traitPack(n); for (const [ch, v] of Object.entries(d)) meds.push([ch, v[1].map(s => s.map(([x, y]) => [x, -y]))]); }
  let seed = 11;
  const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; }, rr = (a, b) => a + (b - a) * rnd();
  const draw = strokes => {
    const sx = rr(1 - .18 * level, 1 + .18 * level), sy = rr(1 - .18 * level, 1 + .18 * level), sh = rr(-.15, .15) * level, rot = rr(-.1, .1) * level;
    const cs = Math.cos(rot), sn = Math.sin(rot);
    let out = strokes.map(s => {
      const ox = rr(-35, 35) * level, oy = rr(-35, 35) * level, k = rr(1 - .15 * level, 1 + .15 * level);
      const mx = s.reduce((a, p) => a + p[0], 0) / s.length, my = s.reduce((a, p) => a + p[1], 0) / s.length, pts = [];
      for (let i = 1; i < s.length; i++) for (let t = 0; t < 1; t += .25) pts.push([s[i - 1][0] + (s[i][0] - s[i - 1][0]) * t, s[i - 1][1] + (s[i][1] - s[i - 1][1]) * t]);
      pts.push(s[s.length - 1]);
      return pts.map(([x, y]) => { x = mx + (x - mx) * k + ox + rr(-8, 8) * level; y = my + (y - my) * k + oy + rr(-8, 8) * level;
        x *= sx; y *= sy; x += sh * y; return [x * cs - y * sn, x * sn + y * cs]; });
    }).map(s => (rnd() < .35 ? s.slice().reverse() : s));
    for (let i = out.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [out[i], out[j]] = [out[j], out[i]]; }
    const joined = [];
    for (const s of out) { if (joined.length && rnd() < .12) joined[joined.length - 1] = joined[joined.length - 1].concat(s); else joined.push(s); }
    return joined;
  };
  let n = 0, top1 = 0, top10 = 0;
  const t = performance.now();
  for (let i = 0; i < meds.length; i += 7) {
    const got = guessChars(S, draw(meds[i][1]));
    n++; if (got[0] === meds[i][0]) top1++; if (got.includes(meds[i][0])) top10++;
  }
  return { n, chars: S.packs.reduce((a, P) => a + P.chars.length, 0), top1: top1 / n, top10: top10 / n, ms: (performance.now() - t) / n };
}"""
# A learner's finger (another hand than QUALITY's): the box warped by a 4 x 4 net (parts too wide, too high, shifted), the
# whole stretched, slanted and turned; hooks left out, corners rounded; each stroke's ends misplaced, its middle bowed; a
# few strokes swapped, reversed or joined to the next. lv: 1 ordinary, 1.5 careless.
LEARNER = """
window.__learner = seed0 => {
  let a = seed0;
  const R = () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const N = () => { let s = 0; for (let i = 0; i < 6; i++) s += R(); return (s - 3) * 1.414; };
  const resample = (p, step) => {
    const out = [p[0]]; let rest = step;
    for (let i = 1; i < p.length; i++) {
      let [x, y] = p[i - 1]; const [bx, by] = p[i]; let l = Math.hypot(bx - x, by - y);
      while (l >= rest) { const t = rest / l; x += (bx - x) * t; y += (by - y) * t; out.push([x, y]); l -= rest; rest = step; }
      rest -= l;
    }
    const z = p[p.length - 1], y = out[out.length - 1];
    if (Math.hypot(z[0] - y[0], z[1] - y[1]) > step * .3 || out.length < 2) out.push(z);
    return out;
  };
  return (strokes, lv) => {
    const K = 4, dx = [], dy = [];
    for (let i = 0; i < K * K; i++) { dx.push(N() * 42 * lv); dy.push(N() * 42 * lv); }
    const warp = ([x, y]) => {
      const u = Math.min(.9999, Math.max(0, x / 1024)) * (K - 1), v = Math.min(.9999, Math.max(0, (y + 62) / 1024)) * (K - 1);
      const i = Math.floor(u), j = Math.floor(v); let f = u - i, g = v - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g);
      const at = A => A[j * K + i] * (1 - f) * (1 - g) + A[j * K + i + 1] * f * (1 - g) + A[(j + 1) * K + i] * (1 - f) * g + A[(j + 1) * K + i + 1] * f * g;
      return [x + at(dx), y + at(dy)];
    };
    const sx = Math.exp(N() * .12 * lv), sy = Math.exp(N() * .12 * lv), sh = N() * .09 * lv, rot = N() * .05 * lv, cs = Math.cos(rot), sn = Math.sin(rot);
    let out = strokes.map(s0 => {
      let s = resample(s0, 24), cut = -1;
      const len = s0.reduce((q, p, i) => (i ? q + Math.hypot(p[0] - s0[i - 1][0], p[1] - s0[i - 1][1]) : 0), 0);
      for (let i = s.length - 2; i >= Math.max(1, s.length - 9) && cut < 0; i--) {
        const p = s[Math.max(0, i - 2)], q = s[i], r = s[Math.min(s.length - 1, i + 2)];
        let d = Math.abs(Math.atan2(q[1] - p[1], q[0] - p[0]) - Math.atan2(r[1] - q[1], r[0] - q[0])); if (d > Math.PI) d = 2 * Math.PI - d;
        if (d > 1.1) cut = i;
      }
      if (cut > 2 && (s.length - cut) * 24 < Math.min(220, len * .45) && R() < .4) s = s.slice(0, cut + 1);
      const sm = R() < .5 ? 1 + Math.floor(R() * 2 * lv) : 0;
      for (let k = 0; k < sm; k++) s = s.map((p, i) => (i && i < s.length - 1 ? [(s[i - 1][0] + 2 * p[0] + s[i + 1][0]) / 4, (s[i - 1][1] + 2 * p[1] + s[i + 1][1]) / 4] : p));
      s = s.map(warp);
      const e0 = [N() * 20 * lv, N() * 20 * lv], e1 = [N() * 20 * lv, N() * 20 * lv], bow = N() * .035 * lv * len, n = s.length - 1, z = s[n], b = s[0];
      const L = Math.hypot(z[0] - b[0], z[1] - b[1]) || 1, nx = -(z[1] - b[1]) / L, ny = (z[0] - b[0]) / L;
      return s.map((p, i) => { const t = i / n, o = 4 * t * (1 - t) * bow; return [p[0] + e0[0] * (1 - t) + e1[0] * t + nx * o, p[1] + e0[1] * (1 - t) + e1[1] * t + ny * o]; })
        .map(([x, y]) => { x *= sx; y *= sy; x += sh * y; return [(x * cs - y * sn) / 1024, (x * sn + y * cs) / 1024]; });
    });
    for (let i = 1; i < out.length; i++) if (R() < .08 * lv) [out[i - 1], out[i]] = [out[i], out[i - 1]];
    out = out.map(s => (R() < .04 * lv ? s.slice().reverse() : s));
    const join = [];
    for (const s of out) { if (join.length && R() < .12 * lv) join[join.length - 1] = join[join.length - 1].concat(s); else join.push(s); }
    return join;
  };
};"""
HANDS_READ = """async (lv) => {
  const S = await loadShapes(), draw = __learner(5), all = S.packs.flatMap(P => P.chars.map((ch, c) => [ch, medsOf(P, c)]));
  let n = 0, top1 = 0, top10 = 0;
  for (let i = 0; i < all.length; i += 9) { const got = guessChars(S, draw(all[i][1], lv)); n++; if (got[0] === all[i][0]) top1++; if (got.includes(all[i][0])) top10++; }
  return { n, top1: top1 / n, top10: top10 / n };
}"""
# every character to write by hand: drawn right, as one of its three closest look-alikes, with one or two strokes left out;
# pairs: characters a detail apart, each drawn and taken for the other
JUDGED = """async () => {
  const S = await loadShapes(), draw = __learner(23), all = [...HANDS.values()].flatMap(H => [...H.chars]), meds = ch => medsOf(...S.by.get(ch));
  const f = ch => { const [P, c] = S.by.get(ch); return P.feats.subarray(c * SHAPE_N, (c + 1) * SHAPE_N); }, dot = (a, b) => { let s = 0; for (let i = 0; i < SHAPE_N; i++) s += a[i] * b[i]; return s; };
  const every = [...S.by.keys()], r = { n: all.length, right: 0, near: 0, nears: 0, one: 0, ones: 0, less: 0, lesses: 0, bad: [] };
  let t = 0;
  for (const ch of all) {
    const t0 = performance.now(), J = judgeInk(S, draw(meds(ch), 1), ch); t += performance.now() - t0;
    if (J.ok) r.right++; else r.bad.push(ch + J.read);
    const F = f(ch);
    for (const [, x] of every.filter(x => x !== ch).map(x => [dot(F, f(x)), x]).sort((a, b) => b[0] - a[0]).slice(0, 3)) { r.nears++; if (judgeInk(S, draw(meds(x), .7), ch).ok) r.near++; }
    const M = meds(ch);
    if (M.length > 2) { const k = (r.ones * 7) % M.length; r.ones++; if (judgeInk(S, draw(M.filter((s, i) => i !== k), .7), ch).ok) r.one++; }
    if (M.length > 4) { const k = r.lesses % (M.length - 1); r.lesses++; if (judgeInk(S, draw(M.filter((s, i) => i !== k && i !== k + 1), .7), ch).ok) r.less++; }
  }
  const P = [...'干千大太土士天夫未末问间木术日目住往体休'];
  let p = 0, ps = 0, q = 0;
  for (let i = 0; i < P.length; i += 2) for (const [a, b] of [[P[i], P[i + 1]], [P[i + 1], P[i]]]) for (let k = 0; k < 12; k++) {
    ps++; if (judgeInk(S, draw(meds(a), .8), a).ok) q++; if (judgeInk(S, draw(meds(b), .8), a).ok) p++; }
  return { ...r, pairs: p / ps, pairsOk: q / ps, right: r.right / r.n, near: r.near / r.nears, one: r.one / r.ones, less: r.less / r.lesses, ms: t / r.n };
}"""
CANDS = "() => [...document.querySelectorAll('#pad-cands [data-ch]')].map(b => b.dataset.ch)"
# the guess of the last stroke on screen (not that of a stroke before)
SETTLED = "() => pad.shown === pad.seq && document.querySelectorAll('#pad-cands [data-ch]').length === 10"
LINE = "() => [[[100, 500], [900, 500]]]"
MEDIANS = "async (ch) => (await strokesOf(ch))[1]"


def pad_points(page, medians, order=None, reverse=()):
    """The medians of a character as points on the pad (in the page), strokes in the given order, some reversed."""
    box = page.locator("#pad").bounding_box()
    order = order or list(range(len(medians)))
    out = []
    for i in order:
        pts = [(box["x"] + (x / 1024) * box["width"], box["y"] + ((900 - y) / 1024) * box["height"]) for x, y in medians[i]]
        out.append(pts[::-1] if i in reverse else pts)
    return out


def draw_mouse(page, strokes):
    for pts in strokes:
        page.mouse.move(*pts[0])
        page.mouse.down()
        for x, y in pts[1:]:
            page.mouse.move(x, y, steps=3)
        page.mouse.up()


def draw_finger(cdp, strokes):
    for pts in strokes:
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": pts[0][0], "y": pts[0][1]}]})
        for x, y in pts[1:]:
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def main():
    site = fresh_copy("site-dessin")
    httpd, url = serve(site)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ------------------------------------------------------------ the phone, with a finger
        print("== téléphone")
        ctx, page = new_page(browser, errors, offline_ok=True)   # it goes offline at the end
        cdp = ctx.new_cdp_session(page)
        page.goto(url)
        wait_ready(page)
        page.click('.tab[data-view="words"]')
        check(page.is_hidden("#drawpad") and page.get_attribute("#draw-open", "aria-expanded") == "false", "Mots: the pad closed at first")
        page.click("#draw-open")
        page.wait_for_selector("#drawpad:not([hidden])")
        hint = nb(page.inner_text("#pad-hint"))
        check("ordre de traits" in hint, "the pad open: a hint, no candidates yet", hint)

        q0 = page.evaluate(QUALITY, 0)
        q1 = page.evaluate(QUALITY, 1)
        check(q0["chars"] > 3000 and q0["top1"] >= 0.97, "strokes in any order and direction, some joined: the character first", q0)
        check(q1["top10"] >= 0.99 and q1["top1"] >= 0.96, "a sloppy drawing as well: the character first nearly always", q1)
        check(q1["ms"] < 40, "a few milliseconds per drawing", q1["ms"])
        page.evaluate(LEARNER)
        h1, h2 = page.evaluate(HANDS_READ, 1), page.evaluate(HANDS_READ, 1.5)
        check(h1["top1"] >= 0.96 and h1["top10"] >= 0.99, "a learner's hand (wrong proportions, hooks left out): the character first", h1)
        check(h2["top1"] >= 0.72 and h2["top10"] >= 0.88, "a careless one: among the ten proposed", h2)
        j = page.evaluate(JUDGED)
        print("       ", json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in {**j, "lu": h1["top1"], "lu vite": h2["top1"], "lu 10": h2["top10"], "ms lecture": q1["ms"]}.items()}, ensure_ascii=False))
        check(j["n"] == 400 and j["right"] >= 0.95, "the 400 characters by hand: a drawing of the character is accepted", j)
        check(j["pairs"] <= 0.08 and j["pairsOk"] >= 0.94, "干 and 千, 未 and 末, 大 and 太…: told apart", j)
        check(j["near"] <= 0.03 and j["one"] <= 0.2 and j["less"] <= 0.06, "its look-alikes are refused, and a stroke or two left out", j)

        page.fill("#q", "hao")
        med = page.evaluate(MEDIANS, "好")
        n = len(med)
        draw_finger(cdp, pad_points(page, med, order=list(range(n))[::-1], reverse={0, 2, 4}))
        page.wait_for_function(SETTLED)
        cands = page.evaluate(CANDS)
        check(cands[:3].count("好") == 1, "好 drawn with a finger, strokes backwards and in reverse order: proposed at once", cands)
        check(page.evaluate("() => pad.strokes.length") == n and page.evaluate("() => { const m = document.querySelector('#main'); return m.scrollWidth - m.clientWidth; }") <= 0,
              "each stroke kept; the pad within the phone's width")
        shot(page, "dessin-01-telephone")
        more = []
        for _ in range(4):
            page.click("#pad-more")
            more.append(len(page.evaluate(CANDS)))
        ranked = page.evaluate("async () => guessChars(await loadShapes(), pad.strokes, 50)")
        shown = page.evaluate(CANDS)
        check(more == [20, 30, 40, 50] and shown == ranked and page.is_hidden("#pad-more") and shown[:10] == cands,
              "Plus de choix: 10 more each time, up to 50, the most likely first", [more, shown[:12]])
        shot(page, "dessin-03-plus-de-choix")
        page.click('#pad-cands [data-ch="好"]')
        page.wait_for_function("() => document.querySelector('#q').value === '好'")
        rows = page.evaluate("""() => [...document.querySelectorAll('#wlist .wrow')].map(r => BYID.get(r.dataset.id))
            .map(w => [w.h, (w.h + (w.e || '')).includes('好')])""")   # the search also looks in the example sentences
        check(rows and any("好" in r[0] for r in rows) and all(r[1] for r in rows) and page.evaluate("() => pad.strokes.length") == 0
              and page.evaluate(CANDS) == [], "a candidate touched: the search « hao » becomes 好, its words listed, the pad clean for the next one", rows[:5])
        med = page.evaluate(MEDIANS, "人")
        draw_finger(cdp, pad_points(page, med))
        page.wait_for_function(SETTLED)
        check("人" in page.evaluate(CANDS)[:5], "a second character", page.evaluate(CANDS))
        page.click('#pad-cands [data-ch="人"]')
        check(page.input_value("#q") == "好人", "the second character after the first", page.input_value("#q"))
        # undo and clear
        med = page.evaluate(MEDIANS, "学")
        draw_finger(cdp, pad_points(page, med)[:3])
        page.click("#pad-undo")
        undo = page.evaluate("() => pad.strokes.length")
        page.click("#pad-clear")
        clear = page.evaluate("() => [pad.strokes.length, document.querySelectorAll('#pad-cands [data-ch]').length]")
        check(undo == 2 and clear == [0, 0], "Annuler le trait takes the last one off; Effacer, all", [undo, clear])
        # a second finger resting on the pad (the thumb holding the phone) is left out
        box = page.locator("#pad").bounding_box()
        x0, y0, tx, ty = box["x"] + 40, box["y"] + 60, box["x"] + box["width"] - 15, box["y"] + box["height"] - 15
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0, "id": 1}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0, "id": 1}, {"x": tx, "y": ty, "id": 2}]})
        for k in range(1, 9):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + 18 * k, "y": y0, "id": 1}, {"x": tx, "y": ty, "id": 2}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": tx, "y": ty, "id": 2}]})   # the first finger lifts
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        two = page.evaluate("() => pad.strokes.map(s => [s.length, Math.max(...s.map(p => p[1])) - Math.min(...s.map(p => p[1]))])")
        check(len(two) == 1 and two[0][0] >= 8 and two[0][1] < 0.02, "a second finger on the pad: left out, the first one's stroke straight", two)
        cancel = page.evaluate("""() => { const c = document.querySelector('#pad'), r = c.getBoundingClientRect(), before = pad.strokes.length;
            const o = { pointerId: 77, bubbles: true, isPrimary: true, clientX: r.left + 30, clientY: r.top + 30 };
            c.dispatchEvent(new PointerEvent('pointerdown', o)); c.dispatchEvent(new PointerEvent('pointermove', { ...o, clientX: r.left + 90 }));
            c.dispatchEvent(new PointerEvent('pointercancel', o)); return [before, pad.strokes.length, pad.id]; }""")
        check(cancel[1] == cancel[0] and cancel[2] is None, "a touch taken by the system (pointercancel): no stroke left", cancel)
        page.evaluate("() => { state.settings.theme = 'dark'; applyLook(state.settings); }")
        ink = page.evaluate("""() => { const c = document.querySelector('#pad'), g = c.getContext('2d'), st = pad.strokes[pad.strokes.length - 1];
            const p = st[Math.floor(st.length / 2)], d = g.getImageData(Math.round(p[0] * c.width), Math.round(p[1] * c.height), 1, 1).data;
            return [getComputedStyle(c).color, `rgb(${d[0]}, ${d[1]}, ${d[2]})`, d[3], c.width === Math.round(c.getBoundingClientRect().width * devicePixelRatio)]; }""")
        page.evaluate("() => { state.settings.theme = 'auto'; applyLook(state.settings); }")
        check(ink[0] == ink[1] == "rgb(227, 234, 225)" and ink[2] == 255 and ink[3],
              "the strokes in the theme's ink, drawn again with it (Tableau noir), on a canvas as sharp as the screen", ink)
        page.click("#pad-clear")
        # the grid of Affichage on the pad too
        page.evaluate("() => { state.settings.grid = 'mi'; applyLook(state.settings); }")
        mi = page.evaluate("() => getComputedStyle(document.querySelector('.pad-box .mzg')).display")
        page.evaluate("() => { state.settings.grid = 'tian'; applyLook(state.settings); }")
        check(mi == "block", "the pad follows Affichage › Grille des cases (米字格)", mi)
        page.click("#draw-open")
        check(page.is_hidden("#drawpad"), "the pen button closes the pad")
        # ---- a character by its key
        bar = page.evaluate("""() => { const b = document.querySelector('.searchbar'), r = s => document.querySelector(s).getBoundingClientRect();
            return [b.scrollWidth - b.clientWidth, r('#q').width, ['#draw-open', '#keys-open', '#btn-add'].map(s => [Math.round(r(s).top), Math.round(r(s).height)])]; }""")
        check(bar[0] <= 0 and bar[1] >= 120 and len(set(map(tuple, bar[2]))) == 1, "the search bar holds the field, the pen, 部 and Ajouter, all aligned", bar)
        page.click("#keys-open")
        page.wait_for_selector("#keypad:not([hidden])")
        keys = page.evaluate("""() => { """ + KEYS + """ const marks = [...document.querySelectorAll('#keys-list .kt')].map(m => +m.textContent);
            const groups = [...document.querySelectorAll('#keys-list .kgroup')];
            return { n: document.querySelectorAll('#keys-list [data-key]').length, marks, sorted: marks.every((m, i) => !i || m > marks[i - 1]),
                     lines: groups.length === marks.length && below(groups),
                     pad: document.querySelector('#drawpad').hidden, wide: (m => m.scrollWidth - m.clientWidth)(document.querySelector('#main')) }; }""")
        check(keys["n"] > 150 and keys["sorted"] and keys["marks"][0] == 1 and keys["lines"] and keys["pad"] and keys["wide"] <= 0,
              "部: the keys, a line per number of strokes (1, 2, 3…); the drawing pad closed", keys)
        shot(page, "dessin-04-cles")
        page.fill("#q", "ren")
        page.click('#keys-list [data-key] >> text="讠"')
        chars = page.evaluate("""async () => { """ + KEYS + """ const lines = [...document.querySelectorAll('#keys-list .kline')], l = document.querySelector('#keys-list');
            const n = lines.map(b => +kline(b)[2].match(/\d+/)[0]), at = ch => kline(l.querySelector(`.kline[data-ch="${ch}"]`));
            const drawn = await Promise.all(lines.slice(0, 12).map(async (b, i) => ((await strokesOf(b.dataset.ch)) || [[]])[0].length === n[i]));
            return { list: lines.map(b => b.dataset.ch), sorted: n.every((x, i) => !i || x >= n[i - 1]), drawn: drawn.every(Boolean),
                     ren: at('认'), shuo: at('说'), back: !document.querySelector('#keys-back').hidden, each: below(lines),
                     full: lines.every(b => b.getBoundingClientRect().width >= l.clientWidth - 30), wide: l.scrollWidth - l.clientWidth,
                     dict: lines.every(b => DECK.some(w => w.h.includes(b.dataset.ch))) }; }""")
        check("认" in chars["list"] and "说" in chars["list"] and chars["sorted"] and chars["drawn"] and chars["back"] and chars["dict"]
              and nb(chars["ren"][0]) == "rèn" and nb(chars["ren"][2]) == "4 traits" and nb(chars["shuo"][2]) == "9 traits" and "shuō" in chars["shuo"][0],
              "the key 讠: its characters (认, 说…), from the fewest strokes, as many as in their stroke order, all in the dictionary", chars)
        check(chars["each"] and chars["full"] and chars["wide"] <= 0, "phone: one line per character, across the list", chars)
        lines = page.evaluate("""() => { """ + KEYS + """ const out = {};
            for (const ch of ['草', '子', '西', '长', '一']) { show(ch); out[ch] = kline(document.querySelector(`.kline[data-ch="${ch}"]`)); }
            const first = out['长'][0].split(' / ')[0];
            out.zhang = (DECK.find(w => w.h === '长' && pinyinText(w.p) === first) || {}).f;
            out.alone = DECK.some(w => w.h === '子');
            out.senses = senses('suffixe (椅子 = chaise ; 桌子 = table) ; autre；encore');
            const one = (c, ws) => kline(new DOMParser().parseFromString(keyCharHTML(c, 1, ws, ''), 'text/html').body.firstChild)[0];
            const zher = [{ h: '这儿', p: 'zhèr' }];
            out.made = [one('这', zher), one('儿', zher), one('一', [{ h: '一', p: 'yī', f: 'un' }, { h: '一起', p: 'yìqǐ' }, { h: '一样', p: 'yíyàng' }])];
            keysRender(CLES.findIndex(k => k[1] === '讠')); return out; }""")
        check(nb(lines["草"][2]) == "9 traits" and lines["子"][0] == "zǐ" and not lines["alone"] and lines["西"][0] == "xī" and lines["一"][0] == "yī"
              and sorted(lines["长"][0].split(" / ")) == ["cháng", "zhǎng"] and lines["zhang"].startswith(lines["长"][1]),
              "a line: strokes as taught (草 9, not Unihan's 10), no tone given by the word beside the character's own (子 zǐ, 西 xī, "
              "一 yī), the sense of the first reading (长)", lines)
        check(lines["made"] == ["zhè", "", "yī"] and lines["senses"] == ["suffixe (椅子 = chaise ; 桌子 = table)", "autre", "encore"],
              "这儿 zhèr: zhè for 这, nothing for its 儿; 一起 yìqǐ, 一样 yíyàng: 一 yī; senses cut at ; or ； outside brackets",
              lines["made"] + lines["senses"])
        zi = page.evaluate("""() => { """ + KEYS + """ const was = DECK; DECK = [...DECK, { id: 'u-zi', h: '子', p: 'zi', f: 'suffixe de nom (椅子 = chaise ; 桌子 = table) ; autre' }];
            show('子'); const out = kline(document.querySelector('.kline[data-ch="子"]')); DECK = was; keysRender(CLES.findIndex(k => k[1] === '讠')); return out; }""")
        check(nb(zi[0]) == "zi / zǐ" and nb(zi[1]) == "suffixe de nom (椅子 = chaise ; 桌子 = table)",
              "子 a word alone (neutral zi): its reading first, even neutral, and its sense, then zǐ of the other words", zi)
        shot(page, "dessin-05-cle-yan")
        page.click('#keys-list [data-ch="认"]')
        after = page.evaluate("() => [document.querySelector('#q').value, !!document.querySelector('#keys-list [data-key]'), document.querySelector('#keys-hint').textContent]")
        check(after[0] == "认" and after[1] and "认" in after[2], "a character chosen: « ren » gives way to 认, the keys again for the next one", after)
        page.click('#keys-list [data-key] >> text="亻"')
        ren = page.evaluate("() => [...document.querySelectorAll('#keys-list [data-ch]')].map(b => b.dataset.ch)")
        page.click("#keys-back")
        check("们" in ren and "你" in ren and page.evaluate("() => !!document.querySelector('#keys-list [data-key]')"),
              "亻 (人): 们, 你…; ← Clés goes back", ren[:12])
        page.click("#draw-open")
        check(page.is_hidden("#keypad") and page.is_visible("#drawpad"), "the pen closes the keys (one panel at a time)")
        page.click("#draw-open")

        # offline before the shapes came: said so, the candidates of before cleared
        page.click("#draw-open")
        draw_finger(cdp, pad_points(page, page.evaluate(LINE)))
        page.wait_for_function(SETTLED)
        page.evaluate("async () => { await caches.delete('traits-xingyinyi'); traitPacks.clear(); shapePacks.clear(); shapes = null; }")
        ctx.set_offline(True)
        draw_finger(cdp, pad_points(page, page.evaluate("() => [[[512, 100], [512, 900]]]")))
        page.wait_for_function("() => pad.shown === pad.seq && /Hors ligne/.test(document.querySelector('#pad-hint').textContent)")
        check(page.evaluate(CANDS) == [], "offline without the shapes: said so, no candidates (those of before gone)", nb(page.inner_text("#pad-hint")))
        ctx.set_offline(False)
        # online, one packet that does not come: the others' candidates, said; asked again when the pad opens again
        page.route("**/traits/05.json", lambda route: route.abort())
        page.click("#draw-open")
        page.click("#draw-open")
        page.click("#pad-clear")
        draw_finger(cdp, pad_points(page, page.evaluate(MEDIANS, "好")))
        page.wait_for_function(SETTLED)
        part = [nb(page.inner_text("#pad-hint")), page.evaluate("() => shapesMissing"), "好" in page.evaluate(CANDS)[:3]]
        check("manque" in part[0] and part[1] == 1 and part[2], "one packet missing: the others' candidates, said", part)
        page.unroute("**/traits/05.json")
        ctx.close()

        # ------------------------------------------------------------ the computer, with the mouse
        print("== ordinateur")
        ctx, page = new_page(browser, errors, size=(1366, 768), mobile=False)
        page.goto(url)
        wait_ready(page)
        page.click('.tab[data-view="words"]')
        page.click("#draw-open")
        page.wait_for_selector("#drawpad:not([hidden])")
        side = page.evaluate("() => [document.querySelector('.pad-box').getBoundingClientRect().right, document.querySelector('.pad-side').getBoundingClientRect().left]")
        check(side[1] > side[0], "computer: the candidates beside the pad", side)
        med = page.evaluate(MEDIANS, "国")
        n = len(med)
        draw_mouse(page, pad_points(page, med, order=[2, 0, 4, 1, 3, 5, 6, 7][:n], reverse={1, 3}))
        page.wait_for_function(SETTLED)
        cands = page.evaluate(CANDS)
        check("国" in cands[:3], "国 drawn with the mouse in a wrong order: proposed", cands)
        shot(page, "dessin-02-ordinateur")
        page.focus('#pad-cands [data-ch="国"]')
        page.keyboard.press("Enter")
        kb = page.evaluate("() => [document.activeElement.id, document.querySelector('#q').value, document.querySelector('#pad-hint').textContent]")
        check(kb[0] == "pad" and kb[1] == "国" and "国" in kb[2], "a candidate chosen with the keyboard: the focus back on the pad, the choice said", kb)
        page.click("#keys-open")
        page.focus('#keys-list [data-key]:nth-child(2)')
        page.keyboard.press("Enter")
        page.focus("#keys-list [data-ch]")
        page.keyboard.press("Enter")
        kk = page.evaluate("() => [document.activeElement.id, [...document.querySelector('#q').value].length]")
        check(kk == ["keys-list", 2], "keys with the keyboard: a key, a character, the focus kept in the list", kk)
        shot(page, "dessin-06-ordinateur-cles")
        ctx.close()

        browser.close()
    httpd.shutdown()
    finish(errors)


if __name__ == "__main__":
    main()
