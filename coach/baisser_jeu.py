# -*- coding: utf-8 -*-
'Pendant que Marco parle, le son du JEU baisse un peu, puis revient .'
import json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); ETAT = os.path.join(ICI, "baisse_en_cours.json"); JEU = "AssettoCorsaEVO.exe"; MODE_ACTIF = os.path.join(os.path.dirname(ICI), "MODE_ACTIF")
import ctypes as C
def _interfaces():
    import comtypes
    from comtypes import GUID, COMMETHOD, HRESULT, IUnknown
    from ctypes import POINTER as Pt, c_float, c_uint32 as U4, c_int, c_void_p, c_wchar_p
    class Volume(IUnknown):
        _iid_ = GUID("{87CE5498-68D6-44E5-9215-6DA47EF883D8}")
        _methods_ = [COMMETHOD([], HRESULT, "SetMasterVolume", (["in"], c_float, "v"), (["in"], c_void_p, "c")), COMMETHOD([], HRESULT, "GetMasterVolume", (["out"], Pt(c_float), "v"))]
    class Controle2(IUnknown):
        _iid_ = GUID("{BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D}")
        _methods_ = [COMMETHOD([], HRESULT, "GetState", (["out"], Pt(c_int), "s"))] + [COMMETHOD([], HRESULT, "x%d" % i, (["in"], c_void_p, "a"), (["in"], c_void_p, "b")) for i in range(8)] + \
                    [COMMETHOD([], HRESULT, "y1", (["in"], c_void_p, "a")), COMMETHOD([], HRESULT, "y2", (["in"], c_void_p, "a")), COMMETHOD([], HRESULT, "GetProcessId", (["out"], Pt(U4), "p"))]
    class Enumerateur(IUnknown):
        _iid_ = GUID("{E2F5BB11-0570-40CA-ACDD-3AA01277DEE8}")
        _methods_ = [COMMETHOD([], HRESULT, "GetCount", (["out"], Pt(c_int), "n")), COMMETHOD([], HRESULT, "GetSession", (["in"], c_int, "i"), (["out"], Pt(Pt(IUnknown)), "s"))]
    class Gestion2(IUnknown):
        _iid_ = GUID("{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}")
        _methods_ = [COMMETHOD([], HRESULT, "z1", (["in"], c_void_p, "a"), (["in"], U4, "b"), (["in"], c_void_p, "c")), COMMETHOD([], HRESULT, "z2", (["in"], c_void_p, "a"), (["in"], U4, "b"), (["in"], c_void_p, "c")), COMMETHOD([], HRESULT, "GetSessionEnumerator", (["out"], Pt(Pt(Enumerateur)), "e"))]
    class Sortie(IUnknown):
        _iid_ = GUID("{D666063F-1587-4E43-81F1-B948E807363F}")
        _methods_ = [COMMETHOD([], HRESULT, "Activate", (["in"], Pt(GUID), "iid"), (["in"], U4, "ctx"), (["in"], c_void_p, "p"), (["out"], Pt(Pt(IUnknown)), "o"))]
    class Liste(IUnknown):
        _iid_ = GUID("{0BD7A1BE-7A1A-44DB-8397-CC5392387B5E}")
        _methods_ = [COMMETHOD([], HRESULT, "GetCount", (["out"], Pt(U4), "n")), COMMETHOD([], HRESULT, "Item", (["in"], U4, "i"), (["out"], Pt(Pt(Sortie)), "d"))]
    class Sorties(IUnknown):
        _iid_ = GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
        _methods_ = [COMMETHOD([], HRESULT, "EnumAudioEndpoints", (["in"], c_int, "f"), (["in"], U4, "m"), (["out"], Pt(Pt(Liste)), "d")), COMMETHOD([], HRESULT, "GetDefaultAudioEndpoint", (["in"], c_int, "f"), (["in"], c_int, "r"), (["out"], Pt(Pt(Sortie)), "d"))]
    return comtypes, GUID, Volume, Controle2, Gestion2, Sorties
_I = [None]
def nom_processus(pid):
    k = C.WinDLL("kernel32"); k.OpenProcess.restype = C.c_void_p; k.CloseHandle.argtypes = [C.c_void_p]; k.QueryFullProcessImageNameW.argtypes = [C.c_void_p, C.c_uint32, C.c_wchar_p, C.c_void_p]
    h = k.OpenProcess(0x1000, False, pid)
    if not h: return ""
    b = C.create_unicode_buffer(600); n = C.c_uint32(600); ok = k.QueryFullProcessImageNameW(h, 0, b, C.byref(n)); k.CloseHandle(h); return os.path.basename(b.value) if ok else ""
def volumes():
    """[(programme, pid, objet volume, numero de sortie, sortie par defaut ?)] sur TOUTES les sorties audio actives (le jeu peut sortir ailleurs que la voix)."""
    if _I[0] is None: _I[0] = _interfaces()
    ct, GUID, Volume, Controle2, Gestion2, Sorties = _I[0]; ct.CoInitialize()
    en = ct.CoCreateInstance(GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}"), Sorties, ct.CLSCTX_ALL); l = en.EnumAudioEndpoints(0, 1); out = []
    for k in range(l.GetCount()):
        try: e = l.Item(k).Activate(C.byref(Gestion2._iid_), ct.CLSCTX_ALL, None).QueryInterface(Gestion2).GetSessionEnumerator()
        except Exception: continue
        for i in range(e.GetCount()):
            try: s = e.GetSession(i); pid = s.QueryInterface(Controle2).GetProcessId(); out.append((nom_processus(pid), pid, s.QueryInterface(Volume), k))
            except Exception: pass
    return out
