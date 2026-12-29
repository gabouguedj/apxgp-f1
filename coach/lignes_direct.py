# -*- coding: utf-8 -*-
'LES LIGNES DROITES, EN ROULANT .'
import json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
BON = 12800
TOT, TARD = 12300, 13250
K_RAPPORT = 2.8e-8
REACTION_S = .20
FREIN_AIR = .36
MINI_S = 3.0
DRS_TARD_S = .7
NOTE_PAR_S = 300
PHRASES = {"rapport_tard": "Tu montes trop tard. Monte au bip.", "rapport_tot": "Tu montes trop tôt. Attends le bip.", "drs_oublie": "Tu as oublié le DRS.", "drs_tard": "DRS ouvert trop tard.", "bien": "Rien à corriger."}
INTRO = "On travaille les lignes droites. Un bip : monte le rapport. Deux bips : ouvre le DRS."
def toutes(): return ["Ligne droite."] + [y for x in PHRASES.values() for y in x.replace(". ", ".|").split("|")] + INTRO.replace(". ", ".|").split("|") + ["Je coupe les bips."]
def _js(*q):
    try: return json.load(open(os.path.join(A, *q), encoding="utf-8"))
    except Exception: return {}
class Lignes:
    """mesure(t, npos, v_kmh, gaz 0-1, rapport affiché, régime, DRS permis, DRS ouvert) -> None, ou le bilan de la ligne droite qui vient de finir."""
    def __init__(self):
        M_ = _js("analyseur", "MOTEUR.json"); m = M_.get("montees") or {}; self.air = float((M_.get("carte") or {}).get("air") or 0.0016); self.ideal = {int(k): v for k, v in m.items()}; self.force = _js("analyseur", "DRS.json").get("force") or 0.0; self.l = None; self.prec = None; self.regimes = []
    def mesure(self, t, npos, v, gaz, rapport, regime, permis, ouvert):
        if rapport < 1: rapport = self.prec[1] if self.prec else 0
        p, self.prec = self.prec, (t, rapport, regime); dt = min(.2, t - p[0]) if p else 0.0; self.regimes = (self.regimes + [regime])[-4:]
        plein = gaz > .95 and v > 60; l = self.l
        if plein and l is None and rapport >= 1: self.l = l = {"t0": t, "npos": npos, "v0": v, "leve": None, "passages": [], "permis_s": 0.0, "ouvert_s": 0.0, "attente_s": 0.0, "manque": 0.0, "drs_perdu_s": 0.0, "vmax": v}
        if l is None: return None
        if not plein:
            l["leve"] = l["leve"] or t
            if t - l["leve"] < .12: return None
            self.l = None; l["duree_s"] = round(l["leve"] - l["t0"], 2); return self._bilan(l) if l["duree_s"] >= MINI_S else None
        l["leve"] = None; l["vmax"] = max(l["vmax"], v); ms = v / 3.6
        if p and rapport > p[1] >= 1 and p[1] >= 2: l["passages"].append((p[1], max(self.regimes[:-1] or [p[2]])))
        if permis or ouvert: l["permis_s"] += dt
        if ouvert: l["ouvert_s"] += dt
        elif permis:
            if not l["ouvert_s"]: l["attente_s"] += dt
            if l["attente_s"] > REACTION_S: l["manque"] += self.force * ms * ms * dt
        l["manque"] -= l["manque"] * FREIN_AIR * dt; l["drs_perdu_s"] += l["manque"] / max(ms, 15) * dt; return None
    def _bilan(self, l):
        ra = [(g, r, r - self.ideal.get(g, 12600)) for g, r in l["passages"]]; pr = sum(K_RAPPORT * max(0, abs(e) - 200) ** 2 for _, _, e in ra); pd = l["drs_perdu_s"]; F = []
        tard = [r for _, r, _ in ra if r > TARD]; tot = [r for _, r, _ in ra if r < TOT]
        if pd > .015 and not l["ouvert_s"]: F.append((pd, "drs_oublie"))
        elif pd > .015 and l["attente_s"] > DRS_TARD_S: F.append((pd, "drs_tard"))
        if pr <= .015: pass
        elif tard and len(tard) >= len(tot): F.append((pr, "rapport_tard"))
        elif tot: F.append((pr, "rapport_tot"))
        F.sort(reverse=True); n = int(round(max(0, 100 - NOTE_PAR_S * (pr + pd))))
        return {"npos": round(l["npos"], 4), "duree_s": l["duree_s"], "v_max": round(l["vmax"]), "passages": [[g, round(r)] for g, r in l["passages"]], "drs_permis_s": round(l["permis_s"], 2), "drs_ouvert_s": round(l["ouvert_s"], 2), "perdu_rapports_s": round(pr, 3), "perdu_drs_s": round(pd, 3), "note": n, "fautes": [c for _, c in F]}
