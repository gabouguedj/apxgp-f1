# -*- coding: utf-8 -*-
'LE TABLEAU DE BORD .'
import json, math, os, sys, threading, time
import numpy as np
from PIL import Image, ImageDraw
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); COACH = os.path.join(RAC, "coach"); [sys.path.insert(0, x) for x in (COACH, ICI) if x not in sys.path]
import bulle_virage as B, soleil, a_l_ecran as E, styles_panneaux as ST
REGLAGES = os.path.join(ICI, "tableau_reglages.json"); JEU = "AssettoCorsaEVO.exe"

W, H = 840, 328
R = {"actif": True, "bips": True, "volume_bips": 0.5, "haut": 0.668, "decale_x": 0.0, "echelle": 1.0, "clignote_par_s": 2.6, "soleils_clignotent_s": 15.0, "images_s": 60, "manque": True}
def regler():
    try: R.update({k: v for k, v in json.load(open(REGLAGES, encoding="utf-8")).items() if k in R})
    except Exception: pass
def allume(t): return int(t * R["clignote_par_s"] * 2) % 2 == 0

TR_KMH = {1: 107.3, 2: 87.0, 3: 73.8, 4: 62.1, 5: 53.4, 6: 46.2, 7: 40.1, 8: 34.8}
DESCEND_TR, MONTE_TR = 13000, 13000
REACTION_S = 0.25
def ecart(a, b): return (a - b + 0.5) % 1.0 - 0.5
class Phase:
    """suivre(t, npos, km/h, frein, gaz, rapport, p) -> (« entree », « corde » ou « sortie » ; le bip à jouer ou None ; mètres avant de freiner). p : prochain_virage.json."""
    def __init__(s): s.cle = None; s.ph = "entree"; s.h = []; s.point = None; s.freine = None; s.dep = None
    def _entrer(s, p, df, dc, ds):
        s.cle = p["virage"]; s.ph = "entree" if df > 0 or dc > 0 else "corde" if ds > 0 and dc > -5 else "sortie"; s.point = None; s.freine = None; s.dep = df; s.g = None
    def suivre(s, t, npos, v, frein, gaz, rapport, p):
        q = p.get("npos"); L = p.get("L")
        if not q or not L: return "entree", None, B.distance(p, t)
        df, dt_, dc, dg, ds = (ecart(q[k], npos) * L for k in ("frein", "tourne", "corde", "gaz", "sortie")); ms = max(v / 3.6, 1.0)
        s.h = [x for x in s.h if 0 <= t - x[0] < .22] + [(t, v)]; a = (s.h[-1][1] - s.h[0][1]) / (s.h[-1][0] - s.h[0][0]) if s.h[-1][0] - s.h[0][0] > .08 else 0.0
        if s.cle != p["virage"] or df > s.dep + 60: s._entrer(p, df, dc, ds)
        s.dep = df; re, rc, rs = p.get("rapport_entree"), p.get("rapport"), p.get("rapport_sortie"); bip = None; vp = v + a * REACTION_S
        if s.ph == "entree":
            if df <= 0 and dc < 400:
                s.point = s.point or t; s.freine = s.freine or (t if frein > .12 else None)
                libre = s.freine and t - s.freine > .1 or t - s.point > .9 or not p.get("gros")
                if re and rc and re != rc: ok = vp * TR_KMH.get(rc, 40) <= DESCEND_TR
                else: ok = dt_ <= ms * REACTION_S
                if (libre and ok) or dc <= ms * .45: s.ph = "corde"; bip = "corde" if re != rc and ds > 0 and libre else None
        elif s.ph == "corde" and dc <= 0:
            s.g = s.g or rapport
            if rs and rc and rs > rc: ok = vp * TR_KMH.get(rc, 40) >= MONTE_TR or (s.g and rapport > s.g)
            else: ok = dg <= 0

            if ok or ds <= max(ms * .35, .45 * (ds - dc)): s.ph = "sortie"; bip = "sortie" if rs != rc and not (rapport and rs and rs > (rc or 0) and rapport >= rs) else None
        return s.ph, bip, df
class Juge:
    'Voir CLAUDE.md.'
    def __init__(s): s.e = s.q = None; s.t0 = 0.0
    def suivre(s, t, g, v, frein, gaz, ph, df, ds, p):
        if g is None or v < 45: s.e = s.q = None; return None, False
        tr = v * TR_KMH.get(g, 35); dessous = v * TR_KMH.get(g - 1, 200) if g > 1 else 99999; dans = df is not None and df <= 0 and ds is not None and ds > -10; cible = (p or {}).get({"entree": "rapport_entree", "corde": "rapport", "sortie": "rapport_sortie"}[ph]) if dans else None
        if cible: e = "haut" if g > cible and dessous <= DESCEND_TR else "bas" if g < cible and (ph != "sortie" or tr >= 12200) and v * TR_KMH.get(cible, 40) >= 6500 else "bon"
        else: e = "bas" if tr >= 13100 and g < 8 and gaz > .5 and frein < .05 else "haut" if gaz > .5 and dessous <= 10800 else "bon"
        if e != s.q: s.q = e; s.t0 = t
        if s.e is None or t - s.t0 >= (.12 if e == "bon" else .22): s.e = e
        return s.e, dans
class Boite:
    """Le rapport à montrer : le jeu passe par le point mort entre deux rapports ; « N » seulement s'il y reste. brut : 0 marche arrière, 1 point mort, 2 première."""
    def __init__(s): s.g = 1; s.n = None
    def lire(s, brut, t):
        if brut != 1: s.g = brut; s.n = None
        else: s.n = s.n or t; s.g = 1 if t - s.n > .25 else s.g
        return s.g
def nom_rapport(brut): return "R" if brut == 0 else "N" if brut == 1 else str(brut - 1)

NUIT, CASE, HAUT_CASE, LIGNE = (7, 8, 12), (19, 22, 30), (30, 34, 46), (52, 58, 74)
JAUNE, BLANC, GRIS, NOIR, ROUGE, ORANGE, BLEU, ALERTE = B.JAUNE, B.BLANC, B.GRIS, B.NOIR, (255, 58, 72), B.NOTES["orange"], B.BLEU, (214, 18, 42)

