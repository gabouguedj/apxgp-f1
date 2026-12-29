# -*- coding: utf-8 -*-
'LA REGIE DE LA PAROLE .'
import itertools, re

GENRES = {"securite":     (1, 8.0, 0.0, True, True),
          "reponse":      (2, 12.0, 0.3, True, False),
          "scenario":     (3, 45.0, 0.8, False, False),
          "avant":        (4, 4.0, 0.35, False, False),
          "bilan":        (5, 20.0, 0.5, False, False),
          "apres":        (6, 3.0, 0.5, False, False),
          "depart":       (6, 10.0, 0.6, False, False),
          "recompense":   (7, 90.0, 1.0, False, False),
          "rappel":       (8, 40.0, 1.5, False, False),
          "compliment":   (9, 3.0, 0.8, False, False)}
SUJETS = {"trajectoires": "apres", "freinage": "apres", "gaz": "apres", "trajectoires_bien": "compliment", "chronos": "bilan", "info": "reponse", "autre": "reponse", "ers_drs": "rappel", "rappels": "rappel", "depart": "depart"}
MARGE_FREIN_S = 0.3
LATENCE_S = 0.35
APRES_SCENARIO_S = 2.5
POUR_L_ANNONCE_S = 4.5
CONFORT = ("rappel", "recompense", "compliment")
COUPABLES = ("avant", "apres", "bilan", "depart", "recompense", "rappel", "compliment")
def genre(sujet, journal=""):
    if (journal or "").startswith("annonce"): return "avant"
    return SUJETS.get(sujet, sujet if sujet in GENRES else "apres")
GARDE = re.compile(r"valide|[Rr]ecord|Le meilleur|Quel tour")
def plus_courtes(g, texte):
    'Voir CLAUDE.md.'
    if g not in ("avant", "bilan", "apres", "depart"): return []
    B = re.split(r"(?<=[.!]) ", texte); mini = 1
    if g == "bilan": mini = max([i + 1 for i, b in enumerate(B) if i == 0 or GARDE.search(b)])
    out = [" ".join(B[:n]) for n in range(len(B) - 1, mini - 1, -1) if B[n - 1] not in ("Le virage d'avant.", "À revoir.") and not B[n - 1].endswith(" virage.")]
    if g == "avant" and B[0].startswith("Virage suivant, "): c = B[0][16:]; out.append(c[0].upper() + c[1:])
    return out
class Regie:
    def __init__(self, duree):
        self.duree = duree; self.file = []; self.n = itertools.count(); self.libre = 0.0; self.dernier = None; self.fin_scenario = -99.0; self.perdues = []
    def proposer(self, g, texte, t, sujet=None, suite=False, peremption=None):
        """suite=True : replique qui suit la precedente dans une meme scene."""
        p, per, sil, vir, cou = GENRES[g]
        if g in ("avant", "apres", "compliment"):
            for x in [x for x in self.file if x["g"] == g]: self.file.remove(x); self.perdues.append((t, x["g"], x["texte"], "remplacee par une plus fraiche"))
        self.file.append({"g": g, "p": p, "texte": texte, "t": t, "limite": t + (per if peremption is None else peremption), "sil": sil, "vir": vir, "sujet": sujet, "suite": suite, "i": next(self.n), "d": self.duree(texte)})
    retenir = None
    def _coupe(self, g): return GENRES[g][4] or g == "avant" and self.dernier is not None and self.dernier["g"] in CONFORT or (g == "reponse" and self.dernier is not None and self.dernier["g"] in COUPABLES)
    def urgence(self): return any(self._coupe(x["g"]) for x in self.file)
    def prochaine(self, t, avant_frein=None, en_virage=False):
        """La phrase a dire maintenant, ou None. avant_frein : secondes jusqu'au prochain point de freinage (None : inconnu)."""
        for x in [x for x in self.file if t > x["limite"]]: self.file.remove(x); self.perdues.append((t, x["g"], x["texte"], "perimee"))
        if not self.file: return None
        for x in sorted(self.file, key=lambda x: (x["p"], x["i"])):
            coupe = self._coupe(x["g"]) if t < self.libre else GENRES[x["g"]][4]
            if t < self.libre and not coupe: return None
            if not coupe and t < self.libre + (0.15 if x["suite"] else x["sil"]): continue
            if x["g"] in CONFORT + ("apres", "bilan", "depart") and self.retenir is not None and self.retenir(t): continue
            if x["g"] not in ("securite", "reponse", "scenario") and t < self.fin_scenario + APRES_SCENARIO_S: continue
            tient = not en_virage and (avant_frein is None or LATENCE_S + x["d"] + (0.1 if x["g"] == "avant" else MARGE_FREIN_S) <= avant_frein)
            if tient and x["g"] in ("rappel", "recompense") and avant_frein is not None and t < x["limite"] - 15.0 and LATENCE_S + x["d"] + POUR_L_ANNONCE_S > avant_frein: continue
            if not tient and not en_virage and avant_frein is not None:
                for c in plus_courtes(x["g"], x["texte"]):
                    d = self.duree(c)
                    if LATENCE_S + d + (0.1 if x["g"] == "avant" else MARGE_FREIN_S) <= avant_frein: x["entier"] = x["texte"]; x["texte"] = c; x["d"] = d; tient = True; break
            dernier_moment = x["vir"] or (x["g"] == "scenario" and t > x["limite"] - 15.0)
            if not tient and not dernier_moment: continue
            self.file.remove(x); return x
        return None
    def commence(self, x, t, duree=None):
        self.libre = t + LATENCE_S + (x["d"] if duree is None else duree); self.dernier = x
        if x["g"] == "scenario": self.fin_scenario = self.libre
    def finie(self, t):
        self.libre = min(self.libre, t) if t < self.libre else t
        if self.dernier and self.dernier["g"] == "scenario": self.fin_scenario = t
def freinages(coach):
    """[(npos freinage, npos sortie)] a partir de la fiche du circuit ; [] sans fiche."""
    try: return sorted((f["entree"]["npos_freinage"], f["sortie"]["npos"]) for f in coach.fiches)
    except Exception: return []
def contexte(zones, L, npos, vitesse):
    """(secondes avant le prochain freinage, en virage ?). Un virage va du point de freinage a la sortie."""
    if not zones: return None, False
    if any((npos - a) % 1.0 < (b - a) % 1.0 for a, b in zones): return 0.0, True
    return min((a - npos) % 1.0 for a, _ in zones) * L / (max(vitesse, 60.0) / 3.6) * 0.93, False
