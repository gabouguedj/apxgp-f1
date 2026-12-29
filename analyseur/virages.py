# -*- coding: utf-8 -*-
'LES VIRAGES :'
import json, os, sys
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); sys.path[:0] = [ICI, os.path.join(A, "coach")]; import motec
HZ = motec.HZ
sys.path.append(os.path.join(A, "coach")); import meteo
MOUILLE = [False]
PLUIE = " sous la pluie"
def dos(c): return meteo.dossier(c.replace(PLUIE, ""), MOUILLE[0] or c.endswith(PLUIE))
def fiche(c): return json.load(open(os.path.join(dos(c), "IDEAL_VIRAGES.json"), encoding="utf-8"))
def ia(c):
    """(npos, temps cumulé, vitesse km/h, gaz, frein) du tour modèle de l'IA, calé comme le coach."""
    import tours_ia as TI; I = fiche(c); T = TI._caler(TI.modele(dos(c)), I)[0]; v = np.array(T["vitesse_kmh"], float); n = len(v); L = I["longueur_m"]; dt = (L / n) / (np.maximum(v, 5) / 3.6); dt *= I["tour_ia_ms"] / 1000 / dt.sum(); return np.arange(n + 1) / n, np.concatenate([[0], np.cumsum(dt)]), v, T
def famille(f, vc):
    d = f["entree"].get("fort", f["entree"].get("deceleration_max_g", 2) >= 1.5); return "gros freinage" if d and vc < 120 else "virage lent" if vc < 120 else "virage rapide" if vc > 190 else "virage moyen"
def morceaux(I):
    L = I["longueur_m"]; F = I["virages"]; d = [(f["entree"]["npos_freinage"] - 60 / L) % 1.0 for f in F]; return [(f, d[i], d[(i + 1) % len(F)]) for i, f in enumerate(F)]
def duree(npos, t, a, b, total):
    f = lambda x: float(np.interp(x, npos, t)); return f(b) - f(a) if b > a else total - f(a) + f(b)
