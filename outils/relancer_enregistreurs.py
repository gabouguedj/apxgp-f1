import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))

import subprocess, json, os, sys, time
PY = (_APX_ + '\\.venv\\Scripts\\python.exe'); PYW = (_APX_ + '\\.venv\\Scripts\\pythonw.exe')
e = subprocess.run([PY, (_APX_ + '\\outils\\etat_piste.py')], capture_output=True, text=True, creationflags=0x08000000).stdout.strip()
try: d = json.loads(e)
except Exception: d = {}
if d.get("jeu") and d.get("status") == 2 and d.get("speed_kmh", 0) > 3: print("il roule :", e); sys.exit(1)
q = "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ? { $_.CommandLine -like '*enregistreur_seance.py*' -or $_.CommandLine -like '*enregistreur_ia.py*' } | % { $_.ProcessId }"
pids = subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True, creationflags=0x08000000).stdout.split()
print("arrêtés :", pids, "| état :", e)
for p in pids: subprocess.run(["taskkill", "/F", "/PID", p], capture_output=True, creationflags=0x08000000)
time.sleep(1)
print(subprocess.run([PY, (_APX_ + '\\outils\\lancer_enregistreur.py')], capture_output=True, text=True, creationflags=0x08000000).stdout.strip())
log = open((_APX_ + '\\coach\\enregistrements_ia\\enregistreur_ia.log'), "a", encoding="utf-8")
p = subprocess.Popen([PYW, (_APX_ + '\\coach\\enregistreur_ia.py'), "--minutes", "240"], cwd=(_APX_ + '\\coach'), close_fds=True,
                     stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=0x00000008 | 0x00000200 | 0x00004000)
print("enregistreur IA lancé, pid", p.pid)
