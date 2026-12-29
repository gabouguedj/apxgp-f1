# -*- coding: utf-8 -*-
"LE CONSEIL DU VIRAGE, CHOISI D'APRÈS SA FAUTE ."
import collections, json, os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI)
TABLE, HISTOIRE = os.path.join(ICI, "CONSEILS_FAUTES.json"), os.path.join(RAC, "sauvegarde", "VIRAGES.jsonl")
ACTIF = True
PAR_TOUR = 2
REPOS = 2
PASSAGES = 5; RATIO = .6
SOUS = 80
SURETE_S = .35
LU_MAX = 6000000
def second(x):
    """Le conseil écrit d'après le tour de l'IA a toujours la même forme : (case, fautes qu'il corrige), ou None."""
    if re.fullmatch(r"Freine \d+ mètres avant la corde, et passe en \w+\.", x): return "freinage", ["frein_tot", "frein_tard", "frein_absent", "rapport_haut", "rapport_bas"]
    if re.fullmatch(r"Vise \d+ à la corde, en \w+\.", x): return "trajectoires", ["corde_lente", "corde_trop_vite", "rapport_haut", "rapport_bas"]
    return None
def _js(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def _duree(t):
    """La vraie durée si tous les sons sont prêts, sinon None (pas de voix : pas dit)."""
    import voix_pocket as V, parlotte as P
    try: return V.duree_collee(t)
    except Exception: return P.duree_rafale(t) if all(V.trouver(b) for b in V.bouts(V.ecrit(t))) else None
class Conseils:
    def __init__(s, coach, histoire=None):
        s.c = coach; T = _js(TABLE, {}); s.circuit = os.path.basename(coach.dossier); s.famille = {c: f for f, L in (T.get("familles") or {}).items() for c in L}; s.contre = {}
        for a, b in T.get("opposes") or []: s.contre.setdefault(a, set()).add(b); s.contre.setdefault(b, set()).add(a)
        X = (T.get("circuits") or {}).get(s.circuit) or {}; s.table = {}
        for n, v in (getattr(coach, "conseils", None) or {}).items():
            K = {x["conseil"]: (x["case"], x["corrige"]) for x in X.get(n) or []}; s.table[n] = [(x, *(K.get(x) or second(x))) for x in v.get("conseils", []) if K.get(x) or second(x)]
        s.passages = collections.defaultdict(lambda: collections.deque(maxlen=PASSAGES)); s.essai = {}; s.dernier = None; s.tour = None; s.dits = 0; s.journal = ""
        s.pluie = os.path.basename(os.path.dirname(os.path.dirname(coach.dossier))) == "pluie"
        if s.table and not s.pluie: s._histoire(histoire or HISTOIRE)
    def _fautes(s, L):
        """{faute ou famille : points perdus} d'un passage."""
        out = {}
        for d in L or []:
            n = d.get("note"); k = s.famille.get(d.get("code"), d.get("code"))
            if k and n is not None and n < SOUS: out[k] = max(out.get(k, 0), 100 - n)
        return out
    def _histoire(s, f):
        try:
            from dossier_circuit import dossier; ici = {}
            with open(f, "rb") as o: o.seek(0, 2); n = o.tell(); o.seek(max(0, n - LU_MAX)); L = o.read().decode("utf-8", "replace").splitlines()[1 if n > LU_MAX else 0:]
        except Exception: return
        for l in L:
            try:
                j = json.loads(l); c = j.get("circuit")
                if c not in ici: ici[c] = dossier(c)
                if ici[c] == s.circuit: s.passages[j["virage"]].append(s._fautes(j.get("reproches")))
            except Exception: continue
    def noter(s, a): s.passages[a["nom"]].append(s._fautes(a.get("defauts")))
    def repetees(s, nom):
        """{faute : poids} : celles qu'il répète ici, le dernier passage compris."""
        P = s.passages.get(nom) or ()
        if len(P) < 2: return {}
        return {k: sum(p.get(k, 0) for p in P) / len(P) for k in P[-1] if sum(k in p for p in P) >= max(2, RATIO * len(P))}
    def _vrai(s, x, fi):
        """Les chiffres du conseil sont ceux de la fiche (elle a pu être refaite depuis)."""
        if not second(x): return True
        from parlotte import RANG, reperes
        r = reperes(fi, s.c.L); v = int(re.search(r"\d+", x).group()); g = fi.get("rapport_corde")
        return bool(r and g) and x.endswith("en %s." % RANG[g]) and (abs(v - r["m"]) <= 10 if x.startswith("Freine") else abs(v - r["vc"]) <= 5)
    def pour(s, fi):
        """[(poids, faute, conseil)] : ce qui répond à ses fautes à ce virage, la plus grosse d'abord."""
        import cases; R = s.repetees(fi["nom"]); out = []
        for i, (x, k, C) in enumerate(s.table.get(fi["nom"]) or []):
            q = [(R[c], c) for c in C if c in R]
            if q and k not in cases.coupees() and not any(o in R and o not in C for c in C for o in s.contre.get(c, ())) and s._vrai(x, fi): p, c = max(q); out.append((-p, i, c, x))
        return [(-p, c, x) for p, i, c, x in sorted(out)]
    def _a_son_tour(s, nom):
        """Parmi les virages encore devant lui ce tour-ci : est-il dans les premiers à servir ?"""
        L = [(s.essai.get(f["nom"], -99), -s.pour(f)[0][0], f["nom"]) for f in s.c.fiches if (f["nom"] == nom or f["nom"] not in s.c.annonces) and s.c.tour - s.essai.get(f["nom"], -99) >= REPOS and s.pour(f)]
        return nom in [n for *_, n in sorted(L)[:PAR_TOUR - s.dits]]
    def annonce(s, fi, budget_s):
        """L'annonce de ce virage avec son conseil, ou None : l'annonce habituelle. budget_s : secondes de parole avant le freinage."""
        nom = fi["nom"]
        if s.tour != s.c.tour: s.tour = s.c.tour; s.dits = 0
        if not ACTIF or s.dits >= PAR_TOUR or not s.table.get(nom) or not s._a_son_tour(nom): return None
        import cases, parlotte as P
        s.essai[nom] = s.c.tour; l = P.Parlotte.rapport_mini(s.c.p, fi); b = budget_s - SURETE_S; court = l.replace("Virage suivant, ", ""); court = court[:1].upper() + court[1:]
        for p, c, x in s.pour(fi):
            if x == s.dernier: continue
            for t in ((x,) if x.startswith("Freine ") and second(x) or not l else (l + " " + x, court + " " + x)):
                d = _duree(t)
                if d is not None and d <= b: s.dernier = x; s.dits += 1; s.journal = "conseil pour %s" % c; return t
        return None
def _de(coach):
    x = coach.__dict__.get("_csl")
    if x is None or os.path.basename(coach.dossier) != x.circuit: x = coach.__dict__["_csl"] = Conseils(coach)
    return x
def noter(coach, a):
    """Appelée par coach_arbre à la note définitive d'un virage. Une erreur ici ne doit jamais faire taire le coach."""
    try: _de(coach).noter(a)
    except Exception as e: print("conseils : erreur", repr(e), flush=True)
def annonce(coach, fi, texte, budget_s):
    """(phrase, mot pour le journal) : l'annonce avec le conseil du virage s'il répond à sa faute, sinon l'annonce habituelle, telle quelle."""
    try: S = _de(coach); t = S.annonce(fi, budget_s); return (t, " | " + S.journal) if t else (texte, "")
    except Exception as e: print("conseils : erreur", repr(e), flush=True); return texte, ""
def est(t):
    """Vrai si cette phrase finit par un conseil de virage : sa durée est celle du son (bilan_tour.duree_dite)."""
    if not hasattr(est, "T"): est.T = {x["conseil"] for V in (_js(TABLE, {}).get("circuits") or {}).values() for L in V.values() for x in L}
    return bool(t) and any(x in est.T or second(x) for x in (t, re.sub(r"^(Virage suivant, )?\w+ (à l'entrée|à la corde)\. ", "", t)))
if __name__ == "__main__":
    sys.path[:0] = [ICI, os.path.join(RAC, "outils")]; import coach_arbre as CA, voix_pocket as V
    for n in sys.argv[1:]:
        c = CA.CoachArbre(os.path.join(RAC, "circuits"), n); c.p.fichier = None; S = Conseils(c); print("==", n)
        for f in c.fiches: R = S.repetees(f["nom"]); print("%-24s %s -> %s" % (f["nom"], {k: round(v) for k, v in sorted(R.items(), key=lambda z: -z[1])}, [(k, x, "" if V.duree_collee(x) else "PAS DE VOIX") for _, k, x in S.pour(f)] or "rien"))
