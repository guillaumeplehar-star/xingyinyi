# -*- coding: utf-8 -*-
"""Les images de l'écriture (HSK 4, une phrase d'après une image et un mot) : des scènes originales, dessinées en SVG.

    py outils\\scenes_ecrit.py                    écrit les images dans exos/ecrit4.json (champ svg de chaque phrase)
    py outils\\scenes_ecrit.py voir <dossier>     les écrit aussi en fichiers .svg, pour les regarder

Mêmes outils que scenes.py (personnes, pièces, objets), avec des personnages plus grands : une image montre une seule chose,
celle du mot. Pour une nouvelle image : une fonction de plus dans SCENES, sous le nom donné après « ## phr » dans le lot
(outils/ecrit.py).
"""
import math
import sys

import scenes
from scenes import (INK, SKIN, circle, clock, cloud, ellipse, head, line, n, path, person, poly, rect, room, text, tree, window)


def at(x, y, inner, s=1.0, rot=0):
    return '<g transform="translate(%s %s)%s%s">%s</g>' % (n(x), n(y), " rotate(%s)" % n(rot) if rot else "", " scale(%s)" % n(s) if s != 1 else "", inner)


def table(x, y, w, h):
    return rect(x + 8, y + 8, 9, h, "#8f6240") + rect(x + w - 17, y + 8, 9, h, "#8f6240") + rect(x, y, w, 10, "#b9855a", 3)


def car(x, y, color, s=1.0):
    g = path("M-58 0 q0 -18 14 -20 l14 -20 q4 -6 12 -6 h34 q8 0 13 6 l15 20 q16 2 16 20 Z", color) + rect(-58, -6, 106, 12, color, 5) + \
        poly([(-24, -24), (-13, -40), (4, -40), (4, -24)], "#d5ecf7") + poly([(9, -24), (9, -40), (25, -40), (36, -24)], "#d5ecf7") + \
        "".join(circle(k, 7, 11, "#333") + circle(k, 7, 4.5, "#aaa") for k in (-32, 26)) + rect(-60, -10, 7, 6, "#f7e3a1", 2) + rect(43, -10, 6, 6, "#d8453b", 2)
    return at(x, y, g, s)


def door(x, y, w, h, color="#9b6b47"):
    return rect(x - 5, y - 5, w + 10, h + 5, "#7c563a", 2) + rect(x, y, w, h, color, 2) + rect(x + 8, y + 10, w - 16, h * .36, "#86593a", 2) + rect(x + 8, y + 20 + h * .4, w - 16, h * .4, "#86593a", 2) + \
        circle(x + w - 9, y + h * .5, 3.4, "#f2c14e")


def bubble(x, y, w, h, tx, ty, inner=""):
    return poly([(x - 9, y + h / 2 - 5), (x + 9, y + h / 2 - 5), (tx, ty)], "#ffffff") + rect(x - w / 2, y - h / 2, w, h, "#ffffff", 14, "#c9c9c9", 1.2) + \
        poly([(x - 8, y + h / 2 - 7), (x + 8, y + h / 2 - 7), (x, y + h / 2 + 1)], "#ffffff") + inner


def thought(x, y, w, h, tx, ty, inner=""):
    return circle(tx, ty, 3.4, "#ffffff", "#c9c9c9", 1) + circle((2 * tx + x) / 3, (2 * ty + y + h / 2) / 3, 5.4, "#ffffff", "#c9c9c9", 1) + \
        rect(x - w / 2, y - h / 2, w, h, "#ffffff", h / 2.2, "#c9c9c9", 1.2) + inner


def drops(pts):
    return "".join(path("M%s %s q-4 6 0 9 q5 -3 0 -9" % (n(x), n(y)), "#6fb7de") for x, y in pts)


def flowers(s=1.0):
    return at(0, 0, line([(-4, -14), (-2, 8)], "#5fa463", 3) + line([(4, -14), (1, 8)], "#5fa463", 3) + circle(-8, -18, 6.5, "#e2574c") + circle(2, -24, 6.5, "#f2b134") + circle(9, -15, 6.5, "#e88fb0") +
              poly([(-11, -8), (11, -8), (4, 16), (-4, 16)], "#f7efe0", "#d8c8a8"), s)


def gift(s=1.0, color="#e2574c"):
    return at(0, 0, rect(-16, -14, 32, 28, color, 2) + rect(-4, -14, 8, 28, "#f7e3a1") + rect(-18, -18, 36, 8, color, 2) + path("M0 -18 Q-13 -30 -13 -18 M0 -18 Q13 -30 13 -18", "none", "#f7e3a1", 4), s)


def suitcase(color="#3f7fb5"):
    return rect(-22, -16, 44, 34, color, 4) + rect(-7, -22, 14, 7, "#555", 2) + line([(-12, -14), (-12, 16)], "#2f6595", 2) + line([(12, -14), (12, 16)], "#2f6595", 2)


def dog(color="#c68b4e", dark="#a36f3a"):
    return ellipse(0, 0, 20, 11, color) + circle(20, -10, 10, color) + ellipse(29, -7, 6, 4, "#d9a56c") + circle(34, -8, 2, INK) + circle(22, -12, 1.6, INK) + \
        ellipse(14, -10, 4, 8, dark) + line([(-18, -4), (-30, -18)], color, 5) + "".join(line([(x, 6), (x, 19)], dark, 5) for x in (-13, -6, 8, 14))


# ---------- scenes ----------
def lifa():
    out = room("#e9f0ee", "#c9b79a", 182) + rect(20, 24, 92, 108, "#cfe4ee", 6, "#8c6f55", 5) + path("M34 112 L62 36 M52 122 L92 40", "none", "#e6f2f7", 5)
    out += rect(14, 138, 104, 9, "#a8754a", 3) + rect(26, 118, 10, 20, "#e2574c", 2) + rect(42, 112, 9, 26, "#7fb37a", 2) + rect(57, 122, 14, 16, "#f2b134", 2)
    out += rect(128, 118, 72, 70, "#7a3f3f", 10) + rect(158, 186, 12, 26, "#777") + rect(140, 208, 48, 8, "#555", 3)
    cape = poly([(-15, -38), (15, -38), (32, 24), (-32, 24)], "#f7f9fa", "#c9d6d2", 1)
    out += person(164, 162, 1.35, "#f7f9fa", style="long", look=0, arms=(None, None), legs=None, front=cape)
    comb = line([(-46, -50), (-58, -60)], "#555", 2.4) + line([(-46, -46), (-60, -50)], "#555", 2.4) + circle(-43, -49, 3, "none", "#555", 2)
    out += person(242, 136, 1.45, "#4f86c6", "#37414f", look=-1, arms=((-8, -20, -30, -32), (-24, -34, -42, -46)), front=comb)
    return out


def paidui():
    out = rect(0, 0, 320, 220, "#f5ead7") + rect(0, 184, 320, 36, "#cdbb9d") + rect(0, 20, 124, 168, "#e2b36f", 4) + rect(0, 16, 130, 22, "#c9653f", 3)
    out += "".join(poly([(k * 26, 38), (k * 26 + 26, 38), (k * 26 + 13, 54)], "#ffffff" if k % 2 else "#d8453b") for k in range(5)) + text(62, 34, "面包店", 15, "#ffffff")
    out += rect(10, 62, 96, 60, "#fff6e3", 3) + "".join(ellipse(26 + k * 20, 112, 9, 7, "#c98a4b") + path("M%s 110 l5 4" % n(22 + k * 20), "none", "#9c6530", 1.4) for k in range(4))
    out += person(58, 128, 1.05, "#ffffff", hair="#4a322a", look=1, arms=((-16, -20, -10, -6), (20, -20, 32, -18)), legs=None, hold=poly([(-9, -32), (9, -32), (11, 6), (-11, 6)], "#e88fb0"))
    out += rect(0, 122, 124, 66, "#b9855a", 3) + rect(0, 118, 128, 9, "#e8dcc8", 2)
    out += person(148, 144, 1.1, "#4f86c6", "#3b4a63", look=-1, arms=((-14, -18, -18, -2), (10, -18, 8, -2)))
    out += person(192, 144, 1.06, "#c96a8b", "#6b4a63", style="long", look=-1, skirt="#6b4a63", arms=((-14, -18, -12, -2), (14, -18, 14, -2)))
    out += person(236, 146, 1.12, "#7fb37a", "#4a4a4a", hair="#5a4632", look=-1, mood="tired", arms=((-14, -18, -8, -6), (14, -18, 8, -6)))
    out += person(282, 146, 1.06, "#e9c46a", "#37414f", style="bun", look=-1, arms=((-14, -18, -16, -2), (16, -26, 10, -40)), front=rect(6, -52, 8, 14, "#2b303b", 2))
    return out


