# -*- coding: utf-8 -*-
'UN SOLEIL .'
import colorsys, math
from functools import lru_cache
from PIL import Image, ImageDraw
CENTRE, BOUT, DESSIN, TAILLE_DESSIN, LARGEUR, MONTE = 0.17, 0.68, 0.835, 0.12, 0.74, 0.033
PALIERS = ((0.0, (226, 38, 54)), (0.35, (250, 84, 54)), (0.55, (255, 156, 38)), (0.72, (255, 222, 56)), (0.86, (150, 222, 84)), (1.0, (34, 206, 104)))
PISTE, PISTE_VIDE, SANS_MESURE, FAUTE = (50, 55, 70), (27, 30, 39), (92, 99, 118), (255, 92, 92)
FOND, BLANC, NOIR = (14, 16, 22), (255, 255, 255), (10, 12, 18)
def degrade(t):
    """La couleur à la hauteur t (0 à 1) d'un rayon."""
    t = max(0.0, min(1.0, t))
    for (a, ca), (b, cb) in zip(PALIERS, PALIERS[1:]):
        if t <= b: k = (t - a) / (b - a); return tuple(int(round(x + (y - x) * k)) for x, y in zip(ca, cb))
    return PALIERS[-1][1]
NEON, LUEUR = 0.055, ((0.036, 0.09), (0.018, 0.2), (0.0, 1.0), (-0.055, 0.55), (-0.068, 0.42), (-0.081, 0.3), (-0.094, 0.19), (-0.107, 0.09), (-0.12, 0.0))
def fluo(t):
    """La même teinte que degrade(t), poussée à fond, avec 12 % de blanc pour qu'elle brille."""
    h = colorsys.rgb_to_hsv(*(v / 255.0 for v in degrade(t)))[0]; return tuple(int(round(255 * (v * .88 + .12))) for v in colorsys.hsv_to_rgb(h, 1.0, 1.0))
def longueur(note): return CENTRE + (BOUT - CENTRE) * max(0.0, min(100.0, note)) / 100.0
def angle(i, n): return -90.0 + 360.0 * i / n
@lru_cache(8)
def _disque(d):
    """Le dégradé rond, une fois pour toutes par taille : d = diamètre jusqu'au bout des rayons, en points."""
    g = Image.radial_gradient("L"); bord = float(g.getpixel((255, 128))); g = g.resize((d, d), Image.BILINEAR); h = [degrade((v / bord - CENTRE / BOUT) / (1 - CENTRE / BOUT)) for v in range(256)]
    return Image.merge("RGB", [g.point([c[k] for c in h]) for k in range(3)])
def icone(o, sujet, x, y, r, c):
    """Le dessin d'un sujet ; un sujet inconnu prend son initiale."""
    s = sujet.lower()
    if s.startswith("traj"):
        o.arc(x, y, r * .80, 0, 360, c, r * .24); o.rond(x, y, r * .22, c)
        for a in (180, 0, 90): b = math.radians(a); o.trait([(x, y), (x + r * .74 * math.cos(b), y + r * .74 * math.sin(b))], c, r * .2)
    elif s.startswith("frein"): tr = FAUTE if c == NOIR else FOND; o.rond(x, y, r * .95, c); o.rond(x, y, r * .36, tr); [o.rond(x + r * .64 * math.cos(a), y + r * .64 * math.sin(a), r * .12, tr) for a in (0.3, 1.87, 3.44, 5.0)]
    elif s.startswith(("vit", "pass")): o.arc(x, y + r * .4, r * .82, 180, 360, c, r * .34); o.trait([(x, y + r * .45), (x + r * .5, y - r * .3)], c, r * .3)
    elif s.startswith("rapp"): o.trait([(x - r * .7, y - r * .75), (x - r * .7, y + r * .75)], c, r * .3); o.trait([(x, y - r * .75), (x, y + r * .75)], c, r * .3); o.trait([(x - r * .7, y), (x + r * .7, y), (x + r * .7, y - r * .75)], c, r * .3)
    elif s.startswith(("acc", "gaz")): o.poly(c, x - r * .35, y - r * .95, x + r * .6, y - r * .8, x + r * .35, y + r * .95, x - r * .6, y + r * .8)
    elif s.startswith("prop"): o.poly(c, *[v for k in range(8) for v in (x + (r if k % 2 == 0 else r * .3) * math.sin(k * math.pi / 4), y - (r if k % 2 == 0 else r * .3) * math.cos(k * math.pi / 4))])
    else: o.texte(x, y + r * .7, s[:1].upper(), "b", r * 2, c, r * 2.4, "ms")
