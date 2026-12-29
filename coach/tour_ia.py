# -*- coding: utf-8 -*-
"Tours de l'IA lus dans un replay :"
import json, os, struct, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lire_replay import voitures, vitesse
def tours(v, L):
    s = np.interp(v["t"], v["tm"], vitesse(v)); P = np.c_[[np.interp(v["t"], v["tm"], v["pos"][:, j]) for j in range(3)]].T; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, [0, 2]], axis=0).T))]
    if d[-1] < 1.6 * L: return [], s, P, d
    for ou in (0.45, 0.6, 0.7, 0.3):
        r = P[int(np.searchsorted(d, ou * L))]; e = np.hypot(P[:, 0] - r[0], P[:, 2] - r[2]); pas = []; i = 1
        while i < len(e):
            if e[i] < 30:
                j = i
                while j < len(e) and e[j] < 40: j += 1
                k = i + int(np.argmin(e[i:j])); pas.append(k); i = j
            i += 1
        T = [(a, b, float(v["t"][b] - v["t"][a])) for a, b in zip(pas, pas[1:]) if 0.93 * L < d[b] - d[a] < 1.07 * L]
        if T: break
    return T, s, P, d
def main():
    f, L, dos = sys.argv[1], float(sys.argv[2]), sys.argv[3]; b = open(f, "rb").read(); V = [v for v in voitures(b) if not v["joueur"]]; best = None; tous = []
    for v in V:
        T, s, P, d = tours(v, L); tous += [round(t[2], 3) for t in T]
        if T:
            m = min(T, key=lambda t: t[2])
            if best is None or m[2] < best[0]: best = (m[2], v, s, P, d, m)
    if not best: print(json.dumps({"ok": False, "raison": "aucun tour complet de l'IA", "voitures": len(V)}, ensure_ascii=False)); sys.exit(2)
    t, v, s, P, d, (a, z, _) = best; x = (d[a:z + 1] - d[a]) / (d[z] - d[a]) * L; g = np.arange(0, L, 5.0); I = lambda y: np.round(np.interp(g, x, y[a:z + 1]), 3).tolist()
    o = {"ok": True, "source": os.path.basename(f), "analyse": time.strftime("%Y-%m-%d %H:%M"), "longueur_m": L, "tours_s": tous, "meilleur_s": round(t, 3), "pas_m": 5, "origine": "vers 45 % du premier tour, PAS la ligne de depart ; x et z permettent de recaler",
         "vitesse_maxi": round(float(s[a:z].max()), 1), "rapport_maxi_affiche": int(v["rapport"][a:z].max()) - 1, "plein_gaz_pct": round(float(100 * (v["gaz"][a:z] > .98).mean()), 1),
         "telemetrie": {"vitesse_kmh": I(s), "gaz": I(v["gaz"]), "frein": I(v["frein"]), "volant_deg": I(v["volant_deg"]), "regime": I(v["regime"]), "rapport_affiche": (v["rapport"][a:z + 1][np.minimum(np.searchsorted(x, g), z - a)].astype(int) - 1).tolist(), "x": I(P[:, 0]), "y": I(P[:, 1]), "z": I(P[:, 2])}}
    os.makedirs(dos, exist_ok=True); json.dump(o, open(os.path.join(dos, "TOUR_IA100.json"), "w", encoding="utf-8"), ensure_ascii=False); print(json.dumps({k: v for k, v in o.items() if k != "telemetrie"}, ensure_ascii=False))
if __name__ == "__main__": main()
