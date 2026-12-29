# -*- coding: utf-8 -*-
'LA CARTE ET LE CHRONO DU JEU.'
import json, os, shutil, subprocess, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(os.environ.get("USERPROFILE", ""), "Saved Games", "ACE", "ui_storage.uistorage"); FAIT = os.path.join(ICI, "hud_place_2712.json"); OU = {"hud_trackmap": "46.5400vh", "hud_laptime": "67.4600vh"}; COTE = {"hud_trackmap": "80.7300vw"}
def _lire():
    ou = os.getcwd(); os.chdir(os.path.join(os.path.dirname(ICI), "outils")); sys.path.insert(0, os.getcwd())
    try: import decoder as D; return D.decode(F, "UIStorage")
    finally: os.chdir(ou)
def placer(remettre=False):
    if b"AssettoCorsaEVO.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq AssettoCorsaEVO.exe"], capture_output=True, creationflags=0x08000000).stdout: return "jeu ouvert, rien changé"
    if os.path.exists(FAIT) and not remettre: return "affichage déjà placé"
    m = _lire(); h = json.loads(m.storage["hudlayout"]); e = h["layouts"][h.get("lastLayout", "default")]["elements"]; dit = {}
    avant = json.load(open(FAIT, encoding="utf-8"))["avant"] if remettre else {}
    for k in ("hud_trackmap", "hud_laptime"):
        if k not in e: continue
        y0 = e[k]["y"]; assert y0.endswith("vh"); y1 = avant.get(k, y0) if remettre else OU[k]; e[k]["y"] = y1; dit[k] = (y0, y1)
        if k in COTE and not remettre: e[k]["x"] = COTE[k]
    if not dit: return "carte et chrono pas trouvés, rien changé"
    if not remettre and not os.path.exists(os.path.join(ICI, "ui_storage.avant_2712")): shutil.copy2(F, os.path.join(ICI, "ui_storage.avant_2712"))
    m.storage["hudlayout"] = json.dumps(h, ensure_ascii=False, separators=(",", ":")); open(F + ".part", "wb").write(m.SerializeToString()); os.replace(F + ".part", F)
    v = json.loads(_lire().storage["hudlayout"]); assert v == h
    if remettre: os.replace(FAIT, FAIT + time.strftime(".retire_%H%M%S"))
    else: json.dump({"le": time.strftime("%Y-%m-%d %H:%M:%S"), "avant": {k: a for k, (a, b) in dit.items()}, "apres": {k: b for k, (a, b) in dit.items()}}, open(FAIT, "w", encoding="utf-8"))
    return "affichage du jeu : %s" % dit
if __name__ == "__main__": print(placer("remettre" in sys.argv))
