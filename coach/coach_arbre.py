# -*- coding: utf-8 -*-
'Le coach de virage EN DIRECT :'
import json, os, time
import arbre_virage as AV
import echelle as EC
import sys as _sys; _sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outils")); from dossier_circuit import dossier as _dossier
import chrono_virage as CV_
import specialite as SP
import multi_sujets as MS
import enchainement as EN
import boite as BO
import plein_gaz as PG
import note_chrono as NC, suite_virages as SV
import decouverte_qualif as DQ
import cases as CC, conseils as CS
from parlotte import Parlotte, duree, duree_rafale, reperes, RAFALE
ACCEL_VOIX = 1.0
AVANCE_ANNONCE_S = 6.5
LATENCE_S = 0.35
SILENCE_S = 0.4
SILENCE_P = 0.25
MIN_PAROLE_S = 1.0
APRES_SORTIE_S = 0.3
NOTE_COURSE = 40
COURSE_REPOS = 1
MARGE_FREIN = 0.93

MODES = {
    "sujet":   "un seul sujet, détaillé à fond : les trois phases du virage passé et le virage qui arrive (specialite.py)",
    "phases":  "la note, puis le pire de l'entrée, de la corde et de la sortie, très vite ; avant le virage : le rapport minimal et où l'atteindre (par défaut depuis le 23/12 23:00)",
    "conduite": "comment conduire le virage qui ARRIVE : entrée, corde, sortie, avec quoi corriger ; jamais deux fois la même remarque ; rien après (conduite.py, 27/12)",
    "complet": "annonce avant le virage + note et remarque après",
    "apres":   "seulement le virage qui vient de passer : note et remarque, avec tout le temps libre",
    "avant":   "seulement le virage qui arrive : l'annonce ; la note va au radar",
    "note":    "seulement la note de chaque virage",
    "defaut":  "ne parle que s'il y a un défaut rouge",
    "course":  "en course : un rappel avant le virage seulement pour un gros défaut (feuille sous 40), jamais deux tours de suite au même virage ; rien après",
    "silence": "rien à la voix, tout au radar",
    "lignes":  "les lignes droites seulement : rapports et DRS, avec des bips (lignes_direct.py) ; rien dans les virages",
}
AVANT = ("phases", "sujet", "complet", "avant", "course"); APRES = ("phases", "sujet", "complet", "apres", "note", "defaut")

def _noms(fiches, dossier):
    'Voir CLAUDE.md.'
    try:
        A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); j = lambda *p: json.load(open(os.path.join(A, *p), encoding="utf-8"))
        if not str(j("MODE_ACTIF").get("seance", "")).startswith("HIST_") or j("histoire", "etat_histoire.json").get("fini"): return fiches
        return fiches
    except Exception: return fiches

