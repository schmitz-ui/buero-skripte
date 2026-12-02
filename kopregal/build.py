#!/usr/bin/env python3
"""Bauanleitung Kopregal 20 Fächer: erzeugt HTML mit SVG-Zeichnungen (Hausstil architekt schmitz).

Aufruf: python3 build.py <fonts_dir> <logo_svg | - für ohne Bürokopf> <out_html>
"""
import base64
import math
import os
import sys

FONTS, LOGO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
DATUM = "02.12.2026"
PT = 0.3528  # mm je pt

# ---------------------------------------------------------------- Konstruktionsmaße (mm)
T = 11.0          # Materialdicke Eiche massiv (aus Außen- und Fachmaßen errechnet)
B, H, D = 455.0, 666.0, 112.0
FB, FH = 100.0, 120.0         # lichte Fachbreite / Fachhöhe (Herstellerangabe 10 x 12 cm)
RW = 6.0                       # Rückwand Furniersperrholz
FW = 6.0                       # Falzbreite (in die Materialdicke)
FT = 12.0                      # Falztiefe von hinten: Rückwand 6 + Fuge 6
LIP = T - FW                   # verbleibende Lippe 5
NUT = 4.0                      # Nuttiefe in Rahmen
STOP = 5.0                     # Nut vorn gestoppt
DI = D - FT                    # Tiefe Innenteile 100 (= Fachtiefe)
SL = DI / 2                    # Schlitztiefe 50
COLS, ROWS = 4, 5
XS = [T + i * (FB + T) for i in range(COLS)]          # linke Lichtkante je Spalte
YS = [T + j * (FH + T) for j in range(ROWS)]          # untere Lichtkante je Reihe (von unten)
DIV_X = [x + FB for x in XS[:-1]]                     # linke Kante Trennwände (Korpusmaß)
SHF_Y = [y + FH for y in YS[:-1]]                     # Unterkante Fachböden (Korpusmaß)
LF = B - 2 * T + 2 * NUT                              # Fachboden 441
LT = H - 2 * T + 2 * NUT                              # Trennwand 652
RW_B, RW_H = B - 2 * LIP - 1, H - 2 * LIP - 1         # Rückwand 444 x 655
HL_L, HL_H = RW_B, 40.0                               # Aufhängeleiste 444 x 40 x 6
HL_Y = H - LIP - 1 - HL_H                             # Unterkante Aufhängeleiste 620
BO_X, BO_Y = T + FB / 2, 640.0                        # Bohrung Fach A1 (D1 gespiegelt)


def fmt(v):
    v = round(v, 1)
    return str(int(v)) if v == int(v) else str(v).replace(".", ",")


