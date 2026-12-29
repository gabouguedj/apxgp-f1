# -*- coding: utf-8 -*-
'LES STYLES DES TROIS PANNEAUX .'
import colorsys, json, os, sys, time
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
ICI = os.path.dirname(os.path.abspath(__file__)); FICHIER = os.environ.get("ACE_STYLE") or os.path.join(ICI, "style.json"); PLACES = ("gauche", "centre", "droite")

S = {
 "classique": {"nom": "Classique"},
 "cyberpunk": {"nom": "Cyberpunk", "nuit": ((8, 4, 20), (44, 20, 74)), "blanc": (240, 252, 255), "gris": (150, 190, 215), "bleu": (0, 240, 255), "jaune": (252, 238, 10), "etiquette": (252, 238, 10), "forme": "coupe", "matiere": "balayage", "decale": ((-.035, 0, (255, 0, 120)), (.035, 0, (0, 230, 255))), "lueur": .55, "vif": 1.0},
 "manga": {"nom": "Manga", "papier": (250, 248, 242), "encre": (12, 12, 16), "gris": (74, 74, 84), "bleu": (120, 205, 255), "jaune": (255, 226, 60), "etiquette": (255, 255, 255), "forme": "droit", "trait": 2.6, "matiere": "trame", "penche": .16, "contour": .07, "decale": ((.05, .05, (12, 12, 16)),)},
 "comics": {"nom": "Comics", "clair": (255, 196, 188), "nuit": ((16, 40, 120), (34, 84, 200)), "blanc": (255, 255, 255), "gris": (206, 222, 255), "bleu": (90, 220, 255), "jaune": (255, 222, 0), "etiquette": (255, 222, 0), "forme": "droit", "trait": 3.0, "encre": (10, 10, 20), "matiere": "points", "penche": .10, "contour": .08, "decale": ((.06, .06, (10, 10, 20)),), "vif": 1.0},
 "neon80": {"nom": "Néon 80", "nuit": ((22, 6, 48), (84, 22, 112)), "blanc": (255, 240, 255), "gris": (214, 168, 236), "bleu": (54, 226, 255), "jaune": (255, 122, 214), "etiquette": (255, 122, 214), "forme": "rond", "matiere": "grille", "degrade": ((255, 252, 205), (255, 160, 226)), "lueur": .75, "vif": 1.0},
 "arcade": {"nom": "Arcade", "nuit": ((6, 8, 28), (36, 44, 104)), "blanc": (255, 255, 255), "gris": (150, 168, 232), "bleu": (60, 188, 252), "jaune": (252, 224, 56), "etiquette": (252, 224, 56), "forme": "pixel", "matiere": "tube", "pixel": 1, "decale": ((.07, .07, (0, 0, 0)),), "vif": 1.0},
 "hologramme": {"nom": "Hologramme", "nuit": ((2, 16, 30), (8, 58, 86)), "blanc": (214, 250, 255), "gris": (112, 196, 222), "bleu": (72, 214, 255), "jaune": (128, 240, 255), "etiquette": (72, 214, 255), "forme": "coupe", "matiere": "holo", "lueur": .6},
 "scuderia": {"nom": "Scuderia", "nuit": ((16, 13, 13), (58, 44, 42)), "blanc": (255, 250, 240), "gris": (212, 190, 160), "bleu": (255, 204, 96), "jaune": (255, 196, 64), "etiquette": (240, 48, 44), "forme": "penche", "matiere": "carbone", "degrade": ((255, 255, 255), (226, 206, 170))},
}
ORDRE = list(S); cle = "classique"; T = {}; choix = {}; _m = [None]; tailles = {}
BORNES = {"gauche": (.6, 1.15), "centre": (.6, 1.2), "droite": (.6, 1.15)}
def taille(p): return tailles.get(p, 1.0)
def relire():
    """Vrai si le choix a changé."""
    try: m = os.stat(FICHIER).st_mtime_ns
    except OSError: m = 0
    if m == _m[0]: return False
    _m[0] = m
    try: j = json.load(open(FICHIER, encoding="utf-8")) if m else {}
    except Exception: j = {}
    a = dict(choix), dict(tailles); choix.clear(); choix.update({p: j[p] for p in PLACES if j.get(p) in S}); t = j.get("tailles") or {}; tailles.clear()
    for p in PLACES:
        if isinstance(t.get(p), (int, float)): tailles[p] = max(BORNES[p][0], min(BORNES[p][1], float(t[p])))
    return a != (choix, tailles)
def avec(place):
    """Le style de cette place ; rend le style d'avant."""
    global cle, T
    av = cle; k = place if place in S else choix.get(place, "classique") if place else "classique"
    if k != cle: cle = k; T = S[k]
    return av
