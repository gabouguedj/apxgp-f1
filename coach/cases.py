# -*- coding: utf-8 -*-
'LES CASES DU COACH .'
import json, os, re, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); sys.path.insert(0, ICI) if ICI not in sys.path else None
VIRAGE = ("trajectoires", "freinage", "gaz")
CASE = {**{c: "freinage" for c in ("frein_tot", "frein_tard", "frein_mou", "frein_absent", "frein_hesitant", "frein_sortie", "roue_libre", "frein_et_gaz")},
        **{c: "gaz" for c in ("gaz_tard", "gaz_absent", "gaz_hesitant", "patinage", "plein_tard", "sortie_lente", "relance_molle", "leve_tot")}}
SUJET = {"freinage": "freinage", "gaz": "gaz", "trajectoire": "trajectoires", "vitesse": "trajectoires", "rapports": "trajectoires"}
def case(code): return CASE.get(code, "trajectoires")

_lu = [0.0, frozenset()]
def _travail():
    """Le sujet choisi sur la page Entraînement pour CETTE séance : il l'a demandé, sa case compte comme cochée [C]."""
    try:
        m = json.load(open(os.path.join(RAC, "MODE_ACTIF"), encoding="utf-8")); x = json.load(open(os.path.join(RAC, "lanceur", "entrainement_en_cours.json"), encoding="utf-8")); q = x["demande"]
        if str(m.get("seance", "")) == x["seance"] and q["genre"] == "decouverte": return set(VIRAGE)
        return {SUJET[s] for s in str(q["sujet"]).split("+") if s in SUJET} if str(m.get("seance", "")) == x["seance"] and q["genre"] == "sujet" else set()
    except Exception: return set()
def coupees():
    """Les cases de virage décochées. Relu au plus toutes les secondes."""
    if not 0 <= time.time() - _lu[0] < 1.0:
        _lu[0] = time.time()
        try: import reglages; S = reglages.lire()["sujets"]; x = {k for k in VIRAGE if not S.get(k, True)}; _lu[1] = frozenset(x - _travail()) if x else frozenset()
        except Exception: _lu[1] = frozenset()
    return _lu[1]
def permis(code): C = coupees(); return not C or case(code) not in C

AVEC_SUIVANT, AVEC_AVANT = "suivant", "avant"
_b = {}
def _banque():
    """{phrase en minuscules : {cases}} pour les phrases fixes, et [(motif, case)] pour celles qui contiennent un chiffre."""
    if _b: return _b
    import parlotte as P, specialite as SP; F, M = {}, []
    def ranger(t, k):
        for x in re.split(r"(?<=[.!?]) ", t):
            x = _net(x)
            if "{" in x: M.append((re.compile(re.sub(r"\\\{\w+\\\}", ".+?", re.escape(x))), k))
            else: F.setdefault(x, set()).add(k)
    for s, q in SP.F.items():
        for mo in SP.OU:
            for c, fait, faire, prochain in q[mo]: [ranger(x, case(c)) for x in (fait, faire, prochain)]
            ranger(q["bien"][mo], SUJET[s])
        ranger(q["base"], SUJET[s]); ranger(q["doux"], SUJET[s])
    for c, q in P.B.items():
        for k in "korca": [ranger(x, case(c)) for x in q.get(k, [])]
    _b["f"], _b["m"], _b["raf"] = F, M, {}
    for c, x in list(P.RAFALE.items()) + list(SP.RAPIDE.items()): _b["raf"].setdefault(x, set()).add(c)
    _b["nuls"] = {_net(x) for x in P.BRAVO + P.BIEN["vert"] + P.BIEN["vert_pale"] + ["Parfait.", "Rien à corriger.", "Le reste est bon.", "Refais pareil."]}
    try: _b["conseils"] = {_net(x["conseil"]): x["case"] for V in json.load(open(os.path.join(ICI, "CONSEILS_FAUTES.json"), encoding="utf-8"))["circuits"].values() for L in V.values() for x in L}
    except Exception: _b["conseils"] = {}
    return _b
def _net(x):
    x = x.strip().lower().rstrip(".!? "); return re.sub(r"^(à l'entrée|à la corde|en sortie|virage suivant)(, | : )", "", x)
LENT = {"entrée": "arrivee_lente", "corde": "corde_lente", "sortie": "sortie_lente", "à l'entrée": "arrivee_lente", "à la corde": "corde_lente", "en sortie": "sortie_lente"}
def _rafale(mots, ou):
    C = _banque()["raf"].get(mots) or set()
    if mots == "trop lent": return case(LENT.get(ou, "corde_lente"))
    k = {case(c) for c in C}; return k.pop() if len(k) == 1 else "trajectoires" if k else None
