# -*- coding: utf-8 -*-
'LA PARLOTTE DE VIRAGE .'
import json, os, re
import cases as CC

RANG = {1: "première", 2: "deuxième", 3: "troisième", 4: "quatrième", 5: "cinquième", 6: "sixième", 7: "septième", 8: "huitième"}
CAR_PAR_S = 14.4

B = {
 "frein_tot": {"e": "freinage trop tôt", "k": ["Frein trop tôt à l'entrée."],
  "o": ["Frein trop tôt à l'entrée, freine {m} mètres avant la corde."],
  "r": ["Frein beaucoup trop tôt à l'entrée. Tu peux gagner {v} mètres, fais confiance aux freins.", "Tu freines {v} mètres trop tôt à l'entrée. Repousse un peu à chaque tour."],
  "c": ["Attends pour freiner ! Tu as encore {v} mètres devant toi."],
  "a": ["freine {m} mètres avant la corde", "freine plus tard"]},
 "frein_tard": {"e": "freinage trop tard", "k": ["Frein trop tard à l'entrée."],
  "o": ["Frein trop tard à l'entrée, freine {m} mètres avant la corde."],
  "r": ["Frein trop tard à l'entrée, tu passes {v} mètres trop loin. Freine plus tôt et tu sortiras plus vite."],
  "c": ["Trop tard sur les freins ! Avance de {v} mètres."],
  "a": ["freine {m} mètres avant la corde", "freine plus tôt"]},
 "frein_mou": {"e": "freinage trop doux", "k": ["Frein trop doux à l'entrée."],
  "o": ["Frein trop doux à l'entrée, appuie plus fort dès le début.", "Appuie plus fort sur le frein à l'entrée."],
  "r": ["Frein trop doux à l'entrée. Tape fort au début, puis relâche doucement."],
  "c": ["Écrase la pédale de frein ! Dès le début."],
  "a": ["freine plus fort dès l'entrée"]},
 "frein_absent": {"e": "pas de freinage", "k": ["Pas de frein à l'entrée."],
  "o": ["Pas de frein à l'entrée, freine {m} mètres avant la corde."], "r": ["Tu n'as pas freiné à l'entrée. Ici, il faut un vrai coup de frein."], "c": ["Et les freins ? Il en faut ici !"],
  "a": ["freine {m} mètres avant la corde", "pense à freiner à l'entrée"]},
 "arrivee_lente": {"e": "arrivée lente", "k": ["Trop lent à l'entrée."],
  "o": ["Trop lent à l'entrée, sors plus vite du virage d'avant."],
  "r": ["À l'entrée, il te manque {v} kilomètres-heure. Ça se gagne à la sortie du virage d'avant."],
  "c": ["Il te manque {v} kilomètres-heure à l'entrée ! Soigne le virage d'avant."],
  "a": ["garde ton élan jusqu'à l'entrée"]},
 "leve_tot": {"e": "pied levé trop tôt", "k": ["Pied levé trop tôt à l'entrée."],
  "o": ["Pied levé trop tôt à l'entrée, reste à fond.", "Tu as levé le pied {v} mètres avant de freiner, à l'entrée."],
  "r": ["À l'entrée, tu lèves le pied {v} mètres avant de freiner. Reste à fond, puis freine d'un coup."],
  "c": ["À fond jusqu'au freinage ! Tu lèves {v} mètres trop tôt."],
  "a": ["reste à fond jusqu'à {m} mètres de la corde", "reste à fond jusqu'à l'entrée"]},
 "braquage_tot": {"e": "volant tourné trop tôt", "k": ["Tu tournes trop tôt à l'entrée."],
  "o": ["Tu tournes trop tôt à l'entrée, patiente.", "Volant trop tôt à l'entrée, patiente un peu."],
  "r": ["Tu tournes {v} mètres trop tôt à l'entrée, et ça te ferme la sortie. Attends un peu."],
  "c": ["Patience à l'entrée ! Attends {v} mètres pour tourner."],
  "a": ["à l'entrée, tourne plus tard"]},
 "braquage_tard": {"e": "volant tourné trop tard", "k": ["Tu tournes trop tard à l'entrée."],
  "o": ["Tu tournes trop tard à l'entrée, tourne plus tôt.", "Volant trop tard à l'entrée, tourne plus tôt."],
  "r": ["Tu tournes {v} mètres trop tard à l'entrée. Tourne plus tôt, tu passeras plus près de la corde."],
  "c": ["Tourne plus tôt ! {v} mètres plus tôt."],
  "a": ["à l'entrée, tourne plus tôt"]},
 "retro_en_virage": {"e": "rapport descendu en virage", "k": ["Rapport descendu trop tard à l'entrée."],
  "o": ["Rapport descendu trop tard à l'entrée, finis avant de tourner."],
  "r": ["À l'entrée, tu descends encore les rapports en tournant. Finis avant de tourner, la voiture sera plus stable."],
  "c": ["Les rapports avant de tourner ! Pas pendant."],
  "a": ["à l'entrée, descends les rapports avant de tourner", "rapports avant de tourner"]},
 "corde_tot": {"e": "corde touchée trop tôt", "k": ["Tu touches la corde trop tôt."],
  "o": ["Tu touches la corde trop tôt, reste large plus longtemps à l'entrée."],
  "r": ["Tu touches la corde {v} mètres trop tôt. Reste large plus longtemps, tu accéléreras plus tôt."],
  "c": ["Pas si vite à l'intérieur ! La corde est {v} mètres plus loin."],
  "a": ["reste large plus longtemps à l'entrée"]},
 "corde_tard": {"e": "corde touchée trop tard", "k": ["Tu touches la corde trop tard."],
  "o": ["Tu touches la corde trop tard, rentre plus tôt.", "Corde trop tard, viens à l'intérieur plus tôt."],
  "r": ["Tu touches la corde {v} mètres trop tard. Viens à l'intérieur plus tôt."],
  "c": ["Rentre à l'intérieur ! {v} mètres plus tôt."],
  "a": ["viens plus tôt à la corde"]},
 "volant_corrige": {"e": "coups de volant", "k": ["Tourne plus franchement {ou}."],
  "o": ["Tourne le volant plus franchement {ou}."],
  "r": ["Tu donnes {v} coups de volant {ou}. Tourne plus franchement, une seule fois, et tiens."],
  "c": ["Plus franc, le volant, {ou} ! Tourne, et tiens."],
  "a": ["tourne le volant plus franchement {ou}", "tourne plus franchement {ou}"]},
 "frein_hesitant": {"e": "frein hésitant", "k": ["Frein hésitant à l'entrée."],
  "o": ["Frein hésitant à l'entrée, appuie une seule fois."], "r": ["À l'entrée, tu relâches le frein puis tu réappuies. Appuie fort une fois, puis relâche doucement."],
  "c": ["Un seul coup de frein à l'entrée !"], "a": ["à l'entrée, freine en une seule fois"]},
 "roue_libre": {"e": "ni frein ni gaz", "k": ["Ni frein ni gaz avant la corde."],
  "o": ["Ni frein ni gaz avant la corde, relâche le frein plus doucement."],
  "r": ["Avant la corde, {v} mètres sans frein ni gaz. Relâche le frein doucement, puis accélère tout de suite."],
  "c": ["Frein ou gaz, mais pas rien ! {v} mètres dans le vide avant la corde."],
  "a": ["avant la corde, relâche le frein doucement"]},
 "frein_et_gaz": {"e": "frein et gaz ensemble", "k": ["Frein et gaz ensemble à la corde."],
  "o": ["Frein et gaz ensemble à la corde, une pédale à la fois."], "r": ["À la corde, tu freines et tu accélères en même temps. Lâche bien le frein d'abord."],
  "c": ["Une pédale à la fois ! Lâche le frein d'abord."], "a": ["à la corde, lâche le frein avant d'accélérer"]},
 "corde_lente": {"e": "passage lent", "k": ["Trop lent à la corde."],
  "o": ["Trop lent à la corde, vise {vc}."],
  "r": ["Trop lent à la corde, il te manque {v}. Vise {vc}, et relâche le frein plus tôt à l'entrée."],
  "c": ["Laisse-la rouler ! Il te manque {v} kilomètres-heure à la corde."],
  "a": ["vise {vc} à la corde, relâche le frein plus tôt à l'entrée", "vise {vc} à la corde"]},
 "corde_trop_vite": {"e": "passage trop rapide", "k": ["Trop vite à la corde."],
  "o": ["Trop vite à la corde, vise {vc}."], "r": ["Trop vite à la corde de {v} kilomètres-heure. Ralentis plus, tu sortiras plus vite."],
  "c": ["Doucement à la corde ! {v} kilomètres-heure de trop."], "a": ["vise {vc} à la corde, freine un peu plus à l'entrée", "vise {vc} à la corde"]},
 "rapport_bas": {"e": "rapport trop bas", "k": ["Rapport trop bas {ou}."],
  "o": ["Rapport trop bas {ou}, reste en {rang}.", "Rapport trop bas {ou}, il fallait la {rang}."],
  "r": ["Rapport trop bas {ou}. Reste en {rang}, la voiture patinera moins."],
  "c": ["Un rapport de plus {ou} ! La {rang}."], "a": ["reste en {rang} {ou}"]},
 "rapport_haut": {"e": "rapport trop haut", "k": ["Rapport trop haut {ou}."],
  "o": ["Rapport trop haut {ou}, descends en {rang}.", "Rapport trop haut {ou}, il fallait la {rang}."],
  "r": ["Rapport trop haut {ou}. Descends en {rang}, tu repartiras plus fort."],
  "c": ["Un rapport de moins {ou} ! La {rang}."], "a": ["descends en {rang} {ou}"]},
 "gaz_tard": {"e": "gaz trop tard", "k": ["Gaz trop tard en sortie."],
  "o": ["Gaz trop tard en sortie, accélère dès la corde."],
  "r": ["En sortie, tu attends {v} mètres de trop pour accélérer. Remets les gaz dès la corde, doucement."],
  "c": ["Accélère ! Tu attends {v} mètres pour rien en sortie."], "a": ["remets les gaz dès la corde"]},
 "volant_sortie": {"e": "volant encore tourné", "k": ["Volant encore tourné en sortie."],
  "o": ["Volant encore tourné en sortie, redresse plus tôt.", "Ouvre le volant en sortie, prends toute la piste."],
  "r": ["En sortie, ton volant est encore tourné. Redresse et prends toute la largeur, tu pourras accélérer."],
  "c": ["Ouvre le volant ! Toute la piste est à toi en sortie."], "a": ["en sortie, redresse le volant", "redresse le volant en sortie"]},
 "frein_sortie": {"e": "frein en sortie", "k": ["Tu refreines en sortie."],
  "o": ["Tu refreines en sortie. Entre un peu moins vite."], "r": ["Tu refreines en sortie, l'entrée était trop rapide. Entre moins vite, et accélère une seule fois."],
  "c": ["Pas de frein en sortie ! Entre moins vite."], "a": ["en sortie, ne refreine pas"]},
 "gaz_absent": {"e": "pas de gaz en sortie", "k": ["Tu n'accélères pas en sortie."],
  "o": ["Tu n'accélères pas en sortie, remets les gaz."], "r": ["Tu n'accélères pas vraiment en sortie. Remets les gaz dès la corde."], "c": ["Accélère en sortie ! Vas-y."], "a": ["accélère franchement en sortie"]},
 "gaz_hesitant": {"e": "gaz hésitant", "k": ["Gaz hésitant en sortie."],
  "o": ["Gaz hésitant en sortie, accélère en une seule fois.", "En sortie, tu relèves le pied. Accélère en une fois."],
  "r": ["En sortie, tu relèves le pied {v} fois. Attends un peu, puis accélère sans revenir en arrière."],
  "c": ["Une seule accélération en sortie ! Et tu tiens."], "a": ["en sortie, accélère en une seule fois"]},
 "patinage": {"e": "ça patine", "k": ["Ça patine en sortie."],
  "o": ["Ça patine en sortie, accélère plus doucement.", "L'arrière patine en sortie, dose mieux les gaz."],
  "r": ["Ça patine beaucoup en sortie. Redresse d'abord le volant, puis accélère doucement."],
  "c": ["Doucement sur les gaz en sortie ! L'arrière s'échappe."], "a": ["accélère plus doucement en sortie"]},
 "sortie_lente": {"e": "sortie lente", "k": ["Trop lent en sortie."],
  "o": ["Trop lent en sortie, accélère dès la corde."],
  "r": ["En sortie, il te manque {v} kilomètres-heure. Redresse plus tôt, puis pied à fond.", "Trop lent en sortie de {v} kilomètres-heure. Ça se paie sur toute la ligne droite."],
  "c": ["La sortie, Yado ! Il te manque {v} kilomètres-heure."], "a": ["en sortie, accélère plus tôt"]},
 "plein_tard": {"e": "à fond trop tard", "k": ["Trop lent en sortie."], "o": ["Trop lent en sortie, accélère dès la corde."], "r": ["Trop lent en sortie, accélère dès la corde."], "c": ["Accélère en sortie ! Vas-y."], "a": ["accélère franchement en sortie"]},
 "limiteur": {"e": "limiteur", "k": ["Tu touches le limiteur en sortie."],
  "o": ["Tu touches le limiteur en sortie, monte le rapport plus tôt."], "r": ["En sortie, le moteur tape au maximum. Monte le rapport plus tôt."], "c": ["Monte le rapport en sortie ! Le moteur hurle."], "a": ["monte le rapport plus tôt en sortie"]},
 "rapport_court": {"e": "rapport monté trop tôt", "k": ["Rapport monté trop tôt en sortie."],
  "o": ["Rapport monté trop tôt en sortie, laisse monter le moteur."], "r": ["En sortie, tu montes les rapports trop tôt. Laisse monter le moteur, il pousse plus fort en haut."], "c": ["Laisse-le chanter en sortie ! Tu changes trop tôt."], "a": ["laisse monter le moteur en sortie"]},
}
BIEN = {"vert": ["Très beau virage.", "Voilà, refais-le pareil.", "Excellent, rien à changer.", "Ça, c'est le bon rythme."], "vert_pale": ["C'est bien, continue.", "Bon virage.", "Bien joué, encore un peu."]}
PROGRES = 4
BRAVO = ["C'est mieux !", "Tu progresses !", "Bien joué !", "Voilà, ça vient !"]
MOMENT = {"entree": "À l'entrée", "corde": "À la corde", "sortie": "En sortie"}

