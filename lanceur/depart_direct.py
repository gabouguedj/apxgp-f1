import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))

import os, sys, shutil, time, datetime, json, subprocess
nom = sys.argv[1]
SG = os.path.join(os.environ["USERPROFILE"], "Saved Games", "ACE")
SRC = os.path.join((_APX_ + '\\lanceur\\seances'), nom + ".seasondefinition")
J = (_APX_ + '\\lanceur\\journal.txt')
def log(t):
    open(J, "a", encoding="utf-8").write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S ") + "départ direct : " + t + "\n"); print(t)
r = subprocess.run(["tasklist", "/fi", "imagename eq AssettoCorsaEVO.exe", "/fo", "csv", "/nh"], capture_output=True, text=True, creationflags=0x08000000)
if "AssettoCorsaEVO.exe" in r.stdout: log("REFUS, le jeu est ouvert"); sys.exit(1)
if not os.path.exists(SRC): log("REFUS, séance introuvable " + SRC); sys.exit(1)
ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
gar = os.path.join((_APX_ + '\\_retires\\last_season'), ts); os.makedirs(gar)
for ext in ("", ".json"):
    d = os.path.join(SG, "last_season.seasondefinition" + ext)
    if os.path.exists(d): shutil.copy2(d, gar)
    if os.path.exists(SRC + ext): shutil.copyfile(SRC + ext, d)
log(f"séance {nom} posée comme last_season (copie de l'ancienne : {gar})")
open(os.path.join(SG, "evoforge-direct.arm"), "w").write(json.dumps({"by": "atelier_ace", "at": int(time.time()), "seance": nom}))
log("départ direct d'EvoForge armé ; lancement par Steam")
os.startfile("steam://rungameid/3058630")
