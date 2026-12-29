# -*- coding: utf-8 -*-
'Réglages du coach , relus à CHAQUE phrase :'
import json, os
FICHIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reglages_coach.json")
DEFAUT = {"volume": 100, "bavardage": "normal",
          "sujets": {"trajectoires": True, "freinage": True, "gaz": True, "ers_drs": True, "chronos": True, "rappels": True}}

def lire():
    r = json.loads(json.dumps(DEFAUT))
    try:
        d = json.load(open(FICHIER, encoding="utf-8"))
        r["volume"] = max(0, min(100, int(d.get("volume", 100))))
        if d.get("bavardage") in ("discret", "normal", "bavard"): r["bavardage"] = d["bavardage"]
        for k in r["sujets"]:
            if k in d.get("sujets", {}): r["sujets"][k] = bool(d["sujets"][k])
    except Exception: pass
    return r

MIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mixage.json"); SONS = ("jeu", "marco", "voiture"); SON_DEFAUT = {"jeu": 1.0, "marco": .7, "voiture": .8}
def sons():
    try: d = json.load(open(MIX, encoding="utf-8")); return {k: max(0.0, min(1.0, float(d.get(k, SON_DEFAUT[k])))) for k in SONS}
    except Exception: return dict(SON_DEFAUT)
def son(cle, v=None):
    """Lit un curseur (0 à 1), ou l'écrit si v est donné. Relu à chaque phrase ; le volume du jeu suit en un quart de seconde (baisser_jeu.Gardien)."""
    d = sons()
    if v is not None:
        d[cle] = round(max(0.0, min(1.0, float(v))), 3); t = "%s.%d.part" % (MIX, os.getpid())
        with open(t, "w", encoding="utf-8") as f: json.dump(d, f)
        os.replace(t, MIX)
    return d[cle]
def force(v): return 0.0 if v < .015 else round(v * v, 4)
def base_jeu(): return force(son("jeu"))
def niveau_marco(): return force(son("marco"))
def volume_marco():
    'Voir CLAUDE.md.'
    return round(lire()["volume"] * niveau_marco())
POUR_LES_RAPPORTS = [False]
def niveau_jeu():
    """Ce qui reste du jeu, par rapport à SON curseur, pendant que Marco parle : 70 %, 45 % quand il annonce les rapports. Marco à zéro : le jeu ne bouge pas."""
    return 1.0 if not niveau_marco() else .45 if POUR_LES_RAPPORTS[0] else .7

VIRAGE = ("trajectoires", "freinage", "gaz")
def remarques(d, oui=None):
    'Voir CLAUDE.md.'
    S = d.setdefault("sujets", {})
    if oui is not None: S.update({k: bool(oui) for k in VIRAGE})
    return any(S.get(k, True) for k in VIRAGE)
def autorise(sujet, r=None):
    """Vrai si une phrase de ce sujet peut être dite (sujet inconnu : oui)."""
    r = r or lire()
    if r["bavardage"] == "discret" and sujet in ("rappels", "ers_drs"): return False
    return r["sujets"].get(sujet, True)
