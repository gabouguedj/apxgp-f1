# -*- coding: utf-8 -*-
'LES CROQUIS DE LA BULLE .'
import math
VERT, ORANGE, BLANC, GRIS, SOMBRE, NOIR, JAUNE, ROUGE = (46, 204, 113), (255, 160, 40), (255, 255, 255), (120, 128, 146), (56, 61, 76), (10, 12, 18), (255, 212, 0), (255, 92, 92)
OU = {"entree": "À L'ENTRÉE", "corde": "À LA CORDE", "sortie": "EN SORTIE"}
COURT = {"entree": "ENTRÉE", "corde": "CORDE", "sortie": "SORTIE"}

C = {"leve_tot": ("repere", ("gaz", -1), "LÈVE PLUS TARD"), "frein_tot": ("repere", ("disque", -1), "PLUS TARD"), "frein_tard": ("repere", ("disque", 1), "PLUS TÔT"), "frein_mou": ("pedales", (0.55, 0, 1.0, None), "PLUS FORT"), "frein_hesitant": ("courbe", "frein", "D'UN TRAIT"),
     "frein_absent": ("pedales", (0.0, 0, 1.0, None), "FREINE"), "arrivee_lente": ("compteur", -1, "PLUS VITE"),
     "braquage_tot": ("repere", ("volant", -1), "PLUS TARD"), "braquage_tard": ("repere", ("volant", 1), "PLUS TÔT"), "retro_en_virage": ("repere", ("levier", 1), "RÉTRO PLUS TÔT"),
     "corde_tot": ("repere", ("cone", -1), "PLUS TARD"), "corde_tard": ("repere", ("cone", 1), "PLUS TÔT"), "volant_corrige": ("volant", "zigzag", "UN SEUL GESTE"),
     "roue_libre": ("pedales", (0.0, 0.0, 0.45, 0.45), "ENCHAÎNE"), "frein_et_gaz": ("pedales", (0.8, 0.7, None, None), "UN SEUL PIED"),
     "corde_lente": ("compteur", -1, "PLUS VITE"), "corde_trop_vite": ("compteur", 1, "MOINS VITE"), "rapport_bas": ("vitesses", ("▲", None), "MONTE"), "rapport_haut": ("vitesses", ("▼", None), "DESCENDS"),
     "volant_sortie": ("volant", "tourne", "REDRESSE"), "frein_sortie": ("pedales", (0.6, 0.0, 0.0, 1.0), "LÂCHE LE FREIN"), "gaz_absent": ("pedales", (0.0, 0.0, None, 1.0), "REMETS LES GAZ"),
     "gaz_tard": ("repere", ("gaz", 1), "PLUS TÔT"), "gaz_hesitant": ("courbe", "dents", "D'UN TRAIT"), "patinage": ("roue", None, "GAZ DOUX"), "sortie_lente": ("compteur", -1, "PLUS VITE"),
     "limiteur": ("courbe", "limiteur", "MONTE PLUS TÔT"), "rapport_court": ("courbe", "court", "TIRE PLUS HAUT")}
def _disque(o, x, y, r, c): o.rond(x, y, r, c); o.rond(x, y, r * 0.42, SOMBRE); [o.rond(x + r * .7 * math.cos(a), y + r * .7 * math.sin(a), r * .1, SOMBRE) for a in (0.5, 1.8, 3.0, 4.2, 5.5)]; o.arc(x, y, r * 1.12, -50, 40, ROUGE, r * .34)
def _volant(o, x, y, r, c, ang=0.0):
    o.arc(x, y, r, 0, 360, c, r * .26); o.rond(x, y, r * .24, c)
    for a in (180, 0, 90): b = math.radians(a + ang); o.trait([(x, y), (x + r * .9 * math.cos(b), y + r * .9 * math.sin(b))], c, r * .2)
def _cone(o, x, y, r, c): o.poly(c, x, y - r, x + r * .62, y + r * .7, x - r * .62, y + r * .7); o.poly(BLANC, x - r * .25, y - r * .15, x + r * .25, y - r * .15, x + r * .38, y + r * .2, x - r * .38, y + r * .2); o.rect(x - r * .9, y + r * .7, x + r * .9, y + r * .95, c)
def _gaz(o, x, y, r, c):
    x -= r * 1.15; o.texte(x + r * .95, y + 7, "GAZ", "b", 20, c, 46); o.poly(c, x - r * .5, y - r, x + r * .55, y - r * .8, x + r * .3, y + r, x - r * .75, y + r * .8); [o.trait([(x - r * (.42 + .06 * i), y - r * .5 + i * r * .42), (x + r * (.36 - .06 * i), y - r * .34 + i * r * .42)], NOIR, r * .13) for i in range(3)]
