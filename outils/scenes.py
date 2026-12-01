# -*- coding: utf-8 -*-
"""Les images de l'oral (HSK 4, décrire une image) : des scènes originales, dessinées en SVG.

    py outils\\scenes.py                    écrit les images dans exos/oral4.json (champ svg de chaque image)
    py outils\\scenes.py voir <dossier>     les écrit aussi en fichiers .svg, pour les regarder

Une scène fait 320 × 220 ; une personne se place par ses hanches et ses articulations (person). Pour une nouvelle image :
une fonction de plus dans SCENES, sous le nom donné après « ## img » dans le lot (outils/oral.py).
"""
import importlib
import io
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(os.path.dirname(HERE), "exos", "oral4.json")
INK, SKIN = "#3a3a3a", "#f3c9a5"


def n(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def rect(x, y, w, h, fill, r=0, stroke=None, sw=1.5):
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"%s%s/>' % (
        n(x), n(y), n(w), n(h), fill, ' rx="%s"' % n(r) if r else "", ' stroke="%s" stroke-width="%s"' % (stroke, n(sw)) if stroke else "")


def circle(x, y, r, fill, stroke=None, sw=1.5):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s"%s/>' % (n(x), n(y), n(r), fill, ' stroke="%s" stroke-width="%s"' % (stroke, n(sw)) if stroke else "")


def ellipse(x, y, rx, ry, fill):
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"/>' % (n(x), n(y), n(rx), n(ry), fill)


def line(pts, stroke, w, fill="none"):
    return '<polyline points="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>' % (
        " ".join("%s,%s" % (n(x), n(y)) for x, y in pts), fill, stroke, n(w))


def poly(pts, fill, stroke=None, sw=1.5):
    return '<polygon points="%s" fill="%s"%s/>' % (" ".join("%s,%s" % (n(x), n(y)) for x, y in pts), fill,
                                                  ' stroke="%s" stroke-width="%s" stroke-linejoin="round"' % (stroke, n(sw)) if stroke else "")


def path(d, fill="none", stroke=None, w=1.5):
    return '<path d="%s" fill="%s"%s/>' % (d, fill, ' stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"' % (stroke, n(w)) if stroke else "")


def text(x, y, s, size, fill=INK):
    return '<text x="%s" y="%s" font-size="%s" text-anchor="middle" fill="%s" font-family="sans-serif" font-weight="700">%s</text>' % (n(x), n(y), n(size), fill, s)


def head(x, y, r, hair="#2f2a28", style="short", look=0, mood="smile"):
    """A head: look -1 to the left, 0 to the front, 1 to the right; style short, long, bun, bald, cap."""
    out = []
    if style == "bun":
        out.append(circle(x - look * r * .6, y - r * 1.1, r * .45, hair))
    out.append(circle(x, y, r, SKIN))
    if style == "bald":
        out.append(path("M%s %s a%s %s 0 0 0 %s 0" % (n(x - r), n(y - r * .05), n(r), n(r), n(r * .35)), "#c9c9c9"))
        out.append(line([(x - r * .95, y - r * .2), (x - r * .95, y + r * .25)], "#d8d8d8", r * .35))
        out.append(line([(x + r * .95, y - r * .2), (x + r * .95, y + r * .25)], "#d8d8d8", r * .35))
    else:
        out.append(path("M%s %s A%s %s 0 0 1 %s %s Q%s %s %s %s Z" % (
            n(x - r * 1.04), n(y - r * .05), n(r * 1.04), n(r * 1.04), n(x + r * 1.04), n(y - r * .05),
            n(x + look * r * .5), n(y - r * .75), n(x - r * 1.04), n(y - r * .05)), hair))
    dx = look * r * .38
    for ex in (-.36, .36):
        if mood == "tired":
            out.append(line([(x + dx + ex * r - r * .14, y + r * .1), (x + dx + ex * r + r * .14, y + r * .1)], INK, r * .12))
        else:
            out.append(circle(x + dx + ex * r, y + r * .08, r * .12, INK))
    mx, my = x + dx, y + r * .5
    if mood == "smile":
        out.append(path("M%s %s Q%s %s %s %s" % (n(mx - r * .32), n(my), n(mx), n(my + r * .34), n(mx + r * .32), n(my)), "none", INK, r * .11))
    elif mood in ("sad", "tired"):
        out.append(path("M%s %s Q%s %s %s %s" % (n(mx - r * .28), n(my + r * .18), n(mx), n(my - r * .12), n(mx + r * .28), n(my + r * .18)), "none", INK, r * .11))
    else:                                          # open: surprised or speaking
        out.append(ellipse(mx, my + r * .06, r * .17, r * .2, "#a8423a"))
    if mood in ("worried", "sad"):
        out.append(line([(x + dx - r * .55, y - r * .1), (x + dx - r * .22, y - r * .24)], INK, r * .09))
        out.append(line([(x + dx + r * .55, y - r * .1), (x + dx + r * .22, y - r * .24)], INK, r * .09))
    return "".join(out)


