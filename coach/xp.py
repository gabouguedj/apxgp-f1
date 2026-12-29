# -*- coding: utf-8 -*-
"LE SYSTEME D'XP ."
import collections, glob, json, os, re, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); sys.path.insert(0, ICI); sys.path.append(os.path.join(A, "outils")); import dossier_circuit as _DC
BAREME = {"tour_valide": 20, "tour_invalide": 5,
          "note_base": 50,
          "virage_vert": 5, "virage_progres": 10, "progres_max_par_tour": 4,
          "record": 50, "record_par_centieme": 1, "record_max": 150, "premier_tour_circuit": 100,
          "serie": {3: 30, 5: 60, 10: 120},
          "seance_complete": 50, "seance_tours": 3, "seance_progres_par_point": 5, "seance_progres_max": 100,
          "medaille": {"bronze": 100, "argent": 200, "or": 400, "marco": 800}}
VERSION_NOTES = 6
TITRES = [(1, "Rookie"), (3, "Pilote d'essai"), (6, "Pilote de réserve"), (10, "Titulaire"), (15, "Régulier des points"), (20, "Habitué du podium"), (27, "Vainqueur de Grand Prix"), (35, "Prétendant au titre"), (45, "Champion du monde"), (60, "Légende")]
def cout(n): return 250 + 75 * (n - 1)
def niveau(xp):
    n = 1
    while xp >= cout(n): xp -= cout(n); n += 1
    return n, xp, cout(n)
