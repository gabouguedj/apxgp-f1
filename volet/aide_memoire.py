# -*- coding: utf-8 -*-
"L'AIDE-MÉMOIRE DES COMMANDES ."
import json, math, os, sys, threading, time
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); COACH = os.path.join(RAC, "coach"); [sys.path.insert(0, x) for x in (COACH, ICI) if x not in sys.path]
ECOUTE, OUVERTE, JEU, MODE = os.path.join(ICI, "ecoute.json"), os.path.join(ICI, "aide_ouverte.json"), "AssettoCorsaEVO.exe", os.path.join(RAC, "MODE_ACTIF")
POLICES = os.path.join(ICI, "polices")
BLANC, GRIS, NOIR, FOND, CASE = (255, 255, 255), (176, 186, 208), (10, 12, 18), (13, 15, 22), (28, 31, 42)
COUL = {"virage": (56, 182, 255), "tour": (255, 212, 0), "voiture": (52, 211, 120), "travail": (255, 150, 45), "marco": (255, 92, 130), "ecran": (176, 134, 255)}
ROUGE, VERT = (240, 50, 66), (52, 211, 120)

class Crayon:
    K = 4
    def __init__(s, px): s.n = px * s.K; s.im = Image.new("RGBA", (s.n, s.n), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im); s.k = s.n / 100.0
    def P(s, L): return [(x * s.k, y * s.k) for x, y in L]
    def ligne(s, L, c=BLANC, e=7):
        s.d.line(s.P(L), fill=c, width=int(e * s.k), joint="curve"); r = e / 2
        for x, y in (L[0], L[-1]): s.rond(x, y, r, c)
    def rond(s, x, y, r, c=BLANC, vide=0): b = [(x - r) * s.k, (y - r) * s.k, (x + r) * s.k, (y + r) * s.k]; s.d.ellipse(b, outline=c, width=int(vide * s.k)) if vide else s.d.ellipse(b, fill=c)
    def arc(s, x, y, r, a, b, c=BLANC, e=7): s.d.arc([(x - r) * s.k, (y - r) * s.k, (x + r) * s.k, (y + r) * s.k], a, b, fill=c, width=int(e * s.k))
    def poly(s, L, c=BLANC): s.d.polygon(s.P(L), fill=c)
    def rect(s, a, b, c_, d, c=BLANC, r=4, vide=0): s.d.rounded_rectangle([a * s.k, b * s.k, c_ * s.k, d * s.k], radius=r * s.k, fill=None if vide else c, outline=c if vide else None, width=int(vide * s.k) if vide else 0)
    def texte(s, x, y, t, h, c=BLANC): s.d.text((x * s.k, y * s.k), t, font=pol("gras", int(h * s.k)), fill=c, anchor="mm")
    def fleche(s, x, y, a, l=16, c=BLANC):
        """La pointe d'une flèche en (x, y), dirigée vers l'angle a (degrés, 0 = droite, 90 = bas)."""
        q = math.radians(a); s.poly([(x + math.cos(q) * l * .6, y + math.sin(q) * l * .6)] + [(x + math.cos(q + z) * l, y + math.sin(q + z) * l) for z in (2.3, -2.3)], c)
def courbe(f, n=28): return [f(i / n) for i in range(n + 1)]
@lru_cache(None)
def pol(n, t): return ImageFont.truetype(os.path.join(POLICES, {"gras": "Saira-Bold.ttf", "demi": "Saira-SemiBold.ttf"}[n]), max(6, int(t)))
def _route(o, c, loin=False):
    """Un virage vu du dessus : la route large, et la flèche."""
    f = lambda q: (30 + 48 * (1 - math.cos(q * math.pi / 2)), 88 - 58 * math.sin(q * math.pi / 2)); L = [(30, 92)] + courbe(f)
    o.ligne(L, (96, 104, 128), 30); o.ligne(L, c, 8); o.fleche(82, 30, 0, 17, c)
def d_virage(o, c): _route(o, c)
def d_suivant(o, c):
    L = [(22, 92)] + courbe(lambda q: (22 + 22 * q, 78 - 24 * q)) + courbe(lambda q: (44 + 34 * q, 54 - 34 * q ** 1.6)); o.ligne([(24, 92), (24, 74), (32, 62), (58, 54), (68, 44), (70, 30)], (96, 104, 128), 26); o.ligne([(24, 92), (24, 74), (32, 62), (58, 54), (68, 44), (70, 26)], c, 7); o.fleche(70, 18, -90, 16, c); o.texte(30, 24, "2", 40)