def reperes(fiche, longueur_m):
    from arbre_virage import bon_rapport
    try:
        m = ((fiche["corde"]["npos"] - fiche["entree"]["npos_freinage"]) % 1.0) * longueur_m; vc, vs = fiche["corde"]["vitesse_kmh"], fiche["sortie"]["vitesse_kmh"]
        return {"m": max(10, int(m / 10 + 0.5) * 10), "vc": int(vc / 5 + 0.5) * 5, "vs": int(vs / 5 + 0.5) * 5, "re": bon_rapport(vc), "rs": bon_rapport(vs, 13300)}
    except Exception: return None
def rapports_dits(r):
    if not r: return ""
    return "Passe en %s, sors en %s." % (RANG[r["re"]], RANG[r["rs"]]) if r["re"] != r["rs"] else "Reste en %s." % RANG[r["re"]]
BON = 80

def duree(texte):
    'Voir CLAUDE.md.'
    return 0.0500 * len(texte) + 0.57 * (texte.count(".") + texte.count("!")) + 0.23 * texte.count(":") + 0.31 * texte.count(",") + 0.60

LIEU = {"entree": "à l'entrée", "corde": "à la corde", "sortie": "en sortie"}
_DIT = {"entree": r"entrée", "corde": r"corde|intérieur", "sortie": r"sortie"}
def situer(texte, d, court=False):
    """La remarque avec son endroit : en tête, sauf si elle le dit déjà dans ses premiers mots."""
    m = d.get("moment")
    if m not in LIEU: return texte
    if re.search(_DIT[m], texte, re.I): return texte
    l = LIEU[m]; return l[0].upper() + l[1:] + " : " + texte[0].lower() + texte[1:]

