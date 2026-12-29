# -*- coding: utf-8 -*-
'OÙ EST LE BAS DU RÉTROVISEUR ? .'
import json, os, sys, time
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); FICHIER = os.path.join(ICI, "place_retro.json"); LARG, HAUT = 0.62, 0.36
def chercher(ims):
    """ims : images en gris (uint8), même taille, prises en roulant. Colonnes : LARG de l'écran, centrées."""
    if len(ims) < 8: return None
    H, L = ims[0].shape; m = L // 2; dx = int(L * .13)
    Z = [i[:, m - dx:m + dx:4].astype("int16") for i in ims]; S = np.zeros(H)
    B = np.zeros((6, H))
    for z in Z:
        g = np.zeros(z.shape, bool); g[3:-3] = np.abs(z[6:] - z[:-6]) > 14
        for b in range(6): B[b] += g[:, b * g.shape[1] // 6:(b + 1) * g.shape[1] // 6].mean(1)
    B /= len(Z); S = B.mean(0); fond = np.median(S[int(H * .1):]); d = int(H * .12); ok = (S > .55) & (S > 1.8 * fond + .1) & (B.min(0) > .35); ok[:d] = False
    y = np.flatnonzero(ok)
    if not len(y): return None
    gr = np.split(y, np.flatnonzero(np.diff(y) > max(12, H // 60)) + 1); best = max(gr, key=lambda q: S[q].max()); bas = int(best[-1]) - 2; sc = float(S[best].max())
    if sc < .55: return None

    h0, h1 = int(bas * .35), int(bas * .9); V = np.zeros(L)
    for i in ims:
        z = i[h0:h1:4].astype("int16"); g = np.zeros(z.shape, bool); g[:, 3:-3] = np.abs(z[:, 6:] - z[:, :-6]) > 14; V += g.mean(0)
    V /= len(ims); k = np.arange(dx, m - 4); W = lambda x: np.max([V[x + j] for j in (-3, -2, -1, 0, 1, 2, 3)], 0); p = np.minimum(W(m - k), W(np.minimum(m + k, L - 4))); j = int(p.argmax()); c = bool(p[j] > .5 and p[j] > 1.8 * np.median(p))
    return {"bas": bas, "gauche": int(m - k[j]) if c else None, "droite": int(m + k[j]) if c else None, "score": round(sc, 2)}
def reglage_jeu():
    'La date du fichier des rétroviseurs :'
    try: return int(os.path.getmtime(os.path.join(os.environ["USERPROFILE"], "Saved Games", "ACE", "CarMirrors.carmirrorsusersettings")))
    except Exception: return 0
def lire(sw, sh):
    try: d = json.load(open(FICHIER)); return d if d["ecran"] == [sw, sh] else None
    except Exception: return None
def mesurer(sw, sh, roule, note=print, essais=20):
    """Bloque (à lancer à part) : attend que ça roule, prend 12 images étalées sur 12 s, cherche, garde. Deux mesures d'accord à 6 pixels près avant de bouger quoi que ce soit."""
    from PIL import ImageGrab
    x0 = int(sw * (1 - LARG) / 2); av = None; n = 0
    while n < essais:
        ims = []
        while len(ims) < 12:
            if roule() is None: return None
            if roule(): ims.append(np.asarray(ImageGrab.grab(bbox=(x0, 0, sw - x0, int(sh * HAUT))).convert("L")))
            time.sleep(1.0)
        n += 1; r = chercher(ims)
        if not r: note("rétroviseur : bord pas net (%d)" % n); time.sleep(5); continue
        if av and abs(av["bas"] - r["bas"]) <= 6:
            d = {"ecran": [sw, sh], "bas": r["bas"], "gauche": r["gauche"] and r["gauche"] + x0, "droite": r["droite"] and r["droite"] + x0, "score": r["score"], "reglage": reglage_jeu(), "quand": time.strftime("%Y-%m-%d %H:%M")}
            json.dump(d, open(FICHIER + ".part", "w")); os.replace(FICHIER + ".part", FICHIER); note("rétroviseur mesuré : %s" % d); return d
        av = r
    return None
