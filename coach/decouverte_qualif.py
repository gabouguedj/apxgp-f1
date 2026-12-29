# -*- coding: utf-8 -*-
'DEUX MODES DE MARCO .'
import json, os, re, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); FICHIER = os.path.join(RAC, "sauvegarde", "DECOUVERTE.json")
MODES = ("decouverte", "qualif")
BON, FOIS = 70, 2
RATE = 50
AVANCE_S = 1.2
SURETE_S = .15
DANGER_M = 25
MINI_PERTE_S = .05; SUITE_S = 45.0
def _js(p, d=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except Exception: return d
def net(n): return str(n).replace(" [C]", "")

def choisi(reglages_d=None):
    """« decouverte », « qualif » ou "" : la page Entraînement, ou un ordre donné à Marco pendant CETTE partie. Le dernier choix gagne. Un vieux réglage ne compte jamais : le silence de la qualif ne doit pas revenir le lendemain."""
    if os.environ.get("ACE_MODE_ESSAI") is not None: return os.environ["ACE_MODE_ESSAI"]
    m = _js(os.path.join(RAC, "MODE_ACTIF"), {}) or {}; r = reglages_d or {}
    try: dep = time.mktime(time.strptime(m["depuis"], "%Y-%m-%d %H:%M:%S"))
    except Exception: return ""
    if (r.get("mode_coach_t") or 0) >= dep: return r.get("mode_coach") if r.get("mode_coach") in MODES else ""
    x = _js(os.path.join(RAC, "lanceur", "entrainement_en_cours.json"), {}) or {}; g = (x.get("demande") or {}).get("genre")
    return g if g in MODES and x.get("seance") and str(m.get("seance", "")) == x["seance"] else ""
def tait(coach, genre, sujet=None):
    """Ce que la voix ne dit pas dans ces deux modes. Toujours permis : la sécurité, les réponses, l'histoire."""
    m = coach.mode() if coach is not None and getattr(coach, "actif", False) else ""
    if m == "qualif": return genre not in ("securite", "reponse", "scenario") and (genre, sujet) != ("bilan", "chronos")
    return m == "decouverte" and (sujet == "chronos" or genre in ("recompense", "compliment", "depart", "rappel"))

def lire_su(circuit): return dict((_js(FICHIER, {}) or {}).get(circuit) or {})
def ecrire_su(circuit, d):
    T = _js(FICHIER, {}) or {}; T[circuit] = d
    try:
        os.makedirs(os.path.dirname(FICHIER), exist_ok=True); p = "%s.%d.part" % (FICHIER, os.getpid())
        with open(p, "w", encoding="utf-8") as f: json.dump(T, f, ensure_ascii=False, indent=1)
        os.replace(p, FICHIER)
    except Exception as e: print("découverte : pas gardée", repr(e), flush=True)
def sus(circuit, noms): d = lire_su(circuit); return [n for n in noms if d.get(net(n), 0) >= FOIS]

def _lettres(n): from bilan_tour import lettres; return lettres(n)
def _maj(t): return t[0].upper() + t[1:]
SENS = {"gauche": "À gauche.", "droite": "À droite."}; PUIS = "Juste après."; ALERTE = "Entrée, frein trop tard."; RAPPEL = "La dernière fois, frein trop tard."
FINI = "Tu connais le circuit, on passe au travail."; AUCUN = "On découvre encore, continue comme ça."; REVOIR = "À revoir."
def connus(n): return AUCUN if not n else "Tu connais %s virage%s." % ("un" if n == 1 else _lettres(n), "s" if n > 1 else "")
def restent(n): return {1: "Plus qu'un.", 2: "Plus que deux.", 3: "Plus que trois."}.get(n, "")
def derriere(s):
    """L'écart avec son record, au dixième ; au-delà d'une seconde, le chiffre est à l'écran."""
    d = int(round(s * 10)); return "Pareil que ton record." if d < 1 else "%s derrière ton record." % _maj("un dixième" if d == 1 else "%s dixièmes" % _lettres(d) if d < 10 else "une seconde" if d == 10 else "plus d'une seconde")
def gagne(s): d = int(round(s * 10)); return "" if d < 1 else "%s de mieux." % _maj("un dixième" if d == 1 else "%s dixièmes" % _lettres(d) if d < 10 else "plus d'une seconde")
def contre_ia(s): d = int(round(s)); return "Tu bats l'IA !" if s <= 0 else "L'IA est juste devant." if d < 1 else "L'IA est %s devant." % ("une seconde" if d == 1 else "%s secondes" % _lettres(d) if d <= 5 else "loin")
ANNONCES = {"decouverte": "Mode découverte. Je t'annonce chaque virage.", "qualif": "Mode qualif. Je me tais jusqu'à la ligne."}
_FIXES = set()
def fixes():
    """Les bouts propres à ces deux modes, les mêmes sur tous les circuits."""
    if not _FIXES: _FIXES.update(list(SENS.values()) + [PUIS, FINI, AUCUN, REVOIR] + [connus(n) for n in range(1, 29)] + [restent(n) for n in (1, 2, 3)] + [derriere(k / 10) for k in range(12)] + [gagne(k / 10) for k in range(1, 12)] + [contre_ia(k) for k in range(7)] + ["L'IA est juste devant."] + [b for t in ANNONCES.values() for b in re.split(r"(?<=\.) ", t)])
    return _FIXES
def phrases(dossier):
    """Tous les bouts à fabriquer d'avance pour ce circuit ; la plupart existent déjà."""
    I = _js(os.path.join(dossier, "IDEAL_VIRAGES.json"), {}) or {}; K = (_js(os.path.join(dossier, "CONSEILS_VIRAGES.json"), {}) or {}).get("virages", {}); out = sorted(fixes()) + [ALERTE, RAPPEL]
    from parlotte import reperes
    for f in I.get("virages", []): r = reperes(f, I["longueur_m"]); out += [f["dire"] + "."] + (["Freine %d mètres avant la corde." % r["m"]] if r else []) + ([rapport(f)] if rapport(f) else []) + [x for x in (K.get(net(f["nom"])) or {}).get("conseils") or [] if not x.startswith("Vise ")]
    vu = set(); return [x for x in out if not (x in vu or vu.add(x))]
def est(t):
    """Vrai si la phrase vient d'ici : sa durée est alors celle des sons, pas l'estimation du bilan."""
    return any(b in fixes() for b in re.split(r"(?<=[.!]) ", t or ""))
def rapport(f): from parlotte import ORDINAL; g = f.get("rapport_corde"); return "%s %s." % (ORDINAL[g], "à l'entrée" if f.get("rapport_ou") == "entree" else "à la corde") if g else ""
def duree(t): from specialite import duree as d; return d(t)
def _a_sa_voix(t):
    try: import voix_pocket as V; return V.duree_collee(t) is not None
    except Exception: return all(__import__("voix_pocket").trouver(__import__("voix_pocket").ecrit(b)) for b in re.split(r"(?<=[.!]) ", t))

class Decouverte:
    def __init__(s, coach):
        import regie
        s.c = coach; s.circuit = os.path.basename(coach.dossier); s.zones = regie.freinages(coach); s.su = lire_su(s.circuit); s.fini = False; s.dits = set(); s.tour = coach.tour; s.att = None; s.passes = 0; s.danger = set(); s._f = {}; s.journal = []; s.quitte = None
        if not [n for n in s.noms() if s.bons(n) < FOIS]: s.su = {}; ecrire_su(s.circuit, {})
        C = _js(os.path.join(coach.dossier, "CARTE.json"), {}) or {}; S = {net(x.get("nom")): x.get("sens") for x in C.get("virages", [])}
        s.sens = {f["nom"]: SENS.get(f.get("sens") or S.get(net(f["nom"])) or next((k for k in SENS if k in str(f.get("type") or "")), None), "") for f in coach.fiches}
        s.colle = {}
        for a, b in zip(coach.fiches, coach.fiches[1:]):
            if s._temps(a["sortie"]["npos"], b["entree"]["npos_freinage"], a["sortie"]["vitesse_kmh"]) < .35 + .1 + SURETE_S + duree((s.sens[b["nom"]] + " " + rapport(b)).strip()): s.colle[a["nom"]] = b
    def _temps(s, a, b, v):
        if (b - a) % 1.0 > .9: return 0.0
        try: import tours_ia as TI; t = TI.temps(s.c.dossier, a, b)
        except Exception: t = None
        return t if t is not None else ((b - a) % 1.0) * s.c.L / (max(v, 60.0) / 3.6)
    def noms(s): return [f["nom"] for f in s.c.fiches if f["nom"] not in (getattr(s.c, "hors", None) or ())]
    def bons(s, n): return s.su.get(net(n), 0)
    def noter(s, a):
        """La note définitive d'un virage : gardée, jamais dite."""
        n = net(a["nom"]); s.passes += 1; k = s.su.get(n, 0); q = a.get("note_style") or a["note"]; s.su[n] = min(k + 1, FOIS + 1) if q >= BON else FOIS if q < RATE and k > FOIS else k
        if s.su[n] != k: ecrire_su(s.circuit, s.su)
    def _formes(s, f):
        """Ce qu'il peut dire de ce virage, du plus complet au plus court ; [] si le virage est bien su."""
        n = f["nom"]; k = s.bons(n); g = s.colle.get(n); kg = s.bons(g["nom"]) if g is not None and g["nom"] in s.noms() else FOIS + 1; j = lambda *x: " ".join(y for y in x if y)
        X = j(PUIS, s.sens[g["nom"]] if kg < FOIS else "", rapport(g)) if g is not None and kg <= FOIS else ""; al = n in s.danger
        if k > FOIS and not X and not al: return []
        R = rapport(f)
        if k >= FOIS: return [x for x in (j(R, RAPPEL if al else "", X), j(R, X), j(R)) if x]
        import conseils as CS; from parlotte import reperes
        r = reperes(f, s.c.L); T = [x for x in (getattr(s.c, "conseils", {}).get(net(n)) or s.c.conseils.get(n) or {}).get("conseils", [])]
        fr = next((x for x in T if x.startswith("Freine ") and CS.second(x) and CS._de(s.c)._vrai(x, f)), None) or j("Freine %d mètres avant la corde." % r["m"] if r else "", R)
        co = "" if al else next((x for x in T if not CS.second(x)), "") if k == 0 else ""; N, D = f.get("dire", n) + ".", s.sens[n]
        L = ([j(N, D, fr, RAPPEL), j(D, fr, RAPPEL), j(D, R, RAPPEL)] if al else []) + ([j(N, D, fr, co, X), j(N, D, fr, X), j(D, fr, X), j(N, D, R, X)] if X else []) + [j(N, D, fr, co), j(N, D, fr), j(D, fr)] + ([j(D, R, X)] if X else []) + [j(N, D, R), j(D, R), R, D]; vu = set()
        return [x for x in L if x and not (x in vu or vu.add(x))]
    def formes(s, f):
        c = (f["nom"], s.bons(f["nom"]), f["nom"] in s.danger, s.bons(s.colle[f["nom"]]["nom"]) if f["nom"] in s.colle else None)
        if c not in s._f: L = s._formes(f); V = [x for x in L if _a_sa_voix(x)]; s._f[c] = V or L
        return s._f[c]
    def _reste_s(s, npos, v):
        import regie, multi_sujets as MS
        af, vi = regie.contexte(s.zones, s.c.L, npos, v); return (MS.temps_libre(s.c, npos, v, af), vi)
    def suivant(s, npos): return min(s.c.fiches, key=lambda f: (f["entree"]["npos_freinage"] - npos) % 1.0)
    def mesure(s, npos, v, t):
        """Les phrases à dire maintenant : [(sujet, phrase, journal)]."""
        c = s.c
        if c.tour != s.tour:
            s.tour = c.tour; s.dits = {n for n in s.dits if n == c.fiches[0]["nom"]}
            if s.passes: s.passes = 0; N = s.noms(); k = sum(s.bons(n) >= FOIS for n in N); hors = len(N) < len(c.fiches); s.att = (t, [FINI] if k == len(N) and not hors else [(connus(k) + " " + restent(len(N) - k)).strip(), connus(k)], k == len(N) and not hors)
        if c.fiches[0]["nom"] in s.dits and c.fiches[1]["entree"]["npos_freinage"] > npos > c.fiches[0]["corde"]["npos"]: s.dits.discard(c.fiches[0]["nom"])
        if s.quitte is not None and t >= s.quitte: s._finir(); return []
        if t < c.parle or s.quitte is not None: return []
        libre, vi = s._reste_s(npos, v)
        if vi or libre is None: return []
        libre -= .35 + .1 + SURETE_S; f = s.suivant(npos); n = f["nom"]
        L = [] if n in s.dits or n not in s.noms() or s.att and s.att[2] else s.formes(f)
        if s.att:
            t0, P, fin = s.att; garde = 0.0 if fin or not L else min(duree(x) for x in L) + .35 + .25
            if t - t0 > (120.0 if fin else 40.0) and not fin: s.att = None
            else:
                x = next((x for x in P if duree(x) + garde + .2 <= libre), None)
                if x: s.att = None; s._dire(x, t, ("bilan", None)); s.quitte = c.parle if fin else None; return [("trajectoires", x, "découverte, fin de tour")]
        if not L: return []
        d0 = duree(L[0])
        if libre > d0 + AVANCE_S: return []
        x = next((x for x in L if duree(x) <= libre), None)
        if x is None:
            if libre < min(duree(y) for y in L): s.dits.add(n); s.journal.append((c.tour, n, None)); return [(None, None, "découverte %s : pas la place (%.1f s)" % (n, libre))]
            return []
        s.dits.add(n); g = s.colle.get(n)
        if g is not None and PUIS in x: s.dits.add(g["nom"]); s.journal.append((c.tour, g["nom"], x))
        if RAPPEL in x: s.danger.discard(n)
        s.journal.append((c.tour, n, x)); s._dire(x, t, ("avant", n)); return [("trajectoires", x, "annonce découverte %s à %.1f s du freinage, bons passages %d" % (n, libre, s.bons(n)))]
    def _dire(s, x, t, quoi): s.c.parle = max(t, s.c.parle) + .35 + duree(x) + .25; s.c.quoi[x] = quoi
    def _finir(s):
        """Tous les virages sont sus : le mode normal revient, tout de suite et pour la suite de la partie."""
        s.fini = True; s.c._mode = "phases"; s.c._mode_lu = time.time()
        if os.environ.get("ACE_MODE_ESSAI") is not None: os.environ["ACE_MODE_ESSAI"] = ""; return
        try: import commandes_vocales as CV; CV._regl(mode_coach="phases", mode_coach_t=time.time())
        except Exception as e: print("découverte : le mode normal n'a pas été écrit", repr(e), flush=True)
    def alerte(s, f, a, libre):
        """Après un virage : rien, sauf s'il a freiné beaucoup trop tard. Rend la phrase, ou None ; sans place, elle revient avant ce virage au tour suivant."""
        d = next((d for d in a["defauts"] if d["code"] == "frein_tard" and d["couleur"] == "rouge" and (d.get("valeur") or 0) >= DANGER_M), None)
        if not d or f["nom"] not in s.noms(): return None
        s.danger.add(f["nom"]); return ALERTE if duree(ALERTE) <= libre else None
def _de(coach):
    x = coach.__dict__.get("_dec")
    if x is None or x.fini or x.circuit != os.path.basename(coach.dossier): x = coach.__dict__["_dec"] = Decouverte(coach)
    return x
def mesure(coach, npos, v, t):
    """Appelée par coach_arbre à chaque mesure, en mode découverte. Une erreur ici ne doit jamais arrêter le coach."""
    try: return _de(coach).mesure(npos, v, t)
    except Exception as e: print("découverte : erreur", repr(e), flush=True); return []
def noter(coach, a):
    if coach.mode() == "decouverte":
        try: _de(coach).noter(a)
        except Exception as e: print("découverte : erreur", repr(e), flush=True)
def alerte(coach, f, a, npos, v, t):
    try: S = _de(coach); return S.alerte(f, a, coach._avant_frein(coach.fiches[(coach.fiches.index(f) + 1) % len(coach.fiches)], npos, max(v, 60.0) / 3.6) * .93 - .35 - .3 - .5 - max(0.0, coach.parle - t))
    except Exception as e: print("découverte : erreur", repr(e), flush=True); return None
def reserve(coach, nom):
    """Pour troncons.py : la place à garder pour l'annonce du virage qui vient (nom, sens, rapport) : le tronçon ne se dit qu'une fois par tour, il passe avant les détails."""
    try: S = _de(coach); L = [] if nom in S.dits else S.formes(next(f for f in coach.fiches if f["nom"] == nom)); return (duree(L[max(0, len(L) - 4)]) + .9) if L else .3
    except Exception: return 2.2

def couteux(bilan, b):
    """[(virage, secondes)] : les trois virages au plus qui ont coûté le plus, sortie et ligne droite comprises. Contre son record ; sans record, contre l'IA. [] : impossible à mesurer, ou rien de perdu."""
    F = {f["nom"]: f for f in bilan.fiches}; P = b.get("pertes")
    if P: L = [(n, x["s"]) for n, x in P.items() if n in F]
    elif b.get("tranches_s"):
        try:
            import tours_ia as TI; V = bilan.fiches; L = []; q = b["tranches_s"]
            for i, f in enumerate(V):
                ia = TI.temps(bilan.coach.dossier, f["zone"][0], V[(i + 1) % len(V)]["zone"][0])
                if ia is not None: L.append((f["nom"], q[f["nom"]] + (q["ligne des stands"] if i == len(V) - 1 else 0.0) - ia))
        except Exception: return []
    else: return []
    return [(n, round(s, 3)) for n, s in sorted(L, key=lambda z: -z[1]) if s >= MINI_PERTE_S][:3]
def _morceaux(bilan, ms, b):
    """(chrono, [écart], [« À revoir. », virage, virage, virage])."""
    from bilan_tour import dire_court, reference_chrono
    F = {f["nom"]: f for f in bilan.fiches}; e = []
    if not b.get("valide"): e = ["Non valide."]
    elif b.get("record") and not b.get("premier"): e = ["Record !"] + [x for x in (gagne(b.get("gain_s") or 0),) if x]
    elif b.get("ecart_s") is not None: e = [derriere(b["ecart_s"])]
    elif b.get("complet"): ia = reference_chrono(bilan.circuit); e = [contre_ia((ms - ia) / 1000)] if ia else []
    V = b.setdefault("a_revoir", couteux(bilan, b)); return dire_court(ms) + ".", e, ([REVOIR] + [F[n]["dire"] + "." for n, _ in V]) if V else []
def phrase(bilan, ms, b, budget_s):
    """Ce qui tient avant le premier freinage : le chrono toujours, puis l'écart, puis les virages (trois, ou deux)."""
    try:
        import regie, multi_sujets as MS; K = bilan.coach; v_ = K.buf[-1]["v"]; af, _ = regie.contexte(regie.freinages(K), K.L, bilan.prec[0], v_); budget_s = min(budget_s, MS.temps_libre(K, bilan.prec[0], v_, af) - .35 - .3 - .1)
    except Exception: pass
    c, e, v = _morceaux(bilan, ms, b); L = [[c] + e + v[:k] for k in range(len(v), min(len(v), 3) - 1, -1) if k > 1] + [[c] + e[:k] for k in range(len(e), 0, -1)]
    for x in L:
        x = " ".join(x)
        if duree(x) <= budget_s: return x
    b["attend_s"] = 0.0 if duree(c) <= budget_s else duree(c) + .6; return c
def reste(bilan, b, dit):
    """Ce qui n'a pas tenu est gardé pour suite() ; rend toujours None (bilan_tour.py n'a rien d'autre à dire)."""
    if b.get("temps_ms") and dit:
        c, e, v = _morceaux(bilan, b["temps_ms"], b); e = [x for x in e if x not in dit]; v = v if REVOIR not in dit else []; L = [" ".join(e_ + v[:k]) for e_ in ([e, []] if e and v else [e]) for k in range(len(v), min(len(v), 3) - 1, -1)]
        bilan.coach.__dict__["_suite"] = (None, [x for x in L if x], b.get("attend_s") or 0.0)
    return None
def suite(coach, npos, v, t):
    """Appelée par coach_arbre à chaque mesure, en mode qualif : l'écart et les virages, d'un bloc, à la première place assez longue. Passé SUITE_S, plus rien."""
    s = coach.__dict__.get("_suite")
    if not s: return []
    if s[0] is None: s = coach.__dict__["_suite"] = (t,) + s[1:]
    if t - s[0] > SUITE_S or not s[1]: coach.__dict__["_suite"] = None; return []
    if t < coach.parle: return []
    try:
        import regie, multi_sujets as MS; Z = coach.__dict__.setdefault("_zones", regie.freinages(coach)); af, vi = regie.contexte(Z, coach.L, npos, v); af = MS.temps_libre(coach, npos, v, af)
    except Exception as e: print("qualif : erreur", repr(e), flush=True); coach.__dict__["_suite"] = None; return []
    if vi or af is None: return []
    x = next((x for x in s[1] if duree(x) + s[2] <= af - .35 - .3 - SURETE_S), None)
    if x is None: return []
    coach.__dict__["_suite"] = None; coach.parle = t + .35 + duree(x); coach.quoi[x] = ("bilan", None); return [("chronos", x, "qualif, la suite du bilan")]
def affiche(b):
    """À l'écran : tout, avec les chiffres exacts."""
    ms = b["temps_ms"]; t = "%d:%06.3f" % (ms // 60000, ms % 60000 / 1000) + ("" if b.get("valide") else " non valide"); e = b.get("ecart_s"); t += "" if e is None or not b.get("valide") else " (%+.3f)" % e
    return (t + (" : " + ", ".join("%s -%.2f" % (net(n), s) for n, s in b["a_revoir"]) if b.get("a_revoir") else "")).replace(".", ",")
