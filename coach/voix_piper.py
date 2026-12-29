# -*- coding: utf-8 -*-
'Voix de Marco = « Tom » de Piper .'
import os, tempfile, time, wave, array
DOSSIER_VOIX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "voix")
VOIX = os.path.join(DOSSIER_VOIX, "fr_FR-tom-medium.onnx")

ACCENT_ITALIEN = set()

ACCENT_MARSEILLE = set()
ACCENT = {"ʁ": "r", "\u0303": "n"}
MOTS_ITALIENS = ["Tamburello", "Villeneuve", "Tosa", "Piratella", "Acque Minerali", "Variante Alta", "Rivazza", "Imola", "Monza",
                 "Lesmo", "Ascari", "Parabolica", "allora", "perfetto", "bravo", "bene", "andiamo", "mamma mia", "forza", "magnifico"]
VOIX_PERSOS = {"marco": ("fr_FR-tom-medium", None),
               "marco_tom": ("fr_FR-tom-medium", None),
               "rival": ("fr_FR-gilles-low", None),
               "directrice": ("fr_FR-upmc-medium", 0),
               "commentateur": ("fr_FR-upmc-medium", 1)}
_cache = {}
def _voix(modele="fr_FR-tom-medium"):
    if modele not in _cache:
        try: from piper_tts import PiperVoice
        except ImportError: from piper import PiperVoice
        _cache[modele] = PiperVoice.load(os.path.join(DOSSIER_VOIX, modele + ".onnx"))
    return _cache[modele]

STYLES = {"calme": (0.97, 0.72, 0.90), "content": (0.90, 0.85, 1.00), "concentre": (0.95, 0.70, 0.85),
          "surpris": (0.90, 0.85, 1.00), "inquiet": (1.04, 0.62, 0.75)}
NIVEAU = 0.36
STYLES_MARCO = {"calme": (1.0, 0.667, 0.80), "content": (0.95, 0.72, 0.85), "concentre": (0.95, 0.72, 0.85), "surpris": (0.95, 0.80, 0.90), "inquiet": (1.02, 0.62, 0.75)}

CHOIX = {"A": ("fr_FR-tom-medium", None, 1.0, None), "B": ("fr_FR-tom-medium", None, 1.06, None), "C": ("fr_FR-upmc-medium", 1, 1.0, None), "D": ("fr_FR-tom-medium", None, 1.0, (0.95, 0.85, 1.0))}
def voix_naturelle():
    'Voir CLAUDE.md.'
    import json
    try:
        import voix_pocket; A = os.path.dirname(DOSSIER_VOIX); v = voix_pocket.NOMS.get(json.load(open(os.path.join(A, "volet", "reponses.json"), encoding="utf-8"))["voix_marco_2"]["cle"])
        if v == "marco":
            c = "imola"
            try:
                m = json.load(open(os.path.join(A, "MODE_ACTIF"), encoding="utf-8")).get("seance", ""); x = json.load(open(os.path.join(A, "lanceur", "entrainement_en_cours.json"), encoding="utf-8")); c = x["demande"]["circuit"] if m == x["seance"] else c
            except Exception: pass
            try:
                import meteo; c = "pluie/" + c if meteo.pluie() and os.path.exists(os.path.join(meteo.MOUILLE, c, "IDEAL_VIRAGES.json")) else c
            except Exception: pass
            return v if c in json.load(open(os.path.join(voix_pocket.PH, "marco", "PRETS.json"))) else None
        return v
    except Exception: return None
def voix_choisie():
    import json
    try: return CHOIX.get(json.load(open(os.path.join(os.path.dirname(DOSSIER_VOIX), "volet", "reponses.json"), encoding="utf-8"))["voix_marco"]["cle"])
    except Exception: return None
