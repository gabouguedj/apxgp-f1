# -*- coding: utf-8 -*-
'Voir CLAUDE.md.'
import json, os, shutil, struct, subprocess, sys, time
F = os.path.join(os.environ.get("USERPROFILE", ""), "Saved Games", "ACE", "audio.audiosettings"); ICI = os.path.dirname(os.path.abspath(__file__)); M = os.path.join(ICI, "musique_avant.json")
def _varint(b, i):
    n = s = 0
    while True:
        c = b[i]; i += 1; n |= (c & 127) << s; s += 7
        if not c & 128: return n, i
def place(b):
    """Position des 4 octets du volume de la musique, ou None."""
    i = 0
    while i < len(b):
        t, i = _varint(b, i); w = t & 7
        if w == 2:
            n, i = _varint(b, i)
            if t >> 3 == 2:
                j, fin = i, i + n
                while j < fin:
                    k, j = _varint(b, j)
                    if k & 7 == 5:
                        if k >> 3 == 11: return j
                        j += 4
                    elif k & 7 == 0: _, j = _varint(b, j)
                    else: return None
            i += n
        elif w == 0: _, i = _varint(b, i)
        elif w == 5: i += 4
        elif w == 1: i += 8
        else: return None
def regler(v=0.0):
    if b"AssettoCorsaEVO.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq AssettoCorsaEVO.exe"], capture_output=True, creationflags=0x08000000).stdout: return "jeu ouvert, rien changé"
    b = open(F, "rb").read(); p = place(b)
    if p is None: return "musique : déjà à zéro (le jeu n'écrit pas un volume nul)"
    a = struct.unpack("<f", b[p:p + 4])[0]
    if abs(a - v) < 1e-6: return "déjà à %.2f" % v
    if v == 0.0: json.dump({"valeur": a, "le": time.strftime("%Y-%m-%d %H:%M:%S")}, open(M, "w"))
    shutil.copy2(F, os.path.join(ICI, "audio.audiosettings.avant"))
    n = b[:p] + struct.pack("<f", v) + b[p + 4:]; open(F + ".part", "wb").write(n); os.replace(F + ".part", F); return "musique : %.2f -> %.2f" % (a, v)
if __name__ == "__main__":
    print(regler(json.load(open(M))["valeur"] if "remettre" in sys.argv else 0.0))
