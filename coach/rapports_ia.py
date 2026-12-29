# -*- coding: utf-8 -*-
'LE RAPPORT MINIMAL DE CHAQUE VIRAGE .'
import json, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(os.path.dirname(ICI), "circuits"); MARGE_M = 12
def lire(dossier):
    try: return json.load(open(os.path.join(dossier, "RAPPORTS_IA.json"), encoding="utf-8"))["virages"]
    except Exception: return {}
def fabriquer(dossier):
    d = json.load(open(os.path.join(dossier, "IDEAL_VIRAGES.json"), encoding="utf-8")); j = json.load(open(os.path.join(dossier, "TOUR_IA100.json"), encoding="utf-8")); import tours_ia; T = tours_ia.modele(dossier); V, G = T["vitesse_kmh"], T["rapport_affiche"]; n = len(V); L = d["longueur_m"]
    pts = [p for v in d["virages"] for p in v["profil_ia"]]
    ecart = lambda k: sum(abs(V[(round(p * n) + k) % n] - x) for p, x in pts) / len(pts)
    k = min(range(-n // 2, n // 2), key=ecart); i = lambda p: (round(p * n) + k) % n; out = {}
    for v in d["virages"]:
        a, z = v["entree"]["npos_freinage"], v["entree"].get("npos_braquage_dernier") or v["entree"]["npos_braquage"]; c = max(v["corde"]["npos"], v["corde"].get("npos_corde_geometrique") or 0); f = v["sortie"]["npos"]
        S = [((q / n) * L, G[(i(a) + q) % n]) for q in range(int(((f - a) % 1) * n) + 1)]; g = min(x for _, x in S if x >= 1); m = next(s for s, x in S if x == g); mv = ((z - a) % 1) * L if (z - a) % 1 < .5 else 0; mc = ((c - a) % 1) * L
        W = [x for s, x in S if mv <= s <= mc + 5]
        out[v["nom"]] = {"rapport": g, "ou": "entree" if m <= mv + MARGE_M else "corde", "atteint_m_apres_volant": round(m - mv), "volant_corde_m": round(mc - mv), "retro_ia": sum(1 for x, y in zip(W, W[1:]) if y < x)}
    import tours_ia as TI
    med = lambda w: sorted(w)[len(w) // 2]; TT = [q["T"] for q in TI.tours(os.path.basename(os.path.normpath(dossier)))[2]]
    for v in d["virages"]:
        a, z = [int(round(x * L / 5)) for x in (v["entree"]["npos_freinage"], v["sortie"]["npos"])]; R_ = [T_["rapport_affiche"] for T_ in TT]; g = med([min(x for x in r[a:z + 1] if x >= 1) for r in R_]); o = out[v["nom"]]
        if g != o["rapport"]: b = int(round((v["entree"].get("npos_braquage_dernier") or v["entree"]["npos_braquage"]) * L / 5)); A_ = [next(i for i in range(a, z + 1) if r[i] >= 1 and r[i] <= g) for r in R_ if min(x for x in r[a:z + 1] if x >= 1) <= g]; o["rapport"] = g; o["ou"] = "entree" if (med(A_) - b) * 5 <= MARGE_M else "corde"
        o["rapport_sortie"] = max(g, med([r[z % len(r)] for r in R_]))
    return {"source": "TOUR_IA100.json, télémétrie de l'IA", "ecart_vitesse_kmh": round(ecart(k), 2), "virages": out}
def ranger(dossier, r):
    """Les mêmes valeurs dans les fiches (IDEAL_VIRAGES.json) : la voix, la bulle et la note lisent toutes la même chose."""
    f = os.path.join(dossier, "IDEAL_VIRAGES.json"); d = json.load(open(f, encoding="utf-8"))
    for v in d["virages"]: x = r["virages"][v["nom"]]; v["rapport_corde"], v["rapport_ou"], v["retro_ia"], v["rapport_sortie"] = x["rapport"], x["ou"], x["retro_ia"], x["rapport_sortie"]
    json.dump(d, open(f + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(f + ".part", f)
if __name__ == "__main__":
    for c in sys.argv[1:] or sorted(os.listdir(C)):
        D = os.path.join(C, c)
        if not (os.path.exists(os.path.join(D, "TOUR_IA100.json")) and os.path.exists(os.path.join(D, "IDEAL_VIRAGES.json"))): continue
        try: r = fabriquer(D)
        except Exception as e: print(c, "RATÉ", repr(e)); continue
        t = os.path.join(D, "RAPPORTS_IA.json.part"); json.dump(r, open(t, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(t, t[:-5]); ranger(D, r); print(c, "écart", r["ecart_vitesse_kmh"], "km/h")
        for k, v in r["virages"].items(): print("   ", k, v)
