# -*- coding: utf-8 -*-
"L'OREILLE PROPRE :"
import os, sys, time
import numpy as np
SR = 16000; N = 512; PAS = 256; K = N // 2 + 1; L = 8
F = np.arange(K) * SR / N; UTILE = (F >= 150) & (F <= 6800); PAROLE = (F >= 250) & (F <= 3800)
G_MIN, SUR, SEUIL_DB, TIENT, RESTE, PLANCHER, FOND = .25, 1.0, 5.0, 26, .25, 1.5, .001
class Nettoyeur:
    """passer(micro, sortie) -> son nettoyé ; morceaux de n'importe quelle taille, la même pour les deux. Retard : une tranche (32 ms)."""
    def __init__(s, echo=True, reduit=True, coupe=False):
        s.o = (echo, reduit, coupe); s.w = np.sqrt(np.hanning(N + 1)[:N] * (2 * PAS / N)).astype("f4") if PAS < N // 2 else np.sqrt(np.hanning(N + 1)[:N]).astype("f4"); s.gen = np.random.default_rng(1); s.a = np.zeros(0, "f4"); s.b = np.zeros(0, "f4"); s.q = np.zeros(N, "f4")
        s.X = np.zeros((L, K), "c8"); s.W = np.zeros((L, K), "c8"); s.pe = np.full(K, 1e-3); s.py = np.full(K, 1e-3); s.px = np.full(K, 1e-6)
        s.lis = None; s.mins = None; s.n = 0; s.c = np.full(K, .3); s.g = np.ones(K); s.actif = 0; s.niv = 0.0; s.porte = 0.0; s.db = 0.0
    def passer(s, mic, ref=None):
        s.a = np.concatenate((s.a, np.asarray(mic, "f4"))); s.b = np.concatenate((s.b, np.zeros(len(mic), "f4") if ref is None else np.asarray(ref, "f4"))); out = []
        while len(s.a) >= N: out.append(s._tranche(s.a[:N], s.b[:N])); s.a = s.a[PAS:]; s.b = s.b[PAS:]
        return np.concatenate(out) if out else np.zeros(0, "f4")
    def _tranche(s, m, r):
        Y = np.fft.rfft(m * s.w).astype("c8"); E = Y; R = None; s.n += 1
        if s.o[0]:
            s.X = np.roll(s.X, 1, 0); s.X[0] = np.fft.rfft(r * s.w); P = (s.X.real ** 2 + s.X.imag ** 2).sum(0)
            if P.max() > 1e-6:
                D = (s.W * s.X).sum(0); E = Y - D; e2 = E.real ** 2 + E.imag ** 2; y2 = Y.real ** 2 + Y.imag ** 2; d2 = D.real ** 2 + D.imag ** 2
                s.pe = .9 * s.pe + .1 * e2; s.py = .9 * s.py + .1 * y2; mu = .5 * np.minimum(1.0, d2 / (e2 + 1e-9) + (.6 if s.n < 190 else .06))
                s.W += (mu / (P + 1e-4) * E) * np.conj(s.X); mal = s.pe > 1.5 * s.py; s.W[:, mal] *= .9; R = d2
        e2 = E.real ** 2 + E.imag ** 2
        if s.o[1]:
            s.lis = e2.copy() if s.lis is None else .75 * s.lis + .25 * e2
            if s.mins is None: s.mins = np.tile(s.lis, (6, 1)); s.cour = s.lis.copy()
            s.cour = np.minimum(s.cour, s.lis)
            if s.n % 12 == 0: s.mins = np.roll(s.mins, 1, 0); s.mins[0] = s.cour; s.cour = s.lis.copy()
            B = PLANCHER * np.minimum(s.mins.min(0), s.cour) + 1e-7
            if R is not None: B = B + RESTE * R
            snr = np.maximum(e2 / B - 1, 0); xi = .92 * s.g ** 2 * getattr(s, "post", snr + 1) + .08 * snr; s.post = e2 / B; g = xi / (SUR * .7 + xi); s.g = g; g = np.maximum(g, G_MIN) * UTILE
            s.db = 10 * np.log10(1 + np.minimum(xi[PAROLE], 100).mean()); E = E * g
            if s.db > SEUIL_DB: s.actif = TIENT
            elif s.actif: s.actif -= 1
            v = 1.0 if s.actif or not s.o[2] else .03; s.porte += (.6 if v > s.porte else .12) * (v - s.porte); E = E * s.porte
        else: E = E * UTILE
        o = np.fft.irfft(E, N).astype("f4") * s.w; s.q += o; x = s.q[:PAS].copy(); x = x + FOND * s.gen.standard_normal(PAS, "f4") if FOND else x; s.q = np.concatenate((s.q[PAS:], np.zeros(PAS, "f4"))); return x
def lire(f):
    import wave
    with wave.open(f) as w: return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype("f4") / 32768
