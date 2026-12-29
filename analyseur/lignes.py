# -*- coding: utf-8 -*-
'LES LIGNES DROITES :'
import json, os, sys
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); sys.path.insert(0, ICI); import motec, moteur as MO, drs as DR
REACTION_S = .3
HZ = motec.HZ; DT = 1 / 120.0; COUPE_S = .05
def virages(c):
    I = json.load(open(os.path.join(A, "circuits", c, "IDEAL_VIRAGES.json"), encoding="utf-8")); return [(f["nom"], f["corde"]["npos"]) for f in I["virages"]]
def apres(c, npos):
    V = virages(c); return max(V, key=lambda x: (-((npos - x[1]) % 1.0)))[0]
def pente(C, c, npos):
    p = C["pente"].get(c)
    if not p: return 0.0
    n = len(p); q = (npos % 1.0) * n; i = int(q) % n; u = q - int(q); return p[i] * (1 - u) + p[(i + 1) % n] * u
def rejouer(C, R, c, v0, g0, npos0, dist, L, seuils, kw, zones=None, force=0.0):
    """Temps et vitesse au bout de « dist » mètres. seuils : {rapport: régime où l'on monte} ; kw(x) : la batterie mesurée à x mètres du départ ; zones, force : DRS ouvert dans ces zones (drs.py)."""
    x = t = 0.0; v = v0; g = g0; coupe = 0.0; dedans = 0.0
    while x < dist and t < max(40, dist / 40):
        r = R[g] * v
        if g + 1 in R and r >= seuils.get(g, 1e9): g += 1; coupe = COUPE_S; r = R[g] * v
        P = 0.0 if coupe > 0 else float(MO.puissance(C, r)) + C["batterie"] * kw(x); coupe -= DT
        if zones: dedans = dedans + DT if DR.dans(zones, npos0 + x / L) else 0.0
        v += (P / v - (C["air"] - (force if dedans > REACTION_S else 0.0)) * v * v - pente(C, c, npos0 + x / L)) * DT; x += v * DT; t += DT
    return t - (x - dist) / v, v
def lignes(s, C, R, ideal):
    g = np.round(s["GEAR"]).astype(int); plein = s["THROTTLE"] >= 97; out = []; pas = []; i = 0; D_ = DR.lire()
    while i < s.n:
        if not plein[i]: i += 1; continue
        j = i
        while j < s.n and (plein[j] or plein[min(s.n - 1, j + 1):min(s.n, j + 6)].any()): j += 1
        a, b = i, min(j, s.n - 1); i = j + 1
        if b - a < 3 * HZ or s.tour[a] < 0 or s.tour[b] not in (s.tour[a], s.tour[a] + 1): continue
        a += int(.25 * HZ); T = next(t for t in s.tours if t["tour"] == s.tour[a]); L = T["longueur_m"]; d = s.dist[a:b + 1] - s.dist[a]; tps = (b - a) / HZ; ch = [k for k in range(a, b) if g[k + 1] == g[k] + 1 and g[k] >= 1]; se = {}
        for k in ch:
            r = float(s["RPMS"][max(a, k - 6):k + 1].max()); se.setdefault(int(g[k]), r); pas.append({"tour": int(s.tour[k]), "npos": round(float(s.npos[k]), 4), "de": int(g[k]), "regime": round(r), "ideal": round(ideal.get(int(g[k]), 0)), "kmh": round(s.v[k] * 3.6)})
        kw_ = np.maximum(0, s["MGUK_POWER"][a:b + 1]) / 1000; kw = lambda x: float(np.interp(x, d, kw_)); vrai, _ = rejouer(C, R, s.circuit, s.v[a], g[a], s.npos[a], d[-1], L, se, kw) if g[a] in R else (None, None); mieux, vm = rejouer(C, R, s.circuit, s.v[a], g[a], s.npos[a], d[-1], L, ideal, kw) if g[a] in R else (None, None)
        Z = D_["zones"].get(s.circuit) if D_.get("force") and not (s["DRS"][a:b + 1] > 0).any() else None; av, _ = rejouer(C, R, s.circuit, s.v[a], g[a], s.npos[a], d[-1], L, se, kw, Z, D_["force"]) if Z and vrai else (None, None)
        q = s["ERS_CURRENT_CHARGE"][a:b + 1]; haut = s.v[a:b + 1] > 200 / 3.6
        out.append({"tour": int(s.tour[a]), "apres": apres(s.circuit, s.npos[a]), "npos": round(float(s.npos[a]), 4), "metres": round(float(d[-1])), "temps_s": round(tps, 3), "v_depart": round(s.v[a] * 3.6, 1), "v_max": round(float(s.v[a:b + 1].max()) * 3.6, 1), "zone_rouge_s": round(float((s["RPMS"][a:b + 1] > 14400).sum()) / HZ, 2), "batterie_depart": round(float(q[0]), 3), "batterie_fin": round(float(q[-1]), 3), "kw_moyen": round(float(kw_.mean()), 1), "sans_batterie_s": round(float(((kw_ < 10) & haut).sum()) / HZ, 2), "drs_s": round(float((s["DRS"][a:b + 1] > 0).sum()) / HZ, 2),
                    "rejoue_s": vrai and round(vrai, 3), "ideal_s": mieux and round(mieux, 3), "gain_s": round(vrai - mieux, 3) if vrai and abs(vrai / tps - 1) < .02 else None, "gain_drs_s": round(vrai - av, 3) if av and abs(vrai / tps - 1) < .02 else None})
    return out, pas
if __name__ == "__main__":
    import glob
    F = sorted(glob.glob(os.path.join(ICI, "brut", "*.ld")), key=os.path.getmtime); S = [s for s in map(motec.Seance, F) if s.tours and s.circuit]; C = MO.ajuster(S); R = MO.rapports(S); M = MO.montees(C, R)
    for s in S[-3:]:
        O, P = lignes(s, C, R, M); print("\n", os.path.basename(s.fichier)[-40:], s.circuit); e = [o["rejoue_s"] / o["temps_s"] - 1 for o in O if o["rejoue_s"]]; print("contrôle : %d lignes, écart médian %.2f %%, pire %.2f %%" % (len(e), 100 * np.median(e), 100 * max(e, key=abs)))
        for n in dict.fromkeys(o["apres"] for o in O):
            X = [o for o in O if o["apres"] == n]; G = [o["gain_s"] for o in X if o["gain_s"] is not None]; print("  après %-18s %d fois, %4d m, %.2f s, max %d km/h, gain %s s, zone rouge %.2f s, batterie %.0f kW, sans %.1f s" % (n, len(X), np.median([o["metres"] for o in X]), np.median([o["temps_s"] for o in X]), max(o["v_max"] for o in X), G and round(float(np.median(G)), 3), np.median([o["zone_rouge_s"] for o in X]), np.median([o["kw_moyen"] for o in X]), np.median([o["sans_batterie_s"] for o in X])))
        for g in sorted({p["de"] for p in P}): r = [p["regime"] for p in P if p["de"] == g]; print("  %d->%d : %d fois, à %d tr/min (idéal %d)" % (g, g + 1, len(r), np.median(r), M.get(g, 0)))
        print("  gain par tour, médiane : %.2f s" % np.median([sum(o["gain_s"] or 0 for o in O if o["tour"] == t["tour"]) for t in s.tours]))
