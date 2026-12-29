# -*- coding: utf-8 -*-
'LE CONTRÔLE DE LA VOITURE À CHAQUE TOUR .'
import json, os, time
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); SORTIE = os.path.join(RAC, "volet", "checkup.json")
JAUNE, ORANGE, ROUGE = .05, .30, .70
PNEU_FROID, PNEU_CHAUD, PNEU_BRULE = 65, 108, 118
FREIN_CHAUD, FREIN_BRULE = 900, 1050
EAU_CHAUDE, EAU_BRULE = 105, 115
BIEN = "Contrôle de la voiture, tout va bien."; STAND = "Rentre au stand."
CORPS = (("avant", "l'aileron avant"), ("arriere", "l'arrière"), ("gauche", "le côté gauche"), ("droite", "le côté droit"), (None, None), ("susp_avg", "la suspension avant gauche"), ("susp_avd", "la suspension avant droite"), ("susp_arg", "la suspension arrière gauche"), ("susp_ard", "la suspension arrière droite"))
CHANGE = {"avant": "Change l'aileron avant au prochain arrêt.", "arriere": "Fais réparer l'arrière au prochain arrêt.", "gauche": "Fais réparer le côté gauche au prochain arrêt.", "droite": "Fais réparer le côté droit au prochain arrêt.",
          "susp_avg": "Fais changer la suspension avant gauche au prochain arrêt.", "susp_avd": "Fais changer la suspension avant droite au prochain arrêt.", "susp_arg": "Fais changer la suspension arrière gauche au prochain arrêt.", "susp_ard": "Fais changer la suspension arrière droite au prochain arrêt."}
TIENT = {"avant": "L'aileron avant est touché, il tient.", "arriere": "L'arrière est touché, il tient.", "gauche": "Le côté gauche est touché, il tient.", "droite": "Le côté droit est touché, il tient.",
         "susp_avg": "Suspension avant gauche touchée, elle tient.", "susp_avd": "Suspension avant droite touchée, elle tient.", "susp_arg": "Suspension arrière gauche touchée, elle tient.", "susp_ard": "Suspension arrière droite touchée, elle tient."}
AUTRES = {"pneus_froids": "Pneus trop froids, chauffe-les.", "pneus_chauds": "Pneus trop chauds, glisse moins.", "pneus_brules": "Pneus en surchauffe, change-les au prochain arrêt.", "freins": "Freins très chauds, laisse-les refroidir.", "eau": "Moteur trop chaud, lève un peu.", "essence_3": "Essence pour trois tours.", "essence_1": "Presque plus d'essence, rentre ce tour."}
def toutes(): return [BIEN, STAND] + list(CHANGE.values()) + list(TIENT.values()) + list(AUTRES.values())
RANG = {"vert": 0, "gris": 0, "jaune": 1, "orange": 2, "rouge": 3}
class Suivi:
    def __init__(s, L=0): s.L = L; s.train = 0; s.glisses = 0; s.neuf(); s.prec = None; s.dist = 0.0; s.dernier = None; s.dit_vert = False; s.plein = None
    def neuf(s): s.n = 0; s.som = [0.0] * 4; s.maxf = [0.0] * 4; s.eau = 0.0; s.dist = 0.0; s.ess0 = None
    def mesure(s, npos, vitesse, pneus, freins, eau, essence, degats, voie=False, vie=None):
        """À chaque mesure. Rend le contrôle quand un tour vient de finir, sinon None."""
        p, s.prec = s.prec, npos
        if s.plein is not None and essence > s.plein + .5: s.train = 0; s.glisses = 0; s.neuf()
        s.plein = essence; s.ess0 = essence if s.ess0 is None else s.ess0
        if vitesse > 30: s.n += 1; s.som = [a + b for a, b in zip(s.som, pneus)]; s.maxf = [max(a, b) for a, b in zip(s.maxf, freins)]; s.eau = max(s.eau, eau)
        if p is None: return None
        d = npos - p
        if -.5 < d < .05: s.dist += max(0.0, d); return None
        if d >= .05: s.neuf(); return None
        fait = s.dist; r = s.bilan(pneus, essence, degats, vie) if fait > .8 and s.n > 100 else None
        s.neuf(); return r
    def bilan(s, pneus, essence, degats, vie=None):
        s.train += 1; P = []; moy = [x / s.n for x in s.som]; ch = max(moy)
        for (k, nom), x in zip(CORPS, degats):
            if k is None: continue
            c = "rouge" if x >= ROUGE else "orange" if x >= ORANGE else "jaune" if x >= JAUNE else "vert"
            P.append({"cle": k, "nom": nom, "etat": c, "valeur": "%d %%" % round(100 * x), "poids": x, "dit": None if c == "vert" else STAND if c == "rouge" else CHANGE[k] if c == "orange" else TIENT[k]})
        k = "pneus_brules" if ch >= PNEU_BRULE else "pneus_chauds" if ch >= PNEU_CHAUD else "pneus_froids" if ch < PNEU_FROID else None
        P.append({"cle": "pneus", "nom": "les pneus", "etat": {"pneus_brules": "orange", "pneus_chauds": "jaune", "pneus_froids": "jaune"}.get(k, "vert"), "valeur": "%d degrés, %d tour%s, %d glissade%s" % (round(ch), s.train, "s" * (s.train > 1), s.glisses, "s" * (s.glisses > 1)), "coins": [round(x) for x in moy], "poids": .2, "dit": AUTRES.get(k), "note": "le jeu ne donne pas leur usure"})
        f = max(s.maxf); P.append({"cle": "freins", "nom": "les freins", "etat": "orange" if f >= FREIN_BRULE else "jaune" if f >= FREIN_CHAUD else "vert", "valeur": "%d degrés au plus" % round(f), "coins": [round(x) for x in s.maxf], "poids": .15, "dit": AUTRES["freins"] if f >= FREIN_CHAUD else None})
        P.append({"cle": "moteur", "nom": "le moteur", "etat": "rouge" if s.eau >= EAU_BRULE else "jaune" if s.eau >= EAU_CHAUDE else "vert", "valeur": "eau %d degrés" % round(s.eau), "poids": .3, "dit": AUTRES["eau"] if s.eau >= EAU_CHAUDE else None})
        u = (s.ess0 or essence) - essence; n = essence / u if u > .05 else None
        P.append({"cle": "essence", "nom": "l'essence", "etat": "gris" if n is None else "rouge" if n < 1.2 else "jaune" if n < 3.5 else "vert", "valeur": "%d litres%s" % (round(essence), "" if n is None else ", %d tours" % int(n)), "poids": .5, "dit": None if n is None or n >= 3.5 else AUTRES["essence_1"] if n < 1.2 else AUTRES["essence_3"] if 3 <= n else None})
        pire = max(P, key=lambda q: (RANG[q["etat"]], q["poids"])); r = {"t": time.time(), "tours_du_train": s.train, "etat": pire["etat"], "pieces": P, "vie_brute": vie}
        dire = [q["dit"] for q in sorted(P, key=lambda q: (-RANG[q["etat"]], -q["poids"])) if q["dit"]]
        if STAND in dire: r["dit"] = STAND
        else: r["dit"] = " ".join(dict.fromkeys(dire[:2])) if dire else BIEN
        s.dernier = r; return r
def publier(r):
    try:
        with open(SORTIE + ".part", "w", encoding="utf-8") as f: json.dump(r, f, ensure_ascii=False)
        os.replace(SORTIE + ".part", SORTIE)
    except OSError: pass
