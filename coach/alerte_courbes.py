# -*- coding: utf-8 -*-
"L'ALERTE DE COURBE À DANGER, EN ROULANT ."
import json, os
DISTANCES = (500, 400, 300, 200)
LOIN = {d: "Attention, courbe dans %d mètres. Petit coup de frein." % d for d in DISTANCES}
DEJA = {d: "Attention, courbe dans %d mètres. Tu es déjà sorti ici." % d for d in DISTANCES}
FERME, ICI = "Ferme le DRS !", "Attention, tu es déjà sorti ici."
APPRIS = 3
RADAR_M = 800
def toutes(): return list(LOIN.values()) + list(DEJA.values()) + [FERME, ICI]
def duree(t): return (.05 * len(t) + .4 * (t.count(".") + t.count("!")) + .5) / 1.1
class Suivi:
    def __init__(s, dossier, L=None, dur=None):
        s.C = []; s.L = float(L or 0); s.dur = dur or duree; s.p = None; s.dit = {}; s.propres = {}; s.ouvert_dans = {}; s.etat = None
        try: J = json.load(open(os.path.join(dossier, "COURBES_DRS.json"), encoding="utf-8")); s.C = J["courbes"]; s.L = s.L or float(J["longueur_m"])
        except Exception: pass
    def _d(s, a, b): return ((b - a + .5) % 1.0 - .5) * s.L
    def mesure(s, t, npos, v, drs, glisse=0.0):
        """À chaque mesure. Rend une phrase de sécurité, ou None. « etat » : ce que le radar doit montrer, ou None."""
        s.etat = None
        if not s.C or s.L <= 0: return None
        p, s.p = s.p, (t, npos)
        if p is None or t - p[0] > 1.5 or not -5 < s._d(p[1], npos) < 60: s.dit = {}; return None
        out = None; ms = max(v, 30) / 3.6
        for i, c in enumerate(s.C):
            if s._d(p[1], c["npos_fin"]) > 0 >= s._d(npos, c["npos_fin"]):
                k = s.dit.pop(i, {}); s.propres[i] = s.propres.get(i, 0) + 1 if not k.get("glisse") and v > .5 * c["v_ia_debut"] else 0; continue
            d = s._d(npos, c["npos_frein"]); dedans = s._d(npos, c["npos_debut"]) <= 0 < s._d(npos, c["npos_fin"])
            if dedans:
                if glisse >= 1.8: s.dit.setdefault(i, {})["glisse"] = True
                continue
            if not 0 < d < min(RADAR_M, c.get("libre_m", RADAR_M) + 10) or v < 90: continue
            deja = c["genre"] == "sortie" and c.get("sorties") and s.propres.get(i, 0) < APPRIS and v > .7 * c["v_ia_debut"]; danger = drs and c["appui_drs_g"] >= 2.0
            if not (danger or deja or s.dit.get(i)): continue
            if s.etat is None or d < s.etat["frein_m"]: s.etat = {"genre": c["genre"], "virage": c["nom"], "apres": c["apres"], "sens": c["sens"], "frein_m": round(d, 1), "courbe_m": round(s._d(npos, c["npos_debut"]), 1), "vitesse_kmh": round(v), "drs_ouvert": bool(drs), "conseil": "FERME LE DRS" if danger else "DRS FERMÉ" if c["genre"] == "drs" and s.dit.get(i) else "DÉJÀ SORTI ICI"}
            k = s.dit.setdefault(i, {}) if danger or deja else s.dit[i]; r = d / ms
            if danger and s.propres.get(i, 0) < APPRIS or deja:
                T = LOIN if danger else DEJA
                for D in DISTANCES:
                    if not k.get("loin") and D - 25 < d <= D and s.dur(T[D]) + .35 + (1.4 if danger else .3) <= r <= 7.5: k["loin"] = t; out = T[D]; break
            if deja and out is None and not k.get("loin") and s.dur(ICI) + .5 <= r <= 3.3: k["loin"] = t; out = ICI
            if danger and out is None and .5 < r < 1.9 and not k.get("ferme") and t - k.get("loin", -9) > 2.5: k["ferme"] = t; out = FERME
        return out
def publier(etat, chemin=None, _e={"t": 0.0, "vide": True}):
    """Pour le radar : volet\\courbe_danger.json, cinq fois par seconde au plus ; « {} » quand il n'y a rien. Les mêmes noms de champs que prochain_virage.json (virage, frein_m, vitesse_kmh)."""
    import time; t = time.time()
    if etat is None and _e["vide"] or etat is not None and t - _e["t"] < .2: return False
    _e.update(t=t, vide=etat is None); f = chemin or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "volet", "courbe_danger.json")
    try:
        with open(f + ".part", "w", encoding="utf-8") as h: json.dump(dict(etat, t=t, gros=True) if etat else {}, h, ensure_ascii=False)
        os.replace(f + ".part", f); return True
    except OSError: return False
if __name__ == "__main__":
    import sys
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    print("\n".join(toutes()))
