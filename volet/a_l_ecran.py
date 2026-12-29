# -*- coding: utf-8 -*-
"CE QUI EST À L'ÉCRAN :"
import glob, json, os, re, sys, threading, time
FICHIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "a_l_ecran.json")
_COACH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "coach"); _v = threading.Lock(); _der = {}; _noms = []
def vrais_noms(txt):
    """À l'écran, le vrai nom du virage, pas la prononciation (« Toza » -> « Tosa », « Rivatsa deux » -> « Rivazza 2 »)."""
    if not _noms:
        d = {}
        for f in glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "circuits", "*", "IDEAL_VIRAGES.json")):
            try: d.update({v["dire"]: v["nom"] for v in json.load(open(f, encoding="utf-8"))["virages"] if v.get("dire") and v["dire"] != v["nom"]})
            except Exception: pass
        _noms.extend(sorted(d.items(), key=lambda x: -len(x[0])) or [("\0", "")])
    for a, b in _noms: txt = re.sub(r"\b%s\b" % re.escape(a), b, txt)
    return txt
def message(genre, texte="", duree_s=0.0, arbre=None, delta=None, numero=None, virage=None, note=None, couleur=None, t=None, raison=None, appel=None):
    a = arbre or {}; nom = a.get("nom"); txt = vrais_noms(texte or "")
    if note is None: note = a.get("note")
    if couleur is None and note is not None: couleur = a.get("couleur") or ("vert" if note >= 85 else "vert_pale" if note >= 70 else "orange" if note >= 50 else "rouge")
    return {"id": 0, "t": time.time() if t is None else t, "genre": genre, "numero": a.get("numero") if numero is None else numero, "numeros": a.get("numeros"), "virage": nom if virage is None else virage,
            "note": note, "couleur": couleur, "texte": txt, "duree_s": round(float(duree_s or 0), 2), "arbre": arbre, "delta": delta, "raison": raison, "appel": appel, "suite": _s["de"].get(nom if virage is None else virage)}
def publier(genre, chemin=None, **k):
    ch = chemin or FICHIER
    try:
        with _v:
            m = message(genre, **k); _s["vus"][m["virage"]] = m["t"]; L = _der.setdefault(ch, []); m["id"] = max(int(time.time() * 1000), (L[-1]["id"] + 1) if L else 0)
            L.append(m); del L[:-4]; tmp = "%s.%d.part" % (ch, os.getpid())
            with open(tmp, "w", encoding="utf-8") as f: json.dump(dict(m, suite=L), f, ensure_ascii=False)
            return m["id"] if _poser(tmp, ch) else None
    except Exception: return None
def _poser(tmp, ch):
    for _ in range(5):
        try: os.replace(tmp, ch); return True
        except PermissionError: time.sleep(0.004)
    return False

PHASES = ("entree", "corde", "sortie"); COUTE_S = 0.12
def phases_de(a):
    """{"entree" | "corde" | "sortie": {"note", "code", "texte", "perdu_s"}, "pire": la phase à faire clignoter ou None, "fautes": [phases ratées]}. Ne lève jamais d'erreur.
    Le temps d'abord (clé « temps » du coach : la cause qu'il a trouvée, celle que dit Marco ; sinon la phase qui coûte le plus) ; sans lui, le pire reproche ; sans reproche, la plus mauvaise note sous 70."""
    a = a or {}; o = {}; T = a.get("temps") or {}; P = T.get("par_phase") or {}; ca = T.get("cause") or {}; pires = {}; mots = {}
    try: sys.path.insert(0, _COACH) if _COACH not in sys.path else None; import parlotte as PA; mots = PA.RAFALE; pires = PA.Parlotte.pires(a)
    except Exception: pass
    for mo in PHASES:
        n = (a.get("phases") or {}).get(mo)
        if n is None and (a.get("arbre") or {}).get(mo):
            try: import arbre_virage as AV; n = AV.note_moment(a["arbre"], mo)
            except Exception: n = None
        c = pires[mo][1] if mo in pires else None; t = mots.get(c) if c else None; p = P.get(mo)
        if ca.get("moment") == mo and ca.get("code"):
            c = ca["code"]; x = "Arrive plus vite" if c == "arrivee" else mots.get(c) or re.sub(r"^(Entrée|Corde|Sortie), ", "", ca.get("texte") or "") or t or ""; t = x if len(x) <= 40 else (t or x)
        o[mo] = {"note": n, "code": c, "texte": (t[:1].upper() + t[1:]).rstrip(".") if t else None, "perdu_s": round(p, 2) if isinstance(p, (int, float)) else None}
    cout = {mo: o[mo]["perdu_s"] for mo in PHASES if (o[mo]["perdu_s"] or 0) >= 0.05}; notes = {mo: o[mo]["note"] for mo in PHASES if o[mo]["note"] is not None}
    pire = ca["moment"] if ca.get("moment") in PHASES else max(cout, key=cout.get) if cout else min(pires, key=lambda m: pires[m][0]) if pires else None
    if pire is None and notes and min(notes.values()) < 70: pire = min(notes, key=notes.get)
    o["pire"] = pire; o["fautes"] = [mo for mo in PHASES if mo in pires or mo == pire or (o[mo]["perdu_s"] or 0) >= max(COUTE_S, .3 * sum(cout.values()))]
    for mo in o["fautes"]: o[mo]["texte"] = o[mo]["texte"] or ("Temps perdu ici" if mo in cout else "À revoir")
    return o

PROCHAIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prochain_virage.json")
_p = {"t": 0.0, "virage": None}
def a_venir(fiches, L, npos):
    """(fiche, mètres avant son point de freinage) du virage dont la sortie est la prochaine devant la voiture ; négatif : le point est passé."""
    f = min(fiches, key=lambda f: (f["sortie"]["npos"] - npos) % 1.0 or 1.0)
    return f, ((f["entree"]["npos_freinage"] - npos + 0.5) % 1.0 - 0.5) * L
ATTEND_NOTE_S = 4.5
SUITE_S = 3.0
_s = {"de": {}, "id": None, "vus": {}, "nom": None, "f": None, "vmin": 999.0, "npos": None, "t": 0.0, "attend": None}
def suites(fiches, L, seuil=SUITE_S):
    """Les virages qui s'enchaînent, calculés depuis la fiche du circuit : {virage: [les virages de sa suite, dans l'ordre]} ; un virage seul n'y est pas."""
    n = len(fiches); temps = []
    for i, a in enumerate(fiches):
        b = fiches[(i + 1) % n]; d = (b["entree"]["npos_freinage"] - a["sortie"]["npos"]) % 1.0; d = 0.0 if d > 0.9 else d
        temps.append(d * L / max(15.0, (a["sortie"]["vitesse_kmh"] + b["entree"].get("vitesse_arrivee_kmh", a["sortie"]["vitesse_kmh"])) / 7.2))
    if n < 2 or all(t < seuil for t in temps): return {}
    out, i0 = {}, next(i for i, t in enumerate(temps) if t >= seuil) + 1; g = [fiches[i0 % n]["nom"]]
    for k in range(i0, i0 + n):
        if temps[k % n] < seuil: g.append(fiches[(k + 1) % n]["nom"]); continue
        if len(g) > 1: out.update({x: list(g) for x in g})
        g = [fiches[(k + 1) % n]["nom"]]
    return out
def reperes(f, L=None):
    """Les repères fixes d'une fiche (référence : l'IA du jeu) : mètres entre le freinage et la corde ; rapport au moment où l'on commence à tourner (« entrée »),
    à la corde, à la sortie. Corde et sortie viennent de la fiche : ce sont ceux sur lesquels le virage est noté."""
    d = {"frein_corde_m": None if not L else int(round((f["corde"]["npos"] - f["entree"]["npos_freinage"]) % 1.0 * L)), "rapport_entree": None, "rapport_corde": f.get("rapport_corde"), "rapport_sortie": f.get("rapport_sortie"), "rapport_ou": f.get("rapport_ou")}
    try:
        sys.path.insert(0, _COACH) if _COACH not in sys.path else None; import arbre_virage as AV
        d["rapport_entree"] = AV.bon_rapport(AV._ia(f, f["entree"].get("npos_braquage_dernier") or f["entree"]["npos_braquage"]) or f["entree"]["vitesse_arrivee_kmh"], 12000)
        if d["rapport_corde"] and (f.get("rapport_ou") == "entree" or d["rapport_entree"] < d["rapport_corde"]): d["rapport_entree"] = d["rapport_corde"]
    except Exception: pass
    return d
