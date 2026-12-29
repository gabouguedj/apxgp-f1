# -*- coding: utf-8 -*-
'CE QUE YADO PEUT DIRE A MARCO .'
import json, os, re, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); MODE = os.path.join(RAC, "MODE_ACTIF")

C = [("Allumer, éteindre", [("allume", ["allume-toi", "réveille-toi", "tu es là"], "Marco se met à parler, même s'il était éteint"), ("eteins", ["éteins-toi", "bonne nuit"], "Marco s'éteint complètement ; il n'écoute plus que « Marco Marco, allume-toi »"),
        ("silence", ["silence", "tais-toi"], "plus de remarques de virage ; il répond encore"), ("parle", ["parle", "reprends"], "les remarques de virage reviennent"), ("merci", ["merci", "c'est tout"], "il arrête de t'écouter tout de suite")]),
     ("Le virage", [("prochain virage", ["prochain virage", "virage", "vitesse", "freinage"], "où freiner, quel rapport, quelle vitesse au prochain virage"), ("virage suivant", ["virage suivant"], "le virage d'après"),
        ("virage précédent", ["virage précédent"], "ta note au virage passé et un conseil"), ("detail", ["détail", "pourquoi"], "tout le compte rendu du dernier virage : trajectoire, freinage, vitesse, rapports"), ("note", ["note", "ma note"], "la note du dernier virage")]),
     ("Le tour", [("chrono", ["chrono", "mon temps"], "ton dernier tour et ton meilleur"), ("bilan", ["bilan", "où je perds"], "le bilan du dernier tour : chrono, plus grosse perte, note"), ("record", ["record"], "ton record sur ce circuit"), ("objectif", ["objectif"], "l'objectif du chapitre"), ("niveau", ["mon niveau"], "ton niveau, ton titre et les points qui manquent"), ("répète", ["répète"], "sa dernière phrase")]),
     ("La voiture", [("batterie", ["batterie", "la batterie"], "ce qu'il reste de batterie et la carte ERS"), ("essence", ["essence"], "combien de tours avec l'essence"), ("pneus", ["pneus", "les pneus", "mes pneus", "état des pneus"], "la température des quatre pneus"), ("position", ["position"], "ta place dans la course"), ("ecart", ["l'écart devant", "la voiture de devant"], "à combien de secondes est la voiture de devant")]),
     ("Comment il t'aide", [("m_conduite", ["mode conduite"], "comment conduire le virage qui arrive : entrée, corde, sortie, et ta faute de la dernière fois ; jamais deux fois la même remarque"), ("m_phases", ["mode rapide", "mode complet"], "le rapport avant ; la note et le pire de chaque phase après"), ("m_complet", ["mode bavard"], "il annonce le virage et le commente après"), ("m_decouverte", ["mode découverte"], "pour apprendre un circuit : il annonce chaque virage, sans note ni reproche, et de moins en moins à mesure que tu le connais"), ("m_qualif", ["mode qualif"], "pour un tour rapide : il se tait jusqu'à la ligne, puis le chrono, l'écart et les virages à revoir"),
        ("s_freinage", ["que le freinage", "travaille le freinage"], "seulement le freinage, détaillé à fond"), ("s_trajectoire", ["que la trajectoire", "travaille la trajectoire"], "seulement la trajectoire, détaillée"), ("s_vitesse", ["que la vitesse", "travaille la vitesse"], "seulement la vitesse de passage, détaillée"),
        ("s_rapports", ["que les rapports", "travaille les rapports"], "seulement les rapports, détaillés"), ("s_gaz", ["que les gaz", "travaille les gaz"], "seulement les gaz, détaillés"), ("s_lignes", ["que les lignes droites", "travaille les lignes droites"], "les rapports et le DRS en ligne droite, avec des bips"), *[("%s_%s" % (o, k), ["%s %s" % (m, v)], t % v) for o, m, t in (("ajoute", "ajoute", "%s en plus de ce que tu travailles (trois sujets au plus)"), ("enleve", "enlève", "il ne parle plus de ça : %s")) for k, v in (("freinage", "le freinage"), ("trajectoire", "la trajectoire"), ("vitesse", "la vitesse"), ("rapports", "les rapports"), ("gaz", "les gaz"))], ("m_avant", ["parle avant"], "seulement le virage qui arrive"), ("m_apres", ["parle après"], "seulement le virage passé"), ("m_note", ["juste la note"], "seulement la note"),
        ("m_defaut", ["que les erreurs"], "seulement les grosses erreurs"), ("m_course", ["mode course"], "en course : un rappel avant un virage raté, rien d'autre"), ("plus fort", ["plus fort"], "volume plus haut"), ("moins fort", ["moins fort"], "volume plus bas")]),
     ("L'écran", [("panneau", ["panneau", "menu"], "le panneau de gauche sort 2 secondes"), ("film", ["enregistre", "enregistre la partie"], "il filme ta partie, avec le son du jeu et sa voix"), ("film_fin", ["stop enregistrement", "arrête l'enregistrement"], "il arrête le film"), ("micro_oui", ["enregistre mon micro", "allume mon micro"], "ta voix aussi sera dans la vidéo"), ("micro_non", ["coupe mon micro", "éteins mon micro"], "ta voix ne sera plus dans la vidéo"), ("aide", ["aide", "commandes"], "il te rappelle ce que tu peux dire")])]