# ---------------------------------------------------------------- SVG-Werkzeug
class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.el = w, h, []

    def add(self, s):
        self.el.append(s)

    def line(self, x1, y1, x2, y2, w=0.25, c="#000", dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" stroke="{c}" stroke-width="{w}"{d} stroke-linecap="butt"/>')

    def poly(self, pts, w=0.25, fill="none", c="#000", dash=None, closed=True):
        p = " ".join(f"{x:.3f},{y:.3f}" for x, y in pts)
        tag = "polygon" if closed else "polyline"
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<{tag} points="{p}" fill="{fill}" stroke="{c}" stroke-width="{w}"{d} stroke-linejoin="miter"/>')

    def text(self, x, y, s, pt=6.5, anchor="start", weight=400, c="#000", rot=0):
        tr = f' transform="rotate({rot} {x:.3f} {y:.3f})"' if rot else ""
        self.add(f'<text x="{x:.3f}" y="{y:.3f}" font-size="{pt * PT:.3f}" text-anchor="{anchor}" '
                 f'font-weight="{weight}" fill="{c}"{tr}>{s}</text>')

    def render(self):
        defs = ('<defs><pattern id="hatch" width="1.2" height="1.2" patternUnits="userSpaceOnUse" '
                'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.2" stroke="#666" stroke-width="0.12"/>'
                '</pattern></defs>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}mm" height="{self.h}mm" '
                f'viewBox="0 0 {self.w} {self.h}" font-family="Fira Sans, Arial">{defs}' + "".join(self.el) + "</svg>")


class View:
    """Modellkoordinaten (mm, y nach oben) -> Papier (mm)."""

    def __init__(self, svg, ox, oy, s):
        self.g, self.ox, self.oy, self.s = svg, ox, oy, s

    def X(self, x):
        return self.ox + x * self.s

    def Y(self, y):
        return self.oy - y * self.s

    def P(self, pts):
        return [(self.X(x), self.Y(y)) for x, y in pts]

    def rect(self, x1, y1, x2, y2, **k):
        self.g.poly(self.P([(x1, y1), (x2, y1), (x2, y2), (x1, y2)]), **k)

    def poly(self, pts, **k):
        self.g.poly(self.P(pts), **k)

    def line(self, x1, y1, x2, y2, **k):
        self.g.line(self.X(x1), self.Y(y1), self.X(x2), self.Y(y2), **k)

    # Maßketten mit Schrägstrichen (Architektenbemaßung)
    def dim_h(self, xs, y_obj, yp, shift=None, pt=5.5, ext=True, below=False):
        g, shift = self.g, shift or {}
        g.line(self.X(xs[0]) - 1.5, yp, self.X(xs[-1]) + 1.5, yp, w=0.18)
        yo = self.Y(y_obj) if y_obj is not None else None
        for x in xs:
            px = self.X(x)
            g.line(px - 0.8, yp + 0.8, px + 0.8, yp - 0.8, w=0.4)
            if ext and yo is not None:
                a, b = (yo + 0.8, yp + 1.5) if yp > yo else (yo - 0.8, yp - 1.5)
                g.line(px, a, px, b, w=0.13, c="#666")
        for i in range(len(xs) - 1):
            mx = (self.X(xs[i]) + self.X(xs[i + 1])) / 2 + shift.get(i, 0)
            ty = yp + pt * PT + 0.6 if below else yp - 0.7
            g.text(mx, ty, fmt(xs[i + 1] - xs[i]), pt=pt, anchor="middle")

    def dim_v(self, ys, x_obj, xp, shift=None, pt=5.5, ext=True, right=False):
        g, shift = self.g, shift or {}
        g.line(xp, self.Y(ys[0]) + 1.5, xp, self.Y(ys[-1]) - 1.5, w=0.18)
        xo = self.X(x_obj) if x_obj is not None else None
        for y in ys:
            py = self.Y(y)
            g.line(xp - 0.8, py + 0.8, xp + 0.8, py - 0.8, w=0.4)
            if ext and xo is not None:
                a, b = (xo + 0.8, xp + 1.5) if xp > xo else (xo - 0.8, xp - 1.5)
                g.line(a, py, b, py, w=0.13, c="#666")
        for i in range(len(ys) - 1):
            my = (self.Y(ys[i]) + self.Y(ys[i + 1])) / 2 + shift.get(i, 0)
            tx = xp + pt * PT + 0.5 if right else xp - 0.7
            g.text(tx, my, fmt(ys[i + 1] - ys[i]), pt=pt, anchor="middle", rot=-90)


def label(svg, x, y, title, scale):
    svg.text(x, y, f'{title}<tspan fill="#666" font-weight="300"> · M {scale}</tspan>', pt=8, weight=500)


def note(svg, x1, y1, x2, y2, s, anchor="start", pt=6):
    """Hinweislinie mit Punkt am Bauteil."""
    svg.add(f'<circle cx="{x1:.3f}" cy="{y1:.3f}" r="0.45" fill="#000"/>')
    svg.line(x1, y1, x2, y2, w=0.15)
    dx = 1 if anchor == "start" else -1
    svg.text(x2 + dx, y2 + 0.8, s, pt=pt, anchor=anchor)


def breakline_v(svg, x, y1, y2):
    m = (y1 + y2) / 2
    svg.poly([(x, y1 - 1.5), (x, m - 2), (x - 1.2, m - 0.8), (x + 1.2, m + 0.8), (x, m + 2), (x, y2 + 1.5)],
             w=0.18, closed=False)


def breakline_h(svg, y, x1, x2):
    m = (x1 + x2) / 2
    svg.poly([(x1 - 1.5, y), (m - 2, y), (m - 0.8, y - 1.2), (m + 0.8, y + 1.2), (m + 2, y), (x2 + 1.5, y)],
             w=0.18, closed=False)


WOOD = dict(fill="#E6E6E6", w=0.4)
PLY = dict(fill="url(#hatch)", w=0.4)


def section_mark(svg, x, y, letter, dx, dy):
    """Schnittkennzeichen: kurzer kräftiger Strich, Pfeil in Blickrichtung, Buchstabe."""
    if dx:  # Schnittlinie senkrecht, Blick in x
        svg.line(x, y - 3, x, y + 3, w=0.6)
        svg.poly([(x, y), (x + 3 * dx, y)], w=0.25, closed=False)
        svg.poly([(x + 3 * dx, y - 0.7), (x + 4.4 * dx, y), (x + 3 * dx, y + 0.7)], w=0.1, fill="#000")
        svg.text(x + 2.2 * dx, y - 1.4, letter, pt=7, weight=500, anchor="middle")
    else:
        svg.line(x - 3, y, x + 3, y, w=0.6)
        svg.poly([(x, y), (x, y + 3 * dy)], w=0.25, closed=False)
        svg.poly([(x - 0.7, y + 3 * dy), (x, y + 4.4 * dy), (x + 0.7, y + 3 * dy)], w=0.1, fill="#000")
        svg.text(x - 1.8, y + 2.8 * dy, letter, pt=7, weight=500, anchor="end")


# ================================================================ Seite 1: Ansicht, Schnitte
def page1():
    g = Svg(165, 194)
    s = 0.2
    v = View(g, 22, 13 + H * s, s)
    label(g, 0, 3.5, "Ansicht von vorn", "1:5")
    # Korpus außen
    v.rect(0, 0, B, H, w=0.5)
    # Fächer (Lichtöffnungen)
    for x in XS:
        for y in YS:
            v.rect(x, y, x + FB, y + FH, w=0.3)
    # Gehrungen sichtbar an der Vorderkante
    for (x0, y0, x1, y1) in [(0, 0, T, T), (B, 0, B - T, T), (0, H, T, H - T), (B, H, B - T, H - T)]:
        v.line(x0, y0, x1, y1, w=0.18)
    # Fachbezeichnung
    for i, x in enumerate(XS):
        g.text(v.X(x + FB / 2), v.Y(H) - 1.6, "ABCD"[i], pt=6, anchor="middle", c="#666")
    for j, y in enumerate(YS):
        g.text(v.X(0) - 1.6, v.Y(y + FH / 2) + 0.8, str(ROWS - j), pt=6, anchor="end", c="#666")
    # Maßketten
    xs = [0]
    for x in XS:
        xs += [x, x + FB]
    xs.append(B)
    v.dim_h(xs, 0, v.Y(0) + 6)
    v.dim_h([0, B], 0, v.Y(0) + 12)
    ys = [0]
    for y in YS:
        ys += [y, y + FH]
    ys.append(H)
    v.dim_v(ys, B, v.X(B) + 6, right=True)
    v.dim_v([0, H], B, v.X(B) + 12, right=True)
    # Schnittkennzeichen A-A (senkrecht durch Spalte B, Blick nach rechts) und B-B
    xa = v.X(XS[1] + FB * 0.72)
    section_mark(g, xa, v.Y(H) - 5.5, "A", 1, 0)
    section_mark(g, xa, v.Y(0) + 15.5, "A", 1, 0)
    g.line(xa, v.Y(H) - 2.5, xa, v.Y(0) + 2.5, w=0.15, dash="4 0.8 0.6 0.8")
    yb = v.Y(YS[2] + FH * 0.3)
    section_mark(g, v.X(0) - 9, yb, "B", 0, 1)
    section_mark(g, v.X(B) + 19, yb, "B", 0, 1)
    g.line(v.X(0) - 4, yb, v.X(B) + 2, yb, w=0.15, dash="4 0.8 0.6 0.8")

    # ---------------- Schnitt A-A (z nach rechts = Tiefe, vorn links)
    ox = 139
    a = View(g, ox, v.oy, s)
    label(g, ox - 4, 3.5, "Schnitt A-A", "1:5")
    a.poly([(0, 0), (D, 0), (D, LIP), (DI, LIP), (DI, T), (0, T)], **WOOD)
    a.poly([(0, H), (D, H), (D, H - LIP), (DI, H - LIP), (DI, H - T), (0, H - T)], **WOOD)
    a.rect(DI, LIP + 0.5, DI + RW, H - LIP - 0.5, **PLY)
    a.rect(DI + RW, HL_Y, D, HL_Y + HL_H, **WOOD)
    for y in SHF_Y:
        a.rect(0, y, DI, y + T, **WOOD)
    a.line(0, T, 0, H - T, w=0.3)  # Vorderkante Trennwand dahinter
    a.dim_h([0, DI, D], 0, a.Y(0) + 6, shift={1: 1.2})
    a.dim_h([0, D], 0, a.Y(0) + 12)
    g.text(a.X(0), a.Y(0) + 17.5, "vorn", pt=6, c="#666")
    g.text(a.X(D), a.Y(0) + 17.5, "Wand", pt=6, c="#666", anchor="end")

    # ---------------- Schnitt B-B (Grundriss, vorn unten)
    top = 169
    label(g, 0, top - 4.5, "Schnitt B-B", "1:5")
    p = View(g, 22, top + D * s, s)   # y = Tiefe z, z=0 vorn unten
    for side in (0, 1):
        if side == 0:
            pts = [(0, 0), (T, 0), (T, DI), (LIP, DI), (LIP, D), (0, D)]
        else:
            pts = [(B, 0), (B - T, 0), (B - T, DI), (B - LIP, DI), (B - LIP, D), (B, D)]
        p.poly(pts, **WOOD)
    for x in DIV_X:
        p.rect(x, 0, x + T, DI, **WOOD)
    p.rect(LIP + 0.5, DI, B - LIP - 0.5, DI + RW, **PLY)
    p.line(T, 0, B - T, 0, w=0.25)  # Vorderkante Fachboden darunter
    p.dim_v([0, DI, D], 0, p.X(0) - 6, shift={1: -2.4})
    p.dim_v([0, D], 0, p.X(0) - 12)
    g.text(p.X(B) + 2, p.Y(0) + 0.8, "vorn", pt=6, c="#666")
    g.text(p.X(B) + 2, p.Y(D) + 0.8, "Wand", pt=6, c="#666")
    note(g, p.X(DIV_X[2] + 6), p.Y(DI * 0.4), p.X(B) + 16, p.Y(DI * 0.4), "Trennwand 11")
    note(g, p.X(B - LIP - 3), p.Y(DI + 3), p.X(B) + 16, p.Y(D) + 5, "Rückwand 6 im Falz 6 × 12")
    note(g, p.X(B - 4), p.Y(DI * 0.15), p.X(B) + 16, p.Y(DI * 0.15), "Seite 11")
    return g.render()


# ================================================================ Seite 2: Details
def page2():
    g = Svg(165, 242)
    # ---------- D1 Horizontalschnitt Anschluss Fachboden an Seite, M 1:1
    label(g, 0, 3.5, "Detail 1 · Fachboden an Seite", "1:1")
    v = View(g, 14, 16 + D, 1.0)   # x quer, y = Tiefe (vorn unten, Wand oben)
    xe = 46  # Bruchkante
    v.poly([(0, 0), (T, 0), (T, STOP), (T - NUT, STOP), (T - NUT, DI), (LIP, DI), (LIP, D), (0, D)], **WOOD)
    v.poly([(T, 0), (xe, 0), (xe, DI), (T - NUT, DI), (T - NUT, STOP), (T, STOP)], fill="#F5F5F5", w=0.4)
    v.poly([(LIP + 0.5, DI), (xe, DI), (xe, DI + RW), (LIP + 0.5, DI + RW)], **PLY)
    g.line(v.X(LIP), v.Y(D), v.X(xe), v.Y(D), w=0.15, dash="3 0.8 0.6 0.8")
    breakline_v(g, v.X(xe), v.Y(0), v.Y(D))
    v.dim_h([0, T - NUT, T], 0, v.Y(0) + 6, shift={1: 1.6})
    v.dim_h([0, LIP, T], D, v.Y(D) - 6)
    v.dim_v([0, STOP, DI, DI + RW, D], 0, v.X(0) - 6)
    tx = v.X(xe) + 6
    note(g, v.X(25), v.Y(DI + 3), tx, v.Y(DI + 3), "Rückwand 6, im Falz 6 × 12")
    g.text(tx + 1, v.Y(D) + 0.3, "Fuge 6 zur Wand, Raum für Aufhängeleiste", pt=6, c="#666")
    note(g, v.X(3), v.Y(80), tx, v.Y(75), "Seite, Eiche 11")
    note(g, v.X(30), v.Y(50), tx, v.Y(50), "Fachboden, Eiche 11")
    note(g, v.X(T - 2), v.Y(30), tx, v.Y(30), "Nut 11 × 4, von hinten gefräst")
    note(g, v.X(T - 1.5), v.Y(2.5), tx, v.Y(10), "Ausklinkung 4 × 5 am Fachboden")
    for i, t_ in enumerate(("Nut endet 5 mm vor der Vorderkante,", "Nutende eckig ausstechen")):
        g.text(tx + 1, v.Y(10) + 3.6 + i * 2.6, t_, pt=6, c="#666")
    g.text(v.X(0) - 8, v.Y(0) + 12, "Horizontalschnitt in Höhe eines Fachbodens, vorn unten, Wand oben",
           pt=6, c="#666")

    # ---------- D2 Gehrungsecke mit Gehrungsfedern
    x0 = 116
    label(g, x0 - 6, 3.5, "Detail 2 · Gehrungsecke", "1:1")
    c = View(g, x0, 46, 1.0)
    L = 32
    c.poly([(0, 0), (L, 0), (L, T), (T, T), (T, L), (0, L)], **WOOD)
    breakline_h(g, c.Y(L), c.X(0), c.X(T))
    breakline_v(g, c.X(L), c.Y(T), c.Y(0))
    c.line(0, 0, T, T, w=0.3)
    c.poly([(0, 0), (T, 0), (0, T)], w=0.25, dash="1 0.6", fill="none")
    c.dim_h([0, T], 0, c.Y(0) + 6)
    c.dim_v([0, T], 0, c.X(0) - 6)
    note(g, c.X(3), c.Y(3), c.X(L) - 6, c.Y(L) + 3, "Gehrungsfeder")
    g.text(c.X(L) - 5, c.Y(L) + 6.4, "3 mm, Schenkel 11", pt=6, c="#666")
    g.text(c.X(0) - 8, c.Y(0) + 11.5, "Ansicht von vorn, Feder verdeckt", pt=6, c="#666")
    sv = View(g, x0 - 8, 88, 0.5)
    sv.rect(0, 0, D, 36, w=0.4, fill="#F5F5F5")
    breakline_h(g, sv.Y(36), sv.X(0), sv.X(D))
    sv.line(0, T, D, T, w=0.15, dash="1 0.6")
    for zc in (15, D / 2, D - 15):
        sv.rect(zc - 1.5, 0, zc + 1.5, T, w=0.3, fill="#E6E6E6")
    sv.dim_h([0, 15, D / 2, D - 15, D], 0, sv.Y(0) + 6)
    g.text(sv.X(0), sv.Y(0) + 11.5, "Seitenansicht der Ecke · M 1:2", pt=6, c="#666")
    g.text(sv.X(0), sv.Y(0) + 14.1, "Maße bis Federmitte, ab Vorderkante", pt=6, c="#666")

    # ---------- D3 Kreuzschlitz (Steckverbindung), M 1:2
    R2 = 148
    label(g, 0, R2 + 3.5, "Detail 3 · Kreuzschlitz", "1:2")
    s = 0.5
    Lp = 70
    f = View(g, 8, R2 + 14 + DI * s, s)
    f.poly([(0, 0), (Lp, 0), (Lp, DI), (29 + T, DI), (29 + T, DI - SL), (29, DI - SL), (29, DI), (0, DI)],
           fill="#F5F5F5", w=0.4)
    breakline_v(g, f.X(0), f.Y(0), f.Y(DI))
    breakline_v(g, f.X(Lp), f.Y(0), f.Y(DI))
    f.dim_h([29, 29 + T], DI, f.Y(DI) - 4)
    f.dim_v([0, DI - SL, DI], Lp, f.X(Lp) + 4, right=True)
    g.text(f.X(0), f.Y(0) + 5, "Fachboden: Schlitz von hinten", pt=6.5)
    g.text(f.X(0), f.Y(0) + 7.8, "Draufsicht, hinten oben", pt=6, c="#666")
    t = View(g, 58, R2 + 14 + DI * s, s)
    t.poly([(0, 0), (29, 0), (29, SL), (29 + T, SL), (29 + T, 0), (Lp, 0), (Lp, DI), (0, DI)],
           fill="#F5F5F5", w=0.4)
    breakline_v(g, t.X(0), t.Y(0), t.Y(DI))
    breakline_v(g, t.X(Lp), t.Y(0), t.Y(DI))
    t.dim_h([29, 29 + T], 0, t.Y(0) + 4, below=True)
    t.dim_v([0, SL, DI], Lp, t.X(Lp) + 4, right=True)
    g.text(t.X(0), t.Y(0) + 9.5, "Trennwand: Schlitz von vorn", pt=6.5)
    g.text(t.X(0), t.Y(0) + 12.3, "Seitenansicht, vorn unten", pt=6, c="#666")

    # ---------- D4 Rückansicht und Aufhängung M 1:10
    x4 = 109
    label(g, x4 - 4, R2 + 3.5, "Detail 4 · Aufhängung", "1:10")
    r = View(g, x4, R2 + 14 + H * 0.1, 0.1)
    r.rect(0, 0, B, H, w=0.4)
    r.rect(LIP + 0.5, LIP + 0.5, B - LIP - 0.5, H - LIP - 0.5, w=0.2, fill="url(#hatch)")
    r.rect(LIP + 0.5, HL_Y, LIP + 0.5 + HL_L, HL_Y + HL_H, w=0.3, fill="#E6E6E6")
    for hx in (BO_X, B - BO_X):
        g.add(f'<circle cx="{r.X(hx):.3f}" cy="{r.Y(BO_Y):.3f}" r="0.9" fill="#fff" stroke="#000" stroke-width="0.25"/>')
    r.dim_h([0, BO_X, B - BO_X, B], H, r.Y(H) - 4)
    r.dim_v([BO_Y, H], B, r.X(B) + 4, right=True)
    lines = [("Rückansicht, Fach A1 hier rechts", "#666"),
             ("Aufhängeleiste Eiche 444 × 40 × 6 mm", "#000"),
             ("2 Bohrungen Ø 5 mm, angesenkt", "#000")]
    for i, (t_, col) in enumerate(lines):
        g.text(r.X(0), r.Y(0) + 4.5 + i * 2.9, t_, pt=6.5 if col == "#000" else 6, c=col)
    return g.render()


# ================================================================ Seite 3: Einzelteile
def part(g, top, title, n, L, W, dims, slots, slot_from, notch=False, frame=False, info=""):
    s = 0.2
    v = View(g, 8, top + 16 + W * s, s)   # x = Länge, y = Tiefe, vorn unten, hinten oben
    g.text(0, top + 3, f'{title}<tspan fill="#666" font-weight="300"> · {n} Stück · {fmt(L)} × {fmt(W)} × {fmt(T)} mm · M 1:5</tspan>',
           pt=8, weight=500)
    if info:
        g.text(0, top + 6.6, info, pt=6.5, c="#666")
    if notch:
        pts = [(NUT, 0), (L - NUT, 0), (L - NUT, STOP), (L, STOP), (L, W), (0, W), (0, STOP), (NUT, STOP)]
    else:
        pts = [(0, 0), (L, 0), (L, W), (0, W)]
    v.poly(pts, w=0.4, fill="#F5F5F5")
    for a, b in slots:
        if slot_from == "hinten":
            v.poly([(a, W), (a, W - SL), (b, W - SL), (b, W)], w=0.3, fill="#fff", closed=False)
            v.line(a + 0.4, W, b - 0.4, W, w=0.6, c="#F5F5F5")
            v.line(a, W, b, W, w=0.4, c="#fff")
        elif slot_from == "vorn":
            v.poly([(a, 0), (a, SL), (b, SL), (b, 0)], w=0.3, fill="#fff", closed=False)
            v.line(a, 0, b, 0, w=0.4, c="#fff")
        else:  # gestoppte Nut im Rahmenteil, von hinten bis 5 mm vor vorn
            v.poly([(a, D), (a, STOP), (b, STOP), (b, D)], w=0.25, fill="#E6E6E6", closed=False)
    if frame:
        v.line(T, 0, T, W, w=0.2, dash="1.2 0.6")
        v.line(L - T, 0, L - T, W, w=0.2, dash="1.2 0.6")
        v.line(0, W - FT, L, W - FT, w=0.2, dash="1.2 0.6")
    v.dim_h(dims, W, v.Y(W) - 3.5)
    v.dim_h([0, L], 0, v.Y(0) + 4, below=True)
    if frame:
        v.dim_v([0, STOP, W - FT, W], L, v.X(L) + 4, right=True, shift={0: -1.6})
    elif notch:
        lab = [0, STOP, SL, W] if slot_from == "vorn" else [0, STOP, W - SL, W]
        v.dim_v(lab, L, v.X(L) + 4, right=True, shift={0: -1.6})
    g.text(v.X(L) + 9, v.Y(W) + 1.2, "hinten", pt=5.5, c="#666")
    g.text(v.X(L) + 9, v.Y(0) + 0.6, "vorn", pt=5.5, c="#666")


def page3():
    g = Svg(165, 206)
    chain = lambda pos, L, off: [0] + sum([[p - off, p - off + T] for p in pos], []) + [L]
    part(g, 0, "Pos. 1 · Seite", 2, H, D, chain(SHF_Y, H, 0), [(p, p + T) for p in SHF_Y], "nut", frame=True,
         info="Innenseite: Gehrung 45° beidseitig (gestrichelt Innenkante), Falz 6 × 12 hinten, Nuten 11 × 4 gestoppt")
    part(g, 52, "Pos. 2 · Boden und Deckel", 2, B, D, chain(DIV_X, B, 0), [(p, p + T) for p in DIV_X], "nut",
         frame=True, info="wie Pos. 1, Nuten für die Trennwände")
    pf = [x - T + NUT for x in DIV_X]
    part(g, 104, "Pos. 3 · Fachboden", 4, LF, DI, chain(pf, LF, 0), [(p, p + T) for p in pf], "hinten", notch=True,
         info="3 Schlitze 11 × 50 von hinten, vorn an beiden Enden Ausklinkung 4 × 5")
    pt_ = [y - T + NUT for y in SHF_Y]
    part(g, 156, "Pos. 4 · Trennwand", 3, LT, DI, chain(pt_, LT, 0), [(p, p + T) for p in pt_], "vorn", notch=True,
         info="4 Schlitze 11 × 50 von vorn, vorn an beiden Enden Ausklinkung 4 × 5")
    return g.render()


# ================================================================ HTML
def font_face():
    css = ""
    for w in (300, 400, 500, 700):
        p = os.path.join(FONTS, f"fira-sans-latin-{w}-normal.woff2")
        b = base64.b64encode(open(p, "rb").read()).decode()
        css += f"@font-face{{font-family:'Fira Sans';font-weight:{w};src:url(data:font/woff2;base64,{b}) format('woff2');}}\n"
    return css


def logo():
    if LOGO != "-" and os.path.exists(LOGO):
        svg = open(LOGO, encoding="utf-8").read()
        svg = svg[svg.find("<svg"):]
        return svg.replace("<svg", '<svg style="height:9mm;width:auto;display:block"', 1)
    return '<div style="height:9mm;width:19mm;border:0.3pt dashed #666;font-size:6pt;color:#666;display:flex;align-items:center;justify-content:center">LOGO</div>'


CSS = """
@page{size:210mm 297mm;margin:0}
*{box-sizing:border-box}
body{margin:0;font-family:'Fira Sans',Arial,sans-serif;font-size:9.5pt;line-height:1.45;color:#000}
.page{width:210mm;height:297mm;position:relative;overflow:hidden;page-break-after:always}
.page:last-child{page-break-after:auto}
.head{position:absolute;top:15mm;left:25mm;right:20mm;display:flex;justify-content:space-between;align-items:center;
 padding-bottom:2.5mm;border-bottom:0.2pt solid #666}
.contact{text-align:right;font-size:7pt;line-height:1.35}
.contact .g{color:#666}
.main{position:absolute;top:36mm;left:25mm;width:165mm}
.foot{position:absolute;bottom:12mm;left:25mm;right:20mm;border-top:0.2pt solid #666;padding-top:1.2mm;
 font-size:7pt;font-weight:300;display:flex;justify-content:space-between}
h1{font-size:16pt;font-weight:700;margin:0 0 1mm 0;line-height:1.2}
.sub{color:#666;margin:0 0 4mm 0}
h2{font-family:'Fira Sans';font-weight:500;font-size:10pt;margin:6mm 0 1.5mm 0}
p{margin:0 0 2.5mm 0}
.kz{display:flex;gap:4mm;margin:0 0 5mm 0}
.kz div{flex:1;border-top:1pt solid #000;padding-top:1.2mm}
.kz .l{font-size:7.5pt;font-weight:300;color:#666;display:block}
.kz .v{font-size:11pt;font-weight:700;white-space:nowrap}
table{width:100%;border-collapse:collapse;font-size:9pt;line-height:1.3}
th{font-size:8pt;font-weight:700;text-align:left;border-bottom:1pt solid #000;padding:1.1mm 1.5mm}
td{padding:1.1mm 1.5mm;border-bottom:0.5pt solid #DDD;vertical-align:top}
tbody tr:nth-child(even) td{background:#F5F5F5}
td.n{font-size:8pt;color:#666;white-space:nowrap}
td.r,th.r{text-align:right;white-space:nowrap}
tr.band td{background:#000 !important;color:#fff;font-size:8.5pt;font-weight:700}
ol{margin:0;padding-left:5mm}
ol li{margin:0 0 0.8mm 0;padding-left:1mm}
.hint{font-size:8pt;color:#666;margin-top:4mm}
.hint b{font-weight:500;color:#666}
.small{font-size:7pt;font-weight:300;color:#666;margin-top:3mm;line-height:1.4}
"""


def page(n, total, body):
    if LOGO == "-":  # privater Werkplan ohne Bürokopf
        return f"""<div class="page"><div class="main" style="top:18mm">{body}</div>
<div class="foot"><span>{DATUM}</span><span>Seite {n} von {total}</span></div></div>"""
    return f"""<div class="page">
<div class="head"><div>{logo()}</div>
<div class="contact">Schlossstraße 251 · 41238 Mönchengladbach<br>
<span class="g">T +49 (0)2166 13 67 920 · M +49 (0)1514 20 100 30</span><br>
<span class="g">mail@schmitz-architekt.net · www.schmitz-architekt.net</span></div></div>
<div class="main">{body}</div>
<div class="foot"><span>{DATUM}</span><span>Seite {n} von {total}</span></div></div>"""


P1 = f"""<h1>Kopregal mit 20 Fächern · Bauanleitung</h1>
<p class="sub">Wandregal nach Art eines Setzkastens · Eiche massiv, geölt · Werkplan für die Schreinerei</p>
<div class="kz"><div><span class="l">Außenmaß B × H × T</span><span class="v">455 × 666 × 112 mm</span></div>
<div><span class="l">Fächer</span><span class="v">20 (4 × 5)</span></div>
<div><span class="l">Lichtmaß je Fach</span><span class="v">100 × 120 × 100 mm</span></div>
<div><span class="l">Gewicht</span><span class="v">ca. 6 kg</span></div></div>
{page1()}
<p class="hint" style="margin-top:2mm"><b>Hinweis</b> Außen- und Fachmaße nach Herstellerangabe zum Kopregal SÆTTER 5 (saetter.dk: 45,5 × 66,7 × 11,2 cm,
Fach 10 × 12 × 10 cm). Daraus errechnet sich die Materialdicke 11 mm; Höhe 666 mm (Herstellerangabe gerundet). Konstruktion und Holzverbindungen sind eine
eigene Ausarbeitung. Alle Maße in mm.</p>"""

P2 = page2()
P3 = f"""{page3()}
<p class="hint"><b>Hinweis</b> Alle Maße in mm, Fertigmaße. Teile gezeichnet mit Blick auf die Innenseite bzw. Oberseite, Vorderkante unten.
Grau gefüllt: gestoppte Nut 11 × 4 mm. Schlitze auf Passung herstellen: Teile sollen sich mit leichtem Druck stecken lassen;
maßgeblich ist die tatsächlich gehobelte Materialdicke.</p>"""

ROWS_T = [
    ("1", "Seite", "2", "666", "112", "11", "Eiche massiv", "Gehrung, Falz, 4 Nuten"),
    ("2", "Boden, Deckel", "2", "455", "112", "11", "Eiche massiv", "Gehrung, Falz, 3 Nuten"),
    ("3", "Fachboden", "4", "441", "100", "11", "Eiche massiv", "3 Schlitze hinten, Ausklinkung"),
    ("4", "Trennwand", "3", "652", "100", "11", "Eiche massiv", "4 Schlitze vorn, Ausklinkung"),
    ("5", "Rückwand", "1", "655", "444", "6", "Sperrholz Eiche", "im Falz, geleimt und gestiftet"),
    ("6", "Aufhängeleiste", "1", "444", "40", "6", "Eiche massiv", "2 Bohrungen Ø 5 mm"),
    ("7", "Gehrungsfeder", "12", "20", "20", "3", "Eiche massiv", "Dreieck, bündig schneiden"),
]
tbl = "".join(f'<tr><td class="n">{r[0]}</td><td>{r[1]}</td><td class="r">{r[2]}</td><td class="r">{r[3]}</td>'
              f'<td class="r">{r[4]}</td><td class="r">{r[5]}</td><td>{r[6]}</td><td>{r[7]}</td></tr>' for r in ROWS_T)

P4 = f"""<h1 style="font-size:12pt">Stückliste und Arbeitsablauf</h1>
<p class="sub">Fertigmaße in mm · Länge in Faserrichtung</p>
<h2 style="margin-top:0">1. Stückliste</h2>
<table><thead><tr><th>Pos.</th><th>Bauteil</th><th class="r">Anz.</th><th class="r">Länge</th><th class="r">Breite</th>
<th class="r">Dicke</th><th>Material</th><th>Bearbeitung</th></tr></thead><tbody>{tbl}</tbody></table>
<p style="margin-top:2.5mm;font-size:8pt;color:#666">Massivholz netto ca. 0,62 m² in 11 mm, mit Verschnitt ca. 0,85 m² einplanen. Hilfsstoffe: Holzleim D3,
Stifte 1,2 × 18 mm, Hartwachsöl farblos, 2 Senkkopfschrauben 5 × 60 mm mit Dübeln passend zum Wanduntergrund.</p>
<h2>2. Arbeitsablauf</h2>
<ol>
<li>Eiche astarm, technisch getrocknet (8 bis 10 % Holzfeuchte), einige Tage in der Werkstatt akklimatisieren. Alle Teile in einem Durchgang auf 11,0 mm dickenhobeln.</li>
<li>Zuschnitt nach Stückliste. Seiten, Boden und Deckel möglichst fortlaufend aus einem Brett, damit die Maserung um die Ecken läuft. Gehrungen 45° auf Außenlänge.</li>
<li>Falz 6 × 12 mm (6 mm breit, 12 mm tief von hinten) an der Hinterkante innen an allen vier Rahmenteilen durchlaufend fräsen; er läuft in der Gehrung sauber aus.</li>
<li>Nuten 11 × 4 mm in Seiten, Boden und Deckel nach Pos. 1 und 2 von hinten fräsen, 5 mm vor der Vorderkante stoppen und das Nutende eckig ausstechen.</li>
<li>Fachböden und Trennwände: vorn an beiden Enden 4 × 5 mm ausklinken, Kreuzschlitze 11 × 50 mm herstellen (Fachböden von hinten, Trennwände von vorn). Probestecken.</li>
<li>Trockenmontage des gesamten Korpus mit Gitter, Passungen nacharbeiten. Alle Innenflächen vor dem Verleimen fertig schleifen (Korn 120, 180), Kanten leicht brechen.</li>
<li>Gitter zusammenstecken (Schlitze sparsam geleimt), in den Rahmen einsetzen, Gehrungen und Nuten leimen und mit Bandspanner spannen. Diagonalen prüfen: Soll je 806,6 mm.</li>
<li>Nach dem Abbinden je Ecke 3 Gehrungsfedern einsägen (Schlitten 45°, Federmitten 15 / 56 / 97 mm ab Vorderkante, Schenkel 11 mm), Federn einleimen, bündig schneiden und schleifen.</li>
<li>Rückwand in den Falz leimen und stiften, auch auf Fachböden und Trennwände; hinten bleibt eine 6 mm tiefe Fuge. Aufhängeleiste oben in die Fuge leimen, Bohrungen nach Detail 4.</li>
<li>Oberfläche: Hartwachsöl farblos in zwei Aufträgen, Zwischenschliff Korn 240.</li>
<li>Montage: Regal mit Wasserwaage ausrichten und mit 2 Schrauben 5 × 60 mm durch Rückwand und Aufhängeleiste in den Fächern A1 und D1 befestigen; Dübel nach Wanduntergrund wählen.</li>
</ol>
<p class="hint"><b>Hinweis</b> Maßgrundlage ist die Herstellerangabe auf saetter.dk (Bildschirmfoto der Produktseite, {DATUM}); die dänische
Produktseite nennt abweichend 44 × 63 × 10,5 cm. Konstruktion, Verbindungen und Aufhängung sind eine eigene Ausarbeitung. Nachbau nur zum privaten Gebrauch;
ein gewerblicher Nachbau kann Design- oder Urheberrechte berühren. Befestigung und Tragfähigkeit der Wand liegen beim Ausführenden.</p>
<p class="small">Quellen: saetter.dk/en/products/saetter-5-kopreol-saettekasse (Bildschirmfoto) · saetter.dk/products/saetter-5 (Websuche, {DATUM}).</p>"""

pages = [P1, P2, P3, P4]
html = (f"<!DOCTYPE html><html lang='de'><head><meta charset='utf-8'><title>Kopregal 20 Fächer · Bauanleitung</title>"
        f"<style>{font_face()}{CSS}</style></head><body>"
        + "".join(page(i + 1, len(pages), b) for i, b in enumerate(pages)) + "</body></html>")
open(OUT, "w", encoding="utf-8").write(html)
print("ok", OUT)