def duche():
    out = rect(0, 0, 320, 78, "#cfe6f3") + "".join(rect(x, y, w, 80 - y, c) for x, y, w, c in ((8, 26, 44, "#b9c3cc"), (58, 8, 36, "#a7b4bf"), (100, 34, 54, "#c3ccd3"), (166, 14, 40, "#aebac4"), (212, 30, 56, "#bcc6ce"), (274, 10, 40, "#a7b4bf")))
    out += "".join(rect(x, y, 6, 7, "#e8f1f6") for x in (64, 78, 172, 188, 280, 296) for y in (18, 34, 50))
    out += rect(0, 78, 320, 142, "#8f979d") + "".join(rect(k * 64 + 8, 146, 34, 4, "#ffffff") for k in range(5))
    out += rect(286, 34, 5, 60, "#555") + rect(278, 14, 21, 44, "#333", 4) + circle(288.5, 23, 5.5, "#e2453b") + circle(288.5, 36, 5.5, "#5b4a22") + circle(288.5, 49, 5.5, "#27472e")
    for k, c in enumerate(("#e2574c", "#f2f2f2", "#4f86c6", "#f2b134")):
        out += car(36 + k * 84, 128, c, .68)
    for k, c in enumerate(("#7fb37a", "#b98fc4", "#37414f")):
        out += car(56 + k * 112, 192, c, .98)
    out += head(50, 160, 9, "#2f2a28", "short", -1, "sad") + head(163, 160, 9, "#4a322a", "short", -1, "sad") + head(274, 160, 9, "#2f2a28", "short", -1, "tired")
    return out


def jiayouzhan():
    out = rect(0, 0, 320, 220, "#cfe6f3") + rect(0, 170, 320, 50, "#a9b0b4") + cloud(46, 30, 1) + cloud(150, 60, .7)
    out += rect(96, 26, 224, 26, "#d8453b", 4) + rect(96, 52, 224, 5, "#f7f9fa") + text(206, 45, "加油站", 18, "#ffffff") + rect(120, 54, 10, 120, "#c9ced2") + rect(298, 54, 10, 120, "#c9ced2")
    out += rect(262, 92, 36, 84, "#f2b134", 4) + rect(268, 100, 24, 20, "#2b303b", 2) + text(280, 115, "95", 12, "#9fd08a") + rect(268, 128, 24, 26, "#ffffff", 2)
    out += car(98, 184, "#4f86c6", 1.35)
    out += person(224, 142, 1.22, "#e2574c", "#37414f", style="cap", look=-1, arms=((14, -20, 22, -10), (-22, -18, -38, 2)), front=line([(-38, 2), (-50, 6)], "#333", 5))
    out += path("M262 130 Q236 178 204 176 Q186 174 172 152", "none", "#333", 3.2)
    return out


def dazhen():
    out = room("#e7f2ee", "#c9d6d2", 184) + rect(24, 22, 40, 40, "#ffffff", 4, "#b9c9c4") + rect(39, 28, 10, 28, "#d8453b") + rect(30, 37, 28, 10, "#d8453b") + window(236, 20, 64, 54)
    out += rect(34, 150, 108, 12, "#8fb8d8", 4) + rect(42, 162, 8, 46, "#8a9a95") + rect(126, 162, 8, 46, "#8a9a95")
    tears = drops([(-12, -54), (10, -54)])
    out += person(92, 152, 1.15, "#f2b134", "#6b4a63", style="bun", hair="#3a2a22", look=0, mood="open", arms=((-18, -22, -20, -6), (22, -24, 34, -18)), legs=((-6, 14, -8, 32), (8, 14, 10, 32)), front=tears)
    coat = poly([(-13, -36), (13, -36), (17, 26), (-17, 26)], "#ffffff", "#c9d6d2", 1) + line([(0, -34), (0, 26)], "#c9d6d2", 1.2)
    cap = poly([(-11, -74), (11, -74), (8, -84), (-8, -84)], "#ffffff", "#b9c9c4", 1) + rect(-2, -82, 4, 7, "#d8453b") + rect(-4, -80, 8, 3, "#d8453b")
    syr = line([(-62, -16), (-52, -18)], "#777", 1.4) + rect(-52, -23, 22, 8, "#eef7fb", 2, "#7fa7bd") + line([(-30, -19), (-22, -19)], "#555", 2.6)
    out += person(206, 142, 1.42, "#f4f7f6", "#e3ebe8", style="bun", look=-1, arms=((-16, -28, -34, -28), (-12, -14, -28, -18)), hold=coat, front=cap + syr)
    return out


def kesou():
    out = room("#f3efe4", "#cfc0a8", 180) + window(26, 22, 78, 66, "#c3ccd3")
    out += rect(206, 112, 104, 78, "#8fa7b5", 10) + rect(196, 128, 22, 66, "#7c95a4", 8) + rect(298, 128, 22, 66, "#7c95a4", 8)
    scarf = rect(-14, -46, 28, 11, "#d8453b", 5) + rect(5, -40, 9, 26, "#c23a31", 3)
    out += person(160, 146, 1.5, "#5f7f9c", "#37414f", look=-1, mood="open", lean=-8, arms=((-14, -18, -20, -4), (16, -26, -18, -44)), front=scarf + circle(-18, -47, 5, SKIN))
    for a, b, c, d in ((116, 72, 98, 64), (114, 82, 92, 82), (116, 92, 98, 100)):
        out += line([(a, b), (c, d)], "#8e8e8e", 3)
    out += table(24, 152, 72, 46) + rect(38, 130, 15, 22, "#ffffff", 3) + path("M53 134 q8 5 0 11", "none", "#ffffff", 2.4) + rect(62, 136, 10, 16, "#e88f4e", 2) + rect(64, 131, 6, 6, "#ffffff", 1) + ellipse(82, 150, 7, 3, "#f4f4f4")
    return out


def gangqin():
    out = room("#efe3ef", "#b98a63", 176) + window(22, 20, 66, 66) + rect(124, 22, 46, 36, "#fffdf6", 2, "#b08a5a", 4) + path("M134 46 q10 -22 22 -2", "none", "#7fa7bd", 3)
    out += rect(190, 70, 118, 52, "#2b2b2f", 4) + rect(182, 118, 132, 16, "#1f1f22", 3) + rect(190, 134, 10, 66, "#2b2b2f") + rect(300, 134, 10, 66, "#2b2b2f") + rect(176, 112, 120, 8, "#ffffff")
    out += "".join(rect(180 + k * 9.5, 112, 4, 5, "#2b2b2f") for k in range(12)) + rect(216, 76, 44, 30, "#fffdf6", 1) + "".join(line([(220, 84 + k * 6), (256, 84 + k * 6)], "#777", 1) for k in range(4))
    out += rect(108, 154, 60, 9, "#7c563a", 3) + rect(114, 162, 7, 44, "#6b4a30") + rect(154, 162, 7, 44, "#6b4a30")
    out += person(138, 150, 1.34, "#e2574c", "#3b4a63", style="long", hair="#3a2a22", look=1, arms=((16, -16, 30, -20), (20, -20, 38, -24)), legs=((20, 6, 22, 40), (24, 8, 28, 42)), skirt="#c2463c")
    for x, y in ((206, 46), (240, 34), (276, 50)):
        out += ellipse(x, y, 5, 4, INK) + line([(x + 5, y), (x + 5, y - 18), (x + 12, y - 14)], INK, 2)
    return out


