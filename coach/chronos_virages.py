# -*- coding: utf-8 -*-
"SON CHRONO PAR VIRAGE CONTRE CELUI DE L'IA , pour l'onglet Compétences."
import collections, csv, json, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI) if ICI not in sys.path else None
import notes_pilote as NP, chrono_virage as CV, tours_ia as TI
A = NP.A; SEANCES = os.path.join(A, "seances"); GARDE = os.path.join(A, "sauvegarde", "CHRONOS_VIRAGES.json"); VERSION = 1
RECENTS, MINI_PROGRES, RATE, DOUBLE, COLLE_M, PAREIL_S = 5, 6, 1.35, 2.0, 30.0, 0.021
SUJETS = ("freinage", "trajectoire", "vitesse", "rapports")
_f = {}
def fiche(d):
    """Les virages du circuit : [(nom, début du virage, fin du virage, début du virage suivant ou None s'il est collé, temps de l'IA pour la relance)], positions de 0 à 1."""
    if d not in _f:
        try:
            D = os.path.join(A, "circuits", d); I = json.load(open(os.path.join(D, "IDEAL_VIRAGES.json"), encoding="utf-8")); L = I["longueur_m"]; B = [(v["nom"], *CV.bornes(v, L)) for v in I["virages"]]; out = {}
            for i, (n, a, b) in enumerate(B):
                s = B[(i + 1) % len(B)][1]; m = (s - b) % 1.0; s = None if m * L < COLLE_M or m > .9 or len(B) < 2 else b + m; out[n] = (a, b, s, None if s is None else TI.temps(D, b, s))
            _f[d] = out
        except Exception: _f[d] = {}
    return _f[d]
def lisible(g):
    "Les mesures jusqu'au premier morceau illisible :"
    try: yield from g
    except csv.Error: return
def traces(f):
    """La séance en morceaux d'un seul tenant : [[(position qui grandit d'un tour à l'autre, secondes, tour encore valide)]]. Un retour au stand ou une pause coupe."""
    import bilan_tour as BT; out = []; T = []; k = 0; p = None
    for r in lisible(BT.lire_seance(f)):
        n, t, ok = r["a"][0], r["t"], r["valide"]
        if p is not None:
            d = n - p[0]
            if d < -.5: k += 1; d += 1
            if d > .01 or d < -.002 or not 0 <= t - p[1] < 1.0: out.append(T); T = []; k = 0
            elif T and k + n <= T[-1][0]: p = (n, t); continue
        T.append((k + n, t, ok)); p = (n, t)
    out.append(T); return [x for x in out if len(x) > 20]
def passe(T, z):
    """(secondes, valide) quand il franchit la position z dans ce morceau ; None sinon."""
    import bisect
    i = bisect.bisect_left(T, (z,))
    if i == 0 or i >= len(T): return None
    (x0, t0, _), (x1, t1, ok) = T[i - 1], T[i]; return t0 + (t1 - t0) * (z - x0) / (x1 - x0), ok
def mesurer(f, d, P):
    """P : les passages gardés de cette séance, dans l'ordre. Rend pour chacun [relance en secondes ou None, a-t-il coupé la piste dans ce virage]. Le passage est reconnu à son chrono."""
    F = fiche(d); M = collections.defaultdict(list); out = []
    for T in traces(f):
        for k in range(int(T[-1][0]) + 2):
            for n, (a, b, s, _) in F.items():
                x, y = passe(T, k + a if a >= 0 else k + a + 1), passe(T, k + b if a >= 0 else k + b + 1)
                if not x or not y: continue
                z = None if s is None else passe(T, k + s if a >= 0 else k + s + 1); M[n].append([round(y[0] - x[0], 3), None if z is None else round(z[0] - y[0], 3), bool(x[1]) and not y[1]])
    for n, s in P:
        q = next((x for x in M.get(n, []) if s is not None and abs(x[0] - s) <= PAREIL_S), None)
        if q: M[n].remove(q)
        out.append([q[1], q[2]] if q else [None, False])
    return out
def passages():
    """Les passages au sec, par séance : {séance: (circuit, [ligne de VIRAGES.jsonl])}."""
    T = NP.lignes("TOURS.jsonl"); non = {t["seance"].split("#")[0] for t in T if t.get("meteo") == "pluie"} | set(NP.lire(os.path.join(A, "sauvegarde", "SEANCES_ECARTEES.json"), [])); S = collections.OrderedDict()
    for v in NP.lignes("VIRAGES.jsonl"):
        if v["seance"].split("#")[0] in non or "sf25" not in "".join(c for c in str(v.get("voiture") or "sf25").lower() if c.isalnum()) or not (v.get("chrono") or {}).get("s"): continue
        d = NP.dossier(v["circuit"])
        if d: S.setdefault((v["seance"].split("#")[0], d), []).append(v)
    return S
