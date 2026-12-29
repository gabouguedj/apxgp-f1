# -*- coding: utf-8 -*-
'APPUYER SUR « CONDUIRE » À SA PLACE .'
import ctypes as C, os, subprocess, sys, time
from ctypes import wintypes as W
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); sys.path[:0] = [os.path.join(A, "coach"), ICI]
BX, BY = .040, .1975
def note(x): open(os.path.join(ICI, "conduire.log"), "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + x + "\n")
def rouge(p): return p[0] > 40 and p[0] - p[1] > 10 and p[0] - p[2] > 10
def menu_visible(L, clair):
    """L : couleurs au bouton (2 points) et sur la barre (3 points) ; clair : part de points blancs là où est écrit CONDUIRE. Le bouton bat entre gris et rouge (vu en jeu, 23:45). Rend None, "gris" ou "rouge"."""
    b, r = L[:2], L[2:]
    if not all(max(p) < 40 and max(p) - min(p) < 8 for p in r) or not .05 < clair < .6: return None
    if all(rouge(p) for p in b): return "rouge"
    return "gris" if all(28 < max(p) < 80 and max(p) - min(p) < 40 for p in b) else None
def etat_menu():
    """Ce qu'on voit à la place du menu des stands (une fenêtre exclue des captures, comme notre écran de chargement, ne gêne pas)."""
    from PIL import ImageGrab
    U = C.windll.user32; sw, sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); im = ImageGrab.grab((0, int(sh * .18), sw, int(sh * .218))); t = im.crop((int(sw * .031), int(sh * .012), int(sw * .072), int(sh * .023))).convert("L").histogram()
    return menu_visible([im.getpixel((int(x * sw), int(y * sh) - int(sh * .18)))[:3] for x, y in ((.02, .188), (.02, .21), (.40, .188), (.60, .21), (.70, .19))], sum(t[170:]) / max(1, sum(t)))
def cliquer(repos=.25):
    U = C.windll.user32; sw, sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); U.SetCursorPos(int(BX * sw) - 3, int(BY * sh)); time.sleep(.04); U.SetCursorPos(int(BX * sw), int(BY * sh)); time.sleep(repos); U.mouse_event(2, 0, 0, 0, 0); time.sleep(.08); U.mouse_event(4, 0, 0, 0, 0); time.sleep(.12); U.SetCursorPos(sw // 2, sh - 2)
def en_piste():
    'Le volant est rendu :'
    from lecteur_telemetrie import lire_bloc; from structures_acevo import Graphiques, Physique; import nom_circuit as NC
    if not NC.bouge("en_piste", lire_bloc("Local\\acevo_pmf_physics", Physique)): return False
    g = lire_bloc("Local\\acevo_pmf_graphics", Graphiques); return bool(g and g.status == 2 and g.is_engine_running and g.session_state.phase_name.strip(b"\0") != b"Waiting_For_Start")
def chargement():
    k = C.windll.kernel32; k.OpenMutexW.restype = C.c_void_p; h = k.OpenMutexW(0x100000, False, "Atelier_ACE_ecran_chargement"); h and k.CloseHandle(C.c_void_p(h)); return bool(h)
def main():
    moi = os.path.join(ICI, "conduire_en_cours"); open(moi, "w").write(str(os.getpid()))
    from lecteur_telemetrie import lire_bloc; from structures_acevo import Graphiques, Physique; from PIL import ImageGrab
    U, K = C.windll.user32, C.windll.kernel32; C.windll.shcore.SetProcessDpiAwareness(2); U.GetForegroundWindow.restype = C.c_void_p; K.OpenProcess.restype = C.c_void_p
    def devant():
        d = W.DWORD(); U.GetWindowThreadProcessId(C.c_void_p(U.GetForegroundWindow()), C.byref(d)); h = K.OpenProcess(0x1000, False, d.value); b = C.create_unicode_buffer(400); n = W.DWORD(400); K.QueryFullProcessImageNameW(C.c_void_p(h), 0, b, C.byref(n)); K.CloseHandle(C.c_void_p(h)); return b.value.endswith("AssettoCorsaEVO.exe")
    def souris(): p = W.POINT(); U.GetCursorPos(C.byref(p)); return p.x, p.y
    def au_menu():
        g, p = lire_bloc("Local\\acevo_pmf_graphics", Graphiques), lire_bloc("Local\\acevo_pmf_physics", Physique)
        if not g or not p or g.status != 2 or not g.is_in_pit_box or p.speed_kmh > 1 or not devant(): return False
        return etat_menu()
    t0 = time.time(); depuis = None; pos = souris(); bouge = 0.0; essais = 0; roule = 0; vu_rouge = False
    while time.time() - t0 < 300 and essais < 2:
        time.sleep(.4); q = souris()
        try:
            if open(moi).read() != str(os.getpid()): return
        except OSError: pass
        if q != pos: pos = q; bouge = time.time()
        if chargement(): depuis = None; continue
        try: m = au_menu()
        except Exception as e: note("lecture : %r" % e); m = False
        if not m:
            depuis = None; vu_rouge = False; p = lire_bloc("Local\\acevo_pmf_physics", Physique)
            roule = roule + 1 if p and p.speed_kmh > 10 else 0
            if roule > 5: note("il roule : rien à faire"); return
            continue
        depuis = depuis or time.time(); vu_rouge = vu_rouge or m == "rouge"
        if time.time() - depuis < 2 or not vu_rouge and time.time() - depuis < 12 or time.time() - bouge < 1.5: continue
        essais += 1; note("menu des stands : clic sur CONDUIRE, essai %d" % essais); cliquer(); pos = souris(); time.sleep(2.5)
        if not au_menu(): note("parti : le menu a disparu"); return
        depuis = None; vu_rouge = False
    note("fin : %d essai(s), %.0f s" % (essais, time.time() - t0))
if __name__ == "__main__": main()
