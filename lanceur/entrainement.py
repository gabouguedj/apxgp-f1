# -*- coding: utf-8 -*-
'LE MODE ENTRAÎNEMENT .'
import glob, json, os, subprocess, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); CI = os.path.join(A, "circuits"); SV = os.path.join(A, "sauvegarde")
NOMS = {"imola": "Imola", "monza": "Monza", "spa": "Spa-Francorchamps", "austin": "Austin", "suzuka": "Suzuka", "red_bull_ring": "Red Bull Ring", "paul_ricard": "Paul Ricard", "nurburgring_gp": "Nürburgring", "nurburgring_24h": "Grand Nürburgring", "laguna_seca": "Laguna Seca", "watkins_glen": "Watkins Glen", "mount_panorama": "Mount Panorama", "fuji": "Fuji", "brands_hatch": "Brands Hatch", "sebring": "Sebring", "road_atlanta": "Road Atlanta", "donington": "Donington Park", "kyalami": "Kyalami", "oulton_park": "Oulton Park"}
sys.path.append(os.path.join(A, "outils")); import variantes as VA
NOMS.update({c: x["affiche"] for c, x in VA.VARIANTES.items()})
MODELE = {"imola": "ESSAIS_imola_GP", "spa": "COURSE_spa_1", "austin": "COURSE_austin_1", "mount_panorama": "COURSE_scan_bathurst", "nurburgring_gp": "COURSE_scan_nurburgring", "oulton_park": "COURSE_scan_oulton"}
SUJETS = {"freinage": ("freinage", "le freinage"), "trajectoire": ("trace", "la trajectoire"), "vitesse": ("vitesse", "la vitesse de passage"), "rapports": ("rapports", "les rapports"), "gaz": ("gaz", "la remise des gaz")}
def sujets(s): L = str(s or "").split("+"); return [k for k in SUJETS if k in L] if len(L) <= 3 and len(set(L)) == len(L) and all(x in SUJETS for x in L) else []
def ensemble(L): return L[0] if len(L) == 1 else ", ".join(L[:-1]) + " et " + L[-1]
def modes():
    'Voir CLAUDE.md.'
    c = os.path.join(A, "coach"); c in sys.path or sys.path.insert(0, c); import decouverte_qualif; return decouverte_qualif