def _message(numero, virage, frein_m, rapport=None, corde_kmh=None, arbre_derniere_fois=None, vitesse_kmh=None, gros_freinage=True, frein_corde_m=None, rapport_entree=None, rapport_sortie=None, rapport_ou=None, suite=None, en_suite=False, n_suite=0):
    a = arbre_derniere_fois or None; d = (a.get("defauts") or [None])[0] if a else None
    return {"t": time.time(), "numero": numero, "virage": virage, "frein_m": None if frein_m is None else round(float(frein_m), 1), "vitesse_kmh": vitesse_kmh, "rapport": rapport, "corde_kmh": corde_kmh, "gros": bool(gros_freinage), "frein_corde_m": frein_corde_m, "rapport_entree": rapport_entree, "rapport_sortie": rapport_sortie, "rapport_ou": rapport_ou, "en_suite": bool(en_suite), "n_suite": int(n_suite or 0), "suite": suite or [],
            "derniere": None if not a else {"note": a.get("note"), "defaut": d, "fautes": phases_de(a)["fautes"]}}
def fiche_prochaine(f, frein_m, derniere, vitesse_kmh=None, L=None, **k):
    """Les champs pris dans une fiche d'IDEAL_VIRAGES.json : rapport_corde, corde.vitesse_kmh, entree.npos_freinage, entree.deceleration_max_g."""
    return dict(numeros=f.get("numeros"), **_message(f.get("numero"), f["nom"], frein_m, f.get("rapport_corde"), f["corde"]["vitesse_kmh"], derniere, vitesse_kmh, f["entree"].get("fort") or f["entree"].get("deceleration_max_g", 2) >= 1.5 or f["entree"].get("vitesse_arrivee_kmh", 0) - f["corde"]["vitesse_kmh"] >= 35, **{x: v for x, v in reperes(f, L).items() if x != "rapport_corde"}, **k), npos=places(f), L=L)
def places(f):
    'Voir CLAUDE.md.'
    e, s = f["entree"], f["sortie"]; return {"frein": e["npos_freinage"], "tourne": e.get("npos_braquage_dernier") or e.get("npos_braquage") or e["npos_freinage"], "corde": f["corde"]["npos"], "gaz": s.get("npos_gaz") or f["corde"]["npos"], "sortie": s["npos"]}
_VIT = {}
def panneau_vitesse(coach, f):
    'Voir CLAUDE.md.'
    c = (id(coach.fiches), f["nom"])
    if c not in _VIT:
        try:
            sys.path.insert(0, _COACH) if _COACH not in sys.path else None; import specialite as SP, courbes as CO, boite as BO
            d = getattr(coach, "dossier", None); q = SP.panneau_arrive(f, "vitesse", coach.L, None, CO.lire(d).get(f["nom"])); kb = BO.lire(d).get(f["nom"])
            if kb: q.update(ia=kb["v"], marques=kb["marques"])
            _VIT.clear() if len(_VIT) > 60 else None; _VIT[c] = {k: q.get(k) for k in ("cibles", "ia", "marques")}
        except Exception: _VIT[c] = None
    return _VIT[c]
def _ecrire(m, chemin=None):
    try:
        ch = chemin or PROCHAIN; tmp = "%s.%d.part" % (ch, os.getpid())
        with open(tmp, "w", encoding="utf-8") as f: json.dump(m, f, ensure_ascii=False)
        return _poser(tmp, ch)
    except Exception: return False
def _a_ecrire(virage):
    t = time.time()
    if virage == _p["virage"] and t - _p["t"] < 0.2: return False
    _p.update(t=t, virage=virage); return True
def prochain(numero, virage, frein_m, rapport=None, corde_kmh=None, arbre_derniere_fois=None, vitesse_kmh=None, gros_freinage=True, chemin=None, **reste):
    return _ecrire(_message(numero, virage, frein_m, rapport, corde_kmh, arbre_derniere_fois, vitesse_kmh, gros_freinage, **reste), chemin) if _a_ecrire(virage) else False