class CoachArbre:
    def __init__(self, dossier_circuits, circuit, longueur_m=None):
        self.actif = False; self.buf = []; self.prec = None; self.fait = set(); self.dits = set(); self.annonces = set(); self.derniers = {}
        self.finis = []; self.quoi = {}; self.plan = {}; self.tour = 0; self.rappels = {}; self.parle = 0.0; self.d_annonce = 2.6; self.provisoire = {}
        base = circuit.lower().replace(" ", "_")
        noms = sorted(os.listdir(dossier_circuits)) if os.path.isdir(dossier_circuits) else []
        for n in [x for x in (_dossier(circuit, longueur_m, dossier_circuits),) if x] or ([] if longueur_m else [circuit.lower(), base] + [x for x in noms if x.startswith(base + "_")]):
            f = os.path.join(dossier_circuits, n, "IDEAL_VIRAGES.json")
            if not os.path.exists(f): continue
            try: d = json.load(open(f, encoding="utf-8"))
            except Exception: continue
            if longueur_m and abs(d["longueur_m"] - longueur_m) > 0.08 * longueur_m: continue
            self.fiches = d["virages"]; self.L = d["longueur_m"]; self.dossier = os.path.join(dossier_circuits, n); break
        else: return
        try:
            pl = json.load(open(os.path.join(self.dossier, "PLAN_DE_PAROLE.json"), encoding="utf-8")); self.plan = {x["apres"]: x for x in pl["plan"]}; self.d_annonce = pl["durees_s"]["annonce"]
        except Exception: self.plan = {}
        try: self.conseils = json.load(open(os.path.join(self.dossier, "CONSEILS_VIRAGES.json"), encoding="utf-8"))["virages"]
        except Exception: self.conseils = {}
        self.fiches = _noms(self.fiches, self.dossier); self.p = Parlotte(os.path.join(self.dossier, "MEMOIRE_PARLOTTE.json"))
        self.p.dernier_complet = {}; self.sujet = ""
        d_ = os.path.dirname(dossier_circuits); self.sortie = os.path.join(os.path.dirname(d_) if os.path.basename(d_) == "pluie" else d_, "seances", "DERNIER_VIRAGE.json")
        self.actif = bool(self.fiches)
        self.ench = EN.lire(self.dossier); self.de_ench = {n: G for G in self.ench for n in G["virages"]}; self.ench_der = {}; self.ench_faits = set(); self.a_montrer = []; self._sortis = {}; self._z1 = set(); self._libere = False; self._rate = None

    def _suite_utile(self, i, npos, ms, t):
        'Sujets « rapports » et « vitesse » :'
        fi = self.fiches[i]; K = BO.lire(self.dossier).get(fi["nom"])
        if not K: return True
        self._sortis.setdefault(fi["nom"], t)
        S_ = MS.liste(self.sujet); ok = ("vitesse" not in S_ or K["relance_m"] < 50 or BO.relance_finie(npos, self.L, K)) and ("rapports" not in S_ or BO.fini(self.buf, fi, self.L, K))
        return ok or t - self._sortis[fi["nom"]] > 5.0 or self._budget(i, npos, ms, "sujet") - max(0.0, self.parle - t) < (MS.ATTENTE_S if MS.plusieurs(self.sujet) else 3.4)
    def _groupe(self, nom):
        """L'enchaînement où est ce virage, en coaching « trajectoire » ; None sinon."""
        return getattr(self, "de_ench", {}).get(nom) if self.mode() == "sujet" and self.sujet == "trajectoire" else None
    def muet(self, nom):
        """Vrai si ce virage n'a pas son propre panneau : c'est l'enchaînement qui parle pour lui."""
        return self.sans_note() or self._groupe(nom) is not None
    def sans_note(self):
        """Découverte et qualif : ni note ni reproche, à l'écran non plus."""
        return self.mode() in DQ.MODES
    def _avant_txt(self, fi, budget_s=9.0, essentiel=False):
        x = self._avant_txt_(fi, budget_s, essentiel)
        try: return SV.pour_sujet(self, fi, "" if essentiel else x, budget_s) if SV.permis(self) and not self._groupe(fi["nom"]) else x
        except Exception as e: print("suite de virages : erreur", repr(e), flush=True); return x
    def _avant_txt_(self, fi, budget_s=9.0, essentiel=False):
        if MS.plusieurs(self.sujet): return MS.annoncer(self, fi, budget_s, essentiel)
        G = self._groupe(fi["nom"])
        return EN.avant(G, self.ench_der.get(G["nom"]), budget_s, essentiel=essentiel) if G else SP.avant(fi, self.sujet, self.L, self.p.dernier_complet.get(fi["nom"]), budget_s=budget_s, essentiel=essentiel)
    def _court(self, fi): return SV.pour_sujet(self, fi, "", 9.0, True) if SV.permis(self) and not self._groupe(fi["nom"]) else self._court_(fi)
    def _court_(self, fi): G = self._groupe(fi["nom"]); return MS.court(fi, MS.liste(self.sujet), self.L, self.p.dernier_complet.get(fi["nom"])) if MS.plusieurs(self.sujet) else EN.court(G) if G else SP.court(SP.repere(fi, self.sujet, self.L))
    def _fin_ench(self, G, npos, ms, t):
        """La fin d'un enchaînement : tout le passage est noté, corde par corde ; Marco parle, le grand panneau suit."""
        R = EN.analyser(self.buf, G); de = self.fiches[[f["nom"] for f in self.fiches].index(G["virages"][-1])]; i = self.fiches.index(de)
        if not R: return [(None, None, "enchaînement %s : passage incomplet" % G["nom"])]
        av = self.ench_der.get(G["nom"]); self.ench_der[G["nom"]] = R; libre = self._budget(i, npos, ms, "sujet") - max(0.0, self.parle - t); d = R["note"] - av["note"] if av else None
        a = {"nom": G["nom"], "numero": None, "note": R["note"], "couleur": "vert" if R["note"] >= 85 else "vert_pale" if R["note"] >= 70 else "orange" if R["note"] >= 50 else "rouge", "defauts": [], "sujets": {"trace": R["note"]}, "arbre": {}, "specialite": dict(EN.panneau_passe(G, R, av["note"] if av else None), numeros=G["numeros"])}
        self.derniers[G["nom"]] = a; txt = EN.apres(G, R, libre, delta=d) if libre >= 0.5 else None; j = "enchaînement %s %d %s | temps libre %.1f s" % (G["nom"], R["note"], [(None if k is None else k + 1, q["code"], q["valeur"]) for _, k, q in EN.fautes(R)], libre)
        if not txt:
            X_ = EN.fautes(R); self.a_montrer.append(a)
            if X_: self._rate = (G["virages"][-1], self.tour, SP.AVANT_LUI + " " + EN.bref(X_[0][2], X_[0][1]))
            return [(None, None, j + " | pas dit")]
        self.parle = max(t, self.parle) + LATENCE_S + SP.duree(txt) + SILENCE_P; self.quoi[txt] = ("apres", G["nom"]); return [("trajectoires" if EN.fautes(R) else "trajectoires_bien", txt, j)]

    def mode(self):
        """Le mode de coaching choisi (relu au plus toutes les 2 s). Inconnu ou absent : phases."""
        if time.time() - getattr(self, "_mode_lu", 0) > 2.0:
            self._mode_lu = time.time(); self._mode = "phases"
            try:
                import reglages
                try: d_ = json.load(open(reglages.FICHIER, encoding="utf-8"))
                except Exception: d_ = {}
                m = d_.get("mode_coach"); self.sujet = SP.choisi(d_)
                if DQ.choisi(d_): self._mode = DQ.choisi(d_); self.sujet = ""
                elif SP.lignes_droites(d_): self._mode = "lignes"; self.sujet = ""
                elif self.sujet: self._mode = "sujet"
                elif m == "conduite" and not SV.permis(self, aventure=True): self._mode = "phases"
                elif m in MODES and m != "sujet": self._mode = m
            except Exception: pass
        return self._mode

    def _a_annoncer(self, fi, mode="complet"):
        if mode not in AVANT: return False
        if mode == "phases": return bool(fi.get("rapport_corde"))
        if mode == "sujet": return True
        m = self.p.dernier.get(fi["nom"])
        if not m: return False
        pr = self.plan.get(self.fiches[self.fiches.index(fi) - 1]["nom"])
        if pr and not pr["modes"][mode]["avant_s"] and not pr["modes"]["avant"]["avant_s"]: return False
        if mode == "course": return self.tour - self.rappels.get(fi["nom"], -9) > COURSE_REPOS and any(d["couleur"] == "rouge" and (d.get("note") or 0) < NOTE_COURSE for d in m["defauts"])
        return any(d["couleur"] in ("rouge", "orange") for d in m["defauts"])

    def _avant_frein(self, fi, npos, ms):
        """Secondes jusqu'au freinage du virage fi, en comptant que la voiture accélère jusqu'à sa vitesse d'arrivée (« distance / vitesse » donnait jusqu'à 2 s de trop en sortie de virage lent)."""
        if (fi["entree"]["npos_freinage"] - npos) % 1.0 > 0.9: return 0.0
        t = ((fi["entree"]["npos_freinage"] - npos) % 1.0) * self.L / max(ms, (ms + fi["entree"]["vitesse_arrivee_kmh"] / 3.6) / 2)
        try: import tours_ia as TI; ia = TI.temps(self.dossier, npos, fi["entree"]["npos_freinage"])
        except Exception: ia = None
        return t if ia is None else min(t, ia)
    def _budget(self, i, npos, ms, mode):
        """Secondes disponibles pour parler du virage i, d'après le plan de parole (le pire de l'IA et du joueur), moins ce qui est déjà passé."""
        fi = self.fiches[i]; sv = self.fiches[(i + 1) % len(self.fiches)]; annonce = sv["nom"] not in self.annonces and self._a_annoncer(sv, mode)
        d_ = (sv["entree"]["npos_freinage"] - npos) % 1.0; reel = (0.0 if d_ > 0.9 else d_) * self.L / ms * MARGE_FREIN - 0.4
        lg = getattr(self, "ligne_npos", None)
        if lg is not None and i == len(self.fiches) - 1: return min(reel, ((lg - npos) % 1.0) * self.L / ms * MARGE_FREIN - 0.2)
        if mode == "sujet":
            reel = self._avant_frein(sv, npos, ms) - 0.2 - LATENCE_S
            if not annonce: return reel
            x = SP.duree(self._avant_txt(sv, essentiel=True)) + LATENCE_S + SILENCE_P
            if reel - x < (MS.SERRE_S if MS.plusieurs(self.sujet) else 4.0): x = SP.duree(self._court(sv)) + LATENCE_S + SILENCE_P
            return reel - x
        if mode == "phases":
            x = duree_rafale(self.p.rapport_mini(sv, dernier=self.p.dernier.get(sv["nom"]))) if annonce else 0.0; reel = self._avant_frein(sv, npos, ms) - 0.2
            if annonce and reel - x - 2 * LATENCE_S - SILENCE_P < 4.0: x = duree_rafale(self.p.rapport_mini(sv))
            if annonce and reel - x - 2 * LATENCE_S - SILENCE_P < 1.5: x = min(x, duree_rafale("Troisième à la corde."))
            return reel - LATENCE_S - (x + LATENCE_S + SILENCE_P if annonce else 0.0)
        pl = self.plan.get(fi["nom"])
        if not pl: return reel - (self.d_annonce + LATENCE_S + SILENCE_S if annonce else 0.0)
        a, b = pl["temps_libre_ia_s"], pl.get("temps_libre_joueur_min_s"); base = b or a; m = "apres" if mode == "note" or not annonce else mode
        prevu = pl["modes"][m]["apres_s"] - (base - min(base, a)) - max(0.0, (npos - fi["sortie"]["npos"]) * self.L / ms)
        return min(prevu, reel - LATENCE_S - (self.d_annonce + LATENCE_S + SILENCE_S if annonce and prevu > 0 and pl["modes"]["complet"]["avant_s"] else 0.0))

    def _attend_reproche(self, i):
        """Tout activé : vrai si l'annonce du virage i doit laisser passer un reproche resté muet au tour d'avant (celui du virage d'avant, ou celui d'encore avant)."""
        M = getattr(self, "_muets", {}); a, b = self.fiches[i - 1]["nom"], self.fiches[i - 2]["nom"]; r = self._rate; return M.get(a, 0) >= 1 or bool(r and r[0] == b and M.get(b, 0) >= 2)
    def _parler_phases(self, i, npos, ms, t, a, libre):
        '« Tout activé », à la sortie du virage i :'
        import multi_sujets as MS, voix_pocket as VO
        M = self.__dict__.setdefault("_muets", {}); nom = a["nom"]; av = self.fiches[i - 1]["nom"]; sv = self.fiches[(i + 1) % len(self.fiches)]["nom"]; r = self._rate; self._rate = None; du = duree_rafale; pris = self.parle > t
        vrai = lambda x: min(x, (x + .2 + LATENCE_S) * MS.SURETE - .3 - LATENCE_S) - (.3 if pris else 0.0)
        retard = r[2] if r and r[0] == av and r[1] in (self.tour, self.tour - (i == 0)) else None; pire = self.p.pires(a); mo = min(pire, key=lambda m: pire[m][0]) if pire else None
        court = "%s, %s." % ({"entree": "Entrée", "corde": "Corde", "sortie": "Sortie"}[mo], RAFALE[pire[mo][1]]) if mo else ""; libre = vrai(libre); tout = libre
        if sv not in self.annonces: self.annonces.add(sv); tout = vrai(self._budget(i, npos, ms, "phases") - max(0.0, self.parle - t)); self.annonces.discard(sv)
        txt = self.p.rafale(a, budget_s=libre) if libre >= .5 else ""; txt = txt if txt and du(txt) <= libre else ""; dit = bool(mo) and "," in txt; dette, sienne = (M.get(av, 0) - 1 if retard else 0), (M.get(nom, 0) if mo else 0)
        if mo and not dit and sienne >= 1 and sienne >= dette and du(court) <= tout: txt = court; dit = True
        if retard and du((txt + " " + retard).strip()) <= libre: txt = (txt + " " + retard).strip(); M[av] = 0
        elif retard and dette >= 1 and (not dit or dette > sienne) and du(retard) <= tout: txt = retard; dit = False; M[av] = 0
        if mo: M[nom] = 0 if dit else M.get(nom, 0) + 1
        V = self.__dict__.setdefault("_a_dire", {}); V.pop(nom, None)
        for k in [k for k, z in V.items() if not M.get(k) or self.tour - z[0] > (i == 0)]: V.pop(k)
        for k, (_, z) in sorted(V.items(), key=lambda q: -M.get(q[0], 0)):
            x = (txt + " " + z).strip()
            if M.get(k, 0) >= 2 and k != av and VO.duree_collee(z) is not None and du(x) <= libre: txt = x; M[k] = 0; V.pop(k); break
        if mo and not dit: V[nom] = (self.tour, "%s. %s" % (self.fiches[i].get("dire", nom), court))
        if mo and not dit: self._rate = (nom, self.tour, SP.AVANT_LUI + " " + court)
        return txt or None
    def _noter(self, fi):
        """L'arbre du virage avec les mesures reçues jusqu'ici, ou (None, raison)."""
        z0, z1 = fi["zone"]; ech = [x for x in self.buf if z0 <= x["npos"] <= z1]
        if len(ech) < 20 or ech[0]["npos"] > z0 + EC.part(0.01, self.L) or min(x["v"] for x in ech) < 40: return None, None
        try: a = AV.analyser(self.buf, fi, self.L)
        except Exception as e: return None, "arbre : erreur %r" % (e,)
        if a:
            try: a["chrono"] = CV_.chrono(self.buf, fi, self.L, self.dossier)
            except Exception: a["chrono"] = None
        if a: a["defauts"] = [d for d in a["defauts"] if not (d.get("unite") == "m" and abs(d.get("valeur") or 0) > {"frein_tot": 150, "leve_tot": 150, "gaz_tard": 150, "roue_libre": 250}.get(d.get("code"), 60))]
        if a and any(d["code"] == "arrivee_lente" for d in a["defauts"]):
            av_ = [x["v"] for x in self.buf if ech[0]["t"] - 25 < x["t"] <= ech[0]["t"]]
            if av_ and min(av_) < 50: a["defauts"] = [d for d in a["defauts"] if d["code"] != "arrivee_lente"]
        import courbes as CO
        if a:
            try:
                import place_piste as PP
                k = CO.lire(self.dossier).get(fi["nom"]); PP.noter(a, PP.ecarts(self.buf, fi, self.L, k) if k else None, k and k["marques"])
                if k: a["courbe_v"] = CO.joueur(self.buf, fi, self.L, "vitesse")
            except Exception: a["sujets"]["trace"] = a["sujets"].get("trajectoire")
            try: k = CO.lire(self.dossier).get(fi["nom"]); k and CO.noter_gaz(a, CO.joueur(self.buf, fi, self.L, "gaz"), k["gaz"], k["marques"])
            except Exception: pass
            try:
                import tours_ia as TI; sv = self.fiches[(self.fiches.index(fi) + 1) % len(self.fiches)]; PG.corriger(a, self.buf, fi, self.L, self.dossier, (BO.lire(self.dossier).get(fi["nom"]) or {}).get("pousse"), TI.temps(self.dossier, self.buf[-1]["npos"], sv["entree"]["npos_freinage"]) or 0.0)
            except Exception as e: print("plein gaz : erreur", repr(e), flush=True)
        if a:
            try:
                kb = BO.lire(self.dossier).get(fi["nom"]); kb and (BO.noter(a, self.buf, fi, self.L, kb), BO.noter_vitesse(a, self.buf, fi, self.L, kb))
            except Exception: pass
        if a and self.mode() == "sujet" and MS.plusieurs(self.sujet):
            try: a["specialite"] = MS.passe(self, fi, a)
            except Exception: a["specialite"] = None
        elif a and self.mode() == "sujet":
            try:
                k = CO.lire(self.dossier).get(fi["nom"]) or {}; av = self.p.dernier_complet.get(fi["nom"]); a["specialite"] = SP.panneau_passe(a, self.sujet, CO.joueur(self.buf, fi, self.L, self.sujet), k.get(CO.CANAL[self.sujet]), k.get("marques"), av["sujets"].get(SP.SUJETS[self.sujet][0]) if av else None)
                kb = BO.lire(self.dossier).get(fi["nom"]) if self.sujet in ("rapports", "vitesse") else None
                if kb: c_ = "r" if self.sujet == "rapports" else "v"; a["specialite"].update(toi=BO.courbe(self.buf, fi, self.L, kb, c_), ia=kb["rapport" if c_ == "r" else "v"], marques=kb["marques"])
                if self.sujet == "trajectoire" and k.get("x"): a["specialite"]["plan"] = [[u, v] for u, v in zip(k["x"], k["z"])]
            except Exception as e: a["specialite"] = None
        if a:
            try: NC.noter(a, self.buf, fi, self.L, self.dossier, partiel=True)
            except Exception as e: print("note chrono : erreur", repr(e), flush=True)
        return a, None
    def attendu(self, npos):
        """Où il doit être sur la carte à cet avancement (ligne de l'IA) : sert à reconnaître sa voiture parmi les autres."""
        if not hasattr(self, "_ligne"):
            try: self._ligne = [(p[1], p[2]) for p in json.load(open(os.path.join(self.dossier, "TOUR_MODELE_IA.json"), encoding="utf-8"))["trajectoire"]]
            except Exception: self._ligne = []
        return self._ligne[int(npos * len(self._ligne)) % len(self._ligne)] if self._ligne else None
    def a_venir_sujet(self, fi):
        """Pour le panneau de droite, en coaching spécialisé ; None sinon."""
        if self.mode() != "sujet": return None
        if MS.plusieurs(self.sujet):
            c = (self.sujet, fi["nom"], id(self.p.dernier_complet.get(fi["nom"])))
            if getattr(self, "_avs", (None,))[0] != c: self._avs = (c, MS.arrive(self, fi))
            return self._avs[1]
        import courbes as CO
        G = self._groupe(fi["nom"])
        if G:
            R = self.ench_der.get(G["nom"]); c = ("enchainement", G["nom"], id(R))
            if getattr(self, "_avs", (None,))[0] != c: self._avs = (c, dict(EN.panneau_arrive(G, R), titre_panneau=G["nom"], numeros=G["numeros"]))
            return self._avs[1]
        d = self.p.dernier_complet.get(fi["nom"]); c = (self.sujet, fi["nom"], id(d))
        if getattr(self, "_avs", (None,))[0] != c:
            q = SP.panneau_arrive(fi, self.sujet, self.L, d, CO.lire(self.dossier).get(fi["nom"])); kb = BO.lire(self.dossier).get(fi["nom"]) if self.sujet in ("rapports", "vitesse") else None
            if kb: q.update(ia=kb["rapport" if self.sujet == "rapports" else "v"], marques=kb["marques"])
            self._avs = (c, q)
        return self._avs[1]

    def _revenu(self, npos):
        'Voir CLAUDE.md.'
        ici = {f["nom"] for f in self.fiches if f["zone"][1] > npos}; self.buf = []; self.ench_faits.clear(); self._rate = None; self._libere = False
        for S in (self.fait, self.dits, self.annonces, self._z1): S -= ici
        for n in ici: self._sortis.pop(n, None); self.provisoire.pop(n, None)
    def mesure(self, npos, vitesse, gaz, frein, volant, rapport, regime, patinage, t=None, ton="pro", xz=None):
        t = time.time() if t is None else t; ev = []
        if self.buf and t - self.buf[-1]["t"] > 1.0: d_ = t - self.buf[-1]["t"] - .05; [e.update(t=e["t"] + d_) for e in self.buf]
        if self.prec is not None and EC.part(.03, self.L) < self.prec - npos <= .5: self._revenu(npos)
        if self.prec is not None:
            if npos < self.prec - 0.5: deja = self._libere and self.fiches[0]["nom"] in self.annonces; self._libere = False; self.buf = []; self.fait.clear(); self.dits.clear(); self.annonces.clear(); deja and self.annonces.add(self.fiches[0]["nom"]); self.ench_faits.clear(); self._sortis.clear(); self._z1.clear(); self.tour += 1
            elif npos < self.prec - EC.part(0.002, self.L) or npos > self.prec + EC.part(0.05, self.L): self.buf = []
        prec = self.prec if self.prec is not None else npos; self.prec = npos
        self.buf.append({"npos": npos, "v": vitesse, "gaz": gaz, "frein": frein, "volant": volant, "rapport": rapport, "regime": regime, "pat": patinage, "t": t, "x": xz[0] if xz else None, "z": xz[1] if xz else None})
        if EC.long(self.L) and len(self.buf) > 4000: del self.buf[:2000]
        if vitesse < 1 and len(self.buf) > 400 and self.buf[-400]["v"] < 1: del self.buf[-2]
        elif len(self.buf) > 12000: del self.buf[:4000]
        ms = max(vitesse, 60.0) / 3.6; mode = self.mode(); ev += PG.arret(self, vitesse, t, APRES)
        if not self._libere and npos > self.fiches[-1]["corde"]["npos"] > .5: self._libere = True; self.annonces.discard(self.fiches[0]["nom"])
        for G in (self.ench if mode == "sujet" and self.sujet == "trajectoire" else []):
            if G["nom"] not in self.ench_faits and prec < G["fin"] <= npos: self.ench_faits.add(G["nom"]); ev += self._fin_ench(G, npos, ms, t)
        if getattr(self, "hors", None): self.annonces |= self.hors; self.dits |= self.hors
        serie = None
        if SV.actif(self, mode) or mode == "conduite":
            serie = self.__dict__.setdefault("_suites", {}).get(mode == "conduite")
            if serie is None: serie = self._suites[mode == "conduite"] = __import__("conduite").Conduite(self) if mode == "conduite" else SV.Suite(self)
            self._suite = serie
        for i, fi in enumerate(self.fiches):
            nom = fi["nom"]; z1 = fi["zone"][1]; nf = fi["entree"]["npos_freinage"]; G = self._groupe(nom)
            if G and nom != G["virages"][0]: self.annonces.add(nom)
            if serie is None and nom not in self.annonces and (nom not in self.fait or i == 0 and self._libere) and t >= self.parle:
                dt = ((nf - npos) % 1.0) * self.L / ms * MARGE_FREIN
                av = AVANCE_ANNONCE_S; bref = 3.2
                if mode == "sujet" and 0 < dt < 25: av = max(av, SP.duree(self._avant_txt(fi, 99)) + LATENCE_S + 1.2); bref = SP.duree(self._court(fi)) + LATENCE_S + 0.8
                if mode in ("phases", "sujet") and 0 < dt <= av * 1.6:
                    dt = self._avant_frein(fi, npos, ms); c0 = self.fiches[i - 1]["corde"]["npos"]
                    if (npos - c0) % 1.0 > (nf - c0) % 1.0: dt = 99.0
                    pr = self.fiches[i - 1]; f0_ = pr["entree"]["npos_freinage"]
                    if (npos - f0_) % 1.0 < (pr["sortie"]["npos"] - f0_) % 1.0: dt = 99.0
                    gp = self._groupe(pr["nom"])
                    if gp and gp["nom"] not in self.ench_faits and dt < 90 and (npos - c0) % 1.0 < (gp["fin"] - c0) % 1.0: dt = 99.0
                    if dt < 90 and mode == "sujet" and MS.attend_la_suite(self.sujet) and pr["nom"] in self._sortis and pr["nom"] not in self.dits and dt > bref + 1.5: dt = 99.0
                    if dt < 90 and (dt > bref or mode == "phases" and self._attend_reproche(i)) and not gp and pr["nom"] not in self.dits and (npos - c0) % 1.0 < (pr["sortie"]["npos"] + APRES_SORTIE_S * ms / self.L + EC.part(0.002, self.L) - c0) % 1.0: dt = 99.0
                if 0 < dt <= av:
                    self.annonces.add(nom)
                    if self._a_annoncer(fi, mode):
                        self.p.rep = reperes(fi, self.L); cj = ""
                        if mode == "phases": txt = self.p.rapport_mini(fi, budget_s=dt - 0.1 - LATENCE_S, dernier=self.p.dernier.get(nom)); txt, cj = CS.annonce(self, fi, txt, dt - 0.1 - LATENCE_S)
                        elif mode == "sujet": txt = self._avant_txt(fi, min(6.5, dt - 0.5 - LATENCE_S))
                        else: txt = self.p.avant(fi, max_points=1, seuil_couleurs=("rouge",) if mode == "course" else ("rouge", "orange"), note_max=NOTE_COURSE if mode == "course" else None, budget_s=(dt - 0.1 - LATENCE_S) * ACCEL_VOIX)
                        if txt:
                            self.rappels[nom] = self.tour; self.parle = t + LATENCE_S + (duree_rafale(txt) + SILENCE_P if mode == "phases" else SP.duree(txt) + SILENCE_P if mode == "sujet" else duree(txt) / ACCEL_VOIX + SILENCE_S)
                            self.quoi[txt] = ("avant", nom); ev.append(("trajectoires", txt, "annonce %s à %.1f s du freinage%s" % (nom, dt, cj)))
                    elif mode == "complet" and nom not in self.derniers and nom not in self.p.dernier:
                        for x in self.conseils.get(nom, {}).get("conseils", []):
                            txt = "%s : %s" % (fi.get("dire", nom), x[0].lower() + x[1:])
                            if duree(txt) <= dt - 0.1 - LATENCE_S: self.parle = t + LATENCE_S + duree(txt) + SILENCE_S; self.quoi[txt] = ("avant", nom); ev.append(("trajectoires", txt, "conseil %s" % nom)); break
            declic = min(z1, fi["sortie"]["npos"] + (0.0 if serie is not None or mode == "decouverte" or mode == "phases" and self._attend_reproche((i + 1) % len(self.fiches)) else APRES_SORTIE_S) * ms / self.L)
            lent = mode == "sujet" and MS.attend_la_suite(self.sujet)
            if (nom not in self.dits and lent and (nom in self._sortis or declic <= npos < declic + EC.part(0.01, self.L)) and self._suite_utile(i, npos, ms, t)) or (not lent and nom not in self.dits and nom not in self.fait and declic <= npos < declic + EC.part(0.01, self.L)):
                self.dits.add(nom); a, err = self._noter(fi); self.p.rep = reperes(fi, self.L)
                if err: ev.append((None, None, err))
                if a:
                    self.derniers[nom] = a; self.provisoire[nom] = self.tour; libre = self._budget(i, npos, ms, mode) - max(0.0, self.parle - t)
                    journal = "%s %d (%s) défauts %s | temps libre %.1f s | mode %s" % (nom, a["note"], a["couleur"], [d["code"] for d in a["defauts"][:3]], libre, mode)
                    rouge = any(d["couleur"] == "rouge" for d in a["defauts"]); txt = None
                    if serie is not None: serie.note(i, t); x_ = a.get("temps") or {}; self.a_montrer += [] if self.sans_note() else [a]; ev.append((None, None, journal + " | chrono %s" % {k_: x_.get(k_) for k_ in ("ecart", "par_phase", "arrivee_s", "cause")})); continue
                    if not (libre < (0.5 if mode in ("phases", "sujet") else MIN_PAROLE_S) or mode not in APRES or (mode == "defaut" and not rouge)):
                        du = duree_rafale if mode == "phases" else SP.duree if mode == "sujet" else duree
                        if mode == "phases": pass
                        elif G: txt = None
                        elif mode == "sujet" and MS.plusieurs(self.sujet):
                            pass
                        elif mode == "sujet":
                            txt = SP.apres(a, self.sujet, budget_s=libre); r_ = self._rate if self._rate and self._rate[0] == self.fiches[i - 1]["nom"] and self._rate[1] == self.tour else None
                            if txt and r_ and SP.duree(txt + " " + r_[2]) <= libre: txt += " " + r_[2]; self._rate = None
                        elif mode == "note": txt = self.p.tete(a); txt = txt if duree(txt) <= libre * ACCEL_VOIX else self.p.tete(a, court=True)
                        else: txt = self.p.apres(a, budget_s=libre * ACCEL_VOIX, ton=ton, max_remarques=1)
                        if not txt or du(txt) > libre * ACCEL_VOIX: txt = None
                    if mode == "phases": du = duree_rafale; txt = PG.parler(self, i, a, libre, lambda: self._parler_phases(i, npos, ms, t, a, libre))
                    if mode == "decouverte": du = SP.duree; txt = DQ.alerte(self, fi, a, npos, ms * 3.6, t)
                    if mode == "sujet" and MS.plusieurs(self.sujet):
                        du = SP.duree; txt = MS.parler(self, i, npos, ms, t, a, libre)
                    elif mode == "sujet" and not G and not txt:
                        X_ = [(d_["note"], mo_, d_) for mo_, d_ in SP.fautes(a, self.sujet).items() if d_]; e_ = SP.eclair(*min(X_, key=lambda z: z[0])[1:]) if X_ else None
                        if e_: self._rate = (nom, self.tour, SP.AVANT_LUI + " " + e_)
                    if txt is None: ev.append((None, None, journal + " | pas dit"))
                    else: self.parle = max(t, self.parle) + LATENCE_S + du(txt) / ACCEL_VOIX + (SILENCE_P if mode in ("phases", "sujet") else SILENCE_S); self.quoi[txt] = ("apres", nom); ev.append(("trajectoires" if a["defauts"] else "trajectoires_bien", txt, journal))
            if prec < z1 <= npos: self._z1.add(nom)
            if nom not in self.fait and nom in self._z1 and not (lent and nom in self._sortis and nom not in self.dits):
                self.fait.add(nom); a, err = self._noter(fi)
                if not a and self.derniers.get(nom) is not None and self.provisoire.get(nom) == self.tour: a = self.derniers[nom]
                if not a: continue
                self.derniers[nom] = a; self.finis.append(a); CS.noter(self, a); mode == "decouverte" and DQ.noter(self, a); self.p.memoriser(a); self.p.dernier_complet[nom] = a
                try:
                    tmp = self.sortie + ".part"; json.dump(a, open(tmp, "w", encoding="utf-8"), ensure_ascii=False); os.replace(tmp, self.sortie)
                except Exception: pass
        if serie is not None:
            try: ev += serie.mesure(npos, vitesse, t, mode == "decouverte")
            except Exception as e: print("suite de virages : erreur", repr(e), flush=True)
        elif mode == "decouverte": ev += DQ.mesure(self, npos, vitesse, t)
        if mode == "qualif": return CC.trier(ev, self) + DQ.suite(self, npos, vitesse, t)
        return CC.trier(ev, self)