TOUR = SR * 8; RETARD = .12
class Direct:
    """Le micro par défaut et la sortie du son, 16 000 Hz, une voie, recalés sur l'horloge de Windows. Rien n'est gardé : un anneau de 8 s en mémoire."""
    def __init__(s): s.t0 = time.perf_counter(); s.an = np.zeros((2, TOUR), "f4"); s.stop = False; s.ouvert = [False, False]; s.err = []; s.fait = 0
    def piste(s, voie, n):
        import ctypes as C, capture_son as CS
        try:
            ct, G, Cl, Le, en = CS._i(); c = (en.GetDefaultAudioEndpoint(1, 0) if voie == 0 else en.EnumAudioEndpoints(0, 1).Item(n)).Activate(C.byref(Cl._iid_), ct.CLSCTX_ALL, None).QueryInterface(Cl)
            f = (C.c_ubyte * 18)(*(b"\x03\x00\x01\x00" + SR.to_bytes(4, "little") + (SR * 4).to_bytes(4, "little") + b"\x04\x00\x20\x00\x00\x00"))
            c.Initialize(0, (0 if voie == 0 else 0x20000) | 0x80000000 | 0x08000000, 2000000, 0, C.addressof(f), None); l = c.GetService(C.byref(Le._iid_)).QueryInterface(Le); c.Start(); pos = None; s.ouvert[voie] = True
            while not s.stop:
                if not l.GetNextPacketSize(): time.sleep(.02); continue
                d, k, fl, _, q = l.GetBuffer(); cible = int(round((q / 1e7 - s.t0) * SR))
                if pos is None or abs(cible - pos) > SR // 25: pos = cible
                if not fl & 2 and k and pos >= s.fait and pos - s.fait < TOUR - SR: s.an[voie][np.arange(pos, pos + k) % TOUR] += np.frombuffer(C.string_at(d, k * 4), "<f4")
                pos += k; l.ReleaseBuffer(k)
            c.Stop()
        except Exception as e: s.err.append(repr(e)); s.ouvert[voie] = None
    def marcher(s, ecrire, vivant):
        import threading; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "volet")); import capture_son as CS
        try: S = [n for n, _, _ in CS.sorties()]
        except Exception: S = []
        for v, n in [(0, None)] + [(1, n) for n in S]: threading.Thread(target=s.piste, args=(v, n), daemon=True).start()
        t = time.time()
        while not s.ouvert[0] and s.ouvert[0] is not None and time.time() - t < 5: time.sleep(.02)
        if not s.ouvert[0]: return 3
        ecrire(b"PRET"); n = Nettoyeur(); s.fait = int((time.perf_counter() - s.t0 - RETARD) * SR); tv = time.time()
        while True:
            but = int((time.perf_counter() - s.t0 - RETARD) * SR); but = s.fait + min((but - s.fait) // 1024 * 1024, SR)
            if but <= s.fait: time.sleep(.03); continue
            j = np.arange(s.fait, but) % TOUR; m, r = s.an[0][j].copy(), s.an[1][j].copy(); s.an[:, j] = 0; s.fait = but
            try: ecrire((np.clip(n.passer(m, r), -1, 1) * 32767).astype("<i2").tobytes())
            except OSError: s.stop = True; return 0
            if s.ouvert[0] is None: s.stop = True; return 3
            if time.time() - tv > 3:
                tv = time.time()
                if not vivant(): s.stop = True; return 0
def vivant(pid):
    """Vrai tant que ce programme (le jeu) tourne."""
    if pid <= 0: return lambda: True
    import ctypes as C; K_ = C.WinDLL("kernel32"); K_.OpenProcess.restype = C.c_void_p; h = K_.OpenProcess(0x100000, False, pid)
    return (lambda: K_.WaitForSingleObject(C.c_void_p(h), 0) == 0x102) if h else (lambda: False)
if __name__ == "__main__":
    a = sys.argv[1:]; o = sys.stdout.buffer
    def ecrire(b): o.write(b); o.flush()
    try:
        import ctypes; ctypes.WinDLL("kernel32").SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
    except Exception: pass
    if a[:1] == ["direct"]: sys.exit(Direct().marcher(ecrire, vivant(int(a[1]))))
    if a[:1] == ["fichier"]:
        m = lire(a[1]); r = None if a[2] == "-" else lire(a[2]); n = Nettoyeur(); vite = "vite" in a; t0 = time.time(); ecrire(b"PRET"); c0 = time.process_time()
        for i in range(0, len(m) - 1023, 1024):
            ecrire((np.clip(n.passer(m[i:i + 1024], None if r is None else r[i:i + 1024]), -1, 1) * 32767).astype("<i2").tobytes()); d = t0 + (i + 1024) / SR - time.time()
            if d > 0 and not vite: time.sleep(d)
        open(os.path.join(os.path.dirname(a[1]), "cpu.txt"), "w").write("%.2f %% d'un coeur" % (100 * (time.process_time() - c0) / (len(m) / SR)))
