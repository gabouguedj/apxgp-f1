# -*- coding: utf-8 -*-
'LE BILAN DE FIN DE TOUR :'
import csv, json, os, sys, time
import arbre_virage as AV, echelle as EC
from parlotte import B as PHRASES
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI)

BAREME = {

    "virages": {"imola": {"Tamburello": 15, "Villeneuve": 8, "Tosa": 15, "Piratella": 9, "Acque Minerali": 13, "Variante Alta": 18, "Rivazza 1": 9, "Rivazza 2": 13}},
    "moments": {"entree": 1, "corde": 1, "sortie": 1},
    "phases": AV.POIDS_PHASE,

    "chrono": {"part": 0.30, "points_par_pct": 3.0},
    "virages_mini": 6,
    "penalites": {"virage_rate": 2.0, "virage_rate_sous": 50, "non_valide": 10.0},
    "bonus": {"tour_propre": 2.0, "tour_propre_mini": 70, "record": 3.0},
}
try: BAREME_AUTRES = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outils", "BAREME_PROPOSE.json"), encoding="utf-8"))
except Exception: BAREME_AUTRES = {}
PERTE_MINI_S = 0.05
ACCIDENT_S = 4.0
MARGE_S = 0.4
LATENCE_S = 0.6
NOMS_M = {"entree": "à l'entrée", "corde": "à la corde", "sortie": "en sortie"}

U = "zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf".split()
def lettres(n):
    """Nombre en toutes lettres (0 à 999). Écrit en chiffres, Marco isole et ralentit chaque nombre : le chrono seul prenait 4 s."""
    if n < 20: return U[n]
    if n < 100:
        d, u = divmod(n, 10)
        if d in (7, 9): d -= 1; u += 10
        b = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante", 8: "quatre-vingt"}[d]
        return (b + ("s" if d == 8 else "")) if u == 0 else b + (" et " if u in (1, 11) and d != 8 else "-") + U[u]
    c, x = divmod(n, 100); return ("" if c == 1 else U[c] + " ") + "cent" + ("s" if c > 1 and x == 0 else "") + (" " + lettres(x) if x else "")

def dire_temps(ms):
    """« Une vingt-six, quatre cent soixante-trois » : le parler des stands (une minute sous-entendue), au millième."""
    mn, x = divmod(int(ms), 60000); s, mil = divmod(x, 1000)
    m = ("zéro zéro " if mil < 10 else "zéro " if mil < 100 else "") + lettres(mil) if mil else "pile"
    return ("%s %s%s, %s" % ("Une" if mn == 1 else lettres(mn).capitalize(), "zéro " if s < 10 else "", lettres(s), m)) if mn else "%s secondes, %s" % (lettres(s).capitalize(), m)