def d_precedent(o, c): _route(o, (150, 158, 180)); o.arc(70, 72, 17, -60, 210, c, 7); o.fleche(57, 79, 165, 13, c)
def _circuit(o, c): o.ligne([(22, 62), (18, 40), (32, 20), (56, 18), (66, 32), (84, 40), (82, 64), (62, 70), (52, 84), (32, 82), (22, 62)], c, 8)
def d_perds(o, c): _circuit(o, BLANC); o.rond(72, 34, 21, FOND); o.rond(72, 34, 18, ROUGE); o.rect(69, 22, 75, 37, BLANC, 2); o.rond(72, 44, 3.6)
def _montre(o, c, r=33): o.rond(50, 56, r, c, 7); o.rect(44, 10, 56, 20, c, 2); o.ligne([(76, 26), (82, 20)], c, 7); o.ligne([(50, 56), (50, 36)], BLANC, 6); o.ligne([(50, 56), (62, 64)], BLANC, 6)
def d_chrono(o, c): _montre(o, c)
def d_record(o, c): o.arc(28, 32, 14, 60, 300, c, 6); o.arc(72, 32, 14, -120, 120, c, 6); o.poly([(28, 14), (72, 14), (68, 44), (57, 56), (43, 56), (32, 44)], c); o.rect(46, 54, 54, 74, c, 1); o.rect(32, 74, 68, 85, c, 3); o.texte(50, 32, "1", 32, NOIR)
def d_note(o, c): o.rect(14, 24, 86, 76, c, 14); o.texte(50, 49, "82", 50, NOIR)
def d_juste(o, c): o.rect(8, 8, 74, 54, c, 11); o.texte(41, 30, "82", 40, NOIR); o.poly([(38, 70), (48, 70), (62, 58), (62, 96), (48, 84), (38, 84)]); o.ligne([(72, 68), (90, 86)], ROUGE, 7); o.ligne([(90, 68), (72, 86)], ROUGE, 7)
def d_detail(o, c):
    for y, q in ((26, VERT), (50, c), (74, ROUGE)): o.rond(22, y, 8, q); o.ligne([(40, y), (84, y)], BLANC, 8)
def d_objectif(o, c): o.rond(48, 54, 34, BLANC, 7); o.rond(48, 54, 19, c, 7); o.rond(48, 54, 6, c); o.ligne([(48, 54), (80, 22)], ROUGE, 6); o.fleche(82, 20, -45, 14, ROUGE)
def d_niveau(o, c): [o.poly([(50, y), (82, y + 22), (82, y + 36), (50, y + 14), (18, y + 36), (18, y + 22)], q) for y, q in ((12, c), (34, BLANC), (56, (150, 158, 180)))]
def d_repete(o, c): o.arc(50, 52, 30, -40, 250, c, 8); o.fleche(40, 23, 160, 18, c); o.texte(51, 52, "2", 34)
def d_batterie(o, c): o.rect(10, 30, 82, 72, BLANC, 7, 6); o.rect(84, 42, 91, 60, BLANC, 2); o.poly([(52, 22), (30, 54), (46, 54), (40, 80), (64, 46), (48, 46)], c)
def d_essence(o, c): o.rect(18, 18, 58, 84, c, 6); o.rect(26, 27, 50, 45, NOIR, 3); o.rect(12, 80, 64, 88, BLANC, 2); o.ligne([(58, 44), (68, 48), (68, 70), (76, 76), (82, 68), (82, 38), (70, 24)], BLANC, 6)
def d_pneus(o, c):
    o.rond(44, 52, 36, BLANC); o.rond(44, 52, 25, (60, 66, 84)); o.rond(44, 52, 17, FOND); [o.ligne([(44 + 6 * math.cos(a), 52 + 6 * math.sin(a)), (44 + 15 * math.cos(a), 52 + 15 * math.sin(a))], BLANC, 5) for a in [z * math.pi * .4 for z in range(5)]]
    o.rect(74, 16, 90, 66, FOND, 8); o.rect(78, 18, 87, 62, BLANC, 4); o.rond(82.5, 68, 11, BLANC); o.rond(82.5, 68, 7.5, ROUGE); o.rect(80.5, 34, 84.5, 66, ROUGE, 2)
def d_position(o, c): o.rect(8, 56, 34, 84, BLANC, 2); o.rect(37, 34, 63, 84, c, 2); o.rect(66, 64, 92, 84, BLANC, 2); o.texte(50, 58, "1", 30, NOIR); o.rond(50, 21, 9, BLANC)
def _auto(o, x, y, c): o.rect(x - 8, y - 18, x + 8, y + 18, c, 6); [o.rect(x + a - 4, y + b - 7, x + a + 4, y + b + 7, (110, 118, 142), 2) for a in (-13, 13) for b in (-11, 12)]
def d_ecart(o, c): _auto(o, 28, 24, BLANC); _auto(o, 28, 78, c); o.ligne([(68, 26), (68, 76)], BLANC, 6); o.fleche(68, 16, -90, 14); o.fleche(68, 86, 90, 14)
def d_freinage(o, c):
    o.rond(46, 52, 37, (188, 194, 208)); o.rond(46, 52, 15, FOND); [o.rond(46 + 26 * math.cos(z * math.pi / 5), 52 + 26 * math.sin(z * math.pi / 5), 3.2, FOND) for z in range(10)]
    o.d.pieslice([(46 - 44) * o.k, (52 - 44) * o.k, (46 + 44) * o.k, (52 + 44) * o.k], -52, 38, fill=ROUGE); o.d.pieslice([(46 - 24) * o.k, (52 - 24) * o.k, (46 + 24) * o.k, (52 + 24) * o.k], -54, 40, fill=(188, 194, 208)); o.rond(46, 52, 15, FOND)
def d_gaz(o, c): o.poly([(36, 84), (62, 84), (74, 18), (46, 12)], c); [o.ligne([(47 + z * 1.8, 74 - z * 10), (61 + z * 1.5, 76 - z * 10)], NOIR, 4) for z in range(6)]; o.ligne([(16, 90), (84, 90)], BLANC, 7); o.fleche(24, 26, -90, 17); o.ligne([(24, 34), (24, 62)], BLANC, 7)
def d_trajectoire(o, c):
    o.ligne([(20, 94)] + courbe(lambda q: (20 + 66 * (1 - math.cos(q * math.pi / 2)), 90 - 72 * math.sin(q * math.pi / 2))), (84, 92, 116), 34)
    L = courbe(lambda q: (32 + 58 * q ** 2.2, 92 - 74 * (1 - (1 - q) ** 2.2)), 20); [o.ligne(L[i:i + 2], c, 7) for i in range(0, 20, 3)]; o.rond(44, 42, 8, ROUGE)
