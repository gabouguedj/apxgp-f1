# -*- coding: utf-8 -*-
"L'ÉCOLE DE MARCO :"
import json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
if ICI not in sys.path: sys.path.insert(0, ICI)
import lignes_direct as LD
CIRCUIT = "red_bull_ring"
SUITE = 3

DRS_PART = .75
REG_PART = 1 / 3
RECHARGE = .05
POUSSEE = .90
FREIN_M = (-12, 15)
FREIN_FORT = .80
CORDE_KMH = 15
FOND_M = 25
GAZ_M = 10
PATINE = .6
STAND_KMH, STAND_MARGE = 60, 2.5
STAND_LENT = 50
SORTIE_KMH, SORTIE_S = 120, 2.4
ARRET_MINI_S = 1.5
REGLE_MINI = .005
VERROU = {9: 85}
DEPART_M, DEPART_S = 100, 5.2
REACTION_S = .25
FREIN_BIP_M = 5
METRES = (10, 15, 20, 25, 30, 40, 50, 60, 80)

LECONS = [
 {"n": 1, "cle": "drs", "titre": "Le DRS", "court": "Ouvrir l'aile en ligne droite", "minutes": 4, "genre": "ligne", "bips": ("drs",),
  "avant": ["Le DRS, c'est l'aile arrière qui s'ouvre.", "Elle freine moins, tu vas plus vite.", "C'est une palette, derrière ton volant.", "Deux bips : appuie une fois.", "Au frein, elle se ferme toute seule.", "On travaille la ligne droite après le virage un."],
  "faire": "Après le virage 1, dès les deux bips, ouvre le DRS et garde le pied au plancher.",
  "preuve": "Ouvert moins de 0,7 seconde après le bip, et gardé jusqu'au freinage.",
  "signal": "Deux bips : le DRS est permis", "bouton": "La palette du DRS, derrière le volant. Gauche ou droite : je ne sais pas encore laquelle.",
  "souffle": "Écoute les deux bips. Un appui sur la palette, et tu la lâches."},
 {"n": 2, "cle": "rapports", "titre": "Monter les rapports", "court": "Au bip, pas après", "minutes": 4, "genre": "ligne", "bips": ("monte",),
  "avant": ["Tu montes tes rapports trop tard.", "Ton moteur pousse le plus fort vers douze mille six cents tours.", "Après, il fait du bruit, mais il pousse moins.", "Un bip : monte tout de suite.", "On travaille la ligne droite après le virage trois."],
  "faire": "Après le virage 3, monte chaque rapport au bip, sans attendre.",
  "preuve": "Les rapports montés entre 12 300 et 13 250 tours, sur toute la ligne droite.",
  "signal": "Un bip : monte le rapport", "bouton": "Palette des vitesses, comme d'habitude.",
  "souffle": "Garde le doigt sur la palette. Le bip et le doigt, en même temps."},
 {"n": 3, "cle": "batterie", "titre": "La batterie", "court": "La remplir, puis s'en servir", "minutes": 5, "genre": "batterie", "bips": (),
  "avant": ["Ta batterie pousse toute seule, pied au plancher.", "Elle se vide au-dessus de deux cents.", "Elle se remplit quand tu accélères doucement, en dessous de cent quatre-vingts.", "Au frein, elle ne se remplit pas.", "Roule tranquille du virage quatre au dernier virage.", "Puis à fond dans la ligne droite."],
  "faire": "Du virage 4 au dernier virage : sous 180, un peu de gaz tout le temps. Puis à fond dans la ligne droite des stands.",
  "preuve": "5 points de batterie gagnés, puis une poussée électrique complète en ligne droite.",
  "signal": "Aucun bip", "bouton": "Aucun bouton. Le bouton de dépassement et la molette de batterie : je ne sais pas encore s'ils marchent dans ce jeu.",
  "souffle": "Plus doucement. Reste en dessous de cent quatre-vingts, avec toujours un peu de gaz."},
 {"n": 4, "cle": "freinage", "titre": "Freiner plus tard", "court": "Gagner dix mètres, puis dix", "minutes": 4, "genre": "frein", "bips": ("frein",),
  "avant": ["Tu freines trop tôt.", "Au virage trois, c'est vingt mètres de perdus.", "Un bip grave : freine, fort, d'un coup.", "Puis relâche doucement en tournant.", "La piste monte, elle t'aide à t'arrêter."],
  "faire": "Au virage 3, reste à fond jusqu'au bip grave, puis écrase la pédale.",
  "preuve": "Freinage au plus 12 mètres avant celui de l'IA, pédale à 80 % au moins, et la voiture reste sur la piste.",
  "signal": "Un bip grave : freine", "bouton": "La pédale de frein, rien d'autre.",
  "souffle": "Avance de cinq mètres à chaque tour, pas plus. Et regarde la corde, pas le bord."},
 {"n": 5, "cle": "gaz", "titre": "Remettre les gaz", "court": "Dès la corde", "minutes": 4, "genre": "gaz", "bips": ("gaz",),
  "avant": ["Au virage quatre, tu es à fond cinquante mètres trop tard.", "Deux petits bips à la corde : remets les gaz.", "Un filet d'abord.", "Puis tu ouvres le volant, et tu montes jusqu'à fond.", "Une seule montée, sans relâcher."],
  "faire": "Au virage 4, un filet de gaz dès la corde, puis à fond sans relâcher.",
  "preuve": "À fond moins de 90 mètres après la corde. L'IA met 63 mètres, toi environ 120.",
  "signal": "Deux petits bips aigus : la corde", "bouton": "La pédale de droite, rien d'autre.",
  "souffle": "Entre un peu moins vite. Tu seras à fond plus tôt, et c'est ça qui compte."},
 {"n": 6, "cle": "stands", "titre": "Les stands", "court": "Rentrer, traverser, repartir", "minutes": 6, "genre": "stands", "bips": (),
  "avant": ["Dans les stands, c'est soixante, pas plus.", "Le limiteur tient la vitesse, mais c'est toi qui freines avant la ligne.", "Traverse sans t'arrêter.", "À la sortie, monte les gaz sans faire patiner."],
  "faire": "Trois traversées de la voie des stands, sans t'arrêter.",
  "preuve": "60 dans toute la voie, jamais au ralenti, puis 120 en moins de 2,4 secondes, sans patiner.",
  "signal": "Aucun bip", "bouton": "Le limiteur s'enclenche tout seul.",
  "souffle": "Freine plus tôt que tu crois. Une fois dans la voie, il n'y a plus rien à gagner."},
 {"n": 7, "cle": "depart", "titre": "Le départ", "court": "Partir franchement", "minutes": 3, "genre": "depart", "bips": ("monte",),
  "avant": ["Quand tu y vas franchement, tu fais cent mètres en cinq secondes.", "Quand tu hésites, il t'en faut sept.", "Arrête-toi au début d'une ligne droite, sur le côté.", "Compte jusqu'à trois, puis pied au plancher, et tu ne relâches pas.", "Monte au bip."],
  "faire": "Arrêt complet au début d'une ligne droite, deux secondes, puis départ pied au plancher.",
  "preuve": "Cent mètres en 5,2 secondes ou moins.",
  "signal": "Un bip : monte le rapport", "bouton": "Aucun. Ta réaction aux feux, on la verra en course : ici, il n'y a pas de feux.",
  "souffle": "Le pied droit, d'un seul coup, jusqu'au fond. Le reste, la voiture s'en occupe."},
 {"n": 8, "cle": "arret", "titre": "L'arrêt au stand", "court": "S'arrêter à sa place, repartir", "minutes": 7, "genre": "stands", "bips": (),
  "avant": ["Dans les stands, c'est soixante, pas plus.", "Vise ta place de loin, et arrête-toi du premier coup.", "Ne recule jamais.", "Compte jusqu'à trois, puis repars.", "À la sortie, monte les gaz sans faire patiner.", "Un arrêt coûte au moins vingt secondes.", "On ne rentre que si rester dehors coûte plus cher."],
  "faire": "Rentre, arrête-toi à ta place, compte jusqu'à trois, et repars. Trois fois.",
  "preuve": "Arrêté à ta place du premier coup, puis 120 en moins de 2,4 secondes après la sortie, sans patiner.",
  "signal": "Aucun bip", "bouton": "La page des stands du jeu n'a pas encore de bouton. Pour les pneus et les réparations, il en faut un.",
  "souffle": "Freine plus tôt que tu crois. Regarde ta place, pas le mur.",
  "etapes": {"titre": "L'arrêt en 6 étapes", "lignes": [
   ["Quand rentrer", "Quand rester dehors coûte plus cher : la pluie, la casse, l'essence. Ici, un arrêt coûte au moins 20 secondes, d'après mon calcul, plus le travail."],
   ["Choisir avant", "Pneus, essence, réparations : un tour avant, en ligne droite, sur la page des stands du jeu. Nous ne l'avons encore jamais essayée."],
   ["La ligne", "Sois à 60 avant la ligne. Le limiteur tient la vitesse, il ne freine pas pour toi."],
   ["Ta place", "Roule droit, arrête-toi du premier coup, frein tenu."],
   ["Réparer ou pas", "Tu perds 2 secondes par tour, il reste 5 tours : 10 secondes. L'arrêt en coûte 20. Tu restes dehors."],
   ["Repartir", "Un filet de gaz jusqu'à la ligne, puis franchement. Des pneus neufs partent à 70 degrés : il faut un tour pour les chauffer."]]}},
 {"n": 9, "cle": "reglage", "titre": "Les freins au volant", "court": "Un réglage avant un virage", "minutes": 4, "genre": "reglage", "bips": (),
  "avant": ["Les pros règlent leurs freins avant certains virages.", "Vers l'avant, la voiture freine droit.", "Vers l'arrière, elle tourne mieux.", "Avant le virage trois, règle vers l'arrière.", "Avant le virage quatre, remets vers l'avant.", "Toujours en ligne droite, jamais en freinant.", "Ça rapporte quelques centièmes, pas plus."],
  "faire": "Deux gestes par tour, volant droit : freins vers l'arrière avant le virage 3, vers l'avant avant le virage 4.",
  "preuve": "Les deux réglages faits en ligne droite, dans le bon sens, un demi-point au moins.",
  "signal": "Aucun bip", "bouton": "La molette BB : la répartition des freins. Le bon sens, on le verra au premier essai.",
  "souffle": "Un seul geste à la fois. Si tu rates l'endroit, laisse tomber ce tour-là.",
  "etapes": {"titre": "Virage par virage", "lignes": [
   ["Virage 3", "Avant : freins vers l'arrière. C'est le plus lent, 80 à la corde : la voiture doit tourner."],
   ["Virage 4", "Avant : freins vers l'avant. Tu freines fort en descente, l'arrière devient léger."],
   ["Virages 6, 7, 9 et 10", "Ne touche à rien. Ça va vite, garde les deux mains sur le volant."],
   ["Virage 1", "Rien non plus : le réglage du virage 4 lui va bien."],
   ["Différentiel et batterie", "Pas virage par virage. Le différentiel se règle au garage, la batterie avec le mode de la voiture."],
   ["Ce que ça rapporte", "6 centièmes par tour au mieux, d'après mon calcul. Tes gaz trop tardifs te coûtent des secondes : d'abord eux."]]}}]