def dire_court(ms):
    '« Une vingt-neuf, neuf » :'
    mn, x = divmod(int(ms), 60000); s, mil = divmod(x, 1000)
    return ("%s %s%s, %s" % ("Une" if mn == 1 else lettres(mn).capitalize(), "zéro " if s < 10 else "", lettres(s), lettres(mil // 100))) if mn else "%s, %s" % (lettres(s).capitalize(), lettres(mil // 100))

A_DIT = {"Variante Alta": "à la Variante Alta", "Tosa": "à la Tosa", "Piratella": "à la Piratella", "Acque Minerali": "aux Acque Minerali", "Rivazza 1": "à la Rivazza", "Rivazza 2": "à la Rivazza deux"}
def a_dit(w):
    d = w["dire"]; n = None if d.lower().startswith(("le ", "la ", "les ")) else A_DIT.get(w["virage"])
    if n is None: return ("à " + d) if not d.lower().startswith(("la ", "le ", "les ")) else ("à " + d if d.lower().startswith("la ") else {"le": "au", "les": "aux"}[d.lower().split()[0]] + d[d.index(" "):])
    return n.replace("Variante", "Varianté").replace("Tosa", "Toza").replace("Acque Minerali", "Akoué Minérali").replace("Rivazza", "Rivatsa")

def dixiemes(s):
    d = max(1, int(round(abs(s) * 10)))
    if d < 10: return "un dixième" if d == 1 else "%s dixièmes" % lettres(d)
    return "%s seconde%s%s" % ("une" if d < 20 else lettres(d // 10), "s" if d >= 20 else "", " " + lettres(d % 10) if d % 10 else "")

def prete(t):
    'Voir CLAUDE.md.'
    try: import voix_pocket as V; return V.duree_collee(t) is not None
    except Exception: return True
def duree_dite(t):
    'Secondes pour dire t.'
    import suite_virages as _SV
    import conduite as _CD
    if _CD.est(t): return _CD._d(t)
    if _SV.est(t): return _SV.duree(t)
    import re as _re, parlotte as _P
    if _re.fullmatch(r"\d+\.( Parfait\.| (Entrée|Corde|Sortie), .+)?|(Virage suivant, )?[^\W\d]+ (à l'entrée|à la corde)\.( La dernière fois, .+)?", t or ""): return _P.duree_rafale(t)
    if _re.match(r"([^.]+\. )?(Entrée|Corde|Sortie), [^.]+\.$", t or ""): return _P.duree_rafale(t)
    if (t or "").startswith("Volant droit d'abord"): return _P.duree_rafale(t)
    import specialite as _S, conseils as _K, decouverte_qualif as _D
    if _D.est(t): return _S.duree(t)
    if _K.est(t): return _P.duree_rafale(t)
    if _re.match(r"(Freinage|Trajectoire|Vitesse|Rapports|Gaz), \d+\.|Virage suivant, |(Entrée|Corde|Sortie), |(À l'entrée|À la corde|En sortie), |Le virage d'avant\.|(Freine|Tourne|Remets les gaz) .*la corde\.|\d+ à la corde\.|\w+ (à l'entrée|à la corde)\. ", t or ""): return _S.duree(t)
    from parlotte import duree
    return duree(t)

_racine = [os.path.join(RAC, "circuits")]
def reference_chrono(circuit):
    """Le temps de l'IA à 100 % sur ce circuit, en ms, ou None."""
    try: return json.load(open(os.path.join(_racine[0], circuit.lower().replace(" ", "_"), "REFERENCE_CHRONO.json"), encoding="utf-8"))["ia_100_s"] * 1000
    except Exception: return None
def note_chrono(circuit, temps_ms):
    r = reference_chrono(circuit) if temps_ms else None
    return None if not r else max(0.0, min(100.0, 100 - BAREME["chrono"]["points_par_pct"] * max(0.0, (temps_ms / r - 1) * 100)))
def noter_tour(circuit, arbres, valide=True, record=False, temps_ms=None):
    """arbres : {nom du virage: arbre de arbre_virage.analyser}. Rend l'arbre du tour, ou None. Somme des causes = 100 - note, au centième."""
    W = BAREME["virages"].get(circuit) or BAREME_AUTRES.get(circuit) or {n: 1 for n in arbres}
    neufs = [n for n in arbres if n not in W]
    if neufs: W = {**{n: x for n, x in W.items() if n in arbres}, **{n: sum(W.values()) / len(W) for n in neufs}}
    faits = {n: a for n, a in arbres.items() if n in W and a.get("arbre")}
    nb = len(W); grand = nb > 20
    if len(faits) < (round(0.6 * nb) if grand else min(BAREME["virages_mini"], nb)): return None
    tw = float(sum(W[n] for n in faits)); causes = []; par_sujet = {s: [0.0, 0.0] for s in AV.SUJETS}; par_moment = {m: [0.0, 0.0] for m in AV.MOMENTS}; virages = {}
    for n, a in faits.items():
        A = a["arbre"]; mm = [m for m in AV.MOMENTS if any(f["note"] is not None for f in A[m].values())]; tm = float(sum(BAREME["moments"][m] for m in mm)) or 1.0; perdu = 0.0
        for m in mm:
            Q = {s: BAREME["phases"][m][s] for s in AV.SUJETS if A[m][s]["note"] is not None}; tq = sum(Q.values()) or 1.0
            for s in Q:
                f = A[m][s]; part = W[n] / tw * BAREME["moments"][m] / tm * Q[s] / tq; pts = part * (100 - f["note"]); perdu += pts
                par_sujet[s][0] += part * f["note"]; par_sujet[s][1] += part; par_moment[m][0] += part * f["note"]; par_moment[m][1] += part
                if pts > 0: causes.append({"virage": n, "moment": m, "sujet": s, "code": f["code"], "quoi": PHRASES[f["code"]]["e"] if f["code"] in PHRASES else "petit écart, " + AV.NOMS_SUJETS[s].lower(), "note": f["note"], "points": pts})
        virages[n] = {"note": round(100 - perdu / (W[n] / tw)), "poids_pct": round(100 * W[n] / tw, 1), "points_perdus": round(perdu, 2)}
    P = dict(BAREME["penalites"], **({"virage_rate": round(BAREME["penalites"]["virage_rate"] * 10 / nb, 2)} if grand else {})); Bo = BAREME["bonus"]; nc = note_chrono(circuit, temps_ms); nv = round(100 - sum(c["points"] for c in causes))
    if nc is not None:
        q = BAREME["chrono"]["part"]
        for c in causes: c["points"] *= 1 - q
        if nc < 100: causes.append({"virage": None, "moment": None, "sujet": "chrono", "code": "chrono", "quoi": "chrono : %.1f s derrière l'IA à 100 %%" % ((temps_ms - reference_chrono(circuit)) / 1000), "note": round(nc), "points": q * (100 - nc)})
    for n, v in virages.items():
        if v["note"] < P["virage_rate_sous"]: causes.append({"virage": n, "moment": None, "sujet": "penalite", "code": "virage_rate", "quoi": "pénalité : virage raté (sous %d)" % P["virage_rate_sous"], "note": v["note"], "points": P["virage_rate"]})
    if not valide: causes.append({"virage": None, "moment": None, "sujet": "penalite", "code": "non_valide", "quoi": "pénalité : tour refusé par le jeu", "note": None, "points": P["non_valide"]})
    reste = sum(c["points"] for c in causes)
    def bonus(code, quoi, pts):
        nonlocal reste
        pts = min(pts, reste)
        if pts > 0: causes.append({"virage": None, "moment": None, "sujet": "bonus", "code": code, "quoi": quoi, "note": None, "points": -pts}); reste -= pts
    if all(v["note"] >= Bo["tour_propre_mini"] for v in virages.values()): bonus("tour_propre", "bonus : aucun virage sous %d" % Bo["tour_propre_mini"], Bo["tour_propre"])
    if record: bonus("record", "bonus : record battu", Bo["record"])
    note = max(0, min(100, round(100 - reste)))
    for c in causes: c["points"] = round(c["points"], 2)
    ec = round((100 - note) - sum(c["points"] for c in causes), 2)
    if ec: causes.append({"virage": None, "moment": None, "sujet": "arrondi", "code": "arrondi", "quoi": "arrondi à la note entière", "note": None, "points": ec})
    causes.sort(key=lambda c: -c["points"]); types = {}
    for c in causes: k = c["code"] or "petits_ecarts"; types.setdefault(k, {"quoi": c["quoi"] if c["code"] else "petits écarts (feuilles à 85 et plus)", "points": 0.0, "fois": 0}); types[k]["points"] = round(types[k]["points"] + c["points"], 2); types[k]["fois"] += 1
    return {"note": note, "note_virages": nv, "note_chrono": None if nc is None else round(nc), "couleur": AV.couleur(note), "points_perdus": 100 - note, "par_sujet": {s: round(x / y) for s, (x, y) in par_sujet.items() if y},
            "par_moment": {m: round(x / y) for m, (x, y) in par_moment.items() if y}, "par_virage": virages, "virages_notes": len(virages), "par_type": dict(sorted(types.items(), key=lambda x: -x[1]["points"])), "causes": causes}

def _faits():
    """Glissades, chocs et lignes droites de ce tour (dehors.py) ; vide si ce morceau manque."""
    try: import dehors as HV; return HV.vider()
    except Exception: return []
class BilanTour:
    def __init__(self, dossier_circuit, coach, voiture="", sortie=None):
        self.pluie = os.path.basename(os.path.dirname(os.path.dirname(dossier_circuit))) == "pluie"; _racine[0] = os.path.dirname(dossier_circuit) if self.pluie else os.path.join(RAC, "circuits")
        self.coach = coach; self.circuit = os.path.basename(dossier_circuit); self.voiture = voiture.strip().strip("\x00") or "?"; self.fichier = os.path.join(dossier_circuit, "MEILLEUR_TOUR.json")
        self.fiches = coach.fiches; self.L = coach.L; self.sortie = sortie or os.path.join(RAC, "seances", "DERNIER_TOUR.json")
        self.points = sorted([(f["zone"][0], "z:" + f["nom"]) for f in self.fiches] + [(f["corde"]["npos"], "c:" + f["nom"]) for f in self.fiches])
        self.prec = None; self.pas = {}; self.fini = None; self.vus = {}; self.tourn = {}; self.seance = None; self.nb = 0
        self.tous = {}
        for p_ in (self.fichier, self.fichier + ".avant"):
            try: self.tous = json.load(open(p_, encoding="utf-8")); break
            except Exception: pass
        self.ref = self.tous.get(self.voiture)
        coach.ligne_npos = 1.0 if not self.ref else self.ref.get("ligne_npos", 1.0)

    def mesure(self, npos, cur_ms, valide):
        p = self.prec
        if p is not None and cur_ms < p[1] - 500:
            notes = {n: a for n, a in self.coach.derniers.items() if a is not self.vus.get(n)}; self.vus = dict(self.coach.derniers)
            self.fini = {"pas": self.pas, "fin_ms": p[1], "valide": bool(p[2]), "ligne": p[0], "notes": notes, "faits": _faits()}; self.pas = {}; p = None
        if p is not None and 0 < npos - p[0] < EC.part(0.05, self.L) and cur_ms > p[1]:
            for x, k in self.points:
                if p[0] < x <= npos: self.pas[k] = p[1] + (x - p[0]) / (npos - p[0]) * (cur_ms - p[1])
        self.prec = (npos, cur_ms, valide)

    def _tranches(self, pas, ms):
        z = [pas.get("z:" + f["nom"]) for f in self.fiches]
        if None in z or any(b <= a for a, b in zip(z, z[1:] + [ms])): return None
        t = {"ligne des stands": z[0]}; t.update({f["nom"]: b - a for f, a, b in zip(self.fiches, z, z[1:] + [ms])}); return t

    def _pertes(self, tour, ms):
        t = self._tranches(tour["pas"], ms); r = self.ref
        if not t or not r or abs((tour["ligne"] - r["ligne_npos"] + 0.5) % 1.0 - 0.5) > EC.part(0.004, self.L): return t, None
        e = {k: (t[k] - r["tranches_ms"][k]) / 1000 for k in t}; out = {}
        for f in self.fiches:
            n = f["nom"]; c, cr = tour["pas"].get("c:" + n), r["passages_ms"].get("c:" + n); a, ar = tour["pas"]["z:" + n], r["passages_ms"]["z:" + n]
            av = ((c - a) - (cr - ar)) / 1000 if c and cr else None; out[n] = {"s": round(e[n], 3), "avant_corde_s": None if av is None else round(av, 3), "apres_corde_s": None if av is None else round(e[n] - av, 3)}
        out["ligne des stands"] = {"s": round(e["ligne des stands"], 3), "avant_corde_s": None, "apres_corde_s": None}
        return t, out

    def _cause(self, nom, perte, notes):
        """Le défaut de l'arbre qui explique la perte : d'abord du bon côté de la corde ; les rapports (comparés à la vraie voiture) en dernier."""
        a = notes.get(nom)
        if not a or not a["defauts"]: return None
        av, ap = perte.get("avant_corde_s"), perte.get("apres_corde_s"); cote = None if av is None else ("sortie",) if ap > av else ("entree", "corde")
        return min(a["defauts"], key=lambda d: (d["sujet"] == "rapports", cote is not None and d["moment"] not in cote, d.get("rang", d["note"])))

    def _gestes(self, c, f):
        """Ce qu'il faut faire à ce virage pour reprendre le temps : la forme complète, puis la courte."""
        if not c or not f: return []
        from parlotte import reperes
        p = self.coach.p; av = p.rep; p.rep = reperes(f, self.coach.L); out = []
        try:
            for k in range(len(PHRASES[c["code"]]["a"])):
                sv = p.tours.get((c["code"], "a"), 0); p.tours[(c["code"], "a")] = k; out.append(p._prend(c["code"], "a", c)); p.tours[(c["code"], "a")] = sv
        except Exception: out = []
        p.rep = av; return out

    def _p(self, cle, l):
        l = [x for x in l if prete(x)] or l; i = self.tourn.get(cle, 0); self.tourn[cle] = i + 1; return l[i % len(l)]

    def phrase(self, ms, b, budget_s, mode="complet"):
        if mode == "qualif": import decouverte_qualif as DQ; return DQ.phrase(self, ms, b, budget_s)
        chrono = (dire_temps(ms) if b["record"] or b.get("premier") else dire_court(ms)) + "."; rl = rc = rg = ""
        if not prete(chrono) and prete(dire_court(ms) + "."): chrono = dire_court(ms) + "."
        if not b["valide"]: rl = self._p("inv", ["Tour non valide, il ne compte pas.", "Refusé par le jeu, il ne compte pas."]); rc = "Non valide."
        elif b.get("premier"): rl = "Premier temps de référence ici."; rc = "Première référence."
        elif b["record"]:
            g = b.get("gain_s"); g = "" if not g or g < 0.05 else " %s de mieux." % dixiemes(g).capitalize(); g = g if not g or prete(g.strip()) else ""
            rl = self._p("rec", ["Record ! Magnifique !", "Nouveau record ! Ça, c'est du pilotage !", "Record battu ! Quel tour !", "Ton meilleur tour ici ! Bravo !"]) + g; rc = "Record !"; rg = "Record !" + g
        elif b["meilleur_seance"]: rl = self._p("sea", ["Meilleur tour de la séance.", "Ton meilleur aujourd'hui."]); rc = "Le meilleur du jour."
        rg = rg or rc; pl = pc = pcc = ""
        if mode not in ("course", "silence"):
            w = b.get("perte_dite", b.get("plus_grosse_perte"))
            if w:
                d = dixiemes(w["s"]); n = w["dire"]; c = w.get("cause_dite")
                ou = a_dit(w); D = d[0].upper() + d[1:]; g = w.get("geste") or []
                pc = "%s à gagner %s." % (D, ou); pl = "%s à gagner %s : %s." % (D, ou, g[0]) if g else pc; pcc = "%s à gagner %s : %s." % (D, ou, g[-1]) if g else pc
                if prete(pc): pl, pcc = (x if prete(x) else pc for x in (pl, pcc))
            nt = b.get("note"); nl = "" if nt is None else self._p("note", [x.replace("100", "cent").replace("%d", lettres(nt)).capitalize() for x in ("Tour noté %d.", "Note du tour, %d.", "%d sur 100.")]); nc = "" if nt is None else "Note %s." % lettres(nt)
        else: nl = nc = ""
        j = lambda *x: " ".join(y for y in x if y)
        for t in (j(chrono, rl, pl, nl), j(chrono, rg, pl, nc), j(chrono, rg, pcc, nc), j(chrono, rc, pcc, nc), j(chrono, rg, pc, nc), j(chrono, rc, pc, nc), j(chrono, rc, pcc), j(chrono, rc, pc), j(chrono, rg), j(chrono, rc)):
            if duree_dite(t) <= budget_s: return t
        return chrono

    def reste(self, b, dit):
        """Grand circuit : ce que le chrono seul n'a pas laissé dire (record, plus grosse perte, note). None s'il ne manque rien."""
        ms = b.get("temps_ms"); mode = self.coach.mode()
        if mode == "qualif": import decouverte_qualif as DQ; return DQ.reste(self, b, dit)
        if not b.get("complet") or not dit or mode in ("course", "silence") or not EC.long(self.L) and b["valide"] and not b["record"]: return None
        for ch in (dire_temps(ms) + ".", dire_court(ms) + "."):
            if dit == ch and not EC.long(self.L):
                x = self.phrase(ms, b, 99.0, mode); G_ = [q for q in __import__("re").split(r"(?<=[.!]) ", x)[1:]]; k = next((i for i, q in enumerate(G_) if __import__("re").search(r"à gagner|[Nn]ote|noté|sur cent", q)), len(G_)); return " ".join(G_[:k]) or None
            if dit == ch: x = self.phrase(ms, b, 99.0, mode); return next((x[len(q):].strip() for q in (dire_temps(ms) + ".", dire_court(ms) + ".") if x.startswith(q)), None) or None
        return None
    def ligne(self, last_ms, npos, vitesse, t=None):
        """Le jeu publie un temps : rend (phrase, bilan). Tour incomplet (reprise en cours de tour) : le chrono seul."""
        t = time.time() if t is None else t; self.nb += 1; T = self.fini; self.fini = None; mode = self.coach.mode()
        b = {"circuit": self.circuit, "voiture": self.voiture, "heure": time.strftime("%Y-%m-%d %H:%M:%S"), "temps_ms": last_ms, "chrono": dire_temps(last_ms), "complet": False, "valide": True, "record": False, "meilleur_seance": False, "note": None}
        if self.pluie: b["meteo"] = "pluie"
        if T and abs(T["fin_ms"] - last_ms) < 250:
            tr, pe = self._pertes(T, last_ms); b.update(complet=tr is not None, valide=T["valide"])
            b["record"] = b["valide"] and tr is not None and (self.ref is None or last_ms < self.ref["temps_ms"])
            b["meilleur_seance"] = b["valide"] and self.seance is not None and last_ms < self.seance and not b["record"]
            if b["valide"]: self.seance = min(last_ms, self.seance or last_ms)
            b["premier"] = b["record"] and self.ref is None
            if self.ref: b["meilleur_ms"] = self.ref["temps_ms"]; b["ecart_s"] = round((last_ms - self.ref["temps_ms"]) / 1000, 3); b["gain_s"] = -b["ecart_s"] if b["record"] else None
            b["tranches_s"] = {k: round(v / 1000, 3) for k, v in tr.items()} if tr else None; b["pertes"] = pe
            if pe:
                n = max(pe, key=lambda k: pe[k]["s"])
                def perte_(n):
                    f = next((x for x in self.fiches if x["nom"] == n), None); c = self._cause(n, pe[n], T["notes"]) if f else None
                    return {"virage": n, "dire": f["dire"] if f else "la ligne des stands", "cote": None if not f or pe[n]["avant_corde_s"] is None else ("après la corde" if pe[n]["apres_corde_s"] > pe[n]["avant_corde_s"] else "avant la corde"), **pe[n],
                                              "cause": c and {k: c[k] for k in ("code", "moment", "sujet", "valeur", "unite", "note")}, "cause_dite": PHRASES[c["code"]]["e"] if c else None, "geste": self._gestes(c, f)}
                if pe[n]["s"] >= PERTE_MINI_S:
                    b["plus_grosse_perte"] = perte_(n)
                    if pe[n]["s"] > ACCIDENT_S:
                        q_ = [k for k in pe if 0.3 <= pe[k]["s"] <= ACCIDENT_S]; b["perte_dite"] = perte_(max(q_, key=lambda k: pe[k]["s"])) if q_ else None
            a = noter_tour(self.circuit, {f["nom"]: T["notes"][f["nom"]] for f in self.fiches if f["nom"] in T["notes"]}, b["valide"], b["record"] and not b["premier"], last_ms)
            if a: b["note"] = a["note"]; b["arbre"] = a
            try:
                import note_tour as NT; q = None if NT.aventure() or not a else NT.noter(os.path.dirname(self.fichier), last_ms, {f["nom"]: T["notes"][f["nom"]] for f in self.fiches if f["nom"] in T["notes"]}, T.get("faits") or [], b["valide"])
                if q: b["note_style"] = a["note"]; b["note"] = q["note"]; b["detail"] = {k: q[k] for k in ("proprete", "fautes", "virages", "lignes")}; b["arbre"] = dict(a, note=q["note"], note_chrono=q["note_chrono"], couleur=AV.couleur(q["note"]), points_perdus=100 - q["note"], causes=q["causes"])
            except Exception as e: print("note du tour : erreur", repr(e), flush=True)
            if b["record"]: self._garder(last_ms, T, tr)
        f0 = self.fiches[0]; ms = max(vitesse, 60.0) / 3.6; budget = ((f0["entree"]["npos_freinage"] - npos) % 1.0) * self.L / ms * 0.93 - MARGE_S - LATENCE_S

        budget -= max(0.0, self.coach.parle - t); txt = self.phrase(last_ms, b, budget, mode); b["phrase"] = txt; b["budget_s"] = round(budget, 2); b["duree_prevue_s"] = round(duree_dite(txt), 2)
        if mode != "decouverte": self.coach.parle = max(t, self.coach.parle) + LATENCE_S + duree_dite(txt)
        try:
            tmp = self.sortie + ".part"; json.dump(b, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, self.sortie)
        except Exception: pass
        return txt, b

    def _garder(self, ms, T, tr):
        anc = self.ref; self.ref = {"temps_ms": ms, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "ligne_npos": round(T["ligne"], 5), "passages_ms": {k: round(v, 1) for k, v in T["pas"].items()}, "tranches_ms": {k: round(v, 1) for k, v in tr.items()},
                                    "avant": ((anc.get("avant") or []) + [{"temps_ms": anc["temps_ms"], "date": anc["date"]}])[-10:] if anc else []}
        self.tous[self.voiture] = self.ref
        if not self.fichier: return
        try:
            tmp = self.fichier + ".part"
            with open(tmp, "w", encoding="utf-8") as o: json.dump(self.tous, o, ensure_ascii=False, indent=1); o.flush(); os.fsync(o.fileno())
            if os.path.exists(self.fichier) and anc: os.replace(self.fichier, self.fichier + ".avant")
            os.replace(tmp, self.fichier)
        except Exception as e: print("bilan : meilleur tour pas écrit", e, flush=True)

def lire_seance(f):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        try: yield {"t": float(r["t_s"]), "tour": int(r["tour"]), "cur": float(r["temps_tour_ms"]), "last": int(float(r["dernier_tour_ms"])), "best": int(float(r["meilleur_tour_ms"])), "valide": int(float(r["tour_valide"])),
                    "a": (float(r["npos"]), float(r["vitesse_kmh"]), float(r["gaz"]), float(r["frein"]), float(r["volant"]), int(float(r["rapport"])), float(r["regime"]), max(float(r["patinage_arg"] or 0), float(r["patinage_ard"] or 0)))}
        except (ValueError, KeyError): continue

def rejouer(f, circuit="imola", voiture="Ferrari SF25", ref=None, sortie=None, mode=None):
    """Rejoue une séance comme l'enregistreur (même détection du temps de tour). Rend [(t, phrase, bilan, coach)]. N'écrit rien dans circuits\\."""
    import tempfile
    from coach_arbre import CoachArbre
    tmp = tempfile.mkdtemp(); c = CoachArbre(os.path.join(RAC, "circuits"), circuit); c.p.fichier = os.path.join(tmp, "m.json"); c.p.dernier = {}; c.sortie = os.path.join(tmp, "v.json")
    if mode: c.mode = lambda: mode
    b = BilanTour(c.dossier, c, voiture, sortie or os.path.join(tmp, "t.json")); b.fichier = None; b.ref = ref; out = []; da = None; ev = []
    for r in lire_seance(f):
        b.mesure(r["a"][0], r["cur"], r["valide"])
        if r["last"] > 0 and r["last"] != da:
            if da is not None or r["tour"] > 1 or r["cur"] < 5000: out.append((r["t"], *b.ligne(r["last"], r["a"][0], r["a"][1], t=r["t"]), r)); ev.append((r["t"], "BILAN", out[-1][1]))
            da = r["last"]
        for s, x, j in c.mesure(*r["a"], t=r["t"]):
            if x: ev.append((r["t"], j[:30], x))
    return out, ev, b

if __name__ == "__main__":
    if sys.argv[1:2] == ["init"]:
        circuit, voiture = sys.argv[2], sys.argv[3]; ref = None
        for f in sys.argv[4:]:
            _, _, b = rejouer(f, circuit, voiture, ref); j = os.path.basename(f)[:8]; j = "%s-%s-%s" % (j[:4], j[4:6], j[6:]); vieux = [x["temps_ms"] for x in (ref or {}).get("avant", [])] + ([ref["temps_ms"]] if ref else [])
            if b.ref is not ref: b.ref["date"] = j; [x.update(date=j) for x in b.ref["avant"] if x["temps_ms"] not in vieux]
            ref = b.ref; print(os.path.basename(f), "meilleur jusqu'ici", ref and ref["temps_ms"])
        dst = os.path.join(RAC, "circuits", circuit, "MEILLEUR_TOUR.json"); tous = json.load(open(dst, encoding="utf-8")) if os.path.exists(dst) else {}
        ref["source"] = [os.path.basename(x) for x in sys.argv[4:]]; tous[voiture] = ref; json.dump(tous, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(dst, json.dumps({k: ref[k] for k in ("temps_ms", "ligne_npos", "tranches_ms", "avant")}, ensure_ascii=False))
    else: print(__doc__)
