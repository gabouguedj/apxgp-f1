# -*- coding: utf-8 -*-
'LES POINTS DE PROGRESSION .'
import glob, json, math, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
for d in (os.path.join(A, "outils"), ICI):
    if d not in sys.path: sys.path.insert(0, d)
import xp as LECTEUR
from dossier_circuit import dossier

CIRCUITS = ("imola", "monza", "spa", "austin", "suzuka", "red_bull_ring", "paul_ricard", "nurburgring_gp", "laguna_seca", "watkins_glen", "mount_panorama", "fuji", "brands_hatch", "sebring", "road_atlanta", "donington", "kyalami", "oulton_park")
PALIERS = ((50, 100), (60, 200), (70, 400), (75, 600), (80, 900), (85, 1250), (90, 1700), (95, 2400), (98, 2850), (100, 3300))
MISSION = {"aucune": 0, "bronze": 700, "argent": 1250, "or": 1800}
VIRAGE = (("or", 90), ("argent", 80), ("bronze", 70))
NIVEAU_MAX = 60

PLEIN = dict(PALIERS)[100]; ENTRAINEMENT = PLEIN * len(CIRCUITS); RANG = list(MISSION)
SEUILS = [round(ENTRAINEMENT * ((n - 1) / (NIVEAU_MAX - 1)) ** 2) for n in range(1, NIVEAU_MAX + 1)]
def niveau(t): return sum(t >= s for s in SEUILS)
def titre(n): return LECTEUR.titre(n)
def gain(palier): p = [0] + [x for _, x in PALIERS]; i = [n for n, _ in PALIERS].index(palier); return p[i + 1] - p[i]
def franchis(note): return [n for n, _ in PALIERS if note is not None and note >= n]
def points_circuit(note): return sum(gain(n) for n in franchis(note))
def lire(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
ANCIENNES_NOTES = "20261227_121000"
def acquise(y):
    'Voir CLAUDE.md.'
    return y["note_style"] if y.get("note_style") is not None and str(y.get("seance", "9"))[:15] <= ANCIENNES_NOTES else y.get("note")
def lignes(nom):
    out = []
    try:
        for l in open(os.path.join(A, "sauvegarde", nom), encoding="utf-8"):
            try: y = json.loads(l); out.append(dict(y, note=acquise(y)) if "note" in y else y)
            except ValueError: pass
    except OSError: pass
    return out
def deposer(p, x, **k):
    """Écrit d'un coup, jamais à moitié ; réessaie si un autre programme lit le fichier à cet instant."""
    with open(p + ".part", "w", encoding="utf-8") as f: json.dump(x, f, ensure_ascii=False, **k)
    for i in range(12):
        try: os.replace(p + ".part", p); return
        except PermissionError:
            if i == 11: raise
            time.sleep(0.1)
def bonne_voiture(v): return v is None or "sf25" in "".join(c for c in str(v).lower() if c.isalnum())
def identifiant(nom, ms=None):
    """Nom donné par le jeu -> un des 18 circuits, ou None. La Nordschleife ne doit jamais passer pour le petit Nürburgring : le jeu les appelle tous les deux « Nurburgring »."""
    s = "_".join(str(nom).lower().split())
    if s in CIRCUITS: return s
    if any(x in s for x in ("nordschleife", "24h", "touristen")): return None
    c = dossier(nom); return None if c not in CIRCUITS or (c == "nurburgring_gp" and ms and ms > 180000) else c

def seances(relire=False):
    """XP_TOURS.json : les tours de chaque séance. relire=True : lit les séances nouvelles et garde le fichier (comme xp.py) ; False : ne lit que ce qui est déjà gardé."""
    p = os.path.join(ICI, "XP_TOURS.json"); X = lire(p, {})
    if relire:
        ou = LECTEUR.circuits_des_seances(); fiches = {}; neuf = False
        for f in sorted(glob.glob(os.path.join(A, "seances", "2*.csv"))):
            n = os.path.basename(f)[:-4]; circ, voit = ou.get(n, ("circuit inconnu", "?")); sig = [os.path.getsize(f), LECTEUR.VERSION_NOTES]
            if X.get(n, {}).get("sig") != sig: X[n] = {"sig": sig, "voiture": voit, "tours": LECTEUR.extraire(f, n, circ, voit, fiches)}; neuf = True
        if neuf: deposer(p, X)
    return X
def propre(nom): return nom if nom != nom.lower() or nom == "circuit inconnu" else nom.replace("_", " ").title()
def tours(X, T):
    """Tous les tours complets, du plus ancien au plus récent. X : XP_TOURS.json ; T : TOURS.jsonl, qui garde la note que Marco a DITE : elle passe avant le recalcul."""
    dite = {(y["seance"].split("#")[0], y["temps_ms"]): y for y in T}; out = []; vus = set()
    for s in sorted(X):
        for t in X[s].get("tours", []):
            k = (s, t["ms"]); y = dite.get(k); vus.add(k); nom = t["circuit"]; note, ok = t.get("note_tour"), bool(t["valide"])
            if y:
                if nom == "circuit inconnu": nom = propre(y["circuit"])
                if identifiant(y["circuit"]) == identifiant(nom): note, ok = (note if y.get("note") is None else y["note"]), bool(y.get("valide"))
            out.append({"seance": s, "circuit": nom, "id": identifiant(nom, t["ms"]), "ms": t["ms"], "valide": ok, "note": note, "voiture": X[s].get("voiture")})
    for y in T:
        k = (y["seance"].split("#")[0], y["temps_ms"])
        if k not in vus and y.get("complet", True): vus.add(k); out.append({"seance": k[0], "circuit": propre(y["circuit"]), "id": identifiant(y["circuit"], y["temps_ms"]), "ms": y["temps_ms"], "valide": bool(y.get("valide")), "note": y.get("note"), "voiture": y.get("voiture")})
    out.sort(key=lambda t: t["seance"]); return out
def missions():
    """Les missions des chapitres (ni stages, ni détours) : [(clé, "exercice" ou "course")]."""
    return [(c["cle"], "exercice" if m["type"] == "exercice" else "course") for c in lire(os.path.join(A, "histoire", "episodes.json"), {"chapitres": []})["chapitres"] for m in c["missions"]]
def medailles_missions(etat, liste, acquis=()):
    '{"ep01.course":'
    M = (etat or {}).get("missions", {}); out = {}; haut = lambda *l: max((x if x in RANG else "or" if x == "marco" else "aucune" for x in l), key=RANG.index)
    for c, m in liste:
        x = M.get(c, {}).get(m, {}); v = [x.get("medaille", "aucune"), dict(acquis).get(c + "." + m, "aucune")]
        if x.get("saute"): v.append(M.get(c, {}).get("course", {}).get("medaille", "aucune"))
        out[c + "." + m] = haut(*v)
    return out
def medailles_virages(V, acquis=None):
    '{circuit:'
    out = {c: {v: dict(x) for v, x in d.items()} for c, d in (acquis or {}).items()}
    for v in V:
        c = identifiant(v["circuit"])
        if c not in CIRCUITS or v.get("note") is None or not bonne_voiture(v.get("voiture")): continue
        x = out.setdefault(c, {}).setdefault(v["virage"], {"note": 0, "numero": v.get("numero")}); x["note"] = max(x["note"], v["note"])
    for d in out.values():
        for x in d.values(): x["medaille"] = next((n for n, s in VIRAGE if x["note"] >= s), "aucune")
    return out

def compter(T, etat=None, liste=(), V=(), vieux=None, ecartees=()):
    """T : tours() ; etat : etat_histoire.json ; liste : missions() ; V : VIRAGES.jsonl ; vieux : le XP.json d'avant (ses paliers restent acquis) ; ecartees : séances qui ne comptent pas."""
    vieux = vieux if (vieux or {}).get("systeme") == 2 else {}; dehors = set(ecartees); P, R, livre = {}, {}, []
    for c, d in vieux.get("paliers", {}).items():
        d = {n: x for n, x in d.items() if x.get("seance") not in dehors and int(n) in dict(PALIERS)}
        if c in CIRCUITS and d: P[c] = d
    for c, r in vieux.get("records", {}).items():
        if c in CIRCUITS and r.get("seance") not in dehors: R[c] = r
    refaits = {}
    for t in T:
        if t["seance"] in dehors: continue
        if not livre or livre[-1]["seance"] != t["seance"]: livre.append({"seance": t["seance"], "circuits": [], "voiture": t["voiture"], "tours": 0, "xp": 0, "fin_de_seance": [], "detail": []})
        l = livre[-1]; c, g = t["id"], []
        if c in CIRCUITS and t["valide"] and t["note"] is not None and bonne_voiture(t["voiture"]):
            info = {"note": t["note"], "ms": t["ms"], "seance": t["seance"]}
            for n in franchis(t["note"]):
                if n in refaits.setdefault(c, set()): continue
                refaits[c].add(n); g.append(("%s : note %d franchie" % (t["circuit"], n), gain(n))); P.setdefault(c, {}).setdefault(str(n), info)
            if t["note"] > R.get(c, {}).get("note", -1): R[c] = info
        l["detail"].append({"circuit": t["circuit"], "temps_s": t["ms"] / 1000, "valide": t["valide"], "note_tour": t["note"], "xp": sum(x for _, x in g), "pourquoi": g}); l["tours"] += 1; l["xp"] += l["detail"][-1]["xp"]
        if t["circuit"] not in l["circuits"]: l["circuits"].append(t["circuit"])
    for l in livre: l["circuit"] = " + ".join(l.pop("circuits"))
    M = medailles_missions(etat, liste, vieux.get("missions", {})); e = sum(gain(int(n)) for d in P.values() for n in d); a = sum(MISSION[m] for m in M.values()); tot = e + a; n = niveau(tot); plein = ENTRAINEMENT + MISSION["or"] * len(liste)
    bas = SEUILS[n - 1]; haut = SEUILS[n] if n < NIVEAU_MAX else None; der = SEUILS[-1] - SEUILS[-2]
    return {"ok": True, "systeme": 2, "version": LECTEUR.VERSION_NOTES, "xp_total": tot, "xp_calcule": tot, "reprise": 0, "niveau": n, "titre": titre(n), "xp_dans_niveau": tot - bas if haut else der, "xp_pour_suivant": haut - bas if haut else der, "reste": haut - tot if haut else 0,
            "prochain_titre": next(({"niveau": k, "titre": t} for k, t in LECTEUR.TITRES if k > n), None), "entrainement": e, "aventure": a, "maximum": plein, "pour_cent": math.floor(1000 * tot / plein) / 10,
            "paliers": P, "records": R, "prochains": {c: {"note": p, "points": gain(p)} for c in CIRCUITS for p in [next((n for n, _ in PALIERS if str(n) not in P.get(c, {})), None)] if p},
            "missions": M, "medailles": [{"chapitre": k.split(".")[0], "mission": k.split(".")[1], "medaille": m, "xp": MISSION[m]} for k, m in M.items() if m != "aucune"], "medailles_virages": medailles_virages(V, vieux.get("medailles_virages")),
            "derniere_seance": {k: livre[-1][k] for k in ("seance", "circuit", "tours", "xp")} if livre else None, "livre": livre, "calcule_le": time.strftime("%Y-%m-%d %H:%M:%S")}
def calculer(relire=False):
    """Le résultat complet, depuis les fichiers. sauvegarde\\SEANCES_ECARTEES.json (facultatif) : liste de séances à ne pas compter, par exemple celles où l'IA conduit sa voiture."""
    return compter(tours(seances(relire), lignes("TOURS.jsonl")), lire(os.path.join(A, "histoire", "etat_histoire.json"), {}), missions(), lignes("VIRAGES.jsonl"), lire(os.path.join(ICI, "XP.json"), {}), lire(os.path.join(A, "sauvegarde", "SEANCES_ECARTEES.json"), []))
def resume_seances(r):
    """La forme de sauvegarde\\SEANCES.json, inchangée."""
    out = []
    for l in r["livre"]:
        s = l["seance"]; ok = [d for d in l["detail"] if d["valide"]]; n = [d["note_tour"] for d in ok if d["note_tour"] is not None]
        out.append({"seance": s, "date": "%s/%s/%s %s:%s" % (s[6:8], s[4:6], s[:4], s[9:11], s[11:13]), "circuit": l["circuit"], "voiture": l["voiture"], "tours": l["tours"], "tours_valides": len(ok), "meilleurs_s": {c: min(d["temps_s"] for d in ok if d["circuit"] == c) for c in dict.fromkeys(d["circuit"] for d in ok)},
                    "note_moyenne": round(sum(n) / len(n), 1) if n else None, "xp": l["xp"], "xp_detail": l["fin_de_seance"]})
    return out
def principal(ecrire=False, detail=False):
    r = calculer(relire=ecrire)
    if ecrire:
        deposer(os.path.join(ICI, "XP.json"), r, indent=1)
        try: deposer(os.path.join(A, "sauvegarde", "SEANCES.json"), resume_seances(r), indent=1)
        except Exception as e: print("SEANCES.json :", repr(e))
        try: import notes_pilote; notes_pilote.ecrire(r)
        except Exception as e: print("NOTES.json :", repr(e))
        try: import chronos_virages; chronos_virages.mettre_a_jour()
        except Exception as e: print("CHRONOS_VIRAGES.json :", repr(e))
    if detail:
        for l in r["livre"]:
            print(l["seance"], l["circuit"], l["voiture"], l["tours"], "tours", l["xp"], "points")
            for d in l["detail"]: print("    %.3f %s note %s %5d : %s" % (d["temps_s"], "valide  " if d["valide"] else "invalide", d["note_tour"], d["xp"], " ; ".join("%s +%d" % x for x in d["pourquoi"]) or "pas de palier nouveau"))
    print(json.dumps({k: v for k, v in r.items() if k not in ("livre", "missions", "medailles")}, ensure_ascii=False)); return 0
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    sys.exit(principal("ecrire" in sys.argv, "detail" in sys.argv))
