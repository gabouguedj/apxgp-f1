# -*- coding: utf-8 -*-
"""CONTRÔLE AVANT DÉPART : tout ce qui doit être vrai avant d'ouvrir le jeu, en une phrase claire si quelque chose manque.
  python precontrole.py          une ligne de JSON {ok, texte, points}      (APXGP l'appelle avant chaque départ)
  python precontrole.py accepter  accepte la version du jeu installée en ce moment (à faire seulement après l'essai décrit dans CLAUDE.md, section 7)"""
import json, os, re, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); sys.path.insert(0, ICI); ACCEPTEE = os.path.join(ICI, "VERSION_ACCEPTEE.json")
def dossier_du_jeu():
    """Le dossier d'installation d'Assetto Corsa EVO, ou None."""
    import winreg
    try: sp = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"), "SteamPath")[0]
    except OSError: return None
    B = [sp]
    try: B += [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', open(os.path.join(sp, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="replace").read())]
    except OSError: pass
    for b in B:
        m = os.path.join(b, "steamapps", "appmanifest_3058630.acf")
        if os.path.exists(m):
            r = re.search(r'"installdir"\s+"([^"]+)"', open(m, encoding="utf-8", errors="replace").read()); d = os.path.join(b, "steamapps", "common", r.group(1) if r else "Assetto Corsa EVO")
            if os.path.isdir(d): return os.path.normpath(d)
    return None
def version():
    from lancer_chapitre import steam_exe, version_evo
    try: return version_evo(steam_exe()[1])
    except OSError: return None, None
def tout(jeu=True):
    from lancer_chapitre import BUILD_OK, VERSION_OK, jeu_ouvert
    P = []; pt = lambda nom, ok, dit: P.append({"nom": nom, "ok": bool(ok), "dit": dit})
    d = dossier_du_jeu(); pt("jeu", d, d or "Assetto Corsa EVO n'est pas installé par Steam sur cet ordinateur.")
    b, v = version(); ac = {}
    try: ac = json.load(open(ACCEPTEE, encoding="utf-8"))
    except Exception: pass
    if v is None: pt("version", False, "Version du jeu inconnue : lance une fois Assetto Corsa EVO jusqu'au menu, puis ferme-le.")
    else: pt("version", (b, v) == (BUILD_OK, VERSION_OK) or [b, v] == ac.get("version"), "version %s (build %s)" % (v, b) if (b, v) == (BUILD_OK, VERSION_OK) or [b, v] == ac.get("version") else "Le jeu est en version %s (build %s). APXGP a été essayé avec la %s (build %s) : voir CLAUDE.md, section 7." % (v, b, VERSION_OK, BUILD_OK))
    e = bool(d) and os.path.exists(os.path.join(d, "version.dll")); pt("evoforge", e, "module EvoForge en place" if e else "EvoForge n'est pas installé dans le jeu : installe-le depuis evoforge.fr et ouvre-le une fois.")
    x = os.path.exists(os.path.join(A, "outils", "acevo_descripteurs.pb")); pt("plans", x, "plans du jeu extraits" if x else "Les plans du jeu ne sont pas extraits : relance INSTALLER.bat.")
    try: import identite; identite.lire(); pt("joueur", True, "identité du joueur trouvée")
    except Exception as q: pt("joueur", False, str(q))
    if jeu:
        o = jeu_ouvert(); pt("ferme", not o, "jeu fermé" if not o else "Le jeu est déjà ouvert : ferme-le, puis relance d'ici.")
    m = [p["dit"] for p in P if not p["ok"]]; return {"ok": not m, "texte": m[0] if m else "Tout est prêt", "points": P}
if __name__ == "__main__":
    if "accepter" in sys.argv:
        b, v = version()
        if not v: print(json.dumps({"ok": False, "texte": "version du jeu inconnue"}, ensure_ascii=False)); sys.exit(1)
        json.dump({"version": [b, v], "le": time.strftime("%Y-%m-%d %H:%M")}, open(ACCEPTEE, "w", encoding="utf-8")); print(json.dumps({"ok": True, "texte": "version %s (build %s) acceptée" % (v, b)}, ensure_ascii=False)); sys.exit(0)
    r = tout(); print(json.dumps(r, ensure_ascii=False)); sys.exit(0 if r["ok"] else 1)
