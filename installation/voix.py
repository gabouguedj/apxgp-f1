# -*- coding: utf-8 -*-
"""Télécharge la voix de Marco : « upmc-medium » de Piper (voix libre, 77 Mo), depuis le dépôt officiel, et contrôle son empreinte."""
import hashlib, os, sys, urllib.request
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = os.path.join(A, "voix"); BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/upmc/medium/"
FICHIERS = {"fr_FR-upmc-medium.onnx": "5fb1f33170653efe62f5d209d7c89743c5402e24e6010cb0b66cd39ec836e315", "fr_FR-upmc-medium.onnx.json": "ee6df9a4ee72b042c0f8dc666bf3045c8a0c126c71b7bc5e45d2c61bcbdf8954"}
def empreinte(f):
    h = hashlib.sha256()
    with open(f, "rb") as x:
        for b in iter(lambda: x.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def main():
    os.makedirs(V, exist_ok=True)
    for n, sha in FICHIERS.items():
        f = os.path.join(V, n)
        if os.path.exists(f) and empreinte(f) == sha: print("OK : déjà là,", n); continue
        try:
            with urllib.request.urlopen(BASE + n, timeout=60) as r, open(f + ".part", "wb") as o:
                for b in iter(lambda: r.read(1 << 20), b""): o.write(b)
        except Exception as e: print("ÉCHEC : téléchargement de %s : %r. Adresse : %s" % (n, e, BASE + n)); return 1
        if empreinte(f + ".part") != sha: print("ÉCHEC : l'empreinte de %s n'est pas la bonne, fichier refusé." % n); return 1
        os.replace(f + ".part", f); print("OK : téléchargé et contrôlé,", n)
    return 0
if __name__ == "__main__": sys.exit(main())
