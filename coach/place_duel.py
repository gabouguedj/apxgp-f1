# -*- coding: utf-8 -*-
"QUI EST DEVANT À L'ARRIVÉE , quand le jeu n'a pas encore écrit ses résultats :"
import glob, json, math, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); JOUEUR = "7317433090201781333"; LARGE_M = 40.0
def lignes(f, octets=30_000_000):
    with open(f, "rb") as h:
        n = h.seek(0, 2); h.seek(max(0, n - octets)); b = h.read()
    for l in b.split(b"\n")[1 if n > octets else 0:]:
        try: d = json.loads(l)
        except ValueError: continue
        if "c" in d: yield d
def devant(circuit, tours, f=None, avant=None):
    """avant : ne regarder que les mesures d'avant cet instant (pour les essais).
    L'arrivée = l'instant où le jeu lui compte son dernier tour (au dernier virage de Road Atlanta il l'a compté avant la ligne : la position seule ne suffit pas). Devant = plus de chemin fait que chaque autre voiture à cet instant."""
    f = f or max(glob.glob(os.path.join(ICI, "enregistrements_ia", "*.jsonl")), key=os.path.getmtime, default=None)
    if not f: return None
    T = json.load(open(os.path.join(A, "circuits", circuit, "TOUR_MODELE_IA.json"), encoding="utf-8"))["trajectoire"]; P = [(x, z, n) for n, x, z in T]; L = [d for d in lignes(f) if avant is None or d["t"] <= avant]
    fin = next((i for i in range(len(L) - 1, 0, -1) if L[i]["tl"] == tours and L[i - 1]["tl"] == tours - 1 and L[i]["n"] >= 2), None)
    if fin is None or (avant is None and L[-1]["t"] - L[fin]["t"] > 400): return None
    k = fin
    while k > 0 and L[k]["t"] - L[k - 1]["t"] < 5 and L[k - 1]["tl"] <= L[k]["tl"] and L[k - 1]["n"] >= 2: k -= 1
    if L[k]["tl"] != 0: return None
    pos, idx, vus = {}, {}, {}
    for d in L[k:fin + 1:2] + [L[fin]]:
        for c in d["c"]:
            i0 = idx.get(c[0]); R = range(len(P)) if i0 is None else [(i0 + q) % len(P) for q in range(-6, 26)]; i = min(R, key=lambda i: (P[i][0] - c[1]) ** 2 + (P[i][1] - c[3]) ** 2)
            if math.hypot(P[i][0] - c[1], P[i][1] - c[3]) > LARGE_M:
                i = min(range(len(P)), key=lambda i: (P[i][0] - c[1]) ** 2 + (P[i][1] - c[3]) ** 2)
                if math.hypot(P[i][0] - c[1], P[i][1] - c[3]) > LARGE_M: continue
            n = P[i][2]; a = pos.get(c[0]); idx[c[0]] = i; vus[c[0]] = vus.get(c[0], 0) + 1
            pos[c[0]] = (n - 1 if n > .5 else n) if a is None else a + (n - a + .5) % 1.0 - .5
    m = max(vus.values(), default=0); pos = {q: x for q, x in pos.items() if vus[q] > m / 3}
    moi = next((q for q in pos if q.startswith(JOUEUR)), None)
    if moi is None or len(pos) < 2 or pos[moi] < tours - .3: return None
    return all(x < pos[moi] for q, x in pos.items() if q != moi)
if __name__ == "__main__": print(devant(sys.argv[1], int(sys.argv[2])))
