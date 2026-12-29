# -*- coding: utf-8 -*-
"LE JEU TOURNE-T-IL ? Une réponse qui ne coûte rien, pour tous nos programmes pendant qu'il roule."
import ctypes as C, sys, threading, time
JEU = "AssettoCorsaEVO.exe"; CHERCHE_S = 1.0
_v = threading.Lock(); _S = {"h": None, "t": -1e9, "mode": None}
if sys.platform == "win32":
    from ctypes import wintypes as W
    class ENTREE(C.Structure): _fields_ = [("dwSize", W.DWORD), ("cntUsage", W.DWORD), ("pid", W.DWORD), ("tas", C.c_size_t), ("module", W.DWORD), ("fils", W.DWORD), ("parent", W.DWORD), ("prio", C.c_long), ("drapeaux", W.DWORD), ("nom", C.c_wchar * 260)]
    K = C.WinDLL("kernel32", use_last_error=True); K.CreateToolhelp32Snapshot.restype = C.c_void_p; K.CreateToolhelp32Snapshot.argtypes = [W.DWORD, W.DWORD]; K.Process32FirstW.argtypes = K.Process32NextW.argtypes = [C.c_void_p, C.c_void_p]
    K.OpenProcess.restype = C.c_void_p; K.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]; K.CloseHandle.argtypes = [C.c_void_p]; K.WaitForSingleObject.argtypes = [C.c_void_p, W.DWORD]; K.GetExitCodeProcess.argtypes = [C.c_void_p, C.c_void_p]
    def numeros(nom=JEU):
        """Les numéros des programmes qui portent ce nom, lus directement dans Windows."""
        s = K.CreateToolhelp32Snapshot(2, 0); out = []
        if not s or s == C.c_void_p(-1).value: return out
        try:
            e = ENTREE(); e.dwSize = C.sizeof(e); ok = K.Process32FirstW(s, C.byref(e))
            while ok:
                if e.nom.lower() == nom.lower(): out.append(e.pid)
                ok = K.Process32NextW(s, C.byref(e))
        finally: K.CloseHandle(s)
        return out
    def _vit():
        if not _S["h"]: return False
        if _S["mode"] == "attendre": v = K.WaitForSingleObject(_S["h"], 0) == 0x102
        else: c = W.DWORD(); v = bool(K.GetExitCodeProcess(_S["h"], C.byref(c))) and c.value == 259
        if not v: K.CloseHandle(_S["h"]); _S["h"] = None
        return v
    def ouvert():
        with _v:
            if _vit(): return True
            t = time.monotonic()
            if t - _S["t"] < CHERCHE_S: return _S.get("rep", False)
            _S["t"] = t; L = numeros(); _S["rep"] = bool(L)
            for p in L:
                for droit, mode in ((0x100000, "attendre"), (0x1000, "lire")):
                    h = K.OpenProcess(droit, False, p)
                    if h:
                        _S.update(h=h, mode=mode)
                        if _vit(): return True
            return bool(L)
else:
    def numeros(nom=JEU): return []
    def ouvert(): return False
if __name__ == "__main__":
    t = time.perf_counter(); r = ouvert(); a = time.perf_counter() - t; t = time.perf_counter(); [ouvert() for _ in range(1000)]; print("jeu ouvert :", r, "| liste %.2f ms, ensuite %.4f ms" % (a * 1000, time.perf_counter() - t))
