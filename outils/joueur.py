# -*- coding: utf-8 -*-
'QUI JOUE ? '
import glob, json, os, shutil, subprocess, sys, time
A = os.environ.get("ATELIER") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))); J = os.path.join(A, "joueurs"); ETAT, PLAN = os.path.join(J, "JOUEUR.json"), os.path.join(J, "CHANGEMENT_EN_COURS.json")
JOUEURS = {"yado": "Yado", "invite": "Invité"}; MARQUE = os.path.join("sauvegarde", "JOUEUR.txt"); WIN = os.name == "nt" and not os.environ.get("ATELIER"); SANS = 0x08000000
GROS = ["seances", "analyseur/brut", "analyseur/base", "analyseur/pages"]
PERSO = ["sauvegarde"] + GROS + ["volet/courbes_perso", "volet/traces_memoire", "histoire/sortie", "coach/XP.json", "coach/XP_TOURS.json", "coach/reglages_coach.json",
         "analyseur/RAPPORT.json", "analyseur/RAPPORT.md", "analyseur/CONSEIL_REGLAGE.json", "analyseur/ESSAI_REGLAGE.json", "analyseur/ESSAIS_REGLAGE.jsonl", "analyseur/MOTEUR.json", "analyseur/DRS.json", "analyseur/CALAGE_BOITE.json",
         "histoire/etat_histoire.json", "histoire/etat_histoire.json.avant", "histoire/DERNIER_RESULTAT.json", "histoire/QUESTION_FIN.json", "histoire/REPLIQUES_DITES.json", "histoire/ecran_vu.json",
         "lanceur/progression.json", "lanceur/resultat_seance.json", "lanceur/accroche_dite.json", "lanceur/chapitre_en_cours.json", "lanceur/duel_en_cours.json", "lanceur/entrainement_choisi.json", "lanceur/entrainement_en_cours.json", "lanceur/etat_etape.json", "lanceur/seance_en_cours.json",
         "volet/fil.json", "volet/dernier.json", "volet/a_l_ecran.json", "volet/ligne_droite.json", "volet/checkup.json", "volet/style.json"]
MARGE = 5e8
PAR_CIRCUIT = ("MEILLEUR_TOUR.json", "MEMOIRE_PARLOTTE.json")
DEPART = ["coach/reglages_coach.json", "analyseur/MOTEUR.json", "analyseur/DRS.json", "analyseur/CALAGE_BOITE.json", "volet/style.json", "histoire/sortie/PHRASES.json", "histoire/sortie/appels"]
DOSSIERS = ["seances", "sauvegarde", "analyseur/brut", "analyseur/base", "analyseur/pages", "volet/courbes_perso", "volet/traces_memoire", "histoire/sortie", "histoire/sortie/seances", "histoire/sortie/fiches_course"]
A_FERMER = ("enregistreur_seance.py", "enregistreur_ia.py", "enregistreur_video.py", "panneau_resident.py", "bulle_virage.py", "bulle_choix.py", "tableau_de_bord.py", "traces.py", "aide_memoire.py", "volet.py", "volet_bord.py", "bouton_panneau.py")
A_ATTENDRE = ("analyser.py", "boite_noire.py", "exporter.py", "conseiller.py", "points.py", "xp.py", "medailles.py", "mission.py", "etape_suivante.py", "lancer_", "chronos_virages.py", "programme.py", "notes_pilote.py", "sauvegarde.py", "entrainement.py", "stats_mode.py", "seance_", "lecons.py", "fin_course.py", "renoter_", "dire_histoire.py", "moteur_histoire.py", "poser_lot.py")
class Refus(Exception): pass
def p(*x): return os.path.join(*[y.replace("/", os.sep) for y in x])
def chez(nom, *x): return p(J, nom, "donnees", *x)
def existe(f): return os.path.lexists(f)
def lire(f, d=None):
    try: return json.load(open(f, encoding="utf-8"))
    except Exception: return d
def ecrire(f, x):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".part", "w", encoding="utf-8") as h: json.dump(x, h, ensure_ascii=False, indent=1); h.flush(); os.fsync(h.fileno())
    os.replace(f + ".part", f)
def coupe(ou): pass
def bouger(a, b, essais=20):
    """Un renommage, réessayé 5 s si un programme tient encore le fichier. N'écrase jamais rien."""
    if existe(b): raise Refus("déjà quelque chose à l'arrivée : " + b)
    os.makedirs(os.path.dirname(b), exist_ok=True)
    for k in range(essais):
        try: coupe("avant " + a); os.rename(a, b); coupe("après " + a); return
        except PermissionError:
            if k == essais - 1: raise
            time.sleep(.25)