TOUS = {f: cle for _, l in C for cle, fs, _ in l for f in fs}
SOURIS = {"tout le tour": "troncon_", **{"tronçon %s" % x: "troncon_%d" % n for n, x in enumerate(("un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix"), 1)}}
ECART = [None]
REPONSES = ["C'est bon, je t'écoute.", "Ton record ici.", "Pas encore de record sur ce circuit.", "Pas encore de tour bouclé.", "Pas de référence pour ce circuit.", "On travaille tout le tour.", "Ce circuit n'a pas de tronçons.", "Juste la note.", "Mode course.", "Je te laisse rouler.", "On travaille les lignes droites.", "Un bip : monte le rapport.", "Deux bips : ouvre le DRS.", "Comme ça ?", "Je suis déjà au maximum.", "Je suis là, Yado.", "On roule.", "Oui, je suis là.", "D'accord, je m'éteins.", "Dis Marco Marco, puis allume-toi.", "D'accord, je me tais dans les virages.", "Je reprends les virages."]
SILENCE = [False]

SEUIL_COMMANDE, SEUIL_FACILE, SEUIL_PAR_DESSUS = 0.52, 0.45, 0.80; FACILES = ("travaille", "ajoute", "enlève"); SEUIL = {"silence": 0.75, "eteins": 0.80, "film": 0.60, "film_fin": 0.60, "micro_oui": 0.60, "micro_non": 0.60}
ALLUMER = {f for f, c in TOUS.items() if c == "allume"}
MODES = {**{"s_" + k: ("sujet:" + k, "On travaille %s. Je te détaille tout." % v) for k, v in (("freinage", "le freinage"), ("trajectoire", "la trajectoire"), ("vitesse", "la vitesse"), ("rapports", "les rapports"), ("gaz", "les gaz"))}, "s_lignes": ("lignes", "On travaille les lignes droites. Un bip : monte le rapport. Deux bips : ouvre le DRS."), "m_phases": ("phases", "Le rapport avant, la note et le pire après."), "m_conduite": ("conduite", "Mode conduite. Je te guide avant chaque virage."), "m_complet": ("complet", "Je t'annonce le virage et je le commente."), "m_avant": ("avant", "Je parle seulement avant les virages."), "m_apres": ("apres", "Je parle seulement après les virages."), "m_note": ("note", "Juste la note."), "m_defaut": ("defaut", "Seulement les grosses erreurs."), **{"m_" + k: (k, v) for k, v in __import__("decouverte_qualif").ANNONCES.items()}, "m_course": ("course", "Mode course. Je te laisse rouler.")}
def _regl(**kw):
    import reglages
    try: d = json.load(open(reglages.FICHIER, encoding="utf-8"))
    except Exception: d = reglages.lire()
    for k, v in kw.items():
        if k == "trajectoires":
            import cases
            if not reglages.remarques(d): reglages.remarques(d, v)
            d["sujets"]["trajectoires"] = v; d["sujets"].update({cases.SUJET[s]: v for s in str(kw.get("mode_coach") or "").replace("sujet:", "").split("+") if s in cases.SUJET})
        else: d[k] = v
    tmp = reglages.FICHIER + ".part"; json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=2); os.replace(tmp, reglages.FICHIER); return d
def allumer():
    if _ETEINT and os.path.exists(_ETEINT[-1]) and not os.path.exists(MODE): os.replace(_ETEINT.pop(), MODE); return
    if not os.path.exists(MODE): open(MODE, "w", encoding="utf-8").write(json.dumps({"mode": "voix", "depuis": time.strftime("%Y-%m-%d %H:%M:%S")}))
