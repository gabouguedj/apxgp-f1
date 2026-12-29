# -*- coding: utf-8 -*-
"ÉCRIT LA SÉANCE D'UNE FICHE DU MOTEUR , dans la forme du jeu, avec les outils de lanceur\\programmer_course.py (rien n'y est modifié) :"
import contextlib, copy, glob, hashlib, io, json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.environ.get("ATELIER_ESSAI") or os.path.dirname(ICI); sys.path[:0] = [ICI, os.path.join(A, "lanceur")]
import programmer_course as PC
MODELES = os.path.join(A, "lanceur", "modeles"); lire = PC.lire; _lire = PC.lire; _pl = PC.PILOTES
def epreuve(nom, trace): return next(c["epreuve"] for c in json.load(open(os.path.join(A, "circuits", "LISTE_OFFICIELLE.json"), encoding="utf-8")) if (c["nom"], c["trace"]) == (nom, trace))
def ciel_du_jeu(type_ciel):
    "Le ciel tel que le menu du jeu l'a donné ;"
    for f in glob.glob(os.path.join(A, "lanceur", "fiches_course", "*_menu.json")):
        try: M = json.load(open(f, encoding="utf-8")).get("messages", [])
        except Exception: continue
        for m in M:
            if "CIEL {" in m and '"GameModeSelectionWeatherType_%s"' % type_ciel in m: return json.loads(m.split("CIEL ", 1)[1])["weather_data"]
    return None
def prolongation(f):
    """Le temps laissé après la fin du chrono pour finir le tour : la règle du jeu lui-même, longueur du circuit à 20 m/s (Monza 289 s, Imola 245 s : relevé dans ses 19 courses écrites)."""
    return int(next(c["longueur_m"] for c in json.load(open(os.path.join(A, "circuits", "LISTE_OFFICIELLE.json"), encoding="utf-8")) if (c["nom"], c["trace"]) == (f["nom_circuit"], f["trace"])) / 20) * 1000
def scene(f):
    'La scène du circuit :'
    return copy.deepcopy(PC.ses(lire(f["modele"]))["scene"])
def brancher(f):
    """Ajoute le circuit de la fiche à programmer_course, en mémoire seulement."""
    joueur = lire("ESSAIS_imola_GP.json"); faux = copy.deepcopy(joueur); s = PC.ses(faux); s["scene"] = scene(f); cle = "@" + f["circuit"]
    PC.lire = lambda n: copy.deepcopy(faux) if n == cle else _lire_modele(n)
    el = PC.CIRCUITS["imola_GP"]["elements_course"] if f["circuit"] == "imola" else []; PC.CIRCUITS[f["circuit"]] = {"modele": cle, "evenement": epreuve(f["nom_circuit"], f["trace"]), "nom": f["nom_circuit"], "trace": f["trace"], "elements_course": el}
def _lire_modele(n): return lire(n)
def decoder():
    import importlib; d = os.getcwd(); os.chdir(os.path.join(A, "outils")); sys.path.insert(0, os.getcwd())
    try: return importlib.import_module("decoder")
    finally: os.chdir(d)
def composer(f):
    nb = len(f["grille"]); brancher(f)
    if f["genre_seance"] == "essais":
        j = lire("ESSAIS_imola_GP.json"); s = PC.ses(j); ev = s["scene"]["event_name"]; s["scene"] = scene(f); s["scene"]["event_name"] = "%s Time Attack" % f["trace"] if ev.endswith(" Time Attack") else ev; s["weather"]["initial_date_time"].update(hour=f["heure"], minute=0, second=0); b = s["specialization"]["base"]; b["session_duration_ms"] = int(f["minutes"] * 60000)
    else:
        PC.PILOTES = [(g["prenom"], g["nom"], g["court"]) for g in f["grille"]]; j = PC.programmer(f["seance"], f["circuit"], nb, 1.0, f["minutes"], f["heure"], f["place"]); s = PC.ses(j)
        s["specialization"]["base"]["maximum_session_overtime_duration_ms"] = prolongation(f)
        for d, g in zip([d for d in j["entrylist"]["drivers"] if d.get("ai")], f["grille"]): d["ai"] = dict(g["ai"]); d["overall_strength"] = g["ai"]["strength"]; d["nation"] = g["nation"]; g["_cle_jeu"] = d["driver_key"]
        LE = {g["_cle_jeu"]: int(g.get("lest") or 0) for g in f["grille"]}
        for v in j["entrylist"]["cars"]:
            if v["competitor_key"] in LE:
                for x in v["car_final_states"]: x["ballast"] = LE[v["competitor_key"]]
    if f["ciel"] != "CLEAR":
        w = ciel_du_jeu(f["ciel"])
        if w: st = s["weather"]["static_data"]["static_weather"]; st.update({k: v for k, v in w.items() if k in st and k not in ("now", "sun_position", "moon_position", "wind_direction")}); s["weather_type"] = "GameModeSelectionWeatherType_" + f["ciel"]
    return j
