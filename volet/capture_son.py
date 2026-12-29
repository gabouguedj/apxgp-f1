# -*- coding: utf-8 -*-
"TOUT ce qu'on entend :"
import ctypes as C, os, sys, threading, time
import numpy as np
SR = 48000; RETARD = 0.20; TOUR = SR * 8
def _i():
    import comtypes
    from comtypes import GUID, COMMETHOD as M, HRESULT as H, IUnknown
    from ctypes import POINTER as P, c_uint32 as U, c_uint64 as U8, c_int64 as I8, c_int as I, c_void_p as V, c_wchar_p as W
    class Client(IUnknown):
        _iid_ = GUID("{1CB9AD4C-DBFA-4C32-B178-C2F568A703B2}")
        _methods_ = [M([], H, "Initialize", (["in"], I, "m"), (["in"], U, "f"), (["in"], I8, "b"), (["in"], I8, "p"), (["in"], V, "w"), (["in"], V, "g")), M([], H, "GetBufferSize", (["out"], P(U), "n")), M([], H, "GetStreamLatency", (["out"], P(I8), "n")), M([], H, "GetCurrentPadding", (["out"], P(U), "n")),
                     M([], H, "IsFormatSupported", (["in"], I, "m"), (["in"], V, "a"), (["in"], V, "b")), M([], H, "GetMixFormat", (["out"], P(V), "w")), M([], H, "GetDevicePeriod", (["out"], P(I8), "a"), (["out"], P(I8), "b")), M([], H, "Start"), M([], H, "Stop"), M([], H, "Reset"), M([], H, "SetEventHandle", (["in"], V, "h")), M([], H, "GetService", (["in"], P(GUID), "i"), (["out"], P(P(IUnknown)), "o"))]
    class Lecture(IUnknown):
        _iid_ = GUID("{C8ADBD64-E71E-48A0-A4DE-185C395CD317}")
        _methods_ = [M([], H, "GetBuffer", (["out"], P(V), "d"), (["out"], P(U), "n"), (["out"], P(U), "f"), (["out"], P(U8), "p"), (["out"], P(U8), "q")), M([], H, "ReleaseBuffer", (["in"], U, "n")), M([], H, "GetNextPacketSize", (["out"], P(U), "n"))]
    class Appareil(IUnknown):
        _iid_ = GUID("{D666063F-1587-4E43-81F1-B948E807363F}")
        _methods_ = [M([], H, "Activate", (["in"], P(GUID), "iid"), (["in"], U, "ctx"), (["in"], V, "p"), (["out"], P(P(IUnknown)), "o")), M([], H, "OpenPropertyStore", (["in"], U, "a"), (["in"], V, "p")), M([], H, "GetId", (["out"], P(W), "s"))]
    class Liste(IUnknown):
        _iid_ = GUID("{0BD7A1BE-7A1A-44DB-8397-CC5392387B5E}")
        _methods_ = [M([], H, "GetCount", (["out"], P(U), "n")), M([], H, "Item", (["in"], U, "i"), (["out"], P(P(Appareil)), "d"))]
    class Enum(IUnknown):
        _iid_ = GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
        _methods_ = [M([], H, "EnumAudioEndpoints", (["in"], I, "f"), (["in"], U, "m"), (["out"], P(P(Liste)), "d")), M([], H, "GetDefaultAudioEndpoint", (["in"], I, "f"), (["in"], I, "r"), (["out"], P(P(Appareil)), "d"))]
    comtypes.CoInitialize()
    return comtypes, GUID, Client, Lecture, comtypes.CoCreateInstance(GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}"), Enum, comtypes.CLSCTX_ALL)
