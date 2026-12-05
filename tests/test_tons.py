# -*- coding: utf-8 -*-
"""Tes tons : les tons d'un mot de deux syllabes, jugés d'après la hauteur de la voix (sur l'appareil).

Des voix de synthèse (quatre locuteurs, graves et aigus ; consonne sourde ou nasale entre les syllabes ; ton du début
tiré vers la fin du précédent ; bruit de fond ; voix éraillée au bas du 3e ton) disent chaque paire de tons, juste
puis avec des fautes : la part des mots justes acceptés et des fautes trouvées est mesurée. Puis l'interface : le
bouton « Dire » de la face 音 et le panneau de la fiche du mot, avec un micro simulé qui dit un mot de synthèse
(enregistrement par l'AudioWorklet, et par le décodage de l'enregistrement là où il manque), micro refusé, pas de
micro, feuille fermée pendant l'enregistrement, ton neutre qui ferait un autre mot (东西 dōngxi et dōngxī).
Lancer depuis la racine du dépôt :  py tests\\test_tons.py
"""
import os

from playwright.sync_api import sync_playwright

from commun import check, serve, fresh_copy, new_page, wait_ready, shot, finish, nb

# a word said by a synthetic voice: spec = [{t: tone (0 neutral), at: height of a neutral one, full: a third tone that
# rises in first place}, …]; opt: seed, voice {f0, u}, join "gap" or "nasal", noise, creak, decl (semitones over the word)
SYNTH = r"""
window.synthWord = (spec, opt) => {
  let s0 = opt.seed >>> 0;
  const R = () => { s0 = (s0 * 1664525 + 1013904223) >>> 0; return s0 / 4294967296; }, j = () => R() - 0.5;
  const rate = opt.rate || 48000, { f0, u } = opt.voice;
  const real = (x, pos) => {
    switch (x.t) {
      case 1: return [5 + 0.3 * j(), 5 + 0.3 * j()];
      case 2: return [3 + 0.4 * j(), 2.6 + 0.5 * j(), 3.5 + 0.4 * j(), 5 + 0.3 * j()];
      case 3: return pos || x.full ? [2 + 0.4 * j(), 1 + 0.3 * j(), 1 + 0.3 * j(), 1.5 + 2 * R()] : [2 + 0.4 * j(), 1.2 + 0.4 * j(), 1 + 0.3 * j()];
      case 4: return [5 + 0.3 * j(), 3.5 + 0.4 * j(), 1.3 + 0.6 * j()];
    }
  };
  const interp = (s, x) => { const p = x * (s.length - 1), i = Math.min(Math.floor(p), s.length - 2); return s[i] + (s[i + 1] - s[i]) * (p - i); };
  const neutral = spec[1].t === 0, dur1 = 0.26 + 0.08 * R(), dur2 = neutral ? dur1 * (0.45 + 0.2 * R()) : opt.d2 || 0.3 + 0.1 * R();
  const gap = opt.join === "nasal" ? 0 : 0.05 + 0.05 * R(), lead = opt.lead ?? 0.25, tail = 0.3;
  const N = Math.round((lead + dur1 + gap + dur2 + tail) * rate), x = new Float32Array(N);
  const lv1 = real(spec[0], 0), lv2 = neutral ? [spec[1].at, spec[1].at - 0.3] : real(spec[1], 1), end1 = interp(lv1, 1);
  const decl = -(opt.decl ?? 1), total = dur1 + gap + dur2;
  let ph = 0;
  for (let i = 0; i < N; i++) {
    const t = i / rate - lead;
    let lev = null, amp = 0;
    if (t >= 0 && t < dur1) { lev = interp(lv1, t / dur1); amp = Math.min(1, t / 0.03, (dur1 - t) / 0.03); }
    else if (t >= dur1 + gap && t < total) {
      const q = (t - dur1 - gap) / dur2, base = interp(lv2, q), carry = Math.max(0, 1 - q / 0.3);
      lev = base * (1 - carry) + (end1 * 0.6 + base * 0.4) * carry;
      amp = Math.min(1, (t - dur1 - gap) / 0.03, (total - t) / 0.04) * (neutral ? 0.55 : 0.9);
    }
    if (opt.join === "nasal" && t >= dur1 - 0.04 && t < dur1 + 0.04) { const q = (t - dur1 + 0.04) / 0.08; lev = end1 * (1 - q) + lv2[0] * q; amp = 0.25; }
    if (lev !== null) {
      const st = u * (lev - 3) + decl * (t / total) + 0.15 * Math.sin(t * 37) + j() * 0.1;
      let f = f0 * Math.pow(2, st / 12);
      if (opt.creak && lev < 1.6) { if ((Math.floor(t / 0.012) * 2654435761 >>> 0) % 3 === 0) f *= 0.5; amp *= 0.5; }
      ph += 2 * Math.PI * f / rate;
      let s = 0;
      for (let k = 1; k * f < 4000; k++) s += Math.sin(k * ph) / k * (k < 4 ? 1 : 0.6);
      x[i] = 0.2 * amp * s;
    }
    if (t >= dur1 + gap * 0.3 && t < dur1 + gap && opt.join !== "nasal") x[i] += 0.03 * j();
    x[i] += (opt.noise ?? 0.004) * j();
  }
  return x;
};
// how a word of tones t1 t2 is said right (two third tones: the first as a second; a neutral tone at its height)
window.spoken = (t1, t2) => {
  const a = t1 === 3 ? (t2 === 3 ? 2 : 3) : t1;
  return [{ t: a }, t2 === 0 ? { t: 0, at: NEUTRAL_AT[a === 3 ? 33 : a] } : { t: t2 }];
};
window.VOICES = [{ f0: 110, u: 1.8 }, { f0: 210, u: 2.6 }, { f0: 160, u: 1.4 }, { f0: 240, u: 3.2 }];
"""

