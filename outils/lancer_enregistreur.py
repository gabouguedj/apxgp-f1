import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))

import subprocess, os, sys
PY = (_APX_ + '\\.venv\\Scripts\\pythonw.exe')
log = open((_APX_ + '\\seances\\enregistreur.log'), "a", encoding="utf-8")
p = subprocess.Popen(close_fds=True, stdin=subprocess.DEVNULL, args=[PY, "-u", (_APX_ + '\\coach\\enregistreur_seance.py')], cwd=(_APX_ + '\\coach'),
                     stdout=log, stderr=log, creationflags=0x00000008 | 0x00000200 | 0x00004000)
open((_APX_ + '\\seances\\enregistreur.pid'), "w").write(str(p.pid))
print("enregistreur lancé, pid", p.pid)