def clarte(a, sr, niveau=NIVEAU):
    """Rend la voix claire et forte par-dessus le moteur : graves inutiles coupés, consonnes relevées (1,8-5 kHz), syllabes faibles remontées, niveau égal pour toutes les phrases."""
    import numpy as np
    from scipy.signal import butter, sosfilt, sosfiltfilt
    a = sosfilt(butter(2, 130, "hp", fs=sr, output="sos"), a); a = a + 0.9 * sosfilt(butter(1, [1800, 5000], "bp", fs=sr, output="sos"), a)
    e = np.sqrt(np.maximum(sosfiltfilt(butter(1, 12, "lp", fs=sr, output="sos"), a * a), 1e-9)); ref = np.percentile(e, 95)
    a = a * np.where(e > 0.02 * ref, np.clip((ref / np.maximum(e, 1e-6)) ** 0.45, 0.5, 2.2), 1.0)
    for _ in range(3):
        fort = np.abs(a) > 0.02
        if not fort.any(): return a
        a = a * niveau / np.sqrt(np.mean(a[fort] ** 2))
        if np.abs(a).max() > 0.98: a = np.tanh(a * 1.05) / np.tanh(1.05)
    return a * min(1.0, 0.97 / max(1e-6, np.abs(a).max()))
def _normale(v, texte, locuteur, vitesse, humeur, volume, fichier, perso, style=None):
    'Voir CLAUDE.md.'
    import numpy as np
    try: from piper_tts import SynthesisConfig
    except ImportError: from piper import SynthesisConfig
    ls, ns, nw = (STYLES_MARCO if perso == "marco" else STYLES).get(humeur, STYLES_MARCO["calme"]) if style is None else style; sr = v.config.sample_rate; m = []
    for k in v.synthesize(texte, SynthesisConfig(speaker_id=locuteur, length_scale=ls / max(0.5, vitesse), noise_scale=ns, noise_w_scale=nw)):
        m += [np.asarray(k.audio_float_array, "float32"), np.zeros(int(0.12 * sr), "float32")]
    a = clarte(np.concatenate(m), sr) * max(0.0, min(1.0, volume))
    with wave.open(fichier, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
UNITES = [(r"(\d)\s*km\s*/\s*h\b", r"\1 kilomètres heure"), (r"\bkm\s*/\s*h\b", "kilomètres heure"), (r"(\d)\s*km\b", r"\1 kilomètres"), (r"(\d)\s*m\b(?!\w)", r"\1 mètres"), (r"(\d)\s*°\s*C?\b", r"\1 degrés"), (r"(\d)\s*%", r"\1 pour cent"), (r"(\d)\s*s\b(?!\w)", r"\1 secondes"), (r"\btr\s*/\s*min\b", "tours minute"), (r"\bERS\b", "E R S"), (r"\bDRS\b", "D R S"), (r"\bIA\b", "I A")]
def dicible(texte):
    "Ce qui s'écrit mais ne se lit pas :"
    import re
    for a, b in UNITES: texte = re.sub(a, b, texte)
    return texte
def synthetiser(texte, voix="Tom", vitesse=1.0, hauteur=1.0, volume=1.0, humeur=None, perso="marco"):
    texte = dicible(texte); modele, locuteur = VOIX_PERSOS.get(perso, VOIX_PERSOS["marco"]); style = None
    if perso == "marco" and voix_naturelle():
        try:
            import voix_pocket, numpy as np
            with wave.open(voix_pocket.wav(texte, voix_naturelle())) as w: sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype("float32")
            g = tempfile.NamedTemporaryFile(suffix=".wav", delete=False); g.close()
            with wave.open(g.name, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * max(0.0, min(1.0, volume))).astype("<i2").tobytes())
            d = len(x) / sr; n = max(1, len(texte)); mots, pos = [], 0
            for m in texte.split(" "): mots.append((d * 0.96 * pos / n, pos)); pos += len(m) + 1
            return g.name, d, mots, "Pocket " + voix_naturelle()
        except Exception: pass
    if perso == "marco" and voix_choisie(): modele, locuteur, k, style = voix_choisie(); vitesse *= k
    v = _voix(modele)
    if humeur is None: humeur = "content" if "!" in texte else "surpris" if "?" in texte else "concentre"
    ls, ns, nw = STYLES.get(humeur, STYLES["calme"])
    try:
        try: from piper_tts import SynthesisConfig
        except ImportError: from piper import SynthesisConfig
        cfg = SynthesisConfig(speaker_id=locuteur, length_scale=ls / max(0.5, vitesse), noise_scale=ns, noise_w_scale=nw, volume=max(0.0, min(1.0, volume)))
    except Exception: cfg = None
    f = tempfile.NamedTemporaryFile(prefix="marco_", suffix=".wav", delete=False); f.close()
    if perso in ACCENT_ITALIEN and os.path.exists(os.path.join(DOSSIER_VOIX, modele + ".onnx")):

        import re, numpy as np
        fr = _voix("fr_FR-tom-medium"); sr = fr.config.sample_rate; morceaux = []
        def rendre(voixm, txt, lent, langue_it):
            c = SynthesisConfig(speaker_id=None, length_scale=(1.18 if lent else 1.0) * ls / max(0.5, vitesse),
                                noise_scale=0.5 if lent else ns, noise_w_scale=0.5 if lent else nw, volume=max(0.0, min(1.0, volume)))
            ids = []
            for ph in voixm.phonemize(txt): ids += voixm.phonemes_to_ids(ph)
            if len([i for i in ids if i not in (0, 1, 2, 3)]) < 2: return None
            x = voixm.phoneme_ids_to_audio(ids, c)
            x = np.asarray(getattr(x, "audio_float_array", x), dtype="float32")
            if voixm.config.sample_rate != sr:
                n = int(len(x) * sr / voixm.config.sample_rate); x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype("float32")
            return x
        motif = r"(\d+(?:[,.]\d+)?|" + "|".join(sorted(map(re.escape, MOTS_ITALIENS), key=len, reverse=True)) + r")"
        for k, part in enumerate(re.split(motif, texte, flags=re.I)):
            if not part or not part.strip(" ,"): continue
            if k % 2 == 1 and part[0].isdigit():
                x = rendre(fr, part, True, False)
                if x is not None: morceaux += [np.zeros(int(0.06 * sr), "float32"), x * 1.1, np.zeros(int(0.08 * sr), "float32")]
            elif k % 2 == 1:
                x = rendre(v, part, False, True)
                if x is not None: morceaux.append(x)
            else:
                x = rendre(fr, part, False, False)
                if x is not None: morceaux.append(x)
        a = np.concatenate(morceaux) if morceaux else np.zeros(1, "float32")
        a = (np.clip(a, -1, 1) * 32767).astype("int16")
        with wave.open(f.name, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.tobytes())
    elif perso in ACCENT_MARSEILLE:
        import re, numpy as np
        sr = v.config.sample_rate; carte = v.config.phoneme_id_map; morceaux = []
        t2 = re.sub(r"\b(\w*[bcdfgjklmnpqrstvz])es?\b", r"\1eu", texte, flags=re.I)
        MARS = {"\u0303": "ŋ", "o": "ɔ", "ø": "œ"}
        for k, part in enumerate(re.split(r"(\d+(?:[,.]\d+)?)", t2)):
            if not part or not part.strip(" ,"): continue
            nombre = k % 2 == 1; ids = []
            for ph in v.phonemize(part):
                ids += v.phonemes_to_ids([MARS.get(p, p) for p in ph if MARS.get(p, p) in carte])
            if len([i for i in ids if i not in (0, 1, 2, 3)]) < 2: continue
            c = SynthesisConfig(speaker_id=None, length_scale=(1.15 if nombre else 0.92) * ls / max(0.5, vitesse),
                                noise_scale=0.5 if nombre else 0.95, noise_w_scale=0.5 if nombre else 1.45, volume=max(0.0, min(1.0, volume)))
            x = v.phoneme_ids_to_audio(ids, c); x = np.asarray(getattr(x, "audio_float_array", x), dtype="float32")
            if nombre: x = np.concatenate([np.zeros(int(0.07 * sr), "float32"), x * 1.12, np.zeros(int(0.09 * sr), "float32")])
            morceaux.append(x)
        a = (np.clip(np.concatenate(morceaux) if morceaux else np.zeros(1, "float32"), -1, 1) * 32767).astype("int16")
        with wave.open(f.name, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.tobytes())
    else:
      try: _normale(v, texte, locuteur, vitesse, humeur, volume, f.name, perso, style)
      except Exception:
        with wave.open(f.name, "wb") as w:
          if cfg is not None: v.synthesize_wav(texte, w, syn_config=cfg)
          else: v.synthesize_wav(texte, w)
    with wave.open(f.name) as w: duree = w.getnframes() / float(w.getframerate())
    mots, pos, n = [], 0, max(1, len(texte))
    for m in texte.split(" "):
        mots.append((duree * 0.96 * pos / n, pos)); pos += len(m) + 1
    return f.name, duree, mots, "Piper " + modele.split("-")[1] + ("" if locuteur is None else f" #{locuteur}")

