# -*- coding: utf-8 -*-
'LE MENU DU JEU, APRÈS « QUITTER » :'
import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))
import ctypes as C, os, subprocess, sys, time
from ctypes import wintypes as W
D = os.environ.get("ACE_APXGP", (_APX_ + '\\apxgp')); SANS = 0x08000000; ICI = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(os.path.dirname(ICI), "lanceur", "journal.txt")
def note(t): open(L, "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + "menu : " + t + "\n")
def jeu(): return "AssettoCorsaEVO.exe" in subprocess.run(["tasklist", "/fi", "imagename eq AssettoCorsaEVO.exe", "/fo", "csv", "/nh"], capture_output=True, text=True, errors="replace", creationflags=SANS).stdout
def pids(): return {int(x) for x in subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ? { $_.CommandLine -like '*apxgp*main.py*' } | % { $_.ProcessId }"], capture_output=True, text=True, errors="replace", creationflags=SANS).stdout.split() if x.isdigit()}
def fenetre(P):
    U = C.windll.user32; out = []
    @C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def f(h, _):
        p = W.DWORD(); U.GetWindowThreadProcessId(h, C.byref(p))
        if p.value in P and U.IsWindowVisible(h) and U.GetWindowTextLengthW(h): out.append(h)
        return True
    U.EnumWindows(f, 0); return out[0] if out else None
def main():
    P = pids(); h = fenetre(P) if P else None
    if "voir" in sys.argv: print("jeu", jeu(), "apxgp", P, "fenêtre", h); return
    if jeu(): note("le jeu est encore ouvert : menu pas ouvert"); return
    if h: U = C.windll.user32; U.ShowWindow(h, 9 if U.IsIconic(h) else 5); U.SwitchToThisWindow(h, True); note("APXGP remis devant"); return
    subprocess.Popen([os.path.join(os.path.dirname(ICI), ".venv", "Scripts", "pythonw.exe"), os.path.join(D, "app", "main.py")], cwd=D, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x8 | 0x200); note("APXGP ouvert")
if __name__ == "__main__": main()