def actif(): return (lire(ETAT, {}) or {}).get("actif", "yado")
def a_qui(t):
    """À qui est un fichier écrit à l'instant t (analyser.py s'en sert pour les fichiers que le jeu garde dans un seul dossier)."""
    nom = "yado"
    for n, d in (lire(ETAT, {}) or {}).get("historique", []):
        if t >= d: nom = n
    return nom
def a_moi(t): return a_qui(t) == actif()

def jeu_ouvert():
    if not WIN: return bool(os.environ.get("ACE_ESSAI_JEU"))
    r = subprocess.run(["tasklist", "/fi", "imagename eq AssettoCorsaEVO.exe", "/fo", "csv", "/nh"], capture_output=True, text=True, errors="replace", timeout=20, creationflags=SANS)
    if r.returncode: raise Refus("je n'arrive pas à voir si le jeu est fermé")
    return "AssettoCorsaEVO" in r.stdout
def programmes():
    """[(pid, commande)] des programmes de l'Atelier, sauf moi et ceux qui m'ont lancé."""
    if not WIN: return []
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | % { \"$($_.ProcessId)|$($_.ParentProcessId)|$($_.CommandLine)\" }"], capture_output=True, text=True, errors="replace", timeout=30, creationflags=SANS)
    if r.returncode: raise Refus("je n'arrive pas à voir les programmes ouverts")
    L = {int(x[0]): (int(x[1]), x[2]) for x in (l.split("|", 2) for l in r.stdout.splitlines()) if len(x) == 3 and x[0].isdigit() and x[1].isdigit()}; moi = set(); k = os.getpid()
    while k in L and k not in moi: moi.add(k); k = L[k][0]
    return [(k, c) for k, (_, c) in L.items() if k not in moi and "joueur.py" not in c and (A.lower() in c.lower())]
def garder():
    if jeu_ouvert(): raise Refus("Le jeu est ouvert. Ferme-le d'abord, puis change de joueur.")
    if os.path.exists(p(A, "MODE_ACTIF")): raise Refus("Ta séance n'est pas encore rangée. Attends une minute.")
def faire_le_vide(attente=90):
    """Attend les programmes qui écrivent les notes, ferme les fenêtres et les enregistreurs. Rend vrai s'il faut les relancer."""
    t0 = time.time()
    while True:
        occupe = [c for _, c in programmes() if any(x in c for x in A_ATTENDRE)]
        if not occupe: break
        if time.time() - t0 > attente: raise Refus("Ta dernière séance est encore en train d'être analysée. Réessaie dans une minute.")
        time.sleep(2)
    F = [k for k, c in programmes() if any(x in c for x in A_FERMER)]
    for k in F: subprocess.run(["taskkill", "/F", "/PID", str(k)], capture_output=True, creationflags=SANS)
    if F: time.sleep(1)
    if [1 for _, c in programmes() if any(x in c for x in A_FERMER + A_ATTENDRE)]: raise Refus("Un programme de l'Atelier ne veut pas se fermer. Réessaie.")
    return bool(F)