def case_de(m):
    """La case d'un morceau de phrase ; AVEC_SUIVANT ou AVEC_AVANT s'il ne veut rien dire tout seul ; None : inconnu."""
    B = _banque(); x = m.strip().lower().rstrip(".!? ")
    if x == "le virage d'avant" or x.startswith("attention, "): return AVEC_SUIVANT
    if _net(m) in B["nuls"] or re.fullmatch(r"\d+ points de mieux", x): return AVEC_AVANT
    q = re.fullmatch(r"(?:(.+), )?\d+", x)
    if q: return SUJET.get(q[1], "trajectoires")
    q = re.fullmatch(r"(entrée|corde|sortie), (.+)", x)
    if q: return _rafale(re.sub(r"\b(deuxième|troisième|quatrième|cinquième|sixième|septième)\b", "{g}", q[2]), q[1])
    q = re.fullmatch(r"la dernière fois, (.+?)(?: (à l'entrée|à la corde|en sortie))?", x)
    if q: return _rafale(q[1], q[2])
    if x.startswith("volant droit d'abord"): return "gaz"
    if re.search(r"^(première|deuxième|troisième|quatrième|cinquième) corde, ", x): return "trajectoires"
    y = _net(m); y = y if y in B["conseils"] or y in B["f"] else _net(y.split(" : ", 1)[-1])
    if y in B["conseils"]: return B["conseils"][y]
    if y.startswith("remets les gaz "): return "gaz"
    if re.match(r"freine \d+ mètres avant la (première )?corde", y): return "freinage"
    if re.fullmatch(r"(premi|deuxi|troisi|quatri|cinqui|sixi|septi|huiti)ème? (à l'entrée|à la corde)|première (à l'entrée|à la corde)|\d+ (à la corde|en sortie)|tourne \d+ mètres avant la corde|(passe|reste|ressors) en \w+(, sors en \w+)?", y): return "trajectoires"
    for k in (B["f"].get(y), {c for r, c in B["m"] if r.fullmatch(y)}):
        if k: return next(iter(k)) if len(k) == 1 else AVEC_AVANT
    return None
def morceaux(texte):
    """[(morceau, sa case)] : les inconnus et les morceaux d'accompagnement ont déjà reçu la case du voisin."""
    L = [m for m in re.split(r"(?<=[.!?])\s+", texte) if m]; K = [case_de(m) for m in L]; n = len(L)
    for i in range(n - 1, -1, -1):
        if K[i] == AVEC_SUIVANT or K[i] is None and i + 1 < n and re.match(r"(Entrée|Corde|Sortie), ", L[i + 1]): K[i] = K[i + 1] if i + 1 < n and K[i + 1] in VIRAGE else "trajectoires"
    for i in range(n):
        if K[i] not in VIRAGE: K[i] = K[i - 1] if i else "trajectoires"
    return list(zip(L, K))
def garder(texte, sans=None):
    """Le texte sans les morceaux décochés ; "" s'il ne reste rien. sans : les cases coupées (bancs)."""
    C = coupees() if sans is None else sans
    if not C or not texte: return texte
    X = morceaux(texte); G = [(m, k) for m, k in X if k not in C]
    if len(G) < len(X): G = [(m, k) for m, k in G if m not in ("Le reste est bon.", "Parfait.", "Rien à corriger.")]
    return " ".join(m for m, _ in G)
def trier(evenements, coach):
    """Sur ce que rend coach_arbre.mesure() : [(sujet, phrase, journal)]. Rend la même liste (le même objet) quand tout est coché."""
    C = coupees()
    if not C: return evenements
    out = []
    for s, x, j in evenements:
        if not x: out.append((s, x, j)); continue
        y = garder(x, C); q = coach.quoi.pop(x, None)
        if y != x: from specialite import duree; coach.parle -= duree(x) - duree(y) if y else duree(x) + .6
        if not y: out.append((None, None, "%s | décoché : %s" % (j, x))); continue
        if q: coach.quoi[y] = q
        k = morceaux(y)[0][1]; out.append((s if s.endswith("_bien") and k == "trajectoires" else k if k not in _decochees() else "virage_choisi", y, j if y == x else "%s | sans : %s" % (j, " ".join(m for m, z in morceaux(x) if z in C))))
    return out
def _decochees():
    """Décochées dans le fichier, même si l'entraînement choisi les force : l'enregistreur, lui, ne regarde que le fichier."""
    try: import reglages; S = reglages.lire()["sujets"]; return {k for k in VIRAGE if not S.get(k, True)}
    except Exception: return set()
if __name__ == "__main__": [print("%-13s %s" % (k, m)) for m, k in morceaux(" ".join(sys.argv[1:]))]