MA, PW, CW, Y1, H1, Y2, H2, Y3, H3 = 6, 100, 197, 8, 104, 117, 165, 286, 34; X1 = [118 + i * (CW + 6.5) for i in range(3)]; LB = X1[2] + CW - X1[0]
CASES = {"distance": (X1[0], Y1, CW, H1), "rapport": (X1[1], Y1, CW, H1), "trois": (X1[2], Y1, CW, H1), "entree": (X1[0], Y2, CW, H2), "corde": (X1[1], Y2, CW, H2), "sortie": (X1[2], Y2, CW, H2), "bande": (X1[0], Y3, LB, H3), "haut": (X1[0], Y1, LB, H1), "frein": (MA, 4, PW, H - 8), "gaz": (W - MA - PW, 4, PW, H - 8)}
NOMS = {"entree": "ENTRÉE", "corde": "CORDE", "sortie": "SORTIE"}; A_LA = {"entree": "à l'entrée", "corde": "à la corde", "sortie": "à la sortie"}
MAUVAIS = 70
TROP_HAUT, TROP_BAS, BON = (255, 24, 48), (120, 232, 255), (52, 226, 124)
class Tableau:
    """a : l'image entière (hauteur, largeur, BGRA prémultiplié). Chaque peindre_* rend vrai si quelque chose a changé."""
    def __init__(s, u):
        s.u = u; s.w, s.h = int(W * u), int(H * u); s.J = []; o = B.Outil(u, W, H); o.boite(PW + MA + 2, 0, W - PW - MA - 2, H, 17, NUIT + (255,), LIGNE, 1.6); im = o.rendre().convert("RGBa"); s.a = np.asarray(im)[..., [2, 1, 0, 3]].copy(); s.cles = {}; s.fonds = {}; s.sol = None; s.ped = {k: s._pedale(k) for k in ("frein", "gaz")}
    def place(s, c): x, y, w, h = CASES[c]; u = s.u; return int(round(x * u)), int(round(y * u)), int(w * u), int(h * u)
    def _coller(s, c, im):
        x, y, w, h = s.place(c); q = np.asarray(im.convert("RGB")); s.a[y:y + h, x:x + w, :3] = q[:h, :w, ::-1]
    def _toile(s, c, fond=CASE, bord=None, clair=HAUT_CASE):
        """Une case : fond plein, un filet de lumière en haut, coins arrondis sur la nuit."""
        _, _, w, h = CASES[c]; o = B.Outil(s.u, w, h); o.rect(0, 0, w, h, NUIT + (255,)); ST.actif() or o.boite(0, 0, w, h, 12, clair + (255,)); o.boite(0, 0 if ST.actif() else 1.6, w, h, 12, fond + (255,), bord, 3.0); return o
    def _finir(s, c, o): s.J += [dict(z, case=c) for z in o.J["textes"]]; s.J = s.J[-60:]; s._coller(c, o.rendre())

    def distance(s, m, gros, vire, on, coup=0, radar=False):
        """m : mètres avant de freiner ; vire : dans le virage (m = le freinage d'après, en gris). radar : les bips sonnent, le chiffre est rouge et grossit ; coup : 0 au repos, 1 il saute avec le bip, 2 toute la case s'allume."""
        ici = not vire and m is not None and m < 20 and not radar; v = None if m is None or ici else B.arrondi(max(0, m)); cle = (ici and on, ici, v, gros, vire, coup, radar)
        if s.cles.get("distance") == cle: return False
        s.cles["distance"] = cle; mot = "FREINE" if gros else "LÈVE"; xm = CW / 2
        if ici or v is None:
            o = s._toile("distance", *((ALERTE, BLANC, (255, 120, 130)) if ici and on else (((70, 8, 20), ALERTE) if ici else ())))
            if ici: o.texte(xm, 71, mot, "b", 56, BLANC, CW - 14, "ms", role="gros")
            else: o.texte(xm, 74, "–", "b", 80, GRIS, CW - 14, "ms")
            s._finir("distance", o); return True
        c = BLANC if coup == 2 else ((255, 150, 150) if coup else ROUGE) if radar else (120, 128, 148) if vire else ORANGE if v < 100 else BLANC; f = (c if not radar else coup == 2, vire, gros, radar)
        if f not in s.fonds:
            o = s._toile("distance", *((ALERTE, BLANC, (255, 120, 130)) if coup == 2 else ((52, 8, 18), ROUGE) if radar else ()))
            if not radar: o.texte(xm, 20, "FREIN SUIVANT" if vire else mot + " DANS", "b", 16, c if c == ORANGE else GRIS, CW - 14, "ms")
            s.J += [dict(z, case="distance") for z in o.J["textes"]]; s.fonds[f] = o.rendre().convert("RGB")
        im = s.fonds[f].copy(); d = ImageDraw.Draw(im); u = s.u; px = int((104 + 16 * (1 - v / 200.0) if radar else 92) * u * (1.13 if coup else 1.0) * (.86 if ST.T.get("contour") or ST.T.get("pixel") else 1.0)); t = str(v)
        while px > 40 * u and B.largeur(t, "b", px) > (CW - (14 if radar else 58 if ST.T.get("contour") else 40)) * u: px -= 1
        x0 = xm * u if radar else (xm - 8) * u; yb = (H1 / 2 * u + px * .345) if radar else 93 * u; ST.texte(im, d, x0, yb, t, B.police("b", px), px, c, "ms", u); radar or ST.texte(im, d, x0 + B.largeur(t, "b", px) / 2 + (4 + (7 if ST.T.get("contour") else 0)) * u, yb, "m", B.police("b", int(22 * u)), int(22 * u), GRIS if c == BLANC else c, "ls", u)
        s.J.append({"texte": t, "l": B.largeur(t, "b", px) / u, "place": CW - 12, "y": yb / u, "px": px / u, "role": "gros", "case": "distance"}); s.J = s.J[-60:]
        if not vire and v < 300 and not radar: d.rectangle((12 * u, 98 * u, (12 + (CW - 24) * v / 300.0) * u, 101 * u), fill=ST.coul(c, "trace"))
        s._coller("distance", im); return True
    def freine(s, k):
        """Le point de freinage : le mot prend toute la rangée du haut et s'inverse. k : None (fini), vrai ou faux."""
        if s.cles.get("haut") == k: return False
        if k is None:
            x, y, w, h = s.place("haut"); s.a[y:y + h, x:x + w, :3] = ST.coul(NUIT)[::-1]; s.cles["haut"] = None; [s.cles.pop(c, None) for c in ("distance", "rapport", "trois")]; return True
        s.cles["haut"] = k; o = s._toile("haut", *(((255, 24, 40), BLANC, (255, 120, 130)) if k else (BLANC, (255, 24, 40), BLANC))); o.texte(LB / 2, 93, "FREINE !", "b", 122, BLANC if k else (214, 0, 24), LB - 24, "ms", role="gros"); s._finir("haut", o); return True
    def rapport(s, brut, saut=None, on=True, etat=None):
        """saut : (« corde » ou « sortie », rapport à prendre) pendant le bip : la case change de couleur et montre la flèche et le rapport."""
        t = nom_rapport(brut); cle = (t, saut, (saut or etat in ("haut", "bas")) and on, etat)
        if s.cles.get("rapport") == cle: return False
        s.cles["rapport"] = cle
        if saut:
            bas = saut[0] == "corde"; c = TROP_HAUT if bas else TROP_BAS; o = s._toile("rapport", c if on else (60, 8, 18) if bas else (6, 40, 60), BLANC if on else c); e = BLANC if bas or not on else NOIR; e = e if on else c; g = str(saut[1] or "")
            [o.trait([(22, y), (52, y + (22 if bas else -22)), (82, y)], e, 13) for y in ((26, 54) if bas else (50, 78))]; o.texte(138, 94, g, "b", 118, e, 100, "ms", role="gros")
        elif etat in ("haut", "bas"):
            c = TROP_HAUT if etat == "haut" else TROP_BAS; o = s._toile("rapport", c if on else (60, 8, 18) if etat == "haut" else (6, 40, 60), BLANC if on else c); e = (BLANC if etat == "haut" else NOIR) if on else c; o.texte(74, 94, t, "b", 118, e, 100, "ms", role="gros"); o.poly(e, *((132, 32, 184, 32, 158, 74) if etat == "haut" else (132, 74, 184, 74, 158, 32)))
        else: bon = etat == "bon"; o = s._toile("rapport", (10, 58, 34) if bon else CASE, BON if bon else (96, 104, 126)); o.texte(CW / 2, 94, t, "b", 118, JAUNE if t in "RN" else BON if bon else BLANC, CW - 20, "ms", role="gros")
        s._finir("rapport", o); return True
    def trois(s, r, fautes, ph, on, nom="", etat=None):
        """r : les trois rapports ; fautes : les phases ratées la dernière fois (agrandies) ; ph : celle du moment (clignote)."""
        cle = (tuple(r), tuple(fautes), ph if any(r) else None, bool(on) and any(r), nom, etat)
        if s.cles.get("trois") == cle: return False
        s.cles["trois"] = cle; o = s._toile("trois"); o.texte(CW / 2, 17.5, (nom or "PROCHAIN VIRAGE").upper(), "b", 15, BLEU, CW - 14, "ms", .7, "nom")
        gr = [mo in fautes for mo in E.PHASES]; mal = etat in ("haut", "bas"); p = [(1.6 if mo == ph else .92) if mal else 1.25 if g else 1.0 for mo, g in zip(E.PHASES, gr)];
        x = 5.0; tot = CW - 10.0
        for mo, v, g, q in zip(E.PHASES, r, gr, p):
            w = tot * q / sum(p); moi = mo == ph and v; J_, N_ = (JAUNE, (74, 62, 0)) if etat is None else (BON, (10, 58, 34)) if etat == "bon" else (TROP_HAUT, (60, 8, 18)) if etat == "haut" else (TROP_BAS, (6, 40, 60)); vif = moi and (on or etat == "bon"); g = (g and not mal) or (moi and mal); o.boite(x + 1.5, 22, x + w - 1.5, 100, 9, (J_ if vif else N_ if moi else (34, 39, 53)) + (255,), J_ if moi else (255, 92, 92) if g else (74, 82, 104), 2.2 if moi or g else 1.4); c = (BLANC if etat == "haut" else NOIR) if vif else J_ if moi else (255, 176, 176) if g else BLANC
            px = (77 if g else 56 if mal else 66) * (.8 if ST.T.get("contour") else 1); o.texte(x + w / 2, (77 if ST.T.get("contour") else 81) if g else 76 if mal else 78, str(v) if v else "–", "b", px, c, w - 2, "ms", .55, "grand" if g else "petit"); o.texte(x + w / 2, 95.5, NOMS[mo], "b", 12.5, c if moi else GRIS, w - 3.5, "ms", .75, "moment"); x += w
        s._finir("trois", o); return True

    def _pedale(s, c):
        _, _, w, h = CASES[c]; y0, y1 = 30.0, h - 5.0; dep, mil, haut = ((120, 6, 20), (236, 28, 44), (255, 120, 60)) if c == "frein" else ((4, 92, 40), (24, 204, 92), (150, 255, 90)); X = (lambda x: w - x) if c == "frein" else (lambda x: x); large = lambda k: 40 + 56 * max(0.0, min(1.0, k)) ** 1.35; out = []
        def bloc(o, a, b, c_, m=0.0):
            z = o.k * 2; Y = lambda k: y1 - (y1 - y0) * k; o.d.polygon([v * z for v in (X(2 + m), Y(a), X(2 + large(a) - m), Y(a), X(2 + large(b) - m), Y(b), X(2 + m), Y(b))], fill=ST.coul(c_) + (255,))
        for genre in ("vide", "plein", "manque", "creux"):
            o = B.Outil(s.u, w, h); n = 16; f0 = 2.4 / (y1 - y0); o.d.polygon([v * o.k * 2 for v in (X(0), 0, X(w), 0, X(w), y0 - 2, X(46), h, X(0), h)], fill=ST.coul(NUIT) + (255,))
            for i in range(n):
                a, b = i / n + f0 / 2, (i + 1) / n - f0 / 2; k = (i + .5) / n; f = [int(p + (q - p) * k / .6) for p, q in zip(dep, mil)] if k < .6 else [int(p + (q - p) * (k - .6) / .4) for p, q in zip(mil, haut)]
                if genre == "plein": bloc(o, a, b, tuple(f)); bloc(o, b - .012, b - .003, tuple(min(255, int(v + (255 - v) * .5)) for v in f), 2); bloc(o, a, a + .010, tuple(int(v * .62) for v in f))
                else: bloc(o, a, b, (255, 255, 255) if genre == "manque" and not i % 2 else (255, 226, 60) if genre == "manque" else (96, 16, 26) if genre == "creux" and c == "frein" else (20, 74, 40) if genre == "creux" else (32, 36, 48) if (i + 1) % 4 else (46, 51, 66))
            al = genre in ("manque", "creux"); al and o.boite(3, 2, w - 3, 25, 6, ((255, 226, 60) if genre == "manque" else (70, 8, 20)) + (255,)); o.texte(w / 2, 21, ("PLUS !" if al else "FREIN" if c == "frein" else "GAZ"), "b", 20, (NOIR if genre == "manque" else (255, 226, 60)) if al else tuple(haut) if c == "gaz" else (255, 110, 100), w - 10, "ms", .8, "pedale"); s.J += [dict(z, case=c) for z in o.J["textes"]]; out.append(np.asarray(o.rendre().convert("RGBa"))[..., [2, 1, 0, 3]].copy())
        x, y, w_, h_ = s.place(c); s.a[y:y + h_, x:x + w_] = out[0]; return out + [int(y0 * s.u), int(y1 * s.u)]
    def pedale(s, c, v, ia=None, manque=None):
        """v : sa pédale ; ia : celle de l'IA au même endroit (un trait jaune) ; manque : None, sinon vrai ou faux : la part qui manque s'allume et s'éteint."""
        vide, plein, m1, m0, y0, y1 = s.ped[c]; n = int(round((y1 - y0) * max(0.0, min(1.0, v)))); ni = None if ia is None else int(round((y1 - y0) * max(0.0, min(1.0, ia)))); cle = (n, ni, manque)
        if s.cles.get(c) == cle: return False
        s.cles[c] = cle; x, y, w, h = s.place(c); T = s.a[y:y + h, x:x + w]; m = y1 - n; T[:] = vide; T[m:y1] = plein[m:y1]
        if manque is not None: q = m1 if manque else m0; a = y1 - max(ni or 0, n); T[:y0 - 2] = q[:y0 - 2]; T[a:m] = q[a:m]
        d = T[..., 3] > 200
        if n > 2: b = max(1, int(2.0 * s.u)); T[m:m + b][d[m:m + b]] = 255
        if ni is not None and ni > 8: a = y1 - ni; b = max(2, int(2.4 * s.u)); T[a:a + b][d[a:a + b]] = (60, 226, 255, 255)
        return True

    def preparer(s, m):
        """Dessine les trois cases, allumées et éteintes, une fois par virage (à faire à part : une centaine de millisecondes). Rend ce que soleils() attend."""
        a = (m or {}).get("arbre") or {}; F = E.phases_de(a); q = (a.get("defauts") or [None])[0]; suj = B.sujets(a); out = {}; J = []; pire = F["pire"]; note = a.get("note") if a.get("note") is not None else (m or {}).get("note")
        rouges = [mo for mo in E.PHASES if (mo in F["fautes"] and (F[mo]["note"] if F[mo]["note"] is not None else 100) < MAUVAIS) or (mo == pire and mo in F["fautes"])]
        cou = {}
        for i, mo in enumerate(E.PHASES):
            f = (a.get("arbre") or {}).get(mo) or {}; x = F[mo]; n = x["note"]; c = B.coul(n); im = []; w = CW
            D_ = [d for d in a.get("defauts") or [] if d.get("moment") == mo and mo in F["fautes"] and d.get("sujet") in suj]; fa = next((d["sujet"] for d in D_ if d.get("code") == x["code"]), D_[0]["sujet"] if D_ else None)
            if fa is None and mo in rouges: z_ = [(v_["note"], k_) for k_, v_ in f.items() if k_ in suj and (v_ or {}).get("note") is not None]; fa = min(z_)[1] if z_ else None
            cou[mo] = fa
            for on in ((True, False) if mo in rouges else (False,)):
                fond, bord = ((196, 14, 36), (255, 214, 214)) if on else ((46, 12, 20), (150, 26, 42)) if mo in rouges else (CASE, None); o = s._toile(mo, fond, bord, (255, 90, 104) if on else HAUT_CASE)
                soleil.dessiner_3d(o, 69, 68, 63, [(k, (f.get(k) or {}).get("note")) for k in suj], n, fa, c, (on if mo in rouges else None) if fa else None); xd = 163.5; pl = 56
                o.texte(xd, 24, NOMS[mo], "b", 17, BLANC if mo in rouges else GRIS, pl, "ms", .7, "moment"); o.boite(xd - 27.5, 31, xd + 27.5, 77, 10, c + (255,)); o.texte(xd, 69, "–" if n is None else str(n), "b", 46, NOIR, 52, "ms", .6, "note")
                if (x["perdu_s"] or 0) >= .05: o.texte(xd, 104, "+" + ("%.1f" % x["perdu_s"]).replace(".", ","), "b", 27, BLANC if on or mo in rouges else ORANGE, pl - (8 if ST.T.get("forme") == "penche" else 0), "ms", .7, "perdu"); o.texte(xd, 119, "seconde" if x["perdu_s"] < 2 else "secondes", "b", 12.5, GRIS, pl, "ms", .8)
                t = x["texte"] if mo in F["fautes"] else ("" if not m else (m.get("raison") or "Pas noté").capitalize() if mo == "corde" else "Pas noté") if not a else "Bien" if n is not None else "Pas mesuré"; t = t or "–"
                g = 25 if mo in rouges and on else 23
                while g > 12 and o.larg(t, "b", g) > w - 12: g -= .5
                o.texte(w / 2, 157, t, "b", g, BLANC if mo in F["fautes"] or not a else B.NOTES["vert"] if n is not None else GRIS, w - 8, "ms", .7, "reproche")
                J += [dict(z, case=mo) for z in o.J["textes"]]; im.append(o.rendre().convert("RGB"))
            out[mo] = im

        im = []; bas = bool(a) and note is not None and note < MAUVAIS; nom = (m or {}).get("virage") or ""; fa = cou.get(pire) if pire else None; resp = fa or ((q or {}).get("sujet") if (q or {}).get("moment") == pire else None); su = {"proprete": "PROPRETÉ", "trajectoire": "TRAJECTOIRE", "freinage": "FREINAGE", "vitesse": "VITESSE", "passage": "VITESSE", "rapports": "RAPPORT", "rapport": "RAPPORT", "gaz": "GAZ", "acceleration": "GAZ"}.get(resp, (resp or "").upper())
        for on in ((True, False) if rouges else (False,)):
            o = s._toile("bande", *(((255, 226, 60), None, BLANC) if on else ((60, 10, 20), (255, 92, 92)) if rouges else ())); c = NOIR if on else (255, 226, 60) if rouges else GRIS; x = 12
            if pire and rouges: g, t = ("RESPONSABLE : " if bas or (F[pire]["note"] or 0) < MAUVAIS else "À GAGNER : ") + su, "%s %s" % ((F[pire]["texte"] or "").strip().lower(), A_LA[pire])
            else: g, t = nom.upper(), "propre, continue" if a else (m or {}).get("raison") or ""
            l = o.texte(x, 25.5, g, "b", 23, c, LB * .52, "ls", .7, "responsable"); o.texte(LB - 12, 25, t, "b", 21, NOIR if on else BLANC if rouges else B.NOTES["vert"] if a else GRIS, LB - 36 - l, "rs", .6, "reproche"); J += [dict(z, case="bande") for z in o.J["textes"]]; im.append(o.rendre().convert("RGB"))
        out["bande"] = im
        return {"id": (m or {}).get("id"), "im": out, "rouges": rouges, "J": J, "F": F, "m": m}
    def soleils(s, prets, on):
        ch = False
        if not prets: return False
        for mo in E.PHASES + ("bande",) if isinstance(E.PHASES, tuple) else list(E.PHASES) + ["bande"]:
            L = prets["im"][mo]; k = 0 if len(L) == 1 or on else 1; cle = (prets["id"], id(prets), k)
            if s.cles.get(mo) != cle: s.cles[mo] = cle; s._coller(mo, L[k]); ch = True
        return ch
    def image(s): return Image.fromarray(s.a[..., [2, 1, 0, 3]], "RGBa").convert("RGBA")