def person(x, y, s=1.0, top="#4f86c6", bottom="#3b4a63", hair="#2f2a28", style="short", look=0, mood="smile", lean=0,
           arms=((-14, -20, -15, -2), (14, -20, 15, -2)), legs=((-6, 22, -7, 46), (6, 22, 7, 46)), shoes="#4a3f39", skirt=None, hold="", front=""):
    """x, y: the hips. arms, legs: two (elbow or knee x, y, hand or foot x, y) from the hips, the far one first. hold: drawn
    between the body and the near arm; front: over everything (both in the person's own units, from the hips)."""
    nx, ny = lean, -42                             # the neck
    out = []

    def arm(a):
        ex, ey, hx, hy = a
        side = -1 if a is arms[0] else 1
        return line([(nx + side * 9, ny + 5), (ex, ey), (hx, hy)], top, 8.5) + circle(hx, hy, 4.6, SKIN)

    def leg(k):
        kx, ky, fx, fy = k
        side = -1 if k is legs[0] else 1
        return line([(side * 5, 0), (kx, ky), (fx, fy)], bottom, 10) + ellipse(fx + (look or side) * 2.5, fy + 2, 7, 3.8, shoes)
    if style == "long":                            # behind the body
        out.append(rect(nx + lean * .2 - 15, ny - 24, 30, 34, hair, 11))
    if legs:
        out += [leg(legs[0]), leg(legs[1])]
    if arms[0]:
        out.append(arm(arms[0]))
    if skirt:
        out.append(poly([(-10, -8), (10, -8), (17, 24), (-17, 24)], skirt))
    out.append(path("M%s %s Q%s %s %s %s L%s %s Q0 8 %s %s Z" % (n(nx - 14), n(ny + 5), n(nx), n(ny - 5), n(nx + 14), n(ny + 5), "11", "2", "-11", "2"), top))
    out.append(line([(nx, ny), (nx + lean * .12, ny - 6)], SKIN, 8))
    out.append(head(nx + lean * .2, ny - 17, 14, hair, style, look, mood))
    out.append(hold)
    if arms[1]:
        out.append(arm(arms[1]))
    out.append(front)
    return '<g transform="translate(%s %s) scale(%s)">%s</g>' % (n(x), n(y), n(s), "".join(out))


# ---------- things ----------
def clock(x, y, r, hour, minute):
    import math
    a, b = math.radians(hour * 30 + minute / 2 - 90), math.radians(minute * 6 - 90)
    ticks = "".join(line([(x + math.cos(math.radians(k * 30)) * r * .82, y + math.sin(math.radians(k * 30)) * r * .82),
                          (x + math.cos(math.radians(k * 30)) * r * .92, y + math.sin(math.radians(k * 30)) * r * .92)], INK, 1) for k in range(12))
    return circle(x, y, r, "#fffdf6", INK, 2) + ticks + line([(x, y), (x + math.cos(a) * r * .5, y + math.sin(a) * r * .5)], INK, 2.6) + \
        line([(x, y), (x + math.cos(b) * r * .75, y + math.sin(b) * r * .75)], INK, 1.8) + circle(x, y, 1.6, INK)


def tree(x, y, s=1.0):
    return '<g transform="translate(%s %s) scale(%s)">%s</g>' % (n(x), n(y), n(s), rect(-5, -40, 10, 40, "#8a6240", 2) + circle(0, -62, 28, "#5fa463") +
                                                                circle(-20, -50, 18, "#6db371") + circle(19, -49, 19, "#57985b"))


def cloud(x, y, s=1.0, fill="#ffffff"):
    return '<g transform="translate(%s %s) scale(%s)">%s</g>' % (n(x), n(y), n(s), ellipse(0, 0, 24, 11, fill) + circle(-9, -8, 11, fill) + circle(9, -9, 13, fill))