# the fake microphone: says window.__say (spec, opt), 0.2 s after it opens
FAKE_MIC = r"""
window.__streams = [];
navigator.mediaDevices.getUserMedia = async () => {
  if (window.__refuse) throw new DOMException("non", "NotAllowedError");
  const ac = new AudioContext({ sampleRate: 48000 }), x = synthWord(window.__say.spec, window.__say.opt);
  const b = ac.createBuffer(1, x.length, 48000); b.copyToChannel(x, 0);
  const src = ac.createBufferSource(), dst = ac.createMediaStreamDestination();
  src.buffer = b; src.connect(dst); src.start(ac.currentTime + 0.2);
  window.__streams.push(dst.stream);
  return dst.stream;
};
"""

ENGINE = r"""(opt) => {
  // right words: every pair of tones, every voice, both joins; mistakes: every other pair said for each word
  const W = [1, 2, 3, 4], N2 = [1, 2, 3, 4, 0], R = { n: 0, right: 0, ko: 0, unsure: 0, unheard: 0, near: 0 }, M = { n: 0, caught: 0, unsure: 0, passed: 0, unheard: 0, where: 0 };
  const bad = [];
  for (const t1 of W) for (const t2 of N2) for (let v = 0; v < 4; v++) for (const join of ["gap", "nasal"]) {
    if (opt.some && (v + (join === "gap" ? 0 : 1) + t1 + t2) % 2) continue;
    const x = synthWord(spoken(t1, t2), { seed: 9 + t1 * 1000 + t2 * 100 + v * 10 + (join === "nasal" ? 5000 : 0) + (opt.seed || 0), voice: VOICES[v], join, decl: v % 3, noise: opt.noise, creak: opt.creak });
    const r = toneJudge(x, 48000, t1, t2, false), st = r.heard ? r.sylls.map(s => s.state) : [];
    R.n++;
    if (!r.heard) R.unheard++;
    else if (st.includes("ko")) { R.ko++; bad.push(`${t1}${t2} v${v} ${join}: ${r.sylls.map(s => s.heard).join("+")}`); }
    else if (st.includes("unsure")) R.unsure++;
    else { R.right++; if (st.includes("near")) R.near++; }
  }
  if (opt.mistakes) for (const t1 of W) for (const t2 of N2) for (const s1 of W) for (const s2 of W) {
    const want = toneWants(t1, t2), sp = spoken(s1, s2), okA = want[0].includes(sp[0].t), okB = t2 !== 0 && want[1].includes(sp[1].t);
    if (okA && okB) continue;
    const v = (s1 + s2) % 2 ? 1 : 3, x = synthWord(sp, { seed: 77 + t1 * 1000 + t2 * 100 + s1 * 10 + s2, voice: VOICES[v], join: v === 1 ? "nasal" : "gap", d2: 0.3 });
    const r = toneJudge(x, 48000, t1, t2, false);
    M.n++;
    if (!r.heard) { M.unheard++; continue; }
    const st = r.sylls.map(s => s.state);
    if (st.includes("ko")) { M.caught++; if ((st[0] === "ko") <= !okA && (st[1] === "ko") <= !okB) M.where++; }
    else if (st.includes("unsure")) M.unsure++;
    else M.passed++;
  }
  return { R, M, bad: bad.slice(0, 12) };
}"""