RAFALE = {"frein_tot": "frein trop tôt", "frein_tard": "frein trop tard", "frein_mou": "frein trop doux", "frein_absent": "pas de frein", "arrivee_lente": "trop lent", "leve_tot": "pied levé trop tôt", "braquage_tot": "volant trop tôt", "braquage_tard": "volant trop tard",
          "retro_en_virage": "rapports trop tard", "corde_tot": "touchée trop tôt", "corde_tard": "touchée trop tard", "volant_corrige": "volant hésitant", "frein_hesitant": "frein hésitant", "roue_libre": "ni frein ni gaz", "frein_et_gaz": "frein et gaz ensemble",
          "corde_lente": "trop lent", "corde_trop_vite": "trop vite", "rapport_bas": "rapport trop bas", "rapport_haut": "rapport trop haut", "gaz_tard": "gaz trop tard", "volant_sortie": "volant encore tourné", "frein_sortie": "tu refreines", "gaz_absent": "pas de gaz",
          "gaz_hesitant": "gaz hésitant", "patinage": "ça patine", "sortie_lente": "trop lent", "limiteur": "limiteur", "rapport_court": "rapport trop tôt", "plein_tard": "à fond trop tard"}
PHASES = (("entree", "Entrée"), ("corde", "Corde"), ("sortie", "Sortie")); REPROCHE = 80
ORDINAL = {1: "Première", 2: "Deuxième", 3: "Troisième", 4: "Quatrième", 5: "Cinquième", 6: "Sixième", 7: "Septième", 8: "Huitième"}
def rappel_(mo, code):
    'La faute de la dernière fois, dite AVANT le virage .'
    if code == "patinage": return "Volant droit d'abord, gaz ensuite."
    x = RAFALE[code]; return "La dernière fois, %s%s." % (x, " " + LIEU[mo] if x in ("trop lent", "trop vite", "volant hésitant") else "")
