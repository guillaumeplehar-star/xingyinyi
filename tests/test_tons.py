# -*- coding: utf-8 -*-
"""Tes tons : les tons d'un mot de deux à quatre syllabes, jugés d'après la hauteur de la voix (sur l'appareil).

Des voix de synthèse (quatre locuteurs, graves et aigus ; consonne sourde ou nasale entre les syllabes ; ton du début
tiré vers la fin du précédent ; bruit de fond ; voix éraillée au bas du 3e ton) disent des suites de deux, trois ou
quatre tons, juste puis avec des fautes : la part des mots justes acceptés et des fautes trouvées est mesurée. Puis l'interface : le
bouton « Dire » de la face 音 et le panneau de la fiche du mot, avec un micro simulé qui dit un mot de synthèse
(enregistrement par l'AudioWorklet, et par le décodage de l'enregistrement là où il manque), micro refusé, pas de
micro, feuille fermée pendant l'enregistrement, ton neutre qui ferait un autre mot (东西 dōngxi et dōngxī).
Lancer depuis la racine du dépôt :  py tests\\test_tons.py
"""
import os

from playwright.sync_api import sync_playwright

from commun import check, serve, fresh_copy, new_page, wait_ready, shot, finish, nb

# a word said by a synthetic voice: spec = [{t: tone (0 neutral), at: height of a neutral one, full: a third tone that
# rises though not last}, …]; opt: seed, voice {f0, u}, join "gap" or "nasal" (or one per boundary), noise, creak, decl
# (semitones over the word), d2 (length of the last syllable)
SYNTH = r"""
window.synthWord = (spec, opt) => {
  let s0 = opt.seed >>> 0;
  const R = () => { s0 = (s0 * 1664525 + 1013904223) >>> 0; return s0 / 4294967296; }, j = () => R() - 0.5;
  const rate = opt.rate || 48000, { f0, u } = opt.voice, n = spec.length;
  const joins = Array.from({ length: n - 1 }, (_, k) => (Array.isArray(opt.join) ? opt.join[k] : opt.join));
  const real = (x, last) => {
    switch (x.t) {
      case 1: return [5 + 0.3 * j(), 5 + 0.3 * j()];
      case 2: return [3 + 0.4 * j(), 2.6 + 0.5 * j(), 3.5 + 0.4 * j(), 5 + 0.3 * j()];
      case 3: return last || x.full ? [2 + 0.4 * j(), 1 + 0.3 * j(), 1 + 0.3 * j(), 1.5 + 2 * R()] : [2 + 0.4 * j(), 1.2 + 0.4 * j(), 1 + 0.3 * j()];
      case 4: return [5 + 0.3 * j(), 3.5 + 0.4 * j(), 1.3 + 0.6 * j()];
    }
  };
  const interp = (s, x) => { const p = x * (s.length - 1), i = Math.min(Math.floor(p), s.length - 2); return s[i] + (s[i + 1] - s[i]) * (p - i); };
  const dur = [];
  let full = 0;                                      // a neutral syllable: shorter than the last full one
  spec.forEach((x, i) => { dur.push(!x.t ? full * (0.45 + 0.2 * R()) : i === n - 1 ? opt.d2 || 0.3 + 0.1 * R() : i ? 0.24 + 0.08 * R() : 0.26 + 0.08 * R()); if (x.t) full = dur[i]; });
  const gap = joins.map(k => (k === "nasal" ? 0 : 0.05 + 0.05 * R())), lead = opt.lead ?? 0.25, tail = 0.3;
  const lv = spec.map((x, i) => (x.t ? real(x, i === n - 1) : [x.at, x.at - 0.3])), ends = lv.map(l => interp(l, 1));
  const st0 = [];
  let at = 0;
  for (let i = 0; i < n; i++) { st0.push(at); at += dur[i] + (gap[i] || 0); }
  const total = st0[n - 1] + dur[n - 1], N = Math.round((lead + total + tail) * rate), x = new Float32Array(N), decl = -(opt.decl ?? 1);
  let ph = 0;
  for (let p = 0; p < N; p++) {
    const t = p / rate - lead;
    let lev = null, amp = 0;
    for (let i = 0; i < n; i++) {
      if (t < st0[i] || t >= st0[i] + dur[i]) continue;
      const q = (t - st0[i]) / dur[i], base = interp(lv[i], q), last = i === n - 1;
      if (!i) { lev = base; amp = Math.min(1, t / 0.03, (dur[0] - t) / 0.03); }
      else {
        const carry = Math.max(0, 1 - q / 0.3);
        lev = base * (1 - carry) + (ends[i - 1] * 0.6 + base * 0.4) * carry;
        amp = Math.min(1, (t - st0[i]) / 0.03, (st0[i] + dur[i] - t) / (last ? 0.04 : 0.03)) * (spec[i].t ? 0.9 : 0.55);
      }
    }
    for (let k = 0; k < n - 1; k++) {
      const e = st0[k] + dur[k];
      if (joins[k] === "nasal" && t >= e - 0.04 && t < e + 0.04) { const q = (t - e + 0.04) / 0.08; lev = ends[k] * (1 - q) + lv[k + 1][0] * q; amp = 0.25; }
    }
    if (lev !== null) {
      const st = u * (lev - 3) + decl * (t / total) + 0.15 * Math.sin(t * 37) + j() * 0.1;
      let f = f0 * Math.pow(2, st / 12);
      if (opt.creak && lev < 1.6) { if ((Math.floor(t / 0.012) * 2654435761 >>> 0) % 3 === 0) f *= 0.5; amp *= 0.5; }
      ph += 2 * Math.PI * f / rate;
      let s = 0;
      for (let k = 1; k * f < 4000; k++) s += Math.sin(k * ph) / k * (k < 4 ? 1 : 0.6);
      x[p] = 0.2 * amp * s;
    }
    for (let k = 0; k < n - 1; k++) {
      const e = st0[k] + dur[k];
      if (joins[k] !== "nasal" && t >= e + gap[k] * 0.3 && t < e + gap[k]) x[p] += 0.03 * j();
    }
    x[p] += (opt.noise ?? 0.004) * j();
  }
  return x;
};
// how a word of tones t is said right: a third tone before another as a second, else low (before a full tone or a neutral
// one) or full (last); a neutral tone at its height after the tone before
window.spoken = t => {
  const keys = t.map((x, i) => (x === 3 && t[i + 1] === 3 ? 2 : x)), out = [];
  let nh = 0;
  keys.forEach((k, i) => {
    if (k) { out.push({ t: k }); return; }
    const prev = keys[i - 1];
    nh = prev ? NEUTRAL_AT[prev === 3 ? 33 : prev] : nh - 0.5;
    out.push({ t: 0, at: nh });
  });
  return out;
};
// a word said with these tones (0: neutral, at its height after the tone said before it)
window.voiced = keys => {
  let nh = 0;
  return keys.map((k, i) => { if (k) return { t: k }; nh = keys[i - 1] ? NEUTRAL_AT[keys[i - 1] === 3 ? 33 : keys[i - 1]] : nh - 0.5; return { t: 0, at: nh }; });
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
  // right words of opt.n syllables: every set of tones, every voice, both joins, one in opt.keep of them (opt.off: which);
  // mistakes: two syllables, every other pair of full tones said for each word; three or four, each word said with one
  // syllable wrong, one in opt.mkeep of them
  const n = opt.n, keep = opt.keep || 1, W = [1, 2, 3, 4], N2 = [1, 2, 3, 4, 0], WT = [1000, 100, 7, 13], sum = a => a.reduce((s, x) => s + x, 0);
  const R = { n: 0, right: 0, ko: 0, unsure: 0, unheard: 0, near: 0 }, M = { n: 0, caught: 0, unsure: 0, passed: 0, unheard: 0, where: 0 };
  const bad = [], st = r => r.sylls.map(s => s.state);
  let pats = W.map(a => [a]);
  for (let i = 1; i < n; i++) pats = pats.flatMap(p => N2.map(x => [...p, x]));
  pats.forEach((t, pi) => { for (let v = 0; v < 4; v++) for (const join of ["gap", "nasal"]) {
    if ((v * 2 + (join === "gap" ? 0 : 1) + pi * 3) % keep !== (opt.off || 0) % keep) continue;
    const seed = 9 + t.reduce((s, x, i) => s + x * WT[i], 0) + v * 10 + (join === "nasal" ? 5000 : 0) + (opt.seed || 0);
    const r = toneJudge(synthWord(spoken(t), { seed, voice: VOICES[v], join, decl: v % 3, noise: opt.noise, creak: opt.creak }), 48000, t);
    R.n++;
    if (!r.heard) { R.unheard++; continue; }
    const q = st(r);
    if (q.includes("ko")) { R.ko++; bad.push(`${t.join("")} v${v} ${join}: ${r.sylls.map(s => s.heard).join("+")}`); }
    else if (q.includes("unsure")) R.unsure++;
    else { R.right++; if (q.includes("near")) R.near++; }
  } });
  const wrong = (t, sp, bads, seed, v, join) => {
    // the word of tones t said sp, wrong on the syllables bads
    const r = toneJudge(synthWord(sp, { seed, voice: VOICES[v], join, d2: 0.3 }), 48000, t);
    M.n++;
    if (!r.heard) { M.unheard++; return; }
    const q = st(r);
    if (q.includes("ko")) { M.caught++; if (q.every((y, i) => y !== "ko" || bads.includes(i))) M.where++; }
    else if (q.includes("unsure")) M.unsure++;
    else M.passed++;
  };
  if (opt.mistakes && n === 2) for (const t1 of W) for (const t2 of N2) for (const s1 of W) for (const s2 of W) {
    const want = toneWants([t1, t2]), sp = spoken([s1, s2]), bads = [0, 1].filter(i => i ? !t2 || !want[1].includes(sp[1].t) : !want[0].includes(sp[0].t));
    const v = (s1 + s2) % 2 ? 1 : 3;
    if (bads.length) wrong([t1, t2], sp, bads, 77 + t1 * 1000 + t2 * 100 + s1 * 10 + s2, v, v === 1 ? "nasal" : "gap");
  }
  let c = 0;
  if (opt.mistakes && n > 2) for (const t of pats) {
    const want = toneWants(t), base = spoken(t);
    for (let i = 0; i < n; i++) for (const s of W) {
      // a full third tone where a low one is wanted is not a mistake (« presque »)
      if (t[i] && want[i].includes(s) || t[i] === 3 && s === 3 || c++ % (opt.mkeep || 1)) continue;
      wrong(t, voiced(base.map((x, k) => (k === i ? s : x.t))), [i], 177 + t.reduce((p, x, k) => p + x * WT[k], 0) * 3 + i * 7 + s,
        (sum(t) + i + s + (c >> 3)) % 4, (i + s) % 2 ? "nasal" : "gap");
    }
  }
  return { R, M, bad: bad.slice(0, 12) };
}"""