def sorties():
    """Les numéros de sortie à copier : celle par défaut (Marco) et celles où le jeu joue. [(numero, par défaut ?, jeu ?)]"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "coach")); import baisser_jeu as BJ
    ct, G, Cl, Le, en = _i(); L = en.EnumAudioEndpoints(0, 1); ids = [L.Item(i).GetId() for i in range(L.GetCount())]; d = en.GetDefaultAudioEndpoint(0, 0).GetId()
    try: jeu = {k for n, _, _, k in BJ.volumes() if n.lower() == BJ.JEU.lower()}
    except Exception: jeu = set()
    return [(i, x == d, i in jeu) for i, x in enumerate(ids) if x == d or i in jeu]
class Capture:
    def __init__(s, ecrire): s.ecrire = ecrire; s.stop = threading.Event(); s.an = np.zeros((TOUR, 2), "float32"); s.v = threading.Lock(); s.t0 = None; s.fils = []; s.vus = {}; s.erreurs = []; s.fait = 0; s.mic = None; s.gain_micro = 1.0
    def qpc(s): return time.perf_counter()
    def demarrer(s, t0=None):
        """t0 : l'instant (perf_counter) du premier échantillon ; il peut être dans le futur."""
        s.S = sorties(); s.t0 = s.qpc() if t0 is None else t0
        for n, _, _ in s.S: t = threading.Thread(target=s._piste, args=(n,), daemon=True); t.start(); s.fils.append(t)
        s.m = threading.Thread(target=s._melange, daemon=True); s.m.start()
    def micro(s, on):
        """Ouvre ou ferme le micro par défaut de Windows. Rien n'est ouvert tant que ce n'est pas demandé."""
        if on and not (s.mic and not s.mic.is_set()):
            s.mic = threading.Event(); t = threading.Thread(target=s._piste, args=("micro", s.mic), daemon=True); t.start(); s.fils.append(t)
        elif not on and s.mic: s.mic.set()
    def _piste(s, n, arret=None):
        mic = n == "micro"; arret = arret or s.stop
        try:
            ct, G, Cl, Le, en = _i(); c = (en.GetDefaultAudioEndpoint(1, 0) if mic else en.EnumAudioEndpoints(0, 1).Item(n)).Activate(C.byref(Cl._iid_), ct.CLSCTX_ALL, None).QueryInterface(Cl)
            f = (C.c_ubyte * 18)(*(b"\x03\x00\x02\x00" + SR.to_bytes(4, "little") + (SR * 8).to_bytes(4, "little") + b"\x08\x00\x20\x00\x00\x00"))
            c.Initialize(0, (0 if mic else 0x20000) | 0x80000000 | 0x08000000, 2000000, 0, C.addressof(f), None); l = c.GetService(C.byref(Le._iid_)).QueryInterface(Le); c.Start(); pos = None; s.vus.setdefault(n, 0)
            while not s.stop.is_set() and not arret.is_set():
                k = l.GetNextPacketSize()
                if not k: time.sleep(0.006); continue
                d, k, fl, _, q = l.GetBuffer(); cible = int(round((q / 1e7 - s.t0) * SR))
                if pos is None or abs(cible - pos) > SR // 20: pos = cible
                if not fl & 2 and k and pos >= s.fait and pos - s.fait < TOUR - SR:
                    a = np.frombuffer(C.string_at(d, k * 8), "<f4").reshape(-1, 2); a = a * s.gain_micro if mic else a; j = np.arange(pos, pos + k) % TOUR
                    with s.v: s.an[j] += a
                    s.vus[n] += k
                pos += k; l.ReleaseBuffer(k)
            c.Stop()
        except Exception as e: s.erreurs.append("sortie %s : %r" % (n, e))
    def _melange(s):
        while True:
            fin = s.stop.is_set(); but = int((s.qpc() - s.t0 - (0 if fin else RETARD)) * SR); but -= but % 2
            but = min(but, s.fait + SR)
            if but > s.fait:
                j = np.arange(s.fait, but) % TOUR
                with s.v: a = s.an[j].copy(); s.an[j] = 0; s.fait = but
                try: s.ecrire(np.clip(a, -1, 1).astype("<f4").tobytes())
                except Exception as e: s.erreurs.append("mélange : %r" % e); return
            if fin and but >= s.dernier: return
            time.sleep(0 if fin else 0.02)
    def arreter(s): s.dernier = int((s.qpc() - s.t0) * SR) // 2 * 2 - 2 * SR // 50; s.stop.set(); [t.join(2) for t in s.fils]; s.m.join(12)
if __name__ == "__main__":
    print("sorties copiées (numéro, par défaut, jeu) :", sorties()); B = []; c = Capture(B.append); c.demarrer(); time.sleep(3); c.arreter(); a = np.frombuffer(b"".join(B), "<f4"); print("durée %.2f s, niveau maxi %.3f, morceaux %s, erreurs %s" % (len(a) / 2 / SR, np.abs(a).max() if len(a) else 0, c.vus, c.erreurs))
