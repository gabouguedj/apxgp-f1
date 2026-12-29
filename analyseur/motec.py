# -*- coding: utf-8 -*-
'LIRE UN FICHIER MoTeC DU JEU .'
import os, re, struct
import numpy as np
HZ = 60
def courbes(f):
    b = open(f, "rb").read(); p = struct.unpack("<I", b[8:12])[0]; C = {}
    while p:
        _, nxt, data, n = struct.unpack("<4I", b[p:p + 16]); _, ta, t, hz = struct.unpack("<4H", b[p + 16:p + 24]); sh, mul, sc, dec = struct.unpack("<4h", b[p + 24:p + 32]); nm = b[p + 32:p + 64].split(b"\0")[0].decode("latin1")
        ty = {(7, 2): "<f2", (7, 4): "<f4"}.get((ta, t)) or {2: "<i2", 4: "<i4"}.get(t)
        if ty and n: C[nm] = (np.frombuffer(b[data:data + n * t], ty).astype(float) / (sc or 1) * 10.0 ** (-dec) * (mul or 1), hz)
        p = nxt
    return C
def passages(f):
    """Les instants (secondes) des passages sur la ligne d'arrivée."""
    x = f + "x"
    if not os.path.exists(x): return []
    return sorted(float(t) / 1e6 for t in re.findall(r'Time="([0-9.eE+-]+)"', open(x, encoding="utf-8", errors="replace").read()))

NOMS = {"imola": "imola", "red bull ring": "red_bull_ring", "circuit de spa": "spa", "circuit of the americas": "austin", "monza": "monza", "suzuka": "suzuka", "fuji": "fuji", "paul ricard": "paul_ricard", "circuit paul ricard": "paul_ricard", "laguna seca": "laguna_seca", "watkins glen": "watkins_glen", "brands hatchgp": "brands_hatch", "brands hatch gp": "brands_hatch", "sebring": "sebring", "road atlanta": "road_atlanta", "donington": "donington", "kyalami": "kyalami", "oulton park": "oulton_park", "mount panorama": "mount_panorama", "nurburgringgp": "nurburgring_gp", "nurburgring24h": "nurburgring_24h", "nurburgring 24h": "nurburgring_24h"}
TOUR_M = {"nurburgring_24h": 25947.0, "nordschleife": 20832.0}
def _variante(n):
    """« SuzukaEast_Fri Dec 25… » -> suzuka_est. Le jeu colle le nom du tracé à celui du circuit (vu : ImolaGP, Red Bull RingGP)."""
    import sys; sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outils")); import variantes as VA
    return VA.variante(n.split("_")[0])
def circuit(f):
    n = os.path.basename(f).lower(); n = n.split("mech_1_", 1)[-1]; v = _variante(n)
    if v: return v
    return next((d for k, d in sorted(NOMS.items(), key=lambda x: -len(x[0])) if n.startswith(k)), None)
class Seance:
    def __init__(s, f):
        s.fichier = f; C = courbes(f); s.circuit = circuit(f); s.n = int(len(C["SPEED"][0]) / C["SPEED"][1] * HZ); s.t = np.arange(s.n) / HZ; s.c = {}
        for k, (v, hz) in C.items():
            x = np.arange(len(v)) / hz; s.c[k] = v[np.minimum(np.round(s.t * hz).astype(int), len(v) - 1)] if k == "GEAR" or k == "DRS" else np.interp(s.t, x, v)
        s.v = s.c["SPEED"]; s.P = [p for p in passages(f) if p < s.t[-1]]; s.dist = np.concatenate([[0], np.cumsum((s.v[1:] + s.v[:-1]) / 2 / HZ)])

        if len(s.P) > 1 and s.v[-1] > 30 and abs((s.dist[-1] - np.interp(s.P[-1], s.t, s.dist)) / np.median(np.diff(np.interp(s.P, s.t, s.dist))) - 1) < 0.01: s.P = s.P + [float(s.t[-1])]
        if len(s.P) > 1 and s.v[0] > 30 and abs(np.interp(s.P[0], s.t, s.dist) / np.median(np.diff(np.interp(s.P, s.t, s.dist))) - 1) < 0.01: s.P = [0.0] + s.P
        L0 = TOUR_M.get(s.circuit)
        if L0 and len(s.P) < 2:
            q = [0.0] + [p for p in s.P if p > 0] + [float(s.t[-1])]; D_ = np.interp(q, s.t, s.dist); W_ = [(a, b) for a, b, m in zip(q, q[1:], np.diff(D_)) if .94 < m / L0 < 1.03 and np.interp([a + .5, b - .5], s.t, s.v).min() > 30]
            if W_: s.P = [W_[0][0], W_[-1][1]] if len(W_) == 1 else [W_[0][0], W_[0][1], W_[1][1]]

        s.tour = np.full(s.n, -1); s.npos = np.full(s.n, np.nan); s.tours = []
        for i, (a, b) in enumerate(zip(s.P, s.P[1:])):
            j, k = int(np.ceil(a * HZ)), int(b * HZ); L = np.interp(b, s.t, s.dist) - np.interp(a, s.t, s.dist)
            if k - j < 20 * HZ: continue
            s.tour[j:k + 1] = i; s.npos[j:k + 1] = (s.dist[j:k + 1] - np.interp(a, s.t, s.dist)) / L; s.tours.append({"tour": i, "debut": j, "fin": k, "temps_s": round(b - a, 3), "longueur_m": round(L, 1)})
    def __getitem__(s, k): return s.c[k]
if __name__ == "__main__":
    import glob, sys
    for f in sys.argv[1:] or sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "brut", "*.ld")), key=os.path.getmtime):
        s = Seance(f); print(s.circuit, "%.0f s" % s.t[-1], [(x["temps_s"], x["longueur_m"]) for x in s.tours])