def d_vitesse(o, c): o.arc(50, 60, 38, 150, 390, BLANC, 9); o.arc(50, 60, 38, 320, 390, ROUGE, 9); o.ligne([(50, 60), (72, 36)], c, 7); o.rond(50, 60, 8, c)
def d_rapports(o, c): [o.ligne([(x, 24), (x, 76)], BLANC, 7) for x in (22, 50, 78)]; o.ligne([(22, 50), (78, 50)], BLANC, 7); o.rond(50, 24, 14, c)
def d_lignes(o, c): o.poly([(12, 92), (88, 92), (58, 14), (42, 14)], (96, 104, 128)); [o.poly([(50 - w, y), (50 + w, y), (50 + w * .8, y - h), (50 - w * .8, y - h)], c) for w, y, h in ((5, 88, 18), (3.6, 60, 13), (2.6, 40, 9))]
def d_rapide(o, c): o.poly([(58, 6), (20, 56), (46, 56), (38, 94), (80, 40), (54, 40)], c)
def d_bavard(o, c): o.rect(8, 16, 66, 56, c, 12); o.poly([(20, 52), (36, 52), (20, 70)], c); o.rect(38, 44, 92, 78, BLANC, 12); o.poly([(74, 74), (86, 74), (86, 90)]); [o.rond(x, 61, 4, NOIR) for x in (52, 65, 78)]
def d_decouverte(o, c): _circuit(o, (128, 136, 160)); o.rond(58, 54, 21, FOND); o.rond(58, 54, 20, c, 7); o.ligne([(73, 70), (88, 86)], c, 10)
def d_qualif(o, c):
    o.ligne([(20, 12), (20, 92)], BLANC, 7)
    for i in range(4):
        for j in range(3): o.rect(24 + i * 16, 14 + j * 16, 40 + i * 16, 30 + j * 16, BLANC if (i + j) % 2 else c, 0)
def d_ajoute(o, c): o.rond(50, 50, 36, c); o.rect(26, 44, 74, 56, NOIR, 3); o.rect(44, 26, 56, 74, NOIR, 3)
def d_enleve(o, c): o.rond(50, 50, 36, (150, 158, 180)); o.rect(26, 44, 74, 56, NOIR, 3)
def d_avant(o, c): _route(o, (150, 158, 180)); o.rond(30, 74, 12, c)
def d_apres(o, c): _route(o, (150, 158, 180)); o.rond(66, 30, 12, c)
def d_erreurs(o, c): o.poly([(50, 10), (94, 86), (6, 86)], ROUGE); o.rect(45.5, 34, 54.5, 64, BLANC, 3); o.rond(50, 74, 5)
def d_course(o, c): _auto(o, 34, 62, BLANC); _auto(o, 66, 36, c)
def _hp(o, c): o.poly([(10, 38), (26, 38), (48, 18), (48, 82), (26, 62), (10, 62)], c)
def d_silence(o, c): _hp(o, BLANC); o.ligne([(62, 36), (90, 64)], ROUGE, 9); o.ligne([(90, 36), (62, 64)], ROUGE, 9)
def d_parle(o, c): _hp(o, BLANC); [o.arc(50, 50, r, -48, 48, c, 7) for r in (18, 31, 44)]
def d_plus(o, c): _hp(o, BLANC); o.rect(60, 45, 94, 55, c, 2); o.rect(72, 33, 82, 67, c, 2)
def d_moins(o, c): _hp(o, BLANC); o.rect(60, 45, 94, 55, c, 2)
def _marche(o, c, b): o.arc(50, 54, 32, -58, 238, c, 9); o.ligne([(50, 12), (50, 46)], b, 9)
def d_allume(o, c): _marche(o, VERT, BLANC)
def d_eteins(o, c): _marche(o, ROUGE, BLANC)
def _micro(o, c): o.rect(38, 10, 62, 56, c, 12); o.arc(50, 44, 26, 0, 180, BLANC, 7); o.ligne([(50, 70), (50, 86)], BLANC, 7); o.ligne([(34, 88), (66, 88)], BLANC, 7)
def d_micro(o, c): _micro(o, c); o.rond(82, 18, 13, ROUGE)
def d_micro_non(o, c): d_micro(o, (150, 158, 180)); o.ligne([(16, 14), (84, 86)], FOND, 15); o.ligne([(16, 14), (84, 86)], ROUGE, 8); o.rond(82, 18, 13, ROUGE)
def d_merci(o, c): _micro(o, (150, 158, 180)); o.ligne([(16, 14), (84, 86)], FOND, 15); o.ligne([(16, 14), (84, 86)], ROUGE, 8)
def d_panneau(o, c): o.rect(8, 18, 92, 82, BLANC, 7, 6); o.rect(13, 23, 42, 77, c, 3)
def d_film(o, c): o.rect(8, 30, 64, 74, BLANC, 8); o.poly([(68, 48), (92, 34), (92, 70), (68, 56)]); o.rond(36, 52, 12, ROUGE)
def d_film_fin(o, c): o.rect(8, 30, 64, 74, BLANC, 8); o.poly([(68, 48), (92, 34), (92, 70), (68, 56)]); o.rect(26, 42, 46, 62, NOIR, 2)
def d_aide(o, c): o.rond(50, 50, 38, c); o.texte(50, 49, "?", 62, NOIR)

