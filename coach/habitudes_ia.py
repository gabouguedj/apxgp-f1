# -*- coding: utf-8 -*-
"CE QUE L'IA FAIT ELLE-MÊME À CHAQUE TOUR ."
import json, os, sys
from collections import Counter
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI) if ICI not in sys.path else None
import arbre_virage as AV, tours_ia as TI
NOMBRES = ("reprises", "corr_entree", "corr_corde", "corr_sortie", "leves", "refreine", "retro"); MESURES = ("pied", "libre", "frein_gaz_s", "volant_sortie", "corde_m")
def med(v): v = sorted(v); n = len(v); return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
def haute(v): v = sorted(v); return v[len(v) // 2]
def mesures(q, L): return [{"npos": p, "v": v, "gaz": g, "frein": b, "volant": w, "rapport": r, "regime": rp, "pat": 0.0} for _, p, v, g, b, w, r, rp, _, _ in TI.passage(q["T"], L, 1, dt=.05)]
def _groupe(v, L, large):
    """La médiane du plus gros paquet de valeurs proches ; None si moins de la moitié des tours sont d'accord."""
    w = [x for x in v if x is not None]
    if not w: return None
    c = max(w, key=lambda x: sum(abs(x - y) * L <= large for y in w)); g = [y for y in w if abs(c - y) * L <= large]; return med(g) if 2 * len(g) >= len(v) else None
def fabriquer(circuit):
    I, L, TT = TI.tours(circuit); P = [mesures(q, L) for q in TT]; J = []; F = I["virages"]; typ = {}
    for f in F:
        o = f.pop("tour_modele", None)
        if o: f["corde"]["vitesse_kmh"], f["sortie"]["vitesse_kmh"], f["profil_ia"] = o["corde"], o["sortie"], o["profil_ia"]
    for i, f in enumerate(F):
        f.setdefault("zone_origine", list(f["zone"])); f["zone"] = list(f["zone_origine"]); z = f["zone"][0]; mini = F[i - 1]["corde"]["npos"] + 5 / L if i else 0.0; O = []
        for p in P:
            q = [e for e in p if mini <= e["npos"] <= z]
            if not q or q[-1]["frein"] < .1: continue
            while len(q) > 6 and max(e["frein"] for e in q[-6:]) >= .1: q.pop()
            O.append(q[-1]["npos"])
        if 2 * len(O) >= len(P): f["zone"][0] = round(max(mini, med(O) - 30 / L), 5); f["profil_ia"] = [x for x in f["profil_ia"] if x[0] >= f["zone_origine"][0]]; f["profil_ia"] = [[round(e["npos"], 5), round(e["v"], 1)] for e in P[0][::3] if f["zone"][0] <= e["npos"] < f["profil_ia"][0][0]] + f["profil_ia"]
    for f in I["virages"]:
        e = f["entree"]; f.pop("habitudes_ia", None); f.pop("volant_apres_m", None); e.setdefault("npos_freinage_vitesse", e["npos_freinage"]); e.setdefault("vitesse_arrivee_vitesse_kmh", e["vitesse_arrivee_kmh"]); kb = "npos_braquage_dernier" if e.get("npos_braquage_dernier") else "npos_braquage"; e.setdefault("npos_braquage_courbe", e[kb]); e["npos_freinage"], e[kb] = e["npos_freinage_vitesse"], e["npos_braquage_courbe"]
        A = [(p, AV.analyser(p, f, L)) for p in P]; A = [(p, a["brut"]) for p, a in A if a]
        if not A: continue
        fr = _groupe([B["appui_fort"] for _, B in A], L, 25)
        vit = lambda p, n: min(p, key=lambda x: abs(x["npos"] - n))["v"]
        un = _groupe([B["appuis"][0] for _, B in A if B["appuis"]], L, 25)
        if fr is not None and un is not None and un < fr and med([vit(p, un) - vit(p, fr) for p, _ in A]) > (40 if (fr - un) * L < 40 else 20): fr = un
        if fr is not None: e["npos_freinage"] = round(fr, 5); e["vitesse_arrivee_kmh"] = round(med([min(p, key=lambda x: abs(x["npos"] - fr))["v"] for p, _ in A]), 1)
        br = _groupe([B["braque"] for _, B in A], L, 25)
        if br is not None and (f["corde"]["npos"] - br) * L < 8:
            f["volant_apres_m"] = 8.0; br = _groupe([(AV.analyser(p, f, L) or {"brut": {}})["brut"].get("braque") for p in P], L, 25)
        if br is not None: e[kb] = round(br, 5)
        A = [AV.analyser(p, f, L) for p in P]; B = [a["brut"] for a in A if a]
        H = {k: max(haute([b.get(k) or 0 for b in B]), B[0].get(k) or 0) for k in NOMBRES}; H.update({k: round(med([b.get(k) or 0 for b in B]), 2) for k in MESURES}); H.update({k: max(H[k], B[0].get(k) or 0) for k in MESURES if k != "corde_m"}); H["v_corde_max"] = max(b["v_corde"] for b in B); n_ = Counter(len(b["appuis"]) for b in B).most_common(1)[0][0]; g_ = [min(range(n_), key=lambda i: abs(b["appuis"][i] - e["npos_freinage"])) for b in B if n_ and len(b["appuis"]) == n_]; H["appuis_n"], H["appui_rang"] = n_, (Counter(g_).most_common(1)[0][0] if g_ else 0); H["rapport_ecart"] = int(med([b.get("rapport_ecart") or 0 for b in B])); H["tours"] = len(B); H["v_corde_max"] = max(b.get("v_corde") or 0 for b in B); f["habitudes_ia"] = H
        J.append((f["nom"], round((e["npos_freinage"] - e["npos_freinage_vitesse"]) * L), round((e[kb] - e["npos_braquage_courbe"]) * L), {k: v for k, v in H.items() if v}))
    for i, f in enumerate(F):
        V = [(AV.analyser(p, f, L) or {"brut": {}})["brut"].get("v_corde") for p in P]
        if not TT[0].get("modele") or len(V) < 3 or None in V or V[0] >= min(V[1:]) or med(V) - V[0] <= 5: continue
        ga = lambda q: min(e["rapport"] for e in P[q] if f["entree"]["npos_freinage"] <= e["npos"] <= f["sortie"]["npos"] and e["rapport"] > 1); gm = sorted(ga(q) for q in range(len(V)))[len(V) // 2]; z = min(range(1, len(V)), key=lambda q: (abs(V[q] - med(V)) > 3, ga(q) != gm, abs(V[q] - med(V)))); p = P[z]; en = lambda x: min(p, key=lambda e: abs(e["npos"] - x))["v"]; f["tour_modele"] = {"corde": f["corde"]["vitesse_kmh"], "sortie": f["sortie"]["vitesse_kmh"], "profil_ia": f["profil_ia"], "tours": V}
        f["corde"]["vitesse_kmh"], f["sortie"]["vitesse_kmh"], f["profil_ia"] = V[z], round(en(f["sortie"]["npos"]), 1), [[x, round(en(x), 1)] for x, _ in f["profil_ia"]]
        T0, T1 = TT[0]["T"], TT[z]["T"]; n = len(T0["vitesse_kmh"]); sv = F[(i + 1) % len(F)]["entree"]["npos_freinage"] * L; so = f["sortie"]["npos"] * L; a = int((f["entree"]["npos_freinage"] * L - 60) / L * n); b = int(min(so + 100, sv - 20 if sv > so else L - 5) / L * n)
        k0 = TI._caler(json.load(open(os.path.join(TI.RAC, "circuits", circuit, "TOUR_IA100.json"), encoding="utf-8"))["telemetrie"], I)[1]; m1 = len(T1["vitesse_kmh"]); pas_pareil = lambda j: T0["rapport_affiche"][j % n] != T1["rapport_affiche"][min(m1 - 1, j % n)]
        a = next((j for j in range(a, max(0, a - 40), -1) if not pas_pareil(j)), a); b = next((j for j in range(b, min(n - 1, b + 40)) if not pas_pareil(j)), b)
        po = lambda j: min(1.0, (j - a + 1) / 8, (b - j + 1) / 8)
        typ[f["nom"]] = {"debut": (a + k0) % n, "tour_s": TT[z]["t"], "vitesses_corde": V, "valeurs": {c: [T1[c][min(m1 - 1, j % n)] if c == "rapport_affiche" else round(T0[c][j % n] + (T1[c][min(m1 - 1, j % n)] - T0[c][j % n]) * po(j), 3) for j in range(a, b + 1)] for c in TI.CLES if c in T0 and c in T1}}
    g = os.path.join(TI.RAC, "circuits", circuit, "TYPIQUE_IA.json"); json.dump(typ, open(g + ".part", "w", encoding="utf-8"), ensure_ascii=False); os.replace(g + ".part", g)
    for f in F:
        e = f["entree"]; Z = [[x for x in p if e["npos_freinage"] - 15 / L <= x["npos"] <= f["corde"]["npos"] + 3 / L] for p in P]; Z = [z for z in Z if z]
        if Z: e["pedale_ia"] = round(med([max(x["frein"] for x in z) for z in Z]), 2); e["fort"] = bool(e["deceleration_max_g"] >= 1.5 or e["pedale_ia"] >= .55 and med([sum(.05 for x in z if x["frein"] > .3) for z in Z]) > .38)
    for f in I["virages"]:
        f["corde"].pop("npos_premiere", None); q = [e for e in P[0] if f["entree"]["npos_freinage"] <= e["npos"] <= f["corde"]["npos"]]; z = next((i for i, e in enumerate(q) if e["frein"] > .3), None)
        if z is None: continue
        i1 = next((i for i in range(z, len(q)) if q[i]["gaz"] > .8 and q[i]["frein"] < .1 and any(x["npos"] - q[i]["npos"] >= 10 / L and x["gaz"] > .8 for x in q[i:i + 8])), None)
        if i1 is not None and any(e["frein"] > .3 for e in q[i1:]) and (f["corde"]["npos"] - q[i1]["npos"]) * L > 60: f["corde"]["npos_premiere"] = round(min(q[z:i1 + 1], key=lambda e: e["v"])["npos"], 5)
    g = os.path.join(TI.RAC, "circuits", circuit, "IDEAL_VIRAGES.json"); json.dump(I, open(g + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(g + ".part", g); return J
if __name__ == "__main__":
    for c in sys.argv[1:]:
        print("==", c)
        for x in fabriquer(c): print("   %-24s frein %+4d m, volant %+4d m, %s" % x)