PAR_N = {l["n"]: l for l in LECONS}

FAUTES = {"drs_oublie": "Tu as oublié le DRS.", "drs_tard": "DRS ouvert trop tard.", "drs_referme": "Tu as refermé le DRS trop tôt.",
 "rapport_tard": "Tu montes trop tard. Monte au bip.", "rapport_tot": "Tu montes trop tôt. Attends le bip.",
 "batterie_vite": "Trop vite, la batterie s'est vidée.", "batterie_peu": "Pas assez de gaz pour la remplir.", "batterie_pas_a_fond": "La batterie est là. Va à fond dans la ligne droite.",
 "frein_tot": "Tu freines {m} mètres trop tôt.", "frein_tard": "Tu freines {m} mètres trop tard.", "frein_mou": "Bon endroit, mais appuie plus fort.", "corde_trop_vite": "Tu arrives trop vite à la corde.", "sorti": "Tu es sorti de la piste.",
 "gaz_tard": "Tu remets les gaz {m} mètres trop tard.", "plein_tard": "Tu es à fond {m} mètres trop tard.", "gaz_hesitant": "Tu as relâché les gaz.", "patinage": "L'arrière a patiné. Plus doux au début.",
 "stand_vite": "Trop vite dans les stands. Soixante, pas plus.", "stand_lent": "Trop lent dans les stands. Reste à soixante.", "stand_sortie": "Sortie trop lente. Pars plus franchement.", "stand_oublie": "Tu ne t'es pas arrêté.", "stand_place": "Tu t'es arrêté à côté de ta place.",
 "reglage_rien": "Tu n'as rien changé.", "reglage_envers": "C'est l'inverse. Tourne la molette de l'autre côté.", "reglage_virage": "Tu as réglé en plein virage. Attends la ligne droite.",
 "depart_doux": "Trop timide. Pied au plancher.", "depart_patine": "Les roues ont patiné. Monte le rapport plus tôt.", "depart_leve": "Tu as relâché. Garde le pied au plancher.", "depart_lent": "Presque. Pars plus franchement."}