def chrono(ms): return "%d:%06.3f" % (ms // 60000, ms % 60000 / 1000) if ms else ""
def noms_virages(c): return [f["nom"].replace(" [C]", "") for f in (lire(os.path.join(CI, c, "IDEAL_VIRAGES.json"), {}) or {}).get("virages", [])]
def temps_valides(c, T): return [t["temps_ms"] for t in T if t["circuit"] == c and t.get("valide") and t.get("complet", True) and t.get("temps_ms")]
CIEL = {"clair": "CLEAR", "couvert": "OVERCAST", "pluie": "RAIN"}; PALIERS = (("bronze", 70), ("argent", 80), ("or", 90)); PH = ("entree", "corde", "sortie")
def ecole():
    "L'école de Marco :"
    c = os.path.join(A, "coach"); c in sys.path or sys.path.insert(0, c); import lecons; return lecons
def troncons_de(c):
    "Les tronçons d'un long circuit ;"
    d = os.path.join(CI, str(c))
    if not os.path.exists(os.path.join(d, "TRONCONS.json")): return []
    q = os.path.join(A, "coach"); q in sys.path or sys.path.insert(0, q); import troncons; return troncons.lire(d)
def troncon(q): return next((t for t in troncons_de(q.get("circuit")) if t["id"] == q.get("troncon")), None)
def programme():
    'Voir CLAUDE.md.'
    c = os.path.join(A, "coach"); c in sys.path or sys.path.insert(0, c); import programme; return programme
def lire(p, d=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def ecrire(p, x):
    with open(p + ".part", "w", encoding="utf-8") as f: json.dump(x, f, ensure_ascii=False, indent=1)
    for i in range(12):
        try: os.replace(p + ".part", p); return
        except PermissionError:
            if i == 11: raise
            time.sleep(0.15)
def lignes(n):
    out = []
    try:
        for l in open(os.path.join(SV, n), encoding="utf-8"):
            try: out.append(json.loads(l))
            except ValueError: pass
    except OSError: pass
    return out
def modele(c): return MODELE.get(c, "COURSE_scan_" + c) + ".json"
def moy(l): l = [x for x in l if x is not None]; return round(sum(l) / len(l)) if l else None
def phase(v, m):
    q = (v.get("notes_12") or {}).get(m) or {}; return moy([x if isinstance(x, (int, float)) else (x or {}).get("note") for x in q.values()])
_ID = {}
def id_circuit(n):
    if n in NOMS: return n
    if n in _ID: return _ID[n]
    try:
        from dossier_circuit import dossier; d = dossier(n)
        if d: _ID[n] = d
        return d or n
    except Exception: return n
def dernier(V, c, nom, k=5):
    """Ses k derniers passages dans ce virage."""
    return [v for v in V if v["circuit"] == c and v["virage"] == nom][-k:]
_CH = {}
def perdus(c):
    """{virage: secondes perdues sur l'IA} de l'onglet Compétences (coach\\chronos_virages.py) : la même chose doit avoir le même chiffre sur les deux pages."""
    try:
        if not _CH: k = os.path.join(A, "coach"); k in sys.path or sys.path.insert(0, k); import chronos_virages; _CH.update(chronos_virages.etat(False)["circuits"] or {"": {"virages": []}})
        return {v["virage"].replace(" [C]", ""): v["perdu"] for v in _CH.get(c, {"virages": []})["virages"] if v["perdu"] is not None}
    except Exception: return {}
def pertes_ia(c, I, t):
    '{virage:'
    try:
        k = os.path.join(A, "coach"); k in sys.path or sys.path.insert(0, k); import tours_ia as TI; d = os.path.join(CI, c); F = I["virages"]; L = [x["tranches_s"] for x in t if x.get("tranches_s") and x.get("complet") and x.get("meteo") != "pluie"][-5:]; out = {}
        for i, f in enumerate(F):
            z = f["zone"][0]; n = f["nom"]; fin = i == len(F) - 1; ia = TI.temps(d, z, F[0]["zone"][0] if fin else F[i + 1]["zone"][0]); v = sorted(x[n] + (x["ligne des stands"] if fin else 0) - ia for x in L if n in x and "ligne des stands" in x)
            if v: out[n.replace(" [C]", "")] = round(v[len(v) // 2], 2)
        return out
    except Exception: return {}
def numero(n): return "%d%s" % (n, chr(96 + round(n % 1 * 10))) if isinstance(n, float) and n % 1 else n
def fiche(c, V, T):
    d = os.path.join(CI, c); I = lire(os.path.join(d, "IDEAL_VIRAGES.json")); mo = os.path.exists(os.path.join(ICI, "modeles", modele(c)))
    if not I: return {"id": c, "nom": NOMS[c], "trace": "", "longueur_m": 0, "pret": False, "raison": "pas encore reconnu", "record_ms": None, "ia_ms": None, "note": None, "tours": 0, "plan": None, "virages": []}
    K = (lire(os.path.join(d, "CONSEILS_VIRAGES.json"), {}) or {}).get("virages", {}); H = (lire(os.path.join(d, "CHRONO_VIRAGES_IA.json"), {}) or {}).get("virages", {}); CA = {x["nom"].replace(" [C]", ""): x for x in (lire(os.path.join(d, "CARTE.json"), {}) or {}).get("virages", []) if x.get("nom")}
    M = lire(os.path.join(d, "TOUR_MODELE_IA.json"), {}); P = [p[1:3] for p in M.get("trajectoire", [])]; t = [x for x in T if x["circuit"] == c]; val = [x["temps_ms"] for x in t if x.get("valide") and x.get("complet", True)]; vi = []; PE = (perdus(c) or pertes_ia(c, I, t)) if t else {}
    for f in I["virages"]:
        n = f["nom"].replace(" [C]", ""); L = dernier(V, c, n); ph = {m: moy([phase(v, m) for v in L]) for m in PH}; ec = [(v.get("chrono") or {}).get("ecart") for v in L if (v.get("chrono") or {}).get("ecart") is not None]
        co = (K.get(n) or {}).get("conseils") or []
        vi.append({"n": numero(f.get("numero")), "nom": n, "sens": (CA.get(n) or {}).get("sens") or next((s for s in ("gauche", "droite") if s in str(f.get("type", ""))), None), "npos": f["corde"]["npos"], "vc_ia": round(f["corde"]["vitesse_kmh"]), "note": moy([v["note"] for v in L]), "mieux": max([v["note"] for v in V if v["circuit"] == c and v["virage"] == n and v.get("note") is not None], default=None), **ph, "ecart_s": PE[n] if n in PE else round(sum(ec) / len(ec), 2) if ec else None, "conseil": co[0] if co else "", "passages": len([1 for v in V if v["circuit"] == c and v["virage"] == n])})
    pl = None
    if P and isinstance(P[0], (list, tuple)):
        X = [p[0] for p in P]; Y = [p[1] for p in P]; x0, y0 = min(X), min(Y); k = max(max(X) - x0, max(Y) - y0) or 1; pl = [[round((x - x0) / k, 4), round((y - y0) / k, 4)] for x, y in zip(X, Y)][::max(1, len(P) // (160 if len(P) < 2000 else 640))]
    fa = {"famille": VA.famille(c), "famille_nom": NOMS[VA.famille(c)], "version": VA.VERSION.get(c) or VA.VARIANTES[c]["version"], "tuile": VA.COURT.get(c), "rang": VA.rang(c), "variante": c in VA.VARIANTES} if c in VA.VERSION or c in VA.VARIANTES else {}
    return {"id": c, **fa, "nom": NOMS[c], "trace": {"nurburgring_gp": "Grand Prix", "nurburgring_24h": "24 Heures"}.get(c) or fa.get("version") or I.get("trace", ""), "longueur_m": round(I["longueur_m"]), "pret": mo, "raison": None if mo else "séance du jeu pas encore prête", "record_ms": min(val) if val else None, "ia_ms": I.get("tour_ia_ms"), "note": moy([x.get("note") for x in t[-5:]]), "tours": len(t), "mieux": meilleur({"circuit": c, "genre": "libre"}, V, T), "mieux_sujets": {s: meilleur({"circuit": c, "genre": "sujet", "sujet": s}, V, T) for s in SUJETS}, "plan": pl, "virages": vi, **({"troncons": [{**{k: x[k] for k in ("id", "n", "nom", "a", "b", "conseil", "virages")}, "note": moy([y["note"] for y in vi if y["nom"] in x["virages"]]), "mieux": meilleur({"circuit": c, "genre": "troncon", "troncon": x["id"]}, V, T)} for x in troncons_de(c)]} if troncons_de(c) else {})}
def liste():
    V, T = lignes("VIRAGES.jsonl"), lignes("TOURS.jsonl"); _CH.clear()
    for L in (V, T):
        for x in L: x["circuit"] = id_circuit(x["circuit"])
    pr = VA.pretes(CI); C = [fiche(c, V, T) for c in NOMS if c not in VA.VARIANTES or c in pr]; C.sort(key=lambda c: (not c["pret"], -c["tours"], list(NOMS).index(c["id"]))); i = {c["id"]: k for k, c in enumerate(C)}; a, b = sorted((i["nurburgring_gp"], i["nurburgring_24h"])); C.insert(a + 1, C.pop(b)); return {"ok": True, "circuits": C, "propose": proposer(C[0]["id"], C) if C else None}
GARDE = "LISTE_ENTRAINEMENT.json"; LUS = ("IDEAL_VIRAGES.json", "CONSEILS_VIRAGES.json", "CHRONO_VIRAGES_IA.json", "CARTE.json", "TOUR_MODELE_IA.json", "TRONCONS.json", "TOUR_IA100.json", "TYPIQUE_IA.json")
def signature():
    """L'état de tout ce que lit la liste : si rien n'a bougé depuis la dernière fois, la même réponse ressort tout de suite."""
    import hashlib; S = []
    for d, fin in [(SV, ""), (os.path.join(ICI, "modeles"), ""), (ICI, ".py"), (os.path.join(A, "coach"), (".py", ".json")), (os.path.join(A, "outils"), ".py")] + [(x.path, LUS) for x in os.scandir(CI) if x.is_dir()]:
        for f in os.scandir(d):
            if f.name != GARDE and not f.name.endswith(".part") and f.name.endswith(fin) and f.is_file(): s = f.stat(); S.append((d, f.name, s.st_size, s.st_mtime_ns))
    return hashlib.md5(repr(sorted(S)).encode()).hexdigest()
def liste_gardee():
    'Voir CLAUDE.md.'
    p = os.path.join(SV, GARDE)
    try:
        s = signature(); g = lire(p) or {}
        if g.get("signature") == s: return g["liste"]
    except OSError: s = None
    r = liste()
    try: s and ecrire(p, {"signature": s, "liste": r})
    except OSError: pass
    return r
def proposer(c, C=None, sauf=None):
    """Le virage où il perd le plus sur l'IA ; à défaut la plus mauvaise note ; jamais roulé ici : tour libre."""
    f = next((x for x in (C or liste()["circuits"]) if x["id"] == c), None); L = [v for v in (f or {}).get("virages", []) if v["note"] is not None and v["nom"] != sauf]
    if not L: return {"circuit": c, "genre": "decouverte", "virage": None, "sujet": None, "raison": "On apprend le circuit : je t'annonce chaque virage."}
    v = max(L, key=lambda v: (v["ecart_s"] or 0, -v["note"])); return {"circuit": c, "genre": "virage", "virage": v["nom"], "sujet": None, "raison": ("Tu y laisses %s seconde%s sur l'IA." % (("%.1f" % v["ecart_s"]).replace(".", ","), "s" if v["ecart_s"] >= 1.95 else "")) if v["ecart_s"] and v["ecart_s"] >= .1 else "C'est ta note la plus basse ici : %d." % v["note"]}
def meilleur(q, V=None, T=None):
    """Sa meilleure note connue pour cet exercice."""
    V = V if V is not None else [dict(v, circuit=id_circuit(v["circuit"])) for v in lignes("VIRAGES.jsonl")]; T = T if T is not None else [dict(t, circuit=id_circuit(t["circuit"])) for t in lignes("TOURS.jsonl")]
    l = [x for x in valeurs(q, V, T)]; return max(l) if l else None
def valeurs(q, V, T):
    """Les valeurs mesurées, dans l'ordre : note du virage à chaque passage ; note du sujet par tour (moyenne des virages) ; note du tour."""
    c = q["circuit"]
    if q["genre"] == "lignes":
        g = {}
        for x in (q["_lignes"] if "_lignes" in q else [dict(x, circuit=id_circuit(x["circuit"])) for x in lignes("LIGNES.jsonl")]):
            if x["circuit"] == c: g.setdefault((x["seance"], x["tour"]), []).append(x["note"])
        return [round(sum(l) / len(l)) for l in g.values() if len(l) >= 2]
    if q["genre"] == "troncon":
        t = troncon(q); g = {}
        for v in V:
            if t and v["circuit"] == c and v.get("note") is not None and v["virage"] in t["virages"]: g.setdefault((v["seance"], v["tour"]), {})[v["virage"]] = v["note"]
        import troncons; return [n for n in (troncons.note(l, t) for l in g.values()) if n is not None] if t else []
    if q["genre"] == "virage": return [v["note"] for v in V if v["circuit"] == c and v["virage"] == q["virage"] and v.get("note") is not None]
    if q["genre"] == "sujet":
        K = [SUJETS[x][0] for x in sujets(q["sujet"])]; g = {}
        for v in V:
            if v["circuit"] == c and all((v.get("sujets") or {}).get(k) is not None for k in K): g.setdefault((v["seance"], v["tour"]), []).append([v["sujets"][k] for k in K])
        n = len((lire(os.path.join(CI, c, "IDEAL_VIRAGES.json"), {}) or {}).get("virages", [])) or 1; return [min(round(sum(x) / len(x)) for x in zip(*l)) for l in g.values() if len(l) >= .7 * n]
    return [t["note"] for t in T if t["circuit"] == c and t.get("note") is not None and t.get("valide")]
def dit(q):
    if q["genre"] == "virage": return "%s à %%d ou plus" % q["virage"]
    if q["genre"] == "lignes": return "Les lignes droites à %d ou plus sur un tour"
    if q["genre"] == "troncon": return "%s à %%d ou plus de moyenne" % troncon(q)["nom"]
    if q["genre"] == "sujet": S = sujets(q["sujet"]); t = ensemble([SUJETS[x][1] for x in S]); return "%s à %%d ou plus%s sur un tour" % (t[0].upper() + t[1:], " chacun" if len(S) > 1 else "")
    return "Un tour valide noté %d ou plus"
def objectif(q, V=None, T=None):
    if q["genre"] == "lecon": return ecole().objectif(q)
    if q["genre"] == "decouverte":
        N = noms_virages(q["circuit"]); k = len(modes().sus(q["circuit"], N)); return {"objectif": "Connaître les %d virages" % len(N), "palier": "or", "vise": len(N), "mieux_avant": k or None}
    if q["genre"] == "qualif":
        L = temps_valides(q["circuit"], T if T is not None else [dict(t, circuit=id_circuit(t["circuit"])) for t in lignes("TOURS.jsonl")]); m = min(L) if L else None; return {"objectif": "Un tour sous %s" % chrono(m).replace(".", ",") if m else "Un premier tour valide", "palier": "or", "vise": m, "mieux_avant": m}
    m = meilleur(q, V, T); pa = next((p for p in PALIERS if m is None or m < p[1]), PALIERS[-1]); d = dit(q)
    return {"objectif": d % pa[1], "palier": pa[0], "vise": pa[1], "mieux_avant": m, **{n: d % x for n, x in PALIERS}}
def titre(q): return ecole().titre(q) if q["genre"] == "lecon" else "Lignes droites" if q["genre"] == "lignes" else troncon(q)["nom"] if q["genre"] == "troncon" else q["virage"] if q["genre"] == "virage" else "Tour libre" if q["genre"] == "libre" else "Découverte" if q["genre"] == "decouverte" else "Qualif" if q["genre"] == "qualif" else ensemble(sujets(q["sujet"])).capitalize() if "+" in q["sujet"] else SUJETS[q["sujet"]][1][3 if SUJETS[q["sujet"]][1].startswith(("le ", "la ")) else 4:].capitalize()
def verifier(q):
    if q.get("genre") == "lecon": return ecole().verifier(q)
    tr_ = q.get("troncon")
    q = {"circuit": q.get("circuit"), "genre": q.get("genre") or "libre", "virage": q.get("virage"), "sujet": q.get("sujet"), "setup": q.get("setup"), "ciel": q.get("ciel") if q.get("ciel") in CIEL else "clair", "minutes": max(5, min(60, int(q.get("minutes") or 20)))}
    if q["circuit"] in ("nurburgring_24h", "nordschleife"): q["minutes"] = max(30, q["minutes"])
    I = lire(os.path.join(CI, str(q["circuit"]), "IDEAL_VIRAGES.json")) if q["circuit"] in NOMS else None
    if I and q["genre"] == "troncon":
        q["troncon"] = tr_
        if not troncon(q): raise ValueError("Je ne connais pas ce tronçon.")
    if not I: raise ValueError("Ce circuit n'est pas prêt.")
    if q["genre"] == "virage" and q["virage"] not in [f["nom"].replace(" [C]", "") for f in I["virages"]]: raise ValueError("Je ne connais pas ce virage.")
    if q["genre"] == "sujet":
        q["sujet"] = "+".join(sujets(q["sujet"]))
        if not q["sujet"]: raise ValueError("Je ne connais pas ce sujet.")
    return q
def accroche(q, o):
    if q["genre"] == "lecon": return "%s. %s" % (NOMS[q["circuit"]], ecole().accroche(q["lecon"]))
    if q["genre"] == "decouverte": return "%s. On apprend le circuit. Je t'annonce chaque virage, et je ne note rien." % NOMS[q["circuit"]]
    if q["genre"] == "qualif": return "%s, tour rapide. Je me tais jusqu'à la ligne." % NOMS[q["circuit"]]
    K = (lire(os.path.join(CI, q["circuit"], "CONSEILS_VIRAGES.json"), {}) or {}).get("virages", {});
    if q["genre"] == "virage": c = (K.get(q["virage"]) or {}).get("conseils") or [""]; return " ".join(("%s. On travaille %s. %s Je veux %d." % (NOMS[q["circuit"]], q["virage"], c[0], o["vise"])).split())
    if q["genre"] == "troncon": import troncons; t = troncon(q); return "%s. On travaille %s. %s Ailleurs, je me tais. Je veux %d." % (NOMS[q["circuit"]], troncons.bas(t["nom"]), t["conseil"], o["vise"])
    if q["genre"] == "lignes": return "%s. On travaille les lignes droites. Un bip : monte le rapport. Deux bips : ouvre le DRS. Je veux %d." % (NOMS[q["circuit"]], o["vise"])
    if q["genre"] == "sujet": return "%s. Aujourd'hui, %s, sur tout le tour. Je veux %d %s." % (NOMS[q["circuit"]], ensemble([SUJETS[x][1] for x in sujets(q["sujet"])]), o["vise"], "partout" if "+" in q["sujet"] else "de moyenne")
    return "%s, tour libre. Roule à ton rythme, je commente chaque virage." % NOMS[q["circuit"]]
def reglage(q, nom_jeu):
    """Le réglage choisi : fichier ACE_CHOISI posé là où le jeu range les siens, et l'ordre que lit notre onglet pour le charger au garage. Rend le nom, ou None."""
    try:
        sys.path.insert(0, os.path.join(A, "analyseur")); import conseiller; essai = conseiller.reglage_de_la_phase(q["circuit"]); garde = conseiller.reglage_garde(q["circuit"])
    except Exception: essai = garde = None
    try:
        r = subprocess.run([sys.executable, "-B", os.path.join(ICI, "setups.py"), "choisir", q["circuit"], essai or q["setup"] or garde or "conseille"], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=0x08000000); x = json.loads(r.stdout.strip().splitlines()[-1])
        if not x.get("ok"): return None
        r = subprocess.run([sys.executable, "-B", os.path.join(ICI, "setups.py"), "poser", q["circuit"], "--creer"], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=0x08000000); y = json.loads(r.stdout.strip().splitlines()[-1])
        if not y.get("ok"): return None
        ecrire(os.path.join(os.environ["USERPROFILE"], "Saved Games", "ACE", "mods", "uiresources", "apps", "paddock", "ordre_setup.json"), {"emis": int(time.time() * 1000), "duree_ms": 900000, "mode": "charger", "nom": "ACE_CHOISI", "voiture": "Ferrari SF25", "circuit": nom_jeu})
        return next((s["nom"] for s in x["setups"] if s["id"] == x["choisi"]), None)
    except Exception: return None
def preparer(q):
    pr = q.get("programme"); q = verifier(q); q, o = programme().marquer(q, objectif(q), pr) if pr else (q, objectif(q)); nom = "ENTR_" + q["circuit"]; sys.path[:0] = [os.path.join(A, "histoire"), ICI]; import fabrique_course as F
    s = F.PC.ses(F.lire(modele(q["circuit"])))["scene"]; f = {"seance": nom, "genre_seance": "essais", "circuit": q["circuit"], "modele": modele(q["circuit"]), "nom_circuit": s["track_content_data"]["name"], "trace": s["track_layout_name"], "minutes": float(q["minutes"]), "heure": 14, "ciel": CIEL[q["ciel"]], "grille": [], "place": None}
    r = F.ecrire(f, ICI)
    if not r["pret"]: return {"ok": False, "texte": "La séance n'est pas conforme, je ne la lance pas.", "ecarts": r["ecarts"]}
    e = {"exercice": True, "numero": 0, "demande": q, "seance": nom, "titre": titre(q), "circuit": NOMS[q["circuit"]], "objectif": o["objectif"], "vise": o["vise"], "palier": o["palier"], "accroche": programme().accroche(q, accroche(q, o)) if q.get("programme") else accroche(q, o), "prepare": time.time()}
    if q["genre"] == "decouverte" and o["mieux_avant"] == o["vise"]: modes().ecrire_su(q["circuit"], {})
    e["reglage"] = reglage(q, f["nom_circuit"])
    ecrire(os.path.join(ICI, "entrainement_en_cours.json"), e); ecrire(os.path.join(ICI, "entrainement_choisi.json"), e); return {"ok": True, "texte": "%s : %s" % (e["circuit"], e["titre"]), "seance": nom, "objectif": e["objectif"], "accroche": e["accroche"]}
def bilan_mode(e, T):
    'Voir CLAUDE.md.'
    q = e["demande"]; n = len([t for t in T if t["circuit"] == q["circuit"]])
    if q["genre"] == "decouverte":
        N = noms_virages(q["circuit"]); k = len(modes().sus(q["circuit"], N)); m = k; ok = bool(N) and k == len(N); md = "or" if ok else "argent" if N and k >= 2 * len(N) / 3 else "bronze" if N and k >= len(N) / 3 else "aucune"
        de = "Tu connais tout le circuit. On passe au travail." if ok else "Aucun virage su pour l'instant. Un virage est su après deux bons passages." if not k else "Tu connais %d virage%s sur %d." % (k, "s" if k > 1 else "", len(N))
    else:
        L = temps_valides(q["circuit"], T); m = min(L) if L else None; v = e["vise"]; ok = m is not None and (v is None or m < v); md = "or" if ok else "aucune" if m is None else "argent" if m <= 1.01 * v else "bronze"; f = lambda x: chrono(x).replace(".", ",")
        de = "Aucun tour valide." if m is None else "Ton premier temps ici : %s." % f(m) if v is None else "Record battu : %s, avant : %s." % (f(m), f(v)) if ok else "Ton meilleur : %s. Ton record : %s." % (f(m), f(v))
    return {"chapitre": 0, "exercice": True, "titre": e["titre"], "objectif": e["objectif"], "vise": e["vise"], "mieux": m, "tours": n, "medaille": md, "atteint": ok, "detail": de, "epoch": round(time.time(), 1)}
def bilan(e, V, T):
    """Ce que le bandeau et la fenêtre affichent. V et T : les lignes gardées depuis le début de cette partie."""
    if e["demande"]["genre"] == "lecon": return ecole().bilan(e, e["demande"].get("_ecole") or [])
    if e["demande"]["genre"] in ("decouverte", "qualif"): return bilan_mode(e, T)
    q = e["demande"]; l = valeurs(q, V, T); m = max(l) if l else None; ok = m is not None and m >= e["vise"]; md = next((n for n, x in reversed(PALIERS) if m is not None and m >= x), "aucune")
    un = {"troncon": "passage", "lignes": "tour", "virage": "passage", "sujet": "tour", "libre": "tour valide"}[q["genre"]]; pl = {"troncon": "passages", "lignes": "tours", "virage": "passages", "sujet": "tours", "libre": "tours valides"}[q["genre"]]
    de = ("Aucun %s noté." % un) if m is None else "Ta meilleure note : %d, visé : %d. %d %s." % (m, e["vise"], len(l), un if len(l) == 1 else pl)
    if len(l) >= 4: a, b = sum(l[:2]) / 2, sum(l[-2:]) / 2; de += " Tu as gagné %d points en route." % round(b - a) if b - a >= 3 else ""
    return {"chapitre": 0, "exercice": True, "titre": e["titre"], "objectif": e["objectif"], "vise": e["vise"], "mieux": m, "tours": len(l), "medaille": md, "atteint": ok, "detail": de, "epoch": round(time.time(), 1)}
def guetter():
    sys.path.insert(0, ICI); from lancer_chapitre import jeu_ouvert
    e = lire(os.path.join(ICI, "entrainement_en_cours.json")); pos = {n: os.path.getsize(os.path.join(SV, n)) if os.path.exists(os.path.join(SV, n)) else 0 for n in ("VIRAGES.jsonl", "TOURS.jsonl", "LIGNES.jsonl", "ECOLE.jsonl")}; L = {n: [] for n in pos}; e["demande"]["_lignes"] = L["LIGNES.jsonl"]; e["demande"]["_ecole"] = L["ECOLE.jsonl"]; t0 = vu = time.time(); av = None; p = os.path.join(ICI, "resultat_seance.json"); ecrire(p, bilan(e, [], []))
    while True:
        for n in pos:
            try:
                with open(os.path.join(SV, n), encoding="utf-8") as f:
                    f.seek(pos[n]); b = f.read()
                    if b.endswith("\n"):
                        pos[n] = f.tell()
                        for x in b.splitlines(): x = json.loads(x); x["circuit"] = id_circuit(x["circuit"]); L[n].append(x)
            except (OSError, ValueError): pass
        k = tuple(len(x) for x in L.values())
        if k != av:
            av = k; b_ = bilan(e, L["VIRAGES.jsonl"], L["TOURS.jsonl"]); ecrire(p, b_)
            if e["demande"].get("programme"):
                try: programme().noter(e, b_)
                except Exception as x: print("programme :", repr(x), flush=True)
        if jeu_ouvert(): vu = time.time()
        elif time.time() - vu > 20 and time.time() - t0 > 300: break
        time.sleep(1.5)
def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    a = sys.argv[1:] or ["liste"]
    try:
        if a[0] == "guetter": return guetter()
        r = liste_gardee() if a[0] == "liste" else ecole().etat() if a[0] == "ecole" else {"ok": True, **objectif(verifier(json.loads(a[1])))} if a[0] == "objectif" else preparer(json.loads(a[1])) if a[0] == "preparer" else proposer(a[1])
    except ValueError as x: r = {"ok": False, "texte": str(x)}
    except Exception as x: r = {"ok": False, "texte": "Je n'ai pas réussi à préparer l'entraînement.", "erreur": repr(x)}
    print(json.dumps(r, ensure_ascii=False)); return 0 if r.get("ok", True) else 2
if __name__ == "__main__": sys.exit(main())
