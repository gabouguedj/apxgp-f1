# -*- coding: utf-8 -*-
'Premier coach (J-76), chapitre Rookie, UN virage :'
import json, os

SEUIL_PATINAGE = 0.25
RETARD_GAZ = 0.007

class CoachVirage:
    def __init__(self, dossier_circuits, circuit):
        self.actif = False
        d = os.path.join(dossier_circuits, circuit.lower())
        try:
            carte = json.load(open(os.path.join(d, "CARTE.json"), encoding="utf-8"))
            ref = json.load(open(os.path.join(d, "REFERENCE_YADO.json"), encoding="utf-8"))
        except Exception:
            return
        v = {x["nom"]: x for x in carte["virages"] if x.get("nom")}
        r = {x["nom"]: x for x in ref["virages"] if x.get("nom")}
        if "Rivazza 1 [C]" not in v or "Rivazza 2 [C]" not in v or not (r.get("Rivazza 2 [C]") or {}).get("meilleur"):
            return
        self.debut = v["Rivazza 1 [C]"]["npos_corde"]
        self.corde2 = v["Rivazza 2 [C]"]["npos_corde"]
        self.fin = v["Rivazza 2 [C]"]["npos_sortie"] + 0.005
        self.gaz_ref = r["Rivazza 2 [C]"]["meilleur"]["npos_gaz_a_fond"]
        self.actif = True; self._raz()

    def _raz(self):
        self.dedans, self.pat_max, self.npos_gaz = False, 0.0, None

    def mesure(self, npos, gaz, patinage_arriere):
        """Appelé à chaque mesure. Renvoie une phrase à dire (après la sortie), ou None."""
        if not self.actif: return None
        if self.debut <= npos <= self.fin:
            self.dedans = True
            if gaz > 0.3: self.pat_max = max(self.pat_max, patinage_arriere)
            if self.npos_gaz is None and npos >= self.corde2 and gaz >= 0.95: self.npos_gaz = npos
            return None
        if self.dedans and self.fin < npos < self.fin + 0.05:
            phrase = None
            if self.pat_max > SEUIL_PATINAGE:
                phrase = "Rivazza : gaz trop tôt, l'arrière a patiné."
            elif self.npos_gaz is None or self.npos_gaz > self.gaz_ref + RETARD_GAZ:
                phrase = "Rivazza : gaz trop tard, tu peux accélérer plus tôt."
            self.dernier = {"patinage_max": round(self.pat_max, 3), "npos_gaz": self.npos_gaz, "ref": self.gaz_ref, "phrase": phrase}
            self._raz()
            return phrase
        if npos < self.debut - 0.05 or npos > self.fin + 0.05: self._raz()
        return None

if __name__ == "__main__":
    import csv, sys
    c = CoachVirage(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "circuits"), "imola")
    print("coach actif :", c.actif, "zone", getattr(c, "debut", None), "→", getattr(c, "fin", None), "gaz réf", getattr(c, "gaz_ref", None))
    for f in sys.argv[1:]:
        for x in csv.DictReader(open(f, encoding="utf-8")):
            p = c.mesure(float(x["npos"]), float(x["gaz"]), max(float(x["patinage_arg"]), float(x["patinage_ard"])))
            if hasattr(c, "dernier") and c.dernier:
                print(os.path.basename(f), "t", x["t_s"], c.dernier); c.dernier = None