VIDES = {"drs_interdit": "Le jeu n'ouvre pas le DRS en ce moment.", "batterie_pleine": "Ta batterie est pleine. Fais un tour à fond, puis on commence.", "stand_arret": "Tu t'es arrêté. Celle-là ne compte pas.", "stand_muet": "Le jeu ne me dit pas où est ta place."}
BRAVO = {1: "C'est ça. Un sur trois.", 2: "Encore. Deux sur trois.", 3: "Trois de suite. Leçon apprise !"}; APRES = "C'est ça."
REPRISE = "On souffle."
def _coupe(t): return t.replace("! ", "!|").replace("? ", "?|").replace(". ", ".|").split("|")
def toutes():
    """Tous les bouts à fabriquer d'avance pour la voix de Marco, sans doublon."""
    T = ["Red Bull Ring."] + ["Leçon %d." % l["n"] for l in LECONS] + [x for l in LECONS for x in l["avant"] + [l["souffle"]]] + list(BRAVO.values()) + [APRES, REPRISE] + list(VIDES.values()) + [f.replace("{m}", str(m)) for f in FAUTES.values() for m in (METRES if "{m}" in f else (0,))]
    vu = set(); return [y for x in T for y in _coupe(x) if y and not (y in vu or vu.add(y))]
def accroche(n): return "Leçon %d. " % n + " ".join(PAR_N[n]["avant"])
def duree_dite(t):
    """Secondes à dire : la même estimation que specialite.duree quand les sons n'existent pas encore."""
    B = _coupe(t); return sum(.058 * len(b) + .35 for b in B)

def _js(*q):
    try: return json.load(open(os.path.join(A, *q), encoding="utf-8"))
    except Exception: return {}