def rayons(o, x, y, r, notes, pousse=1.0, largeur=LARGEUR):
    """Les pistes et les rayons, sur la toile 2 fois plus grande de l'outil. pousse : 0 (rien) à 1 (toute la longueur)."""
    z = o.k * 2; n = max(3, len(notes)); d = int(2 * BOUT * r * z); c = d / 2.0; m = Image.new("L", (d, d), 0); v = Image.new("L", (d, d), 0); p = ImageDraw.Draw(m); q = ImageDraw.Draw(v); demi = largeur * 180.0 / n
    for i, k in enumerate(notes):
        a0, a1 = angle(i, n) - demi, angle(i, n) + demi; q.pieslice((0, 0, d - 1, d - 1), a0, a1, fill=255 if k is not None else 128)
        if k is not None and pousse > 0: l = (CENTRE + (longueur(k) - CENTRE) * pousse) * r * z; p.pieslice((c - l, c - l, c + l, c + l), a0, a1, fill=255)
    for t in (p, q):
        t.ellipse((c - CENTRE * r * z, c - CENTRE * r * z, c + CENTRE * r * z, c + CENTRE * r * z), fill=0)
    co = (int(x * z - c), int(y * z - c)); o.g.paste(PISTE_VIDE + (255,), co, v.point(lambda a: 255 if a else 0)); o.g.paste(PISTE + (255,), co, v.point(lambda a: 255 if a > 200 else 0)); o.g.paste(_disque(d).convert("RGBA"), co, m)
    if pousse > 0:
        e = int(2 * (BOUT + .04) * r * z); h = e / 2.0; f = Image.new("L", (e, e), 0); t = Image.new("RGB", (e, e)); a, b = ImageDraw.Draw(f), ImageDraw.Draw(t)
        for i, k in enumerate(notes):
            if k is None: continue
            a0, a1 = angle(i, n) - demi, angle(i, n) + demi; b.pieslice((0, 0, e - 1, e - 1), a0 - 2, a1 + 2, fill=fluo(k / 100.0)); l = CENTRE + (longueur(k) - CENTRE) * pousse
            for dl, force in LUEUR:
                q = (l + dl) * r * z
                if l + dl > CENTRE: a.pieslice((h - q, h - q, h + q, h + q), a0, a1, fill=int(255 * force))
        q = CENTRE * r * z; a.ellipse((h - q, h - q, h + q, h + q), fill=0); ce = (int(x * z - h), int(y * z - h)); bas = o.g.crop((ce[0], ce[1], ce[0] + e, ce[1] + e)); o.g.paste(Image.composite(t.convert("RGBA"), bas, f) if bas.getextrema()[3][0] == 255 else Image.alpha_composite(bas, Image.merge("RGBA", (*t.split(), f))), ce)
