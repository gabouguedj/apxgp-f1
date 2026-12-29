# -*- coding: utf-8 -*-
'Lance AC EVO en « mode Marco » (appelé par APXGP, ou à la main).'
import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lancer_chapitre import note, steam_exe, version_evo, jeu_ouvert, MODE_ACTIF, ATELIER, BUILD_OK, VERSION_OK
try:
    sys.path.insert(1, os.path.join(ATELIER, "coach")); import jeu_vivant; jeu_ouvert = jeu_vivant.ouvert
except Exception: jeu_vivant = None
PY = (_APX_ + '\\.venv\\Scripts\\python.exe'); PYW = (_APX_ + '\\.venv\\Scripts\\pythonw.exe')
def liberer_scan():
    """Si c'est NOTRE reconnaissance des circuits qui tient le jeu ouvert (lanceur\\SCAN_ETAT.json, pas de fin écrite, moins de 20 min) : on l'arrête et on ferme son jeu."""
    f = os.path.join(ATELIER, "lanceur", "SCAN_ETAT.json")
    try: e = json.load(open(f, encoding="utf-8"))
    except Exception: return False
    if e.get("fin") or time.time() - os.path.getmtime(f) > 1200: return False
    open(os.path.join(ATELIER, "lanceur", "SCAN_STOP"), "w").write("Yado veut jouer"); note("mode Marco : reconnaissance des circuits arrêtée pour Yado")
    subprocess.run(["powershell", "-NoProfile", "-Command", "$p = Get-Process AssettoCorsaEVO -ErrorAction SilentlyContinue; if ($p) { $null = $p.CloseMainWindow() }"], creationflags=0x08000000)
    t = time.time()
    while jeu_ouvert() and time.time() - t < 45: time.sleep(1)
    time.sleep(4); return not jeu_ouvert()

def chapitre():
    try: return json.load(open(os.path.join(ATELIER, "lanceur", "chapitre_en_cours.json"), encoding="utf-8"))
    except Exception: return {"numero": 1, "titre": "Imola au crépuscule", "seance": "ACE_crepuscule",
                              "objectif": "Rivazza sans patiner",
                              "accroche": "Salut Yado, c'est Marco. On roule ?"}
def fenetre_du_jeu(u):
    """La fenêtre principale du jeu (visible, sans propriétaire), ou 0 : la même que MainWindowHandle, sans lancer PowerShell."""
    import ctypes as C; from ctypes import wintypes as W
    L = set(jeu_vivant.numeros()); out = []
    if not L: return 0
    P = C.WINFUNCTYPE(W.BOOL, C.c_void_p, C.c_void_p); u.EnumWindows.argtypes = [P, C.c_void_p]; u.GetWindow.restype = C.c_void_p; u.GetWindow.argtypes = [C.c_void_p, W.UINT]; u.IsWindowVisible.argtypes = [C.c_void_p]; u.GetWindowThreadProcessId.argtypes = [C.c_void_p, C.c_void_p]
    def vue(h, _):
        p = W.DWORD(); u.GetWindowThreadProcessId(h, C.byref(p))
        if p.value in L and u.IsWindowVisible(h) and not u.GetWindow(h, 4): out.append(h); return False
        return True
    u.EnumWindows(P(vue), None); return out[0] if out else 0
def premier_plan(duree=120):
    'Voir CLAUDE.md.'
    import ctypes
    u = ctypes.windll.user32; t0 = time.time(); faits = 0; dernier = 0
    while time.time() - t0 < duree and faits < 2:
        try: h = fenetre_du_jeu(u)
        except Exception:
            r = subprocess.run(["powershell", "-NoProfile", "-Command",
                                "(Get-Process AssettoCorsaEVO -ErrorAction SilentlyContinue | ? { $_.MainWindowHandle -ne 0 } | Select -First 1).MainWindowHandle"],
                               capture_output=True, text=True, creationflags=0x08000000)
            h = int((r.stdout.strip().splitlines() or ["0"])[0] or 0)
        if h and time.time() - dernier > 20:
            u.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]; u.SetForegroundWindow.argtypes = [ctypes.c_void_p]; u.ShowWindow(h, 9); u.keybd_event(0xE8, 0, 0, 0); u.keybd_event(0xE8, 0, 2, 0)
            ok = u.SetForegroundWindow(h); note(f"mode Marco : jeu mis au premier plan ({'ok' if ok else 'refusé'})")
            faits += 1; dernier = time.time()
        time.sleep(2)
