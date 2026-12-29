'Voir CLAUDE.md.'

from __future__ import annotations

import logging
import os
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from app.modules.commun_windows import est_windows, processus_en_cours

journal = logging.getLogger("apxgp.sonny")

@dataclass
class ResultatPilote:
    ok: bool
    message: str

def noms_processus(jeu: dict) -> set[str]:
    """Les noms de programmes du jeu, en minuscules (ex. {'acs.exe'})."""
    return {n.lower() for n in jeu.get("processus", [])}

def jeu_tourne(jeu: dict, lister: Callable[[], set[str]] = processus_en_cours) -> bool:
    """True si au moins un des programmes du jeu est ouvert."""
    return bool(noms_processus(jeu) & lister())

def lancer_jeu(jeu: dict, ouvrir: Callable[[str], None] | None = None,
               demarrer: Callable[..., object] | None = None) -> ResultatPilote:
    """
    Démarre le jeu selon son « mode de lancement » (voir jeux.json).

    `ouvrir` et `demarrer` sont remplaçables dans les tests ; par défaut :
      ouvrir   = os.startfile        (pour l'adresse steam://)
      demarrer = subprocess.Popen     (pour un .exe)
    """
    lancement = jeu.get("lancement", {})
    mode = lancement.get("mode")

    if mode == "steam":
        steam_id = lancement.get("steam_id")
        if not steam_id:
            return ResultatPilote(False, "Numéro Steam manquant dans jeux.json")
        adresse = f"steam://rungameid/{steam_id}"
        ouvrir = ouvrir or getattr(os, "startfile", None)
        if ouvrir is None:
            return ResultatPilote(False, "Lancement Steam impossible hors Windows")
        try:
            ouvrir(adresse)
        except OSError as e:
            return ResultatPilote(False, f"Steam ne répond pas ({e})")
        journal.info("Jeu %s demandé à Steam : %s", jeu["id"], adresse)
        return ResultatPilote(True, "Demande envoyée à Steam")

    if mode == "exe":
        chemin = lancement.get("chemin_exe")
        if not chemin:
            return ResultatPilote(False, "Chemin du jeu manquant dans jeux.json")
        if est_windows() and not Path(chemin).exists():
            return ResultatPilote(False, f"Jeu introuvable : {chemin}")
        demarrer = demarrer or subprocess.Popen
        try:

            demarrer([chemin, *lancement.get("arguments", [])], cwd=str(Path(chemin).parent))
        except OSError as e:
            return ResultatPilote(False, f"Le jeu refuse de démarrer ({e})")
        journal.info("Jeu %s lancé directement : %s", jeu["id"], chemin)
        return ResultatPilote(True, "Jeu démarré")

    return ResultatPilote(False, f"Mode de lancement inconnu : {mode!r}")

def attendre_apparition(jeu: dict, delai_max_s: float, annulation: threading.Event | None = None,
                        intervalle_s: float = 1.0,
                        lister: Callable[[], set[str]] = processus_en_cours) -> ResultatPilote:
    """Attend (au plus `delai_max_s` s) qu'un des programmes du jeu apparaisse."""
    debut = time.monotonic()
    while time.monotonic() - debut < delai_max_s:
        if jeu_tourne(jeu, lister):
            duree = time.monotonic() - debut
            journal.info("Jeu %s détecté après %.1f s", jeu["id"], duree)
            return ResultatPilote(True, f"{jeu['nom']} est lancé")
        if annulation is not None and annulation.wait(intervalle_s):
            return ResultatPilote(False, "Lancement annulé")
        elif annulation is None:
            time.sleep(intervalle_s)
    return ResultatPilote(False, f"{jeu['nom']} n'a pas démarré en {delai_max_s:.0f} s")

def surveiller_jusqu_a_fermeture(jeu: dict, a_la_fermeture: Callable[[float], None],
                                 arret: threading.Event | None = None,
                                 intervalle_s: float = 3.0, grace_s: float = 10.0,
                                 lister: Callable[[], set[str]] = processus_en_cours) -> threading.Thread:
    """
    Lance une surveillance EN ARRIÈRE-PLAN (un « fil » séparé, appelé thread).
    Quand le jeu a disparu depuis `grace_s` secondes, on appelle
    a_la_fermeture(duree_session_en_secondes).

    Renvoie le thread, au cas où on voudrait l'attendre (utile en test).
    `arret` permet d'interrompre la surveillance (ex. on quitte le lanceur).
    """
    arret = arret or threading.Event()

    def boucle():
        debut = time.monotonic()
        disparu_depuis = None
        while not arret.is_set():
            if jeu_tourne(jeu, lister):
                disparu_depuis = None
            else:
                if disparu_depuis is None:
                    disparu_depuis = time.monotonic()
                elif time.monotonic() - disparu_depuis >= grace_s:
                    duree = disparu_depuis - debut
                    journal.info("Session %s terminée (%.0f s)", jeu["id"], duree)
                    try:
                        a_la_fermeture(duree)
                    except Exception:
                        journal.exception("Erreur dans le rappel de fin de session")
                    return
            arret.wait(intervalle_s)

    fil = threading.Thread(target=boucle, name=f"surveillance-{jeu['id']}", daemon=True)
    fil.start()
    return fil
