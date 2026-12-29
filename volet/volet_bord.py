# -*- coding: utf-8 -*-
"Bord gauche de l'écran :"
import ctypes, os, subprocess, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); MODE_ACTIF = os.path.join(os.path.dirname(ICI), "MODE_ACTIF")
PYW = os.path.join(os.path.dirname(ICI), ".venv", "Scripts", "pythonw.exe")
class PT(ctypes.Structure): _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
def main():
    minutes = float(sys.argv[sys.argv.index("--minutes") + 1]) if "--minutes" in sys.argv else 300
    if not ctypes.windll.kernel32.CreateMutexW(None, False, "Atelier_ACE_volet_bord") or ctypes.windll.kernel32.GetLastError() == 183: return
    t0 = time.time(); ouvert = None; colle = 0.0; vu_jeu = time.time(); dernier_test = 0
    while time.time() - t0 < minutes * 60:
        if time.time() - dernier_test > 10:
            dernier_test = time.time()
            r = subprocess.run(["tasklist", "/fi", "imagename eq AssettoCorsaEVO.exe", "/fo", "csv", "/nh"], capture_output=True, text=True, creationflags=0x08000000)
            if "AssettoCorsaEVO.exe" in r.stdout: vu_jeu = time.time()
        if time.time() - vu_jeu > 180: break
        pt = PT(); ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        if ouvert is not None and ouvert.poll() is not None: ouvert = None
        if pt.x <= 1 and ouvert is None:
            colle = colle or time.time()
            if time.time() - colle > 0.25:
                ouvert = subprocess.Popen([PYW, os.path.join(ICI, "volet.py"), "--survol"], creationflags=0x08000000)
        else: colle = 0.0
        time.sleep(0.08)
if __name__ == "__main__":
    main()