def ca():
    out = room("#f3efe4", "#cfc0a8", 188) + window(120, 18, 176, 132)
    out += tree(258, 146, .9) + cloud(168, 50, .8) + rect(205, 18, 4, 132, "#8c6f55") + rect(120, 82, 176, 4, "#8c6f55")
    out += path("M214 44 q20 -14 34 4 M220 58 q16 -10 30 2", "none", "#ffffff", 4)
    out += person(132, 148, 1.42, "#7fb37a", "#3b4a63", style="bun", look=1, arms=((-16, -18, -14, 0), (26, -48, 44, -62)), front=rect(38, -72, 18, 14, "#f2c14e", 4))
    out += poly([(28, 168), (74, 168), (68, 206), (34, 206)], "#4f86c6") + ellipse(51, 168, 23, 5, "#bfe0f2") + path("M28 168 Q51 138 74 168", "none", "#777", 2)
    out += drops([(222, 94), (236, 104), (230, 120)])
    return out


def qiao():
    out = rect(0, 0, 320, 220, "#e8dcc8") + rect(0, 190, 320, 30, "#b7a58a") + door(186, 34, 96, 158) + rect(214, 56, 40, 18, "#f7efe0", 2) + text(234, 70, "302", 13)
    out += rect(192, 192, 86, 10, "#8f7d62", 2)
    out += person(128, 146, 1.5, "#4f86c6", "#37414f", look=1, mood="smile", arms=((-16, -18, -16, 0), (22, -34, 40, -46)), front=circle(40, -46, 5.4, SKIN))
    for k in range(3):
        out += line([(196 + k * 3, 66 + k * 12), (206 + k * 4, 60 + k * 14)], "#f2c14e", 3)
    out += at(96, 150, rect(-12, -10, 24, 24, "#f2b134", 2) + path("M-6 -10 q6 -12 12 0", "none", "#a8754a", 2.4))
    return out


def bao():
    out = rect(0, 0, 320, 160, "#cfe9f5") + rect(0, 152, 320, 68, "#a5d18b") + cloud(60, 34, 1.1) + cloud(256, 44, .9) + tree(44, 164, 1.2) + tree(286, 160, 1)
    out += person(146, 144, 1.5, "#4b7f6b", "#3b4a63", look=1, arms=((-18, -20, 10, -10), (26, -24, 24, -10)),
                  hold=at(32, -30, person(0, 0, .66, "#e2574c", "#f2b134", style="bun", hair="#4a322a", look=-1, mood="smile", arms=((-16, -28, -30, -24), (16, -26, 20, -14)), legs=((-5, 14, -14, 26), (8, 14, 6, 28)))))
    out += "".join(circle(x, y, 3.4, c) for x, y, c in ((96, 190, "#f2b134"), (112, 200, "#e88fb0"), (228, 196, "#ffffff"), (244, 186, "#f2b134"), (70, 204, "#ffffff")))
    return out


def shoushi():
    out = room("#e6ebf5", "#c9ab85", 168) + window(24, 18, 62, 54) + rect(216, 110, 100, 22, "#ffffff", 5) + rect(206, 124, 114, 40, "#8fb8d8", 5) + rect(300, 92, 16, 90, "#8a6240", 3)
    out += path("M214 128 q20 -18 44 -4 q26 -14 48 6", "#e88fb0") + rect(226, 112, 30, 12, "#f2b134", 4)
    out += person(136, 132, 1.36, "#f2b134", "#3b4a63", style="long", look=1, mood="worried", lean=10, arms=((4, -14, 20, 4), (28, -14, 34, 6)), legs=((-10, 20, -14, 44), (12, 20, 12, 44)),
                  front=path("M20 2 q10 -8 22 2 l4 14 q-16 6 -30 0 Z", "#4f86c6"))
    out += rect(30, 176, 34, 10, "#e2574c", 2) + rect(36, 168, 30, 9, "#7fb37a", 2) + at(94, 196, path("M-18 6 q-4 -16 14 -14 q20 -2 20 12 Z", "#7b6bb0")) + at(196, 196, path("M-16 4 l6 -12 h20 l6 12 Z", "#d98a5b"))
    out += circle(256, 196, 11, "#ffffff", INK, 1.4) + poly([(256, 190), (262, 195), (259, 202), (253, 202), (250, 195)], INK) + rect(282, 186, 26, 18, "#f7efe0", 1, "#b9b2a6") + line([(150, 204), (168, 198)], "#4a322a", 3) + rect(40, 198, 22, 14, "#f2c14e", 1)
    return out


def reng():
    out = rect(0, 0, 320, 160, "#cfe6f3") + rect(0, 158, 320, 62, "#d5d2c9") + tree(40, 162, 1.2) + cloud(130, 34, 1) + rect(0, 152, 320, 9, "#9fce84")
    out += poly([(214, 118), (282, 118), (274, 206), (222, 206)], "#4b9b6a") + rect(208, 108, 80, 13, "#3d8258", 4) + rect(226, 112, 44, 6, "#20402c", 3) + path("M248 144 l10 16 h-20 Z", "none", "#ffffff", 3) + text(248, 190, "垃圾", 15, "#ffffff")
    out += person(128, 146, 1.46, "#e2574c", "#3b4a63", look=1, arms=((-16, -18, -18, 0), (26, -28, 44, -40)))
    bottle = rect(-5, -16, 10, 24, "#a9d8ea", 3, "#6fa7c0", 1) + rect(-3, -22, 6, 7, "#4f86c6", 1)
    out += at(222, 78, bottle, 1.1, 55) + path("M196 86 q10 -12 18 -8", "none", "#8a8a8a", 2)
    return out


def yaoshi():
    out = rect(0, 0, 320, 220, "#e8dcc8") + rect(0, 190, 320, 30, "#b7a58a") + door(206, 34, 92, 158, "#5f7f9c") + window(24, 30, 60, 52, night=True)
    key = circle(0, 0, 7, "none", "#d8a52c", 4) + line([(7, 0), (26, 0), (26, 6)], "#d8a52c", 4) + line([(19, 0), (19, 5)], "#d8a52c", 4)
    out += person(152, 146, 1.46, "#7a6b8f", "#37414f", look=1, mood="worried", arms=((-20, -20, -12, -2), (20, -20, 13, -2)), front=rect(-18, -4, 10, 9, "#2f3744", 2) + rect(9, -4, 10, 9, "#2f3744", 2))
    out += thought(82, 118, 76, 44, 124, 78, at(70, 118, key, 1.1)) + text(106, 127, "?", 24, "#d8453b")
    out += at(110, 196, rect(-20, -14, 40, 26, "#6b4c35", 4) + rect(-7, -20, 14, 7, "#523a28", 2))
    return out


def ditu():
    out = rect(0, 0, 320, 220, "#cfe6f3") + "".join(rect(x, y, w, 150 - y, c) for x, y, w, c in ((0, 40, 62, "#d9bfa0"), (66, 16, 52, "#c9a98a"), (230, 30, 46, "#cdb394"), (280, 52, 40, "#d9bfa0")))
    out += "".join(rect(x, y, 9, 12, "#f2ead9") for x in (10, 30, 78, 98, 240, 256, 290) for y in (64, 90, 116)) + rect(0, 150, 320, 70, "#b9b6ae") + poly([(140, 150), (182, 150), (230, 220), (90, 220)], "#9d9a93")
    out += rect(276, 78, 5, 100, "#6b6b6b") + poly([(246, 84), (286, 84), (296, 92), (286, 100), (246, 100)], "#3f7fb5") + poly([(312, 106), (272, 106), (262, 114), (272, 122), (312, 122)], "#4b9b6a")
    out += person(206, 148, 1.36, "#e9c46a", "#4a5d7a", style="long", look=-1, mood="worried", arms=((14, -20, 18, -2), (-22, -22, -36, -22)), front=rect(8, -36, 15, 28, "#b5573f", 5))
    out += person(114, 146, 1.42, "#5b7f52", "#37414f", look=1, mood="worried", arms=((10, -18, 28, -20), (-12, -18, 6, -14)), hold="")
    m = poly([(-30, -18), (-10, -12), (10, -18), (30, -12), (30, 18), (10, 12), (-10, 18), (-30, 12)], "#f7f1da", "#b9a878", 1.4) + line([(-24, 4), (-8, -4), (6, 6), (24, -4)], "#d8453b", 2) + line([(-10, -12), (-10, 18)], "#d8c8a0", 1.2) + line([(10, -18), (10, 12)], "#d8c8a0", 1.2) + path("M-26 -8 q12 8 20 -2", "none", "#6fb7de", 3)
    out += at(152, 116, m) + text(160, 46, "?", 34, "#d8453b")
    return out


