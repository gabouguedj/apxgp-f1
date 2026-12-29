# -*- coding: utf-8 -*-
'LA CARTE DU MOTEUR :'
import json, os, sys
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI); import motec
HZ = motec.HZ; NOEUDS = np.arange(6000, 15001, 500.0); PAS_PENTE = 100.0
def lisse(x, n):
    w = np.hanning(n + 2)[1:-1]; return np.convolve(np.pad(x, (n // 2, n - 1 - n // 2), mode="edge"), w / w.sum(), "valid")
def masque(s):
    """Pied au plancher, rapport engagé depuis 0,25 s, pas dans un virage serré, pas de patinage."""
    g = np.round(s["GEAR"]).astype(int); ch = np.zeros(s.n, bool); j = np.where(np.diff(g) != 0)[0]
    for k in j: ch[max(0, k - int(.12 * HZ)):k + int(.30 * HZ)] = True
    plein = np.convolve((s["THROTTLE"] < 98).astype(float), np.ones(int(.2 * HZ)), "same") == 0
    return plein & ~ch & (g >= 1) & (s["BRAKE"] < 1) & (s["CLUTCH"] < 1) & (np.abs(s["WHEEL_SR_LR"]) < .06) & (np.abs(s["WHEEL_SR_RR"]) < .06) & (np.abs(s["STEERANGLE"]) < 35) & (s.v > 25) & (s.tour >= 0)
def hat(x, N):
    """Interpolation linéaire entre des nœuds : une colonne par nœud."""
    x = np.clip(x, N[0], N[-1]); i = np.clip(np.searchsorted(N, x) - 1, 0, len(N) - 2); u = (x - N[i]) / (N[i + 1] - N[i]); M = np.zeros((len(x), len(N))); M[np.arange(len(x)), i] = 1 - u; M[np.arange(len(x)), i + 1] = u; return M
def ajuster(S):
    """Une carte pour toutes les séances données ; une pente par circuit."""
    X = []; Y = []; G = []; circ = sorted({s.circuit for s in S}); dec = {}; n0 = 0
    for c in circ: L = np.median([t["longueur_m"] for s in S if s.circuit == c for t in s.tours] or [5000]); n = int(np.ceil(L / PAS_PENTE)); dec[c] = (n0, n, L); n0 += n
    for s in S:
        m = masque(s); a = np.gradient(lisse(s.v, 9)) * HZ; m &= np.isfinite(s.npos); v = s.v[m]; r = s["RPMS"][m]; k = np.maximum(0, s["MGUK_POWER"][m]) / 1000.0; d0, n, L = dec[s.circuit]; q = s.npos[m] * n; i = np.floor(q).astype(int) % n; u = q - np.floor(q)
        A = np.zeros((m.sum(), len(NOEUDS) + 2 + n0)); A[:, :len(NOEUDS)] = hat(r, NOEUDS); A[:, len(NOEUDS)] = k; A[:, len(NOEUDS) + 1] = -v ** 3; z = np.arange(len(v)); A[z, len(NOEUDS) + 2 + d0 + i] += -v * (1 - u); A[z, len(NOEUDS) + 2 + d0 + (i + 1) % n] += -v * u
        X.append(A / v[:, None]); Y.append(a[m]); G.append(np.round(s["GEAR"][m]).astype(int))
    X = np.vstack(X); Y = np.concatenate(Y); K = len(NOEUDS); reg = []; ry = []
    for j in range(1, K - 1): w = np.zeros(X.shape[1]); w[j - 1], w[j], w[j + 1] = 1, -2, 1; reg.append(w * .25); ry.append(0)
    for c, (d0, n, _) in dec.items():
        for j in range(n): w = np.zeros(X.shape[1]); w[K + 2 + d0 + j] = 6; reg.append(w); ry.append(0)
    B = np.linalg.lstsq(np.vstack([X, reg]), np.concatenate([Y, ry]), rcond=None)[0]; e = Y - X @ B
    return {"noeuds": NOEUDS.tolist(), "p": B[:K].tolist(), "batterie": float(B[K]), "air": float(B[K + 1]), "pente": {c: B[K + 2 + d0:K + 2 + d0 + n].tolist() for c, (d0, n, _) in dec.items()}, "ecart_type": float(e.std()), "mesures": len(Y), "vu": np.histogram(np.concatenate([s["RPMS"][masque(s)] for s in S]), np.append(NOEUDS - 250, NOEUDS[-1] + 250))[0].tolist()}
def rapports(S):
    """Tours par minute pour 1 m/s, rapport par rapport (mesuré)."""
    R = {}
    for s in S:
        m = masque(s); g = np.round(s["GEAR"][m]).astype(int); q = s["RPMS"][m] / s.v[m]
        for k in np.unique(g): R.setdefault(int(k), []).extend(q[g == k])
    return {k: float(np.median(v)) for k, v in R.items() if len(v) > 60}
def puissance(C, r): return np.interp(r, C["noeuds"], C["p"])
def montees(C, R):
    """{rapport: régime où monter} : le premier régime où le rapport du dessus pousse au moins autant."""
    out = {}
    for g in sorted(R):
        if g + 1 not in R: continue
        k = R[g + 1] / R[g]; r = np.arange(9000, 14900, 10.0); mieux = puissance(C, r * k) >= puissance(C, r); j = np.where(mieux & (r > 11000))[0]; out[g] = float(r[j[0]]) if len(j) else 14900.0
    return out
if __name__ == "__main__":
    import glob
    F = sorted(glob.glob(os.path.join(ICI, "brut", "*.ld")), key=os.path.getmtime); S = [motec.Seance(f) for f in F]; S = [s for s in S if s.tours and s.circuit]
    C = ajuster(S); R = rapports(S); print("mesures", C["mesures"], "écart type %.2f m/s2" % C["ecart_type"], "batterie %.2f W/kg par kW" % C["batterie"], "air %.2e" % C["air"]); print("tr/min par m/s", {k: round(v, 1) for k, v in R.items()})
    print("puissance W/kg :", {int(n): (round(p), v) for n, p, v in zip(C["noeuds"], C["p"], C["vu"]) if v > 30}); print("monter à :", montees(C, R))
