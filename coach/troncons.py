# -*- coding: utf-8 -*-
"LES TRONÇONS D'UN LONG CIRCUIT ."
import json, os, time
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI)
ORD = ("zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix")
LATENCE_S, MARGE_S = 0.35, 0.3
ANNONCE_S = 2.2
PART = 0.7
AVANCE = 0.02
ATTENTE_S = 40.0
MIEUX = 5
PARLE = ("phases", "complet", "apres", "decouverte")
def _js(p, d=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def net(n): return str(n).replace(" [C]", "")
def lire(dossier, fiches=None):
    """[{id, n, nom, dire, a, b, conseil, virages: [noms]}] dans l'ordre du tour ; [] si ce circuit n'a pas de tronçons."""
    T = (_js(os.path.join(dossier, "TRONCONS.json")) or {}).get("troncons") or []
    if T and fiches is None: fiches = (_js(os.path.join(dossier, "IDEAL_VIRAGES.json")) or {}).get("virages") or []
    return [dict(t, virages=[net(f["nom"]) for f in fiches if t["a"] <= f["corde"]["npos"] < t["b"]]) for t in T]
def note(notes, t):
    """La note d'un tronçon. notes : {virage: note} d'UN tour. None s'il manque trop de virages."""
    L = [notes[v] for v in t["virages"] if notes.get(v) is not None]
    return int(sum(L) / len(L) + .5) if t["virages"] and len(L) >= PART * len(t["virages"]) else None
def bas(x): return x[0].lower() + x[1:] if x.startswith(("Le ", "La ", "Les ")) else x
def debut(t): return "Tronçon %s, %s." % (ORD[t["n"]], bas(t.get("dire") or t["nom"]))
def fin(t): return "Fin du tronçon %s." % ORD[t["n"]]
EVOL = {1: "Mieux que le tour d'avant.", -1: "Moins bien que le tour d'avant."}
def phrases(dossier):
    """Tous les bouts à fabriquer d'avance (les notes « 74. » existent déjà). [] pour un circuit sans tronçons."""
    T = lire(dossier, []); return [x for t in T for x in (debut(t), fin(t), t["conseil"]) if x] + (list(EVOL.values()) if T else [])
def choisi():
    """L'identifiant du tronçon travaillé (page Entraînement), ou None. Même règle que specialite.choisi() : seulement pendant la séance préparée."""
    if os.environ.get("ACE_TRONCON_ESSAI") is not None: return os.environ["ACE_TRONCON_ESSAI"] or None
    m = _js(os.path.join(RAC, "MODE_ACTIF"), {}) or {}; r = _js(os.path.join(ICI, "reglages_coach.json"), {}) or {}
    try: dep = time.mktime(time.strptime(m["depuis"], "%Y-%m-%d %H:%M:%S"))
    except Exception: dep = None
    if dep and (r.get("troncon_t") or 0) >= dep: return r.get("troncon") or None
    x = _js(os.path.join(RAC, "lanceur", "entrainement_en_cours.json"), {}) or {}; q = x.get("demande") or {}
    return q.get("troncon") if x.get("seance") and str(m.get("seance", "")) == x["seance"] and q.get("genre") == "troncon" else None
class Suivi:
    """À côté du coach de virage (coach_arbre.CoachArbre). mesure() rend la phrase à dire, ou None. Règle aussi coach.hors : les virages où Marco se tait."""
    def __init__(s, coach, duree=None):
        if duree is None: import specialite; duree = specialite.duree
        s.c = coach; s.T = lire(coach.dossier, coach.fiches); s.d = duree; s.prec = None; s.avant = {}; s.notes = {}; s.lu = 0.0; s.ch = None; s.vus = set(); s.dit = []; s.att = None; s.regler(True)
    def regler(s, force=False):
        if not s.T or not (force or time.time() - s.lu > 2.0): return
        s.lu = time.time(); s.ch = choisi(); t = next((x for x in s.T if x["id"] == s.ch), None)
        s.c.hors = {f["nom"] for f in s.c.fiches if net(f["nom"]) not in t["virages"]} if t else set()
    def _frais(s):
        """{virage: note} des virages passés pendant CE tour."""
        c = s.c; return {net(n): a.get("note") for n, a in c.derniers.items() if n in c.fait or c.provisoire.get(n) == c.tour}
    def _tient(s, L, budget): return next((x for x in L if x and s.d(x) <= budget), None)
    def mesure(s, t, npos, v_kmh, avant_frein=None):
        """t : secondes ; avant_frein : secondes jusqu'au prochain freinage (None : inconnu). À appeler juste après coach.mesure()."""
        if not s.T: return None
        s.regler(); p, s.prec = s.prec, npos; c = s.c
        if not (p is None or not 0 <= npos - p < 0.02): pass
        elif c.mode() == "decouverte" and not s.ch and npos < s.T[0]["b"]:
            if t - getattr(s, "_t1", -999.0) < 120.0: return None
            s._t1 = t; x = s.T[0]; co = x["conseil"] if x["id"] not in s.vus else ""; s.vus.add(x["id"]); s.att = (t, [(debut(x) + " " + co).strip(), debut(x)], [debut(x)]); return None
        else: s.att = s.att if p is not None and p > .9 and npos < .1 else None; return None
        out = None
        for i, x in enumerate(s.T):
            if not p < x["b"] <= npos: continue
            n = note(s._frais(), x); av = s.avant.get(x["id"]); s.notes[x["id"]] = n; s.dit.append((x["id"], n))
            if n is not None: s.avant[x["id"]] = n
            mode = c.mode(); travail = s.ch == x["id"]; y = s.T[i + 1] if i + 1 < len(s.T) and not s.ch else None
            if s.ch is None and mode not in PARLE: continue
            if s.ch is not None and not travail: continue
            f = "%s %d." % (fin(x), n) if n is not None and mode != "decouverte" else ""; e = EVOL[1 if n > av else -1] if f and av is not None and abs(n - av) >= MIEUX else ""
            d = debut(y) if y else ""; co = y["conseil"] if d and y["id"] not in s.vus else ""; j = lambda *q: " ".join(z for z in q if z)
            if y: s.vus.add(y["id"])
            s.att = (t, [j(f, e, d, co), j(f, d, co), j(f, e, d), j(f, d), j(f, e), f or d], [j(f, e), f or (d if mode == "decouverte" else "")])
        w = next((x for x in s.T if x["id"] == s.ch), None)
        if w and (p < (w["a"] - AVANCE) % 1.0 <= npos): s.att = (t, [debut(w) + " " + w["conseil"]], [debut(w) + " " + w["conseil"], debut(w)])
        if s.att:
            t0, L, tard = s.att
            if t - t0 > (20.0 if c.mode() == "decouverte" else ATTENTE_S): s.att = None
            elif t >= c.parle:
                suiv = min(c.fiches, key=lambda f: (f["entree"]["npos_freinage"] - npos) % 1.0)["nom"]
                b = 99.0 if avant_frein is None else avant_frein - LATENCE_S - MARGE_S - (__import__("decouverte_qualif").reserve(c, suiv) if c.mode() == "decouverte" else ANNONCE_S if suiv not in getattr(c, "hors", ()) and suiv not in c.annonces else 0.0); out = s._tient(L if t - t0 < 9 else tard, b)
                if out: s.att = None
        if out: c.parle = max(t, c.parle) + LATENCE_S + s.d(out) + .25
        return out