def dessiner(o, x, y, r, branches, note, fautive=None, titre="", couleur=(150, 156, 170), pousse=1.0, petit=False, largeur=LARGEUR):
    """Le soleil complet : disque, pistes, rayons, dessins, et dessous l'étiquette du moment avec SA note. Rend {sujet: note}. petit : sans les dessins (illisibles si petit), sauf celui de la faute."""
    n = max(3, len(branches)); o.rond(x, y, r, FOND + (236,), couleur, .05 * r); yc = y - MONTE * r; rayons(o, x, yc, r, [k for _, k in branches], pousse, largeur)
    for i, (s, k) in enumerate(branches):
        a = math.radians(angle(i, n)); ix, iy = x + DESSIN * r * math.cos(a), yc + DESSIN * r * math.sin(a); t = TAILLE_DESSIN * r
        if petit and s != fautive: continue
        if petit: t = .2 * r
        if s == fautive: o.rond(ix, iy, t * 1.42, FAUTE); icone(o, s, ix, iy, t * .98, NOIR)
        else: icone(o, s, ix, iy, t, SANS_MESURE if k is None else degrade(k / 100.0))
    if titre:
        v = "–" if note is None else str(note); o.boite(x - 44, y + r - 9, x + 44, y + r + 12, 10.5, couleur); lt = o.larg(titre, "b", 12.5); ln = o.larg(v, "b", 19); g = x - (lt + 6 + ln) / 2
        o.texte(g, y + r + 6.5, titre, "b", 12.5, NOIR, 50); o.texte(g + lt + 6, y + r + 8.5, v, "b", 19, NOIR, 34, role="soleil")
    return dict(branches)
def reveler(sans, avec, centres, r, k):
    """Image pendant la pousse : les rayons apparaissent jusqu'au rayon k (0 à 1). Deux images RGBA de même taille, centres et r en points."""
    m = Image.new("L", sans.size, 0); d = ImageDraw.Draw(m); l = r * (CENTRE + (BOUT + .04 - CENTRE) * k)
    for x, y in centres: d.ellipse((x - l, y - l, x + l, y + l), fill=255)
    return Image.composite(avec, sans, m)

EPAIS, LARGE_3D = 0.13, 0.86
@lru_cache(4)
def _lumiere(d, n, largeur):
    """Les ombres et les reflets, calculés une fois par taille : la lumière vient d'en haut à gauche. d : diamètre en points."""
    import numpy as np
    c = (d - 1) / 2.0; Y, X = np.mgrid[0:d, 0:d].astype("float32"); X = (X - c) / c; Y = (Y - c) / c; q = np.hypot(X, Y); th = np.arctan2(Y, X); cote = -(X * .55 + Y * .84) / np.maximum(q, 1e-3)
    borne = lambda v: np.clip(v, 0, 1); anneau = borne((q - .925) / .02) * borne((1.0 - q) / .012)
    clair = anneau * borne(cote) * .75; sombre = anneau * borne(-cote) * .62
    creux = borne((.93 - q) / .02) * borne((q - .74) / .19); clair += creux * borne(-cote) * .10; sombre += creux * borne(cote) * .45
    yr = Y + MONTE; qr = np.hypot(X, yr); pas = 2 * np.pi / n; k = np.arctan2(yr, X) + np.pi / 2; dl = ((k + pas / 2) % pas - pas / 2) / (largeur * pas / 2)
    dans = borne((BOUT + .03 - qr) / .02) * borne((qr - CENTRE) / .02) * (np.abs(dl) <= 1); bombe = borne(np.abs(dl)) ** 2.4; sens = np.sign(dl) * np.sin(np.arctan2(yr, X) + .99)
    rc = dans * (borne(1 - np.abs(dl)) ** 1.4 * .30 + bombe * borne(-sens) * .42); rs = dans * bombe * (.22 + borne(sens) * .40)
    verre = borne((.60 - np.hypot(X * .78, (Y + .62) * 1.25)) / .5) ** 1.3 * borne((.92 - q) / .03) * .20
    return clair + verre, sombre, rc, rs