_ETEINT = []
def eteindre():
    if os.path.exists(MODE): _ETEINT.append(os.path.join(RAC, "lanceur", time.strftime("MODE_ACTIF_retire_%Y%m%d_%H%M%S"))); os.replace(MODE, _ETEINT[-1])
def repondre(phrase, g=None, coach_a=None, dernier_bilan=None, record_ms=None, dire_temps=str):
    """Rend (texte ou None, cle). None + cle connue : l'appelant repond avec son ancien code (virage, chrono, objectif, note, repete)."""
    cle = TOUS.get(phrase) or SOURIS.get(phrase)
    if cle is None: return None, None
    if cle == "allume":
        deja = os.path.exists(MODE); allumer(); SILENCE[0] = False; return ("Oui, je suis là." if deja else "Je suis là, Yado. On roule."), cle
    if not os.path.exists(MODE): return None, "eteint"
    if cle == "eteins": return "D'accord, je m'éteins. Dis Marco Marco, puis allume-toi.", cle
    if cle == "merci": return None, cle
    if cle in ("silence", "parle"): SILENCE[0] = cle == "silence"; (cle == "parle" and _regl(trajectoires=True)); return ("D'accord, je me tais dans les virages." if cle == "silence" else "Je reprends les virages."), cle
    if cle in MODES: SILENCE[0] = False; _regl(mode_coach=MODES[cle][0], mode_coach_t=time.time(), trajectoires=True); return MODES[cle][1], cle
    if cle.startswith(("ajoute_", "enleve_")):
        import reglages, specialite as SP, multi_sujets as MS
        try: d = json.load(open(reglages.FICHIER, encoding="utf-8"))
        except Exception: d = {}
        s, txt = MS.changer(SP.choisi(d), *cle.split("_")); SILENCE[0] = False
        if s: _regl(mode_coach="sujet:" + s, mode_coach_t=time.time(), trajectoires=True)
        return txt, cle
    if cle.startswith("troncon_"):
        import troncons as TR
        T = TR.lire(coach_a.dossier, coach_a.fiches) if getattr(coach_a, "fiches", None) else []; t = next((x for x in T if str(x["n"]) == cle[8:]), None)
        if not T or (cle[8:] and not t): return "Ce circuit n'a pas de tronçons.", cle
        SILENCE[0] = False; _regl(troncon=t["id"] if t else "", troncon_t=time.time(), trajectoires=True); return (TR.debut(t) + " " + t["conseil"] if t else "On travaille tout le tour."), cle
    if cle in ("plus fort", "moins fort"):
        import reglages
        v0 = reglages.son("marco"); v = max(.2, min(1.0, v0 + (.15 if cle == "plus fort" else -.15))); reglages.son("marco", v)
        return ("Je suis déjà au maximum." if v == v0 == 1.0 else "Comme ça ?"), cle
    if cle == "detail":
        d = getattr(coach_a, "derniers", None); n = getattr(coach_a, "dernier_nom", None)
        return (coach_a.p.detail(d[n]) if d and n in d else "Pas encore de virage noté."), cle
    if phrase in ("virage", "prochain virage", "vitesse", "freinage", "virage suivant") and g is not None and getattr(coach_a, "fiches", None):
        from parlotte import reperes, rapports_dits
        f = sorted(coach_a.fiches, key=lambda x: (x["entree"]["npos_freinage"] - g.npos) % 1.0)[1 if phrase == "virage suivant" else 0]; r = reperes(f, coach_a.L)
        if r: return "%s : freine %d mètres avant la corde. %s %d à la corde." % (f["dire"], r["m"], rapports_dits(r), r["vc"]), cle
    if cle == "note" and getattr(coach_a, "derniers", None):
        a = coach_a.derniers.get(getattr(coach_a, "dernier_nom", None)) or list(coach_a.derniers.values())[-1]
        x = "%s, %d sur 100." % (a["dire"], a["note"])
        ch = a.get("chrono") or {}
        if ch.get("ecart") is not None: x += " %s dixièmes %s l'IA." % (abs(round(ch["ecart"] * 10)), "de plus que" if ch["ecart"] > 0 else "de moins que")
        return x + (" " + coach_a.p._voir(a["defauts"][0], "o") if a["defauts"] and a["note"] < 80 else " C'est bien."), cle
    if cle == "bilan": return (dernier_bilan or "Pas encore de tour bouclé."), cle
    if cle == "record":
        if not record_ms: return "Pas encore de record sur ce circuit.", cle
        from bilan_tour import dire_court; return "Ton record ici. %s." % dire_court(record_ms), cle
    if cle == "aide": return "Demande-moi : virage, note, où je perds, pneus. Ou bien : silence.", cle
    if cle in ("film", "film_fin", "micro_oui", "micro_non"):
        try: sys.path.insert(0, os.path.join(RAC, "volet")); import enregistreur_video as EV; e = json.load(open(EV.ETAT, encoding="utf-8")); vif = time.time() - e["t"] < 5
        except Exception: return "Je n'arrive pas à enregistrer.", cle
        if not vif: return "La vignette d'enregistrement n'est pas ouverte.", cle
        if cle in ("micro_oui", "micro_non"): EV.ordre(cle); return ("Ton micro sera dans la vidéo." if cle == "micro_oui" else "Ton micro est coupé dans la vidéo."), cle
        if (cle == "film") == bool(e["enregistre"]): return ("J'enregistre déjà." if cle == "film" else "Je n'enregistrais pas."), cle
        EV.ordre("debut" if cle == "film" else "fin"); return ("J'enregistre." if cle == "film" else "C'est enregistré."), cle
    if cle == "panneau":
        try: sys.path.insert(0, os.path.join(RAC, "volet")); import bouton_panneau; ok = bouton_panneau.montrer()
        except Exception: ok = False
        return (None if ok else "Le panneau n'est pas prêt."), "panneau"
    if cle == "niveau":
        try: x = json.load(open(os.path.join(ICI, "XP.json"), encoding="utf-8")); return "Niveau %d, %s. %s" % (x["niveau"], x["titre"], "Il te manque %d points pour le suivant." % x["reste"] if x["reste"] else "C'est le dernier."), cle
        except Exception: return "Je n'ai pas encore ton niveau.", cle
    if g is None: return None, cle
    if cle == "batterie":
        q = int(round(max(0.0, min(1.0, g.kers_charge_perc)) * 100)); return ("Batterie vide." if q < 3 else "Batterie à %d pour cent." % q), cle
    if cle == "essence":
        n = g.laps_possible_with_fuel; return ("Essence pour %d tours." % int(n) if n and 0 < n < 500 else "Il reste %d litres." % int(g.fuel_liter_current_quantity)), cle
    if cle == "pneus":
        t = [int(round(getattr(g, k).tyre_temperature_c)) for k in ("tyre_lf", "tyre_rf", "tyre_lr", "tyre_rr")]; return "Pneus avant : %d à gauche, %d à droite. Arrière : %d et %d degrés." % tuple(t), cle
    if cle == "ecart":
        import nom_circuit as NC, ecart_devant as ED; return ED.phrase(ECART[0].ecart() if ECART[0] else None, NC.ma_place(g)), cle
    if cle == "position":
        import nom_circuit as NC; pl = NC.ma_place(g)
        return ("Tu es seul en piste." if not pl else "Tu es %s sur %d." % ("premier" if pl[0] == 1 else "%de" % pl[0], pl[1])), cle
    return None, cle