def main():
    ch = chapitre(); seance = sys.argv[1] if len(sys.argv) > 1 else ch["seance"]
    titre = f"CHAPITRE {ch.get('numero', 1)}"
    if seance == "--entrainement":
        try: ex = json.load(open(os.path.join(ATELIER, "lanceur", "entrainement_choisi.json"), encoding="utf-8")); n = int(ex["numero"])
        except Exception: ex, n = {}, 0
        tous = json.load(open(os.path.join(ATELIER, "lanceur", "chapitres.json"), encoding="utf-8"))["chapitres"]
        c = next((x for x in tous if x["numero"] == n), None)
        if ex.get("exercice"):
            ch = {"numero": 0, "titre": ex["circuit"] + " : " + ex["titre"], "seance": ex["seance"], "objectif": ex["objectif"], "accroche": ex["accroche"]}; titre = "ENTRAÎNEMENT"
        elif c:
            ch = {"numero": n, "titre": c["titre"], "seance": c["seance"], "objectif": c["objectif"],
                  "accroche": f"Entraînement : {c['titre']}. Objectif : {c['objectif']}. Je te dis tout à chaque virage."}
            titre = "ENTRAÎNEMENT"
        else:
            ch = {"numero": 0, "titre": "Tour libre", "seance": "ACE_crepuscule", "objectif": "",
                  "accroche": "Tour libre, Yado. Roule à ton rythme, je commente chaque virage."}
            titre = "TOUR LIBRE"
        seance = ch["seance"]
    if seance == "--saison" or seance.startswith("HIST_"): note("mode Marco : l'aventure n'est pas dans cette version"); return 6
    if seance == "--duel" or seance.startswith("DUEL_"):
        try: ch = json.load(open(os.path.join(ATELIER, "lanceur", "duel_en_cours.json"), encoding="utf-8")); seance = ch["seance"]; titre = "DUEL"
        except Exception as e: note("mode Marco : pas de duel prêt : %r" % (e,)); return 6
    if seance == "ACE_a_la_carte":
        titre = "À LA CARTE"
        ch = {"accroche": "Séance à la carte, Yado. Roule à ton rythme, je reste à la radio.", "objectif": ""}
    _, sp = steam_exe(); build, ver = version_evo(sp)
    note(f"mode Marco : séance {seance} ; build {build} ; version {ver}")
    import precontrole; pc = precontrole.tout(jeu=False)
    if not pc['ok']: note('mode Marco : GARDE-FOU, rien lancé : ' + pc['texte']); return 3
    if jeu_ouvert(): liberer_scan()
    if jeu_ouvert(): note("mode Marco : le jeu est déjà ouvert, rien lancé"); return 4
    try: import couper_musique; note("mode Marco : " + couper_musique.regler())
    except Exception as e: note("mode Marco : musique : erreur %r" % (e,))
    try: import son_voiture; note("mode Marco : " + son_voiture.regler())
    except Exception as e: note("mode Marco : voiture : erreur %r" % (e,))
    try: import placer_hud; note("mode Marco : " + placer_hud.placer())
    except Exception as e: note("mode Marco : affichage : erreur %r" % (e,))
    open(MODE_ACTIF, "w", encoding="utf-8").write(json.dumps({"mode": "marco", "seance": seance, "depuis": time.strftime("%Y-%m-%d %H:%M:%S")}))
    try: sys.path.insert(0, os.path.join(ATELIER, "coach")); import meteo; note("mode Marco : ciel de la séance : %s" % meteo.noter(seance))
    except Exception as e: note("mode Marco : ciel : erreur %r" % (e,))

    subprocess.Popen([PYW, os.path.join(ATELIER, "volet", "ecran_chargement.py"), ch.get("accroche", ""), titre, ch.get("objectif", ""), ch.get("titre", "Séance à la carte")], close_fds=True, creationflags=0x00000008 | 0x08000000)
    r = subprocess.run([PY, os.path.join(ATELIER, "lanceur", "depart_direct.py"), seance], capture_output=True, text=True,
                       errors="replace", creationflags=0x08000000)
    if r.returncode != 0:
        note("mode Marco : départ direct refusé : " + r.stdout[-300:])
        os.replace(MODE_ACTIF, os.path.join(ATELIER, "lanceur", time.strftime("MODE_ACTIF_retire_%Y%m%d_%H%M%S"))); return 5

    q = "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ? { $_.CommandLine -like '*enregistreur_seance.py*' } | Measure-Object | % Count"
    n = subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True, creationflags=0x08000000).stdout.strip()
    if n not in ("", "0"):
        stop = os.path.join(ATELIER, "seances", "STOP"); open(stop, "w").close(); t1 = time.time()
        while n not in ("", "0") and time.time() - t1 < 15:
            time.sleep(1); n = subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True, creationflags=0x08000000).stdout.strip()
        try: os.replace(stop, os.path.join(ATELIER, "seances", "STOP_utilise_" + time.strftime("%H%M%S")))
        except OSError: pass
    if n in ("", "0"):
        subprocess.run([PY, os.path.join(ATELIER, "outils", "lancer_enregistreur.py")], capture_output=True, creationflags=0x08000000)
        note("mode Marco : enregistreur relancé")

    q2 = q.replace("enregistreur_seance.py", "enregistreur_ia.py")
    n2 = subprocess.run(["powershell", "-NoProfile", "-Command", q2], capture_output=True, text=True, creationflags=0x08000000).stdout.strip()
    if n2 in ("", "0"):
        subprocess.Popen([PYW, os.path.join(ATELIER, "coach", "enregistreur_ia.py"), "--minutes", "240"],
                         close_fds=True, creationflags=0x00000008 | 0x08000000)
        note("mode Marco : enregistreur des IA lancé")
    try: subprocess.Popen([PYW, "-B", os.path.join(ATELIER, "analyseur", "boite_noire.py")], close_fds=True, creationflags=0x00000008 | 0x08000000)
    except Exception as e: note("mode Marco : boîte noire : %r" % (e,))
    try: subprocess.Popen([PYW, "-B", os.path.join(ATELIER, "coach", "lignes_direct.py"), "bips"], close_fds=True, creationflags=0x00000008 | 0x08000000)
    except Exception as e: note("mode Marco : bips : %r" % (e,))
    if seance.startswith("ENTR_"):
        subprocess.Popen([PYW, os.path.join(ATELIER, "lanceur", "entrainement.py"), "guetter"], close_fds=True, creationflags=0x00000008 | 0x08000000)
    if seance != "ACE_a_la_carte" and not seance.startswith("HIST_") and ch.get("numero", 1):
        subprocess.Popen([PYW, os.path.join(ATELIER, "lanceur", "medailles.py"), "guetter", str(ch.get("numero", 1))],
                         close_fds=True, creationflags=0x00000008 | 0x08000000)

    noms = "volet_bord|panneau_resident|bouton_panneau|bulle_virage|tableau_de_bord|traces|aide_memoire|bulle_choix|guetteur_onglet"
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ? { $_.CommandLine -like '*" + ATELIER + "*' -and $_.CommandLine -match '(" + noms + ")\\.py' } | % { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True, creationflags=0x08000000)

    subprocess.Popen([PYW, os.path.join(ATELIER, "volet", "panneau_resident.py")], close_fds=True, creationflags=0x00000008 | 0x08000000)
    subprocess.Popen([PYW, "-B", os.path.join(ATELIER, "volet", "enregistreur_video.py")], close_fds=True, creationflags=0x00000008 | 0x08000000)
    subprocess.Popen([PYW, os.path.join(ATELIER, "lanceur", "annonce_debut.py"), ch.get("accroche", "Salut Yado, c'est Marco."),
                      titre, ch.get("objectif", "")], close_fds=True, creationflags=0x00000008 | 0x08000000)
    subprocess.Popen([PYW, os.path.join(ATELIER, "lanceur", "conduire.py")], close_fds=True, creationflags=0x00000008 | 0x08000000)
    import threading
    threading.Thread(target=premier_plan, daemon=True).start()
    t = time.time()
    while not jeu_ouvert():
        if time.time() - t > 300: note("mode Marco : le jeu ne s'est pas ouvert en 5 min"); break
        time.sleep(3)
    while jeu_ouvert(): time.sleep(5)
    if os.path.exists(MODE_ACTIF):
        os.replace(MODE_ACTIF, os.path.join(ATELIER, "lanceur", time.strftime("MODE_ACTIF_retire_%Y%m%d_%H%M%S")))
    note("mode Marco : jeu fermé, MODE_ACTIF retiré (renommé)"); return 0
if __name__ == "__main__":
    sys.exit(main())