INFO = {"allume": ("marco", d_allume, "Marco se rallume"), "eteins": ("marco", d_eteins, "Marco s'éteint complètement"), "silence": ("marco", d_silence, "plus de remarques, il répond encore"), "parle": ("marco", d_parle, "les remarques reviennent"), "merci": ("marco", d_merci, "il arrête de t'écouter"),
 "prochain virage": ("virage", d_virage, "où freiner, quel rapport"), "virage suivant": ("virage", d_suivant, "celui d'après"), "virage précédent": ("virage", d_precedent, "ta note et un conseil"), "detail": ("virage", d_detail, "tout sur le dernier virage"), "note": ("virage", d_note, "la note du dernier virage"),
 "chrono": ("tour", d_chrono, "ton dernier tour, ton meilleur"), "bilan": ("tour", d_perds, "ta plus grosse perte"), "record": ("tour", d_record, "ton meilleur tour ici"), "objectif": ("tour", d_objectif, "le but de la partie"), "niveau": ("tour", d_niveau, "ton niveau, tes points"), "répète": ("tour", d_repete, "sa dernière phrase"),
 "batterie": ("voiture", d_batterie, "ce qu'il en reste"), "essence": ("voiture", d_essence, "combien de tours"), "pneus": ("voiture", d_pneus, "leur température"), "position": ("voiture", d_position, "ta place"), "ecart": ("voiture", d_ecart, "en secondes"),
 "m_conduite": ("travail", d_avant, "comment prendre le virage qui arrive"), "m_phases": ("travail", d_rapide, "les rapports, puis tes fautes"), "m_complet": ("travail", d_bavard, "il annonce et commente tout"), "m_decouverte": ("travail", d_decouverte, "pour apprendre un circuit"), "m_qualif": ("travail", d_qualif, "silence, puis le chrono"), "s_freinage": ("travail", d_freinage, "seulement le freinage"), "s_trajectoire": ("travail", d_trajectoire, "seulement la trajectoire"),
 "s_vitesse": ("travail", d_vitesse, "la vitesse dans le virage"), "s_rapports": ("travail", d_rapports, "seulement la boîte"), "s_gaz": ("travail", d_gaz, "seulement l'accélérateur"), "s_lignes": ("travail", d_lignes, "rapports et DRS, avec des bips"), "ajoute": ("travail", d_ajoute, "un sujet de plus (trois au plus)"), "enleve": ("travail", d_enleve, "un sujet de moins"),
 "m_avant": ("travail", d_avant, "seulement avant les virages"), "m_apres": ("travail", d_apres, "seulement après les virages"), "m_note": ("travail", d_juste, "la note, rien d'autre"), "m_defaut": ("travail", d_erreurs, "les grosses seulement"), "m_course": ("travail", d_course, "un rappel avant un virage raté"), "plus fort": ("marco", d_plus, "sa voix plus haut"), "moins fort": ("marco", d_moins, "sa voix plus bas"),
 "panneau": ("ecran", d_panneau, "le panneau de gauche"), "film": ("ecran", d_film, "il filme ta partie"), "film_fin": ("ecran", d_film_fin, "il arrête le film"), "micro_oui": ("ecran", d_micro, "ta voix aussi dans le film"), "micro_non": ("ecran", d_micro_non, "ta voix hors du film"), "aide": ("ecran", d_aide, "il te rappelle les commandes")}
NOMS = {"marco": "MARCO", "virage": "LE VIRAGE", "tour": "LE TOUR", "voiture": "LA VOITURE", "travail": "CE QU'ON TRAVAILLE", "ecran": "L'ÉCRAN"}

HAUT = [("bilan", "où je perds", ("où je", "perds")), ("chrono", "chrono", ("chrono",)), ("prochain virage", "prochain virage", ("prochain", "virage"))]
COTE = [("pneus", "pneus"), ("essence", "essence"), ("s_freinage", "travaille le freinage"), ("s_gaz", "travaille les gaz"), ("s_trajectoire", "travaille la trajectoire"), ("silence", "silence"), ("merci", "merci")]
def commandes():
    """{clé : [phrases]} dans l'ordre de commandes_vocales.C ; les « ajoute » et « enlève » réunis."""
    import commandes_vocales as CV; D = {}
    for _, l in CV.C:
        for cle, fs, _ in l:
            k = "ajoute" if cle.startswith("ajoute_") else "enleve" if cle.startswith("enleve_") else cle
            if k not in D: D[k] = ["ajoute le freinage, les gaz…" if k == "ajoute" else "enlève le freinage, les gaz…"] if k in ("ajoute", "enleve") else list(fs)
    return D
@lru_cache(None)
def icone(cle, px, allumee=False):
    fam, f, _ = INFO[cle]; o = Crayon(px); f(o, COUL[fam] if not allumee else NOIR if cle not in ("note", "m_note") else BLANC); return o.im.resize((px, px), Image.LANCZOS)
@lru_cache(None)
def micro(px): o = Crayon(px); _micro(o, COUL["marco"]); return o.im.resize((px, px), Image.LANCZOS)

MARGE, LARG, BRAS_H, COL, ECART, TUILE = 8, 612, 150, 216, 6, 80
HAUTEUR = BRAS_H + len(COTE) * (TUILE + ECART)
def boites():
    """{clé : (x, y, l, h)} des tuiles, et « coin »."""
    x0 = LARG - COL; w = (x0 - ECART * len(HAUT)) / len(HAUT); B = {c: (i * (w + ECART), 0, w, BRAS_H) for i, (c, _, _) in enumerate(HAUT)}; B["coin"] = (x0, 0, COL, BRAS_H); B.update({c: (x0, BRAS_H + ECART + i * (TUILE + ECART), COL, TUILE) for i, (c, _) in enumerate(COTE)}); return B