class Reference:
    """Les pédales et la vitesse de l'IA à 100 %, tous les 5 mètres, recalées sur la ligne de départ. circuit : le dossier dans circuits/."""
    def __init__(s, circuit):
        D = os.path.join(RAC, "circuits", circuit); T = json.load(open(os.path.join(D, "TOUR_IA100.json"), encoding="utf-8")); q = T["telemetrie"]; C_ = json.load(open(os.path.join(D, "CALAGE_LIGNE.json"), encoding="utf-8")); s.L = T["longueur_m"]; s.d = C_["decalage_m"]; s.f, s.g, s.v = q["frein"], q["gaz"], q["vitesse_kmh"]; s.n = len(s.v); s.circuit = circuit
    def i(s, npos, m=0.0): return int(round(((npos * s.L - s.d + m) % s.L) / s.L * s.n)) % s.n
    def lire(s, npos): k = s.i(npos); return s.f[k], s.g[k], s.v[k]
    def mini(s, L, npos, a, b): i = s.i(npos, a); return min(L[(i + k) % s.n] for k in range(int((b - a) / 5) + 1))
class Manque:
    """suivre(...) -> None, « frein » ou « gaz ». Il manque du frein : l'IA freine fort ici et encore 15 m plus loin, lui bien moins, et il lui reste au moins 30 km/h à perdre avant la corde. Il manque du gaz : l'IA est à fond depuis 30 m et le reste, lui non. Seuils [C]."""
    def __init__(s): s.q = None; s.t0 = s.vu = 0.0
    def suivre(s, t, ref, npos, v, frein, gaz):
        if not ref or v < 60: s.q = None; return None
        F = ref.mini(ref.f, npos, 0, 15); G = ref.mini(ref.g, npos, -30, 15); q = "frein" if F >= .55 and frein < .6 * F and v > ref.mini(ref.v, npos, 0, 150) + 30 else "gaz" if G >= .95 and gaz < .8 and frein < .05 else None
        if q != s.q: s.q = q; s.t0 = t
        return q if q and t - s.t0 >= (.2 if q == "frein" else .4) else None
