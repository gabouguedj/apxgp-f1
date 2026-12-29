# -*- coding: utf-8 -*-
"L'ETAPE SUIVANTE ."
import ctypes, json, os, subprocess, sys, time
A = os.environ.get("ATELIER_ESSAI", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); L = os.path.join(A, "lanceur"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PYW = os.path.join(A, ".venv", "Scripts", "pythonw.exe"); PY = os.path.join(A, ".venv", "Scripts", "python.exe"); MODE = os.path.join(A, "MODE_ACTIF")
RANG = ["aucune", "bronze", "argent", "or", "marco"]
def charger(nom, defaut):
    try: return json.load(open(os.path.join(L, nom), encoding="utf-8"))
    except Exception: return defaut
def ecrire(nom, x):
    p = os.path.join(L, nom)
    with open(p + ".part", "w", encoding="utf-8") as f: json.dump(x, f, ensure_ascii=False, indent=1)
    os.replace(p + ".part", p)
def note(m):
    try: open(os.path.join(L, "journal.txt"), "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + "étape : " + m + "\n")
    except Exception: pass
def chapitres(): return charger("chapitres.json", {"chapitres": []})["chapitres"]
def le(n): return next((c for c in chapitres() if c["numero"] == n), None)
def court(genre, n):
    c = le(n); return {"genre": genre, "numero": n, "titre": c["titre"] if c else "Tour libre", "objectif": c["objectif"] if c else ""}

def seance_jouee():
    """(genre, numero) de la seance de maintenant ; sans mode Marco, la derniere connue."""
    en = charger("chapitre_en_cours.json", {}).get("numero", 1); s = charger("seance_en_cours.json", {})
    try: d = time.mktime(time.strptime(json.load(open(MODE, encoding="utf-8"))["depuis"], "%Y-%m-%d %H:%M:%S"))
    except Exception: d = None
    p = os.path.join(L, "entrainement_choisi.json"); me = os.path.getmtime(p) if os.path.exists(p) else 0
    if d is None:
        j = charger("etat_etape.json", {}).get("joue"); return (j["genre"], j["numero"]) if j else ("carriere", en)
    if s.get("epoch", 0) >= max(d - 5, me - 2): return s["genre"], s["numero"]
    if me >= d - 90: return "entrainement", charger("entrainement_choisi.json", {}).get("numero") or 0
    v = charger("etat_etape.json", {}); j = v.get("joue") or {}
    if j.get("genre") == "carriere" and v.get("mode_depuis") == d: return "carriere", j["numero"]
    return "carriere", en
def exercice():
    'Voir CLAUDE.md.'
    x = charger("entrainement_en_cours.json", None); c = charger("entrainement_choisi.json", {})
    if not x or not c.get("exercice"): return None
    try: return x if str(json.load(open(MODE, encoding="utf-8")).get("seance", "")) == x["seance"] else None
    except Exception: return x if (charger("etat_etape.json", {}).get("joue") or {}).get("genre") == "exercice" else None
def duel_joue():
    'Voir CLAUDE.md.'
    x = charger("duel_en_cours.json", None)
    try: m = json.load(open(MODE, encoding="utf-8")); return dict(x, depuis=m["depuis"]) if x and m.get("seance") == x["seance"] else None
    except Exception: return None
def etat():
    du = duel_joue()
    if du: return {"joue": {"genre": "duel", "numero": 0, "titre": du["titre"], "objectif": du["objectif"]}, "medaille": "aucune", "atteint": False, "suivant": None, "en_cours": court("carriere", charger("chapitre_en_cours.json", {}).get("numero", 1)), "mode_depuis": time.mktime(time.strptime(du["depuis"], "%Y-%m-%d %H:%M:%S")), "ecrit": round(time.time())}
    import mission as MI
    if MI.en_cours(): return {"joue": {"genre": "histoire", "numero": 0, "titre": "Mission", "objectif": ""}, "medaille": "aucune", "atteint": False, "suivant": None, "en_cours": court("carriere", charger("chapitre_en_cours.json", {}).get("numero", 1)), "mode_depuis": time.mktime(time.strptime(MI.en_cours()["depuis"], "%Y-%m-%d %H:%M:%S")), "ecrit": round(time.time())}
    x = exercice()
    if x:
        import entrainement as EN
        r = charger("resultat_seance.json", {}); q = x["demande"]; p = EN.ecole().proposer(q, bool(r.get("atteint"))) if q["genre"] == "lecon" else EN.proposer(q["circuit"], sauf=q.get("virage"))
        if p and p["genre"] in ("libre", "decouverte") and q["genre"] == p["genre"]: p = None
        try: sp = EN.programme().suivante(q, r) if q.get("programme") else None
        except Exception: sp = None
        if sp is not None: return {"joue": {"genre": "exercice", "numero": 0, "titre": x["titre"], "objectif": x["objectif"], "circuit": x["circuit"]}, "medaille": r.get("medaille", "aucune"), "atteint": bool(r.get("atteint")), "suivant": {"genre": "exercice", "numero": 0, "titre": sp["titre"], "objectif": sp["raison"], "etape": sp["n"], "vrai": sp["genre"]} if sp else None, "en_cours": court("carriere", charger("chapitre_en_cours.json", {}).get("numero", 1)), "mode_depuis": x["prepare"], "ecrit": round(time.time())}
        return {"joue": {"genre": "exercice", "numero": 0, "titre": x["titre"], "objectif": x["objectif"], "circuit": x["circuit"]}, "medaille": r.get("medaille", "aucune"), "atteint": bool(r.get("atteint")), "suivant": {"genre": "exercice", "numero": 0, "titre": EN.titre(p), "objectif": p["raison"], "demande": {**q, **{k: p[k] for k in ("genre", "virage", "sujet", "lecon") if k in p}}} if p else None, "en_cours": court("carriere", charger("chapitre_en_cours.json", {}).get("numero", 1)), "mode_depuis": x["prepare"], "ecrit": round(time.time())}
    genre, n = seance_jouee(); pr = charger("progression.json", {"chapitres": {}})["chapitres"]; med = pr.get(str(n), {}).get("medaille", "aucune")
    en = charger("chapitre_en_cours.json", {}).get("numero", 1); atteint = RANG.index(med) >= 2 if med in RANG else False; nums = [c["numero"] for c in chapitres()]
    ap = [x for x in nums if x > n] if n else []
    suivant = court(genre, max(ap[0], en) if genre == "carriere" and atteint and en in nums else ap[0]) if ap else (court("entrainement", 0) if genre == "entrainement" and n else None)
    try: d = time.mktime(time.strptime(json.load(open(MODE, encoding="utf-8"))["depuis"], "%Y-%m-%d %H:%M:%S"))
    except Exception: d = charger("etat_etape.json", {}).get("mode_depuis")
    return {"joue": court(genre, n), "medaille": med, "atteint": atteint or n == 0, "suivant": suivant, "en_cours": court("carriere", en), "mode_depuis": d, "ecrit": round(time.time())}
def ecrire_etat(): e = etat(); ecrire("etat_etape.json", e); return e

def resultat(e):
    """Le bilan de la seance qui vient de finir, ecrit par medailles.py ; None s'il n'est pas de cette seance."""
    r = charger("resultat_seance.json", None)
    return r if r and r["chapitre"] == e["joue"]["numero"] and r["epoch"] >= (e.get("mode_depuis") or 0) - 5 else None
def lignes_resultat(e):
    """(atteint ou None, titre, detail) : ce que disent le bandeau et la fenetre de fin de course."""
    j, r = e["joue"], resultat(e)
    if j["genre"] == "exercice" and r: return r["atteint"], "OBJECTIF REMPLI" if r["atteint"] else "OBJECTIF PAS ENCORE REMPLI", r["detail"]
    if not j["numero"]: return None, "SÉANCE TERMINÉE", ""
    if e.get("place"): pl = "%s sur %d" % ("1er" if e["place"][0] == 1 else "%de" % e["place"][0], e["place"][1])
    else: pl = ""
    if not r or not r["tours"]: d = "Aucun tour complet mesuré."
    else: d = ("Ton mieux : %s, visé : %s. " % (r["mieux"], r["vise"]) if r["mieux"] else "Aucun tour valide. ") + ("%d tours réussis de suite sur 3." % min(3, r["suite"]) if r["suite"] != 1 else "1 tour réussi de suite sur 3.")
    ok = r["atteint"] if r else False
    if not ok and e["atteint"]: return True, "OBJECTIF DÉJÀ REMPLI", ((pl + ". ") if pl else "") + d
    return ok, "OBJECTIF REMPLI" if ok else "OBJECTIF PAS ENCORE REMPLI", ((pl + ". ") if pl else "") + d
def question_fin(e=None):
    """La question de fin de seance, pour bulle_choix.py."""
    e = e or etat()
    if e["joue"]["genre"] == "histoire": import mission; return mission.question(e.get("place"), e.get("fin_le"), e.get("abandon"))
    if e["joue"]["genre"] == "duel":
        sys.path.insert(0, os.path.join(A, "coach")); import duels; du = duel_joue(); return duels.question(e.get("place"), du["depuis"]) if du else None
    j, s = e["joue"], e["suivant"]; ch = []; ok, ti, de = lignes_resultat(e)
    if j["genre"] == "exercice":
        ch = [{"cle": "rejouer", "texte": "Rejouer : " + j["titre"]}]; sx = [{"cle": "suivante", "texte": "Marco te propose : " + s["titre"]}] if s else []
        return {"id": "fin_seance", "titre": "Entraînement terminé", "resultat": {"atteint": bool(ok), "titre": ti, "detail": de}, "question": "%s. %s" % (j["circuit"], "Objectif : %s." % j["objectif"]), "choix": (sx + ch if ok else ch + sx) + [{"cle": "quitter", "texte": "Quitter le jeu"}], "etat": "a_poser", "action": True}
    rj = {"cle": "rejouer", "texte": "Rejouer : " + j["titre"]}
    if s and (e["atteint"] or j["genre"] == "entrainement"): ch = [{"cle": "suivante", "texte": ("Chapitre suivant : " if j["genre"] == "carriere" else "Étape suivante : ") + s["titre"]}, rj]
    elif s: ch = [rj, {"cle": "passer", "texte": "Passer quand même au suivant : " + s["titre"]}]
    else: ch = [rj]
    if e["atteint"] and j["numero"]: q = "Bravo, chapitre complet ! On fait quoi maintenant ?" if j["genre"] == "carriere" else "Bravo ! On fait quoi maintenant ?"
    elif j["numero"]: q = "%s, trois tours de suite. Tu peux avancer quand même : le chapitre restera marqué « à compléter »." % j["objectif"] if s else "%s, trois tours de suite. On recommence ?" % j["objectif"]
    else: q = "Séance terminée. On fait quoi maintenant ?"
    return {"id": "fin_seance", "titre": "Course terminée" if e.get("course") else "Séance terminée", "resultat": {"atteint": ok, "titre": ti, "detail": de} if j["numero"] else None, "question": q, "choix": ch + [{"cle": "quitter", "texte": "Quitter le jeu"}], "etat": "a_poser", "action": True}

def preparer(quoi, n=None):
    """Decide la seance a lancer et ecrit le carnet. Rend {"ok", "texte", "genre", "numero", ...}."""
    e = etat(); j, s = e["joue"], e["suivant"]
    if j["genre"] == "histoire" and quoi in ("rejouer", "suivante", "passer", "continuer"): return {"ok": True, "genre": "histoire", "numero": 0, "quoi": quoi, "titre": "Saison", "objectif": "", "seance": None, "avancer": False, "bandeau": "SAISON", "texte": ""}
    if j["genre"] == "duel" and quoi == "rejouer":
        du = duel_joue()
        if not du: return {"ok": False, "texte": "Je ne retrouve pas ce duel."}
        return {"ok": True, "genre": "duel", "numero": 0, "titre": du["titre"], "objectif": du["objectif"], "seance": du["seance"], "avancer": False, "bandeau": "DUEL", "texte": du["accroche"]}
    if j["genre"] == "exercice" and quoi in ("rejouer", "suivante", "passer"):
        if quoi != "rejouer" and (s or {}).get("etape"): return {"ok": True, "genre": "duel" if s["vrai"] == "duel" else "exercice", "numero": 0, "etape": s["etape"], "titre": s["titre"], "objectif": "", "seance": None, "avancer": False, "bandeau": "TON PROGRAMME", "texte": s["objectif"]}
        q = exercice()["demande"] if quoi == "rejouer" else (s or {}).get("demande")
        if not q: return {"ok": False, "texte": "Pas d'autre exercice à proposer ici."}
        c = charger("entrainement_en_cours.json", {})
        return {"ok": True, "genre": "exercice", "numero": 0, "demande": q, "titre": j["titre"] if quoi == "rejouer" else s["titre"], "objectif": c.get("objectif", "") if quoi == "rejouer" else "", "seance": c.get("seance"), "avancer": False, "bandeau": "ENTRAÎNEMENT", "texte": c.get("accroche", "")}
    if quoi == "rejouer": genre, n = j["genre"], j["numero"]
    elif quoi == "continuer": genre, n = "carriere", e["en_cours"]["numero"]
    elif quoi == "entrainement": genre, n = "entrainement", int(n or 0)
    elif quoi in ("suivante", "passer"):
        if not s: return {"ok": False, "texte": "Tu as fini toutes les étapes prêtes."}
        if quoi == "suivante" and not e["atteint"] and j["genre"] == "carriere": return {"ok": False, "texte": "Il manque la médaille d'argent : trois tours réussis de suite."}
        genre, n = s["genre"], s["numero"]
    else: return {"ok": False, "texte": "commande inconnue"}
    c = le(n)
    if n and not c: return {"ok": False, "texte": "étape introuvable"}
    if genre == "carriere":
        en = charger("chapitre_en_cours.json", {}).get("numero", 1); neuf = n > en
        texte = c.get("accroche") or c["titre"]; titre = "CHAPITRE %d" % n
    else:
        neuf = False; titre = "ENTRAÎNEMENT" if n else "TOUR LIBRE"
        texte = ("Entraînement : %s. Objectif : %s. Je te dis tout à chaque virage." % (c["titre"], c["objectif"])) if c else "Tour libre, Yado. Roule à ton rythme, je commente chaque virage."
    return {"ok": True, "genre": genre, "numero": n, "titre": c["titre"] if c else "Tour libre", "objectif": c["objectif"] if c else "", "seance": (c or {}).get("seance", "ACE_crepuscule"), "avancer": neuf, "bandeau": titre, "texte": texte}
def valider(p):
    """Ecrit ce que le plan change : carnet avance, seance choisie."""
    if p.get("etape"):
        import entrainement as EN
        r = EN.programme().lancer(p["etape"]); note("programme : étape %s : %s" % (p["etape"], r)); ecrire("seance_en_cours.json", {"genre": p["genre"], "numero": 0, "epoch": time.time()}); return
    if p["genre"] == "histoire":
        import mission; r = mission.agir(p["quoi"]); note("mission : %s" % r); p["seance"] = r.get("seance"); ecrire("seance_en_cours.json", {"genre": "histoire", "numero": 0, "epoch": time.time()}); return
    if p["genre"] == "duel": ecrire("seance_en_cours.json", {"genre": "duel", "numero": 0, "epoch": time.time()}); return
    if p["genre"] == "exercice":
        import entrainement as EN
        r = EN.preparer(p["demande"]); note("exercice : %s" % r); ecrire("seance_en_cours.json", {"genre": "exercice", "numero": 0, "epoch": time.time()}); return
    if p["avancer"]:
        r = os.path.join(A, "_retires", "chapitre_en_cours"); os.makedirs(r, exist_ok=True); json.dump(charger("chapitre_en_cours.json", {}), open(os.path.join(r, time.strftime("%Y%m%d_%H%M%S.json")), "w", encoding="utf-8"), ensure_ascii=False)
        try: import medailles as M; [M.passer(x) for x in range(charger("chapitre_en_cours.json", {}).get("numero", 1), p["numero"])]
        except Exception as e: note("marque « passé » : %r" % e)
        c = le(p["numero"]); ecrire("chapitre_en_cours.json", {k: c[k] for k in ("numero", "titre", "seance", "objectif", "accroche") if k in c}); note("carnet avancé au chapitre %d" % p["numero"])
    if p["genre"] == "entrainement" or p["numero"] != charger("chapitre_en_cours.json", {}).get("numero", 1): ecrire("entrainement_choisi.json", {"numero": p["numero"]})
    ecrire("seance_en_cours.json", {"genre": p["genre"], "numero": p["numero"], "epoch": time.time()})

SANS = 0x08000000
def jeu_ouvert():
    r = subprocess.run(["tasklist", "/fi", "imagename eq AssettoCorsaEVO.exe", "/fo", "csv", "/nh"], capture_output=True, text=True, creationflags=SANS); return "AssettoCorsaEVO.exe" in r.stdout
def steam_tourne():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\Apps\3058630") as k: return bool(winreg.QueryValueEx(k, "Running")[0])
    except OSError: return False
def fermer(attente=60):
    """Demande au jeu de se fermer comme avec la croix de sa fenetre. Vrai quand il est vraiment ferme. Jamais d'arret force."""
    if not jeu_ouvert(): return True
    subprocess.run(["powershell", "-NoProfile", "-Command", "$p = Get-Process AssettoCorsaEVO -ErrorAction SilentlyContinue | ? { $_.MainWindowHandle -ne 0 }; if ($p) { $null = $p.CloseMainWindow() }"], creationflags=SANS)
    t = time.time()
    while jeu_ouvert():
        if time.time() - t > attente: return False
        time.sleep(1)
    return True
def volet(p):
    subprocess.Popen([PYW, os.path.join(A, "volet", "volet.py"), p["texte"], "--humeur", "content", "--titre", p["bandeau"]] + (["--objectif", p["objectif"]] if p["objectif"] else []), close_fds=True, creationflags=SANS)
    ecrire("accroche_dite.json", {"texte": p["texte"], "objectif": p["objectif"], "epoch": time.time()})
def ecran_actif():
    try: return json.load(open(os.path.join(A, "volet", "ecran_reglages.json"), encoding="utf-8")).get("actif", True)
    except Exception: return os.path.exists(os.path.join(A, "volet", "ecran_chargement.py"))
def relancer(p):
    note("demandé : %s %s (%s)" % (p["genre"], p["numero"], p["titre"]))
    if not fermer(): note("le jeu ne s'est pas fermé en 60 s : rien relancé, rien forcé"); return 6
    t = time.time()
    while time.time() - t < 40 and (steam_tourne() or os.path.exists(MODE)): time.sleep(0.5)
    valider(p); time.sleep(1.5); note("jeu fermé, Steam libre après %.0f s ; je relance" % (time.time() - t))
    arg = [] if p["genre"] == "carriere" and p["numero"] == charger("chapitre_en_cours.json", {}).get("numero", 1) else ["--entrainement"]
    if p["genre"] == "histoire":
        if not p["seance"]: note("mission pas écrite : rien relancé"); return 8
        arg = [p["seance"]]
    if p["genre"] == "duel": arg = ["--duel"]
    d = time.time(); m = subprocess.Popen([PYW, os.path.join(L, "lancer_mode_marco.py")] + arg, close_fds=True, creationflags=0x00000008 | SANS)
    while time.time() - d < 30 and not os.path.exists(MODE):
        if m.poll() is not None: note("lancer_mode_marco a refusé (code %s)" % m.returncode); return 7
        time.sleep(0.3)
    ecrire("seance_en_cours.json", {"genre": p["genre"], "numero": p["numero"], "epoch": time.time()}); ecrire_etat()
    if not ecran_actif(): volet(p)
    return 0
def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")] or ["etat"]; blanc = "--a-blanc" in sys.argv
    if a[0] == "etat": print(json.dumps(ecrire_etat() if not blanc else etat(), ensure_ascii=False)); return 0
    if a[0] == "quitter":
        if blanc: print("à blanc : fermeture propre du jeu"); return 0
        ecrire_etat(); ok = fermer(); note("quitter : " + ("fermé" if ok else "pas fermé en 60 s, rien forcé")); return 0 if ok else 6
    p = preparer(a[0], a[1] if len(a) > 1 else None)
    if blanc or not p["ok"]: print(json.dumps(p, ensure_ascii=False)); return 0 if p["ok"] else 2
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateMutexW.restype = ctypes.c_void_p; m = k.CreateMutexW(None, False, "Atelier_ACE_etape_suivante")
    if not m or ctypes.get_last_error() == 183: note("un changement d'étape est déjà en cours"); return 5
    return relancer(p)
if __name__ == "__main__": sys.exit(main())