def rapport_ia(coach, f):
    'Voir CLAUDE.md.'
    try:
        import boite as BO; K = BO.lire(coach.dossier)[f["nom"]]; g = K["rapport"][min(len(K["rapport"]) - 1, int(K["marques"]["tourne"]))]; c = f.get("rapport_corde")
        return None if not g or g < 1 else c if c and (f.get("rapport_ou") == "entree" or g < c) else g
    except Exception: return None
def avec_suite(coach, f, frein_m, vitesse_kmh=None):
    m = _avec_suite(coach, f, frein_m, vitesse_kmh)
    for x, fi in [(m, f)] + [(z, next((y for y in coach.fiches if y["nom"] == z["virage"]), None)) for z in m["suite"]]:
        g = fi and rapport_ia(coach, fi); x.update(rapport_entree=g) if g else None
    try: m["specialite"] = coach.a_venir_sujet(f); m.update({"virage": m["specialite"]["titre_panneau"], "numero": None, "suite": [], "en_suite": False} if (m["specialite"] or {}).get("titre_panneau") else {})
    except Exception: m["specialite"] = None
    try: F = coach.fiches; m["npos_apres"] = F[(F.index(f) + 1) % len(F)]["entree"]["npos_freinage"]
    except Exception: m["npos_apres"] = None
    if not m.get("specialite"): m["vitesses"] = panneau_vitesse(coach, f)
    return m
def _avec_suite(coach, f, frein_m, vitesse_kmh=None):
    """Le virage qui arrive et, s'il ouvre ou continue une suite, ceux qui viennent juste après."""
    der = lambda n: None if getattr(coach, "sans_note", bool)() else coach.derniers.get(n) or coach.p.dernier.get(n); g = _s["de"].get(f["nom"]); par = {x["nom"]: x for x in coach.fiches}
    return fiche_prochaine(f, frein_m, der(f["nom"]), vitesse_kmh, coach.L, en_suite=bool(g), n_suite=len(g) if g else 0, suite=[fiche_prochaine(par[n], frein_m + ((par[n]["entree"]["npos_freinage"] - f["entree"]["npos_freinage"]) % 1.0) * coach.L if frein_m is not None else None, der(n), vitesse_kmh, coach.L, en_suite=True, n_suite=len(g)) for n in (g[g.index(f["nom"]) + 1:][:2] if g else [])])
def _surveiller(coach, f, npos, v, chemin):
    """Tous les virages s'affichent : celui que le coach n'a pas noté (presque arrêté, sorti, passage incomplet) a quand même sa bulle, avec la raison."""
    t = time.time(); s = _s
    if s["id"] != id(coach.fiches): s.update(id=id(coach.fiches), de=suites(coach.fiches, coach.L), nom=None, attend=None)
    saut = s["npos"] is None or t - s["t"] > 2.0 or abs((npos - s["npos"] + 0.5) % 1.0 - 0.5) > (0.02 if coach.L < 10000 else 100 / coach.L); s["npos"], s["t"] = npos, t
    if saut: s.update(nom=f["nom"], f=f, vmin=999.0, attend=None, entier=False)
    elif f["nom"] != s["nom"]:
        s["attend"] = (s["f"], t, s["vmin"], s.get("entier")); s.update(nom=f["nom"], f=f, vmin=999.0, entier=True)
    z0, z1 = f["zone"]
    if z0 <= npos <= z1: s["vmin"] = min(s["vmin"], v)
    if s["attend"] and t - s["attend"][1] > ATTEND_NOTE_S:
        g, t0, vm, entier = s["attend"]; s["attend"] = None
        if t0 - 3.0 > s["vus"].get(g["nom"], 0) and v is not None and not (hasattr(coach, "muet") and coach.muet(g["nom"])): publier("apres", chemin=chemin, numero=g.get("numero"), virage=g["nom"], raison="TROP LENT, %d KM/H" % vm if vm < 40 else "PASSAGE INCOMPLET")
def suivre(coach, npos, vitesse_kmh, chemin=None, chemin_notes=None):
    """À appeler à chaque mesure en piste. La dernière fois = la note de cette séance, sinon celle gardée en mémoire. Ne lève jamais d'erreur."""
    try:
        f, m = a_venir(coach.fiches, coach.L, npos); _surveiller(coach, f, npos, vitesse_kmh, chemin_notes)
        return _ecrire(avec_suite(coach, f, m, vitesse_kmh), chemin) if _a_ecrire(f["nom"]) else False
    except Exception: return False