def titre(n): return [t for k, t in TITRES if n >= k][-1]
class Compte:
    """Etat qui avance tour par tour (le meme en rejeu et en direct)."""
    def __init__(self): self.meilleur = {}; self.serie = 0; self.passages = collections.defaultdict(lambda: collections.deque(maxlen=3)); self.moy = {}
    def xp_tour(self, circuit, temps_ms, valide, notes=None, note_tour=None):
        """notes : {virage: note 0-100} ; note_tour : la note dite par Marco (bilan_tour.noter_tour). Rend une liste [(raison, xp)]."""
        g = []; B = BAREME; pts = max(0, (note_tour or 0) - B["note_base"])
        if not valide: self.serie = 0; g.append(("tour bouclé, limites de piste dépassées", B["tour_invalide"]))
        else:
            g.append(("tour valide", B["tour_valide"])); self.serie += 1
            if self.serie in B["serie"]: g.append(("%d tours valides de suite" % self.serie, B["serie"][self.serie]))
            av = self.meilleur.get(circuit)
            if av is None: g.append(("premier tour valide sur " + circuit, B["premier_tour_circuit"]))
            elif temps_ms < av: g.append(("record personnel, %.3f s de mieux" % ((av - temps_ms) / 1000), min(B["record_max"], B["record"] + int((av - temps_ms) / 10) * B["record_par_centieme"])))
            if av is None or temps_ms < av: self.meilleur[circuit] = temps_ms
        if pts: g.append(("note du tour %d" % note_tour, pts if valide else pts // 2))
        verts = prog = 0
        for v, n in (notes or {}).items():
            if n is None: continue
            p = self.passages[(circuit, v)]
            if len(p) == 3 and n - sum(p) / 3 >= 15: prog += 1
            p.append(n); verts += n >= 85
        if verts: g.append(("%d virage(s) vert(s)" % verts, verts * B["virage_vert"]))
        if prog: g.append(("%d virage(s) en nette progression" % prog, min(prog, B["progres_max_par_tour"]) * B["virage_progres"]))
        return g
    def xp_seance(self, T):
        """Le bonus de fin de seance. T : tours de la seance (circuit, valide, note_tour)."""
        g = []; B = BAREME
        if sum(1 for x in T if x["valide"]) >= B["seance_tours"]: g.append(("séance complète, %d tours valides ou plus" % B["seance_tours"], B["seance_complete"]))
        for c in dict.fromkeys(x["circuit"] for x in T):
            n = [x["note_tour"] for x in T if x["circuit"] == c and x["valide"] and x["note_tour"] is not None]
            if len(n) < B["seance_tours"]: continue
            m = sum(n) / len(n); av = self.moy.get(c)
            if av is not None and m >= av + 1: g.append(("note moyenne en hausse, %.0f contre %.0f" % (m, av), min(B["seance_progres_max"], int(m - av) * B["seance_progres_par_point"])))
            self.moy[c] = m
        return g
def circuits_des_seances():
    d = {}
    try: t = open(os.path.join(A, "seances", "enregistreur.log"), "rb").read().decode("cp1252", "replace")
    except Exception: return d
    for m in re.finditer(r"seances\\(\d{8}_\d{6})\.csv circuit (.+?) voiture (.+)", t):
        l = re.search(r"longueur ([\d.]+)", m.group(3)); v = _DC.variante(m.group(2), float(l.group(1))) if l else None
        d[m.group(1)] = (_DC.nom_trace(m.group(2).strip(), float(l.group(1))) if v else m.group(2).strip(), m.group(3).strip())
    return d
def arbres_virages(seg, fiches, L, AV):
    ech = [{"npos": r["npos"], "v": r["v"], "gaz": r["gaz"], "frein": r["frein"], "volant": r["volant"], "rapport": r["rapport"], "regime": r["regime"], "pat": r["pat"], "t": r["t"]} for r in seg]; out = {}
    for f in fiches:
        try: a = AV.analyser(ech, f, L)
        except Exception: a = None
        if a: out[f["nom"]] = a
    return out
def extraire(f, n, circ, voit, fiches):
    """Les tours d'une seance, avec les MEMES notes que celles que Marco dit (arbre_virage + bilan_tour.noter_tour)."""
    import arbre_virage as AV, bilan_tour as BT
    out = []
    for ms, s, ok in tours(lire(f)):
        cv = vrai_circuit(s, circ); va = _DC.variante(cv)
        if cv not in fiches:
            p = os.path.join(A, "circuits", va or cv.lower().replace(" ", "_"), "IDEAL_VIRAGES.json"); fiches[cv] = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
        F = fiches[cv]; ar = arbres_virages(s, F["virages"], F["longueur_m"], AV) if F else {}; nt = None
        if ar:
            try: a = BT.noter_tour(va or cv.lower().replace(" 24h", "_24h"), ar, ok, False, ms); nt = a["note"] if a else None
            except Exception: nt = None
        out.append({"circuit": cv, "ms": ms, "valide": ok, "notes": {k: a["note"] for k, a in ar.items()}, "note_tour": nt})
    return out
def lire(f):
    import csv
    R = []
    for r in csv.DictReader(open(f, encoding="utf-8")):
        try: R.append({"t": float(r["t_s"]), "npos": float(r["npos"]), "v": float(r["vitesse_kmh"]), "gaz": float(r["gaz"]), "frein": float(r["frein"]), "volant": float(r["volant"]), "rapport": int(float(r["rapport"])), "regime": float(r["regime"]), "pat": max(float(r["patinage_arg"] or 0), float(r["patinage_ard"] or 0)), "valide": int(r["tour_valide"]), "dernier": int(r["dernier_tour_ms"])})
        except (KeyError, ValueError, TypeError): pass
    return R
def tours(R):
    c = [i for i in range(1, len(R)) if R[i - 1]["npos"] - R[i]["npos"] > 0.5]; out = []
    for a, b in zip(c, c[1:]):
        s = R[a:b]
        if s[0]["npos"] > 0.01 or s[-1]["npos"] < 0.99: continue
        pub = next((r["dernier"] for r in R[max(a, b - 10):b + 60] if r["dernier"] != R[a]["dernier"] and r["dernier"] > 0), None)
        roule = sum(min(y["t"] - x["t"], 0.2) for x, y in zip(s, s[1:]))
        if pub and abs(pub / 1000 - roule) < 1.5: out.append((pub, s, all(r["valide"] for r in s[3:-2])))
    return out
def vrai_circuit(seg, journal):
    'Voir CLAUDE.md.'
    if _DC.variante(journal): return journal
    d = sum((a["v"] + b["v"]) / 7.2 * (b["t"] - a["t"]) for a, b in zip(seg, seg[1:]))
    try: L = json.load(open(os.path.join(A, "circuits", "LISTE_OFFICIELLE.json"), encoding="utf-8"))
    except Exception: return journal
    e = lambda c: abs(d / 0.992 / c["longueur_m"] - 1)
    if any(c["nom"] == "Nurburgring" and c["trace"] == "24h" and e(c) < 0.05 for c in L): return "Nurburgring 24h"
    du = [c for c in L if c["nom"] == journal and e(c) < 0.012]
    if du: return journal
    conn = [c for c in L if e(c) < 0.012 and os.path.isdir(os.path.join(A, "circuits", c["nom"].lower().replace(" ", "_")))]
    p = min(conn or L, key=e); v = _DC.variante(p["nom"], p["longueur_m"]); return (_DC.nom_trace(p["nom"], p["longueur_m"]) if v else p["nom"] + ("" if p["trace"] == "GP" else " " + p["trace"])) if e(p) < 0.012 else "circuit inconnu"
def calculer():
    ou = circuits_des_seances(); C = Compte(); livre = []; fiches = {}; pc = os.path.join(ICI, "XP_TOURS.json")
    try: cache = json.load(open(pc, encoding="utf-8"))
    except Exception: cache = {}
    neuf = False; DITES = {}
    try:
        for l in open(os.path.join(A, "sauvegarde", "TOURS.jsonl"), encoding="utf-8"):
            y = json.loads(l)
            if y.get("note") is not None: DITES[(y["seance"].split("#")[0], y["temps_ms"])] = y["note_style"] if y.get("note_style") is not None and y["seance"][:15] <= "20261227_121000" else y["note"]
    except Exception: pass
    for f in sorted(glob.glob(os.path.join(A, "seances", "2*.csv"))):
        n = os.path.basename(f)[:-4]; circ, voit = ou.get(n, ("circuit inconnu", "?")); sig = [os.path.getsize(f), VERSION_NOTES]
        if cache.get(n, {}).get("sig") != sig: cache[n] = {"sig": sig, "voiture": voit, "tours": extraire(f, n, circ, voit, fiches)}; neuf = True
        T = cache[n]["tours"]
        if not T: continue
        C.serie = 0; det = []
        T = [dict(x, note_tour=DITES.get((n, x["ms"]), x["note_tour"])) for x in T]
        for x in T: g = C.xp_tour(x["circuit"], x["ms"], x["valide"], x["notes"], x["note_tour"]); det.append({"circuit": x["circuit"], "temps_s": x["ms"] / 1000, "valide": x["valide"], "note_tour": x["note_tour"], "xp": sum(v for _, v in g), "pourquoi": g})
        fin = C.xp_seance(T)
        livre.append({"seance": n, "circuit": " + ".join(dict.fromkeys(d["circuit"] for d in det)), "voiture": voit, "tours": len(det), "xp": sum(d["xp"] for d in det) + sum(v for _, v in fin), "fin_de_seance": fin, "detail": det})
    if neuf: json.dump(cache, open(pc + ".part", "w", encoding="utf-8"), ensure_ascii=False); os.replace(pc + ".part", pc)
    med = []
    try:
        P = json.load(open(os.path.join(A, "lanceur", "progression.json"), encoding="utf-8"))["chapitres"]
        for k, v in P.items():
            o = ["bronze", "argent", "or", "marco"]; m = v.get("medaille")
            if m in o: med.append({"chapitre": k, "medaille": m, "xp": sum(BAREME["medaille"][x] for x in o[:o.index(m) + 1])})
    except Exception: pass
    calc = sum(l["xp"] for l in livre) + sum(m["xp"] for m in med)

    try: vieux = json.load(open(os.path.join(ICI, "XP.json"), encoding="utf-8"))
    except Exception: vieux = {}
    reprise = vieux.get("reprise", 0) if vieux.get("version") == VERSION_NOTES else max(0, vieux.get("xp_total", 0) - calc)
    tot = calc + reprise; n, dans, besoin = niveau(tot)
    return {"ok": True, "xp_total": tot, "xp_calcule": calc, "reprise": reprise, "version": VERSION_NOTES, "niveau": n, "titre": titre(n), "xp_dans_niveau": dans, "xp_pour_suivant": besoin, "reste": besoin - dans, "prochain_titre": next(({"niveau": k, "titre": t} for k, t in TITRES if k > n), None),
            "derniere_seance": {k: livre[-1][k] for k in ("seance", "circuit", "tours", "xp")} if livre else None, "medailles": med, "livre": livre, "calcule_le": time.strftime("%Y-%m-%d %H:%M:%S")}
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    import points; sys.exit(points.principal(ecrire=True, detail="detail" in sys.argv))
    r = calculer(); json.dump(r, open(os.path.join(ICI, "XP.json.part"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(os.path.join(ICI, "XP.json.part"), os.path.join(ICI, "XP.json"))
    S = [{"seance": l["seance"], "date": "%s/%s/%s %s:%s" % (l["seance"][6:8], l["seance"][4:6], l["seance"][:4], l["seance"][9:11], l["seance"][11:13]), "circuit": l["circuit"], "voiture": l["voiture"], "tours": l["tours"], "tours_valides": sum(d["valide"] for d in l["detail"]),
          "meilleurs_s": {c: min(d["temps_s"] for d in l["detail"] if d["circuit"] == c and d["valide"]) for c in {d["circuit"] for d in l["detail"] if d["valide"]}}, "note_moyenne": (lambda n: round(sum(n) / len(n), 1) if n else None)([d["note_tour"] for d in l["detail"] if d["valide"] and d["note_tour"] is not None]), "xp": l["xp"], "xp_detail": l["fin_de_seance"]} for l in r["livre"]]
    try: q = os.path.join(A, "sauvegarde", "SEANCES.json"); json.dump(S, open(q + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(q + ".part", q)
    except Exception as e: print("SEANCES.json :", e)
    try: import notes_pilote; notes_pilote.ecrire(r)
    except Exception as e: print("NOTES.json :", repr(e))
    if "detail" in sys.argv:
        for l in r["livre"]: print(l["seance"], l["circuit"], l["voiture"], l["tours"], "tours", l["xp"], "XP", l["fin_de_seance"]); [print("    %.3f %s %4d XP : %s" % (d["temps_s"], "valide  " if d["valide"] else "invalide", d["xp"], " ; ".join("%s +%d" % tuple(x) for x in d["pourquoi"]))) for d in l["detail"]]
    print(json.dumps({k: v for k, v in r.items() if k != "livre"}, ensure_ascii=False))
