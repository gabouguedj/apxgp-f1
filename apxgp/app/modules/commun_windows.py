"commun_windows.py — petits outils partagés par les modules de l'équipe APXGP."

from __future__ import annotations

import os
import platform
import subprocess
from pathlib import Path

def est_windows() -> bool:
    'Renvoie True si le programme tourne sous Windows .'
    return platform.system() == "Windows"

def dossier_donnees() -> Path:
    'Renvoie le dossier où APXGP range ses fichiers personnels.'
    force = os.environ.get("APXGP_F1_DOSSIER")
    if force:
        dossier = Path(force)
    elif os.environ.get("APPDATA"):
        dossier = Path(os.environ["APPDATA"]) / "APXGP_F1"
    else:
        dossier = Path.home() / ".apxgp"
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier

def _drapeaux_sans_fenetre() -> int:
    """Sous Windows, renvoie le drapeau « ne pas ouvrir de console ». Ailleurs : 0."""

    return getattr(subprocess, "CREATE_NO_WINDOW", 0)

def executer_powershell(script: str, delai_max_s: float = 30.0) -> tuple[int, str, str]:
    """
    Exécute un petit script PowerShell et renvoie (code_retour, sortie, erreurs).

    - code_retour = 0 veut dire « tout s'est bien passé ».
    - On force la sortie en UTF-8 pour que les accents arrivent intacts.
    - Si PowerShell met plus de `delai_max_s` secondes, on abandonne (code 124).
    """
    entete = "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
    commande = [
        "powershell.exe",
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy", "Bypass",
        "-Command", entete + script,
    ]
    try:
        resultat = subprocess.run(
            commande,
            capture_output=True,
            timeout=delai_max_s,
            creationflags=_drapeaux_sans_fenetre(),
        )
    except subprocess.TimeoutExpired:
        return 124, "", f"PowerShell n'a pas répondu en {delai_max_s:.0f} s"
    except FileNotFoundError:
        return 127, "", "powershell.exe introuvable"

    sortie = resultat.stdout.decode("utf-8-sig", errors="replace").strip()
    erreurs = resultat.stderr.decode("utf-8-sig", errors="replace").strip()
    return resultat.returncode, sortie, erreurs

def processus_en_cours() -> set[str]:
    "Renvoie l'ensemble des noms de programmes qui tournent, EN MINUSCULES"
    try:
        import psutil

        noms = set()
        for p in psutil.process_iter(["name"]):
            nom = p.info.get("name")
            if nom:
                noms.add(nom.lower())
        return noms
    except ImportError:
        pass

    if not est_windows():
        return set()

    try:
        resultat = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True, timeout=15,
            creationflags=_drapeaux_sans_fenetre(),
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return set()
    texte = resultat.stdout.decode("mbcs" if est_windows() else "utf-8", errors="replace")
    noms = set()
    for ligne in texte.splitlines():
        if ligne.startswith('"'):
            noms.add(ligne.split('","')[0].strip('"').lower())
    return noms
