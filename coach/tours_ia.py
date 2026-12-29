# -*- coding: utf-8 -*-
"TOUS LES TOURS PROPRES DE L'IA d'un circuit , lus dans son replay de mesure et recalés sur la fiche :"
import json, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); REJEUX = os.path.join(RAC, "replays_copies"); sys.path.insert(0, ICI) if ICI not in sys.path else None
CLES = ("vitesse_kmh", "gaz", "frein", "volant_deg", "regime", "rapport_affiche", "x", "z"); ECART_PROPRE = 1.03
def _place(K, V, n, pts):
    'Le décalage qui colle le mieux.'
    Q = [(round(p * n), x) for p, x in pts]; bon, k_ = float("inf"), None
    for k in sorted(K, key=abs):
        s = 0
        for i, x in Q:
            s += abs(V[(i + k) % n] - x)
            if s > bon: break
        else:
            if s < bon or k < k_: bon, k_ = s, k
    return k_
def _caler(T, I, autour=None):
    """Tourne la télémétrie pour que l'indice 0 soit la ligne de départ : calage sur la vitesse de la fiche."""
    V = T["vitesse_kmh"]; n = len(V); pts = [p for v in I["virages"] for p in v["profil_ia"]]; K = range(-n // 2, n // 2) if autour is None else range(autour - 15, autour + 16)
    if n > 2000 and autour is None:
        q = pts[::10]; k = _place(K, V, n, q); K = range(k - 15, k + 16)
    k = _place(K, V, n, pts); return {c: [T[c][(i + k) % n] for i in range(n)] for c in CLES if c in T}, k
def modele(dossier):
    """La télémétrie du tour modèle ; dans les virages où ce tour est plus lent que tous les autres (TYPIQUE_IA.json, écrit par habitudes_ia.py), le morceau vient d'un tour ordinaire de l'IA. Le fichier du scan n'est jamais touché."""
    T = json.load(open(os.path.join(dossier, "TOUR_IA100.json"), encoding="utf-8"))["telemetrie"]; f = os.path.join(dossier, "TYPIQUE_IA.json")
    if os.path.exists(f):
        for q in json.load(open(f, encoding="utf-8")).values():
            for c, V in q["valeurs"].items():
                for j, v in enumerate(V): T[c][(q["debut"] + j) % len(T[c])] = v
    return T
def tours(circuit, tous=True):
    D = os.path.join(RAC, "circuits", circuit); I = json.load(open(os.path.join(D, "IDEAL_VIRAGES.json"), encoding="utf-8")); J = json.load(open(os.path.join(D, "TOUR_IA100.json"), encoding="utf-8")); L = I["longueur_m"]; T0, k0 = _caler(J["telemetrie"], I); out = [{"t": J["meilleur_s"], "T": T0, "modele": True}]
    f = os.path.join(REJEUX, J["source"])
    if tous and os.path.exists(f):
        import numpy as np, tour_ia as TI
        for v in (x for x in TI.voitures(open(f, "rb").read()) if not x["joueur"] and (not J.get("voiture") or x["id"] == J["voiture"])):
            TT, s, P, d = TI.tours(v, L)
            for a, z, t in TT:
                if t > J["meilleur_s"] * ECART_PROPRE or abs(t - J["meilleur_s"]) < .002: continue
                x = (d[a:z + 1] - d[a]) / (d[z] - d[a]) * L; g = np.arange(0, L, 5.0); I_ = lambda y: np.interp(g, x, y[a:z + 1]).tolist()
                T = {"vitesse_kmh": I_(s), "gaz": I_(v["gaz"]), "frein": I_(v["frein"]), "volant_deg": I_(v["volant_deg"]), "regime": I_(v["regime"]), "rapport_affiche": (v["rapport"][a:z + 1][np.minimum(np.searchsorted(x, g), z - a)].astype(int) - 1).tolist(), "x": I_(P[:, 0]), "z": I_(P[:, 2])}
                out.append({"t": round(t, 3), "T": _caler(T, I, k0)[0], "modele": False})
    for g in J.get("autres", []) if tous else []:
        try: q = json.load(open(os.path.join(D, *g.split("/")), encoding="utf-8"))
        except (OSError, ValueError): continue
        if q["meilleur_s"] <= J["meilleur_s"] * ECART_PROPRE and len(q["telemetrie"]["x"]) == len(T0["x"]): out.append({"t": q["meilleur_s"], "T": _caler(q["telemetrie"], I)[0], "modele": False})
    return I, L, sorted(out, key=lambda q: q["t"])
_t = {}
def temps(dossier, a, b):
    "Secondes que met l'IA à 100 % de la position a à la position b (0 à 1) :"
    if dossier not in _t:
        try:
            I = json.load(open(os.path.join(dossier, "IDEAL_VIRAGES.json"), encoding="utf-8")); T, _ = _caler(modele(dossier), I); V = T["vitesse_kmh"]; pas = I["longueur_m"] / len(V); C = [0.0]
            for v in V: C.append(C[-1] + pas / max(8.0, v / 3.6))
            _t[dossier] = C
        except Exception: _t[dossier] = None
    C = _t[dossier]
    if not C: return None
    f = lambda p: (lambda x: C[int(x)] + (C[min(len(C) - 1, int(x) + 1)] - C[int(x)]) * (x - int(x)))((p % 1.0) * (len(C) - 1)); d = f(b) - f(a); return d if d >= 0 else d + C[-1]
def passage(T, L, n_tours=2, df=0, dv=0, dg=0, dt=.02, t0=0.0, cote=0.0):
    """Les mesures d'un pilote qui roule comme l'IA, avec une faute voulue : df = freinage en avance (m), dv = volant en retard, dg = gaz en retard. Rend (t, npos, v, gaz, frein, volant, rapport du jeu, régime, x, z)."""
    n = len(T["vitesse_kmh"]); mv = max(map(abs, T["volant_deg"]))
    def val(cle, m):
        x = (m / L * n) % n; i = int(x); a, b = T[cle][i], T[cle][(i + 1) % n]; return a if cle == "rapport_affiche" else a + (b - a) * (x - i)
    def place(m):
        """Sa place, décalée de « cote » mètres de côté (> 0 : à gauche de la ligne de l'IA)."""
        if "x" not in T: return None, None
        x, z = val("x", m), val("z", m); c = cote(m) if callable(cote) else cote
        if not c: return x, z
        a, b, d, e = val("x", m - 5), val("z", m - 5), val("x", m + 5), val("z", m + 5); h = ((d - a) ** 2 + (e - b) ** 2) ** .5 or 1; return x - (e - b) / h * c, z + (d - a) / h * c
    t = t0; m = 0.0
    while m < n_tours * L:
        v = val("vitesse_kmh", m); g = val("gaz", m); g = val("gaz", m - dg) if dg and g > .2 and val("frein", m) < .05 else g
        if df > 0 and val("frein", m + df) > .1: g = min(g, val("gaz", m + df))
        yield t, (m / L) % 1.0, v, g, val("frein", m + df), val("volant_deg", m - dv) / mv, val("rapport_affiche", m) + 1, val("regime", m), *place(m)
        t += dt; m += max(v, 30) / 3.6 * dt