APPEL = "C'est bon, je t'écoute."; ETAT = os.path.join(RAC, "volet", "ecoute.json"); OUVERTE = [0.0]
FENETRE_S, SUITE_S, MAXI_S = 8.0, 6.0, 40.0
def ouverte(t=None): return OUVERTE[0] > (time.time() if t is None else t)
def seuil(phrase, par_dessus=False):
    s = SEUIL.get(TOUS.get(phrase), SEUIL_FACILE if phrase.split(" ")[0] in FACILES else SEUIL_COMMANDE); return max(s, SEUIL_PAR_DESSUS) if par_dessus else s
class Ecoute:
    """Ce que dit ecoute_mots.ps1, ligne par ligne -> ce qu'il faut faire. Pur calcul (l'état pour l'écran part par « ecrire »). Lignes : quoi|confiance|durée, quoi = PRET, FIN, APPEL, PRESQUE (appel pas assez sûr), FERME, RIEN (du bruit), ou une commande."""
    def __init__(s, ecrire=None): s.e = ecrire or ecrire_etat; s.debut = 0.0; s.etat = {"etat": "repos", "compris": None, "rate": 0}
    def _publier(s, t, **k): s.etat.update(k, t=t, jusqua=OUVERTE[0]); s.e(dict(s.etat))
    def recevoir(s, ligne, t, marco_jusqua=0.0, marco_dit=None):
        """[(« journal » | « dire » | « commande », texte)]. marco_jusqua : fin prévue de ce que Marco est en train de dire ; marco_dit : son genre."""
        P = (ligne.strip().lstrip("\ufeff").split("|") + ["", ""])[:3]; q, conf = P[0].strip(), P[1]
        try: c = float(conf.replace(",", "."))
        except ValueError: c = 0.0
        try: d = float(P[2].replace(",", "."))
        except ValueError: d = 0.8
        if not q: return []
        if q == "PRET": return [("journal", "écoute : micro ouvert, jeu ouvert (au repos : « Marco Marco » seulement)")]
        if q == "FIN": OUVERTE[0] = 0.0; s._publier(t, etat="repos", compris=None); return [("journal", "écoute : micro fermé (%s)" % conf)]
        if q == "OREILLE": return [("journal", "écoute : bruit du jeu enlevé (oreille_propre.py)" if conf == "propre" else "écoute simple : le nettoyage du bruit n'a pas démarré ou s'est arrêté")]
        if q == "PRESQUE": return [("journal", "%s appel pas assez sûr : %s" % (time.strftime("%H:%M:%S", time.localtime(t)), conf))]
        if q == "APPEL":
            s.debut = t; OUVERTE[0] = t + FENETRE_S + 1.6; s._publier(t, etat="ouverte", compris=None, rate=0)

            return [("journal", "%s appel entendu : %s, %s s" % (time.strftime("%H:%M:%S", time.localtime(t)), conf, P[2]))] + ([] if t < marco_jusqua and marco_dit in ("avant", "securite") else [("dire", APPEL)])
        if q == "FERME": OUVERTE[0] = 0.0; s._publier(t, etat="repos"); return [("journal", "écoute : fin de la fenêtre (%s)" % conf)]
        if not ouverte(t - 2.0): return [("journal", "ignoré, fenêtre fermée : %s %s" % (q, conf))]
        if q == "RIEN":
            if c >= .35 and .3 <= d <= 2.5: s._publier(t, rate=t)
            return [("journal", "pas compris %s" % conf)]
        if q not in TOUS: return [("journal", "mot inconnu : %s" % q)]
        if TOUS[q] != "merci": OUVERTE[0] = min(max(OUVERTE[0], t + SUITE_S), s.debut + MAXI_S)
        if TOUS[q] != "merci" and c < seuil(q, t - d - .25 < marco_jusqua - .15): s._publier(t, rate=t); return [("journal", "entendu, pas assez sûr%s : %s %s" % (" (Marco parlait)" if t - d - .25 < marco_jusqua - .15 else "", q, conf))]
        cle = TOUS[q]
        if cle == "merci": OUVERTE[0] = 0.0; s._publier(t, etat="repos", compris={"phrase": q, "cle": cle, "t": t}); return [("journal", "entendu : %s %s" % (q, conf))]
        s._publier(t, compris={"phrase": q, "cle": cle, "t": t}, rate=0); return [("journal", "entendu : %s %s" % (q, conf)), ("commande", q)]