def jingzi():
    out = room("#f4e6ea", "#c9a78a", 186) + rect(206, 26, 92, 164, "#dcebf2", 8, "#b08a5a", 6) + path("M220 70 L250 34 M222 110 L280 38", "none", "#eef6fa", 5)
    out += person(252, 148, 1.2, "#e88fb0", "#f3c9a5", style="long", look=-1, skirt="#c2506f", arms=((-18, -20, -22, 0), (18, -20, 22, 0)), shoes="#8a3a4f")
    out += person(120, 146, 1.46, "#e88fb0", "#f3c9a5", style="long", look=1, skirt="#c2506f", arms=((-20, -18, -24, 2), (20, -18, 24, 2)), shoes="#8a3a4f")
    out += line([(20, 60), (84, 60)], "#8a6240", 4) + "".join(path("M%s 60 v6 l-11 8 v%s h22 v-%s l-11 -8" % (x, h, h), c) for x, h, c in ((36, 46, "#4f86c6"), (62, 56, "#7fb37a"))) + line([(22, 60), (22, 200)], "#8a6240", 4) + line([(82, 60), (82, 200)], "#8a6240", 4)
    return out


def biye():
    out = rect(0, 0, 320, 160, "#bfe3f5") + rect(0, 156, 320, 64, "#9fce84") + cloud(40, 28, .9) + cloud(286, 34, .8) + rect(70, 30, 180, 128, "#e6d3b8", 2) + poly([(60, 32), (160, 0), (260, 32)], "#b5573f")
    out += "".join(rect(x, 60, 18, 26, "#8fb8d8", 2) for x in (84, 112, 190, 218)) + rect(142, 92, 36, 66, "#7c563a", 2) + text(160, 24, "大学", 16, "#ffffff")
    cap = poly([(-18, -74), (0, -81), (18, -74), (0, -67)], "#1f2430") + line([(12, -74), (14, -62)], "#f2c14e", 2)
    gown = poly([(-14, -38), (14, -38), (19, 26), (-19, 26)], "#1f2430") + poly([(-5, -38), (5, -38), (0, -22)], "#d8453b")
    out += person(86, 148, 1.3, "#1f2430", "#3b4a63", look=1, arms=((-16, -20, -18, -4), (24, -46, 34, -62)), hold=gown, front=cap + at(36, -68, rect(-3, -13, 7, 26, "#fffdf6", 2, "#d8c8a0", 1)))
    out += person(162, 150, 1.34, "#1f2430", "#3b4a63", style="long", look=0, arms=((-20, -20, -12, -16), (20, -20, 12, -16)), hold=gown, front=cap + at(0, -10, flowers(.8)))
    out += person(236, 148, 1.3, "#1f2430", "#3b4a63", look=-1, mood="smile", arms=((-24, -46, -34, -62), (18, -20, 20, -4)), hold=gown, front=cap)
    return out


def mianshi():
    out = room("#e7ecf2", "#b9a98f", 184) + window(120, 18, 90, 58) + rect(20, 22, 60, 44, "#ffffff", 3, "#8fa0aa", 2) + line([(28, 54), (44, 40), (56, 48), (72, 30)], "#4f86c6", 2.4)
    out += person(74, 150, 1.36, "#2f3744", "#2f3744", look=1, mood="smile", arms=((4, -14, 26, -8), (22, -18, 36, -10)), legs=((20, 4, 24, 38), (24, 8, 32, 40)), front=poly([(-4, -40), (6, -40), (3, -10), (-1, -10)], "#ffffff") + poly([(0, -38), (4, -38), (3, -18)], "#d8453b"))
    out += rect(46, 156, 52, 8, "#7c563a", 3) + rect(50, 164, 7, 44, "#6b4a30") + rect(88, 164, 7, 44, "#6b4a30") + rect(42, 104, 8, 60, "#7c563a", 3)
    out += person(220, 146, 1.2, "#4a6fa5", "#39414d", hair="#5a5a5a", look=-1, mood="open", arms=((-16, -18, -20, -4), (8, -18, -8, -4)), legs=None)
    out += person(278, 146, 1.16, "#c96a8b", "#6b4a63", style="bun", look=-1, arms=((-16, -18, -18, -4), (12, -18, 2, -4)), legs=None)
    out += rect(168, 146, 150, 11, "#a8754a", 3) + rect(174, 157, 138, 52, "#946540", 2) + rect(196, 138, 26, 9, "#fffdf6", 1, "#b9b2a6", 1) + rect(252, 138, 24, 9, "#fffdf6", 1, "#b9b2a6", 1) + rect(232, 134, 8, 13, "#bfe0f2", 2)
    return out


def tuichi():
    out = rect(0, 0, 320, 220, "#dfe6ea") + rect(0, 186, 320, 34, "#b9b2a6") + rect(20, 78, 280, 70, "#bfe0f2") + "".join(rect(x, 78, 5, 70, "#95a6b1") for x in (20, 110, 204, 296))
    out += path("M96 128 q50 -20 116 -10 q14 3 16 10 q-6 6 -24 6 h-100 q-12 0 -8 -6 Z", "#f7f9fa") + poly([(206, 118), (228, 92), (238, 92), (230, 122)], "#d8453b") + poly([(140, 128), (186, 146), (200, 146), (176, 126)], "#c9d3da")
    out += rect(46, 10, 228, 58, "#22303a", 4) + text(104, 34, "北京", 15, "#9fd08a") + text(162, 34, "14:30", 15, "#f7f9fa") + text(232, 34, "推迟", 17, "#f2604f") + text(104, 58, "上海", 15, "#9fd08a") + text(162, 58, "15:10", 15, "#f7f9fa") + text(232, 58, "推迟", 17, "#f2604f")
    out += rect(172, 168, 132, 9, "#4a6fa5", 3) + rect(172, 136, 132, 24, "#5b83bb", 5) + rect(182, 177, 6, 30, "#777") + rect(288, 177, 6, 30, "#777")
    out += person(216, 164, 1.2, "#7a6b8f", "#37414f", look=-1, mood="tired", arms=((-18, -18, -8, -6), (18, -24, 10, -46)), legs=((-16, 4, -20, 36), (6, 6, 2, 36)))
    out += at(272, 188, suitcase("#e2574c")) + person(64, 156, 1.14, "#e9c46a", "#4a5d7a", style="long", look=1, mood="sad", arms=((-16, -18, -18, 0), (18, -18, 18, 2)), skirt="#8a5a83") + at(104, 192, suitcase())
    return out


def xingli():
    out = rect(0, 0, 320, 220, "#efe6d8")
    for k in range(7):
        out += rect(96 + k * 34, 196 - k * 24, 320, 30 + k * 24, "#c9b79a" if k % 2 else "#d6c6aa")
    out += rect(0, 196, 320, 24, "#b7a58a") + line([(120, 110), (300, -14)], "#8a6240", 5) + "".join(line([(140 + k * 40, 98 - k * 28), (140 + k * 40, 150 - k * 28)], "#8a6240", 3) for k in range(4))
    out += person(148, 130, 1.4, "#e2574c", "#3b4a63", style="long", look=1, mood="worried", lean=12, arms=((-10, -14, -22, 8), (4, -14, -16, 10)), legs=((-10, 22, -16, 46), (20, 10, 22, 30)), front=drops([(-6, -70), (30, -66)]))
    out += at(106, 168, rect(-28, -24, 56, 50, "#3f7fb5", 5) + rect(-9, -31, 18, 8, "#555", 2) + line([(-15, -22), (-15, 24)], "#2f6595", 2.4) + line([(15, -22), (15, 24)], "#2f6595", 2.4) + circle(-18, 29, 4, "#333") + circle(18, 29, 4, "#333"), 1.15, -14)
    out += line([(54, 128), (66, 142)], "#8e8e8e", 2.4) + line([(48, 146), (62, 152)], "#8e8e8e", 2.4)
    return out