def site_tons(name):
    site = fresh_copy(name)
    with open(os.path.join(site, "decks", "perso.tsv"), "a", encoding="utf-8") as fh:
        fh.write("你好\tnǐ hǎo\tbonjour\n东西\tdōngxī\test et ouest\n一路平安\tyílù píng’ān\tbon voyage\n一点儿\tyìdiǎnr\tun peu\n"
                 "展览馆\tzhǎnlǎnguǎn\tsalle d’exposition\n中华人民共和国\tZhōnghuá Rénmín Gònghéguó\tChine\n")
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
      first0: toneWord({ p: 'ma ma' }), xian: toneWord({ p: 'Xī’ān' }), dash: toneWord({ p: 'kàn-kan' }), three: toneWord({ p: 'zhǎnlǎnguǎn' }),
      four: toneWord({ p: 'yílù píng’ān' }), men: toneWord({ p: 'háizimen' }), seven: toneWord({ p: 'Zhōnghuá Rénmín Gònghéguó' }) })""")
    check(tw == {"nihao": [3, 3], "dongxi": [1, 0], "yidianr": [4, 3], "bukeqi": [2, 4, 0], "de": None, "two": None, "num": [3, 3],
                 "first0": None, "xian": [1, 1], "dash": [4, 0], "three": [3, 3, 3], "four": [2, 4, 2, 1], "men": [2, 0, 0], "seven": None},
          "toneWord : deux à quatre syllabes, la première avec son ton (pinyin en chiffres, apostrophe, trait d’union, 儿 collé)", tw)
    check(page.evaluate("() => JSON.stringify([toneWants([3, 3]), toneWants([3, 1]), toneWants([3, 0]), toneWants([2, 3]), toneWants([1, 0])])")
          == "[[[2],[3,33]],[[33,3],[1]],[[33,3,2],[0]],[[2],[3,33]],[[1],[0]]]",
          "toneWants : deux 3e tons (le premier en 2e), 3e ton devant un autre ton (bas), ton neutre")
    got = page.evaluate("() => JSON.stringify([toneWants([3, 3, 3]), toneWants([3, 3, 0]), toneWants([1, 2, 1]), toneWants([1, 2, 0]), toneWants([4, 2, 1])])")
    check(got == "[[[2,33],[2],[3,33]],[[2],[33,3,2],[0]],[[1],[2,1],[1]],[[1],[2],[0]],[[4],[2],[1]]]",
          "toneWants : trois 3e tons (le premier en 2e ou bas), 2e ton entre un 1er ou 2e ton et un ton plein (aussi plat)", got)
    got = page.evaluate("() => JSON.stringify([toneWants([3, 3, 3, 3]), toneWants([1, 2, 2, 1]), toneWants([3, 3, 3, 1]), toneWants([4, 3, 4, 0])])")
    check(got == "[[[2,33],[2,33],[2],[3,33]],[[1],[2,1],[2,1],[1]],[[2,33],[2],[33,3],[1]],[[4],[33,3],[4],[0]]]",
          "toneWants : quatre syllabes (quatre 3e tons, 2e tons entre deux tons, 3e ton au milieu)", got)
    check(page.evaluate("() => [toneLow([3, 3, 3, 3], [33, 33, 2, 3], 0), toneLow([3, 3, 3, 3], [2, 33, 2, 3], 1), toneLow([3, 3, 3, 3], [33, 2, 2, 3], 0)]")
          == [True, False, False], "toneLow : deux 3e tons bas de suite, pas un 3e ton bas devant un 2e")
    for n, keep, mkeep, few in ((2, 1, 1, 2), (3, 2, 2, 4), (4, 8, 12, 16)):
        t0 = page.evaluate("() => performance.now()")
        res = page.evaluate(ENGINE, {"n": n, "mistakes": True, "keep": keep, "mkeep": mkeep})
        ms = page.evaluate("() => performance.now()") - t0
        R, M = res["R"], res["M"]
        print("     %d syllabes, mots justes : %d sur %d acceptés (%d presque), %d « pas sûr », %d refusés, %d mal entendus"
              % (n, R["right"], R["n"], R["near"], R["unsure"], R["ko"], R["unheard"]))
        print("     %d syllabes, fautes : %d sur %d trouvées (%d sur la bonne syllabe), %d « pas sûr », %d acceptées, %d mal entendues ; %d ms par mot"
              % (n, M["caught"], M["n"], M["where"], M["unsure"], M["passed"], M["unheard"], ms / (R["n"] + M["n"])))
        check(R["unheard"] == 0 and R["right"] >= 0.95 * R["n"] and R["ko"] <= 0.01 * R["n"],
              "%d syllabes, mots justes : 95 %% acceptés au moins, 1 %% refusés au plus" % n, res)
        check(M["unheard"] == 0 and M["caught"] >= 0.95 * M["n"] and M["passed"] <= 0.015 * M["n"],
              "%d syllabes, fautes : 95 %% trouvées au moins, 1,5 %% acceptées au plus" % n, M)
        check(M["where"] >= 0.95 * M["caught"], "%d syllabes : une faute trouvée l’est sur la syllabe fausse" % n, M)
        for name, opt, need in (("bruit de fond", {"noise": 0.03, "seed": 1, "off": 1}, 0.93), ("voix éraillée au 3e ton", {"creak": True, "seed": 2, "off": 2}, 0.93)):
            r = page.evaluate(ENGINE, dict(opt, n=n, keep=few))["R"]
            check(r["unheard"] <= 0.01 * r["n"] and r["right"] >= need * r["n"] and r["ko"] <= 0.02 * r["n"],
                  "%d syllabes, %s : %d %% des mots justes acceptés au moins, 1 %% mal entendus au plus" % (n, name, need * 100), r)
    # what is said for each case
    one = """([t, spec, soft, opt]) => { const r = toneJudge(synthWord(spec, Object.assign({ seed: 31, voice: VOICES[1], join: 'gap' }, opt || {})), 48000, t, soft);
      return r.heard ? r.sylls.map(s => s.state + ':' + s.heard).join(' ') : 'mal entendu'; }"""
    got = page.evaluate(one, [[3, 3], [{"t": 2}, {"t": 3}], []])
    check(got.startswith("ok:2 ok:"), "你好 dit 2e + 3e ton : juste", got)
    got = page.evaluate(one, [[3, 3], [{"t": 3}, {"t": 3}], []])
    check(got.startswith("ko:"), "你好 dit avec deux 3e tons : le premier refusé", got)
    got = page.evaluate(one, [[1, 0], [{"t": 1}, {"t": 1}], [False, True]])
    check(got.startswith("ok:1 near:"), "ton neutre dit avec un ton plein, sans autre mot : presque", got)
    got = page.evaluate(one, [[1, 0], [{"t": 1}, {"t": 1}], []])
    check(got.startswith("ok:1 ko:"), "ton neutre dit avec un ton plein qui fait un autre mot : refusé", got)
    got = page.evaluate(one, [[1, 0], [{"t": 1}, {"t": 0, "at": 2}], []])
    check(got == "ok:1 ok:0", "ton neutre juste", got)
    got = page.evaluate(one, [[3, 1], [{"t": 3, "full": True}, {"t": 1}], [], {"seed": 4}])
    check(got.split(" ")[0] in ("near:3", "ok:33"), "老师 avec un 3e ton entier devant le 1er : juste ou presque", got)
    # three syllables
    got = [page.evaluate(one, [[3, 3, 3], spec, []]) for spec in ([{"t": 2}, {"t": 2}, {"t": 3}], [{"t": 3}, {"t": 2}, {"t": 3}], [{"t": 3}, {"t": 3}, {"t": 3}])]
    check(got[0] == "ok:2 ok:2 ok:3" and got[1] == "ok:33 ok:2 ok:3" and got[2].split(" ")[1] == "ko:33",
          "展览馆 : 2e + 2e + 3e ton ou 3e bas + 2e + 3e juste, trois 3e tons : × sur le deuxième", got)
    got = page.evaluate(one, [[1, 2, 1], [{"t": 1}, {"t": 1}, {"t": 1}], []])
    check(got == "ok:1 ok:1 ok:1", "1er + 2e + 1er ton : le 2e ton dit plat, juste", got)
    got = [page.evaluate(one, [[2, 4, 0], spec, [False, False, True]]) for spec in ([{"t": 2}, {"t": 4}, {"t": 0, "at": 1}], [{"t": 2}, {"t": 4}, {"t": 4}], [{"t": 2}, {"t": 2}, {"t": 0, "at": 3}])]
    check(got == ["ok:2 ok:4 ok:0", "ok:2 ok:4 near:4", "ok:2 ko:2 ok:0"],
          "不客气 : juste, ton plein pour le neutre (presque), 2e ton pour le 4e (×)", got)
    got = page.evaluate(one, [[2, 0, 0], [{"t": 2}, {"t": 0, "at": 3}, {"t": 0, "at": 2.5}], []])
    check(got == "ok:2 ok:0 ok:0", "孩子们 : deux tons neutres de suite, juste", got)
    # four syllables
    got = [page.evaluate(one, [[3, 3, 3, 3], [{"t": x} for x in spec], []]) for spec in ((2, 2, 2, 3), (2, 3, 2, 3), (3, 3, 2, 3))]
    check(got[0].startswith("ok:2 ok:2 ok:2 ok:") and got[1].startswith("ok:2 ok:33 ok:2 ok:") and got[2].startswith("ko:33 ok:33 ok:2 ok:"),
          "岂有此理 : 2 + 2 + 2 + 3 ou 2 + 3 bas + 2 + 3 juste, deux 3e tons bas de suite : × sur le premier", got)
    got = page.evaluate(one, [[1, 2, 2, 1], [{"t": 1}, {"t": 1}, {"t": 1}, {"t": 1}], []])
    check(got == "ok:1 ok:1 ok:1 ok:1", "1er + 2e + 2e + 1er ton : les 2es tons dits plats, juste", got)
    got = [page.evaluate(one, [[2, 4, 2, 1], [{"t": x} for x in spec], []]) for spec in ((2, 4, 2, 1), (2, 4, 1, 1))]
    check(got == ["ok:2 ok:4 ok:2 ok:1", "ok:2 ok:4 ko:1 ok:1"], "一路平安 : juste ; píng dit plat après un 4e ton : ×", got)
    got = page.evaluate(one, [[4, 3, 4, 0], [{"t": 4}, {"t": 3}, {"t": 4}, {"t": 0, "at": 1}], []])
    check(got == "ok:4 ok:33 ok:4 ok:0", "不好意思 : 3e ton bas au milieu, ton neutre à la fin, juste", got)
    got = page.evaluate("""() => { const v = toneVerdict({ h: '岂有此理', p: 'qǐ yǒu cǐ lǐ' }, { sylls: [{ state: 'ko', heard: 33 }, { state: 'ko', heard: 4 },
      { state: 'ok', heard: 2 }, { state: 'ok', heard: 3 }] }), d = document.createElement('ul'); d.innerHTML = v.items;
      return [v.head, [...d.children].map(li => li.textContent)]; }""")
    check(got[0] == "Pas encore." and "l’un des deux se dit comme un 2e ton" in got[1][0] and "quatre 3e tons de suite" in got[1][1],
          "le verdict : deux 3e tons bas de suite, la règle des quatre 3e tons", got)
    got = page.evaluate("""() => { const x = new Float32Array(48000 * 2); const r = toneJudge(x, 48000, [1, 1]);
      let s = 7; const y = x.map(() => { s = (s * 1664525 + 1013904223) >>> 0; return (s / 4294967296 - 0.5) * 0.2; });
      return [r.heard, toneJudge(y, 48000, [1, 1]).heard, toneJudge(y, 48000, [1, 1, 1]).heard]; }""")
    check(got == [False, False, False], "silence et souffle : mot mal entendu", got)
    got = page.evaluate("""() => { const x = synthWord(spoken([4, 3]), { seed: 3, voice: VOICES[0], join: 'gap' }), y = new Float32Array(Math.floor(x.length * 44100 / 48000));
      for (let i = 0; i < y.length; i++) y[i] = x[Math.floor(i * 48000 / 44100)];
      const r = toneJudge(y, 44100, [4, 3]); return r.heard && r.sylls.map(s => s.state).join(' '); }""")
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
    # three syllables: 不客气 bú kèqi, 展览馆 zhǎnlǎnguǎn (three third tones)
    word_sheet(page, "hsk1:不客气")
    check(page.eval_on_selector_all("#sheet-tones .tg", "els => els.map(e => e.getAttribute('class'))") == ["tg t2", "tg t4", "tg t5"]
          and page.eval_on_selector_all("#sheet-tones .tone-chart text", "els => els.map(e => e.textContent)") == ["bú", "kè", "qi"],
          "不客气 : trois tons attendus, trois syllabes sous la courbe")
    say(page, [{"t": 2}, {"t": 4}, {"t": 0, "at": 1}], seed=15)
    msg = record(page)
    check(msg == "Bien dit !" and states(page) == ["ok", "ok", "ok"], "不客气 bien dit : trois √", (msg, states(page)))
    if scheme == "light":
        shot(page, "tons_trois_clair")
    word_sheet(page, "perso:展览馆")
    check(page.eval_on_selector_all("#sheet-tones .tg", "els => els.map(e => e.getAttribute('class'))") == ["tg t2", "tg t2", "tg t3"],
          "trois 3e tons : les deux premiers dessinés comme des 2es tons")
    say(page, [{"t": 2}, {"t": 2}, {"t": 3}], seed=16)
    msg = record(page)
    check(msg == "Bien dit !", "展览馆 dit 2e + 2e + 3e ton : bien dit", msg)
    say(page, [{"t": 4}, {"t": 2}, {"t": 3}], seed=17)
    msg = record(page)
    li = nb(page.inner_text("#sheet-tones .tone-res li"))
    check(msg == "Pas encore." and states(page)[0] == "ko" and "trois 3e tons de suite" in li, "展览馆 dit avec un 4e ton : ×, la règle des trois 3e tons", (msg, states(page), li))
    # four syllables: 一路平安 yílù píng’ān
    word_sheet(page, "perso:一路平安")
    check(page.eval_on_selector_all("#sheet-tones .tg", "els => els.map(e => e.getAttribute('class'))") == ["tg t2", "tg t4", "tg t2", "tg t1"]
          and page.eval_on_selector_all("#sheet-tones .tone-chart text", "els => els.map(e => e.textContent)") == ["yí", "lù", "píng", "ān"],
          "一路平安 : quatre tons attendus, quatre syllabes sous la courbe")
    say(page, [{"t": 2}, {"t": 4}, {"t": 2}, {"t": 1}], seed=18)
    msg = record(page)
    check(msg == "Bien dit !" and states(page) == ["ok", "ok", "ok", "ok"], "一路平安 bien dit : quatre √", (msg, states(page)))
    if scheme == "light":
        shot(page, "tons_quatre_clair")
    # words without the panel
    for wid in ("perso:中华人民共和国", "hsk1:的"):
        word_sheet(page, wid)
        check(page.query_selector("#sheet-title") and not page.query_selector("#sheet-tones"), "pas de panneau pour %s (ni deux, ni trois, ni quatre syllabes)" % wid)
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