class Cerveau:
    """Décide quoi peindre. tour(t, jeu) -> (quelque chose a changé ?, bip ou None). jeu : dict npos, v, frein, gaz, brut (rapport du jeu). p : prochain_virage.json ; recevoir(m) : les messages de a_l_ecran.json."""
    def __init__(s, u, a_part=False):
        s.T = Tableau(u); s.ph = Phase(); s.bo = Boite(); s.p = None; s.prets = s.T.preparer(None); s.ne = -99.0; s.vu = 0; s.a_part = a_part; s.moment = "entree"; s.m = None; s.ref = None; s.mq = Manque(); s.fr = 0.0; s.bat = s.plein = s.cri = s.son = -99.0; s.sonne = None; s.saut = None; s.ju = Juge()
        s.radar = B.Bip(s._radar, lambda: s.fr); s.t = 0.0
    def habiller(s, u):
        """Le style a changé : tout redessiner."""
        s.T = Tableau(u); s.prets = s.T.preparer(s.m)
    def _radar(s, quoi):
        """Les mêmes bips que le radar qu'il entend (bulle_virage.py), calculés avec les mêmes chiffres."""
        if quoi == "bip": s.bat = s.t
        elif quoi == "continu": s.cri = s.t
        else: s.cri = -99.0
    def recevoir(s, m, t):
        """Le dernier virage passé. Le même virage noté un peu plus tard remplace « pas noté »."""
        if m.get("genre") != "apres" or not m.get("virage") or m["id"] <= s.vu: return
        s.vu = m["id"]
        if not (m.get("arbre") or m.get("raison")): return
        if not m.get("arbre") and s.m and s.m["virage"] == m["virage"] and t - s.ne < 25 and s.m.get("arbre"): return
        if s.m and m.get("arbre") and s.m.get("arbre") and s.m["virage"] == m["virage"] and t - s.ne < 25 and s.m["arbre"].get("arbre") == m["arbre"].get("arbre") and s.m["arbre"].get("temps") == m["arbre"].get("temps"): return
        s.m = m; s.ne = t
        def f():
            r = s.T.preparer(m)
            if s.m is m: s.prets = r
        threading.Thread(target=f, daemon=True).start() if s.a_part else f()
    def tour(s, t, j):
        T = s.T; on = allume(t); p = s.p if s.p and t - s.p["t"] < 3.0 else None; bip = None; s.t = t; s.fr = j["frein"]; q = s.mq.suivre(t, s.ref, j["npos"], j["v"], j["frein"], j["gaz"]); ia = s.ref.lire(j["npos"]) if s.ref and p else (None, None)
        ch = T.pedale("frein", j["frein"], ia[0], on if q == "frein" else None); ch |= T.pedale("gaz", j["gaz"], ia[1], on if q == "gaz" else None); g = s.bo.lire(j["brut"], t); crie = False; et = None
        if q and q != s.sonne and t - s.son > 3.0: bip = "manque_" + q; s.son = t
        s.sonne = q
        if p:
            mr = B.distance(p, t); B.R["bip"] and s.radar.suivre(p, mr, t); radar = s.radar.etat != "fini" and mr is not None and p.get("gros") and 0 < mr <= B.R["radar_m"] and s.fr <= .12 and t - s.bat < 1.2
            s.moment, b2, m = s.ph.suivre(t, j["npos"], j["v"], j["frein"], j["gaz"], g - 1 if g >= 2 else None, p); vire = m is not None and m < -35
            if b2: bip = b2; s.saut = (t, b2, p.get("rapport") if b2 == "corde" else p.get("rapport_sortie"))
            crie = 0 <= t - s.cri < .75 and s.radar.etat == "continu"; q_ = p.get("npos") or {}; ds = ecart(q_["sortie"], j["npos"]) * p["L"] if q_ and p.get("L") else None; et, dans = s.ju.suivre(t, g - 1 if g >= 2 else None, j["v"], j["frein"], j["gaz"], s.moment, m if q_ else None, ds, p)
            if crie: ch |= T.freine(int((t - s.cri) / .17) % 2 == 0)
            else:
                T.cles.get("haut") is not None and T.freine(None)
                if vire: m = (ecart(p["npos_apres"], j["npos"]) % 1.0) * p["L"] if p.get("npos_apres") is not None and p.get("L") else None
                coup = 0
                if radar and t - s.bat < .07:
                    if s.bat - s.plein >= .34 or s.plein == s.bat: s.plein = s.bat; coup = 2
                    else: coup = 1
                ch |= T.distance(mr if radar else m, p.get("gros", True), vire and not radar, on, coup, bool(radar)); n = p.get("numero"); nom = p.get("virage") or ""; ch |= T.trois([p.get(k) for k in ("rapport_entree", "rapport", "rapport_sortie")], (p.get("derniere") or {}).get("fautes") or [], s.moment, on, nom, et if dans else None)
        else: T.cles.get("haut") is not None and T.freine(None); ch |= T.distance(None, True, False, on); ch |= T.trois([None] * 3, [], None, on)
        if not crie: x = s.saut if s.saut and t - s.saut[0] < .5 and s.saut[2] else None; ch |= T.rapport(g, x and x[1:], bool(x) and int((t - x[0]) / .17) % 2 == 0 if x else on, None if x else et)
        ch |= T.soleils(s.prets, on or t - s.ne > R["soleils_clignotent_s"]); return ch, bip

