# -*- coding: utf-8 -*-
'LE SON DE LA VOITURE .'
import json, os, shutil, struct, subprocess, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ICI, os.path.join(os.path.dirname(ICI), "coach")]
import couper_musique as M, reglages
F = os.environ.get("ACE_AUDIO") or M.F; S = os.path.join(ICI, "son_voiture.json"); MOTEUR = (2, 3)
def champs(b):
    """{numéro : (place des 4 octets, valeur)} du champ 2 ; {} si le fichier n'a pas la forme connue."""
    i = 0; out = {}
    try:
        while i < len(b):
            t, i = M._varint(b, i); w = t & 7
            if w == 2:
                n, i = M._varint(b, i)
                if t >> 3 == 2:
                    j = i
                    while j < i + n:
                        k, j = M._varint(b, j)
                        if k & 7 == 5: out[k >> 3] = (j, round(struct.unpack("<f", b[j:j + 4])[0], 4)); j += 4
                        elif k & 7 == 0: _, j = M._varint(b, j)
                        else: return {}
                i += n
            elif w == 0: _, i = M._varint(b, i)
            elif w == 5: i += 4
            else: return {}
    except (IndexError, struct.error): return {}
    return out
def etat():
    try: return json.load(open(S, encoding="utf-8"))
    except Exception: return {}
def garder(e):
    json.dump(e, open(S + ".part", "w", encoding="utf-8")); os.replace(S + ".part", S)
def _v(n):
    o = b""
    while n > 127: o += bytes([n & 127 | 128]); n >>= 7
    return o + bytes([n])
def ecrire(b, valeurs):
    """Le fichier avec ces volumes {numéro : valeur}. Un volume à zéro n'est pas écrit par le jeu : il est alors ajouté."""
    c = champs(b); neuf = b""; i = 0
    for n, v in valeurs.items():
        if n in c: p = c[n][0]; b = b[:p] + struct.pack("<f", v) + b[p + 4:]
        else: neuf += _v(n << 3 | 5) + struct.pack("<f", v)
    if not neuf: return b
    while i < len(b):
        d = i; t, i = M._varint(b, i)
        if t & 7 == 2:
            n, k = M._varint(b, i)
            if t >> 3 == 2: return b[:d] + _v(t) + _v(n + len(neuf)) + b[k:k + n] + neuf + b[k + n:]
            i = k + n
        elif t & 7 == 0: _, i = M._varint(b, i)
        elif t & 7 == 5: i += 4
        else: raise ValueError("forme inconnue")
    raise ValueError("volumes introuvables")
def regler():
    """Au lancement, jeu fermé. Rend une phrase pour le journal."""
    b = open(F, "rb").read(); c = champs(b)
    if not c: return "fichier du son inconnu, rien changé"
    garder({"champ": list(MOTEUR), "vu": {str(n): v for n, (_, v) in c.items()}}); v = reglages.son("voiture"); a = {n: c.get(n, (0, 0.0))[1] for n in MOTEUR}
    if all(abs(x - v) < .005 for x in a.values()): return "voiture : déjà à %d %%" % round(100 * v)
    if os.name == "nt" and b"AssettoCorsaEVO.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq AssettoCorsaEVO.exe"], capture_output=True, creationflags=0x08000000).stdout: return "voiture : jeu ouvert, rien changé"
    n = ecrire(b, {k: v for k in MOTEUR}); r = champs(n)
    if any(abs(r.get(k, (0, -1))[1] - v) > .005 for k in MOTEUR) or any(r.get(k, (0, None))[1] != x for k, (_, x) in c.items() if k not in MOTEUR): return "voiture : relecture fausse, rien changé"
    shutil.copy2(F, os.path.join(ICI, "audio.audiosettings.avant_voiture")); open(F + ".part", "wb").write(n); os.replace(F + ".part", F); return "voiture : moteur %s -> %d %%" % (" et ".join("%d" % round(100 * x) for x in a.values()), round(100 * v))
if __name__ == "__main__": print({n: v for n, (_, v) in champs(open(F, "rb").read()).items()}, etat()) if "voir" in sys.argv else print(regler())