def duree_rafale(t):
    """La vraie durée quand les sons sont prêts (« Corde, trop lent. » : 1,0 s, l'estimation disait 1,6) ; sinon l'estimation."""
    try: import voix_pocket as V; d = V.duree_collee(t)
    except Exception: d = None
    return d if d is not None else 0.0353 * len(t) + 0.47 * t.count(".") + 0.49
class Parlotte:
    def rapport_mini(self, fiche, budget_s=9.0, dernier=None):
        'AVANT le virage :'
        g = fiche.get("rapport_corde")
        if not g: return ""
        c = "%s %s." % (ORDINAL[g], "à l'entrée" if fiche.get("rapport_ou") == "entree" else "à la corde"); l = "Virage suivant, " + c.lower()
        dernier = __import__("plein_gaz").sans_rappel(fiche["nom"], dernier, getattr(self, "dernier", None)); q = min((self.pires(dernier) if dernier else {}).items(), key=lambda z: z[1][0], default=None); r = " " + rappel_(q[0], q[1][1]) if q else ""
        return next((t for t in map(CC.garder, ((l + r, c + r) if r else ()) + (l, c)) if t and duree_rafale(t) <= budget_s), "")
    @staticmethod
    def pires(arbre, tout=False):
        '{phase :'
        pire = {}
        for d in arbre.get("defauts") or []:
            m = d.get("moment"); n = d.get("note") if d.get("note") is not None else 50
            if m in ("entree", "corde", "sortie") and d["code"] in RAFALE and n < REPROCHE and not d.get("tu") and (tout or CC.permis(d["code"])) and (m not in pire or d.get("rang", n) < pire[m][0]): pire[m] = (d.get("rang", n), d["code"])
        return pire
    def rafale(self, arbre, budget_s=9.0):
        """« 56. Entrée, frein trop tôt. Corde, trop lent. Sortie, gaz trop tard. » : le pire de chaque phase ; s'il manque du temps, la phase la moins mauvaise saute."""
        pire = self.pires(arbre); rate = bool(pire)
        while True:
            t = "%d." % arbre["note"] + "".join(" %s, %s." % (nom, RAFALE[pire[m][1]]) for m, nom in PHASES if m in pire)
            if duree_rafale(t) <= budget_s or not pire: break
            pire.pop(max(pire, key=lambda m: pire[m][0]))
        if len(t) < 5 and not rate and arbre["note"] >= 90 and not self.pires(arbre, True) and duree_rafale(t + " Parfait.") <= budget_s: t += " Parfait."
        return t
    def __init__(self, fichier_memoire=None):
        self.tours = {}; self.dernier = {}; self.fichier = fichier_memoire; self.rep = None
        if fichier_memoire and os.path.exists(fichier_memoire):
            try: self.dernier = json.load(open(fichier_memoire, encoding="utf-8"))
            except Exception: self.dernier = {}
            for m in self.dernier.values():
                if isinstance(m, dict) and m.get("v", 1) < 2: m["defauts"] = [d for d in m.get("defauts", []) if not str(d.get("code", "")).startswith("rapport_")]

    def _prend(self, code, cle, d):
        liste = B[code].get(cle) or B[code]["o"]; i = self.tours.get((code, cle), 0); self.tours[(code, cle)] = i + 1; rp = self.rep or {}
        if not rp: liste = [x for x in liste if "{m}" not in x and "{vc}" not in x] or [x for x in B[code]["k"]]
        t = liste[i % len(liste)]
        x = t.format(m=rp.get("m"), vc=rp.get("vc"), v=d.get("valeur"), ou=LIEU.get(d.get("moment"), "à la corde"), rang=RANG.get(d.get("valeur") if d.get("unite") == "rapport" else 0, "le bon rapport"))
        return x if cle == "a" else situer(x, d, court=cle == "k")

    def remarque(self, d, ton="pro"):
        rouge = d["couleur"] == "rouge"
        return self._prend(d["code"], ("c" if ton == "cine" else "r") if rouge else "o", d)

    def tete(self, arbre, court=False):

        x = "%s, %d." % (arbre["dire"], arbre["note"]); av = getattr(self, "avant_note", None)
        if court or av is None or arbre["note"] < av + PROGRES: return x
        return x + " " + BRAVO[arbre["note"] % len(BRAVO)]

    def apres(self, arbre, budget_s=5.0, ton="pro", max_remarques=2):
        """La phrase d'après virage. budget_s = le temps libre avant la prochaine annonce ou le prochain freinage."""
        self.avant_note = (self.dernier.get(arbre["nom"]) or {}).get("note"); self.memoriser(arbre); t = self.tete(arbre)
        if duree(t) > budget_s: t = self.tete(arbre, court=True)
        if not arbre["defauts"]:
            l = BIEN.get(arbre["couleur"], BIEN["vert_pale"]); i = self.tours.get("bien", 0); self.tours["bien"] = i + 1
            x = t + " " + l[i % len(l)]; return x if duree(x) <= budget_s else t

        d = arbre["defauts"][0]; rouge = d["couleur"] == "rouge"; cle = "o"
        if arbre["note"] >= BON and not rouge: return t
        court = self.tete(arbre, court=True)
        r = self._qui_tient(d, cle, budget_s, (t, court, ""))
        if r is None:
            n = len(B[d["code"]]["a"]); sv = self.tours.get((d["code"], "a"), 0)
            for k in range(n):
                self.tours[(d["code"], "a")] = k; x = self._prend(d["code"], "a", d); x = x[0].upper() + x[1:] + "."
                if duree(x) <= budget_s: r = x; break
            self.tours[(d["code"], "a")] = sv
        if r is None: return court
        for d2 in arbre["defauts"][1:max_remarques]:
            x = self._voir(d2, "r" if d2["couleur"] == "rouge" else "o")
            if duree(r + " " + x) > budget_s: break
            r += " " + self.remarque(d2)
        return r

    def _voir(self, d, cle, saut=0):
        """La tournure qui viendrait, sans la consommer."""
        c = (d["code"], cle); i = 0 if cle in ("k", "o", "a") else self.tours.get(c, 0); self.tours[c] = i + saut; x = self._prend(d["code"], cle, d); self.tours[c] = i; return x

    def _qui_tient(self, d, cle, budget_s, tetes):
        """« tête + tournure » qui tient dans le budget : tête complète d'abord, puis courte ; tournures à tour de rôle. None si rien ne tient."""
        n = 1 if cle in ("k", "o", "a") else len(B[d["code"]].get(cle) or B[d["code"]]["o"])
        for te in tetes:
            for k in range(n):
                x = (te + " " + self._voir(d, cle, k)).strip()
                if duree(x) <= budget_s and n == 1: return x
                if duree(x) <= budget_s: self.tours[(d["code"], cle)] = self.tours.get((d["code"], cle), 0) + k + 1; return x
        return None

    def memoriser(self, arbre):
        self.dernier[arbre["nom"]] = {"v": 2, "note": arbre["note"], "defauts": [{k: d[k] for k in ("code", "valeur", "unite", "couleur", "moment", "note", "rang", "perdu_s") if k in d} for j, d in enumerate(arbre["defauts"]) if j < 3 or d["code"] == "plein_tard"]}
        if self.fichier:
            try:
                with open(self.fichier + ".part", "w", encoding="utf-8") as o: json.dump(self.dernier, o, ensure_ascii=False, indent=1)
                os.replace(self.fichier + ".part", self.fichier)
            except Exception: pass

    def avant(self, fiche, max_points=2, seuil_couleurs=("rouge", "orange"), note_max=None, budget_s=None):
        """L'annonce avant le virage : seulement s'il y avait un défaut orange ou rouge au passage d'avant. Sinon None."""
        m = self.dernier.get(fiche["nom"]);
        if not m: return None
        pts = [d for d in m["defauts"] if d["couleur"] in seuil_couleurs and (note_max is None or (d.get("note") or 0) < note_max)][:max_points]
        if not pts: return None
        if budget_s is not None:
            nom = fiche.get("dire", fiche["nom"])
            d = pts[0]; n = len(B[d["code"]]["a"]); b = budget_s * 0.90 - duree(".") + 0.6
            for k in range(n):
                self.tours[(d["code"], "a")] = k; x = nom + " : " + self._prend(d["code"], "a", d); self.tours[(d["code"], "a")] = 0
                if duree(x + ".") <= b:
                    r = "" if d["code"].startswith("rapport") else rapports_dits(self.rep)
                    return x + ". " + r if r and duree(x + ". " + r) <= b else x + "."
            return None
        cons = []
        for d in pts:
            c = self._prend(d["code"], "a", d)
            if c not in cons: cons.append(c)
        return "%s : %s." % (fiche.get("dire", fiche["nom"]), ", ".join(cons))

    def detail(self, arbre):
        """Le compte rendu complet (« Marco, virage précédent » ou fin de tour) : les 4 sujets, puis chaque défaut avec son moment."""
        t = "%s : %d sur 100. " % (arbre["dire"], arbre["note"])
        su = [(arbre["sujets"][s], n) for s, n in (("trajectoire", "la trajectoire"), ("freinage", "le freinage"), ("proprete", "la propreté"), ("vitesse", "la vitesse"), ("rapports", "les rapports")) if arbre["sujets"].get(s) is not None]
        if su: t += "Le mieux : %s, %d. Le moins bien : %s, %d." % (max(su)[1], max(su)[0], min(su)[1], min(su)[0])
        for d in arbre["defauts"][:1]:
            r = self._prend(d["code"], "r" if d["couleur"] == "rouge" else "o", d)
            t += " " + r
        return t

def toutes_les_phrases():
    """Toutes les tournures, valeurs d'exemple remplies : pour l'audit de la voix."""
    out = []
    for code, b in B.items():
        for cle in ("k", "o", "r", "c", "a"):
            for t in b.get(cle, []): out.append((code, cle, t.format(m=120, vc=165, v=15, ou="à la corde", rang="troisième")))
    for c, l in BIEN.items():
        for t in l: out.append(("bien", c, t))
    return out