def _arrondi(u, w, h, r, fond, bord=None, e=0, alpha=255):
    k = 3; im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=r * u * k, fill=fond + (alpha,), outline=(bord + (255,)) if bord else None, width=int(e * u * k)); return im.resize((w, h), Image.LANCZOS)
def tient(t, nom, taille, larg, mini):
    while taille > mini and pol(nom, taille).getlength(t) > larg: taille -= 1
    return pol(nom, taille)
@lru_cache(64)
def tuile(u, cle, lignes, w, h, debout, on):
    """Une commande : son dessin et sa phrase. debout : le dessin au-dessus (bras du haut), sinon à gauche."""
    c = COUL[INFO[cle][0]]; W, H = int(round(w * u)), int(round(h * u)); im = _arrondi(u, W, H, 14, c if on else FOND, c, 3, 255 if on else 236); d = ImageDraw.Draw(im); E = lambda v: int(round(v * u))
    if on: fond_i = _arrondi(u, E(72 if debout else 70), E(72 if debout else 70), 14, NOIR)
    if debout:
        q = E(72); x = (W - q) // 2; y = E(9); on and im.alpha_composite(fond_i, (x, y)); g = E(8) if on else 0; im.alpha_composite(icone(cle, q - 2 * g), (x + g, y + g)); f = min((tient(l, "gras", E(28), W - E(14), E(18)) for l in lignes), key=lambda z: z.size); lh = E(26); y0 = E(82) + (H - E(82) - E(12)) / 2 - lh * (len(lignes) - 1) / 2
        for i, l in enumerate(lignes): d.text((W / 2, y0 + i * lh), l, font=f, fill=NOIR if on else BLANC, anchor="mm")
    else:
        q = E(70); y = (H - q) // 2; x = E(10); on and im.alpha_composite(fond_i, (x, y)); g = E(7) if on else 0; im.alpha_composite(icone(cle, q - 2 * g), (x + g, y + g)); xt = x + q + E(10); t = lignes[0]; L = [t] if len(t) < 12 else ["travaille", t[10:]] if t.startswith("travaille ") else t.split(" ", 1)
        for i, l in enumerate(L): petit = len(L) == 2 and i == 0; f = tient(l, "gras", E(22 if petit else 30 if len(L) == 1 else 25), W - xt - E(8), E(16)); d.text((xt, H / 2 + (0 if len(L) == 1 else (-1 if i == 0 else 1) * E(14))), l, font=f, fill=NOIR if on else (c if petit else BLANC), anchor="lm")
    return im