def actif(): return cle != "classique"
def volet_ouvert(U):
    """La fenêtre du volet de gauche si elle est sortie, sinon None. Les panneaux du jeu passent alors derrière elle."""
    import ctypes as C
    U.FindWindowW.restype = C.c_void_p; U.FindWindowW.argtypes = [C.c_wchar_p, C.c_wchar_p]; h = U.FindWindowW(None, "ACE_volet_gauche")
    if not h: return None
    r = (C.c_long * 4)(); U.GetWindowRect(C.c_void_p(h), C.byref(r)); return h if r[0] > -60 else None
def dessus(U, h, montrer=False):
    """Garde un panneau au-dessus du jeu, mais jamais par-dessus le volet de gauche quand il est sorti."""
    import ctypes as C
    v = volet_ouvert(U); U.SetWindowPos(h, C.c_void_p(v or -1), 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x200 | (0x40 if montrer else 0))
def _ecrire(j):
    t = FICHIER + ".part"; json.dump(j, open(t, "w", encoding="utf-8")); os.replace(t, FICHIER); _m[0] = None; return j
def regler_taille(p, v):
    relire(); a, b = BORNES[p]; return _ecrire(dict({q: choix.get(q, "classique") for q in PLACES}, tailles=dict({q: taille(q) for q in PLACES}, **{p: max(a, min(b, round(v * 20) / 20.0))})))
def choisir(k, place="tout"):
    relire(); j = dict({p: choix.get(p, "classique") for p in PLACES}, tailles={p: taille(p) for p in PLACES}); j.update({p: k for p in (PLACES if place == "tout" else (place,))}); t = FICHIER + ".part"; json.dump(j, open(t, "w", encoding="utf-8")); os.replace(t, FICHIER); _m[0] = None; return j
def resume():
    relire(); v = {choix.get(p, "classique") for p in PLACES}; return S[v.pop()]["nom"] if len(v) == 1 else "Mélangé"

def _mel(a, b, k): return tuple(int(round(x + (y - x) * k)) for x, y in zip(a, b))
@lru_cache(4000)
def _teinte(k, c, role):
    t = S[k]; r = c[:3]; mx, mn = max(r), min(r); ch = mx - mn; h, s_, v = colorsys.rgb_to_hsv(*(x / 255.0 for x in r)); pap = t.get("papier"); texte = role != "fond"
    if mx <= 110:
        if role == "texte": return t.get("encre", (6, 6, 14))
        if ch > 30: return _mel(pap, tuple(int(255 * x) for x in colorsys.hsv_to_rgb(h, .8, 1)), .30) if pap else r
        return _mel(pap, (208, 208, 214), min(1, mx / 110)) if pap else _mel(*t["nuit"], min(1, mx / 100.0))
    if ch <= 45:
        if r == (250, 244, 228) and not texte: return t["etiquette"]
        if pap: return (t["encre"] if mx > 215 else t["gris"]) if texte else r
        return t["blanc"] if mx > 215 else t["gris"]
    d = h * 360
    if 180 <= d <= 255: r = t["bleu"]
    elif 44 <= d <= 58 and mx > 240 and mn < 60: r = t["jaune"]
    elif t.get("vif"): r = tuple(int(255 * x) for x in colorsys.hsv_to_rgb(h, min(1, s_ * 1.15), .84 if 170 < mx <= 235 and mn < 45 and (d < 15 or d > 340) else 1 if mx > 170 else v))
    if texte and t.get("clair") and (d < 20 or d > 340): return t["clair"]
    if pap and texte: h, s_, v = colorsys.rgb_to_hsv(*(x / 255.0 for x in r)); r = tuple(int(255 * x) for x in colorsys.hsv_to_rgb(h, 1, .45 if 18 < h * 360 < 170 else .66))
    elif pap and mx > 180 and (d < 12 or d > 345): r = (255, 84, 96)
    return r
def coul(c, role="fond"):
    if cle == "classique" or c is None: return c
    r = _teinte(cle, tuple(c), role); return r + tuple(c[3:]) if len(c) > 3 else r