@lru_cache(4)
def _ombre(d):
    from PIL import ImageFilter
    m = Image.new("L", (d // 4 + 40, d // 4 + 40), 0); ImageDraw.Draw(m).ellipse((20, 20, 20 + d // 4, 20 + d // 4), fill=190); m = m.filter(ImageFilter.GaussianBlur(7)); return m.resize((m.width * 4, m.height * 4), Image.BILINEAR)
def dessiner_3d(o, x, y, r, branches, note, fautive=None, couleur=(150, 156, 170), clignote=None):
    """Le même soleil, plus épais et en relief : une ombre dessous, une tranche, le bord bombé, des rayons ronds. Demande une toile opaque là où il se pose."""
    import numpy as np
    o.brut = True; z = o.k * 2; R = int(r * z); o.net.append((int(x * z) - R - 2, int(y * z) - R - 2, int(x * z) + R + 2, int(y * z) + R + int(EPAIS * R) + 2)); d = 2 * R + 1; cx, cy = int(x * z), int(y * z); m = _ombre(d); o.g.paste(NOIR + (255,), (cx - m.width // 2, cy - m.height // 2 + int(EPAIS * 1.25 * R)), m)
    h = int(EPAIS * R)
    for i in range(h, 0, -1): f = .30 + .28 * (1 - i / h); o.d.ellipse((cx - R, cy - R + i, cx + R, cy + R + i), fill=tuple(int(v * f) for v in couleur) + (255,))
    dessiner(o, x, y, r, branches, note, None, "", couleur, 1.0, False, LARGE_3D); n = max(3, len(branches)); clair, sombre, rc, rs = _lumiere(d, n, LARGE_3D); long_ = Image.new("L", (d, d), 0); p = ImageDraw.Draw(long_); yc = R - MONTE * R
    for i, (_, k) in enumerate(branches):
        l = (longueur(k) + .012 if k is not None else 0) * R; a = angle(i, n); l and p.pieslice((R - l, yc - l, R + l, yc + l), a - 180.0 / n, a + 180.0 / n, fill=255)
    M = np.asarray(long_, "float32") / 255; C, S = np.minimum(1, clair + rc * M), np.minimum(1, sombre + rs * M); co = (cx - R, cy - R); P = np.asarray(o.g.crop((co[0], co[1], co[0] + d, co[1] + d)), "float32").copy()
    P[..., :3] = P[..., :3] * (1 - S[..., None]); P[..., :3] += (255 - P[..., :3]) * C[..., None]; o.g.paste(Image.fromarray(P.astype("uint8"), "RGBA"), co)
    for i, (s, k) in enumerate(branches):
        a = math.radians(angle(i, n)); ix, iy = x + DESSIN * r * math.cos(a), y - MONTE * r + DESSIN * r * math.sin(a); t = .125 * r
        if s == fautive: o.rond(ix, iy, t * 1.45, FAUTE); icone(o, s, ix, iy, t, NOIR)
    if clignote is not None and fautive in [s for s, _ in branches]:
        i = [s for s, _ in branches].index(fautive); k = branches[i][1]; a = angle(i, n); demi = 180.0 / n * 1.12; yc = cy - MONTE * R; part = lambda l, d_, c: o.d.pieslice((cx - l * R, yc - l * R, cx + l * R, yc + l * R), a - d_, a + d_, fill=c + (255,))
        part(.99, demi + 3, BLANC if clignote else (120, 20, 34)); part(.955, demi, (255, 30, 50) if clignote else (70, 10, 20))
        if k is not None: part(max(longueur(k), .30), demi - 5, (255, 236, 90) if clignote else degrade(k / 100.0))
        o.d.ellipse((cx - .15 * R, yc - .15 * R, cx + .15 * R, yc + .15 * R), fill=NOIR + (255,)); b = math.radians(a); ix, iy = x + .74 * r * math.cos(b), y - MONTE * r + .74 * r * math.sin(b); o.rond(ix, iy, .235 * r, BLANC if clignote else NOIR); icone(o, fautive, ix, iy, .165 * r, (200, 0, 24) if clignote else (255, 236, 90))
    o.brut = False
def image(branches, note, titre="", taille=240, fautive=None, pousse=1.0):
    import bulle_virage as B
    u = taille / 104.0; o = B.Outil(u, 104, 114 if titre else 104); dessiner(o, 52, 51 if titre else 52, 50, branches, note, fautive, titre, B.coul(note), pousse); return o.rendre()