def kun():
    out = room("#efeadd", "#c9ab85", 186) + rect(100, 12, 200, 82, "#2f5d4b", 3, "#8a6240", 5) + text(248, 46, "汉语", 22, "#f4f7f2")
    out += person(266, 138, 1.05, "#7a6b8f", "#37414f", style="bun", look=-1, mood="open", arms=((-20, -38, -32, -52), (14, -18, 10, -2)))
    out += person(118, 152, 1.3, "#4f86c6", "#3b4a63", look=1, mood="tired", lean=20, arms=((-6, -16, 12, -8), (34, -18, 40, -42)), legs=None)
    out += rect(64, 152, 150, 11, "#b9855a", 3) + rect(74, 163, 9, 48, "#8f6240") + rect(196, 163, 9, 48, "#8f6240") + poly([(120, 150), (146, 146), (172, 150), (146, 153)], "#fffdf6", "#b9b2a6", 1)
    out += text(178, 74, "Z", 20, "#f7f9fa") + text(192, 56, "Z", 15, "#f7f9fa") + text(203, 42, "z", 12, "#f7f9fa")
    return out


def haixiu():
    out = room("#f6ead7", "#d9b48b", 182) + window(20, 20, 62, 54) + door(250, 40, 64, 144)
    out += person(116, 170, .86, "#f2b134", "#3b4a63", hair="#3a2a22", look=1, mood="smile", arms=((-14, -24, -10, -54), (16, -24, 24, -20)), front=ellipse(-5, -54, 4, 2.6, "#eb8f7e") + ellipse(14, -54, 4, 2.6, "#eb8f7e"))
    out += person(152, 144, 1.28, "#c96a8b", "#6b4a63", style="long", look=1, skirt="#6b4a63", arms=((-14, -18, -18, 2), (18, -20, 26, -8)))
    out += person(232, 146, 1.36, "#5b86b5", "#37414f", style="bun", look=-1, arms=((-22, -26, -32, -38), (16, -18, 18, 0)), front=at(18, 6, rect(-10, -4, 20, 20, "#f7efe0", 2) + path("M-5 -4 q5 -10 10 0", "none", "#a8754a", 2)))
    return out


def chijing():
    out = room("#e6ebf5", "#c9ab85", 180) + window(24, 18, 62, 54) + clock(284, 42, 20, 3, 20)
    out += person(136, 160, 1.46, "#e88fb0", "#6b4a63", style="long", look=1, mood="open", arms=((-24, -38, -18, -56), (26, -36, 20, -54)), legs=None, front=ellipse(-14, -56, 4, 5, SKIN))
    out += table(72, 158, 224, 46)
    cat = ellipse(0, 4, 18, 13, "#e9a15a") + circle(0, -14, 14, "#e9a15a") + poly([(-13, -20), (-11, -34), (-2, -26)], "#e9a15a") + poly([(13, -20), (11, -34), (2, -26)], "#e9a15a") + circle(-5, -15, 2, INK) + circle(5, -15, 2, INK) + poly([(-2, -10), (2, -10), (0, -8)], "#c2506f") + \
        line([(-7, -8), (-18, -10)], "#8a5a30", 1) + line([(7, -8), (18, -10)], "#8a5a30", 1)
    out += at(222, 132, cat) + poly([(188, 126), (256, 126), (250, 160), (194, 160)], "#4f86c6") + rect(216, 126, 12, 34, "#f7e3a1") + at(276, 148, poly([(-30, -4), (6, -12), (10, -4), (-26, 6)], "#4f86c6"))
    out += text(190, 70, "!", 30, "#d8453b") + text(206, 76, "?", 26, "#d8453b")
    return out


def shangxin():
    out = rect(0, 0, 320, 160, "#cfe9f5") + rect(0, 158, 320, 62, "#d8cfbd") + tree(40, 162, 1.1) + cloud(120, 30, .9) + rect(222, 60, 92, 100, "#f7d9e1", 3) + "".join(poly([(218 + k * 25, 60), (243 + k * 25, 60), (230 + k * 25, 76)], "#e2574c" if k % 2 else "#ffffff") for k in range(4)) + text(268, 104, "冰激凌", 18, "#c2506f")
    out += person(130, 146, 1.46, "#f2b134", "#e88fb0", style="bun", hair="#4a322a", look=0, mood="open", skirt="#e2574c", arms=((-22, -26, -10, -50), (22, -26, 10, -50)), front=drops([(-14, -52), (10, -52), (-17, -44), (13, -43)]))
    out += poly([(186, 186), (206, 182), (212, 206)], "#d9a860", "#b5803c", 1.2) + path("M176 206 q-6 -18 12 -18 q18 2 18 14 q8 6 -6 8 q-18 4 -24 -4 Z", "#f7a9bd") + circle(182, 196, 2, "#ffffff")
    return out


def jidong():
    out = room("#e7ecf2", "#b9a98f", 178) + rect(186, 22, 118, 78, "#1f2430", 5) + rect(192, 28, 106, 66, "#5fae6a", 2) + line([(245, 28), (245, 94)], "#ffffff", 1.6) + circle(245, 61, 13, "none", "#ffffff", 1.6) + rect(192, 48, 12, 26, "none", 0, "#ffffff", 1.4) + circle(204, 60, 3, "#ffffff") + rect(228, 30, 34, 11, "#22303a", 2) + text(245, 39, "2 : 1", 8, "#ffffff")
    out += rect(192, 104, 106, 8, "#8a6240", 2) + rect(200, 112, 90, 50, "#a8754a", 3)
    out += rect(8, 146, 104, 46, "#8fa7b5", 8) + rect(4, 128, 20, 64, "#7c95a4", 8)
    out += person(120, 132, 1.38, "#d8453b", "#3b4a63", look=1, mood="open", arms=((-26, -54, -20, -82), (26, -54, 32, -82)), legs=((-16, 18, -22, 40), (16, 16, 24, 36)), front=text(0, -16, "9", 18, "#ffffff"))
    out += line([(88, 204), (98, 196)], "#8e8e8e", 2.4) + line([(124, 208), (124, 198)], "#8e8e8e", 2.4) + line([(160, 204), (150, 196)], "#8e8e8e", 2.4)
    out += person(48, 150, 1.12, "#4f86c6", "#37414f", look=1, mood="open", arms=((-18, -44, -16, -62), (22, -40, 30, -54)), legs=((16, 6, 20, 36), (18, 8, 26, 38)))
    return out


def la():
    out = room("#f0e0cc", "#b98a63", 176) + window(20, 20, 60, 54) + ellipse(246, 34, 16, 13, "#d8453b") + line([(246, 0), (246, 22)], "#7c563a", 2)
    out += person(152, 146, 1.5, "#5aa7a7", "#39414d", look=0, mood="open", arms=((-24, -22, -14, -52), (20, -18, 26, -2)), legs=None, hair="#2f2a28",
                  front=ellipse(-11, -55, 4.4, 2.8, "#e2574c") + ellipse(11, -55, 4.4, 2.8, "#e2574c") + drops([(-16, -72), (14, -74), (19, -62)]))
    out += rect(50, 152, 230, 12, "#a8754a", 4) + rect(62, 164, 10, 46, "#8f6240") + rect(258, 164, 10, 46, "#8f6240")
    out += path("M118 130 h72 q-4 24 -22 24 h-28 q-18 0 -22 -24 Z", "#f7f9fa", "#c9d6d2", 1) + ellipse(154, 131, 36, 7, "#d8352b") + "".join(path("M%s 130 q4 4 10 -1" % x, "none", "#f7d27a", 2) for x in (128, 142, 158, 172)) + "".join(path("M%s %s q8 -5 13 2" % (x, y), "none", "#8f1f17", 3) for x, y in ((136, 127), (166, 127)))
    out += line([(196, 134), (236, 112)], "#8f6240", 2.4) + line([(198, 138), (240, 118)], "#8f6240", 2.4) + rect(226, 126, 16, 27, "#dff0f7", 2, "#9cc0d0") + rect(227, 134, 14, 18, "#bfe0f2")
    for dx in (-18, 0, 18):
        out += path("M%s 64 q-5 -9 0 -16 q6 8 0 16" % n(196 + dx * .7), "#f59a2e")
    return out


