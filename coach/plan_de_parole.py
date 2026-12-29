# -*- coding: utf-8 -*-
"PLAN DE PAROLE d'un circuit — la « rythmique » ."
import csv, json, os, statistics, sys
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(ICI); sys.path.insert(0, ICI)
import parlotte
from coach_arbre import ACCEL_VOIX, MODES
ANNONCE_S, NOTE_S, MARGE_S = 2.6, 1.3, 0.4
CAR_S = parlotte.CAR_PAR_S * ACCEL_VOIX

def temps(prof, L, a, b):
    n = len(prof); t = 0.0; d = (b - a) % 1.0; x = a
    while d > 1e-9:
        i = int(x * n) % n; seg = min((i + 1) / n - x if (i + 1) / n - x > 1e-12 else 1.0 / n, d)
        t += seg * L / (max(prof[i], 30.0) / 3.6); x = (x + seg) % 1.0; d -= seg
    return t

def temps_joueur(seance, paires):
    """Pour chaque intervalle (npos a -> npos b), les durées réelles tour par tour."""
    tours = {}
    for r in csv.DictReader(open(seance, encoding="utf-8")):
        try: tours.setdefault(int(r["tour"]), []).append((float(r["npos"]), float(r["t_s"]), float(r["vitesse_kmh"])))
        except (ValueError, KeyError): pass
    out = [[] for _ in paires]
    for k, e in tours.items():
        if len(e) < 800 or min(x[2] for x in e) < 45: continue
        def quand(n): return next((t for p, t, _ in e if p >= n and p < n + 0.02), None)
        for i, (a, b) in enumerate(paires):
            if b < a: continue
            ta, tb = quand(a), quand(b)
            if ta is not None and tb is not None and 0 < tb - ta < 60: out[i].append(tb - ta)
    return out

def partage(libre, mode):
    """(secondes pour « après », secondes pour « avant ») selon le mode."""
    u = max(0.0, libre - MARGE_S)
    if mode == "silence": return 0.0, 0.0
    if mode in ("avant", "course"): return 0.0, (min(u, 3.5) if u >= 2.0 else 0.0)
    if mode == "apres" or mode == "defaut": return (u if u >= NOTE_S else 0.0), 0.0
    if mode == "note": return (NOTE_S if u >= NOTE_S else 0.0), 0.0
    if u >= ANNONCE_S + NOTE_S: return u - ANNONCE_S, ANNONCE_S
    if u >= ANNONCE_S: return 0.0, ANNONCE_S
    return (u if u >= NOTE_S else 0.0), 0.0

def main(circuit, seance=None):
    dc = os.path.join(RACINE, "circuits", circuit)
    ideal = json.load(open(os.path.join(dc, "IDEAL_VIRAGES.json"), encoding="utf-8")); L = ideal["longueur_m"]
    prof = json.load(open(os.path.join(dc, "TOUR_MODELE_IA.json"), encoding="utf-8"))["profil_kmh_500"]
    prof = [p[1] if isinstance(p, (list, tuple)) else p for p in prof]
    vs = ideal["virages"]; paires = [(v["sortie"]["npos"], vs[(i + 1) % len(vs)]["entree"]["npos_freinage"]) for i, v in enumerate(vs)]
    tj = temps_joueur(seance, paires) if seance else [[] for _ in paires]
    remarques = [t for code, b in parlotte.B.items() for cle in ("o", "r") for t in b.get(cle, [])]
    plan = []
    print("%-15s %-15s %6s %8s %7s | par mode : secondes après + avant (caractères maxi après)" % ("après", "avant", "IA", "toi méd.", "toi min"))
    for i, v in enumerate(vs):
        sv = vs[(i + 1) % len(vs)]; ia = temps(prof, L, *paires[i])
        med = statistics.median(tj[i]) if tj[i] else None; mini = min(tj[i]) if tj[i] else None
        base = mini if mini is not None else ia
        modes = {}
        for m in MODES:
            ap, av = partage(base, m); car = int(max(0.0, ap - 0.6) * CAR_S) if ap else 0
            modes[m] = {"apres_s": round(ap, 1), "avant_s": round(av, 1), "apres_caracteres_max": car, "avant_caracteres_max": int(max(0.0, av - 0.4) * CAR_S) if av else 0}
        tete = len("Virage %s, %s, 88." % (v.get("numero"), v.get("dire", v["nom"])))
        car_c = modes["complet"]["apres_caracteres_max"]; car_a = modes["apres"]["apres_caracteres_max"]
        tient_c = sum(1 for t in remarques if tete + 1 + len(t) <= car_c); tient_a = sum(1 for t in remarques if tete + 1 + len(t) <= car_a)
        plan.append({"apres": v["nom"], "avant": sv["nom"], "temps_libre_ia_s": round(ia, 1), "temps_libre_joueur_mediane_s": round(med, 1) if med else None,
                     "temps_libre_joueur_min_s": round(mini, 1) if mini else None, "tours_mesures": len(tj[i]), "modes": modes,
                     "remarques_qui_tiennent": {"complet": "%d/%d" % (tient_c, len(remarques)), "apres": "%d/%d" % (tient_a, len(remarques))}})
        print("%-15s %-15s %5.1fs %7s %7s | complet %.1f+%.1f (%3d car., %3d/%d remarques) | après %.1f (%3d car., %3d/%d) | avant %.1f | note %.1f" % (
            v["nom"], sv["nom"], ia, ("%.1fs" % med) if med else "-", ("%.1fs" % mini) if mini else "-", modes["complet"]["apres_s"], modes["complet"]["avant_s"], car_c, tient_c, len(remarques),
            modes["apres"]["apres_s"], car_a, tient_a, len(remarques), modes["avant"]["avant_s"], modes["note"]["apres_s"]))
    json.dump({"circuit": circuit, "chronometres": {"ia": "tour de l'IA, profil au 1/500", "joueur": os.path.basename(seance) if seance else None},
               "regle": "rythmé sur le pire cas du joueur quand il existe, sinon sur le tour de l'IA", "caracteres_par_seconde": round(CAR_S, 1),
               "durees_s": {"annonce": ANNONCE_S, "note": NOTE_S, "marge": MARGE_S}, "modes": MODES, "plan": plan},
              open(os.path.join(dc, "PLAN_DE_PAROLE.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else "imola", sys.argv[2] if len(sys.argv) > 2 else None)