def _verrou():
    import ctypes
    k = ctypes.WinDLL("kernel32"); k.CreateMutexW.restype = ctypes.c_void_p; k.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    k.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]; k.ReleaseMutex.argtypes = k.CloseHandle.argtypes = [ctypes.c_void_p]
    return k, k.CreateMutexW(None, 0, "Local\\AtelierACE_une_seule_voix")
def prendre_parole(attente_s=8.0):
    """Rend une fonction qui libère la parole, ou None si quelqu'un parle encore. Le verrou appartient au FIL qui l'a pris."""
    try:
        k, h = _verrou()
        if not h: return lambda: None
        if k.WaitForSingleObject(h, int(attente_s * 1000)) in (0, 0x80): return lambda: (k.ReleaseMutex(h), k.CloseHandle(h))
        k.CloseHandle(h); return None
    except Exception: return lambda: None

def _baisse():
    """Le son du jeu baisse pendant que ça parle (baisser_jeu.py) ; sans rien faire si le jeu n'est pas là ou si le module manque."""
    import contextlib
    try:
        import json, baisser_jeu, reglages
        try: k = reglages.niveau_jeu()
        except Exception: k = 0.45
        return baisser_jeu.Baisse(max(0.03, min(1.0, k)))
    except Exception: return contextlib.nullcontext()