def _levier(o, x, y, r, c): o.boite(x - r * 1.3, y - r, x + r * 1.3, y + r, 5, SOMBRE, c); o.poly(c, x - r * .75, y - r * .35, x + r * .75, y - r * .35, x, y + r * .6)
def _fleche(o, x0, x1, y, c, e):
    s = 1 if x1 > x0 else -1; o.trait([(x0, y), (x1 - s * e * 1.6, y)], c, e); o.poly(c, x1, y, x1 - s * e * 2.4, y - e * 1.7, x1 - s * e * 2.4, y + e * 1.7)
def _haut(o, x, y0, y1): o.poly(BLANC, x, y1, x + 8, y1 + 11, x - 8, y1 + 11); o.trait([(x, y0), (x, y1 + 11)], BLANC, 3.4)
def pictogramme(o, code, c, x, y, rang=None):
    """Case de 100 x 78 (x, y : coin haut gauche)."""
    g, p, _ = C[code]; cx = x + 50
    if g == "repere":
        quoi, s = p; {"disque": _disque, "volant": _volant, "cone": _cone, "gaz": _gaz, "levier": _levier}[quoi](o, cx, y + 21, 19, BLANC)
        o.rect(x + 2, y + 68, x + 98, y + 73, GRIS); moi, bon = (x + 16, x + 82) if s < 0 else (x + 84, x + 18)
        o.rond(moi, y + 60, 8, c); o.trait([(bon, y + 73), (bon, y + 40)], VERT, 3); o.poly(VERT, bon, y + 39, bon + 15, y + 45, bon, y + 51); _fleche(o, moi + (12 if s < 0 else -12), bon - (5 if s < 0 else -5), y + 60, BLANC, 3.6)
    elif g == "compteur":
        o.arc(cx, y + 58, 42, 180, 360, SOMBRE, 13); a0, a1 = (300, 345) if p < 0 else (225, 270); o.arc(cx, y + 58, 42, a0, a1, VERT, 13)
        a = math.radians(222 if p < 0 else 338); o.trait([(cx, y + 58), (cx + 40 * math.cos(a), y + 58 + 40 * math.sin(a))], c, 6); o.rond(cx, y + 58, 8, c)
        b = [math.radians(v) for v in ((236, 284) if p < 0 else (324, 284))]; pts = [(cx + 25 * math.cos(b[0] + (b[1] - b[0]) * i / 8), y + 58 + 25 * math.sin(b[0] + (b[1] - b[0]) * i / 8)) for i in range(9)]; o.trait(pts, BLANC, 3.4)
        ex, ey = pts[-1]; s = 1 if p < 0 else -1; o.poly(BLANC, ex + s * 9, ey + 1.5, ex - s * 1, ey - 7, ex - s * 1, ey + 8)
    elif g == "pedales":
        for i, (v, but, cp, t) in enumerate(((p[0], p[2], ROUGE, "F"), (p[1], p[3], VERT, "G"))):
            px = x + 14 + i * 42; o.rect(px, y + 2, px + 30, y + 60, SOMBRE)
            if v > 0: o.rect(px, y + 60 - 58 * v, px + 30, y + 60, cp)
            if but is not None: h = y + 60 - 58 * but; h = max(y + 4, min(y + 58, h)); o.rect(px - 5, h - 2, px + 35, h + 2, BLANC); (abs(but - v) > .15) and o.poly(BLANC, *((px + 15, h + 5, px + 7, h + 15, px + 23, h + 15) if but > v else (px + 15, h - 5, px + 7, h - 15, px + 23, h - 15)))
            o.texte(px + 15, y + 77, t, "b", 17, cp, 30, "ms")
    elif g == "vitesses":
        s, q = p; o.boite(x + 8, y + 6, x + 62, y + 70, 9, SOMBRE, c)
        o.texte(x + 35, y + 56, str(rang) if rang else ("+" if s == "▲" else "−"), "n", 38, BLANC, 48, "ms")
        o.poly(VERT, *((x + 82, y + 14, x + 98, y + 38, x + 88, y + 38, x + 88, y + 62, x + 76, y + 62, x + 76, y + 38, x + 66, y + 38) if s == "▲" else (x + 82, y + 62, x + 98, y + 38, x + 88, y + 38, x + 88, y + 14, x + 76, y + 14, x + 76, y + 38, x + 66, y + 38)))
    elif g == "volant":
        if p == "zigzag": _volant(o, cx, y + 30, 26, BLANC); o.trait([(x + 4 + i * 13.2, y + (76 if i % 2 else 64)) for i in range(8)], c, 4.5)
        else: _volant(o, cx, y + 40, 28, c, 48); o.arc(cx, y + 40, 40, 205, 318, BLANC, 4); o.poly(BLANC, x + 10, y + 26, x + 25, y + 21, x + 14, y + 10)
    elif g == "courbe":
        o.trait([(x + 6, y + 4), (x + 6, y + 72), (x + 98, y + 72)], GRIS, 3)
        if p == "dents": o.trait([(x + 10, y + 66), (x + 40, y + 30), (x + 92, y + 9)], VERT, 4); o.trait([(x + 10, y + 68), (x + 30, y + 40), (x + 42, y + 62), (x + 58, y + 30), (x + 70, y + 54), (x + 92, y + 22)], c, 5)
        elif p == "frein": o.trait([(x + 10, y + 66), (x + 24, y + 12), (x + 46, y + 14), (x + 94, y + 64)], VERT, 4); o.trait([(x + 10, y + 68), (x + 28, y + 34), (x + 40, y + 58), (x + 56, y + 28), (x + 70, y + 60), (x + 94, y + 68)], c, 5)
        elif p == "court": o.trait([(x + 8, y + 14), (x + 98, y + 14)], VERT, 4); o.trait([(x + 10, y + 68), (x + 48, y + 38), (x + 48, y + 58), (x + 88, y + 30)], c, 5); _haut(o, x + 48, y + 33, y + 18)
        else: o.trait([(x + 8, y + 14), (x + 98, y + 14)], ROUGE, 4); o.trait([(x + 10, y + 66), (x + 44, y + 18), (x + 54, y + 25), (x + 64, y + 18), (x + 74, y + 25), (x + 84, y + 18), (x + 94, y + 25)], c, 5); o.poly(VERT, x + 38, y + 40, x + 52, y + 40, x + 45, y + 28)
    elif g == "roue":
        o.rond(cx + 8, y + 36, 30, (28, 30, 38)); o.arc(cx + 8, y + 36, 30, 0, 360, BLANC, 8); o.rond(cx + 8, y + 36, 9, BLANC); [o.arc(cx + 8, y + 36, 19, a, a + 50, c, 5) for a in (20, 140, 260)]
        [o.rond(x + 4 + i * 11, y + 66 - (i % 2) * 7, 8 - i, GRIS) for i in range(4)]; o.rect(x, y + 72, x + 98, y + 75, GRIS)
