# -*- coding: utf-8 -*-
'LA NOTE PAR LE CHRONO .'
import json, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI)
AVANT_M, APRES_M = 150.0, 150.0
NOTE_LENTE = 50.0
MOMENTS = ("entree", "corde", "sortie")
PERTE_S = 0.08
_c = {}
def lire(dossier):
    if dossier not in _c:
        try: _c[dossier] = {v["nom"]: v for v in json.load(open(os.path.join(dossier, "NOTE_CHRONO.json"), encoding="utf-8"))["virages"]}
        except Exception: _c[dossier] = {}
    return _c[dossier]
def note_de(t, ia, lente):
    return max(0, min(100, int(round(100.0 - (100.0 - NOTE_LENTE) * (t - ia) / max(0.05, lente - ia)))))
def bornes(F, L):
    """[(a, p1, p2, b)] par virage : début de fenêtre, coup de volant, remise des gaz, fin de fenêtre (positions, a peut être négatif)."""
    n = len(F); fr = [f["entree"].get("npos_premier") or f["entree"]["npos_freinage"] for f in F]; so = [f["sortie"]["npos"] for f in F]; out = []
    def limite(i):
        """La frontière entre le virage i et le suivant, dans le repère du virage i."""
        i %= n; s, k = so[i], fr[(i + 1) % n] + (1.0 if i == n - 1 else 0.0)
        if k <= s: return k
        if (k - s) * L >= AVANT_M + APRES_M: return None
        return s + (k - s) * APRES_M / (AVANT_M + APRES_M)
    for i, f in enumerate(F):
        p = limite(i - 1); a = fr[i] - AVANT_M / L if p is None else p - (1.0 if i == 0 else 0.0)
        s = limite(i); b = so[i] + APRES_M / L if s is None else s
        c = f["corde"]["npos"]; p1 = min(max(f["entree"]["npos_braquage"], fr[i]), c - 5.0 / L); p2 = max(f["sortie"].get("npos_gaz") or c, c)
        a = min(a, p1 - 10.0 / L); p2 = min(max(p2, p1 + 10.0 / L), b - 10.0 / L) if b - 10.0 / L > p1 + 10.0 / L else (p1 + b) / 2
        a, b = (min(.0005, p1 - 5.0 / L) if a < 0 < p1 else a), (max(.9995, p2 + 5.0 / L) if b > 1 > p2 else b)
        out.append((a, p1, p2, b))
    return out
def _cumul(V, L):
    pas = L / len(V); C = [0.0]
    for v in V: C.append(C[-1] + pas / max(8.0, v / 3.6))
    return C
def _entre(C, a, b):
    n = len(C) - 1
    def f(p):
        k = p // 1; x = (p - k) * n; i = min(n - 1, int(x)); return k * C[-1] + C[i] + (C[i + 1] - C[i]) * (x - i)
    return f(b) - f(a)
