# -*- coding: utf-8 -*-
'SEC OU PLUIE ? Le lancement note le ciel de chaque séance ;'
import json, os, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); F = os.path.join(ICI, "METEO.json"); SEC = os.path.join(A, "circuits"); MOUILLE = os.path.join(A, "pluie", "circuits")
def lire():
    try: return json.load(open(F, encoding="utf-8"))
    except Exception: return []
def ciel(seance):
    """« RAIN », « CLEAR »… lu dans le fichier de la séance ; None si on ne peut pas le lire."""
    try: j = json.load(open(os.path.join(A, "lanceur", "seances", seance + ".seasondefinition.json"), encoding="utf-8"))
    except Exception: return None
    def cherche(o):
        if isinstance(o, dict):
            if isinstance(o.get("weather_type"), str): return o["weather_type"].rsplit("_", 1)[-1]
            o = list(o.values())
        if isinstance(o, list):
            for x in o:
                r = cherche(x)
                if r: return r
    return cherche(j)
def noter(seance):
    L = lire(); L.append({"t": round(time.time()), "le": time.strftime("%Y-%m-%d %H:%M:%S"), "seance": seance, "ciel": ciel(seance)}); json.dump(L[-300:], open(F + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=0); os.replace(F + ".part", F); return L[-1]["ciel"]
def pluie(t=None):
    t = t or time.time(); L = [x for x in lire() if x["t"] <= t and t - x["t"] < 6 * 3600]; return bool(L) and L[-1]["ciel"] == "RAIN"
def dossier(c, mouille):
    """Le dossier des repères d'un circuit ; celui du sec quand la pluie n'y est pas encore mesurée."""
    d = os.path.join(MOUILLE, c); return d if mouille and os.path.exists(os.path.join(d, "IDEAL_VIRAGES.json")) else os.path.join(SEC, c)
