# -*- coding: utf-8 -*-
'LES COURBES DU COACHING SPÉCIALISÉ :'
import json, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(os.path.dirname(ICI), "circuits"); PAS = 5.0; AVANT_M, APRES_M = 60.0, 40.0
CANAL = {"freinage": "frein", "trajectoire": "volant", "vitesse": "v", "rapports": "rapport", "gaz": "gaz"}
def fenetre(f, L):
    a = (f["entree"]["npos_freinage"] - AVANT_M / L) % 1.0; n = int(((((f["sortie"]["npos"] - f["entree"]["npos_freinage"]) % 1.0) * L) + AVANT_M + APRES_M) / PAS) + 1; return a, n
def marques(f, L):
    a, _ = fenetre(f, L); m = lambda p: round(((p - a) % 1.0) * L / PAS, 2); e, c, s = f["entree"], f["corde"], f["sortie"]
    return {"frein": m(e["npos_freinage"]), "tourne": m(e.get("npos_braquage_dernier") or e["npos_braquage"]), "corde": m(c["npos"]), "gaz": m(s["npos_gaz"]), "sortie": m(s["npos"])}
def fabriquer(dossier):
    d = json.load(open(os.path.join(dossier, "IDEAL_VIRAGES.json"), encoding="utf-8")); import tours_ia; T = tours_ia.modele(dossier); V = T["vitesse_kmh"]; n = len(V); L = d["longueur_m"]; pts = [p for v in d["virages"] for p in v["profil_ia"]]
    k = min(range(-n // 2, n // 2), key=lambda k: sum(abs(V[(round(p * n) + k) % n] - x) for p, x in pts)); out = {}
    for f in d["virages"]:
        a, N = fenetre(f, L); I = [(round(((a + i * PAS / L) % 1.0) * n) + k) % n for i in range(N)]; vo = [T["volant_deg"][i] for i in I]; mx = max(map(abs, vo)) or 1; c = int(marques(f, L)["corde"]); s = 1 if sum(vo[max(0, c - 3):c + 3]) >= 0 else -1
        out[f["nom"]] = {"v": [round(V[i], 1) for i in I], "frein": [round(T["frein"][i], 2) for i in I], "gaz": [round(T["gaz"][i], 2) for i in I], "rapport": [T["rapport_affiche"][i] for i in I], "volant": [round(x * s / mx, 2) for x in vo], "x": [round(T["x"][i], 1) for i in I], "z": [round(T["z"][i], 1) for i in I], "marques": marques(f, L)}
    return out
_c = {}
def lire(dossier):
    if dossier not in _c:
        try: _c[dossier] = json.load(open(os.path.join(dossier, "COURBES_IA.json"), encoding="utf-8"))
        except Exception: _c[dossier] = {}
    return _c[dossier]
def joueur(buf, f, L, sujet):
    """Sa courbe aux mêmes endroits que l'IA ; None là où il n'est pas encore passé."""
    a, N = fenetre(f, L); k = CANAL[sujet]; P = [(((e["npos"] - a + 0.5) % 1.0 - 0.5) * L / PAS, e[k]) for e in buf]; P = [p for p in P if -2 <= p[0] <= N + 1]; out = []; j = 0
    if len(P) < 5: return [None] * N
    for i in range(N):
        while j + 1 < len(P) and P[j + 1][0] < i: j += 1
        if P[0][0] > i + 1 or j + 1 >= len(P): out.append(None); continue
        (x0, y0), (x1, y1) = P[j], P[j + 1]; out.append(y0 if k == "rapport" or x1 <= x0 else y0 + (y1 - y0) * max(0.0, min(1.0, (i - x0) / (x1 - x0))))
    if k == "rapport": return [None if x is None else max(1, int(x) - 1) for x in out]
    if k == "volant":
        w = [x for x in out if x is not None]; mx = max(map(abs, w)) or 1; c = max(w, key=abs); return [None if x is None else round(x / mx * (1 if c > 0 else -1), 2) for x in out]
    return [None if x is None else round(x, 2) for x in out]
def noter_gaz(a, toi, ia, mq):
    'La note « gaz » :'
    c = int(mq["corde"]); borne = lambda x: round(max(15, min(100, x))); f = lambda n, code, v, u="m": {"note": borne(n), "code": code if borne(n) < 85 else None, "valeur": v, "unite": u}
    def leve(v): return next((i for i in range(1, min(c, len(v))) if v[i] is not None and v[i] < .5 and (v[i - 1] or 0) >= .5), None)
    def fond(v): return next((i for i in range(c, len(v)) if v[i] is not None and v[i] >= .9 and all(x is None or x >= .75 for x in v[i:i + 3])), None)
    l0, l1 = leve(toi), leve(ia); e = max(0, l1 - l0) * PAS if l0 is not None and l1 is not None else 0; p0, p1 = fond(toi), fond(ia); demi = lambda v: next((i for i in range(c, len(v) - 1) if v[i] is not None and v[i] >= .5 and (v[i + 1] or 0) >= .4), None); p0, p1 = (p0, p1) if p1 is not None else (demi(toi), demi(ia));
    fin = max((i for i, x in enumerate(toi) if x is not None), default=0)
    r = 0 if p1 is None else max(0, (p0 if p0 is not None else fin) - p1) * PAS; A = a["arbre"]; co = [d for d in (A["corde"].get("freinage"), A["corde"].get("proprete")) if d and d.get("code") in ("roue_libre", "frein_et_gaz")]
    so = [d for d in A["sortie"].values() if d.get("code") in ("gaz_absent", "gaz_hesitant", "patinage")] + [f(100 - max(0, r - 10) * 1.2, "plein_tard", round(r))]
    G = {"entree": f(100 - max(0, e - 8) * 1.5, "leve_tot", round(e)), "corde": dict(min(co, key=lambda d: d["note"])) if co else {"note": 100, "code": None}, "sortie": dict(min(so, key=lambda d: d["note"]))}
    a["gaz"] = G; a["sujets"]["gaz"] = round(sum(x["note"] for x in G.values()) / 3)
if __name__ == "__main__":
    for c in sys.argv[1:] or sorted(os.listdir(C)):
        D = os.path.join(C, c)
        if not all(os.path.exists(os.path.join(D, x)) for x in ("TOUR_IA100.json", "IDEAL_VIRAGES.json")): continue
        r = fabriquer(D); t = os.path.join(D, "COURBES_IA.json.part"); json.dump(r, open(t, "w", encoding="utf-8")); os.replace(t, t[:-5]); print(c, len(r), "virages")
