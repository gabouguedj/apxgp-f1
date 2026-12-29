# -*- coding: utf-8 -*-
"STANDS, DÉGÂTS, ESSENCE, PENDANT QU'IL ROULE ."
import json, os
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
ARRET_S = 30.0
SUR = 1.3
HAUSSE = .01
CHOC_G = 9.0
PERIODE = .2
PHRASES = {"rentre": "Tu perds trop. Rentre ce tour, on répare.", "reste": "On reste en piste.", "essence_2": "Essence pour 2 tours.", "essence_1": "Essence pour un tour."}
def toutes(): return [y for x in PHRASES.values() for y in x.replace(". ", ".|").split("|")]
def _t(b): return b.decode(errors="replace").split("\0")[0].strip() if isinstance(b, bytes) else str(b or "")
def _n(L): return [round(float(x), 4) for x in L]
def photo(g, p):
    """Ce que le jeu publie sur ce sujet, tel quel. Aucun tri : c'est ce qui dira quels champs vivent."""
    e, m, d, i = g.electronics, g.electronics_is_modifiable, g.car_damage, g.pit_info; R = (g.tyre_lf, g.tyre_rf, g.tyre_lr, g.tyre_rr)
    return {"essence": round(float(p.fuel), 3), "usure": _n(p.tyre_wear), "gomme": [_t(g.tyre_lf.tyre_compound_front), _t(g.tyre_lr.tyre_compound_rear)], "pneus_c": _n(p.tyre_core_temperature), "pression": _n(p.wheels_pressure), "pneus_affiches_c": _n(r.tyre_temperature_c for r in R),
            "degats": _n(p.car_damage) + _n(p.suspension_damage) + _n([d.damage_front, d.damage_rear, d.damage_left, d.damage_right, d.damage_center, d.damage_suspension_lf, d.damage_suspension_rf, d.damage_suspension_lr, d.damage_suspension_rr]),
            "arret": [int(i.damage), int(i.fuel), int(i.tyres_lf), int(i.tyres_rf), int(i.tyres_lr), int(i.tyres_rr)], "voie": bool(g.is_in_pit_lane), "place": bool(g.is_in_pit_box), "limiteur": [bool(e.is_pitlimiter_on), int(p.pit_limiter_on), int(g.assists_state.auto_pit_limiter)], "trop_vite": round(float(g.pitspeeding_delta), 2),
            "freins_av": [round(float(p.brake_bias), 4), round(float(e.brake_bias), 4)], "ebb": int(e.ebb_level), "diff": [int(e.diff_power_level), int(e.diff_coast_level)], "mode": [int(e.active_performance_mode), _t(g.performance_mode_name)], "cartes": [int(e.engine_map_level), int(e.ers_deployment_map), round(float(e.ers_recharge_map), 3)],
            "reglable": {"tc": int(m.tc_level), "abs": int(m.abs_level), "ebb": int(m.ebb_level), "freins": float(m.brake_bias), "diff_p": int(m.diff_power_level), "diff_c": int(m.diff_coast_level), "limiteur": bool(m.is_pitlimiter_on)}, "essuie": int(g.instrumentation.wiper_level),
            "reste_ms": int(g.session_state.time_left_ms), "tours_essence": round(float(g.laps_possible_with_fuel), 2)}
def preuves(f=None):
    """Ce qu'un vrai arrêt a déjà changé dans ce jeu : {"degats": vrai si l'un d'eux a baissé, "essence": vrai si elle est remontée}, lu dans le témoin. Un retour au garage ne compte pas : il remet tout à neuf."""
    P = {"degats": False, "essence": False}
    try:
        for l in open(f or os.path.join(A, "sauvegarde", "STANDS.jsonl"), encoding="utf-8"):
            try: x = json.loads(l)
            except ValueError: continue
            if x.get("quoi") != "arret": continue
            a, b = x["avant"], x["apres"]; P["degats"] = P["degats"] or sum(b["degats"]) < sum(a["degats"]) - HAUSSE; P["essence"] = P["essence"] or b["essence"] > a["essence"] + .5
    except OSError: pass
    return P
