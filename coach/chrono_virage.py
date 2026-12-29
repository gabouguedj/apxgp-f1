# -*- coding: utf-8 -*-
'LE CHRONO DU VIRAGE .'
import csv, json, math, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); AVANT_M, APRES_M = 50.0, 20.0; _ref = {}
def bornes(f, L): return f["entree"].get("npos_freinage_vitesse", f["entree"]["npos_freinage"]) - AVANT_M / L, f["corde"]["npos"] + APRES_M / L
def temps(ech, a, b):
    """Secondes entre les positions a et b ; ech : [(npos, secondes)] dans l'ordre. None si le passage n'est pas entier ou s'il a reculé."""
    def passe(z):
        for (n0, t0), (n1, t1) in zip(ech, ech[1:]):
            if n0 <= z < n1 and n1 - n0 < 0.01: return t0 + (t1 - t0) * (z - n0) / (n1 - n0)
    x, y = passe(a), passe(b); return None if x is None or y is None or y <= x else y - x
def reference(dossier, nom):
    """Le meilleur temps de l'IA à ce virage, ou None."""
    if dossier not in _ref:
        try: _ref[dossier] = json.load(open(os.path.join(dossier, "CHRONO_VIRAGES_IA.json"), encoding="utf-8"))["virages"]
        except Exception: _ref[dossier] = {}
    x = _ref[dossier].get(nom); return x["s"] if x else None
def chrono(ech, f, L, dossier):
    """ech : mesures du coach (dict npos, t). Rend {"s": lui, "ia": l'IA, "ecart": lui - IA}, ou None."""
    a, b = bornes(f, L); s = temps([(e["npos"], e["t"]) for e in ech if a - 0.01 < e["npos"] < b + 0.01], a, b)
    if s is None: return None
    r = reference(dossier, f["nom"]) if dossier else None; return {"s": round(s, 2), "ia": r, "ecart": None if r is None else round(round(s, 2) - r, 2)}
def tours_ia(fichier, tr):
    """Les tours de chaque voiture d'IA : [(npos, t)] par tour, positions ramenées sur le tracé (npos, x, z)."""
    P = {}; T = [tuple(p) for p in tr]; N = len(T)
    for l in open(fichier, encoding="utf-8"):
        try: d = json.loads(l)
        except Exception: continue
        if "c" not in d: continue
        for c in d["c"]:
            if c[0].startswith(d["pid"].split("-")[0]): continue
            P.setdefault(c[0], []).append((d["t"], c[1], c[3]))
    out = []
    for k, L in P.items():
        i = None; tour = []
        for t, x, z in L:
            rg = range(N) if i is None else [(i + j) % N for j in range(-15, 60)]
            i = min(rg, key=lambda j: (T[j][1] - x) ** 2 + (T[j][2] - z) ** 2); d2 = (T[i][1] - x) ** 2 + (T[i][2] - z) ** 2
            if d2 > 900: i = None; tour = []; continue
            j = min(((i - 1) % N, (i + 1) % N), key=lambda j: (T[j][1] - x) ** 2 + (T[j][2] - z) ** 2); ux, uz = T[j][1] - T[i][1], T[j][2] - T[i][2]; q = max(0, min(1, ((x - T[i][1]) * ux + (z - T[i][2]) * uz) / (ux * ux + uz * uz or 1)))
            dn = (T[j][0] - T[i][0] + 0.5) % 1.0 - 0.5; n = (T[i][0] + q * dn) % 1.0
            if tour and n < tour[-1][0] - 0.5: out.append((k, tour)); tour = []
            if not tour or n > tour[-1][0]: tour.append((n, t))
        out.append((k, tour))
    return out
def faire_ia(circuit, fichiers):
    D = os.path.join(RAC, "circuits", circuit); d = json.load(open(os.path.join(D, "IDEAL_VIRAGES.json"), encoding="utf-8")); tr = json.load(open(os.path.join(D, "TOUR_MODELE_IA.json"), encoding="utf-8"))["trajectoire"]; L = d["longueur_m"]; R = {}
    for fi in fichiers:
        for k, t in tours_ia(fi, tr):
            entier = len(t) > 200 and t[0][0] < 0.01 and t[-1][0] > 0.99; S = {f["nom"]: temps(t, *bornes(f, L)) for f in d["virages"]}
            print(os.path.basename(fi)[:15], k[:6], "tour %s" % ("%.2f s" % (t[-1][1] - t[0][1]) if entier else "partiel"), {n[:9]: s and round(s, 2) for n, s in S.items()})
            for n, s in S.items():
                if s and entier: R.setdefault(n, []).append(s)
    V = {n: {"s": round(min(x), 2), "passages": len(x), "median": round(sorted(x)[len(x) // 2], 2)} for n, x in R.items()}
    json.dump({"circuit": circuit, "force_ia": 100, "depuis_m": "%d m avant le freinage de l'IA" % AVANT_M, "jusqua_m": "%d m après la corde" % APRES_M, "sources": [os.path.basename(f) for f in fichiers], "virages": V}, open(os.path.join(D, "CHRONO_VIRAGES_IA.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return V
def seance(f, circuit="imola"):
    D = os.path.join(RAC, "circuits", circuit); d = json.load(open(os.path.join(D, "IDEAL_VIRAGES.json"), encoding="utf-8")); L = d["longueur_m"]; T = {}
    for r in csv.DictReader(open(f, encoding="utf-8")): T.setdefault(r["tour"], []).append((float(r["npos"]), float(r["t_s"]), float(r["temps_tour_ms"]) / 1000))
    for k, l in T.items():
        o = []
        for v in d["virages"]:
            a, b = bornes(v, L); s = temps([x[:2] for x in l], a, b); j = temps([(x[0], x[2]) for x in l], a, b); r = reference(D, v["nom"]); o.append("%s %s (jeu %s) IA %s" % (v["nom"][:9], s and round(s, 2), j and round(j, 2), r))
        print("tour", k, " | ".join(o))
if __name__ == "__main__":
    if sys.argv[1] == "ia": print(json.dumps(faire_ia(sys.argv[2], sys.argv[3:]), ensure_ascii=False))
    else: seance(sys.argv[2])