DROITES = {"red_bull_ring": {"drs": 1, "rapports": 3, "lent": (4, 10), "frein": 3, "gaz": 4, "reglage": (3, 4)}, "imola": {"drs": 18, "rapports": 7, "lent": (7, 18), "frein": 17, "gaz": 18, "reglage": (7, 9)}}
def dans(n, z): return (n - z[0]) % 1.0 < z[1] - z[0]
class Lieu:
    """Les endroits d'un circuit, en position sur le tour (npos)."""
    place_vue = False
    def __init__(self, circuit):
        I = _js("circuits", circuit, "IDEAL_VIRAGES.json"); self.circuit = circuit; self.L = I["longueur_m"]; self.V = I["virages"]; self.D = DROITES[circuit]; self.dc = _js("circuits", circuit, "COURBES_IA.json")
    def rang(self, num): return next(i for i, f in enumerate(self.V) if f["numero"] == num)
    def virage(self, cle): return self.V[self.rang(self.D[cle])]
    def ligne(self, num):
        """La ligne droite qui suit un virage : de sa corde au freinage du virage d'après."""
        i = self.rang(num); a = self.V[i]["corde"]["npos"]; b = self.V[(i + 1) % len(self.V)]["entree"]["npos_freinage"]; return (a, b if b > a else b + 1)
    def lent(self): a, b = self.D["lent"]; return (self.V[self.rang(a)]["corde"]["npos"], self.V[self.rang(b)]["corde"]["npos"])
    def droites(self, mini_m=600):
        """Les lignes droites d'au moins 600 m entre deux virages : de quoi s'arrêter, puis faire 100 m."""
        Z = [self.ligne(f["numero"]) for f in self.V]; return [z for z in Z if (z[1] - z[0]) * self.L >= mini_m]
    def fond_ia(self, f):
        """À combien de mètres de la corde l'IA est de nouveau à fond (courbe tous les 5 m)."""
        k = self.dc.get(f["nom"]) or {}; c = (k.get("marques") or {}).get("corde"); G = k.get("gaz") or []
        return next(((j - c) * 5 for j in range(int(c), len(G)) if G[j] > .9), None) if c is not None else None
    def ecart(self, npos, ref): return ((npos - ref + .5) % 1.0 - .5) * self.L
    def points(self, cle):
        """Ce que la page colorie sur le tracé : [début, fin]."""
        g = PAR_N[next(l["n"] for l in LECONS if l["cle"] == cle)]["genre"]
        if g == "ligne": return [list(self.ligne(self.D[cle]))]
        if cle == "batterie": return [list(self.lent())]
        if cle == "freinage": f = self.virage("frein"); return [[f["entree"]["npos_freinage"] - 60 / self.L, f["corde"]["npos"]]]
        if cle == "gaz": f = self.virage("gaz"); return [[f["corde"]["npos"] - 15 / self.L, f["corde"]["npos"] + 110 / self.L]]
        if cle == "reglage": return [list(self.ligne(self.V[self.rang(n) - 1]["numero"])) for n in self.D["reglage"]]
        if cle in ("stands", "arret"): z = self.ligne(self.V[-1]["numero"]); return [[z[0] + .02, z[1] - .015]]
        return [list(z) for z in self.droites()]

class M:
    """Une mesure de l'enregistreur. voie : dans la voie des stands (None : on ne sait pas) ; poussee : part de la poussée électrique ; place : arrêté à sa place ; limiteur : allumé ; repart : part du freinage à l'avant."""
    __slots__ = ("t", "npos", "v", "gaz", "frein", "rapport", "regime", "permis", "ouvert", "patinage", "charge", "poussee", "valide", "voie", "place", "limiteur", "repart")
    def __init__(self, *a):
        self.place = self.limiteur = self.repart = None
        for k, v in zip(self.__slots__, a): setattr(self, k, v)
class DeLigne:
    """Le DRS et les rapports : lignes_direct.Lignes mesure la ligne droite, on ne garde que celle de la leçon."""
    def __init__(self, lieu, cle): self.z = lieu.ligne(lieu.D[cle]); self.cle = cle; self.S = LD.Lignes()
    def mesure(self, x):
        b = self.S.mesure(x.t, x.npos, x.v, x.gaz, x.rapport, x.regime, x.permis, x.ouvert)
        if not b or not dans(b["npos"], (self.z[0], self.z[0] + .6 * (self.z[1] - self.z[0]))): return None
        if self.cle == "drs":
            d = {"permis_s": b["drs_permis_s"], "ouvert_s": b["drs_ouvert_s"]}
            if b["drs_permis_s"] < 1.5: return (None, "drs_interdit", None, d)
            c = next((f for f in b["fautes"] if f.startswith("drs")), None) or ("drs_referme" if b["drs_ouvert_s"] < DRS_PART * b["drs_permis_s"] else None); return (c is None, c, None, d)
        P = b["passages"]; d = {"passages": P}
        if len(P) < 2: return None
        ta, to = [r for _, r in P if r > LD.TARD], [r for _, r in P if r < LD.TOT]; pire = max(ta or [0]); c = "rapport_tard" if len(ta) > len(P) * REG_PART and len(ta) >= len(to) else "rapport_tot" if len(to) > len(P) * REG_PART else None
        return (c is None, c, pire or None, d)