class Verrou:
    def __enter__(s):
        os.makedirs(J, exist_ok=True); s.f = open(os.path.join(J, "verrou"), "a+")
        try:
            if os.name == "nt": import msvcrt; s.f.seek(0); msvcrt.locking(s.f.fileno(), msvcrt.LK_NBLCK, 1)
            else: import fcntl; fcntl.flock(s.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: s.f.close(); raise Refus("Un changement de joueur est déjà en cours.")
        return s
    def __exit__(s, *a):
        try:
            if os.name == "nt": import msvcrt; s.f.seek(0); msvcrt.locking(s.f.fileno(), msvcrt.LK_UNLCK, 1)
        finally: s.f.close()

def fichiers(b):
    """{chemin relatif : taille} de tout ce qui est sous b."""
    if os.path.isfile(b): return {"": os.path.getsize(b)}
    return {os.path.relpath(os.path.join(d, f), b): os.path.getsize(os.path.join(d, f)) for d, _, F in os.walk(b) for f in F}
def liste():
    """Tous les chemins personnels possibles, relatifs, avec des « / »."""
    C = sorted({os.path.basename(d) for b in ("circuits", "pluie/circuits") for q in [p(A, b)] + [chez(n, b) for n in JOUEURS] for d in glob.glob(os.path.join(q, "*")) if os.path.isdir(d)})
    return PERSO + ["%s/%s/%s" % (b, c, f) for b in ("circuits", "pluie/circuits") for c in C for f in PAR_CIRCUIT]
def copier(entiere, nom):
    d = p(J, "_copies", "%s_%s%s" % (nom, time.strftime("%Y%m%d_%H%M%S"), "_ENTIERE" if entiere else "")); L = [r for r in liste() if existe(p(A, r)) and (entiere or r not in GROS)]; av = {r: fichiers(p(A, r)) for r in L}; total = sum(sum(v.values()) for v in av.values())
    if shutil.disk_usage(A).free < 2 * total + MARGE: raise Refus("Pas assez de place sur le disque pour la copie de sécurité.")
    k = d; n = 1
    while existe(d): n += 1; d = "%s_%d" % (k, n)
    for r in L:
        os.makedirs(os.path.dirname(p(d, r)), exist_ok=True); shutil.copytree(p(A, r), p(d, r)) if os.path.isdir(p(A, r)) else shutil.copy2(p(A, r), p(d, r)); coupe("copie " + r)
    if any(fichiers(p(d, r)) != v for r, v in av.items()): raise Refus("La copie de sécurité n'est pas complète : je ne touche à rien.")
    ecrire(p(d, "COPIE_BONNE.json"), {"joueur": nom, "fichiers": sum(len(v) for v in av.values()), "octets": total}); return d

def creer(nom):
    """La fiche d'un nouveau : tout à zéro. Fabriquée à côté puis posée d'un coup."""
    if existe(chez(nom)): return
    t = p(J, nom, "donnees_en_fabrication")
    if existe(t): os.rename(t, t + time.strftime("_ratee_%H%M%S"))
    for d in DOSSIERS: os.makedirs(p(t, d), exist_ok=True)
    for r in DEPART:
        if existe(p(A, r)): os.makedirs(os.path.dirname(p(t, r)), exist_ok=True); shutil.copytree(p(A, r), p(t, r)) if os.path.isdir(p(A, r)) else shutil.copy2(p(A, r), p(t, r))
    open(p(t, MARQUE), "w").write(nom); coupe("fiche neuve"); os.rename(t, chez(nom))
    if not existe(p(J, nom, "fiche.json")): ecrire(p(J, nom, "fiche.json"), {"nom": JOUEURS[nom], "arrive_le": time.strftime("%Y-%m-%d %H:%M")})

def ranger_intrus(r):
    """Quelque chose s'est recréé pendant une coupure : on le garde à part, on ne l'écrase ni ne le mélange."""
    c = p(J, "_conflits", time.strftime("%Y%m%d_%H%M%S"), r); n = 1; b = c
    while existe(c): n += 1; c = "%s_%d" % (b, n)
    bouger(p(A, r), c)
def avancer(q):
    de, vers = q["de"], q["vers"]
    for r, a, v in q["plan"]:
        ici, la, src = p(A, r), chez(de, r), chez(vers, r)
        if a and not existe(la):
            if not existe(ici): raise Refus("il manque « %s » : j'arrête tout, rien n'est écrasé" % r)
            bouger(ici, la)
        if v and existe(src):
            if existe(ici): ranger_intrus(r)
            bouger(src, ici)
def reculer(q):
    de, vers = q["de"], q["vers"]
    for r, a, v in reversed(q["plan"]):
        ici, la, src = p(A, r), chez(de, r), chez(vers, r)
        if v and not existe(src) and existe(ici): bouger(ici, src)
        if a and existe(la):
            if existe(ici): ranger_intrus(r)
            bouger(la, ici)
def marque(): 
    try: return open(p(A, MARQUE), encoding="utf-8").read().strip()
    except OSError: return None
def finir(q, nom):
    if marque() != nom: raise Refus("l'étiquette ne correspond pas (%s au lieu de %s) : je m'arrête, le plan reste écrit" % (marque(), nom))
    e = lire(ETAT, {}) or {}; h = e.get("historique") or [["yado", 0]]
    if h[-1][0] != nom: h.append([nom, time.time()])
    ecrire(ETAT, {"actif": nom, "historique": h}); coupe("état écrit"); d = p(J, "_journaux", "%s_%s_%d.json" % (time.strftime("%Y%m%d_%H%M%S"), nom, time.time_ns() % 1000000)); bouger(PLAN, d)
def dresser(de, vers):
    q = {"de": de, "vers": vers, "sens": "avance", "quand": time.strftime("%Y-%m-%d %H:%M:%S"), "plan": []}
    for r in liste():
        a, l, v = existe(p(A, r)), existe(chez(de, r)), existe(chez(vers, r))
        if l: raise Refus("« %s » attend déjà dans les affaires rangées de %s : je ne touche à rien" % (r, JOUEURS[de]))
        if a or v: q["plan"].append([r, a, v])
    return q
def reprendre():
    """Finit (ou finit de défaire) un changement coupé en route. Rend vrai s'il y en avait un."""
    q = lire(PLAN)
    if q is None:
        if existe(PLAN): raise Refus("le plan du changement est illisible : je ne touche à rien")
        return False
    if q["sens"] == "avance":
        try: avancer(q); finir(q, q["vers"]); return True
        except PermissionError: q["sens"] = "retour"; ecrire(PLAN, q)
    reculer(q); finir(q, q["de"]); return True
def changer(vers):
    if vers not in JOUEURS: raise Refus("je ne connais pas ce joueur")
    garder(); de = actif()
    if vers == de and not existe(PLAN): return "%s est déjà au volant." % JOUEURS[vers]
    relancer = faire_le_vide(); dit = None
    try:
        reprendre(); de = actif()
        if vers == de: dit = "%s est au volant." % JOUEURS[vers]
        else:
            if marque() is None and not existe(ETAT): open(p(A, MARQUE), "w").write("yado")
            if marque() != de: raise Refus("l'étiquette des affaires dit « %s », pas « %s » : je ne touche à rien" % (marque(), de))
            copier(not glob.glob(p(J, "_copies", "*_ENTIERE", "COPIE_BONNE.json")), de); creer(vers); garder(); q = dresser(de, vers); ecrire(PLAN, q); coupe("plan écrit")
            try: avancer(q)
            except (PermissionError, Refus) as e:
                q["sens"] = "retour"; ecrire(PLAN, q); reculer(q); finir(q, de); raise Refus("Un programme tenait encore un fichier : j'ai tout remis comme avant. Réessaie. (%s)" % e)
            finir(q, vers); dit = "%s prend le volant." % JOUEURS[vers]; compter()
    finally:
        if relancer: subprocess.run([sys.executable, p(A, "outils", "relancer_enregistreurs.py")], capture_output=True, creationflags=SANS)
    return dit
def compter():
    """Les points et les notes du joueur qui arrive, tout de suite (zéro pour un nouveau)."""
    for a in (("points.py", "ecrire"), ("notes_pilote.py",)):
        try: subprocess.run([sys.executable, "-B", p(A, "coach", a[0]), *a[1:]], capture_output=True, timeout=60, cwd=p(A, "coach"), **({"creationflags": SANS} if os.name == "nt" else {}))
        except Exception: pass
def fiche(nom):
    b = A if nom == actif() else chez(nom); x = lire(p(b, "coach/XP.json"), {}) or {}; g = (lire(p(b, "sauvegarde/NOTES.json"), {}) or {}).get("generale") or {}; f = lire(p(J, nom, "fiche.json"), {}) or {}
    return {"cle": nom, "nom": f.get("nom") or JOUEURS[nom], "actif": nom == actif(), "avatar": p(J, nom, "avatar.png"), "niveau": x.get("niveau") or 1, "titre": x.get("titre") or "", "points": x.get("xp_total") or 0, "tours": g.get("tours") or 0, "note": g.get("note"), "arrive_le": f.get("arrive_le")}
def main(a):
    quoi = (a or ["voir"])[0].lower(); r = {"ok": True, "texte": ""}
    try:
        if quoi == "voir":
            if existe(PLAN):
                with Verrou(): garder(); re_ = faire_le_vide(); reprendre(); re_ and subprocess.run([sys.executable, p(A, "outils", "relancer_enregistreurs.py")], capture_output=True, creationflags=SANS)
        else:
            with Verrou(): r["texte"] = changer(quoi)
    except Refus as e: r = {"ok": False, "texte": str(e)}
    except Exception as e: r = {"ok": False, "texte": "Le changement n'a pas marché : %r. Rien n'est effacé." % e}
    r.update(actif=actif(), joueurs=[fiche(n) for n in JOUEURS], en_cours=existe(PLAN)); return r
if __name__ == "__main__":
    r = main(sys.argv[1:]); print(json.dumps(r, ensure_ascii=False)); sys.exit(0 if r["ok"] else 1)