def site_tons(name):
    site = fresh_copy(name)
    with open(os.path.join(site, "decks", "perso.tsv"), "a", encoding="utf-8") as fh:
        fh.write("你好\tnǐ hǎo\tbonjour\n东西\tdōngxī\test et ouest\n不客气\tbú kèqi\tde rien\n一点儿\tyìdiǎnr\tun peu\n")
    return site


def say(page, spec, seed=5, voice=1, join="gap"):
    page.evaluate("([spec, seed, voice, join]) => { window.__say = { spec, opt: { seed, voice: VOICES[voice], join } }; }", [spec, seed, voice, join])


def record(page, sel="#sheet-tones [data-tn=rec]", click=True):
    """Dit le mot préparé par say() dans le micro simulé ; rend le message du panneau une fois le mot jugé."""
    if click:
        page.click(sel)
    page.wait_for_function("() => tones.on", timeout=5000)
    page.wait_for_function("() => !tones.on && !/instant|J’écoute|Dis « /.test(document.querySelector('#sheet-tones .tone-msg').textContent)", timeout=15000)
    return nb(page.inner_text("#sheet-tones .tone-msg"))


def states(page):
    return page.eval_on_selector_all("#sheet-tones .tone-res li", "els => els.map(e => e.className)")


def word_sheet(page, wid):
    page.evaluate("(id) => wordSheet(id)", wid)
    page.wait_for_selector("#sheet:not([hidden])")
    page.wait_for_timeout(200)