def _onde(nom):
    sr = 44100
    if nom in ("corde", "sortie"):
        t = np.arange(int(sr * .062)) / sr; f0, f1 = (2300.0, 420.0) if nom == "corde" else (520.0, 2600.0); k = t / t[-1]; ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** k) / sr; x = np.tanh(2.2 * np.sin(ph + 1.6 * np.sin(ph * .5))) * np.minimum(1, k * 25) * (1 - k) ** .6; return np.concatenate([x, np.zeros(int(sr * .028)), x * .9, np.zeros(int(sr * .01))]) * .8
    t = np.arange(int(sr * .34)) / sr; k = t / t[-1]; f = 330 * (.62 if nom == "manque_frein" else 1.0) * (2 ** (-.35 * k) if nom == "manque_frein" else 2 ** (.5 * k)); ph = 2 * np.pi * np.cumsum(f) / sr; x = (np.sin(ph) + .35 * np.sin(2.01 * ph)) * np.sin(np.pi * k) ** 1.5; y = np.zeros(int(sr * 1.1))
    for d, v in ((0, .5), (.09, .42), (.17, .36), (.29, .27), (.43, .18), (.6, .1)): i = int(d * sr); y[i:i + len(x)] += v * x
    q = np.ones(28) / 28; return np.convolve(y, q, "same") * .55