def window(x, y, w, h, sky="#bfe0f2", night=False):
    sky = "#26324f" if night else sky
    moon = circle(x + w * .72, y + h * .3, 6, "#f7eec2") + circle(x + w * .25, y + h * .25, 1, "#fff") + circle(x + w * .4, y + h * .6, 1, "#fff") if night else ""
    return rect(x, y, w, h, sky, 2, "#8c6f55", 4) + moon + line([(x + w / 2, y), (x + w / 2, y + h)], "#8c6f55", 2.5) + line([(x, y + h / 2), (x + w, y + h / 2)], "#8c6f55", 2.5)


def box(x, y, w, h):
    return rect(x, y, w, h, "#c99b62", 1, "#9b7442") + rect(x + w * .42, y, w * .16, h, "#dcb981")


def room(wall, floor, y=160):
    return rect(0, 0, 320, 220, wall) + rect(0, y, 320, 220 - y, floor)


# ---------- scenes ----------
def anniversaire():
    out = room("#f6ead7", "#d9b48b", 168) + window(18, 22, 62, 56, night=True)
    for x, y, c in ((120, 30, "#e2574c"), (150, 22, "#f2b134"), (182, 30, "#4f86c6")):
        out += line([(x, y + 14), (x + 2, y + 46)], "#8a8a8a", 1) + ellipse(x, y, 11, 14, c)
    out += person(78, 138, 1.05, "#c96a8b", "#6b4a63", style="long", look=1, arms=((-8, -22, 8, -6), (20, -26, 34, -18)), legs=None)
    out += person(248, 138, 1.12, "#4b7f6b", "#3b4a63", look=-1, arms=((-18, -22, -32, -14), (12, -20, -14, -6)), legs=None,
                  hold='<g transform="translate(-38 -24)">%s</g>' % (rect(-12, -10, 24, 20, "#e2574c", 2) + rect(-3, -10, 6, 20, "#f7e3a1") + path("M0 -10 Q-9 -19 -10 -10 M0 -10 Q9 -19 10 -10", "none", "#f7e3a1", 3)))
    out += person(163, 142, .86, "#f2b134", "#f2b134", hair="#4a322a", style="bun", mood="smile", arms=((-20, -30, -22, -46), (20, -30, 22, -46)), legs=None)
    out += rect(36, 150, 250, 12, "#a8754a", 4) + rect(52, 162, 10, 50, "#8f6240") + rect(258, 162, 10, 50, "#8f6240")
    out += rect(132, 128, 62, 24, "#fff4ea", 4, "#e7b9a0") + rect(132, 134, 62, 6, "#f3a6b0")
    for x in (144, 154, 163, 172, 182):
        out += rect(x - 1.5, 114, 3, 14, "#7fb3e6") + ellipse(x, 111, 2.2, 3.6, "#f7a72b")
    out += circle(84, 146, 7, "#e2574c") + circle(96, 147, 7, "#f2b134") + ellipse(90, 151, 22, 4, "#e9e2d6")
    out += rect(222, 130, 13, 21, "#dff0f7", 2, "#9cc0d0") + rect(223, 138, 11, 12, "#f2a33a") + rect(242, 130, 13, 21, "#dff0f7", 2, "#9cc0d0") + rect(243, 138, 11, 12, "#f2a33a")
    return out