def phrase(b):
    """« Ligne droite. 62. Tu as oublié le DRS. Tu montes trop tard. Monte au bip. » : la note, puis les fautes, la plus chère d'abord."""
    return " ".join(["Ligne droite.", "%d." % b["note"]] + [PHRASES[c] for c in b["fautes"]] if b["fautes"] else ["Ligne droite.", "%d." % b["note"], PHRASES["bien"]])
class Bips:
    """Quand sonner. mesure(…) -> None, « monte » ou « drs ». Un seul bip par rapport ; le DRS sonne une fois par ouverture permise."""
    def __init__(self): self.g = None; self.dit = False; self.h = []; self.drs = None; self.drs_dit = False
    def mesure(self, t, v, gaz, rapport, regime, permis, ouvert):
        if rapport < 1: return None
        if rapport != self.g: self.g = rapport; self.dit = False; self.h = []
        self.h = [x for x in self.h if t - x[0] < .25] + [(t, regime)]; plein = gaz > .95 and v > 60
        if not permis or ouvert: self.drs = None; self.drs_dit = self.drs_dit and permis
        elif plein and self.drs is None: self.drs = t
        elif not plein: self.drs = None
        if plein and not self.dit and 1 <= rapport <= 7 and len(self.h) > 2 and self.h[-1][0] - self.h[0][0] > .04:
            pente = max(0.0, (self.h[-1][1] - self.h[0][1]) / (self.h[-1][0] - self.h[0][0]))
            if regime + pente * REACTION_S >= BON: self.dit = True; return "monte"
        if self.drs and not self.drs_dit and t - self.drs > .05: self.drs_dit = True; return "drs"
def actif():
    """Le mode « lignes » est-il choisi pour cette partie ?"""
    sys.path.insert(0, ICI) if ICI not in sys.path else None; import specialite as SP; return SP.lignes_droites()
def fabriquer_sons(vol=.35):
    """Deux petits sons, à un volume donné (0 à 1) ; réécrits seulement quand le volume change."""
    import math, struct, wave; D = os.path.join(ICI, "sons_bips"); os.makedirs(D, exist_ok=True); o = {}
    for nom, notes in (("monte", ((1760, .07),)), ("drs", ((880, .07), (0, .05), (1175, .09))), ("frein", ((440, .16),)), ("gaz", ((1320, .05), (0, .04), (1320, .05)))):
        f = os.path.join(D, "%s_%02d.wav" % (nom, round(vol * 20))); o[nom] = f
        if os.path.exists(f): continue
        e = []
        for hz, d in notes: n = int(44100 * d); e += [int(32767 * vol * min(1, i / 200, (n - i) / 400) * math.sin(2 * math.pi * hz * i / 44100)) if hz else 0 for i in range(n)]
        with wave.open(f, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(struct.pack("<%dh" % len(e), *e))
    return o
def bips():
    import ctypes, subprocess, winsound; k = ctypes.WinDLL("kernel32"); k.CreateMutexW(None, False, "Atelier_ACE_bips")
    if k.GetLastError() == 183: return
    sys.path.insert(0, ICI); from lecteur_telemetrie import lire_bloc; from structures_acevo import Physique, Graphiques; import reglages as RG
    from jeu_vivant import ouvert
    import lecons as LE; B = Bips(); lecon = (0, None); lu = vu = 0.0; oui = False; jeu_vu = time.time(); S = fabriquer_sons()
    while True:
        t = time.time()
        if t - vu > 10:
            vu = t
            if ouvert(): jeu_vu = t
            elif t - jeu_vu > 180: return
        if t - lu > 2:
            lu = t
            try: oui = actif(); r = RG.lire(); S = fabriquer_sons(max(.05, min(.6, .35 * float(r.get("volume", 100)) / 100)))
            except Exception: oui = False
            try:
                if LE.en_cours() != lecon: lecon = LE.en_cours(); B = LE.Bips(*lecon) if lecon[0] else Bips()
            except Exception: lecon = (0, None); B = Bips()
        if not oui: time.sleep(.5); continue
        p = lire_bloc("Local\\acevo_pmf_physics", Physique); g = lire_bloc("Local\\acevo_pmf_graphics", Graphiques)
        if p is not None and g is not None and g.status:
            q = B.mesure(t, p.speed_kmh, p.gas, p.gear - 1, p.rpms, bool(g.is_drs_available), bool(g.electronics.is_drs_open) or p.drs > 0, **({"npos": g.npos} if lecon[0] else {}))
            if q: winsound.PlaySound(S[q], winsound.SND_FILENAME | winsound.SND_ASYNC)
        time.sleep(.01)
if __name__ == "__main__":
    if sys.argv[1:] == ["bips"]: bips()
    elif sys.argv[1:] == ["son"]: print(fabriquer_sons())