def ganbei():
    out = room("#f2e2d0", "#a8754a", 182) + window(26, 18, 70, 56, night=True) + line([(120, 14), (200, 24), (300, 12)], "#8a8a8a", 1) + "".join(poly([(x, y), (x + 16, y + 1), (x + 8, y + 15)], c) for x, y, c in ((132, 16, "#e2574c"), (160, 20, "#f2b134"), (192, 23, "#4f86c6"), (226, 21, "#7fb37a"), (260, 17, "#b98fc4")))
    glass = lambda c: path("M-7 -12 h14 l-2 12 q-5 4 -10 0 Z", "#eef7fb", "#8fb0bf", 1) + path("M-6 -7 h12 l-1.5 7 q-4.5 3 -9 0 Z", c) + line([(0, 3), (0, 12)], "#8fb0bf", 1.6) + line([(-5, 12), (5, 12)], "#8fb0bf", 2)
    out += person(64, 160, 1.34, "#4f86c6", "#3b4a63", look=1, mood="open", arms=((-16, -18, -14, 0), (34, -50, 56, -68)), legs=None)
    out += person(264, 160, 1.34, "#e9c46a", "#37414f", hair="#5a4632", look=-1, arms=((-34, -50, -56, -68), (16, -18, 14, 0)), legs=None)
    out += person(124, 156, 1.2, "#e88fb0", "#6b4a63", style="long", look=1, arms=((-16, -18, -18, -2), (22, -50, 26, -72)), legs=None)
    out += person(204, 156, 1.2, "#7fb37a", "#4a4a4a", style="bun", look=-1, mood="open", arms=((-22, -50, -26, -72), (16, -18, 18, -2)), legs=None)
    out += at(141, 62, glass("#d8453b"), 1.15, 12) + at(156, 58, glass("#f2b134"), 1.15, 6) + at(172, 58, glass("#d8453b"), 1.15, -6) + at(187, 62, glass("#f2b134"), 1.15, -12)
    out += line([(164, 38), (164, 28)], "#f2b134", 2.6) + line([(146, 42), (140, 34)], "#f2b134", 2.6) + line([(182, 42), (188, 34)], "#f2b134", 2.6)
    out += rect(20, 162, 290, 13, "#8f6240", 4) + ellipse(110, 160, 28, 6, "#ffffff") + ellipse(110, 157, 18, 5, "#e9a15a") + ellipse(212, 160, 28, 6, "#ffffff") + ellipse(212, 157, 18, 5, "#7fb37a")
    return out


def sanbu():
    out = rect(0, 0, 320, 150, "#f9d9a8") + circle(250, 98, 26, "#f59a4e") + rect(0, 138, 320, 82, "#9fce84") + tree(36, 150, 1.3) + tree(296, 150, 1.1) + cloud(120, 30, 1, "#fdeccb")
    out += path("M0 186 Q160 164 320 182 L320 212 Q160 196 0 218 Z", "#e8d9b5")
    out += person(120, 146, 1.34, "#7a6b8f", "#5a5f69", style="bald", look=1, arms=((-16, -18, -16, 0), (16, -18, 20, 0)), legs=((-10, 22, -16, 45), (10, 22, 12, 46)), shoes="#333")
    out += person(176, 148, 1.26, "#c96a8b", "#6b4a63", hair="#b9b9b9", style="bun", look=1, skirt="#8a5a83", arms=((-14, -18, -20, 0), (18, -18, 26, -2)))
    out += line([(210, 146), (236, 172)], "#8a5a3a", 2) + at(252, 184, dog(), .9)
    return out


def pingpang():
    out = room("#e6f0ea", "#c9ab85", 170) + rect(112, 18, 96, 30, "#4b9b6a", 3) + text(160, 39, "体育馆", 17, "#ffffff")
    bat = lambda c: circle(0, -9, 9, c) + line([(0, 0), (0, 9)], "#a8754a", 4)
    out += person(48, 144, 1.34, "#d8453b", "#3b4a63", look=1, lean=6, arms=((-18, -20, -8, -6), (24, -24, 38, -32)), legs=((-12, 20, -20, 44), (12, 20, 16, 44)), front=at(40, -34, bat("#d8453b"), 1, 30))
    out += person(272, 144, 1.34, "#4f86c6", "#37414f", look=-1, mood="open", lean=-6, arms=((18, -20, 8, -6), (-24, -24, -38, -32)), legs=((12, 20, 20, 44), (-12, 20, -16, 44)), front=at(-40, -34, bat("#2b2b2f"), 1, -30))
    out += poly([(82, 138), (238, 138), (256, 152), (64, 152)], "#2f7fb5") + line([(64, 152), (256, 152)], "#ffffff", 2.4) + line([(160, 138), (160, 152)], "#ffffff", 1.6) + rect(156, 122, 7, 24, "#e9eef0", 1, "#8fa0aa", 1) + rect(82, 152, 7, 54, "#4a5568") + rect(230, 152, 7, 54, "#4a5568")
    out += circle(142, 98, 5, "#fff7e0", "#d8a52c", 1.4) + path("M106 96 q16 -10 28 -2", "none", "#b9c9c4", 2)
    return out


def paizhao():
    out = rect(0, 0, 320, 220, "#bfe3f5") + poly([(0, 150), (70, 56), (120, 110), (170, 40), (250, 130), (320, 78), (320, 170), (0, 170)], "#8fb39a") + poly([(170, 40), (150, 68), (170, 64), (188, 70)], "#ffffff") + rect(0, 150, 320, 70, "#9fce84") + circle(286, 34, 17, "#f8cf4a") + cloud(60, 30, .9)
    out += person(206, 148, 1.2, "#4b7f6b", "#3b4a63", look=-1, arms=((-16, -20, -14, -2), (18, -20, 18, -2)))
    out += person(264, 148, 1.16, "#e88fb0", "#6b4a63", style="long", look=-1, skirt="#c2506f", arms=((-16, -20, -18, -2), (18, -36, 26, -54)))
    out += person(235, 168, .8, "#f2b134", "#3b4a63", hair="#4a322a", look=-1, arms=((-18, -32, -24, -48), (18, -32, 24, -48)))
    out += person(84, 148, 1.44, "#5f7f9c", "#37414f", style="cap", look=1, arms=((6, -30, 22, -50), (24, -32, 28, -50)), front=rect(14, -62, 24, 16, "#2b2b2f", 3) + circle(36, -54, 5, "#8fb8d8", "#555", 1.4) + rect(20, -66, 8, 5, "#2b2b2f", 1))
    return out