def ecrire_etat(d):
    try:
        with open(ETAT + ".part", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
        os.replace(ETAT + ".part", ETAT)
    except OSError: pass
def ecrire():
    p = os.path.join(ICI, "mots_marco.txt"); open(p, "w", encoding="utf-8-sig", newline="\r\n").write("\n".join(TOUS)); return p
def fiche():
    return "\n".join(["# Ce que tu peux dire à Marco", "", "Dis « Marco Marco ». Il répond « C'est bon, je t'écoute. » : dis ta commande, sans redire son nom. Tu peux en enchaîner plusieurs ; il arrête d'écouter après 8 secondes de silence, ou à « merci ». L'aide-mémoire s'affiche en haut à droite pendant ce temps ; la souris dans ce coin montre toutes les commandes. Le micro ne s'ouvre que quand le jeu est ouvert."] + [x for g_, l in C for x in ["", "## " + g_] + ["- « %s » : %s" % (" » ou « ".join(f), q) for _, f, q in l]]) + "\n"
if __name__ == "__main__":
    if "ecrire" in sys.argv: print(ecrire(), len(TOUS))
    if "fiche" in sys.argv or "ecrire" in sys.argv:
        open(os.path.join(RAC, "MOTS_POUR_MARCO.md"), "w", encoding="utf-8").write(fiche()); print("fiche ecrite")
