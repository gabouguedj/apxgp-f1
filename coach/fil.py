# -*- coding: utf-8 -*-
'Fil de discussion de Marco :'
import json, os, time
FIL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "volet", "fil.json")
def humeur_de(texte):
    if "!" in texte: return "content"
    if "?" in texte: return "surpris"
    return "concentre"
def ajouter(texte, humeur=None):
    try: L = json.load(open(FIL, encoding="utf-8"))
    except Exception: L = []
    L.append({"h": time.strftime("%H:%M"), "texte": texte, "humeur": humeur or humeur_de(texte)})
    try:
        with open(FIL + ".part", "w", encoding="utf-8") as o: json.dump(L[-30:], o, ensure_ascii=False)
        os.replace(FIL + ".part", FIL)
    except Exception: pass
def derniers(n=4):
    try: return json.load(open(FIL, encoding="utf-8"))[-n:]
    except Exception: return []