def ecrire(f, dossier=None):
    """Écrit seances\\<nom>.seasondefinition(.json) et fiches_course\\<nom>.json, même forme que programmer_course.py. Rend la fiche."""
    dossier = dossier or os.path.join(ICI, "sortie"); [os.makedirs(os.path.join(dossier, d), exist_ok=True) for d in ("seances", "fiches_course")]; j = composer(f); nb = len(f["grille"]); essais = f["genre_seance"] == "essais"
    D = decoder(); from google.protobuf import json_format, message_factory
    cls = message_factory.GetMessageClass(D.pool.FindMessageTypeByName("SeasonDefinition")); dst = os.path.join(dossier, "seances", f["seance"] + ".seasondefinition"); m = json_format.ParseDict(j, cls(), descriptor_pool=D.pool)
    with open(dst, "wb") as o: o.write(m.SerializeToString())
    with open(dst + ".json", "w", encoding="utf-8") as o: json.dump(j, o, indent=1, ensure_ascii=False)
    r = json_format.MessageToDict(D.decode(dst, "SeasonDefinition"), preserving_proto_field_name=True, always_print_fields_with_no_presence=True, descriptor_pool=D.pool); vu = PC.relire(r); vj = PC.relire(json.load(open(dst + ".json", encoding="utf-8")))
    ciel = f["ciel"] if f["ciel"] == "CLEAR" or ciel_du_jeu(f["ciel"]) else "CLEAR"
    voulu = {"circuit": f["nom_circuit"], "trace": f["trace"], "voitures": [PC.VOITURE], "voiture_du_menu": PC.VOITURE, "heure": "%02d:00" % f["heure"], "meteo": ciel, "type": "GameModeType_PRACTICE" if essais else "GameModeType_INSTANT_RACE", "reglage": "type.googleapis.com/" + ("TimeAttack" if essais else "InstantRace") + ".Specialization",
             "pilotes": nb + 1, "voitures_nb": nb + 1, "numeros_distincts": nb + 1, "place_joueur": None if essais else f["place"], "forces_ia": [round(g["ai"]["strength"], 3) for g in f["grille"]], "minutes": f["minutes"]}
    ec = {k: [v, vj.get(k)] for k, v in voulu.items() if vj.get(k) != v}; ec.update({"binaire_" + k: [v, vu.get(k)] for k, v in voulu.items() if vu.get(k) != v})
    ai = [d["ai"] for d in json.load(open(dst + ".json", encoding="utf-8"))["entrylist"]["drivers"] if d.get("ai")]; bi = [d["ai"] for d in r["entrylist"]["drivers"] if d.get("ai")]
    for g, x, y in zip(f["grille"], ai, bi):
        if set(x) != set(g["ai"]) or len(x) != 14 or any(x[k] != g["ai"][k] or (abs(y[k] - g["ai"][k]) > 1e-5 if isinstance(g["ai"][k], (int, float)) else y[k] != g["ai"][k]) for k in g["ai"]): ec["reglages_" + g["cle"]] = [g["ai"], x]
    lu = {v["competitor_key"]: [x.get("ballast", 0) for x in v["car_final_states"]] for v in r["entrylist"]["cars"]}; LE = {g.pop("_cle_jeu"): int(g.get("lest") or 0) for g in f["grille"] if "_cle_jeu" in g}
    for k, L in lu.items():
        if any(x != LE.get(k, 0) for x in L): ec["lest_" + k[:8]] = [LE.get(k, 0), L]
    fi = {"seance": f["seance"], "pret": not ec, "ecrite_le": time.strftime("%Y-%m-%d %H:%M:%S"), "md5": hashlib.md5(open(dst + ".json", "rb").read()).hexdigest(), "demande": voulu, "relu": vj, "ecarts": ec}
    with open(os.path.join(dossier, "fiches_course", f["seance"] + ".json"), "w", encoding="utf-8") as o: json.dump(fi, o, indent=1, ensure_ascii=False)
    return fi
def passer_par_le_vrai_programme(dossier):
    """Le main() de programmer_course.py, sans une ligne changée, sur nos circuits (force unique, comme il sait le faire) : il doit rendre « prêt »."""
    import moteur_histoire as M; R = {}; ici, argv = PC.ICI, sys.argv; d0 = os.getcwd(); [os.makedirs(os.path.join(dossier, d), exist_ok=True) for d in ("seances", "fiches_course")]
    for cle in [c for c in M.ORDRE] + list(M.E["duels"]):
        h = M.Histoire(dossier=dossier, notes=M.NOTES_VIDES); h.aller(cle, "course"); f = h.fiche()
        if f["genre_seance"] != "course": continue
        brancher(f); PC.PILOTES = [(g["prenom"], g["nom"], g["court"]) for g in f["grille"]]; PC.ICI = dossier; sys.argv = ["programmer_course.py"] + f["arguments"]
        try:
            with contextlib.redirect_stdout(io.StringIO()): R[cle] = PC.main() == 0
        finally: PC.ICI, sys.argv = ici, argv; os.chdir(d0)
    return R
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    import moteur_histoire as M
    h = M.Histoire(); f = h.fiche(); r = ecrire(f) if f.get("ok") else f
    if f.get("ok"):
        for n, x in (("chapitre.json", f["chapitre"]), ("etape.json", h.etape()), ("fiche.json", f)):
            p = os.path.join(ICI, "sortie", n)
            with open(p + ".part", "w", encoding="utf-8") as o: json.dump(x, o, ensure_ascii=False, indent=1)
            os.replace(p + ".part", p)
    print(json.dumps({k: r.get(k) for k in ("seance", "pret", "demande", "ecarts", "raison")}, ensure_ascii=False, indent=1)); sys.exit(0 if r.get("pret") else 2)