def pluie():
    out = rect(0, 0, 320, 220, "#b7c3cc") + rect(0, 168, 320, 52, "#8f979d") + rect(0, 162, 320, 8, "#c9cfd3")
    out += cloud(60, 34, 1.5, "#8f9aa5") + cloud(170, 26, 1.8, "#98a3ad") + cloud(274, 40, 1.4, "#8f9aa5")
    out += rect(196, 64, 108, 8, "#4b6b7a", 2) + rect(202, 72, 5, 94, "#5d7f8f") + rect(294, 72, 5, 94, "#5d7f8f") + rect(207, 76, 87, 78, "#d5e5ec")
    out += rect(150, 62, 4, 104, "#6b6b6b") + rect(136, 44, 32, 24, "#3f7fb5", 3) + rect(142, 49, 20, 11, "#ffffff", 2) + circle(147, 63, 2.4, "#ffffff") + circle(157, 63, 2.4, "#ffffff")
    umb = '<g transform="translate(18 -62)">%s</g>' % (path("M-40 0 A40 34 0 0 1 40 0 Z", "#d8453b") + path("M-40 0 Q-27 -9 -14 0 Q0 -9 14 0 Q27 -9 40 0", "#b7352d") + line([(0, -32), (0, 50)], "#5b5b5b", 2.2))
    out += person(246, 120, 1.0, "#e9c46a", "#4a5d7a", style="long", look=-1, mood="open", arms=((-14, -18, -10, -2), (16, -26, 18, -14)), skirt="#8a5a83", hold=umb)
    bag = '<g transform="translate(6 -84)">%s</g>' % (rect(-22, -10, 44, 18, "#6b4c35", 4) + rect(-6, -14, 12, 5, "#523a28", 2))
    out += person(70, 122, 1.0, "#5b7f52", "#37414f", look=1, mood="worried", lean=10, arms=((-8, -62, -8, -74), (24, -60, 20, -74)),
                  legs=((-22, 14, -34, 34), (24, 14, 20, 42)), hold=bag)
    rnd = random.Random(4)
    for k in range(120):
        x, y = rnd.uniform(0, 320), rnd.uniform(0, 160)
        if 205 < x < 300 and y > 64:
            continue
        out += line([(x, y), (x - 4, y + 13)], "#e8f1f6", 1.6)
    for x, y in ((30, 190), (118, 200), (180, 186), (70, 208)):
        out += ellipse(x, y, 18, 4, "#a9b4bb")
    return out


def cuisine():
    out = room("#f3efe4", "#cfc0a8", 170) + rect(8, 96, 168, 76, "#b9855a", 3) + rect(8, 90, 168, 9, "#e8dcc8", 2)
    for x in (16, 70, 124):
        out += rect(x, 106, 46, 58, "#c8956a", 2) + circle(x + 38, 134, 2.4, "#6b4c35")
    out += rect(12, 14, 74, 40, "#c8956a", 3) + line([(49, 14), (49, 54)], "#9b6d47", 2)
    out += rect(98, 82, 64, 8, "#4c4c4c", 2)
    for dx in (-10, 0, 10):
        out += path("M%s 82 q-4 -6 0 -11 q5 5 0 11" % n(122 + dx), "#f59a2e")
    out += path("M98 60 h48 l-5 16 h-38 Z", "#4f5358") + line([(146, 62), (172, 56)], "#3b3e42", 5)
    for x, y, r in ((118, 46, 12), (134, 34, 15), (112, 26, 14), (136, 12, 17), (106, 6, 15), (158, 20, 12)):
        out += '<g opacity=".62">%s</g>' % circle(x, y, r, "#8e8e8e")
    apron = poly([(-9, -34), (9, -34), (12, 22), (-12, 22)], "#ffffff") + line([(-9, -34), (-5, -42)], "#ffffff", 2) + line([(9, -34), (5, -42)], "#ffffff", 2)
    out += person(206, 130, 1.12, "#5b86b5", "#3b4a63", look=-1, mood="open", arms=((-22, -44, -32, -60), (24, -44, 32, -62)), hold=apron)
    out += rect(252, 138, 64, 8, "#a8754a", 3) + rect(260, 146, 6, 40, "#8f6240") + rect(304, 146, 6, 40, "#8f6240")
    out += person(284, 140, .8, "#e2574c", "#3b4a63", look=-1, mood="smile", hair="#3a2a22", arms=((-16, -18, -24, -8), (16, -18, 22, -10)), legs=None,
                  front=line([(-25, -10), (-28, -30)], "#9aa0a6", 2.6) + ellipse(-28, -34, 3.4, 5, "#9aa0a6"))
    out += rect(252, 138, 64, 8, "#a8754a", 3) + ellipse(290, 137, 15, 4, "#ffffff")
    return out


