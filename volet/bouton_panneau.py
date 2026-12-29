# -*- coding: utf-8 -*-
'BOUTON DE LA JANTE -> PANNEAU DE GAUCHE .'
import ctypes as C, json, os, sys, time
from ctypes import wintypes as W
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
REGLAGE = os.path.join(ICI, "bouton_panneau.json"); EVENEMENT = "Local\\ACE_panneau_montrer"
DEFAUT = {"bouton": None, "anti_rebond_s": 0.4, "lecture_ms": 15}
JEU = "AssettoCorsaEVO.exe"
def reglage():
    try: r = json.load(open(REGLAGE, encoding="utf-8"))
    except Exception: r = {}
    return {**DEFAUT, **r}
class PE(C.Structure): _fields_ = [("dwSize", W.DWORD), ("cntUsage", W.DWORD), ("pid", W.DWORD), ("heap", C.c_size_t), ("mod", W.DWORD), ("threads", W.DWORD), ("parent", W.DWORD), ("prio", C.c_long), ("flags", W.DWORD), ("exe", C.c_wchar * 260)]
def jeu_ouvert():
    """Le jeu tourne-t-il ? Liste des processus en memoire, sans lancer tasklist."""
    try: ou = os.path.join(A, "coach"); ou in sys.path or sys.path.append(ou); import jeu_vivant; return jeu_vivant.ouvert()
    except Exception: pass
    k = C.WinDLL("kernel32"); k.CreateToolhelp32Snapshot.restype = C.c_void_p
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [C.c_void_p, C.POINTER(PE)]; k.CloseHandle.argtypes = [C.c_void_p]
    s = k.CreateToolhelp32Snapshot(2, 0)
    if not s or s == C.c_void_p(-1).value: return True
    try:
        p = PE(); p.dwSize = C.sizeof(PE); ok = k.Process32FirstW(s, C.byref(p))
        while ok:
            if p.exe.lower() == JEU.lower(): return True
            ok = k.Process32NextW(s, C.byref(p))
        return False
    finally: k.CloseHandle(s)
def montrer():
    """Demande au panneau de sortir. Faux si panneau_resident.py ne tourne pas."""
    k = C.WinDLL("kernel32"); k.OpenEventW.restype = C.c_void_p; k.OpenEventW.argtypes = [W.DWORD, W.BOOL, W.LPCWSTR]
    k.SetEvent.argtypes = k.CloseHandle.argtypes = [C.c_void_p]
    h = k.OpenEventW(2, False, EVENEMENT)
    if not h: return False
    try: return bool(k.SetEvent(h))
    finally: k.CloseHandle(h)
class Front:
    """Vrai une seule fois par appui : front montant, puis silence pendant l'anti-rebond."""
    def __init__(s): s.avant = True; s.dernier = -9e9
    def lire(s, presse, t, repos):
        neuf = presse and not s.avant and t - s.dernier >= repos; s.avant = presse
        if neuf: s.dernier = t
        return neuf
def numeros(b):
    'Un numero, ou une liste de numeros -> numeros valables.'
    return [x for x in (b if isinstance(b, list) else [b]) if isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 128]
def main():
    if "--montrer" in sys.argv: print("panneau demandé" if montrer() else "panneau_resident.py ne tourne pas"); return
    k = C.WinDLL("kernel32", use_last_error=True); k.CreateMutexW.restype = C.c_void_p
    m = k.CreateMutexW(None, False, "Atelier_ACE_bouton_panneau")
    if not m or C.get_last_error() == 183: return
    sys.path.insert(0, os.path.join(A, "outils")); import reconnaitre_boutons as RB
    r = reglage(); d = None; f = Front(); vu = time.time(); t_reg = t_jeu = t_ouv = 0.0; muet = 0
    while True:
        t = time.time()
        if t - t_jeu > 10:
            t_jeu = t
            if jeu_ouvert(): vu = t
            elif t - vu > 180: return
        if t - t_reg > 2:
            t_reg = t; n = reglage()
            if n["bouton"] != r["bouton"]: f = Front()
            r = n
        bs = numeros(r["bouton"])
        if not bs: time.sleep(1); continue
        if d is None:
            if t - t_ouv < 10: time.sleep(0.5); continue
            t_ouv = t
            try:
                o, L = RB.ouvrir(); g = next((g for n, g in L if "simagic" in n.lower() or "alpha" in n.lower()), None)
                if g is None: continue
                d, _ = RB.appareil(o, g); RB.preparer(d); f = Front(); muet = 0
            except (Exception, SystemExit): d = None; continue
        e = RB.etat(d)
        if e is None:
            muet += 1
            if muet > 200: d = None
            time.sleep(0.05); continue
        muet = 0
        if f.lire(any(e[b] & 128 for b in bs), time.monotonic(), r["anti_rebond_s"]): montrer()
        time.sleep(max(5, r["lecture_ms"]) / 1000)
if __name__ == "__main__": main()