def xiuli():
    out = rect(0, 0, 320, 160, "#cfe9f5") + rect(0, 158, 320, 62, "#cfc6b4") + rect(0, 60, 120, 100, "#e2c9a6", 2) + rect(16, 84, 84, 76, "#b5916a", 3) + "".join(line([(16, 98 + k * 14), (100, 98 + k * 14)], "#9c7a55", 2) for k in range(4)) + cloud(196, 34, 1)
    bike = circle(-42, 0, 30, "none", "#333", 4) + circle(42, 0, 30, "none", "#333", 4) + line([(-42, 0), (-14, -42), (28, -42), (42, 0)], "#d8453b", 4.4) + line([(-42, 0), (2, 0), (28, -42)], "#d8453b", 4.4) + line([(-14, -42), (2, 0)], "#d8453b", 4.4) + line([(-14, -42), (-18, -52)], "#555", 4) + line([(-28, -53), (-8, -53)], "#333", 6) + line([(28, -42), (26, -58), (42, -60)], "#555", 4) + circle(2, 0, 6, "#777") + \
        "".join(line([(x, 0), (x + 28 * math.cos(a), 28 * math.sin(a))], "#b5b5b5", 1) for x in (-42, 42) for a in (0, 1.05, 2.1, 3.15, 4.2, 5.25))
    out += at(222, 178, bike)
    out += person(118, 168, 1.28, "#4f86c6", "#3b4a63", look=1, lean=12, arms=((14, -14, 36, -2), (30, -24, 42, -12)), legs=((-16, 8, -10, 28), (18, 6, 16, 30)), front=line([(42, -12), (54, -4)], "#8e8e8e", 4) + circle(55, -3, 3.4, "none", "#8e8e8e", 2.4))
    out += person(292, 154, .94, "#f2b134", "#3b4a63", hair="#3a2a22", look=-1, mood="worried", arms=((-18, -20, -24, -10), (14, -18, 14, 0)))
    out += at(60, 198, rect(-20, -10, 40, 20, "#d8453b", 3) + path("M-8 -10 q8 -12 16 0", "none", "#8f2a22", 3)) + line([(96, 206), (116, 202)], "#8e8e8e", 4)
    return out


def dayin():
    out = room("#e7ecf2", "#b9a98f", 182) + window(24, 18, 74, 58) + rect(214, 18, 84, 8, "#8a6240") + "".join(rect(218 + k * 12, 2 + (k % 3) * 2, 9, 16 - (k % 3) * 2, c) for k, c in enumerate(("#c96a5a", "#e2b04f", "#6f9fc9", "#7fb37a", "#b98fc4", "#d8d0c0")))
    out += table(156, 146, 156, 60) + rect(188, 100, 96, 46, "#e9ecef", 5, "#a9b4bb", 1.6) + rect(200, 84, 70, 18, "#c9d0d5", 3) + rect(198, 124, 76, 6, "#4a5568", 2) + rect(256, 108, 20, 9, "#9fd08a", 2)
    out += poly([(206, 128), (266, 128), (258, 158), (198, 158)], "#ffffff", "#b9c3c9", 1.2) + "".join(line([(212 - k * 1.4, 135 + k * 6), (254 - k * 1.4, 135 + k * 6)], "#8e9aa3", 1.6) for k in range(4))
    out += person(124, 144, 1.46, "#c9d3e6", "#2f374a", style="long", look=1, arms=((-16, -18, -10, -4), (26, -24, 46, -14)), skirt="#2f374a", front=rect(-16, -18, 20, 26, "#ffffff", 1, "#b9c3c9", 1.2) + line([(-12, -10), (0, -10)], "#8e9aa3", 1.4) + line([(-12, -4), (0, -4)], "#8e9aa3", 1.4))
    return out


def kuaidi():
    out = rect(0, 0, 320, 220, "#e8dcc8") + rect(0, 190, 320, 30, "#b7a58a") + rect(206, 30, 100, 162, "#7c563a", 2) + rect(212, 36, 88, 156, "#f6ead7") + poly([(212, 36), (232, 48), (232, 192), (212, 192)], "#9b6b47")
    out += person(264, 146, 1.34, "#e88fb0", "#6b4a63", style="long", look=-1, mood="open", arms=((-18, -22, -32, -16), (-10, -18, -26, -10)), skirt="#6b4a63")
    out += person(118, 146, 1.44, "#f2b134", "#37414f", style="cap", look=1, arms=((10, -16, 34, -8), (20, -18, 38, -12)), front=path("M-15 -62 q16 -22 30 0 l12 1 q0 5 -8 5 h-34 Z", "#d8453b"))
    out += at(196, 130, rect(-28, -22, 56, 44, "#c99b62", 2, "#9b7442") + rect(-5, -22, 10, 44, "#dcb981") + rect(10, -14, 14, 10, "#ffffff", 1))
    out += at(44, 178, rect(-24, -18, 48, 40, "#c99b62", 2, "#9b7442") + rect(-4, -18, 8, 40, "#dcb981")) + at(54, 150, rect(-17, -12, 34, 24, "#b9855a", 2, "#8f6240") + rect(-3, -12, 6, 24, "#dcb981"))
    return out


def yanchu():
    out = rect(0, 0, 320, 220, "#2b2440") + poly([(160, 0), (70, 170), (250, 170)], "#5a4c7d") + poly([(40, 0), (110, 170), (180, 170)], "#4b3f6b") + poly([(280, 0), (140, 170), (210, 170)], "#4b3f6b")
    out += path("M0 0 h62 q-14 80 -46 168 h-16 Z", "#b5352d") + path("M320 0 h-62 q14 80 46 168 h16 Z", "#b5352d") + rect(0, 0, 320, 16, "#8f2a22") + rect(0, 164, 320, 56, "#6b4a30") + rect(0, 160, 320, 8, "#8a6240")
    out += person(160, 122, 1.2, "#e2574c", "#f3c9a5", style="long", look=0, mood="open", skirt="#e2574c", arms=((-26, -34, -38, -46), (16, -26, 6, -44)), front=line([(6, -44), (4, -50)], "#222", 5) + circle(4, -52, 3.4, "#555"))
    out += person(236, 128, .95, "#4f86c6", "#2b303b", look=-1, arms=((-18, -18, -14, -8), (12, -18, 20, -16)), front=ellipse(-4, -10, 12, 9, "#c9854b") + line([(2, -14), (30, -26)], "#8a5a30", 4))
    for k, x in enumerate((24, 70, 118, 166, 214, 262, 304)):
        out += circle(x, 204 + (k % 2) * 5, 15, "#17131f") + line([(x - 16, 226), (x - 20, 190)], "#17131f", 6) + line([(x + 16, 226), (x + 20, 190)], "#17131f", 6)
    return out


def jinzhi():
    out = room("#e7f2ee", "#c9d6d2", 182) + rect(172, 14, 84, 84, "#ffffff", 6, "#b9c9c4", 2)
    out += rect(188, 56, 44, 8, "#f4f1e8", 1, "#777", 1) + rect(222, 56, 10, 8, "#f29a4e") + path("M236 52 q6 -8 0 -14", "none", "#8e8e8e", 2.4) + circle(214, 56, 33, "none", "#d8352b", 7) + line([(191, 33), (237, 79)], "#d8352b", 7)
    out += person(88, 146, 1.46, "#7a6b8f", "#37414f", look=1, mood="open", arms=((-16, -18, -18, 0), (22, -26, 26, -44)), front=line([(26, -47), (36, -50)], "#f7f1e0", 4) + circle(37, -50, 2, "#f29a4e"))
    for x, y, r in ((146, 64, 6), (151, 50, 8), (146, 35, 10)):
        out += '<g opacity=".5">%s</g>' % circle(x, y, r, "#8e8e8e")
    out += person(278, 152, 1.12, "#f4f7f6", "#e3ebe8", style="bun", look=-1, mood="open", arms=((-20, -30, -38, -38), (14, -18, 12, 0)), hold=poly([(-13, -36), (13, -36), (16, 26), (-16, 26)], "#ffffff", "#c9d6d2", 1))
    return out


def tizhong():
    out = room("#e6ebf5", "#d5d2c9", 178) + rect(24, 22, 64, 58, "#cfe4ee", 5, "#8fa0aa", 3) + rect(236, 92, 72, 88, "#ffffff", 4, "#c9d0d5", 2) + circle(272, 136, 24, "#dcebf2", "#a9b4bb", 4) + rect(244, 98, 22, 7, "#c9d0d5", 2)
    out += rect(110, 198, 92, 13, "#4a5568", 4) + rect(138, 200, 36, 8, "#9fd08a", 2)
    out += person(156, 140, 1.44, "#5aa7a7", "#2f374a", style="bun", look=0, mood="worried", arms=((-24, -26, -20, -54), (24, -26, 20, -54)), legs=((-7, 22, -8, 37), (7, 22, 8, 37)), shoes=SKIN)
    out += bubble(250, 50, 84, 42, 222, 84, text(252, 58, "68 kg", 22, "#d8453b"))
    return out


