# -*- coding: utf-8 -*-
'LE DRS :'
import csv, glob, json, os, sys, time
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); sys.path[:0] = [os.path.join(A, "outils")]; N = 200; F = os.path.join(ICI, "DRS.json")
def lit(f):
    R = []
    for r in csv.DictReader(open(f, encoding="utf-8", errors="replace")):
        try: R.append((float(r["t_s"]), float(r["npos"]), float(r["vitesse_kmh"]), float(r["gaz"] or 0), int(float(r["rapport"] or 0)), max(float(r["drs"] or 0), float(r["drs_ouvert"] or 0)) > 0, float(r["drs_dispo"] or 0) > 0))
        except (ValueError, KeyError, TypeError): pass
    return np.array(R, float).reshape(-1, 7)
def circuit(M):
    """Le circuit d'un enregistrement : par la distance d'un tour (le nom n'est pas dans le fichier)."""
    d = np.cumsum(np.clip(np.diff(M[:, 0], prepend=M[0, 0]), 0, .5) * M[:, 2] / 3.6); p = np.where(np.diff(M[:, 1]) < -.5)[0]; L = np.diff(d[p]); L = L[L > 2000]
    if not len(L): return None
    import dossier_circuit as DC; m = float(np.median(L)); q = min(DC.TABLE, key=lambda x: abs(x[1] - m)); return q[2] if abs(q[1] - m) < (.02 if q[1] < 10000 else .05) * q[1] else None
def du_journal(f, _j=[None]):
    """La variante écrite dans le journal de l'enregistreur (nom et longueur donnés par le jeu), ou None : Brands Hatch et Watkins Glen court n'ont que 9 m d'écart, la distance ne suffit pas."""
    import re, dossier_circuit as DC
    if _j[0] is None:
        try: _j[0] = open(os.path.join(A, "seances", "enregistreur.log"), "rb").read().decode("cp1252", "replace")
        except OSError: _j[0] = ""
    m = re.search(re.escape(os.path.basename(f)) + r" circuit (.+?) voiture.*longueur ([\d.]+)", _j[0]); return DC.variante(m.group(1), float(m.group(2))) if m else None
def cases(c):
    """Le tour coupé en cases de 25 m environ : 200, ou plus sur un grand circuit."""
    sys.path.append(os.path.join(A, "coach")); import dossier_circuit as DC, echelle as EC; L = DC.longueur(c); return EC.points(N, L), EC.part(.02, L)
def mesurer():
    Z, U, O, X = {}, [], [], []
    for f in sorted(glob.glob(os.path.join(A, "seances", "2026*.csv"))):
        if os.path.getsize(f) < 400000: continue
        M = lit(f); M = M[M[:, 2] > 30] if len(M) else M
        if len(M) < 2000: continue
        c = du_journal(f) or circuit(M); pied = M[:, 3] > .95; dt = float(np.median(np.diff(M[:, 0]))); ouvre = int((np.diff(M[:, 5]) > 0).sum()); U.append({"seance": os.path.basename(f)[:-4], "circuit": c, "roule_s": round(len(M) * dt), "permis_pied_au_plancher_s": round(float((M[:, 6].astype(bool) & pied).sum() * dt)), "ouvert_s": round(float(M[:, 5].sum() * dt)), "ouvertures": ouvre})
        n_, pres = cases(c)
        if c and M[:, 6].any(): k = np.minimum((M[:, 1] * n_).astype(int), n_ - 1); z = Z.setdefault(c, [np.zeros(n_), np.zeros(n_)]); np.add.at(z[0], k, M[:, 6]); np.add.at(z[1], k, 1)
        if ouvre:
            i = np.arange(len(M) - 10); a, b = M[i], M[i + 10]; ds = b[:, 0] - a[:, 0]; meme = np.array([M[j:j + 11, 3].min() > .98 and np.ptp(M[j:j + 11, 5]) == 0 for j in i]); ok = meme & (ds > .3) & (ds < .8) & (a[:, 4] == b[:, 4]) & (a[:, 2] > 230)
            T = np.column_stack([a[:, 1], a[:, 2], a[:, 4], a[:, 5], (b[:, 2] - a[:, 2]) / 3.6 / np.maximum(ds, .01)])[ok]
            for q in T[T[:, 3] == 1][::4]:
                r = T[(T[:, 3] == 0) & (T[:, 2] == q[2]) & (np.abs(T[:, 1] - q[1]) < 5) & (np.abs(T[:, 0] - q[0]) < pres)]
                if len(r) >= 5: X.append(((q[1] / 3.6) ** 2, q[4] - float(np.median(r[:, 4]))))
    X = np.array(X); force = float(np.median(X[:, 1] / X[:, 0])) if len(X) > 30 else None; zones = {}
    for c, (o, n) in Z.items():
        ok = (o > .5 * n) & (n > 0); L = []; n_ = len(ok); ch = 4 if n_ == N else 5
        for k in range(n_):
            if ok[k] and (not L or L[-1][1] != k): L.append([k, k + 1])
            elif ok[k]: L[-1][1] = k + 1
        if len(L) > 1 and L[0][0] == 0 and L[-1][1] == n_: L[0][0] = L.pop()[0] - n_
        zones[c] = [[round(a / n_, ch), round(b / n_, ch)] for a, b in L if b - a >= 2]
    r = {"le": time.strftime("%Y-%m-%d %H:%M"), "force": force, "force_unite": "m/s² gagnés par (m/s)² : à 300 km/h, %s m/s²" % (force and round(force * 83.33 ** 2, 2)), "comparaisons": len(X), "ecart_entre_quarts": [round(float(np.quantile(X[:, 1] / X[:, 0], q) * 83.33 ** 2), 2) for q in (.25, .75)] if len(X) else None, "zones": zones, "usage": U}
    json.dump(r, open(F + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(F + ".part", F); return r
def lire():
    try: return json.load(open(F, encoding="utf-8"))
    except Exception: return {"force": None, "zones": {}}
def dans(zones, npos): p = npos % 1.0; return any(a <= p < b or a <= p - 1 < b for a, b in zones)
if __name__ == "__main__":
    r = mesurer(); print({k: v for k, v in r.items() if k != "usage"}); [print(u) for u in r["usage"]]
