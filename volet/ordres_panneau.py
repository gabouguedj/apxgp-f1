# -*- coding: utf-8 -*-
'LE FIL ENTRE LE PANNEAU DE GAUCHE ET MARCO .'
import json, os, time
ICI = os.path.dirname(os.path.abspath(__file__)); ORDRE = os.path.join(ICI, "panneau_ordre.json"); ETAT = os.path.join(ICI, "panneau_etat.json"); VIEUX_S = 10.0
def _lire(p, d):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except Exception: return d
def _ecrire(p, x):
    t = "%s.%d.part" % (p, os.getpid())
    with open(t, "w", encoding="utf-8") as f: json.dump(x, f, ensure_ascii=False)
    for k in range(6):
        try: os.replace(t, p); return True
        except PermissionError: time.sleep(.01 * (k + 1))
    return False
def demander(phrase):
    L = _lire(ORDRE, []); L = L if isinstance(L, list) else []; n = max(int(time.time() * 1000), (L[-1]["n"] + 1) if L else 0)
    return n if _ecrire(ORDRE, (L + [{"n": n, "phrase": phrase, "t": time.time()}])[-8:]) else None
class Boite:
    """Côté enregistreur. Le fichier n'est relu que s'il a changé : une question au disque par tour de boucle, rien de plus."""
    def __init__(s): s.m = None; s.vu = 0
    def prendre(s):
        try: q = os.stat(ORDRE); m = (q.st_mtime_ns, q.st_size, q.st_ino)
        except OSError: return []
        if m == s.m: return []
        L = _lire(ORDRE, None)
        if not isinstance(L, list): return []
        s.m = m; out = [x for x in L if x["n"] > s.vu and time.time() - x["t"] < VIEUX_S]; s.vu = max([s.vu] + [x["n"] for x in L]); return [(x["n"], x["phrase"]) for x in out]
_dit = {}
def publier(**k):
    """N'écrit que si quelque chose a changé."""
    if all(q in _dit and _dit[q] == v for q, v in k.items()): return False
    n = {**_dit, **k}
    if not _ecrire(ETAT, {**n, "t": time.time()}): return False
    _dit.update(k); return True
def etat(): x = _lire(ETAT, {}); return x if isinstance(x, dict) else {}
