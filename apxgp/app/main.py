"main.py — le point d'entrée d'APXGP ."

from __future__ import annotations

import argparse
import ctypes
import logging
import os
import sys
import threading
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from app.modules.commun_windows import dossier_donnees
from app.modules.api import ApiApxgp, configurer_journal

FICHIER_INTERFACE = RACINE / "app" / "ui" / "index.html"
COULEUR_FOND = "#05070D"

ICONE = RACINE / "app" / "ui" / "apxgp.ico"

def servir_sans_cache() -> None:
    'Voir CLAUDE.md.'
    try:
        import bottle
    except ImportError:
        return
    origine = bottle.static_file
    if getattr(origine, "sans_cache", False):
        return

    def static_file(*args, **kwargs):
        reponse = origine(*args, **kwargs)
        reponse.set_header("Cache-Control", "no-store, must-revalidate")
        return reponse

    static_file.sans_cache = True
    bottle.static_file = static_file

def ranger_ancien_cache(dossier: Path) -> None:
    """Une seule fois : met de côté (sans l'effacer) le cache rempli avant servir_sans_cache(). Les réglages (Local Storage) ne bougent pas."""
    temoin = dossier / "sans_cache_v1.txt"
    if temoin.exists():
        return
    journal = logging.getLogger("apxgp.main")
    rangement = dossier.parent / ("webview_ancien_cache_" + time.strftime("%Y%m%d_%H%M%S"))
    try:
        for nom in ("Cache", "Code Cache"):
            ancien = dossier / "EBWebView" / "Default" / nom
            if ancien.is_dir():
                rangement.mkdir(parents=True, exist_ok=True)
                ancien.rename(rangement / nom)
        dossier.mkdir(parents=True, exist_ok=True)
        temoin.write_text("ancien cache rangé dans " + str(rangement), encoding="utf-8")
        journal.info("Ancien cache de la page rangé dans %s", rangement)
    except OSError:
        journal.exception("Ancien cache pas rangé, nouvel essai au prochain démarrage")

def habiller_barre(fenetre) -> None:
    """Barre de titre de Windows 11 aux couleurs de LUMEN APEX (fond #05070D, texte et boutons clairs). Sans effet ailleurs."""
    try:
        poignee = fenetre.native.Handle.ToInt32()
        for attribut, valeur in ((20, 1), (35, 0x0D0705), (36, 0xFFF6F2), (34, 0x3A2A1E)):
            v = ctypes.c_int(valeur)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(poignee), attribut, ctypes.byref(v), 4)
    except Exception:
        logging.getLogger("apxgp.main").exception("Barre de titre laissée comme Windows la donne")

def garder_la_fermeture(fenetre, api) -> None:
    """
    Croix ou Alt+F4 : la page demande « Quitter APXGP ? ». On ferme sans demander si Windows s'éteint, si la page ne répond
    pas en 2 secondes, ou si on redemande à fermer pendant que la question est affichée. Jamais de fenêtre impossible à fermer.
    """
    def demander() -> None:
        reponse = []

        def poser() -> None:
            try:
                reponse.append(fenetre.evaluate_js("window.apxgp && window.apxgp.demanderQuitter ? window.apxgp.demanderQuitter() : 'absente'"))
            except Exception:
                reponse.append("erreur")

        fil = threading.Thread(target=poser, daemon=True)
        fil.start()
        fil.join(2.0)
        if not reponse or reponse[0] != "posee":
            api.quitter()

    def a_la_fermeture():
        if api._quitter_confirme or ctypes.windll.user32.GetSystemMetrics(0x2000):
            return None
        threading.Thread(target=demander, daemon=True).start()
        return False

    fenetre.events.closing += a_la_fermeture

def lire_arguments(arguments: list[str] | None = None) -> argparse.Namespace:
    analyseur = argparse.ArgumentParser(description="APXGP, le lanceur sim racing de Yado")
    analyseur.add_argument("--fenetre", action="store_true",
                           help="mode fenêtré de débogage (bordure + outils F12)")
    analyseur.add_argument("--demo", action="store_true",
                           help="mode démo : tout est simulé, rien n'est lancé")
    analyseur.add_argument("--page", choices=["competences", "histoire", "entrainements", "analyse", "coach", "carte"],
                           help="ouvre directement cet onglet de la page Carrière F1")
    return analyseur.parse_args(arguments)

def main(arguments: list[str] | None = None) -> int:
    options = lire_arguments(arguments)
    if options.demo:
        os.environ["APXGP_DEMO"] = "1"

    fichier_journal = configurer_journal(logging.DEBUG if options.fenetre else logging.INFO)
    journal = logging.getLogger("apxgp.main")
    journal.info("===== Démarrage d'APXGP (fenêtré : %s) =====", options.fenetre)

    if not FICHIER_INTERFACE.is_file():
        journal.error("Interface introuvable : %s", FICHIER_INTERFACE)
        print(f"Interface introuvable : {FICHIER_INTERFACE}")
        return 1

    try:
        import webview
    except ImportError:
        journal.error("pywebview n'est pas installé")
        print("pywebview n'est pas installé : lancer INSTALLER.bat")
        return 1

    api = ApiApxgp()
    servir_sans_cache()
    dossier_page = dossier_donnees() / "webview"
    ranger_ancien_cache(dossier_page)
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("APXGP.F1")
    except AttributeError:
        pass

    fenetre = webview.create_window(
        title="APXGP",
        url=str(FICHIER_INTERFACE),
        js_api=api,
        fullscreen=False, frameless=False,
        maximized=not options.fenetre,
        width=1600, height=900,
        min_size=(960, 540),
        background_color=COULEUR_FOND,
        text_select=False,
    )
    api._attacher_fenetre(fenetre)
    if hasattr(fenetre, "events"):
        fenetre.events.shown += lambda: habiller_barre(fenetre)
        garder_la_fermeture(fenetre, api)
        if options.page:
            fenetre.events.loaded += lambda: fenetre.evaluate_js("window.apxgp && window.apxgp.ouvrirPage && window.apxgp.ouvrirPage('%s')" % options.page)

    webview.start(
        debug=options.fenetre,
        private_mode=False,
        storage_path=str(dossier_page),
        icon=str(ICONE),
    )
    journal.info("===== Fermeture d'APXGP (journal : %s) =====", fichier_journal)
    return 0

def main_protege(arguments: list[str] | None = None) -> int:
    'Voir CLAUDE.md.'
    try:
        return main(arguments)
    except Exception:
        logging.getLogger("apxgp.main").exception("Erreur imprévue : APXGP s'arrête")
        raise

if __name__ == "__main__":
    sys.exit(main_protege())