def mettre_a_jour(ecrire=True):
    """Mesure les séances nouvelles ou qui ont grandi ; les autres viennent du fichier gardé."""
    g = NP.lire(GARDE, {}); G = g.get("seances", {}) if g.get("version") == VERSION else {}; S = passages(); neuf = False
    for (s, d), l in S.items():
        k = s + " " + d; f = os.path.join(SEANCES, s + ".csv")
        if not os.path.exists(f): continue
        sig = [os.path.getsize(f), len(l)]
        if (G.get(k) or {}).get("sig") == sig: continue
        try: G[k] = {"sig": sig, "p": mesurer(f, d, [(v["virage"], v["chrono"]["s"]) for v in l])}; neuf = True
        except Exception as e: print("chronos :", k, repr(e), file=sys.stderr)
    if neuf and ecrire:
        with open(GARDE + ".part", "w", encoding="utf-8") as h: json.dump({"version": VERSION, "seances": G}, h, ensure_ascii=False)
        os.replace(GARDE + ".part", GARDE)
    return S, G
def moyenne(l, ia):
    """La moyenne sans les passages ratés ; None s'il n'y a rien."""
    l = [x for x in l if x is not None]
    if not l: return None
    m = sorted(l)[(len(l) - 1) // 2]; l = [x for x in l if x <= RATE * m and (not ia or x <= DOUBLE * ia)]; return sum(l) / len(l) if l else None
def ar(x): return None if x is None else round(x + 0.0, 2)
def moins(a, b): return None if a is None or b is None else a - b
def virage(n, l, ia, ria):
    """l : [(ligne de VIRAGES.jsonl, relance, coupé)], du plus ancien au plus récent."""
    s = [v["chrono"]["s"] for v, _, _ in l]; r = [x for _, x, _ in l]; N = len(l); k = min(RECENTS, N // 2) if N >= MINI_PROGRES else min(RECENTS, N)
    net = [x for x, (_, _, c) in zip(s, l) if not c] or s; rec, rr = moyenne(s[-k:], ia), moyenne(r[-k:], ria); ev, er = moins(rec, ia), moins(rr, ria); pv = pr = None
    if N >= MINI_PROGRES: pv = moins(rec, moyenne(s[:k], None)); pr = moins(rr, moyenne(r[:k], None))
    SJ = {q: NP.ent(NP.moy([(v.get("sujets") or {}).get(q) for v, _, _ in l[-k:]])) for q in SUJETS}; w = [q for q in SUJETS if SJ[q] is not None]
    return {"numero": l[-1][0].get("numero"), "virage": n, "passages": N, "meilleur": ar(min(net)), "recent": ar(rec), "ia": ar(ia), "ecart": ar(ev), "relance": ar(rr), "relance_ia": ar(ria), "relance_ecart": ar(er),
            "perdu": None if ev is None else ar(ev + (er or 0.0)), "progres": None if pv is None else ar(pv + (pr or 0.0)), "sujets": SJ, "pire": min(w, key=lambda q: SJ[q]) if w else None}
def etat(ecrire=True):
    """Pour l'écran : {"ok", "circuits": {id: {"virages": [du plus coûteux au moins coûteux], "perdu", "progres"}}}."""
    S, G = mettre_a_jour(ecrire); V = collections.defaultdict(lambda: collections.defaultdict(list)); C = {}
    for (s, d), l in S.items():
        P = (G.get(s + " " + d) or {}).get("p") or []
        for i, v in enumerate(l): V[d][v["virage"]].append((v, *(P[i] if i < len(P) else (None, False))))
    for d, vs in V.items():
        D = os.path.join(A, "circuits", d); F = fiche(d); X = [virage(n, l, CV.reference(D, n), F[n][3]) for n, l in vs.items() if n in F]
        X.sort(key=lambda x: (x["perdu"] is None, -(x["perdu"] or 0))); p = [x["perdu"] for x in X if x["perdu"] is not None]; g = [x["progres"] for x in X if x["progres"] is not None]
        if X: C[d] = {"virages": X, "perdu": ar(sum(p)) if p else None, "progres": ar(sum(g)) if g else None, "en_tout": len(F)}
    return {"ok": bool(C), "recents": RECENTS, "circuits": C}
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    r = etat("voir" not in sys.argv)
    for d, c in r["circuits"].items():
        print("\n%s : %s s perdues par tour, %s depuis les débuts" % (d, c["perdu"], c["progres"]))
        for x in c["virages"]: print("  %2s %-24s %3d passages | mieux %5.2f moyenne %5s IA %5s écart %5s | relance %6s IA %6s écart %5s | perdu %5s progrès %5s | %s" % (x["numero"], x["virage"], x["passages"], x["meilleur"], x["recent"], x["ia"], x["ecart"], x["relance"], x["relance_ia"], x["relance_ecart"], x["perdu"], x["progres"], x["pire"]))
