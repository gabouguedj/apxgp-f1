# -*- coding: utf-8 -*-
'Coach des DÉPARTS .'
import json, os, time
ICI = os.path.dirname(os.path.abspath(__file__)); DEPARTS = os.path.join(os.path.dirname(ICI), "seances", "DEPARTS.json")
class CoachDepart:
    def __init__(self, circuit):
        self.circuit = circuit; self.arret = None; self.en_cours = None; self.feux = None; self.extinction = None
        self.rappel_dit = False; self.n = 0; self.t_feux = None
    def _meilleur(self):
        try: return json.load(open(DEPARTS, encoding="utf-8")).get(self.circuit, {}).get("meilleur_t200")
        except Exception: return None
    def _noter(self, d):
        try: tout = json.load(open(DEPARTS, encoding="utf-8"))
        except Exception: tout = {}
        c = tout.setdefault(self.circuit, {"departs": []}); c["departs"].append(d)
        if d.get("t200") and (not c.get("meilleur_t200") or d["t200"] < c["meilleur_t200"]): c["meilleur_t200"] = d["t200"]
        with open(DEPARTS + ".part", "w", encoding="utf-8") as o: json.dump(tout, o, ensure_ascii=False, indent=1)
        os.replace(DEPARTS + ".part", DEPARTS)
    def mesure(self, t, vitesse, gaz, patinage, au_stand, feux):
        """Renvoie (sujet, phrase, détail) ou None."""
        out = None
        if feux is not None:
            if self.feux and self.feux > 0 and feux == 0: self.extinction = t
            self.feux = feux
            if feux > 0: self.t_feux = t
        if self.en_cours is None:
            if vitesse < 1 and not au_stand:
                self.arret = self.arret or t
                if not self.rappel_dit and self.feux and self.feux > 0 and t - self.arret > 2:
                    self.rappel_dit = True
                    out = ("rappels", "Départ : régime haut, et le gaz bien progressif. Concentre-toi sur les feux.", {"rappel": True})
            else:
                if self.arret and t - self.arret >= 3 and vitesse >= 1 and not au_stand and self.t_feux and t - self.t_feux < 30:
                    self.t_feux = None
                    self.en_cours = {"t0": t, "d": 0.0, "pat": 0.0, "dern": t, "gaz_t": None, "t100": None, "v100": None, "t200": None, "v200": None}
                self.arret = None
        if self.en_cours is not None:
            e = self.en_cours; dt = max(0.0, t - e["dern"]); e["dern"] = t; e["d"] += vitesse / 3.6 * dt
            if e["gaz_t"] is None and gaz > 0.3: e["gaz_t"] = t
            if t - e["t0"] < 3: e["pat"] = max(e["pat"], patinage)
            if e["t100"] is None and e["d"] >= 100: e["t100"], e["v100"] = t - e["t0"], vitesse
            if e["t200"] is None and e["d"] >= 200:
                e["t200"], e["v200"] = t - e["t0"], vitesse
                out = self._fin(e); self.en_cours = None
            elif t - e["t0"] > 15: self.en_cours = None
        return out
    def _fin(self, e):
        reac = None
        if self.extinction and e["gaz_t"] and 0 <= e["gaz_t"] - self.extinction < 3: reac = round(e["gaz_t"] - self.extinction, 2)
        meilleur = self._meilleur(); note = 100.0; pertes = []
        if e["pat"] > 0.25: p = min(30, 60 * (e["pat"] - 0.25)); note -= p; pertes.append((p, "Trop de patinage. Dose le gaz au départ."))
        if meilleur and e["t200"] > meilleur: p = min(40, 60 * (e["t200"] - meilleur)); note -= p; pertes.append((p, f"Tu perds {str(round(e['t200'] - meilleur, 1)).replace('.', ',')} seconde sur ton meilleur départ."))
        if reac and reac > 0.35: p = min(25, 200 * (reac - 0.35)); note -= p; pertes.append((p, "Réaction lente aux feux."))
        note = int(round(max(20, note))); self.n += 1
        d = {"quand": time.strftime("%Y-%m-%d %H:%M:%S"), "note": note, "reaction_s": reac, "patinage": round(e["pat"], 3),
             "t100": round(e["t100"] or 0, 2), "v100": round(e["v100"] or 0), "t200": round(e["t200"], 2), "v200": round(e["v200"])}
        self._noter(d)
        if pertes: conseil = max(pertes)[1]
        else: conseil = "Départ propre !" if note >= 90 else "Bien."
        phrase = f"Départ, {note}{' !' if note >= 85 else '.'} Deux cents mètres en {e['t200']:.1f} secondes, à {int(e['v200'])}. {conseil}".replace(".", ",", 1) if False else \
                 f"Départ, {note}{' !' if note >= 85 else '.'} Deux cents mètres en {str(round(e['t200'], 1)).replace('.', ',')} secondes, à {int(e['v200'])}. {conseil}"
        return ("depart", phrase, d)