def fabriquer(cles, racine=os.path.join(RAC, "circuits")):
    import tours_ia as TI
    J = {}; R = {m: [] for m in MOMENTS}
    for c in cles:
        D = os.path.join(racine, c)
        try: I = json.load(open(os.path.join(D, "IDEAL_VIRAGES.json"), encoding="utf-8")); T, k0 = TI._caler(TI.modele(D), I)
        except Exception as e: print(c, "pas de fiche ou de tour :", repr(e)[:80]); continue
        L = I["longueur_m"]; F = I["virages"]; B = bornes(F, L); C1 = _cumul(T["vitesse_kmh"], L); N = os.path.join(D, "niveaux"); C0 = None; lent = None; meilleurs = [C1]
        G = sorted(x for x in os.listdir(N) if x.startswith("TOUR_IA_")) if os.path.isdir(N) else []
        for g in G:
            q = json.load(open(os.path.join(N, g), encoding="utf-8")); niv = int(g[8:11])
            if niv not in (1, 100) or len(q["telemetrie"]["vitesse_kmh"]) < 50: continue
            K = _cumul(TI._caler(q["telemetrie"], I)[0]["vitesse_kmh"], L)
            if niv == 1: C0, lent = K, q["meilleur_s"]
            else: meilleurs.append(K)
        V = []
        for f, (a, p1, p2, b) in zip(F, B):
            z = (a, p1, p2, b); cand = [[_entre(K, z[i], z[i + 1]) for i in range(3)] for K in meilleurs]; ia = min(cand, key=sum)
            le = [_entre(C0, z[i], z[i + 1]) for i in range(3)] if C0 else None
            if le and sum(le) > sum(ia): [R[m].append(max(1.0, y / x)) for m, x, y in zip(MOMENTS, ia, le)]
            V.append({"nom": f["nom"], "frein": f["entree"]["npos_freinage"], "a": round(a, 6), "p1": round(p1, 6), "p2": round(p2, 6), "b": round(b, 6), "ia": [round(x, 3) for x in ia], "lente": [round(x, 3) for x in le] if le else None})
        J[c] = {"circuit": c, "longueur_m": L, "tour_ia_s": round(min([x for x in (json.load(open(os.path.join(D, "TOUR_IA100.json"), encoding="utf-8")).get("meilleur_s"),) if x] + [C1[-1]]), 3), "tour_lent_s": lent, "virages": V}
    med = {m: sorted(x)[len(x) // 2] for m, x in R.items() if x}
    if not med: med = {"entree": 1.13, "corde": 1.2, "sortie": 1.17}
    print("IA la plus lente sur IA la meilleure, valeur du milieu :", {m: round(x, 3) for m, x in med.items()}, "sur", len(R["corde"]), "virages")
    tot = med
    for c, j in J.items():
        for v in j["virages"]:
            mini = [x * (1 + (tot[m] - 1) * .6) for m, x in zip(MOMENTS, v["ia"])]
            if v["lente"] is None: v["lente"] = [round(x * tot[m], 3) for m, x in zip(MOMENTS, v["ia"])]; v["estime"] = True
            elif sum(v["lente"]) < sum(mini): v["lente"] = [round(max(x, y), 3) for x, y in zip(v["lente"], mini)]; v["corrige"] = True
        f = os.path.join(racine, c, "NOTE_CHRONO.json"); tmp = f + ".part"; json.dump(j, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, f)
    print("écrits :", len(J)); return J
def _passe(E, z):
    """L'instant où il passe la position z ; E : [(npos déroulé, t, v)]."""
    lo, hi = 0, len(E) - 1
    if not E or E[0][0] > z or E[-1][0] < z: return None
    while hi - lo > 1:
        m = (lo + hi) // 2
        if E[m][0] <= z: lo = m
        else: hi = m
    (n0, t0, v0), (n1, t1, v1) = E[lo], E[hi]
    if (n1 - n0) > 0.02: return None
    q = (z - n0) / ((n1 - n0) or 1); return t0 + (t1 - t0) * q
def mesurer(ech, v, L, t_ia=None, partiel=False):
    """Le chrono de ce passage. ech : mesures du coach (npos, t, v, gaz, frein), v : la fiche de NOTE_CHRONO. t_ia(a, b) : temps de l'IA entre deux positions.
    Rend {"toi", "ia", "lente", "ecart", "note", "par_phase", "par_note", "arrivee_s"} ou None si le passage n'est pas entier. partiel : la fenêtre s'arrête où il est (à la sortie, pour parler tout de suite)."""
    if not v or not ech: return None
    c = v["p1"]; E = []
    for e in ech:
        n = e["npos"]; n = n - 1.0 if n - c > 0.5 else n + 1.0 if c - n > 0.5 else n
        if v["a"] - 0.02 <= n <= v["b"] + 0.02:
            if E and n < E[-1][0] - 1e-6:
                if E[-1][0] - n > 3.0 / L: E = []
                else: continue
            E.append((n, e["t"], e["v"]))
    b = v["b"]; part = 1.0
    if partiel and E and E[-1][0] < b: b = max(v["p2"], E[-1][0]); part = (b - v["p2"]) / max(1e-9, v["b"] - v["p2"])
    T = [_passe(E, z) for z in (v["a"], v["p1"], v["p2"], b)]
    if None in T or T[3] <= T[0]: return None
    toi = [T[i + 1] - T[i] for i in range(3)]; ia = list(v["ia"]); le = list(v["lente"])
    if part < 1.0:
        x = t_ia(b, v["b"]) if t_ia else ia[2] * (1 - part); w = t_ia(b - 10.0 / L, b) if t_ia else None
        x = ia[2] * (1 - part) if x is None else x; lent_ = (10.0 / max(.01, w) * 3.6) / max(30.0, E[-1][2]) if w else 1.0
        toi[2] += x * (1.0 + max(0.0, min(1.0, lent_ - 1.0)) * .5)
    arr = None; frein = v.get("frein")
    if t_ia:
        S = [e for e in ech if v["a"] <= ((e["npos"] - c + .5) % 1.0) - .5 + c <= v["p1"]]
        leve = next((((e["npos"] - c + .5) % 1.0) - .5 + c for e, g in zip(S, S[1:]) if g["frein"] > .1 or g["gaz"] < .5), v["p1"]) if S and "gaz" in S[0] else v["p1"]
        q = max(v["a"], min(leve, frein if frein is not None else v["p1"])); tq = _passe(E, q); x = t_ia(v["a"], q) if q > v["a"] + 5.0 / L else None
        if tq is not None and x is not None and x < 60: arr = tq - T[0] - x
        lent = [e["v"] for e in ech if T[0] - 25 < e["t"] <= T[0]]
        if arr and arr > 0 and lent and min(lent) < 50: toi[0] -= arr; arr = 0.0; repart = True
        else: repart = False
    else: repart = False
    ec = [x - y for x, y in zip(toi, ia)]; tia, tle = sum(ia), sum(le); t = sum(toi)
    r = max(1.08, tle / max(.01, tia)); pn = {m: note_de(x, y, y * r) for m, x, y in zip(MOMENTS, toi, ia)}
    return {"toi": round(t, 2), "ia": round(tia, 2), "lente": round(tle, 2), "ecart": round(t - tia, 2), "note": note_de(t, tia, tle), "par_phase": {m: round(x, 2) for m, x in zip(MOMENTS, ec)}, "par_note": pn, "part": round(part, 2), "arrivee_s": None if arr is None else round(arr, 2), "repart": repart}
MOTS = {"arrivee": "Arrive plus vite.", "frein_tot": "Entrée, frein trop tôt.", "corde_lente": "Corde, trop lent.", "sortie_lente": "Sortie, trop lent."}
SANS_TEMPS = ("arrivee_lente", "volant_sortie", "limiteur", "rapport_court", "corde_trop_vite", "frein_tard")
def cause(a, m):
    """La vraie raison du temps perdu : {"moment", "code", "perdu_s", "dit", "texte"}, ou None s'il n'a presque rien perdu."""
    from parlotte import RAFALE
    if not m or m["ecart"] < PERTE_S: return None
    P = m["par_phase"]; mo = max(MOMENTS, key=lambda k: P[k]); perdu = P[mo]
    D = [d for d in sorted(a.get("defauts") or [], key=lambda d: d["note"] if d.get("note") is not None else 50) if d["code"] in RAFALE and d["code"] not in SANS_TEMPS]
    ici = lambda z: next((d["code"] for d in D if d["moment"] == z and (d.get("note") if d.get("note") is not None else 50) < 85), None)
    if mo == "entree":
        code = ici("entree")
        if (m.get("arrivee_s") or 0) >= .6 * perdu and code != "leve_tot": code = "arrivee"
        code = code or "frein_tot"
    elif mo == "corde": code = ici("corde") or "corde_lente"
    else:
        code = ici("sortie")
        if code in (None, "sortie_lente"):
            x = ici("corde")
            if x: mo, code = "corde", x
        code = code or "sortie_lente"
    nom = {"entree": "Entrée", "corde": "Corde", "sortie": "Sortie"}[mo]; dit = MOTS.get(code) or "%s, %s." % (nom, RAFALE[code])
    return {"moment": mo, "code": code, "perdu_s": round(perdu, 2), "dit": dit, "texte": dit.rstrip(".")}
def noter(a, ech, f, L, dossier, partiel=False):
    """Remplace la note de l'arbre par celle du chrono et ajoute a["temps"]. La note de la manière reste dans a["note_style"]. Sans fiche ou passage incomplet : rien ne change."""
    v = lire(dossier).get(f["nom"])
    if not a or not v: return a
    import tours_ia as TI
    from arbre_virage import couleur
    m = mesurer(ech, v, L, lambda x, y: TI.temps(dossier, x % 1.0, y % 1.0), partiel)
    if not m: return a
    a["note_style"], a["phases_style"] = a["note"], a.get("phases"); m["cause"] = cause(a, m); a["temps"] = m; a["note"] = m["note"]; a["phases"] = m["par_note"]; a["couleur"] = couleur(m["note"])
    return a
if __name__ == "__main__":
    sys.path.insert(0, ICI); rac = os.environ.get("ACE_RACINE", RAC); base = os.path.join(rac, "circuits")
    if "fabriquer" in sys.argv:
        c = [x for x in sys.argv[2:]] or sorted(x for x in os.listdir(base) if os.path.exists(os.path.join(base, x, "TOUR_IA100.json"))); fabriquer(c, base)
