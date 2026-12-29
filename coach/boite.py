# -*- coding: utf-8 -*-
'LA BOÎTE DE VITESSES :'
import json, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(os.path.dirname(ICI), "circuits"); sys.path.insert(0, ICI) if ICI not in sys.path else None
import arbre_virage as AV
PAS = 5.0; AVANT_M, APRES_M, MONTE = 90.0, 170.0, 13200; RELANCE_M = 120.0; HAUT, BAS = 13750, 12450
def _charger(dossier):
    d = json.load(open(os.path.join(dossier, "IDEAL_VIRAGES.json"), encoding="utf-8")); import tours_ia; T = tours_ia.modele(dossier); V = T["vitesse_kmh"]; n = len(V); L = d["longueur_m"]; pts = [p for v in d["virages"] for p in v["profil_ia"]]
    k = min(range(-n // 2, n // 2), key=lambda k: sum(abs(V[(round(p * n) + k) % n] - x) for p, x in pts)); return d["virages"], L, [{"m": i * L / n, "v": V[(i + k) % n], "frein": T["frein"][(i + k) % n], "gaz": T["gaz"][(i + k) % n], "r": T["rapport_affiche"][(i + k) % n], "rpm": T["regime"][(i + k) % n]} for i in range(n)]
def descentes(W, m_frein):
    """[(rapport atteint, m, vitesse)] entre le freinage et la corde ; W : ses mesures dans l'ordre, r = rapport affiché."""
    out = []; d = None
    for e in W:
        if e["r"] <= 0: continue
        if d and e["r"] < d and e["m"] >= m_frein: out.append((e["r"], e["m"], e["v"]))
        d = e["r"]
    return out
def fabriquer(dossier):
    F, L, P = _charger(dossier); out = {}; A = {}
    try: import tours_ia as TI; TT = [q["T"] for q in TI.tours(os.path.basename(os.path.normpath(dossier)))[2]]
    except Exception: TT = []
    def pied(m0, d):
        """Mètres, depuis m0, pendant lesquels l'IA ne freine à aucun de ses tours."""
        for x in range(0, int(d) + 1, 5):
            if any(T["frein"][int(round((m0 + x) / L * len(T["frein"]))) % len(T["frein"])] > .1 for T in TT): return max(0, x - 5)
        return d
    for x, y in zip(P, P[1:]):
        if x["gaz"] > .98 and y["gaz"] > .98 and x["v"] > 60: A.setdefault(int(x["v"] // 10), []).append((y["v"] - x["v"]) / (y["m"] - x["m"]))
    pousse = {str(k): round(sorted(v)[len(v) // 2], 4) for k, v in sorted(A.items()) if len(v) >= 3}
    for f in F:
        b, t, c, s = [x * L for x in (f["entree"]["npos_freinage"], f["entree"].get("npos_braquage_dernier") or f["entree"]["npos_braquage"], f["corde"]["npos"], f["sortie"]["npos"])]; a = b - AVANT_M; sv = F[(F.index(f) + 1) % len(F)]["entree"]["npos_freinage"] * L; sv = sv if sv > s else sv + L; fin = min(s + APRES_M, max(s + 30, sv - 15)); N = int((fin - a) / PAS) + 1
        W = [e for e in P if b - 40 <= e["m"] <= c + 3]; fr = next((e["m"] for e in W if e["frein"] > .1), b); D = descentes(W, fr - 10); fo = next((e["m"] for e in P if e["m"] >= c and e["gaz"] > .95), s); RV = [round(P[int(round(((a + i * PAS) % L) / L * len(P))) % len(P)]["v"], 1) for i in range(N)]; R = [P[int(round(((a + i * PAS) % L) / L * len(P))) % len(P)]["r"] for i in range(N)]; m = lambda x: round((x - a) / PAS, 2)
        out[f["nom"]] = {"a": round(a, 1), "n": N, "fin_m": round(fin, 1), "descentes": [[g, round(x - fr, 1), round(v)] for g, x, v in D], "rapport": R, "v": RV, "fond_m": round(max(fo, s), 1), "relance_m": round(pied(max(fo, s), max(0, min(RELANCE_M, fin - max(fo, s)))), 1), "pousse": pousse, "marques": {"frein": m(b), "tourne": m(t), "corde": m(c), "gaz": m(f["sortie"]["npos_gaz"] * L), "sortie": m(s)}}
        k = out[f["nom"]]; q = relancer([{"npos": e["m"] / L, "v": e["v"], "frein": e["frein"], "gaz": e["gaz"], "rapport": e["r"] + 1, "regime": e["rpm"]} for e in P], f, L, k); k["perte_ia"] = max(0, q["valeur"]) if q else 0
        if k["perte_ia"] > 20: k["relance_m"] = 0
    return out
_c = {}
def lire(dossier):
    if dossier not in _c:
        try: _c[dossier] = json.load(open(os.path.join(dossier, "BOITE_IA.json"), encoding="utf-8"))
        except Exception: _c[dossier] = {}
    return _c[dossier]
def passage(buf, f, L, K):
    """Ses mesures dans la fenêtre du virage, en mètres depuis le début de la fenêtre + a ; rapport affiché (0 = point mort pendant le changement : ignoré)."""
    a = K["a"] / L; out = []
    for e in buf:
        x = ((e["npos"] - a + .5) % 1.0 - .5) * L
        if -5 <= x <= K["fin_m"] - K["a"] + 5: out.append({"m": K["a"] + x, "v": e["v"], "frein": e["frein"], "gaz": e["gaz"], "r": int(e["rapport"]) - 1, "rpm": e["regime"]})
    return out
def montees(W, m_corde):
    """Les montées qui comptent : jusqu'à la quatrième ; la première seulement si la corde se passe déjà en quatrième ou plus. [(rapport atteint, m, vitesse, régime avant, pied)]"""
    A = [e for e in W if e["m"] >= m_corde and e["r"] > 0]; out = []; g0 = A[0]["r"] if A else 0
    for x, y in zip(A, A[1:]):
        if y["r"] > x["r"]: out.append((y["r"], y["m"], x["v"], max(e["rpm"] for e in A if e["r"] == x["r"] and x["m"] - 12 <= e["m"] <= x["m"]), x["gaz"]))
    return [q for q in out if q[0] <= 4] if g0 <= 3 else out[:1], g0
def fini(buf, f, L, K):
    """Vrai quand il a fait les montées à juger (la quatrième est passée)."""
    W = passage(buf, f, L, K); M, g0 = montees(W, f["corde"]["npos"] * L); return bool(M) and (M[-1][0] >= 4 if g0 <= 3 else True)
def analyser(buf, f, L, K):
    """{entree, sortie} : une feuille chacune (note, code, valeur en mètres, rapport), et la liste des montées. None si le passage manque."""
    W = passage(buf, f, L, K); c = f["corde"]["npos"] * L; o = {}; J = []
    if len(W) < 20: return None
    fr = next((e["m"] for e in W if e["frein"] > .1 and e["m"] <= c), None); D = descentes([e for e in W if e["m"] <= c + 3], fr - 25 if fr is not None else 0); I = {g: (d, v) for g, d, v in K["descentes"]}
    q = next((x for x in D if x[0] in I), None)
    if q and fr is not None:
        g, m, v = q; di, vi = I[g]; p = next((e["m"] for e in W if e["m"] >= fr and e["v"] <= vi), None); v0 = next(e["v"] for e in W if e["m"] >= fr)
        premiere = g == K["descentes"][0][0]; e_ = m - (fr + di) if v0 < vi + 3 and premiere else m - p if p is not None else 0; e_ = 0 if v0 < vi + 3 and not premiere and e_ > 0 and v > vi - 12 else e_
        if abs(e_) <= 60: o["entree"] = {"note": round(max(15, 100 - max(0, abs(e_) - 7) * 1.7)), "code": "retro_tot" if e_ < 0 else "retro_tard", "valeur": round(abs(e_)), "unite": "m", "rapport": g}; J.append(("descente", g, round(e_), round(v), vi))
    M, g0 = montees(W, c); pires = []
    for g, m, v, rpm, gaz in M:
        vr = MONTE / AV.TOURS_PAR_KMH.get(g - 1, 50); e_ = 0; via = next((K["v"][i] for i in range(int(K["marques"]["corde"]) + 1, len(K["rapport"])) if K["rapport"][i] == g and K["rapport"][i - 1] == g - 1), None); vr = min(vr, via - 3) if via else vr
        if rpm >= HAUT:
            p = m
            for e in reversed([e for e in W if c < e["m"] < m and e["r"] == g - 1]):
                if e["rpm"] < MONTE: break
                p = e["m"]
            e_ = max(0, m - p)
        elif rpm <= BAS and gaz > .8 and v < vr: p = next((e["m"] for e in W if e["m"] > m and e["v"] >= vr), None); e_ = -min(50, p - m) if p is not None else 0
        pires.append({"note": round(max(15, 100 - max(0, abs(e_) - 4) * 2.0)), "code": "monte_tard" if e_ > 0 else "monte_tot", "valeur": round(abs(e_)), "unite": "m", "rapport": g}); J.append(("montée", g, round(e_), round(v), round(vr), round(rpm)))
    bas = 0.0
    for x, y in zip(W, W[1:]):
        if x["m"] > c and x["gaz"] > .9 and x["rpm"] < 9600 and x["r"] > 1: bas += (y["m"] - x["m"]) / max(8, x["v"] / 3.6)
    if bas > .45: pires.append({"note": round(max(30, 88 - bas * 25)), "code": "relance_haut", "valeur": round(bas, 1), "unite": "s", "rapport": g0})
    if pires: o["sortie"] = min(pires, key=lambda x: x["note"])
    for x in o.values():
        if x["note"] >= 85: x["code"] = None
    return dict(o, journal=J)
def relancer(buf, f, L, K):
    """La réaccélération : à partir de SA vitesse là où l'IA est à fond, ce que la voiture aurait gagné pied au plancher, contre ce qu'il a gagné. En km/h perdus, sur 120 m au plus."""
    W = passage(buf, f, L, K); d = K["relance_m"]
    if d < 50 or not W: return None
    W = [e for e in W if K["fond_m"] - 3 <= e["m"] <= K["fond_m"] + d]
    if len(W) < 5 or W[-1]["m"] < K["fond_m"] + d - 12 or W[0]["m"] > K["fond_m"] + 8: return None
    v = W[0]["v"]; m = W[0]["m"]; T = K["pousse"]; ks = sorted(map(int, T))
    while m < W[-1]["m"]: v += T[str(min(ks, key=lambda q: abs(q - v // 10)))] * 2.0; m += 2.0
    p = v - W[-1]["v"] - K.get("perte_ia", 0); return {"note": round(max(15, min(100, 100 - max(0, p - 3) * 2.6))), "code": "relance_molle" if p > 8 else None, "valeur": round(p), "unite": "kmh"}
def relance_finie(npos, L, K): return ((npos * L - K["fond_m"] + L / 2) % L) - L / 2 >= K["relance_m"] - 1
def noter_vitesse(a, buf, f, L, K):
    r = relancer(buf, f, L, K)
    if r: a["relance"] = {"sortie": r}
    X = [x for x in [a["arbre"][mo].get("vitesse") for mo in ("entree", "corde", "sortie")] + [r] if x and x.get("note") is not None]
    if X: a["sujets"]["vitesse"] = note_vitesse(X)
def note_vitesse(X):
    'Voir CLAUDE.md.'
    def f(x): return max(65, min(100, 101 - 2 * abs(x.get("valeur") or 0))) if x.get("code") == "corde_trop_vite" else x["note"] if x.get("code") == "arrivee_lente" else max(15, 100 - (100 - x["note"]) * 1.2)
    n = [f(x) for x in X]; p = [f(x) for x in X if x.get("code") != "arrivee_lente"] or n; return round((min(p) + sum(n) / len(n)) / 2)
def noter(a, buf, f, L, K):
    """Range a["boite"] et refait la note « rapports » : la pire feuille de chaque phase."""
    B = analyser(buf, f, L, K)
    if not B: return
    a["boite"] = {k: v for k, v in B.items() if k != "journal"}; a["boite_journal"] = B["journal"]; n = []
    for mo in ("entree", "corde", "sortie"): v = [x["note"] for x in (a["arbre"][mo].get("rapports"), B.get(mo)) if x and x.get("note") is not None]; v and n.append(min(v))
    if n: a["sujets"]["rapports"] = round(sum(n) / len(n))
def courbe(buf, f, L, K, cle="r"):
    """Son rapport (ou sa vitesse) tous les 5 m, sur la même fenêtre que l'IA (jusqu'après les montées)."""
    W = [e for e in passage(buf, f, L, K) if e["r"] > 0]; out = []; j = 0
    for i in range(K["n"]):
        m = K["a"] + i * PAS
        while j + 1 < len(W) and W[j + 1]["m"] <= m: j += 1
        out.append(None if not W or W[-1]["m"] < m - 3 or W[0]["m"] > m + 5 else W[j][cle])
    return out
if __name__ == "__main__":
    for c in sys.argv[1:]: r = fabriquer(os.path.join(C, c)); f = os.path.join(C, c, "BOITE_IA.json"); json.dump(r, open(f + ".part", "w", encoding="utf-8"), ensure_ascii=False); os.replace(f + ".part", f); [print(c, n, x["descentes"], "fin +%d m" % (x["fin_m"] - x["a"])) for n, x in r.items()]