def gua():
    out = room("#efe3d3", "#b98a63", 184) + rect(30, 122, 118, 40, "#8fa7b5", 8) + rect(24, 140, 130, 40, "#7c95a4", 8)
    pic = rect(-38, -28, 76, 56, "#fffdf6", 2, "#8a6240", 5) + rect(-33, -23, 66, 46, "#bfe3f5") + poly([(-33, 23), (-10, -8), (4, 8), (14, -4), (33, 23)], "#7fb37a") + circle(20, -13, 6, "#f8cf4a")
    out += at(218, 42, pic) + path("M202 12 L218 3 L234 12", "none", "#555", 1.6)
    out += person(220, 160, 1.2, "#4f86c6", "#3b4a63", look=-1, arms=((-26, -52, -31, -76), (24, -52, 29, -76)))
    out += person(116, 146, 1.3, "#e88fb0", "#6b4a63", style="long", look=1, mood="open", arms=((-16, -18, -18, 0), (24, -36, 36, -48)), skirt="#c2506f")
    return out


def xing():
    out = room("#e3e6f2", "#b9a08a", 178) + window(206, 16, 88, 70) + circle(268, 36, 12, "#f8cf4a")
    out += rect(8, 70, 14, 130, "#8a6240", 3) + rect(20, 116, 60, 30, "#ffffff", 10) + rect(18, 138, 196, 46, "#f4f1e8", 4) + rect(14, 176, 206, 14, "#8a6240", 3) + rect(24, 190, 9, 24, "#6b4a30") + rect(202, 190, 9, 24, "#6b4a30")
    out += person(92, 150, 1.36, "#9fc0de", "#9fc0de", look=1, mood="open", arms=((-22, -44, -8, -66), (24, -22, 34, -16)), legs=None)
    out += path("M72 146 q30 -12 60 0 q50 -8 84 6 v28 h-146 Z", "#7b6bb0") + path("M72 146 q30 -12 60 0", "none", "#5f5193", 3)
    out += rect(234, 146, 66, 52, "#a8754a", 3) + rect(240, 154, 54, 18, "#946540", 2) + circle(267, 163, 2.4, "#f2c14e")
    out += line([(250, 110), (244, 104)], "#d8453b", 5) + line([(284, 110), (290, 104)], "#d8453b", 5) + clock(267, 124, 20, 9, 0) + line([(255, 142), (252, 147)], "#555", 3) + line([(279, 142), (282, 147)], "#555", 3)
    for a, b, c, d in ((230, 116, 220, 112), (230, 130, 219, 132), (304, 116, 313, 112), (304, 130, 314, 132)):
        out += line([(a, b), (c, d)], "#f2b134", 2.6)
    return out


def nuanhuo():
    out = room("#f4e1cc", "#a8754a", 178) + window(22, 18, 106, 92, "#c9d9e6") + "".join(circle(x, y, 2.4, "#ffffff") for x, y in ((34, 34), (52, 60), (64, 28), (92, 44), (108, 72), (118, 34), (44, 88), (86, 92), (104, 98), (64, 78)))
    out += rect(22, 104, 106, 7, "#ffffff", 2)
    out += rect(228, 88, 84, 92, "#b5573f", 4) + rect(240, 112, 60, 68, "#3a2a22", 4) + path("M252 178 q-8 -24 10 -38 q2 14 10 12 q0 -18 10 -26 q0 18 12 28 q8 14 -4 24 Z", "#f59a2e") + path("M262 178 q-2 -14 8 -20 q10 8 8 20 Z", "#f7d24e") + rect(222, 80, 96, 12, "#8a6240", 3)
    out += rect(132, 118, 80, 74, "#7a8fb0", 12) + rect(122, 142, 20, 56, "#6a7fa0", 8) + rect(204, 142, 20, 56, "#6a7fa0", 8)
    out += person(172, 158, 1.36, "#d8453b", "#3b4a63", style="long", look=1, arms=((-20, -18, -2, -22), (20, -18, 8, -22)), legs=((-6, 10, -4, 38), (14, 10, 16, 38)), front=rect(-5, -34, 15, 15, "#ffffff", 3) + path("M10 -31 q7 4 0 9", "none", "#ffffff", 2.4) + path("M-1 -38 q-3 -5 0 -9 M5 -38 q3 -5 0 -9", "none", "#c9b79a", 1.6))
    return out


def cai():
    out = room("#f6ead7", "#d9b48b", 180) + window(150, 14, 60, 48)
    out += at(276, 136, gift(1.1))
    out += person(226, 146, 1.46, "#4b7f6b", "#3b4a63", look=-1, mood="smile", arms=((14, -16, 24, -4), (22, -20, 26, -8)))
    out += person(128, 148, 1.4, "#e88fb0", "#6b4a63", style="long", look=1, mood="smile", skirt="#c2506f", arms=((-18, -18, -16, 0), (22, -24, 10, -46)))
    out += thought(58, 36, 84, 46, 96, 78, text(32, 44, "?", 24, "#d8453b") + at(62, 40, rect(-11, -9, 22, 18, "#f2b134", 3) + rect(-4, -12, 8, 4, "#f2b134", 1) + circle(0, 0, 5, "#8fb8d8", "#555", 1)) + at(86, 38, ellipse(0, 0, 8, 7, "#c68b4e") + circle(-6, -7, 3.4, "#c68b4e") + circle(6, -7, 3.4, "#c68b4e") + circle(-2.6, -1, 1, INK) + circle(2.6, -1, 1, INK)))
    return out


def xianmu():
    out = rect(0, 0, 320, 160, "#cfe9f5") + rect(0, 152, 320, 68, "#c9c3b4") + rect(0, 146, 320, 10, "#9fce84") + tree(30, 154, 1.1) + tree(290, 152, .9) + cloud(120, 30, 1)
    bike = circle(-42, 0, 28, "none", "#333", 4) + circle(42, 0, 28, "none", "#333", 4) + line([(-42, 0), (-14, -40), (28, -40), (42, 0)], "#f2b134", 5) + line([(-42, 0), (2, 0), (28, -40)], "#f2b134", 5) + line([(-14, -40), (2, 0)], "#f2b134", 5) + line([(-26, -48), (-6, -48)], "#333", 6) + line([(28, -40), (26, -56), (36, -60)], "#555", 4)
    out += person(206, 130, 1.14, "#4f86c6", "#3b4a63", hair="#4a322a", look=1, mood="smile", lean=10, arms=((20, -24, 34, -10), (24, -24, 38, -8)), legs=((6, 20, 2, 42), (18, 14, 14, 36)), front="") + at(214, 180, bike)
    out += person(88, 154, 1.2, "#e2574c", "#37414f", hair="#2f2a28", look=1, mood="open", arms=((-16, -18, -14, 0), (18, -20, 10, -34)))
    out += thought(84, 36, 86, 44, 92, 66, at(82, 42, bike, .42) + path("M112 34 q-5 -8 -10 0 q0 7 10 13 q10 -6 10 -13 q-5 -8 -10 0", "#e2574c"))
    return out


SCENES = {f.__name__: f for f in (lifa, paidui, duche, jiayouzhan, dazhen, kesou, gangqin, ca, qiao, bao, shoushi, reng, yaoshi, ditu, jingzi, biye, mianshi, tuichi, xingli, kun,
                                  haixiu, chijing, shangxin, jidong, la, ganbei, sanbu, pingpang, paizhao, xiuli, dayin, kuaidi, yanchu, jinzhi, tizhong, gua, xing, nuanhuo, cai, xianmu)}


def svg(name):
    return scenes.svg(name, SCENES)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(scenes.main(sys.argv[1:], __doc__, SCENES, "ecrit", "phr"))