def milieu(L): L = sorted(L); return L[len(L) // 2]
class Suivi:
    def __init__(s, garder=None, prouve=None):
        s.garder = garder or (lambda x: None); s.prouve = prouve or {"degats": False, "essence": False}; s.t = -9.0; s.p = None; s.repos = s.haut = None; s.tours = []; s.der = None; s.choc = None; s.ess = []; s.dits = set(); s.reste = None; s.arr = None; s.entre = False; s.v = 0.0; s.t_h = s.t_c = -99.0
    def tic(s, t, g, p):
        """Appelé à chaque mesure ; ne travaille que cinq fois par seconde, sauf pour un choc (il dure moins d'un dixième)."""
        c = (p.acc_g[0] ** 2 + p.acc_g[2] ** 2) ** .5
        if t - s.t < PERIODE and c < CHOC_G: return None
        s.t = t; return s.point(t, photo(g, p), p.speed_kmh, c, g.last_laptime_ms, bool(g.is_valid_lap), g.active_cars)
    def point(s, t, x, v, choc_g=0.0, der_ms=0, valide=True, voitures=1):
        """Rend une phrase, ou None."""
        y, s.p = s.p, x; D = sum(x["degats"]); out = None
        v0, s.v = s.v, v
        if y is not None and x["voie"] != y["voie"]: s.entre = x["voie"] and v > 20 and v0 > 20
        if y is None or (x["essence"] > y["essence"] + .5 and not s.entre):
            s.__init__(s.garder, s.prouve); s.t, s.p, s.v = t, x, v; s.repos = s.haut = D; s.der = der_ms; s.valide = valide; s.garder({"quoi": "depart", **x}); return None

        if 0 < x["reste_ms"] < y["reste_ms"] <= x["reste_ms"] + 3000: s.reste = x["reste_ms"] / 1000

        if D > s.haut + HAUSSE:
            if t - s.t_h > 1: s.garder({"quoi": "hausse", "choc_g": round(choc_g, 1), "v": round(v), **x})
            s.haut = D; s.t_h = t; s.choc = s.choc if s.choc and s.choc["n"] == len(s.tours) else {"n": len(s.tours), "attend": True, "avant": s.tours[:]}
        elif choc_g >= CHOC_G and v > 20 and t - s.t_c > 5: s.t_c = t; s.garder({"quoi": "choc", "choc_g": round(choc_g, 1), "v": round(v), "degats": x["degats"]})

        if x["voie"] != y["voie"]: s.garder({"quoi": "voie_entree" if x["voie"] else "voie_sortie", "v": round(v), **x})
        if s.entre and x["voie"] and v < 3 and s.arr is None: s.arr = (t, x)
        elif s.arr and v > 5:
            a = s.arr; s.arr = None
            if t - a[0] >= 1.5:
                s.garder({"quoi": "arret", "duree_s": round(t - a[0], 1), "avant": a[1], "apres": y}); s.haut = sum(y["degats"]); s.choc = None; s.ess = [y["essence"]]
                for k, ok in (("degats", sum(y["degats"]) < sum(a[1]["degats"]) - HAUSSE), ("essence", y["essence"] > a[1]["essence"] + .5)): s.prouve[k] = s.prouve[k] or ok

        if der_ms and der_ms != s.der:
            s.der = der_ms; s.garder({"quoi": "tour", "ms": der_ms, "valide": s.valide, **x}); s.ess = (s.ess + [x["essence"]])[-4:]; out = s._essence()
            if s.choc and s.choc["attend"] and len(s.tours) == s.choc["n"]: s.choc["attend"] = False; s.tours.append(None)
            elif s.valide:
                s.tours.append(der_ms / 1000); out = s._verdict(der_ms / 1000, voitures) or out
        s.valide = valide; return out
    def _essence(s):
        U = [a - b for a, b in zip(s.ess, s.ess[1:]) if a > b]
        if not U: return None
        n = s.ess[-1] / max(U); k = "essence_1" if n < 2 else "essence_2" if n < 3 else None
        if k is None or k in s.dits or (s.reste is not None and s.tours and s.tours[-1] and s.reste / s.tours[-1] < n): return None
        s.dits.add(k); return PHRASES[k]
    def _verdict(s, ms, voitures):
        """Après un choc : rester ou rentrer. En course seulement, et avec au moins deux tours d'avant pour comparer."""
        c = s.choc
        if not c or c["attend"]: return None
        s.choc = None; av = [x for x in c["avant"] if x][-3:]
        if voitures < 2 or len(av) < 2 or s.reste is None: s.garder({"quoi": "verdict", "dit": None, "pourquoi": "seul en piste" if voitures < 2 else "pas assez de tours avant" if len(av) < 2 else "temps restant inconnu"}); return None
        perte = ms - milieu(av); n = s.reste / ms; k = "rentre" if perte * n > ARRET_S * SUR else "reste"; dit = None if k == "rentre" and not s.prouve["degats"] else PHRASES[k]
        s.garder({"quoi": "verdict", "perte_s": round(perte, 2), "tours": round(n, 1), "choix": k, "dit": dit, "pourquoi": None if dit else "aucun arrêt n'a encore réparé la voiture sous nos yeux"}); return dit
if __name__ == "__main__":
    import sys
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if sys.argv[1:] == ["textes"]: print("\n".join(toutes()))
    else: print("prouvé par un vrai arrêt :", preuves())