def _contour(f, x0, y0, x1, y1, r):
    w, h = x1 - x0, y1 - y0
    if f == "coupe": c = min(r * .9, h * .42, w * .3); return [(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)]
    if f == "penche": c = min(h * .16, r * .34, w * .12); return [(x0 + c, y0), (x1, y0), (x1 - c, y1), (x0, y1)]
    if f == "pixel":
        p = max(2, min(r * .34, h * .14)); L = [(0, 2), (1, 2), (1, 1), (2, 1), (2, 0)]; q = [(x0 + a * p, y0 + b * p) for a, b in L]; q += [(x1 - a * p, y0 + b * p) for a, b in L[::-1]]; q += [(x1 - a * p, y1 - b * p) for a, b in L]; return q + [(x0 + a * p, y1 - b * p) for a, b in L[::-1]]
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def boite(o, x0, y0, x1, y1, r, c, bord, e):
    """Un cadre à la mode du style. Rend faux si c'est à l'outil de le faire."""
    if cle == "classique": return False
    z = o.k * 2; f = T["forme"]; x0, y0, x1, y1 = x0 * z, y0 * z, x1 * z, y1 * z; r *= z; e = max(1, e * z); c = coul(c); b = coul(bord, "bord") if bord else None
    if x1 - x0 < 2 or y1 - y0 < 2: return True
    en = T.get("trait"); petit = y1 - y0 < 12 * z
    if en and not petit: b2 = T["encre"]; g = en * z * .5
    elif b: b2, g = b, e
    else: b2, g = None, 0
    def trace(m, q):
        a = (x0 + m, y0 + m, x1 - m, y1 - m)
        if a[2] - a[0] < 2 or a[3] - a[1] < 2: return
        if f == "rond": o.d.rounded_rectangle(a, radius=max(0, r - m), fill=q)
        else: o.d.polygon(_contour(f, *a, max(0, r - m * .6)), fill=q)
    if b2: trace(0, tuple(b2[:3]) + (255,)); trace(g, c)
    else: trace(0, c)
    if en and b and not petit: trace(g, tuple(b[:3]) + (255,)); trace(g + e, c)
    if T.get("lueur") and b and not petit: o.L.append((x0, y0, x1, y1, r, b, e))
    return True