def recaler(s, I):
    'Voir CLAUDE.md.'
    L = I["longueur_m"]
    if L < 10000 or getattr(s, "recale", False): return
    s.recale = True; q, _, v, _ = ia(s.circuit); n = int(L // 5); G = np.arange(n) / n; m = np.interp(G, q[:-1], v); W = 150; C = np.arange(0, n, 100)
    for t in s.tours:
        a, b = t["debut"], t["fin"]; x = np.interp(G, s.npos[a:b], s.v[a:b]) * 3.6; D = []; K = np.arange(-60, 61); av = 0
        for c in C:
            i = np.arange(c - W, c + W) % n; y = m[i] - m[i].mean(); e = []
            for k in K: z = x[(i + k) % n]; z = z - z.mean(); e.append(float((z * y).sum() / (np.sqrt((z * z).sum() * (y * y).sum()) or 1)) - .0004 * abs(k - av))
            j = int(np.argmax(e)); av = int(K[j]) if e[j] > .8 else av; D.append(av)
        D = np.convolve(np.r_[D[-1:], D, D[:1]], [.25, .5, .25], "valid"); s.npos[a:b] = np.clip(np.maximum.accumulate(s.npos[a:b] - np.interp(s.npos[a:b], C / n, D, period=1.0) / n), 0, 1)
def decalage(s, I):
    """La ligne du fichier et celle de nos fiches ne tombent pas pile au même endroit : le décalage qui aligne les vitesses sur celles de l'IA."""
    recaler(s, I); q, _, v, _ = ia(s.circuit); G = np.arange(0, 1, 5 / I["longueur_m"]); m = np.interp(G, q[:-1], v); m = (m - m.mean()) / m.std(); T = []
    for t in s.tours:
        x = np.interp(G, s.npos[t["debut"]:t["fin"]], s.v[t["debut"]:t["fin"]]); x = (x - x.mean()) / x.std(); T.append(max(range(-30, 31), key=lambda k: float((np.roll(x, k) * m).mean())))
    return float(np.median(T)) * 5 / I["longueur_m"]
def gaz_ia(f, L, T):
    """À combien de mètres de la corde l'IA est de nouveau à fond."""
    G = T["gaz"]; n = len(G); c = int(f["corde"]["npos"] * n); return next((round((j - 0) * L / n) for j in range(-6, int(200 / L * n)) if G[(c + j) % n] > .9), None)
def virages(s):
    I = fiche(s.circuit); L = I["longueur_m"]; q, ti, vi, Ti = ia(s.circuit); dec = decalage(s, I); out = []; best = {}
    for t in s.tours:
        a, b = t["debut"], t["fin"]; n = s.npos[a:b]; tt = (np.arange(a, b) - a) / HZ; w = np.append(n, 1.0); tw = np.append(tt, t["temps_s"])
        for f, x0, x1 in morceaux(I):
            z = lambda x: (x - dec) % 1.0; perdu = duree(w, tw, z(x0), z(x1), t["temps_s"]) - duree(q, ti, x0, x1, ti[-1]); lim = lambda d: (lambda h: x0 if h <= 0 else x1 if h >= (x1 - x0) % 1.0 else (x0 + h) % 1.0)((f["corde"]["npos"] + d / L - x0 + .2) % 1.0 - .2); X_ = [x0, lim(-30), lim(30), x1]; zones = [0.0 if p == q_ else duree(w, tw, z(p), z(q_), t["temps_s"]) - duree(q, ti, p, q_, ti[-1]) for p, q_ in zip(X_, X_[1:])]
            c = z(f["corde"]["npos"]); e = z(f["entree"]["npos_freinage"]); vc = f["corde"]["vitesse_kmh"]
            u = ((n - e + .5) % 1.0 - .5) * L; av = (u > -130) & (u < ((c - e) % 1.0) * L + 15); k = np.where(av)[0]; r = ((n - c + .5) % 1.0 - .5) * L; ap = np.where((r > -20) & (r < 160))[0]; pr = np.where(np.abs(r) < 25)[0]
            if len(k) < 5 or len(ap) < 5 or len(pr) < 3: continue
            k, ap, pr = k + a, ap + a, pr + a; fr = s["BRAKE"][k] / 100; j = np.where(fr > .1)[0]; gz = s["THROTTLE"] / 100; fin = ap[np.where(gz[ap] > .9)[0]]; roule = np.concatenate([k[j[0]:] if len(j) else k, ap]); roule = np.unique(roule); av_ = np.minimum(s["WHEEL_SR_LF"], s["WHEEL_SR_RF"]); ar_ = np.maximum(s["WHEEL_SR_LR"], s["WHEEL_SR_RR"])
            fi = f["entree"].get("distance_freinage_avant_corde_m") or ((f["corde"]["npos"] - f["entree"]["npos_freinage"]) % 1.0) * L; v0 = s.v[pr] * 3.6
            out.append({"tour": t["tour"], "virage": f["nom"], "famille": famille(f, vc), "perdu_s": round(perdu, 3), "perdu_entree_s": round(zones[0], 3), "perdu_corde_s": round(zones[1], 3), "perdu_sortie_s": round(zones[2], 3), "gaz_ia_m": gaz_ia(f, L, Ti), "frein_m": round(float(-r[k[j[0]] - a])) if len(j) else None, "frein_ia_m": round(fi), "pedale_max": round(float(fr.max()), 2), "blocage_s": round(float(((av_[k] < -.15) & (fr > .2)).sum()) / HZ, 2), "v_corde": round(float(v0.min()), 1), "v_corde_ia": round(vc, 1),
                        "roue_libre_s": round(float(((s["BRAKE"][roule] < 5) & (gz[roule] < .05)).sum()) / HZ, 2), "gaz_m": round(float(r[fin[0] - a])) if len(fin) else None, "patinage_s": round(float(((ar_[ap] > .12) & (gz[ap] > .3)).sum()) / HZ, 2), "v_sortie": round(float(s.v[ap[-1]]) * 3.6, 1), "volant_max": round(float(np.abs(s["STEERANGLE"][pr]).max()))})
    return out, dec * L
if __name__ == "__main__":
    import glob
    for f in sorted(glob.glob(os.path.join(ICI, "brut", "*.ld")), key=os.path.getmtime)[-2:]:
        s = motec.Seance(f); V, d = virages(s); print("\n", s.circuit, "décalage %.0f m" % d, "tours", [t["temps_s"] for t in s.tours], "IA %.1f" % ia(s.circuit)[1][-1])
        for n in dict.fromkeys(v["virage"] for v in V):
            X = [v for v in V if v["virage"] == n]; me = lambda k: np.median([x[k] for x in X if x[k] is not None] or [np.nan]); print("  %-19s %-13s perdu %.2f (%.2f à %.2f) | frein %3.0f m (IA %3.0f) | corde %3.0f (IA %3.0f) | roue libre %.2f s | gaz +%.0f m | blocage %.2f patinage %.2f" % (n, X[0]["famille"], me("perdu_s"), min(x["perdu_s"] for x in X), max(x["perdu_s"] for x in X), me("frein_m"), me("frein_ia_m"), me("v_corde"), me("v_corde_ia"), me("roue_libre_s"), me("gaz_m"), me("blocage_s"), me("patinage_s")))
        for t in s.tours: print("   tour %.2f : somme des pertes %.2f, écart réel %.2f" % (t["temps_s"], sum(v["perdu_s"] for v in V if v["tour"] == t["tour"]), t["temps_s"] - ia(s.circuit)[1][-1]))