def du_jeu(): return [v for n, _, v, _k in volumes() if n.lower() == JEU.lower()]
def reparer():
    """Un volume baisse reste d'un plantage : on le remet."""
    if not os.path.exists(ETAT): return
    try:
        o = json.load(open(ETAT, encoding="utf-8")); L = du_jeu()
        if not L: return
        for v, x in zip(L, o["volumes"]): v.SetMasterVolume(x, None)
        os.replace(ETAT, ETAT + ".fait")
    except Exception as e: print("baisse du jeu : pas remise", repr(e), flush=True)
class _Ouvrier:
    """Un seul fil s'occupe du volume, pour ne JAMAIS retarder la voix : baisser() et remettre() rendent la main tout de suite."""
    def __init__(self):
        import queue, threading
        self.base = None; self.q = queue.Queue(); self.L = []; self.o = []; self.bas = False; self.vu = 0.0; self.t_libre = None; threading.Thread(target=self._boucle, daemon=True).start()
    def _boucle(self):
        while True:
            quoi, k, fait = self.q.get()
            try:
                if quoi == "bas" and not self.bas: self._bas(k)
                elif quoi == "haut" and self.bas and self.q.empty(): self._haut()
                elif quoi == "base": self._base(k)
                elif quoi == "libre": self._libre()
            except Exception as e: self.L = []; print("baisse du jeu :", quoi, repr(e), flush=True)
            fait.set()
    def _bas(self, k):
        if not self.L or time.time() - self.vu > 20: reparer(); self.L = du_jeu(); self.vu = time.time()
        if not self.L: return
        self.o = [round(v.GetMasterVolume(), 4) if self.base is None else self.base for v in self.L]
        with open(ETAT, "w", encoding="utf-8") as f: json.dump({"volumes": self.o, "quand": time.time()}, f)
        self.bas = True
        for f in (0.66, 0.33, 0.0): self._mettre(k + (1 - k) * f); time.sleep(0.015)
        self.k = k
    def _base(self, k):
        'Voir CLAUDE.md.'
        self.base = k; self.t_libre = 0.0
        if self.bas: self.o = [k] * len(self.L); self._mettre(self.k); return
        if not self.L or time.time() - self.vu > 8: reparer(); self.L = du_jeu(); self.vu = time.time()
        for v in self.L:
            if abs(v.GetMasterVolume() - k) > .004: v.SetMasterVolume(k, None)
    def _libre(self):
        'Voir CLAUDE.md.'
        if self.bas: return
        self.base = None; L = du_jeu()
        if not L: self.t_libre = None; self.L = []; return
        if self.t_libre is None: self.t_libre = time.time()
        if time.time() - self.t_libre < 30:
            for v in L:
                if abs(v.GetMasterVolume() - 1.0) > .004: v.SetMasterVolume(1.0, None)
    def _haut(self):
        for f in (0.34, 0.67, 1.0): self._mettre(self.k + (1 - self.k) * f); time.sleep(0.04)
        self.bas = False; os.replace(ETAT, ETAT + ".fait")
    def _mettre(self, c):
        for v, x in zip(self.L, self.o): v.SetMasterVolume(x * c, None)
_o = [None]
class Gardien:
    "Dans l'enregistreur seulement :"
    def __init__(self):
        import threading; threading.Thread(target=self._boucle, daemon=True).start()
    def _boucle(self):
        import reglages, threading; der = None; t0 = 0.0
        while True:
            try:
                if not os.path.exists(MODE_ACTIF):
                    der = None; _o[0] = _o[0] or _Ouvrier(); _o[0].q.put(("libre", 0, threading.Event())); time.sleep(3); continue
                k = reglages.base_jeu()
                if k != der or time.time() - t0 > 6: der = k; t0 = time.time(); _o[0] = _o[0] or _Ouvrier(); _o[0].q.put(("base", k, threading.Event()))
            except Exception as e: print("curseur du jeu :", repr(e), flush=True); time.sleep(5)
            time.sleep(.25)
class Baisse:
    """with Baisse(0.45): Marco parle. Ne bloque pas."""
    def __init__(self, k=0.45): self.k = k
    def _dire(self, quoi, attendre=0):
        import threading
        if self.k >= 0.99: return
        if _o[0] is None: _o[0] = _Ouvrier()
        e = threading.Event(); _o[0].q.put((quoi, self.k, e))
        if attendre: e.wait(attendre)
    def __enter__(self): self._dire("bas"); return self
    def __exit__(self, *a): self._dire("haut", 1.0 if sys.argv and "volet" in os.path.basename(sys.argv[0]) else 0); return False
if __name__ == "__main__":
    t = time.time(); L = volumes(); print("lu en %.0f ms" % ((time.time() - t) * 1000))
    for n, p, v, k in L: print("sortie", k, n or "?", p, round(v.GetMasterVolume(), 3))