@lru_cache(40)
def _matiere(k, w, h, u):
    """(assombrir, éclaircir) : deux images en gris, posées sur tout ce qui est peint."""
    m = S[k].get("matiere"); a, b = Image.new("L", (w, h), 255), Image.new("L", (w, h), 0); d, e = ImageDraw.Draw(a), ImageDraw.Draw(b); q = max(1, int(round(u)))
    if m in ("balayage", "tube", "holo"):
        p = 2 * q + (m == "tube") * q
        for y in range(0, h, p): d.rectangle((0, y, w, y + max(0, q - 1)), fill={"balayage": 214, "tube": 190, "holo": 200}[m])
        if m == "balayage":
            for i in range(-h, w, int(150 * u)): e.line((i, h, i + h, 0), fill=20, width=int(26 * u))
        if m == "holo":
            for x in range(0, w, int(24 * u)): e.line((x, 0, x, h), fill=20)
            for y in range(0, h, int(24 * u)): e.line((0, y, w, y), fill=20)
    elif m in ("trame", "points"):
        p = (5.2 if m == "trame" else 7.0) * u
        for j in range(int(h / p) + 2):
            for i in range(int(w / p) + 2):
                k_ = (j * p / h) if m == "trame" else 1 - j * p / h; r = p * (.10 + .30 * k_); x, y = i * p + (j % 2) * p / 2, j * p
                (d if m == "trame" else e).ellipse((x - r, y - r, x + r, y + r), fill=232 if m == "trame" else 34)
    elif m == "grille":
        y0 = int(h * .55); n = 0; y = y0
        while y < h: e.line((0, y, w, y), fill=44, width=q); n += 1; y += int((3 + n * n * .9) * u)
        for i in range(-12, 13): e.line((w / 2 + i * w * .03, y0, w / 2 + i * w * .16, h), fill=44, width=q)
        for y in range(y0): e.line((0, y, w, y), fill=int(26 * y / max(1, y0)))
    elif m == "carbone":
        p = max(2, int(4 * u))
        for j in range(0, h, p):
            for i in range(0, w, p):
                if (i // p + j // p) % 2: d.rectangle((i, j, i + p - 1, j + p - 1), fill=196)
                else: e.line((i, j, i + p - 1, j), fill=16)
    return a, b
def matiere(o, im):
    """La matière et la lueur, une fois l'image réduite, avant les textes."""
    if cle == "classique": return im
    w, h = im.size; al = im.getchannel("A"); a, b = _matiere(cle, w, h, round(o.k, 2)); rgb = im.convert("RGB"); f = max(1, int(o.k * 4)); fonce = Image.merge("RGB", [a] * 3); clair = Image.merge("RGB", [b] * 3); rgb2 = ImageChops.add(ImageChops.multiply(rgb, fonce), clair)
    if T["matiere"] in ("carbone", "holo", "balayage", "tube"): rgb2 = Image.composite(rgb2, Image.blend(rgb, rgb2, .25), rgb.convert("L").point(lambda v: 255 if v < 90 else 0))
    if getattr(o, "net", None):
        m = Image.new("L", (w, h), 255); q = ImageDraw.Draw(m); [q.ellipse([v / 2 for v in z], fill=0) for z in o.net]; rgb2 = Image.composite(rgb2, rgb, m)
    if T.get("lueur") and o.L:
        g = Image.new("RGB", (w // f + 1, h // f + 1)); q = ImageDraw.Draw(g)
        for x0, y0, x1, y1, r, c, e in o.L: q.rectangle([v / 2 / f for v in (x0, y0, x1, y1)], outline=tuple(int(v * T["lueur"]) for v in c[:3]), width=1)
        rgb2 = ImageChops.add(rgb2, g.filter(ImageFilter.GaussianBlur(1.5)).resize((w + f, h + f), Image.BILINEAR).crop((0, 0, w, h)))
    return Image.merge("RGBA", (*rgb2.split(), al))

_MIN = 28
@lru_cache(900)
def _masque(k, t, chemin, px, an, contour):
    """(masque plein, masque avec contour, coin) d'un gros texte, penché ou en gros pixels selon le style."""
    f = ImageFont.truetype(chemin, px) if chemin else ImageFont.load_default(); st = S[k]; c = int(round(px * contour)); x0, y0, x1, y1 = f.getbbox(t, anchor=an); m = c + 2; w, h = x1 - x0 + 2 * m, y1 - y0 + 2 * m; im = Image.new("L", (max(1, w), max(1, h)), 0); ImageDraw.Draw(im).text((m - x0, m - y0), t, font=f, fill=255, anchor=an); gr = im
    if c: gr = Image.new("L", im.size, 0); ImageDraw.Draw(gr).text((m - x0, m - y0), t, font=f, fill=255, anchor=an, stroke_width=c)
    if st.get("penche"): q = st["penche"]; d = q * h / 2; gr, im = (z.transform(z.size, Image.AFFINE, (1, q, -d, 0, 1, 0), Image.BICUBIC) for z in (gr, im)) if False else (_pench(gr, q), _pench(im, q)); x0 -= (im.width - w) / 2
    if st.get("pixel"): p = max(2, px // 13); g = lambda z: z.resize((max(1, z.width // p), max(1, z.height // p)), Image.BOX).point(lambda v: 255 if v > 110 else 0).resize((z.width // p * p, z.height // p * p), Image.NEAREST); im = g(im); gr = im
    return im, gr, x0 - m, y0 - m
def _pench(z, q):
    d = int(q * z.height) + 1; b = Image.new("L", (z.width + d, z.height), 0); b.paste(z, (0, 0)); return b.transform(b.size, Image.AFFINE, (1, q, -d + 0.0, 0, 1, 0), Image.BICUBIC)
@lru_cache(200)
def _degrade(w, h, a, b): g = Image.new("RGB", (1, 2)); g.putpixel((0, 0), a); g.putpixel((0, 1), b); return g.resize((w, h), Image.BILINEAR)
def texte(im, d, x, y, t, police, px, c, an, u):
    """Écrit un texte. im : l'image finale (RVBA ou RVB) ; d : son crayon."""
    if cle == "classique": d.text((x, y), t, font=police, fill=c, anchor=an); return
    q = coul(c, "texte")
    if px < _MIN * u or not t: d.text((x, y), t, font=police, fill=q, anchor=an); return
    sombre = max(c[:3]) <= 110; con = 0 if sombre else T.get("contour", 0); m, g, dx, dy = _masque(cle, t, getattr(police, "path", None), px, an, con); X, Y = int(round(x + dx)), int(round(y + dy)); A = (255,) if im.mode == "RGBA" else ()
    if not sombre:
        for ox, oy, k in T.get("decale", ()): im.paste(k + A, (X + int(round(ox * px)), Y + int(round(oy * px))), g)
        if con: im.paste((T["encre"] if not T.get("papier") else (255, 255, 255)) + A, (X, Y), g)
    if T.get("degrade") and max(c[:3]) - min(c[:3]) < 45 and not sombre: z = _degrade(m.width, m.height, *T["degrade"]); im.paste(z.convert(im.mode), (X, Y), m)
    else: im.paste(tuple(q[:3]) + A, (X, Y), m)
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["choisir"]: print(choisir(a[1], a[2] if len(a) > 2 else "tout"))
    else: print("\n".join("%-12s %s" % (k, v["nom"]) for k, v in S.items()))