def gare():
    out = rect(0, 0, 320, 220, "#dfe6ea") + rect(0, 0, 320, 30, "#7a8f9c") + rect(0, 176, 320, 44, "#b9b2a6") + rect(0, 168, 320, 9, "#e8c94f")
    for x in (40, 160, 280):
        out += rect(x - 4, 30, 8, 140, "#95a6b1")
    out += rect(-30, 72, 166, 84, "#f5f7f8", 12, "#8fa0aa", 2) + rect(-30, 124, 166, 12, "#d8453b")
    for x in (6, 42, 78):
        out += rect(x, 86, 27, 25, "#8fc1de", 4)
    out += path("M136 92 Q148 100 148 124 L148 156 L130 156 L130 84 Z", "#e7ecef") + rect(0, 156, 148, 10, "#55616a")
    for k in range(4):
        out += line([(160, 92 + k * 17), (184 + k % 2 * 12, 92 + k * 17)], "#a9bac4", 3)
    out += clock(206, 56, 21, 8, 5) + rect(236, 40, 72, 30, "#22303a", 3) + rect(242, 46, 42, 5, "#f2b134") + rect(242, 55, 58, 4, "#9fd08a") + rect(242, 62, 34, 4, "#9fd08a")
    case = '<g transform="translate(40 12)">%s</g>' % (line([(-12, -34), (-4, -14)], "#555", 3) + rect(-10, -14, 26, 38, "#3f7fb5", 4) + line([(-2, -10), (-2, 20)], "#2f6595", 2) +
                                                       line([(8, -10), (8, 20)], "#2f6595", 2) + circle(-5, 27, 3.4, "#333") + circle(11, 27, 3.4, "#333"))
    drops = "".join(path("M%s %s q-4 6 0 9 q5 -3 0 -9" % (n(x), n(y)), "#6fb7de") for x, y in ((14, -78), (20, -62), (-22, -80)))
    out += person(238, 134, 1.12, "#4a5568", "#39414d", look=-1, mood="worried", lean=-9, arms=((20, -24, 28, -22), (-24, -26, -36, -38)),
                  legs=((20, 16, 34, 32), (-24, 10, -22, 38)), hold=case, front=drops + line([(-9, -36), (-5, -16)], "#b5403a", 4))
    return out


def parc():
    out = rect(0, 0, 320, 150, "#bfe3f5") + rect(0, 140, 320, 80, "#9fce84") + circle(276, 34, 20, "#f8cf4a") + cloud(70, 34, 1.1) + cloud(180, 24, .9)
    out += tree(40, 150, 1.15) + tree(300, 148, .9) + tree(238, 144, .7)
    out += path("M0 196 Q90 166 170 186 T320 176 L320 200 Q250 190 170 208 T0 220 Z", "#e8d9b5")
    out += person(222, 132, .62, "#e2574c", "#3b4a63", look=1, mood="open", lean=8, arms=((-18, -22, -10, -38), (22, -24, 30, -36)), legs=((-22, 12, -32, 28), (24, 10, 18, 40)))
    out += person(112, 142, 1.08, "#7a6b8f", "#5a5f69", style="bald", look=1, arms=((-16, -22, -12, 0), (18, -22, 30, -8)), shoes="#333")
    ball = line([(24, -30), (30, -86)], "#7a7a7a", 1.2) + ellipse(32, -104, 16, 20, "#d8453b") + ellipse(27, -110, 4, 6, "#ef8a82")
    out += person(160, 162, .72, "#f2b134", "#e9a0b5", style="bun", hair="#3a2a22", look=-1, arms=((-18, -26, -26, -34), (18, -28, 24, -30)), skirt="#e9a0b5",
                  legs=((-5, 20, -5, 34), (5, 20, 5, 34)), front=ball)
    dog = ellipse(0, 0, 20, 11, "#c68b4e") + circle(20, -10, 10, "#c68b4e") + ellipse(29, -7, 6, 4, "#d9a56c") + circle(34, -8, 2, INK) + circle(22, -12, 1.6, INK) + \
        ellipse(14, -10, 4, 8, "#a36f3a") + line([(-18, -4), (-30, -18)], "#c68b4e", 5) + "".join(line([(x, 6), (x, 19)], "#b57d43", 5) for x in (-13, -6, 8, 14))
    out += '<g transform="translate(214 186)">%s</g>' % dog
    return out