def fabriquer_sons():
    import wave; o = {}
    for nom in ("corde", "sortie", "manque_frein", "manque_gaz"):
        v = max(.05, min(1.0, float(R["volume_bips"]))); f = os.path.join(ICI, "sons", "tableau_%s_%02d.wav" % (nom, round(v * 20))); o[nom] = f
        if os.path.exists(f): continue
        with wave.open(f + ".part", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.clip(_onde(nom) * v, -1, 1) * 32000).astype("<i2").tobytes())
        os.replace(f + ".part", f)
    return o
def bips_permis():
    """Pendant une leçon de l'école ou le travail des lignes droites, d'autres bips sonnent déjà (lignes_direct.py) : les nôtres se taisent."""
    try: import specialite as SP; return not SP.lignes_droites()
    except Exception: return True

def fausse_partie(t0):
    """Rend f(t) -> (jeu, prochain_virage, message ou None) : un virage de 9 s qui se répète."""
    L = 4000.0; N = {"frein": .30, "tourne": .315, "corde": .33, "gaz": .332, "sortie": .35}; arb = None
    try: arb = json.load(open(os.path.join(ICI, "bulle_apercus", "arbre_essai.json"), encoding="utf-8"))["arbres"][0]
    except Exception: pass
    def f(t):
        x = (t - t0) % 9.0; k = int((t - t0) // 9); v = 280.0; m = -350.0
        if x < 4.5: m = -350 + 77.8 * x
        elif x < 6.3: v = 280 - 85 * (x - 4.5); m = 77.8 * (x - 4.5) - 11.8 * (x - 4.5) ** 2
        else: v = 127 + 45 * (x - 6.3); m = 101.8 + 35.3 * (x - 6.3) + 6.2 * (x - 6.3) ** 2
        g = 7 if v > 250 else 6 if v > 215 else 5 if v > 185 else 4 if v > 160 else 3 if v > 140 else 2; j = {"npos": (N["frein"] + m / L) % 1, "v": v, "frein": max(0.0, min(1, (6.3 - x) * .8)) if 4.5 <= x < 6.3 else 0.0, "gaz": 0.0 if 4.5 <= x < 6.5 else min(1.0, .25 + (x - 6.5) * .5) if 6.5 <= x else 1.0, "brut": g + 1}
        p = {"t": t, "virage": "Virage 10", "numero": 10, "gros": True, "frein_m": -m, "vitesse_kmh": v, "rapport_entree": 4, "rapport": 2, "rapport_sortie": 4, "npos": N, "L": L, "npos_apres": .55, "derniere": {"note": 60, "fautes": ["corde"]}}
        return j, p, {"id": k + 1, "t": t, "genre": "apres", "virage": "Virage 7", "numero": 7, "arbre": arb} if arb and x > 2 else None
    return f

def main(mode="vrai", arg=None):
    import ctypes as C, subprocess
    from ctypes import wintypes as WT
    U, K, G = C.WinDLL("user32", use_last_error=True), C.WinDLL("kernel32", use_last_error=True), C.WinDLL("gdi32"); P = C.c_void_p; LR = C.c_ssize_t; PROC = C.WINFUNCTYPE(LR, P, C.c_uint, C.c_size_t, LR); faux = mode != "vrai"
    class WC_(C.Structure): _fields_ = [("cb", C.c_uint), ("style", C.c_uint), ("proc", PROC), ("a", C.c_int), ("b", C.c_int), ("inst", P), ("ico", P), ("cur", P), ("br", P), ("menu", WT.LPCWSTR), ("nom", WT.LPCWSTR), ("ico2", P)]
    class BH(C.Structure): _fields_ = [("sz", WT.DWORD), ("w", C.c_long), ("h", C.c_long), ("pl", WT.WORD), ("bits", WT.WORD), ("comp", WT.DWORD), ("si", WT.DWORD), ("x", C.c_long), ("y", C.c_long), ("u", WT.DWORD), ("i", WT.DWORD)]
    class BF(C.Structure): _fields_ = [("op", C.c_ubyte), ("fl", C.c_ubyte), ("a", C.c_ubyte), ("af", C.c_ubyte)]
    for f, r, a in ((K.CreateMutexW, P, [P, WT.BOOL, WT.LPCWSTR]), (K.GetModuleHandleW, P, [WT.LPCWSTR]), (K.OpenProcess, P, [WT.DWORD, WT.BOOL, WT.DWORD]), (K.CloseHandle, WT.BOOL, [P]), (K.QueryFullProcessImageNameW, WT.BOOL, [P, WT.DWORD, WT.LPWSTR, C.POINTER(WT.DWORD)]), (U.RegisterClassExW, WT.ATOM, [P]), (U.CreateWindowExW, P, [WT.DWORD, WT.LPCWSTR, WT.LPCWSTR, WT.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, P, P, P, P]),
                    (U.DefWindowProcW, LR, [P, C.c_uint, C.c_size_t, LR]), (U.GetDC, P, [P]), (G.CreateCompatibleDC, P, [P]), (G.CreateDIBSection, P, [P, P, C.c_uint, P, P, WT.DWORD]), (G.SelectObject, P, [P, P]), (U.UpdateLayeredWindow, WT.BOOL, [P, P, P, P, P, P, WT.DWORD, P, WT.DWORD]), (U.ShowWindow, WT.BOOL, [P, C.c_int]), (U.SetWindowPos, WT.BOOL, [P, P, C.c_int, C.c_int, C.c_int, C.c_int, C.c_uint]),
                    (U.PeekMessageW, WT.BOOL, [P, P, C.c_uint, C.c_uint, C.c_uint]), (U.DispatchMessageW, LR, [P]), (U.GetWindowRect, WT.BOOL, [P, P]), (U.GetWindowLongPtrW, LR, [P, C.c_int]), (U.GetForegroundWindow, P, []), (U.GetWindowThreadProcessId, WT.DWORD, [P, C.POINTER(WT.DWORD)]), (U.CreateDesktopW, P, [WT.LPCWSTR, P, P, WT.DWORD, WT.DWORD, P]), (U.SetThreadDesktop, WT.BOOL, [P])): f.restype, f.argtypes = r, a
    devant0 = U.GetForegroundWindow()
    if mode == "essai":
        h = U.CreateDesktopW("ACE_tableau_%d" % os.getpid(), None, None, 0, 0x10000000, None)
        if not h or not U.SetThreadDesktop(h): raise SystemExit("bureau invisible impossible : essai abandonné, rien affiché")
    elif not faux:
        verrou = K.CreateMutexW(None, False, "Atelier_ACE_tableau_de_bord")
        if not verrou or C.get_last_error() == 183: return
    try: C.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    regler(); S = {"jeu": time.time(), "fin": False, "voir": faux, "cv": 0.0, "mr": 0, "m1": 0, "m2": 0, "vis": False, "bips": True, "tj": 0.0, "place": None}
    def guetter():
        while not S["fin"]:
            try:
                if __import__("jeu_vivant").ouvert(): S["jeu"] = time.time()
            except Exception: pass
            if time.time() - S["jeu"] > 180: S["fin"] = True; return
            S["bips"] = bips_permis(); time.sleep(10)
    if not faux: threading.Thread(target=guetter, daemon=True).start()
    sw, sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); u = sh / 1080.0 * R["echelle"]; inst = K.GetModuleHandleW(None); proc = PROC(lambda h, m, w, l: 3 if m == 0x21 else U.DefWindowProcW(h, m, w, l)); cl = WC_(C.sizeof(WC_), 0, proc, 0, 0, inst, None, None, None, None, "ACE_tableau", None); U.RegisterClassExW(C.byref(cl)); ecran = U.GetDC(None); mem = G.CreateCompatibleDC(ecran)
    hw = U.CreateWindowExW(0x80000 | 0x20 | 0x08000000 | 0x80 | 0x8, "ACE_tableau", "", 0x80000000, 0, 0, 1, 1, None, None, inst, None)
    ST.relire(); ST.avec("centre"); X = Cerveau(u * ST.taille("centre"), a_part=not faux); T = X.T; toile = {"bmp": None}
    def toiler():
        """La mémoire de la fenêtre, à la taille du tableau ; l'ancienne est rendue à Windows."""
        T = X.T; bh = BH(C.sizeof(BH), T.w, -T.h, 1, 32, 0, 0, 0, 0, 0, 0); bits = P(); bmp = G.CreateDIBSection(mem, C.byref(bh), 0, C.byref(bits), None, 0); G.SelectObject(mem, bmp); toile["bmp"] and G.DeleteObject(P(toile["bmp"])); toile["bmp"] = bmp; vue = np.ctypeslib.as_array(C.cast(bits, C.POINTER(C.c_ubyte)), shape=(T.h, T.w, 4)); vue[:] = T.a; T.a = vue
    toiler()
    sons = {}
    try: sons = fabriquer_sons()
    except Exception as e: journal("bips : %r" % e)
    def jouer(b):
        try: import winsound as w; w.PlaySound(sons[b], w.SND_FILENAME | w.SND_ASYNC | w.SND_NODEFAULT)
        except Exception: pass
    def poser():
        x, y = int(sw * (.5 + R["decale_x"]) - T.w / 2), int(R["haut"] * sh); y = min(y, sh - T.h); G.GdiFlush(); U.UpdateLayeredWindow(hw, ecran, C.byref(WT.POINT(x, y)), C.byref(WT.SIZE(T.w, T.h)), mem, C.byref(WT.POINT(0, 0)), 0, C.byref(BF(0, 0, 255, 1)), 2)
        if not S["vis"]: ST.dessus(U, hw, True); S["vis"] = True
    def cacher():
        if S["vis"]: U.ShowWindow(hw, 0); S["vis"] = False
    pr = {"h": None, "r": False}
    def premier():
        """Le jeu est-il devant ? Réponse gardée par fenêtre."""
        h = U.GetForegroundWindow()
        if h != pr["h"]:
            pr.update(h=h, r=False); pid = WT.DWORD(); h and U.GetWindowThreadProcessId(h, C.byref(pid)); q = K.OpenProcess(0x1000, False, pid.value) if pid.value else None
            if q: b = C.create_unicode_buffer(1024); n = WT.DWORD(1024); pr["r"] = bool(K.QueryFullProcessImageNameW(q, 0, b, C.byref(n))) and b.value.lower().endswith("\\" + JEU.lower()); K.CloseHandle(q)
        return pr["r"]
    def lire(ch, cle):
        try:
            mt = os.stat(ch).st_mtime_ns
            if mt == S[cle]: return None
            with open(ch, encoding="utf-8") as fi: j = json.load(fi)
            S[cle] = mt; return j
        except (OSError, ValueError): return None
    faire = fausse_partie(time.time()) if faux else None
    if not faux:
        from lecteur_telemetrie import lire_bloc; from structures_acevo import Physique, Graphiques
        try: X.vu = json.load(open(B.FICHIER, encoding="utf-8"))["id"]
        except Exception: pass
    msg = (C.c_byte * 64)(); fin1 = False; t0 = time.time(); c0 = time.process_time(); D = []; N = 0; bv = []; der = None; ec = []; lus = 0.0
    while not S["fin"]:
        t = time.time(); q0 = time.perf_counter(); vivant = False
        if mode != "vrai" and t - t0 > (12 if mode == "essai" else float(arg or 20)): break
        try:
            if t - S["cv"] > .25:
                S["cv"] = t; mr = os.path.getmtime(REGLAGES) if os.path.exists(REGLAGES) else 0
                if mr != S["mr"]: S["mr"] = mr; regler(); sons = fabriquer_sons()
                if ST.relire(): ST.avec("centre"); X.habiller(u * ST.taille("centre")); T = X.T; toiler(); S["vis"] = False
                if not faux and t - S.get("ref", 0) > 5: S["ref"] = t; X.ref = reference(X.ref)
                S["voir"] = faux or bool(R["actif"] and os.path.exists(B.MODE_ACTIF) and premier() and not B.chargement()); S["vis"] and int(t) != S["tj"] and ST.dessus(U, hw); S["tj"] = int(t)
            if S["voir"]:
                if faux: j, X.p, m = faire(t); m and X.recevoir(m, t)
                else:
                    if t - lus > .045:
                        lus = t; X.p = lire(B.PROCHAIN, "m2") or X.p; n = lire(B.FICHIER, "m1"); [X.recevoir(m, t) for m in ((n.get("suite") or [n]) if n else []) if t - m["t"] < 20]
                    p, g = lire_bloc("Local\\acevo_pmf_physics", Physique), lire_bloc("Local\\acevo_pmf_graphics", Graphiques); j = {"npos": g.npos, "v": p.speed_kmh, "frein": p.brake, "gaz": p.gas, "brut": p.gear} if p and g else None
                if j:
                    vivant = True; ch, b = X.tour(t, j)
                    if ch or not S["vis"]: poser(); N += 1
                    if b: bv.append((round(t - t0, 2), b)); R["bips"] and S["bips"] and mode != "essai" and jouer(b)
                    D.append(time.perf_counter() - q0); D[:] = D[-4000:]
                else: cacher()
            else: cacher()
        except Exception as e:
            if mode == "essai": raise
            if t - S.get("err", 0) > 5: S["err"] = t; journal(repr(e))
        while U.PeekMessageW(msg, None, 0, 0, 1): U.DispatchMessageW(msg)
        if vivant != fin1: C.windll.winmm.timeBeginPeriod(1) if vivant else C.windll.winmm.timeEndPeriod(1); fin1 = vivant
        n_ = time.perf_counter(); vivant and der and ec.append(n_ - der); ec[:] = ec[-4000:]; der = n_ if vivant else None; time.sleep(max(.001, 1.0 / R["images_s"] - .0004 - (time.perf_counter() - q0)) if vivant else .2)
    if faux:
        r = (C.c_long * 4)(); U.GetWindowRect(hw, C.byref(r)); st = U.GetWindowLongPtrW(hw, -20); ms = lambda l: {"mediane": round(1000 * sorted(l)[len(l) // 2], 2), "p95": round(1000 * sorted(l)[int(len(l) * .95)], 2), "maxi": round(1000 * max(l), 1), "n": len(l)} if l else None
        print(json.dumps({"ecran": [sw, sh], "fenetre": list(r), "afficheur_du_jeu_recouvert": r[0] <= sw * .35495 and r[1] <= sh * .675 and r[2] >= sw * .6451 and r[3] >= sh * .9695, "styles_ok": all(st & b for b in (0x80000, 0x20, 0x08000000, 0x80, 0x8)), "premier_plan_inchange": U.GetForegroundWindow() == devant0 if mode == "montrer" else "pas mesurable sur un bureau invisible", "calcul_par_image_ms": ms(D), "entre_deux_images_ms": ms(ec), "images_posees": N, "processeur_pct_d_un_coeur": round(100 * (time.process_time() - c0) / max(.1, time.time() - t0), 1), "bips": bv, "sons": {k: os.path.exists(v) for k, v in sons.items()}}, ensure_ascii=False, indent=1))
        if mode == "essai" and arg: T.image().save(arg)
def reference(av):
    """La référence du circuit en cours, sans jamais gêner : sous la pluie, l'IA à 100 % sur le sec n'est pas un modèle ; pendant l'aventure ou un travail à plusieurs bips, on se tait aussi."""
    try:
        e = json.load(open(os.path.join(ICI, "panneau_etat.json"), encoding="utf-8")); c = e.get("dossier"); m = json.load(open(B.MODE_ACTIF, encoding="utf-8"))
        if not c or e.get("pluie") or "pluie" in str(m).lower() or not R["manque"]: return None
        return av if av and av.circuit == c else Reference(c)
    except Exception as x: S_ERR.get(repr(x)) or (S_ERR.update({repr(x): 1}), journal("référence : %r" % x)); return None
S_ERR = {}
def journal(x):
    try: open(os.path.join(ICI, "tableau.log"), "a", encoding="utf-8").write(time.strftime("%d/%m %H:%M:%S ") + x + "\n")
    except Exception: pass
if __name__ == "__main__":
    A_ = sys.argv[1:]; main("essai", A_[1] if len(A_) > 1 else None) if A_[:1] == ["--essai"] else main("montrer", A_[1] if len(A_) > 1 else 20) if A_[:1] == ["--montrer"] else main()