def run_engine(page):
    print("\n-- le jugement des tons, sur des voix de synthèse")
    page.evaluate(SYNTH)
    tw = page.evaluate("""() => ({ nihao: toneWord({ p: 'nǐ hǎo' }), dongxi: toneWord({ p: 'dōngxi' }), yidianr: toneWord({ p: 'yìdiǎnr' }),
      bukeqi: toneWord({ p: 'bú kèqi' }), de: toneWord({ p: 'de' }), two: toneWord({ p: 'zhǐ / zhī' }), num: toneWord({ p: 'ni3 hao3' }),
      first0: toneWord({ p: 'ma ma' }), xian: toneWord({ p: 'Xī’ān' }), dash: toneWord({ p: 'kàn-kan' }) })""")
    check(tw == {"nihao": [3, 3], "dongxi": [1, 0], "yidianr": [4, 3], "bukeqi": None, "de": None, "two": None, "num": [3, 3],
                 "first0": None, "xian": [1, 1], "dash": [4, 0]},
          "toneWord : deux syllabes, la première avec son ton (pinyin en chiffres, apostrophe, trait d’union, 儿 collé)", tw)
    check(page.evaluate("() => JSON.stringify([toneWants(3, 3), toneWants(3, 1), toneWants(3, 0), toneWants(2, 3), toneWants(1, 0)])")
          == "[[[2],[3,33]],[[33,3],[1]],[[33,3,2],[0]],[[2],[3,33]],[[1],[0]]]",
          "toneWants : deux 3e tons (le premier en 2e), 3e ton devant un autre ton (bas), ton neutre")
    t0 = page.evaluate("() => performance.now()")
    res = page.evaluate(ENGINE, {"mistakes": True})
    ms = page.evaluate("() => performance.now()") - t0
    R, M = res["R"], res["M"]
    print("     mots justes : %d sur %d acceptés (%d presque), %d « pas sûr », %d refusés, %d mal entendus" % (R["right"], R["n"], R["near"], R["unsure"], R["ko"], R["unheard"]))
    print("     fautes : %d sur %d trouvées (%d sur la bonne syllabe), %d « pas sûr », %d acceptées, %d mal entendues ; %d ms par mot"
          % (M["caught"], M["n"], M["where"], M["unsure"], M["passed"], M["unheard"], ms / (R["n"] + M["n"])))
    check(R["unheard"] == 0 and R["right"] >= 0.95 * R["n"] and R["ko"] <= 0.01 * R["n"],
          "mots justes : 95 % acceptés au moins, 1 % refusés au plus", res)
    check(M["unheard"] == 0 and M["caught"] >= 0.95 * M["n"] and M["passed"] <= 0.015 * M["n"],
          "fautes : 95 % trouvées au moins, 1,5 % acceptées au plus", M)
    check(M["where"] >= 0.95 * M["caught"], "une faute trouvée l’est sur la syllabe fausse", M)
    for name, opt, need in (("bruit de fond", {"noise": 0.03, "some": True, "seed": 1}, 0.93), ("voix éraillée au 3e ton", {"creak": True, "some": True, "seed": 2}, 0.93)):
        r = page.evaluate(ENGINE, opt)["R"]
        check(r["unheard"] == 0 and r["right"] >= need * r["n"] and r["ko"] <= 0.02 * r["n"],
              "%s : %d %% des mots justes acceptés au moins" % (name, need * 100), r)
    # what is said for each case
    one = """([t1, t2, spec, soft, opt]) => { const r = toneJudge(synthWord(spec, Object.assign({ seed: 31, voice: VOICES[1], join: 'gap' }, opt || {})), 48000, t1, t2, soft);
      return r.heard ? r.sylls.map(s => s.state + ':' + s.heard).join(' ') : 'mal entendu'; }"""
    got = page.evaluate(one, [3, 3, [{"t": 2}, {"t": 3}], False])
    check(got.startswith("ok:2 ok:"), "你好 dit 2e + 3e ton : juste", got)
    got = page.evaluate(one, [3, 3, [{"t": 3}, {"t": 3}], False])
    check(got.startswith("ko:"), "你好 dit avec deux 3e tons : le premier refusé", got)
    got = page.evaluate(one, [1, 0, [{"t": 1}, {"t": 1}], True])
    check(got.startswith("ok:1 near:"), "ton neutre dit avec un ton plein, sans autre mot : presque", got)
    got = page.evaluate(one, [1, 0, [{"t": 1}, {"t": 1}], False])
    check(got.startswith("ok:1 ko:"), "ton neutre dit avec un ton plein qui fait un autre mot : refusé", got)
    got = page.evaluate(one, [1, 0, [{"t": 1}, {"t": 0, "at": 2}], False])
    check(got == "ok:1 ok:0", "ton neutre juste", got)
    got = page.evaluate(one, [3, 1, [{"t": 3, "full": True}, {"t": 1}], False, {"seed": 4}])
    check(got.split(" ")[0] in ("near:3", "ok:33"), "老师 avec un 3e ton entier devant le 1er : juste ou presque", got)
    got = page.evaluate("""() => { const x = new Float32Array(48000 * 2); const r = toneJudge(x, 48000, 1, 1, false);
      let s = 7; const y = x.map(() => { s = (s * 1664525 + 1013904223) >>> 0; return (s / 4294967296 - 0.5) * 0.2; });
      return [r.heard, toneJudge(y, 48000, 1, 1, false).heard]; }""")
    check(got == [False, False], "silence et souffle : mot mal entendu", got)
    got = page.evaluate("""() => { const x = synthWord(spoken(4, 3), { seed: 3, voice: VOICES[0], join: 'gap' }), y = new Float32Array(Math.floor(x.length * 44100 / 48000));
      for (let i = 0; i < y.length; i++) y[i] = x[Math.floor(i * 48000 / 44100)];
      const r = toneJudge(y, 44100, 4, 3, false); return r.heard && r.sylls.map(s => s.state).join(' '); }""")
    check(got == "ok ok", "电脑 enregistré à 44,1 kHz : juste", got)