def bureau():
    out = room("#5b6784", "#3f4760", 176) + window(22, 22, 86, 66, night=True) + clock(156, 46, 20, 10, 0)
    out += rect(196, 24, 100, 8, "#8a6240") + "".join(rect(200 + k * 12, 6 + (k % 3) * 3, 9, 18 - (k % 3) * 3, c) for k, c in enumerate(("#c96a5a", "#e2b04f", "#6f9fc9", "#7fb37a", "#b98fc4", "#d8d0c0", "#c96a5a")))
    out += poly([(150, 64), (106, 168), (262, 168)], "#6d7896")
    out += person(158, 140, 1.15, "#c9d3e6", "#2f374a", style="long", look=1, mood="tired", lean=8, arms=((-16, -18, -4, -40), (24, -20, 40, -8)), legs=None)
    out += rect(40, 150, 244, 11, "#9a6b45", 3) + rect(54, 161, 10, 52, "#80573a") + rect(262, 161, 10, 52, "#80573a")
    out += rect(204, 106, 60, 40, "#2b303b", 4, "#1e222b") + rect(208, 110, 52, 32, "#a9d3ea") + rect(230, 146, 8, 5, "#2b303b")
    for k in range(6):
        out += rect(58 + (k % 2) * 2, 143 - k * 7, 46, 7, "#f4f1e8" if k % 2 else "#e3ded0", 1, "#b9b2a0", .8)
    out += rect(116, 134, 15, 17, "#ffffff", 3) + path("M131 138 q8 4 0 9", "none", "#ffffff", 2.4) + rect(118, 134, 11, 4, "#6b4c35", 1)
    out += path("M120 128 q-3 -5 0 -9 M126 128 q3 -5 0 -9", "none", "#dfe3ec", 1.6)
    out += line([(282, 150), (290, 118), (272, 102)], "#d9d9d9", 3) + poly([(262, 98), (282, 92), (284, 108)], "#f2c14e")
    return out


def hopital():
    out = room("#e7f2ee", "#c9d6d2", 178) + window(20, 24, 70, 56) + rect(236, 22, 34, 34, "#ffffff", 4, "#b9c9c4") + rect(249, 28, 8, 22, "#d8453b") + rect(242, 35, 22, 8, "#d8453b")
    out += rect(30, 128, 178, 12, "#9fb0ab", 3) + rect(36, 140, 6, 50, "#8a9a95") + rect(198, 140, 6, 50, "#8a9a95") + rect(24, 92, 8, 98, "#8a9a95", 3) + rect(206, 108, 8, 82, "#8a9a95", 3)
    out += rect(34, 106, 44, 24, "#ffffff", 8, "#d0dad6") + head(62, 104, 15, "#2f2a28", "short", 1, "smile")
    out += rect(74, 110, 130, 22, "#8fb8d8", 8) + line([(80, 112), (104, 118)], "#f2c14e", 9) + circle(106, 118, 4.6, SKIN)
    out += line([(146, 112), (190, 92)], "#ffffff", 17) + line([(150, 114), (186, 97)], "#dfe5e3", 2) + line([(160, 106), (165, 116)], "#c9d0ce", 1.6) + line([(174, 99), (179, 109)], "#c9d0ce", 1.6)
    out += line([(184, 20), (184, 92)], "#7d8985", 2) + line([(176, 92), (192, 92)], "#7d8985", 3) + rect(150, 16, 70, 4, "#7d8985")
    flowers = line([(26, -30), (24, -6)], "#5fa463", 3) + line([(30, -30), (26, -6)], "#5fa463", 3) + circle(22, -36, 6, "#e2574c") + circle(31, -40, 6, "#f2b134") + circle(34, -31, 6, "#e88fb0") + \
        circle(27, -44, 5, "#b98fc4") + poly([(17, -22), (35, -22), (28, 0), (23, 0)], "#f7efe0", "#d8c8a8")
    out += '<g transform="translate(126 150)"></g>'
    out += person(238, 134, 1.05, "#e88fb0", "#4a5d7a", style="long", look=-1, arms=((-12, -20, -18, -8), (-16, -20, -28, -16)),
                  hold='<g transform="translate(-54 0)">%s</g>' % flowers)
    coat = poly([(-13, -36), (13, -36), (16, 26), (-16, 26)], "#ffffff", "#c9d6d2", 1) + line([(0, -34), (0, 26)], "#c9d6d2", 1.2) + path("M-6 -36 Q-8 -18 0 -16 Q8 -18 6 -36", "none", "#5a6b78", 2)
    out += person(292, 134, 1.12, "#f4f7f6", "#4a5568", hair="#5a5a5a", look=-1, mood="open", arms=((-14, -18, -22, -8), (14, -18, 8, -6)), hold=coat,
                  front=rect(-26, -20, 20, 26, "#f7efe0", 2, "#9a8a6a") + line([(-22, -13), (-10, -13)], "#9a8a6a", 1.4) + line([(-22, -7), (-12, -7)], "#9a8a6a", 1.4))
    return out