def jouer(chemin, attendre=False):
    """attendre=False (panneau, annonces) : attend son tour, lance le son et garde la parole jusqu'à la fin du fichier, dans un fil à part."""
    import winsound, threading
    if attendre: winsound.PlaySound(chemin, winsound.SND_FILENAME); return
    try:
        with wave.open(chemin) as w: d = w.getnframes() / float(w.getframerate())
    except Exception: d = 0.0
    parti = threading.Event()
    def tenir():
        rendre = prendre_parole(6.0)
        with _baisse():
            try: winsound.PlaySound(chemin, winsound.SND_FILENAME | winsound.SND_ASYNC)
            finally: parti.set()
            time.sleep(d)
        if rendre: rendre()
    threading.Thread(target=tenir, daemon=True).start(); parti.wait(7.0)

def _morceaux(texte):
    """« Tosa, 76. Sortie lente. » -> deux morceaux : le premier part pendant que le second se fabrique (moins d'attente avant la voix)."""
    import re
    m = [x.strip() for x in re.split(r"(?<=[.!?]) +", texte) if x.strip()]; out = []
    for x in m:
        if out and len(out[-1]) < 8: out[-1] += " " + x
        else: out.append(x)
    return out or [texte]
ATTENTE = [0.0]
def dire(texte, volume=1.0, vitesse=1.0, humeur=None, perso="marco", couper=None, deja=False):
    """couper : fonction qui dit « tais-toi tout de suite » (sécurité). deja=True : l'appelant tient déjà la parole (prendre_parole)."""
    import winsound, threading, queue
    t_dem = time.time(); q = queue.Queue(); stop = threading.Event(); total = 0.0; premier = True; baisse = None
    if humeur is None and perso == "marco": humeur = "content"
    def fabriquer():
        L = _morceaux(texte)
        if perso == "marco" and len(L) > 1 and voix_naturelle() == "marco":
            try:
                import voix_pocket; L = [texte] if voix_pocket.assembler(voix_pocket.ecrit(dicible(texte))) else L
            except Exception: pass
        for m in L:
            if stop.is_set(): break
            try: q.put(synthetiser(m, vitesse=vitesse, volume=volume, humeur=humeur, perso=perso)[:2])
            except Exception as e: q.put(e); return
        q.put(None)
    threading.Thread(target=fabriquer, daemon=True).start(); baisse = _baisse(); baisse.__enter__(); rendre = None if deja else prendre_parole(); faits = []
    try:
        while True:
            x = q.get(timeout=20)
            if x is None: break
            if isinstance(x, Exception):
                if premier: raise x
                break
            ch, d = x; faits.append(ch); total += d
            winsound.PlaySound(ch, winsound.SND_FILENAME | winsound.SND_ASYNC); t0 = time.time()
            if premier: ATTENTE[0] = t0 - t_dem; premier = False
            while time.time() - t0 < d:
                if couper and couper(): stop.set(); winsound.PlaySound(None, 0); return total
                time.sleep(0.02)
    finally:
        stop.set()
        if baisse is not None: baisse.__exit__(None, None, None)
        if rendre: rendre()
        for ch in faits:
            try: os.remove(ch)
            except Exception: pass
    return total
