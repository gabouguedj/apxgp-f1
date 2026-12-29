# -*- coding: utf-8 -*-
'CE QUI SE PASSE HORS DES VIRAGES :'
import os
import alerte_courbes as AC, incidents as IN, notes_lignes as NL, checkup as CK
_E = {"cle": None, "a": None, "i": None, "l": None, "c": None, "pannes": set()}
MUETS = ("silence", "qualif", "note", "avant"); AVEC_RAPPEL = ("phases", "complet", "lignes")
DEJA_DIT = ("patine", "Volant droit d'abord")
def _sur(nom, f, *a, **k):
    try: return f(*a, **k)
    except Exception as e:
        if nom not in _E["pannes"]: _E["pannes"].add(nom); print("hors des virages, panne (%s) : %r" % (nom, e), flush=True)
        return None
def preparer(dossier, L, fiches):
    """Neuf à chaque circuit ; ce qu'il a déjà fait dans la partie est gardé tant que le circuit ne change pas."""
    cle = (dossier, round(float(L or 0)))
    if _E["cle"] != cle:
        sec = dossier if os.path.exists(os.path.join(dossier, "COURBES_DRS.json")) else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "circuits", os.path.basename(dossier))
        _E.update(cle=cle, a=_sur("courbes", AC.Suivi, sec, L), i=_sur("incidents", IN.Suivi, dossier, L, fiches), l=_sur("lignes", NL.Suivi, dossier, L), c=CK.Suivi(L), attend=None); TOUR.clear()
TOUR = []
def vider():
    """Les faits du tour qui vient de finir ; repart de zéro."""
    q = TOUR[:]; TOUR.clear(); return q
def controle(g, p, voie, garder):
    """Le contrôle de la voiture, à la ligne."""
    r = _E["c"].mesure(g.npos, p.speed_kmh, list(p.tyre_core_temperature), list(p.brake_temp), float(p.water_temp), float(g.fuel_liter_current_quantity), IN.degats(g), voie, {"plaquettes": [round(float(x), 4) for x in p.pad_life], "disques": [round(float(x), 4) for x in p.disc_life], "pneus": [round(float(x), 4) for x in p.tyre_wear]})
    if r: CK.publier(r); garder("CHECKUPS.jsonl", {k: x for k, x in r.items() if k != "t"})
    return r
def tic(t, g, p, coach, avant_frein, en_virage, xz=("", ""), dernier=None, duree=None, lecon=False, garder=None):
    preparer(coach.dossier, coach.L, coach.fiches); out = []; garder_ = garder or (lambda nom, x: None); garder = lambda nom, x: (TOUR.append((nom, x)), garder_(nom, x)); drs = bool(g.electronics.is_drs_open) or p.drs > 0; v = p.speed_kmh; mode = str(_sur("mode", coach.mode) or "phases").split(":")[0]; voie = bool(g.is_in_pit_lane) or bool(g.is_in_pit_box); a, i, l = _E["a"], _E["i"], _E["l"]
    if a is not None:
        x = None if voie else _sur("courbes", a.mesure, t, g.npos, v, drs, max(p.wheel_slip[2], p.wheel_slip[3])); _sur("radar", AC.publier, None if voie else a.etat)
        if x: out.append(("securite", x, "danger", 1.5))
    if i is not None:
        for r in _sur("incidents", IN.tic, i, t, g, p, xz) or []: garder("INCIDENTS.jsonl", r); _E["c"].glisses += r.get("quoi") in ("derapage", "patinage", "tete", "sortie")
        q = None if mode in MUETS and not i.rouge else _sur("incidents, voix", i.a_dire, t, avant_frein, en_virage, duree)
        if q and q[0] == IN.STAND: out.append(("securite", q[0], "danger", 20.0))
        elif q and mode not in MUETS and not ("Volant droit d'abord" in q[0] and dernier and any(m in dernier.get("texte", "") for m in DEJA_DIT)): out.append(("bilan", q[0], "trajectoires", 4.0))
    if l is not None and not voie:
        b = _sur("lignes", l.mesure, t, g.npos, v, p.gas, p.brake, p.gear - 1, p.rpms, bool(g.is_drs_available), drs, g.kers_current_perc, g.kers_charge_perc)
        if b:
            garder("NOTES_LIGNES.jsonl", b); _sur("vignette", NL.publier, b)
            if mode == "lignes" and not lecon and NL.phrase(b): out.append(("apres", NL.phrase(b), "lignes", 18.0))
        if mode in AVEC_RAPPEL and not lecon and not out:
            x = _sur("rappel", l.rappel, t, avant_frein, duree, en_virage)
            if x: out.append(("rappel", x, "lignes", 4.0))
    r = _sur("contrôle", controle, g, p, voie, garder_)
    if r and mode not in MUETS and not lecon:
        if r["dit"] == CK.STAND: out.append(("securite", r["dit"], "danger", 20.0))
        else: _E["attend"] = (t + 5.0, r["dit"])
    if _E.get("attend") and t >= _E["attend"][0]: out.append(("bilan", _E["attend"][1], "controle", 45.0)); _E["attend"] = None
    return out
def radar(a_l_ecran, v):
    """La bulle de droite et son radar, « exactement comme si c'était un virage » : vrai si elle montre la courbe au lieu du virage qui arrive."""
    e = getattr(_E["a"], "etat", None)
    if not e or e["conseil"] != "FERME LE DRS": return False
    a_l_ecran.prochain(None, "Ferme le DRS", e["frein_m"], None, None, {"note": None, "defauts": [{"code": "courbe_drs", "moment": "entree"}]}, v, True); return True
def note_les_lignes(): return bool(_E["l"] is not None and _E["l"].X)
def pas_si_rouge(x):
    """« On reste en piste. » ne se dit pas quand un côté est rouge : les deux phrases se contrediraient."""
    return None if x == "On reste en piste." and _E["i"] is not None and _E["i"].rouge else x
def toutes(): return AC.toutes() + IN.toutes() + NL.toutes() + CK.toutes()
if __name__ == "__main__":
    import json, sys
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if sys.argv[1:] == ["textes"]: print(json.dumps({"marco": sorted(set(y for x in toutes() for y in x.replace(". ", ".|").replace("! ", "!|").split("|")))}, ensure_ascii=False, indent=1))