def demenagement():
    out = rect(0, 0, 320, 160, "#cfe6f3") + rect(0, 158, 320, 62, "#c3bfb6") + cloud(60, 26, 1) + cloud(286, 30, .8)
    out += rect(8, 44, 104, 118, "#e9cfae", 2) + poly([(0, 46), (60, 10), (120, 46)], "#b5573f") + rect(46, 106, 30, 56, "#7c563a", 2) + circle(70, 134, 2, "#f2c14e") + window(18, 62, 24, 26) + window(80, 62, 24, 26)
    out += rect(196, 66, 96, 88, "#5b9bc9", 4) + rect(202, 72, 84, 76, "#3b6c92", 2) + path("M292 92 h20 q10 0 10 14 v48 h-30 Z", "#4a86b3") + rect(298, 98, 24, 22, "#d5ecf7", 3)
    out += circle(222, 160, 14, "#333") + circle(222, 160, 6, "#9a9a9a") + circle(298, 160, 14, "#333") + circle(298, 160, 6, "#9a9a9a")
    out += box(212, 112, 34, 32) + box(250, 120, 26, 24) + box(222, 88, 24, 24)
    sofa = rect(86, 118, 96, 20, "#d98a5b", 7) + rect(86, 136, 96, 20, "#c9784a", 6) + rect(80, 124, 18, 34, "#c9784a", 7) + rect(170, 124, 18, 34, "#c9784a", 7) + line([(134, 138), (134, 154)], "#b0663c", 1.6)
    out += person(68, 148, 1.05, "#4f86c6", "#3b4a63", look=1, mood="worried", lean=6, arms=((4, -14, 18, 2), (20, -12, 28, 6)), legs=((-12, 20, -14, 46), (10, 20, 10, 46)))
    out += person(202, 148, 1.05, "#7fb37a", "#4a4a4a", style="bun", look=-1, mood="smile", lean=-6, arms=((-4, -14, -16, 2), (-20, -12, -28, 6)), legs=((-10, 20, -10, 46), (12, 20, 14, 46)))
    out += sofa + box(20, 176, 40, 32) + box(54, 188, 28, 22) + box(268, 182, 36, 28)
    out += circle(76, 152, 4.8, SKIN) + circle(196, 152, 4.8, SKIN)
    return out


def restaurant():
    out = room("#f0e0cc", "#b98a63", 172) + window(16, 24, 60, 52, night=True) + rect(116, 22, 52, 36, "#dcebf2", 3, "#7c563a", 3) + poly([(120, 55), (136, 34), (146, 46), (152, 40), (164, 55)], "#6f9f86") + circle(155, 31, 4, "#e8a13c")
    for x in (208, 262):
        out += line([(x, 0), (x, 22)], "#7c563a", 2) + ellipse(x, 32, 13, 11, "#d8453b") + rect(x - 6, 42, 12, 3, "#f2c14e")
    out += rect(18, 120, 10, 62, "#7c563a", 3) + rect(188, 120, 10, 62, "#7c563a", 3)
    out += person(48, 142, 1.1, "#4a6fa5", "#39414d", look=1, mood="open", arms=((-10, -18, 6, -6), (22, -26, 44, -20)), legs=None)
    out += person(166, 142, 1.1, "#c96a8b", "#6b4a63", style="long", look=-1, arms=((-14, -18, -20, -4), (10, -18, -6, -4)), legs=None)
    out += rect(34, 148, 146, 10, "#fff9ef", 3, "#e0d2bb") + poly([(40, 158), (174, 158), (182, 184), (32, 184)], "#f6e8d2") + rect(100, 184, 14, 30, "#7c563a")
    out += ellipse(106, 146, 34, 8, "#ffffff") + ellipse(106, 144, 23, 5.6, "#e9a15a") + poly([(128, 144), (140, 138), (140, 150)], "#e9a15a") + circle(90, 143, 1.6, INK) + path("M98 141 q8 -3 18 0", "none", "#c97f3a", 1.6)
    out += rect(58, 130, 9, 19, "#dff0f7", 2, "#9cc0d0") + rect(150, 130, 9, 19, "#dff0f7", 2, "#9cc0d0") + line([(70, 152), (92, 154)], "#8f6240", 1.8) + line([(70, 155), (92, 156)], "#8f6240", 1.8)
    vest = poly([(-12, -36), (12, -36), (11, 4), (-11, 4)], "#2b2b2b") + poly([(0, -38), (-8, -42), (-8, -34)], "#b5403a") + poly([(0, -38), (8, -42), (8, -34)], "#b5403a") + line([(0, -32), (0, 2)], "#ffffff", 2)
    out += person(252, 132, 1.18, "#ffffff", "#2b2b2b", look=-1, mood="sad", lean=-5, arms=((-18, -20, -30, -6), (18, -24, 28, -34)), hold=vest,
                  front=ellipse(32, -40, 19, 5, "#c9c9c9") + rect(24, -54, 14, 13, "#ffffff", 3, "#c9c9c9", 1))
    return out