def ou(o, moment, c, x, y, w):
    """Le virage à droite : on arrive par le bas, on sort à droite. Morceau en cause allumé (moment None : tout le virage)."""
    r, lx, ty, bas = 34, x + 13, y + 13, y + 142; ax, ay = lx + r, ty + r
    q = {"entree": [(lx, bas), (lx, ay + 6)], "corde": [(ax - r * math.cos(math.radians(a)), ay - r * math.sin(math.radians(a))) for a in range(0, 91, 10)], "sortie": [(ax + 6, ty), (x + w - 2, ty)]}
    for m, p in q.items(): o.trait(p, BLANC, 21, rond=False); o.trait(p, SOMBRE, 17, rond=False)
    for m, p in q.items():
        if moment in (None, m): o.trait(p, c, 17, rond=False)
    f = (x + w - 14, ty); o.poly(NOIR if moment in (None, "sortie") else GRIS, f[0] + 9, f[1], f[0] - 3, f[1] - 6, f[0] - 3, f[1] + 6)
    o.poly(NOIR if moment in (None, "entree") else GRIS, lx, bas - 26, lx - 6, bas - 14, lx + 6, bas - 14)
def dessiner(o, x, y, w, h, code=None, moment=None, couleur=VERT, rang=None, premier=False):
    """Panneau complet (164 x 172 environ)."""
    ou(o, moment if code else None, SOMBRE if premier else couleur, x, y, w)
    if premier: o.texte(x + w - 4, y + 108, "?", "n", 58, BLANC, 90, "rs"); o.texte(x + w - 4, y + 164, "1er PASSAGE", "b", 21, BLANC, w - 8, "rs", role="faire"); return
    if code not in C:
        o.trait([(x + 62, y + 84), (x + 88, y + 110), (x + 136, y + 56)], VERT, 12); o.texte(x + w - 4, y + 164, "PROPRE", "b", 24, VERT, w - 8, "rs", role="faire"); return
    o.texte(x + w - 4, y + 44, OU.get(moment, ""), "b", 18, couleur, w - 56, "rs", role="ou"); pictogramme(o, code, couleur, x + w - 104, y + 53, rang)
    o.texte(x + w - 4, y + 164, C[code][2], "b", 22, BLANC, w - 6, "rs", 0.6, role="faire")