def run_ui(browser, url, errors, scheme):
    print("\n-- l’interface (%s)" % scheme)
    ctx, page = new_page(browser, errors, scheme=scheme)
    ctx.add_init_script(SYNTH + FAKE_MIC)
    page.goto(url)
    wait_ready(page)
    # the word sheet: the panel under the card
    word_sheet(page, "perso:你好")
    check(page.is_visible("#sheet-tones .tone-chart svg") and nb(page.inner_text("#sheet-tones [data-tn=rec]")) == "Dire le mot",
          "fiche du mot : le panneau « Tes tons », la courbe des tons attendus, « Dire le mot »")
    check(page.eval_on_selector_all("#sheet-tones .tg", "els => els.map(e => e.getAttribute('class'))") == ["tg t2", "tg t3"],
          "deux 3e tons : le premier dessiné comme un 2e ton")
    say(page, [{"t": 2}, {"t": 3}])
    msg = record(page)
    check(msg == "Bien dit !" and states(page) == ["ok", "ok"], "你好 bien dit : « Bien dit ! », deux √", (msg, states(page)))
    check(page.is_visible("#sheet-tones [data-tn=mine]") and nb(page.inner_text("#sheet-tones [data-tn=rec]")) == "Recommencer"
          and page.eval_on_selector("#sheet-tones .tv", "e => e.getAttribute('d').length > 40"),
          "la courbe de la voix dessinée, « Ma voix » et « Recommencer »")
    check(page.evaluate("() => !mic.stream && !mic.nodes.length && __streams.every(s => s.getTracks().every(t => t.readyState === 'ended'))"),
          "le micro libéré après le mot")
    if scheme == "light":
        shot(page, "tons_juste_clair")
    # the sheet's own card: « Dire » on its face 音 listens in the panel below
    page.evaluate("() => sheetPrism.turn(1)")
    page.wait_for_timeout(700)
    say(page, [{"t": 2}, {"t": 3}], seed=6)
    page.click("#sheet-stage [data-talk]")
    msg = record(page, click=False)
    check(msg == "Bien dit !", "fiche du mot : « Dire » sur sa carte écoute dans le panneau", msg)
    say(page, [{"t": 3}, {"t": 3}], seed=8)
    msg = record(page)
    li = nb(page.inner_text("#sheet-tones .tone-res li"))
    check(msg == "Pas encore." and states(page)[0] == "ko" and "2e ton" in li, "你好 dit avec deux 3e tons : × sur nǐ, le 2e ton attendu", (msg, states(page), li))
    shot(page, "tons_faux_" + scheme)
    # the neutral tone: 东西 dōngxi has a twin (dōngxī, est et ouest) in Perso; 朋友 péngyou has none
    word_sheet(page, "hsk1:东西")
    say(page, [{"t": 1}, {"t": 1}], seed=12)
    msg = record(page)
    li = nb(page.inner_text("#sheet-tones .tone-res li:nth-child(2)"))
    check(states(page) == ["ok", "ko"] and "autre mot" in li and "est et ouest" in li, "东西 dit dōngxī : × et l’autre mot", (states(page), li))
    word_sheet(page, "hsk1:朋友")
    say(page, [{"t": 2}, {"t": 2}], seed=13)
    msg = record(page)
    check(msg == "Presque." and states(page) == ["ok", "near"], "朋友 dit avec un ton plein : « Presque. », ≈", (msg, states(page)))
    say(page, [{"t": 2}, {"t": 0, "at": 3}], seed=14)
    msg = record(page)
    check(msg == "Bien dit !", "朋友 avec son ton neutre : bien dit", msg)
    # words without the panel
    for wid in ("perso:不客气", "hsk1:的"):
        word_sheet(page, wid)
        check(not page.query_selector("#sheet-tones"), "pas de panneau pour %s (pas deux syllabes)" % wid)
    page.click("#sheet .close")
    # the review: « Dire » on the face 音 opens a sheet and listens at once
    page.evaluate("() => { prism.show(BYID.get('hsk1:老师'), 1); }")
    check(page.is_visible("#study-card [data-talk]"), "révision : « Dire » sur la face 音")
    if scheme == "light":
        shot(page, "tons_carte")
    say(page, [{"t": 3}, {"t": 1}], seed=21)
    page.click("#study-card [data-talk]")
    page.wait_for_selector("#sheet:not([hidden]) #sheet-tones")
    msg = record(page, click=False)
    check(msg in ("Bien dit !", "Presque.") and nb(page.inner_text("#sheet-title")) == "老师", "« Dire » : la feuille du mot s’ouvre et écoute tout de suite", msg)
    # the sheet closed while it listens: the microphone stops
    say(page, [{"t": 3}, {"t": 1}], seed=22)
    page.click("#sheet-tones [data-tn=rec]")
    page.wait_for_function("() => tones.on && !!mic.stream")
    page.click("#sheet .close")
    page.wait_for_timeout(300)
    check(page.evaluate("() => !tones.on && !mic.stream && __streams.at(-1).getTracks().every(t => t.readyState === 'ended')"),
          "feuille fermée pendant l’enregistrement : le micro s’arrête")
    # without the worklet: the recording decoded
    page.evaluate("() => { window.AudioWorkletNode = undefined; }")
    word_sheet(page, "hsk1:电脑")
    say(page, [{"t": 4}, {"t": 3}], seed=23, voice=0)
    msg = record(page)
    check(msg == "Bien dit !", "sans AudioWorklet : l’enregistrement décodé, 电脑 bien dit", msg)
    # the microphone refused
    page.evaluate("() => { window.__refuse = true; }")
    record_msg = None
    page.click("#sheet-tones [data-tn=rec]")
    page.wait_for_function("() => /Micro refusé/.test(document.querySelector('#sheet-tones .tone-msg').textContent)")
    check(not page.evaluate("() => tones.on") and nb(page.inner_text("#sheet-tones [data-tn=rec]")) == "Dire le mot", "micro refusé : le message, le bouton revient")
    ctx.close()