def supermarche():
    out = rect(0, 0, 320, 220, "#eef3ea") + rect(0, 178, 320, 42, "#d5d2c9")
    for y in (18, 66, 114):
        out += rect(8, y + 38, 168, 7, "#b48a5f")
    for k, c in enumerate(("#e2574c", "#f2b134", "#4f86c6", "#7fb37a", "#b98fc4", "#e88fb0", "#5aa7a7")):
        out += rect(14 + k * 23, 22 + (k % 2) * 6, 17, 34 - (k % 2) * 6, c, 2)
        out += rect(14 + k * 23, 74 + (k % 3) * 4, 17, 30 - (k % 3) * 4, ("#f2b134", "#7fb37a", "#e2574c")[k % 3], 6 if k % 2 else 2)
    out += rect(8, 118, 168, 42, "#c8956a", 3) + rect(8, 152, 168, 28, "#a8754a")
    for k in range(14):
        x, y = 20 + (k % 7) * 22.5 + (k // 7) * 5, 144 - (k // 7) * 14
        out += circle(x, y, 8.6, "#d8453b" if k % 7 < 4 else "#8fbf5a") + line([(x, y - 8), (x + 2, y - 11)], "#6b4c35", 1.6)
    out += rect(190, 14, 118, 28, "#4b9b6a", 5) + text(249, 35, "超市", 20, "#ffffff")
    out += person(182, 136, 1.15, "#5aa7a7", "#4a5d7a", style="long", look=-1, arms=((-18, -22, -32, -14), (14, -20, 20, 2)), skirt="#6b5b95", front=circle(-37, -19, 8, "#d8453b") + line([(-37, -27), (-35, -31)], "#6b4c35", 1.6))
    choco = rect(-39, -26, 17, 11, "#6b4226", 1.5) + rect(-39, -26, 8, 11, "#f2b134", 1.5)
    cart = path("M214 124 l10 0 l8 44 h60 l10 -36 h-76", "none", "#7a8288", 3.4) + "".join(line([(234 + k * 13, 132), (238 + k * 11, 167)], "#9aa2a8", 1.4) for k in range(5)) + \
        line([(228, 150), (298, 150)], "#9aa2a8", 1.4) + line([(236, 168), (232, 184), (292, 184)], "#7a8288", 3) + circle(240, 192, 6, "#333") + circle(286, 192, 6, "#333")
    out += rect(242, 140, 20, 26, "#e9c46a", 2) + circle(274, 156, 9, "#8fbf5a") + rect(262, 128, 12, 38, "#dff0f7", 3, "#9cc0d0")
    out += person(304, 146, .86, "#e2574c", "#3b4a63", look=-1, mood="smile", hair="#3a2a22", arms=((-14, -28, -24, -24), (-18, -32, -32, -22)), front=choco + circle(-32, -18, 4.4, SKIN))
    return out + cart


SCENES = {f.__name__: f for f in (anniversaire, pluie, cuisine, gare, parc, bureau, hopital, demenagement, restaurant, supermarche)}


def svg(name, scenes=None):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">%s</svg>' % (scenes or SCENES)[name]()


def main(args, doc=__doc__, scenes=SCENES, tool="oral", part="img"):
    """scenes: the pictures of the exercises part of the tool (also outils/scenes_ecrit.py)."""
    if args[:1] == ["voir"] and len(args) == 2:
        os.makedirs(args[1], exist_ok=True)
        for name in scenes:
            io.open(os.path.join(args[1], name + ".svg"), "w", encoding="utf-8").write(svg(name, scenes))
        print("%d images dans %s" % (len(scenes), args[1]))
        return 0
    if args:
        print(doc)
        return 2
    sys.path.insert(0, HERE)
    T = importlib.import_module(tool)
    data = T.load()
    for it in data[part]:
        name = it["id"][len(part) + 1:]
        if name in scenes:
            it["svg"] = svg(name, scenes)
    T.dump(data)
    print("images : %d" % sum(1 for it in data[part] if it.get("svg")))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
