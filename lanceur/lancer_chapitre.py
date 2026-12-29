# -*- coding: utf-8 -*-
"Lanceur d'un chapitre du mode de l'Atelier ACE (J-84)."
import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))
import glob, json, os, re, shutil, subprocess, sys, time, winreg

ATELIER = (_APX_)
DOCS = os.path.join(os.environ["USERPROFILE"], r"Saved Games\ACE")
MODELE = os.path.join(DOCS, "last_season.seasondefinition")
MODE_ACTIF = os.path.join(ATELIER, "MODE_ACTIF")
APPID, BUILD_OK, VERSION_OK = "3058630", "27449094", "0.10.2"
JOURNAL = os.path.join(ATELIER, "lanceur", "journal.txt")

def note(m):
    ligne = time.strftime("%Y-%m-%d %H:%M:%S ") + m
    print(ligne, flush=True); open(JOURNAL, "a", encoding="utf-8").write(ligne + "\n")

def steam_exe():
    k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
    return winreg.QueryValueEx(k, "SteamExe")[0].replace("/", "\\"), winreg.QueryValueEx(k, "SteamPath")[0]

def version_evo(steam_path):
    """(build Steam, version lue dans le dernier journal du jeu)."""
    build = None
    libs = [os.path.join(steam_path, "steamapps")]
    try:
        vdf = open(os.path.join(steam_path, "steamapps", "libraryfolders.vdf"), encoding="utf-8").read()
        libs += [os.path.join(p.replace("\\\\", "\\"), "steamapps") for p in re.findall(r'"path"\s+"([^"]+)"', vdf)]
    except OSError: pass
    for lib in libs:
        acf = os.path.join(lib, f"appmanifest_{APPID}.acf")
        if os.path.exists(acf):
            build = re.search(r'"buildid"\s+"(\d+)"', open(acf, encoding="utf-8").read()).group(1); break
    logs = sorted(glob.glob(os.path.join(DOCS, "Logs", "log-*.txt")), key=os.path.getmtime)
    ver = None
    if logs:
        with open(logs[-1], encoding="utf-8", errors="replace") as f:
            m = re.search(r"Build release (\S+),", f.read(4000)); ver = m.group(1) if m else None
    return build, ver

def jeu_ouvert():

    try: ou = os.path.join(ATELIER, "coach"); ou in sys.path or sys.path.append(ou); import jeu_vivant; return jeu_vivant.ouvert()
    except Exception: pass

    r = subprocess.run(["tasklist", "/fi", "imagename eq AssettoCorsaEVO.exe", "/fo", "csv", "/nh"], capture_output=True, text=True,
                       creationflags=0x08000000)
    return "AssettoCorsaEVO.exe" in r.stdout

def ecrire_seance(chapitre, dossier):
    """Copie du modèle sous le nom ACE_<chapitre>. Aujourd'hui sans changement (essai) ; plus tard : circuit, grille."""
    if not os.path.exists(MODELE): raise SystemExit("modèle last_season.seasondefinition absent : rien fait")
    cible = os.path.join(dossier, f"ACE_{chapitre}.seasondefinition")
    if os.path.abspath(cible) == os.path.abspath(MODELE): raise SystemExit("nom interdit")
    if os.path.exists(cible):
        os.replace(cible, cible + time.strftime(".ancien_%Y%m%d_%H%M%S"))
    shutil.copyfile(MODELE, cible)

    mj, cj = MODELE + ".json", cible + ".json"
    if os.path.exists(cj): os.replace(cj, cj + time.strftime(".ancien_%Y%m%d_%H%M%S"))
    shutil.copyfile(mj, cj)
    return cible

def main():
    chapitre = re.sub(r"[^A-Za-z0-9_]", "", sys.argv[1]) if len(sys.argv) > 1 else ""
    a_blanc = "--a-blanc" in sys.argv
    if not chapitre: raise SystemExit("usage : lancer_chapitre.py <chapitre> [--a-blanc]")
    exe, sp = steam_exe()
    build, ver = version_evo(sp)
    note(f"chapitre {chapitre} ; {'À BLANC' if a_blanc else 'VRAI LANCEMENT'} ; Steam {exe} ; build {build} ; version {ver}")
    if build != BUILD_OK or ver != VERSION_OK:
        note(f"GARDE-FOU : EVO n'est plus la version validée ({VERSION_OK}, build {BUILD_OK}) : rien n'est lancé, le mode attend une vérification")
        return 3
    if jeu_ouvert() and not a_blanc:
        note("le jeu est déjà ouvert : il faut le fermer, puis relancer le chapitre (rien fait)"); return 4
    dossier = os.path.join(ATELIER, "lanceur", "essai") if a_blanc else DOCS
    os.makedirs(dossier, exist_ok=True)
    cible = ecrire_seance(chapitre, dossier)

    cmd = [exe, "-applaunch", APPID]
    note(f"séance écrite : {cible}")
    if a_blanc:
        note("À BLANC : MODE_ACTIF non posé, jeu non lancé ; commande qui serait lancée : " + " ".join(cmd)); return 0
    open(MODE_ACTIF, "w", encoding="utf-8").write(json.dumps({"chapitre": chapitre, "depuis": time.strftime("%Y-%m-%d %H:%M:%S")}))
    note("MODE_ACTIF posé ; je démarre le jeu : " + " ".join(cmd))
    subprocess.Popen(cmd, close_fds=True)

    texte = sys.argv[sys.argv.index("--annonce") + 1] if "--annonce" in sys.argv else "Salut Yado, c'est Marco. Si tu me vois, on est prêts."
    subprocess.Popen([(_APX_ + '\\.venv\\Scripts\\pythonw.exe'), os.path.join(ATELIER, "lanceur", "annonce_debut.py"), texte],
                     close_fds=True, creationflags=0x00000008 | 0x00004000)
    t = time.time()
    while not jeu_ouvert():
        if time.time() - t > 300: note("le jeu ne s'est pas ouvert en 5 min"); break
        time.sleep(3)
    while jeu_ouvert(): time.sleep(5)
    if os.path.exists(MODE_ACTIF):
        os.replace(MODE_ACTIF, os.path.join(ATELIER, "lanceur", time.strftime("MODE_ACTIF_retire_%Y%m%d_%H%M%S")))
    note("jeu fermé : MODE_ACTIF retiré (renommé)"); return 0

if __name__ == "__main__":
    sys.exit(main())