class Batterie:
    """Un morceau tranquille qui la remplit, puis la ligne droite où elle pousse."""
    def __init__(self, lieu, cle): self.z = lieu.lent(); self.d = lieu.ligne(lieu.V[-1]["numero"]); self.a = None; self.p = []; self.vm = 0.0; self.plein = 0.0; self.t = None
    def mesure(self, x):
        dt = min(.2, x.t - self.t) if self.t is not None else 0.0; self.t = x.t
        if x.charge is None: return None
        if dans(x.npos, self.z):
            if self.a is None and (x.npos - self.z[0]) % 1.0 < .02: self.a = x.charge; self.vm = 0.0; self.p = []; self.plein = 0.0
            self.vm = max(self.vm, x.v); self.fin = x.charge; return None
        if self.a is None: return None
        if dans(x.npos, self.d):
            if x.gaz > .95 and x.v > 200: self.plein += dt; self.p.append(x.poussee or 0.0)
            if self.plein < 2.0: return None
        gain = self.fin - self.a; q = sorted(self.p)[len(self.p) // 2] if self.p else None; d = {"gain": round(gain, 3), "poussee": q, "v_max": round(self.vm)}; a, self.a = self.a, None
        if a > .95: return (None, "batterie_pleine", None, d)
        if gain < RECHARGE: return (False, "batterie_vite" if self.vm > 200 else "batterie_peu", round(gain * 100), d)
        return (True, None, round(gain * 100), d) if self.plein >= 2.0 and q >= POUSSEE else (False, "batterie_pas_a_fond", None, d)
class Frein:
    def __init__(self, lieu, cle):
        self.f = lieu.virage("frein"); self.e = lieu.ecart; self.ref = self.f["entree"]["npos_freinage"]; self.vi = self.f["entree"]["vitesse_arrivee_kmh"]; self.vc = self.f["corde"]["vitesse_kmh"]; self.fin = self.e(self.f["sortie"]["npos"], self.ref); self.c = self.e(self.f["corde"]["npos"], self.ref); self.a = None
    def mesure(self, x):
        m = self.e(x.npos, self.ref); a = self.a
        if a is None:
            if -300 < m < -150 and x.v > .6 * self.vi: self.a = {"p": None, "t": 0, "max": 0.0, "v": 999.0, "valide": x.valide, "sorti": False}
            return None
        if a["valide"] and not x.valide: a["sorti"] = True
        if x.frein > .15 and a["p"] is None and m < self.c: a["p"], a["t"] = m, x.t
        if a["p"] is not None and x.t - a["t"] < 1.0: a["max"] = max(a["max"], x.frein)
        if abs(m - self.c) < 25: a["v"] = min(a["v"], x.v)
        if -300 < m < self.fin and x.v > 25: return None
        self.a = None; p = a["p"]; v = a["v"] if a["v"] < 999 else None; d = {"frein_m": None if p is None else round(p), "pedale": round(a["max"], 2), "v_corde": v and round(v), "v_corde_ia": round(self.vc)}
        if v is None or p is None: return (False, "sorti" if a["sorti"] else "corde_trop_vite", None, d) if m >= -300 and (p is None and v or a["sorti"]) else None
        c = "sorti" if a["sorti"] or x.v <= 25 else "frein_tot" if p < FREIN_M[0] else "frein_tard" if p > FREIN_M[1] else "corde_trop_vite" if v > self.vc + CORDE_KMH else "frein_mou" if a["max"] < FREIN_FORT else None
        return (c is None, c, abs(round(p)), d)
class Gaz:
    def __init__(self, lieu, cle): self.f = lieu.virage("gaz"); self.e = lieu.ecart; self.ref = self.f["corde"]["npos"]; self.ia = lieu.fond_ia(self.f) or 55.0; self.a = None; self.prec = None
    def mesure(self, x):
        m = self.e(x.npos, self.ref); a = self.a; pr, self.prec = self.prec, m
        if a is None:
            if pr is not None and pr < -25 <= m < 0 and x.v > 40: self.a = {"g": None, "h": 0.0, "chute": 0.0, "pat": 0.0, "valide": x.valide, "sorti": False}
            return None
        if a["valide"] and not x.valide: a["sorti"] = True
        a["g"] = m if a["g"] is None and x.gaz > .2 else a["g"]; a["h"] = max(a["h"], x.gaz); a["chute"] = max(a["chute"], a["h"] - x.gaz); a["pat"] = max(a["pat"], x.patinage or 0.0); fond = m > 0 and x.gaz > .9
        if not fond and -30 < m < 150 and x.v > 25: return None
        self.a = None; d = {"gaz_m": a["g"] and round(a["g"]), "fond_m": round(m) if fond else None, "fond_ia_m": round(self.ia), "patinage": round(a["pat"], 2)}; tard = m - self.ia
        if a["sorti"] or x.v <= 25: return (False, "sorti", None, d)
        if fond and tard <= FOND_M: return (True, None, round(m), d)
        if a["pat"] > PATINE: return (False, "patinage", None, d)
        if a["chute"] > .25: return (False, "gaz_hesitant", None, d)
        if a["g"] is None or a["g"] > GAZ_M: return (False, "gaz_tard", round(a["g"] if a["g"] is not None else m), d)
        return (False, "plein_tard", round(tard), d)
class Stands:
    'Une traversée (leçon 6) ou un arrêt complet (leçon 8) :'
    def __init__(self, lieu, cle): self.lieu = lieu; self.complet = cle == "arret"; self.a = None; self.avant = None
    def mesure(self, x):
        if x.place: self.lieu.place_vue = True
        if x.voie is None: return None
        av, self.avant = self.avant, x.voie; sous = x.v <= STAND_KMH + STAND_MARGE
        if x.voie and av is False and x.v > 30: self.a = {"der": x.t, "s": 0.0, "d": 0.0, "haut": 0.0, "haut_s": 0.0, "vmax": 0.0, "fin": None, "vite": False, "lim": None, "arret": 0.0, "bien": False, "pat": 0.0, "s120": None, "rate": False}
        a = self.a
        if a is None: return None
        dt = max(0.0, min(.2, x.t - a["der"])); a["der"] = x.t
        if x.limiteur:
            a["lim"] = a["lim"] or x.t
            if x.t - a["lim"] > 1.0 and not sous: a["vite"] = True
        if x.voie and sous:
            if a["fin"] is not None and a["haut"] > STAND_KMH + 10: a["vite"] = True; a["vmax"] = max(a["vmax"], a["haut"])
            a["fin"] = x.t; a["haut"] = a["pat"] = 0.0; a["s120"] = None; a["rate"] = False; a["s"] += dt; a["d"] += x.v / 3.6 * dt; a["vmax"] = max(a["vmax"], x.v)
            if x.v < 3: a["arret"] += dt; a["bien"] = a["bien"] or bool(x.place)
            return None
        if a["fin"] is None:
            if x.voie: a["haut_s"] += dt; a["haut"] = max(a["haut"], x.v) if a["haut_s"] > 1 else 0.0; return None
            self.a = None; return (False, "stand_vite", round(a["haut"]), {"v_max": round(a["haut"]), "voie_s": round(a["haut_s"], 1)}) if a["haut_s"] >= 5 else None
        a["haut"] = max(a["haut"], x.v); w = x.t - a["fin"]
        if a["s120"] is None and not a["rate"]:
            a["pat"] = max(a["pat"], x.patinage or 0.0); a["s120"] = w if x.v >= SORTIE_KMH else None; a["rate"] = a["s120"] is None and (w >= 8 or x.frein >= .3)
        if w < 12 and (x.voie or a["s120"] is None and not a["rate"]): return None
        self.a = None
        if a["s"] < 5: return None
        roule = a["s"] - a["arret"]; moy = a["d"] / roule * 3.6 if roule > 1 else 0.0; s120 = a["s120"]
        d = {"v_max": round(a["vmax"]), "v_moy": round(moy), "sortie_s": s120 and round(s120, 1), "voie_s": round(a["s"], 1), "arret_s": round(a["arret"], 1), "patinage": round(a["pat"], 2)}
        if a["vite"]: return (False, "stand_vite", round(a["vmax"]), d)
        if self.complet:
            if a["arret"] < ARRET_MINI_S: return (False, "stand_oublie", None, d)
            if not a["bien"]: return (False, "stand_place", None, d) if self.lieu.place_vue else (None, "stand_muet", None, d)
        elif a["arret"] >= .5: return (None, "stand_arret", None, d)
        elif moy < STAND_LENT: return (False, "stand_lent", round(moy), d)
        c = "patinage" if a["pat"] > PATINE else "stand_sortie" if s120 is None or s120 > SORTIE_S else None; return (c is None, c, s120 and round(s120, 1), d)
class Reglage:
    """Leçon 9 : la répartition des freins, plus à l'arrière pour un virage lent, plus à l'avant pour le suivant. Seuls le sens et l'endroit comptent : la taille d'un cran n'est pas connue."""
    def __init__(self, lieu, cle):
        a, b = (lieu.V[lieu.rang(n)] for n in lieu.D["reglage"]); self.e = lieu.ecart; self.V = [(f["entree"]["npos_freinage"], f["sortie"]["npos"]) for f in lieu.V]
        self.p1, self.p2, self.fin = a["entree"]["npos_freinage"], b["entree"]["npos_freinage"], b["sortie"]["npos"]; self.x = None; self.v1 = self.v2 = None; self.mal = False
    def mesure(self, x):
        y, self.x = self.x, x
        if y is None or not x.repart or not y.repart: return None
        if abs(x.repart - y.repart) > .0004 and (x.frein > .05 or any(dans(x.npos, z) for z in ((a, b if b > a else b + 1) for a, b in self.V))): self.mal = True
        passe = lambda p: -60 < self.e(y.npos, p) < 0 <= self.e(x.npos, p)
        if passe(self.p1): self.v1 = x.repart
        if passe(self.p2): self.v2 = x.repart
        if not passe(self.fin): return None
        a, b, m = self.v1, self.v2, self.mal; self.v1 = self.v2 = None; self.mal = False
        if a is None or b is None: return None
        d = {"avant_1": round(a * 100, 1), "avant_2": round(b * 100, 1)}; c = "reglage_virage" if m else "reglage_envers" if b < a - .0004 else "reglage_rien" if b - a < REGLE_MINI else None
        return (c is None, c, round((b - a) * 100, 1), d)
class Depart:
    def __init__(self, lieu, cle): self.z = lieu.droites(); self.arret = None; self.a = None
    def mesure(self, x):
        a = self.a
        if a is None:
            if x.v < 1:
                if self.arret is None: self.arret = x.t
                return None
            t0, self.arret = self.arret, None
            if t0 is not None and x.t - t0 >= 1.5 and not x.voie and any(dans(x.npos, z) for z in self.z): self.a = {"t": x.t, "der": x.t, "d": 0.0, "pat": 0.0, "g": [], "h": 0.0, "chute": 0.0, "vm": 0.0}
            return None
        dt = max(0.0, min(.2, x.t - a["der"])); a["der"] = x.t; a["d"] += x.v / 3.6 * dt; s = x.t - a["t"]; a["vm"] = max(a["vm"], x.v)
        if 20 < x.v < 120: a["pat"] = max(a["pat"], x.patinage or 0.0)
        if s < 3: a["g"].append(x.gaz)
        a["h"] = max(a["h"], x.gaz); a["chute"] = max(a["chute"], a["h"] - x.gaz)
        if x.voie: self.a = None; return None
        if a["d"] < DEPART_M and s < 12 and not (x.v < 1 and s > 1): return None
        self.a = None
        if a["d"] < DEPART_M and x.v < 1: self.arret = x.t; return None
        if a["vm"] < STAND_KMH + STAND_MARGE: return None
        g = sum(a["g"]) / max(1, len(a["g"])); d = {"cent_m_s": round(s, 2), "v": round(x.v), "patinage": round(a["pat"], 2), "gaz_3s": round(g, 2)}
        if s <= DEPART_S: return (True, None, round(s, 1), d)
        c = "depart_patine" if a["pat"] > 1.0 and g > .75 else "depart_doux" if g < .8 else "depart_leve" if a["chute"] > .3 else "depart_lent"; return (False, c, round(s, 1), d)
GENRE = {"ligne": DeLigne, "batterie": Batterie, "frein": Frein, "gaz": Gaz, "stands": Stands, "depart": Depart, "reglage": Reglage}

def pres(v): return min(METRES, key=lambda x: abs(x - (v or 0)))
class Lecon:
    def __init__(self, numero, circuit=CIRCUIT):
        self.l = PAR_N[numero]; self.lieu = Lieu(circuit); self.neuf = lambda: GENRE[self.l["genre"]](self.lieu, self.l["cle"]); self.g = self.neuf(); self.serie = self.rates = self.essais = self.n = 0; self.apprise = False; self.t = self.x = None; self.vides = {}
    def mesure(self, t, npos, v, gaz, frein, rapport, regime, permis, ouvert, patinage=0.0, charge=None, poussee=None, valide=True, voie=None, place=None, limiteur=None, repart=None):
        saut = self.t is not None and (t - self.t > 2 or t < self.t or abs((npos - self.x + .5) % 1.0 - .5) > .02); self.t, self.x = t, npos
        if saut: self.g = self.neuf()
        r = self.g.mesure(M(t, npos, v, gaz, frein, rapport, regime, permis, ouvert, patinage, charge, poussee, valide, voie, place, limiteur, repart)); return self._essai(npos, *r) if r else None
    def _essai(self, npos, ok, code, valeur, detail):
        """Compte, et choisit la phrase. Un essai vide (ok = None) ne casse pas la série."""
        fini = self.apprise
        if ok: self.serie += 1; self.rates = 0; self.essais += 1
        elif ok is False: self.serie = 0; self.rates += 1; self.essais += 1
        self.apprise = self.apprise or self.serie >= SUITE
        if ok is None: self.vides[code] = self.vides.get(code, 0) + 1; dit = VIDES[code] if self.vides[code] in (1, 4) else ""
        elif ok: dit = APRES if fini else BRAVO[self.serie]
        else:
            dit = FAUTES[code].replace("{m}", str(pres(valeur)))
            if self.rates % SUITE == 0 and not fini: dit += " " + REPRISE + " " + self.l["souffle"]
        return {"lecon": self.l["n"], "cle": self.l["cle"], "npos": round(npos, 4), "ok": ok, "code": code, "valeur": valeur, "mesure": detail, "serie": min(self.serie, SUITE), "rates": self.rates, "essais": self.essais, "apprise": self.apprise, "finie": self.apprise and not fini, "dit": dit}
class Bips:
    """Les bips de la leçon. Mêmes noms et même usage que lignes_direct.Bips, avec la place sur le tour en plus."""
    def __init__(self, numero, circuit=CIRCUIT):
        self.b = PAR_N[numero]["bips"]; self.S = LD.Bips(); self.lieu = Lieu(circuit); self.fait = False; D = self.lieu
        self.but = ("frein", D.virage("frein")["entree"]["npos_freinage"], -FREIN_BIP_M) if "frein" in self.b else ("gaz", D.virage("gaz")["corde"]["npos"], 0) if "gaz" in self.b else None
    def mesure(self, t, v, gaz, rapport, regime, permis, ouvert, npos=None):
        q = self.S.mesure(t, v, gaz, rapport, regime, permis, ouvert)
        if q in self.b: return q
        if self.but and npos is not None:
            m = self.lieu.ecart(npos, self.but[1]) - self.but[2]
            if m < -60: self.fait = False
            elif not self.fait and m <= 10 and m >= -v / 3.6 * REACTION_S: self.fait = True; return self.but[0] if v > 40 else None
        return None
SONS = {"frein": ((440, .16),), "gaz": ((1320, .05), (0, .04), (1320, .05))}

_LU = [0.0, (0, None)]
def en_cours():
    """(numéro, circuit) de la leçon choisie pour cette partie, relu au plus toutes les 2 s."""
    if time.time() - _LU[0] < 2: return _LU[1]
    r = (0, None)
    try:
        import specialite as SP
        q = _js("lanceur", "entrainement_en_cours.json").get("demande") or {}
        if q.get("genre") == "lecon" and q.get("lecon") in PAR_N and q.get("circuit") in DROITES and SP.lignes_droites(): r = (q["lecon"], q["circuit"])
    except Exception: pass
    _LU[:] = [time.time(), r]; return r
def carnet(f=None):
    """Tous les essais gardés (sauvegarde\\ECOLE.jsonl), dans l'ordre."""
    R = []
    try:
        for l in open(f or os.path.join(A, "sauvegarde", "ECOLE.jsonl"), encoding="utf-8"):
            try: R.append(json.loads(l))
            except ValueError: pass
    except OSError: pass
    return R
def meilleure_serie(E):
    """La plus longue suite de réussites, sans passer d'une séance à l'autre. Les essais vides ne cassent rien."""
    m = s = 0; se = None
    for e in E:
        if e.get("seance") != se: s = 0; se = e.get("seance")
        if e.get("ok") is None: continue
        s = s + 1 if e["ok"] else 0; m = max(m, s)
    return min(m, SUITE)
def dit_chez_toi(cle, R):
    """Ce qu'on a mesuré chez lui (analyseur\\RAPPORT.json), et ce que ça coûte par tour. Rien de mesuré : rien d'écrit."""
    v = lambda x: ("%.1f" % x).replace(".", ","); H = {h["faute"]: h for h in R.get("habitudes") or []}
    if cle == "drs" and R.get("drs_gagnable_s"): return {"mot": "Dernière séance : DRS jamais ouvert." if R["drs_ouvert_s"] < 1 else "Dernière séance : DRS ouvert %d seconde%s." % (R["drs_ouvert_s"], "s" if R["drs_ouvert_s"] >= 2 else ""), "gain_s": R["drs_gagnable_s"]}
    if cle == "rapports" and R.get("rapports"): P = R["rapports"]; n = sum(p["fois"] for p in P); r = sum(p["regime"] * p["fois"] for p in P) / n; return {"mot": "Tu montes vers %s tours. Le bon moment : 12 600." % format(int(round(r, -2)), ",").replace(",", " "), "gain_s": R.get("rapports_gagnable_s")}
    k = {"freinage": "frein_tot", "gaz": "gaz_tard"}.get(cle)
    if k in H: return {"mot": "%s, %d fois sur 10." % (H[k]["dire"], round(H[k]["frequence"] * 10)), "gain_s": H[k]["cout_s"]}
    return None
def note_pilote():
    'Voir CLAUDE.md.'
    g = _js("sauvegarde", "NOTES.json").get("generale") or {}; return g["note_style"] if g.get("note_style") is not None else g.get("note")
def verrou(n):
    """None si la leçon est ouverte ; sinon la note qu'il faut, et la sienne."""
    v = note_pilote(); return {"note": VERROU[n], "toi": v} if n in VERROU and (v or 0) < VERROU[n] else None
def etat(f=None):
    E = carnet(f); R = _js("analyseur", "RAPPORT.json"); lieu = Lieu(CIRCUIT); out = []; T = _js("circuits", CIRCUIT, "TOUR_MODELE_IA.json").get("trajectoire") or []
    for l in LECONS:
        e = [x for x in E if x.get("lecon") == l["n"]]; c = [x for x in e if x.get("ok") is not None]; s = meilleure_serie(e)
        out.append({"n": l["n"], "cle": l["cle"], "titre": l["titre"], "court": l["court"], "minutes": l["minutes"], "avant": " ".join(l["avant"]), "faire": l["faire"], "preuve": l["preuve"], "signal": l["signal"], "bips": list(l["bips"]), "bouton": l["bouton"], "zones": [[round(a, 4), round(b, 4)] for a, b in lieu.points(l["cle"])],
                    "essais": len(c), "reussis": sum(bool(x["ok"]) for x in c), "serie": s, "apprise": s >= SUITE, "derniers": [bool(x["ok"]) for x in c[-8:]], "derniere_faute": next((FAUTES[x["code"]].replace("{m}", str(pres(x.get("valeur")))) for x in reversed(c[-1:]) if not x["ok"] and x.get("code") in FAUTES), None), "chez_toi": dit_chez_toi(l["cle"], R), "etapes": l.get("etapes"), "verrou": verrou(l["n"])})
    pl = None
    if T: X = [p[1] for p in T]; Y = [p[2] for p in T]; k = max(max(X) - min(X), max(Y) - min(Y)) or 1; pl = [[round((p[1] - min(X)) / k, 4), round((p[2] - min(Y)) / k, 4)] for p in T][::max(1, len(T) // 240)]
    su = next((x["n"] for x in out if not x["apprise"] and not x["verrou"]), None); return {"ok": True, "circuit": CIRCUIT, "circuit_nom": "Red Bull Ring", "plan": pl, "virages": [{"n": v["numero"], "npos": v["corde"]["npos"]} for v in lieu.V], "lecons": out, "suivante": su, "apprises": sum(x["apprise"] for x in out)}

def verifier(q):
    """La demande de la page, remise en ordre : le circuit est celui de l'école, le ciel est clair (le DRS est interdit sous la pluie)."""
    try: n = int(q.get("lecon"))
    except (TypeError, ValueError): n = 0
    if n not in PAR_N: raise ValueError("Je ne connais pas cette leçon.")
    if verrou(n): raise ValueError("Cette leçon s'ouvre à %d de note." % VERROU[n])
    return {"circuit": CIRCUIT, "genre": "lecon", "lecon": n, "virage": None, "sujet": None, "setup": q.get("setup"), "ciel": "clair", "minutes": 20}
def objectif(q):
    s = meilleure_serie([x for x in carnet() if x.get("lecon") == q["lecon"]]); return {"objectif": "Trois réussites de suite", "palier": "or", "vise": SUITE, "mieux_avant": s or None, "bronze": "1 réussite", "argent": "2 de suite", "or": "3 de suite"}
def titre(q): return "Leçon %d : %s" % (q["lecon"], PAR_N[q["lecon"]]["titre"])
def suivante(n): return n + 1 if n + 1 in PAR_N and not verrou(n + 1) else None
def proposer(q, apprise):
    """Après une leçon : la suivante si elle est apprise ; sinon rien (la fenêtre de fin propose déjà de la refaire)."""
    n = suivante(q["lecon"]) if apprise else None; return {"circuit": q["circuit"], "genre": "lecon", "lecon": n, "virage": None, "sujet": None, "raison": PAR_N[n]["court"] + "."} if n else None
def bilan(e, E):
    """Le bandeau et la fenêtre de fin. E : les essais de cette partie."""
    c = [x for x in E if x.get("ok") is not None and x.get("lecon") == e["demande"]["lecon"]]; s = meilleure_serie(c); n = len(c); r = sum(bool(x["ok"]) for x in c)
    de = "Aucun essai pour l'instant." if not n else "Leçon apprise : trois réussites de suite." if s >= SUITE else "%d réussite%s sur %d essai%s. Il en faut trois de suite." % (r, "s" if r > 1 else "", n, "s" if n > 1 else "")
    return {"chapitre": 0, "exercice": True, "titre": e["titre"], "objectif": e["objectif"], "vise": SUITE, "mieux": s if n else None, "tours": n, "medaille": {0: "aucune", 1: "bronze", 2: "argent", 3: "or"}[s], "atteint": s >= SUITE, "detail": de, "epoch": round(time.time(), 1)}
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if sys.argv[1:] == ["textes"]: print("\n".join(toutes()))
    else: print(json.dumps(etat(), ensure_ascii=False))