def _coin(u, compris, rate, part):
    w, h = int(round(COL * u)), int(round(BRAS_H * u)); E = lambda v: int(round(v * u)); c = COUL["travail"] if rate else COUL[INFO[compris["cle"]][0]] if compris else COUL["marco"]; im = _arrondi(u, w, h, 14, (52, 20, 34) if not rate and not compris else FOND, c, 4, 245); d = ImageDraw.Draw(im)
    if compris: im.alpha_composite(icone(compris["cle"], E(66)), ((w - E(66)) // 2, E(8))); T = ("COMPRIS", compris["phrase"])
    else: im.alpha_composite(micro(E(66)), ((w - E(66)) // 2, E(8))); T = ("PAS COMPRIS", "redis-le") if rate else ("JE T'ÉCOUTE", "dis ta commande")
    d.text((w / 2, E(90)), T[0], font=pol("gras", E(27)), fill=c if compris or rate else BLANC, anchor="mm"); d.text((w / 2, E(114)), T[1], font=tient(T[1], "demi", E(20), w - E(16), E(13)), fill=BLANC if compris else GRIS, anchor="mm")
    a, b, y = E(16), w - E(16), E(134); d.rounded_rectangle((a, y - E(3), b, y + E(4)), radius=E(4), fill=(66, 72, 90)); x = a + (b - a) * max(0.0, min(1.0, part)); x - a > E(7) and d.rounded_rectangle((a, y - E(3), x, y + E(4)), radius=E(4), fill=c); return im
@lru_cache(12)
def _base(u, cc):
    """Toutes les tuiles sauf le coin. Gardée : tant que rien n'est compris, seul le coin se redessine."""
    B = boites(); im = Image.new("RGBA", (int(round(LARG * u)), int(round(HAUTEUR * u))), (0, 0, 0, 0)); P = lambda c: (int(round(B[c][0] * u)), int(round(B[c][1] * u)))
    for c, _, l in HAUT: im.alpha_composite(tuile(u, c, l, B[c][2], B[c][3], True, c == cc), P(c))
    for c, t in COTE: im.alpha_composite(tuile(u, c, (t,), B[c][2], B[c][3], False, c == cc), P(c))
    return im
def equerre(u, compris=None, rate=False, part=1.0):
    """L'image entière (RGBA). compris : {"cle", "phrase"} ; rate : il a parlé, pas compris ; part : temps qui reste, de 1 à 0."""
    B = boites(); cc = compris["cle"] if compris and compris["cle"] in INFO else None; im = _base(u, cc if cc in B else None).copy(); im.alpha_composite(_coin(u, compris if cc else None, rate, part), (int(round(B["coin"][0] * u)), int(round(B["coin"][1] * u)))); return im

DW, DH, DY = 1240, 858, 212
COLONNES = (("marco", "virage"), ("travail",), ("tour", "voiture", "ecran"))
@lru_cache(2)
def tableau(u):
    D = commandes(); E = lambda v: int(round(v * u)); W, H = E(DW), E(DH); im = _arrondi(u, W, H, 20, FOND, (74, 82, 104), 2, 246); d = ImageDraw.Draw(im); im.alpha_composite(micro(E(52)), (E(20), E(12)))
    d.text((E(84), E(30)), "Dis « Marco Marco », attends sa réponse, puis ta commande.", font=pol("gras", E(27)), fill=BLANC, anchor="lm"); d.text((E(84), E(57)), "Tu peux en enchaîner plusieurs. « merci » : il arrête d'écouter.", font=pol("demi", E(18)), fill=GRIS, anchor="lm"); cw = (DW - 40 - 2 * 14) / 3; haut = 84
    for i, fs in enumerate(COLONNES):
        L = [(f, [k for k in D if INFO[k][0] == f]) for f in fs]; n = sum(len(k) for _, k in L); rh = min(48.0, (DH - haut - 14 - 34 * len(L)) / n); y = haut; x = 20 + i * (cw + 14)
        for f, K in L:
            c = COUL[f]; d.rounded_rectangle((E(x), E(y + 3), E(x + cw), E(y + 29)), radius=E(8), fill=c); d.text((E(x + 12), E(y + 16)), NOMS[f], font=pol("gras", E(19)), fill=NOIR, anchor="lm"); y += 34
            for k in K:
                p = E(rh - 5); im.alpha_composite(icone(k, p), (E(x + 4), E(y + 2))); xt = E(x + rh + 6); lt = E(x + cw - 4) - xt; F = D[k][::-1] if k.startswith("s_") else D[k]; a = F[0]; b = "" if len(F) < 2 else "  ou « %s »" % F[1]; fa = tient(a, "gras", E(20), lt, E(14)); d.text((xt, E(y + rh * .32)), a, font=fa, fill=c, anchor="lm"); la = fa.getlength(a); fb = pol("demi", E(14.5))
                if b and la + fb.getlength(b) <= lt: d.text((xt + la, E(y + rh * .34)), b, font=fb, fill=GRIS, anchor="lm")
                d.text((xt, E(y + rh * .75)), INFO[k][2], font=tient(INFO[k][2], "demi", E(15.5), lt, E(12)), fill=(214, 220, 234), anchor="lm"); y += rh
    return im

COIN, POSE_S, LACHE_S, ALLUME_S, RATE_S, OUBLI_S = 46, 0.12, 0.35, 1.6, 1.4, 20
class Cerveau:
    def __init__(s, sw, sh): s.sw, s.sh = sw, sh; s.u = sh / 1080.0; s.e = {}; s.det = False; s.t_coin = None; s.t_hors = None; s.arme = False; s.sou = None; s.t_sou = 0.0; s.total = 9.6; s.jus = 0.0
    def decider(s, t, ecoute=None, souris=None):
        """(« rien » | « equerre » | « tableau », compris, raté, part du temps qui reste)."""
        if ecoute is not None: s.e = ecoute
        u = s.u; e = s.e
        if souris:
            if souris != s.sou: s.sou, s.t_sou = souris, t
            x, y = souris; coin = s.sw - COIN * u <= x <= s.sw and 0 <= y <= COIN * u; dedans = coin or s.sw - (DW + MARGE + 30) * u <= x <= s.sw and 0 <= y <= (DY + DH + 20) * u and (y >= (DY - 20) * u or x >= s.sw - (LARG + MARGE) * u)
            if not s.det:
                if not coin: s.t_coin = None; s.arme = True
                elif s.arme: s.t_coin = s.t_coin or t; s.det = t - s.t_coin >= POSE_S; s.t_hors = None
            elif t - s.t_sou > OUBLI_S: s.det = s.arme = False; s.t_coin = None
            elif dedans: s.t_hors = None
            else: s.t_hors = s.t_hors or t; s.det = t - s.t_hors < LACHE_S
        else: s.det = False; s.t_coin = None
        if s.det: return "tableau", None, False, 1.0
        c = e.get("compris"); vif = c and 0 <= t - c["t"] < ALLUME_S and c["cle"] is not None; reste = float(e.get("jusqua") or 0) - t; ouverte = e.get("etat") == "ouverte" and reste > 0
        if not ouverte and not (vif and t - c["t"] < .9): s.jus = 0.0; return "rien", None, False, 0.0
        if float(e.get("jusqua") or 0) > s.jus: s.jus = float(e["jusqua"]); s.total = max(1.0, reste)
        cle = c["cle"] if vif else None; cle = "ajoute" if str(cle).startswith("ajoute_") else "enleve" if str(cle).startswith("enleve_") else cle
        return "equerre", {"cle": cle, "phrase": c["phrase"]} if vif and cle in INFO else None, not vif and 0 <= t - float(e.get("rate") or 0) < RATE_S, max(0.0, reste / s.total)
    def place(s, quoi): u = s.u; return (int(s.sw - (LARG + MARGE) * u), int(MARGE * u)) if quoi == "equerre" else (int(s.sw - (DW + MARGE) * u), int(DY * u))
def annoncer(jusqua, f=OUVERTE):
    try:
        with open(f + ".part", "w", encoding="utf-8") as h: json.dump({"jusqua": jusqua}, h)
        os.replace(f + ".part", f)
    except OSError: pass
def fausse_ecoute(t0):
    """Pour les essais : un appel, trois commandes, un raté, merci. f(t) -> ce que contiendrait ecoute.json."""
    S = [(0.5, "ouverte", None), (3.0, "ouverte", ("travaille le freinage", "s_freinage")), (6.0, "ouverte", "rate"), (8.0, "ouverte", ("record", "record")), (10.5, "repos", ("merci", "merci"))]
    def f(t):
        x = (t - t0) % 13; r = {"etat": "repos", "compris": None, "rate": 0, "jusqua": 0}
        for a, etat, q in S:
            if x >= a: r.update(etat=etat, jusqua=t - x + a + 6 if etat == "ouverte" else 0); r.update(rate=t - x + a) if q == "rate" else r.update(compris={"phrase": q[0], "cle": q[1], "t": t - x + a}, rate=0) if q else None
        return r
    return f

def main(mode="vrai", arg=None):
    import ctypes as C, subprocess
    from ctypes import wintypes as WT
    U, K, G = C.WinDLL("user32", use_last_error=True), C.WinDLL("kernel32", use_last_error=True), C.WinDLL("gdi32"); P = C.c_void_p; LR = C.c_ssize_t; PROC = C.WINFUNCTYPE(LR, P, C.c_uint, C.c_size_t, LR); faux = mode != "vrai"
    class WC_(C.Structure): _fields_ = [("cb", C.c_uint), ("style", C.c_uint), ("proc", PROC), ("a", C.c_int), ("b", C.c_int), ("inst", P), ("ico", P), ("cur", P), ("br", P), ("menu", WT.LPCWSTR), ("nom", WT.LPCWSTR), ("ico2", P)]
    class BH(C.Structure): _fields_ = [("sz", WT.DWORD), ("w", C.c_long), ("h", C.c_long), ("pl", WT.WORD), ("bits", WT.WORD), ("comp", WT.DWORD), ("si", WT.DWORD), ("x", C.c_long), ("y", C.c_long), ("u", WT.DWORD), ("i", WT.DWORD)]
    class BF(C.Structure): _fields_ = [("op", C.c_ubyte), ("fl", C.c_ubyte), ("a", C.c_ubyte), ("af", C.c_ubyte)]
    for f, r, a in ((K.CreateMutexW, P, [P, WT.BOOL, WT.LPCWSTR]), (K.GetModuleHandleW, P, [WT.LPCWSTR]), (K.OpenProcess, P, [WT.DWORD, WT.BOOL, WT.DWORD]), (K.CloseHandle, WT.BOOL, [P]), (K.QueryFullProcessImageNameW, WT.BOOL, [P, WT.DWORD, WT.LPWSTR, C.POINTER(WT.DWORD)]), (U.RegisterClassExW, WT.ATOM, [P]), (U.CreateWindowExW, P, [WT.DWORD, WT.LPCWSTR, WT.LPCWSTR, WT.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, P, P, P, P]),
                    (U.DefWindowProcW, LR, [P, C.c_uint, C.c_size_t, LR]), (U.GetDC, P, [P]), (G.CreateCompatibleDC, P, [P]), (G.CreateDIBSection, P, [P, P, C.c_uint, P, P, WT.DWORD]), (G.SelectObject, P, [P, P]), (G.DeleteObject, WT.BOOL, [P]), (U.UpdateLayeredWindow, WT.BOOL, [P, P, P, P, P, P, WT.DWORD, P, WT.DWORD]), (U.ShowWindow, WT.BOOL, [P, C.c_int]), (U.SetWindowPos, WT.BOOL, [P, P, C.c_int, C.c_int, C.c_int, C.c_int, C.c_uint]),
                    (U.PeekMessageW, WT.BOOL, [P, P, C.c_uint, C.c_uint, C.c_uint]), (U.DispatchMessageW, LR, [P]), (U.GetWindowRect, WT.BOOL, [P, P]), (U.GetWindowLongPtrW, LR, [P, C.c_int]), (U.GetForegroundWindow, P, []), (U.GetWindowThreadProcessId, WT.DWORD, [P, C.POINTER(WT.DWORD)]), (U.CreateDesktopW, P, [WT.LPCWSTR, P, P, WT.DWORD, WT.DWORD, P]), (U.SetThreadDesktop, WT.BOOL, [P])): f.restype, f.argtypes = r, a
    if mode == "essai":
        h = U.CreateDesktopW("ACE_aide_%d" % os.getpid(), None, None, 0, 0x10000000, None)
        if not h or not U.SetThreadDesktop(h): raise SystemExit("bureau invisible impossible : essai abandonné, rien affiché")
    elif not faux:
        verrou = K.CreateMutexW(None, False, "Atelier_ACE_aide_memoire")
        if not verrou or C.get_last_error() == 183: return
    try: C.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    S = {"jeu": time.time(), "fin": False, "vis": False, "mt": 0, "dessus": 0}
    def guetter():
        while not S["fin"]:
            try:
                if __import__("jeu_vivant").ouvert(): S["jeu"] = time.time()
            except Exception: pass
            if time.time() - S["jeu"] > 180: S["fin"] = True; return
            time.sleep(15)
    if not faux: threading.Thread(target=guetter, daemon=True).start()
    sw, sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); X = Cerveau(sw, sh); u = X.u; inst = K.GetModuleHandleW(None); proc = PROC(lambda h, m, w, l: 3 if m == 0x21 else U.DefWindowProcW(h, m, w, l)); cl = WC_(C.sizeof(WC_), 0, proc, 0, 0, inst, None, None, None, None, "ACE_aide", None); U.RegisterClassExW(C.byref(cl)); ecran = U.GetDC(None); mem = G.CreateCompatibleDC(ecran)
    hw = U.CreateWindowExW(0x80000 | 0x20 | 0x08000000 | 0x80 | 0x8, "ACE_aide", "", 0x80000000, 0, 0, 1, 1, None, None, inst, None)
    def poser(im, x, y, alpha):
        im = im.convert("RGBa"); w, h = im.size; bh = BH(C.sizeof(BH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); bits = P(); bmp = G.CreateDIBSection(mem, C.byref(bh), 0, C.byref(bits), None, 0); d = im.tobytes("raw", "BGRa"); C.memmove(bits, d, len(d)); old = G.SelectObject(mem, bmp)
        U.UpdateLayeredWindow(hw, ecran, C.byref(WT.POINT(x, y)), C.byref(WT.SIZE(w, h)), mem, C.byref(WT.POINT(0, 0)), 0, C.byref(BF(0, 0, int(alpha * 255), 1)), 2); G.SelectObject(mem, old); G.DeleteObject(bmp)
        if not S["vis"]: U.SetWindowPos(hw, P(-1), 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x40 | 0x200); S["vis"] = True
    pr = {"h": None, "r": False}
    def premier():
        h = U.GetForegroundWindow()
        if h != pr["h"]:
            pr.update(h=h, r=False); pid = WT.DWORD(); h and U.GetWindowThreadProcessId(h, C.byref(pid)); q = K.OpenProcess(0x1000, False, pid.value) if pid.value else None
            if q: b = C.create_unicode_buffer(1024); n = WT.DWORD(1024); pr["r"] = bool(K.QueryFullProcessImageNameW(q, 0, b, C.byref(n))) and b.value.lower().endswith("\\" + JEU.lower()); K.CloseHandle(q)
        return pr["r"]
    equerre(u); equerre(u, {"cle": "s_freinage", "phrase": ""}); threading.Thread(target=tableau, args=(u,), daemon=True).start()
    t0 = time.time(); faire = fausse_ecoute(t0) if faux else None; msg = (C.c_byte * 64)(); cle = None; ne = 0.0; dit = 0.0; D = []; vus = []; c0 = time.process_time(); pt = WT.POINT()
    while not S["fin"]:
        t = time.time(); q0 = time.perf_counter(); quoi = "rien"
        if faux and t - t0 > (13 if mode == "essai" else float(arg or 20)): break
        try:
            e = None
            if faux: e = faire(t)
            else:
                try:
                    m = os.stat(ECOUTE).st_mtime_ns
                    if m != S["mt"]: e = json.load(open(ECOUTE, encoding="utf-8")); S["mt"] = m
                except (OSError, ValueError): pass
            devant = faux or premier(); so = (pt.x, pt.y) if not faux and devant and U.GetCursorPos(C.byref(pt)) else None
            if faux and mode == "essai" and 11.5 < t - t0 < 12.8: so = (sw - 5, 5) if t - t0 > 11.6 else (sw // 2, 500)
            quoi, compris, rate, part = X.decider(t, e, so); quoi = quoi if devant else "rien"
            if quoi != "rien":
                n = (quoi, compris and compris["cle"], compris and compris["phrase"], rate, int(part * 24)); a = None
                if cle is None or cle[0] != quoi: ne = t
                a = min(1.0, .35 + (t - ne) / .15)
                if n + (a,) != cle: im = equerre(u, compris, rate, part) if quoi == "equerre" else tableau(u); poser(im, *X.place(quoi), a); cle = n + (a,); D.append(time.perf_counter() - q0); vus.append((round(t - t0, 1),) + n[:2])
                if t > dit: annoncer(t + .7) if not faux else None; dit = t + .3
                if t - S["dessus"] > 1: S["dessus"] = t; U.SetWindowPos(hw, P(-1), 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x200)
            elif S["vis"]: U.ShowWindow(hw, 0); S["vis"] = False; cle = None; dit = 0.0; annoncer(0) if not faux else None
        except Exception as x:
            if mode == "essai": raise
            if t - S.get("err", 0) > 5: S["err"] = t; journal(repr(x))
        while U.PeekMessageW(msg, None, 0, 0, 1): U.DispatchMessageW(msg)
        time.sleep(.03 if quoi != "rien" else .07)
    if faux:
        r = (C.c_long * 4)(); U.GetWindowRect(hw, C.byref(r)); st = U.GetWindowLongPtrW(hw, -20); D.sort(); print(json.dumps({"ecran": [sw, sh], "fenetre": list(r), "styles_ok": all(st & b for b in (0x80000, 0x20, 0x08000000, 0x80, 0x8)), "dessin_ms": {"mediane": round(1000 * D[len(D) // 2], 1), "maxi": round(1000 * D[-1], 1), "n": len(D)}, "processeur_pct_d_un_coeur": round(100 * (time.process_time() - c0) / max(.1, time.time() - t0), 1), "vus": [v for i, v in enumerate(vus) if not i or v[1:] != vus[i - 1][1:]]}, ensure_ascii=False, indent=1))
        if mode == "essai" and arg: equerre(u, {"cle": "s_freinage", "phrase": "travaille le freinage"}).save(arg)
def journal(x):
    try: open(os.path.join(ICI, "aide_memoire.log"), "a", encoding="utf-8").write(time.strftime("%d/%m %H:%M:%S ") + x + "\n")
    except Exception: pass
if __name__ == "__main__":
    A_ = sys.argv[1:]; main("essai", A_[1] if len(A_) > 1 else None) if A_[:1] == ["--essai"] else main("montrer", A_[1] if len(A_) > 1 else 20) if A_[:1] == ["--montrer"] else main()