def run_narrow(browser, url, errors):
    print("\n-- petit écran : les boutons de la face 音 sur une ligne")
    for ts, want in (("m", "tight"), ("xl", "icons")):
        ctx, page = new_page(browser, errors, size=(320, 568))
        page.goto(url)
        wait_ready(page)
        got = page.evaluate("""(ts) => { state.settings.textSize = ts; applyLook(state.settings); prism.layout(); prism.show(BYID.get('hsk1:老师'), 1);
          const sp = document.querySelector('#study-card [data-talk]').parentElement, b = [...sp.children].map(x => x.getBoundingClientRect());
          const face = sp.closest('.face').getBoundingClientRect();
          return { cls: sp.className, line: b.every(r => r.top === b[0].top), inside: b.every(r => r.left >= face.left && r.right <= face.right && r.bottom <= face.bottom) }; }""", ts)
        check(got["line"] and got["inside"] and want in got["cls"].split() and (want == "icons") == ("icons" in got["cls"].split()),
              "320 px, texte %s : une ligne dans la carte (%s)" % (ts, want), got)
        ctx.close()


def run_nomic(browser, url, errors):
    print("\n-- un navigateur sans micro")
    ctx, page = new_page(browser, errors)
    ctx.add_init_script("Object.defineProperty(navigator, 'mediaDevices', { value: undefined });")
    page.goto(url)
    wait_ready(page)
    word_sheet(page, "perso:你好")
    check(not page.query_selector("#sheet-tones") and not page.query_selector("#sheet [data-talk]"), "pas de micro : ni panneau ni « Dire »")
    ctx.close()


def main():
    site = site_tons("site_tons")
    httpd, url = serve(site)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        ctx, page = new_page(browser, errors)
        page.goto(url)
        wait_ready(page)
        run_engine(page)
        ctx.close()
        run_ui(browser, url, errors, "light")
        run_ui(browser, url, errors, "dark")
        run_narrow(browser, url, errors)
        run_nomic(browser, url, errors)
        browser.close()
    httpd.shutdown()
    finish(errors)


if __name__ == "__main__":
    main()
