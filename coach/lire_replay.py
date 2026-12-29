# -*- coding: utf-8 -*-
"LIRE UN REPLAY D'EVO :"
import csv, os, struct, sys
import numpy as np
def voitures(b):
    a = np.frombuffer(b, np.uint8); i = 40; out = []
    q = np.frombuffer(b[:len(b) - len(b) % 1], np.uint8); eg = q[:-16] == q[16:]; c = np.concatenate([[0], np.cumsum(eg)]); deb = np.nonzero(c[16:] - c[:-16] == 16)[0]
    fin = 0
    for i in deb:
        if i < fin or len(set(b[i:i + 16])) < 8 or b[i + 32] not in (0, 1) or i + 41 > len(b): continue
        nM = struct.unpack("<I", b[i + 37:i + 41])[0]; m0 = i + 41; m1 = m0 + nM * 104
        if not 10 < nM < 2_000_000 or m1 + 4 > len(b): continue
        tm = np.frombuffer(np.frombuffer(b[m0:m1], np.uint8).reshape(-1, 104)[:, 96:104].tobytes(), "<f8")
        if not (np.all(np.isfinite(tm)) and np.all(np.diff(tm) >= 0)): continue
        nB = struct.unpack("<I", b[m1:m1 + 4])[0]; b1 = m1 + 4 + nB * 48
        if b1 > len(b): continue
        M = np.frombuffer(b[m0:m1], np.uint8).reshape(-1, 104); B = np.frombuffer(b[m1 + 4:b1], np.uint8).reshape(-1, 48); g = lambda X, o, n, t: np.frombuffer(X[:, o:o + n].tobytes(), t).astype(float)
        tb = g(B, 40, 8, "<f8")
        if not np.all(np.diff(tb) >= 0): continue
        lo, hi = struct.unpack("<QQ", b[i:i + 16]); fin = b1
        out.append({"id": f"{lo:016x}-{hi:016x}", "joueur": bool(b[i + 32]), "tm": tm, "pos": np.frombuffer(M[:, :12].tobytes(), "<f4").reshape(-1, 3).astype(float), "t": tb, "regime": g(B, 0, 2, "<f2"), "volant_deg": g(B, 2, 2, "<f2"), "gaz": B[:, 4] / 255, "frein": B[:, 5] / 255, "rapport": B[:, 31] & 15, "brut": B})
    return out
def vitesse(v):
    d = np.linalg.norm(np.diff(v["pos"], axis=0), axis=1); dt = np.maximum(np.diff(v["tm"]), 1e-3); s = np.r_[0, d / dt * 3.6]; s[s > 420] = 0
    return np.convolve(np.pad(s, 2, "edge"), np.ones(5) / 5, "valid")
def main():
    f, dos = sys.argv[1], sys.argv[2]; os.makedirs(dos, exist_ok=True); b = open(f, "rb").read(); V = voitures(b); print(os.path.basename(f), "duree %.0f s" % struct.unpack("<d", b[2:10])[0], len(V), "voitures")
    for k, v in enumerate(V):
        s = np.interp(v["t"], v["tm"], vitesse(v)); P = [np.interp(v["t"], v["tm"], v["pos"][:, j]) for j in range(3)]; n = os.path.join(dos, os.path.basename(f)[:-4] + f"_{v['id'][:8]}.csv")
        with open(n, "w", newline="", encoding="utf-8") as h:
            w = csv.writer(h); w.writerow(["t_s", "vitesse_kmh", "gaz", "frein", "volant_deg", "rapport", "regime", "x", "y", "z"])
            for r in zip(v["t"], s, v["gaz"], v["frein"], v["volant_deg"], v["rapport"], v["regime"], *P): w.writerow([round(float(x), 3) for x in r])
        r = s > 50; print(" ", v["id"], len(v["t"]), "lignes ; vitesse maxi %.0f ; plein gaz %.0f %% ; frein %.0f %% ; rapports %s ; regime maxi %.0f" % (s.max(), 100 * (v["gaz"][r] > .98).mean() if r.any() else 0, 100 * (v["frein"][r] > .05).mean() if r.any() else 0, sorted(set(v["rapport"].tolist())), v["regime"].max()), "->", os.path.basename(n))
if __name__ == "__main__": main()
