# -*- coding: utf-8 -*-
'Voix « OneCore » de Windows :'
import asyncio, os, sys, tempfile, time, wave

def _voix(nom):
    from winrt.windows.media.speechsynthesis import SpeechSynthesizer
    vs = list(SpeechSynthesizer.all_voices)
    return next((v for v in vs if nom.lower() in v.display_name.lower() and v.language.lower().startswith("fr")), None), vs

def _secondes(x):
    try: return x.total_seconds()
    except AttributeError: return getattr(x, "duration", 0) / 1e7

def synthetiser(texte, voix="Paul", vitesse=1.0, hauteur=1.0, volume=1.0):
    from winrt.windows.media.speechsynthesis import SpeechSynthesizer
    from winrt.windows.storage.streams import DataReader
    async def go():
        s = SpeechSynthesizer(); v, _ = _voix(voix)
        if v is not None: s.voice = v
        o = s.options
        try: o.include_word_boundary_metadata = True
        except Exception: pass
        for k, val in (("speaking_rate", vitesse), ("audio_pitch", hauteur), ("audio_volume", volume)):
            try: setattr(o, k, val)
            except Exception: pass
        st = await s.synthesize_text_to_stream_async(texte)
        n = st.size; r = DataReader(st.get_input_stream_at(0)); await r.load_async(n)
        try: data = bytes(r.read_buffer(n))
        except Exception:
            data = bytearray(n); r.read_bytes(data); data = bytes(data)
        mots = []
        try:
            for tr in st.timed_metadata_tracks:
                for c in tr.cues:
                    try:
                        from winrt.windows.media.core import SpeechCue
                        c = c.as_(SpeechCue)
                    except Exception: pass
                    pos = getattr(c, "start_position_in_input", None)
                    if pos is not None: mots.append((_secondes(c.start_time), int(pos)))
        except Exception: pass
        return data, sorted(mots), (v.display_name if v is not None else "défaut")
    data, mots, nom = asyncio.run(go())
    f = tempfile.NamedTemporaryFile(prefix="marco_", suffix=".wav", delete=False); f.write(data); f.close()
    try:
        with wave.open(f.name) as w: duree = w.getnframes() / float(w.getframerate())
    except Exception: duree = len(texte) * 0.07
    return f.name, duree, mots, nom

def jouer(chemin, attendre=False):
    import winsound
    winsound.PlaySound(chemin, winsound.SND_FILENAME | (0 if attendre else winsound.SND_ASYNC))

def dire(texte, volume=1.0, vitesse=1.0):
    chemin, duree, _, _ = synthetiser(texte, volume=volume, vitesse=vitesse)
    jouer(chemin, attendre=True)
    try: os.remove(chemin)
    except Exception: pass
    return duree

if __name__ == "__main__":
    a = sys.argv[1:] or ["voix"]
    if a[0] == "voix":
        _, vs = _voix("paul"); print([(v.display_name, v.language, str(v.gender)) for v in vs])
    elif a[0] == "essai":
        t0 = time.time(); ch, d, mots, nom = synthetiser(a[1] if len(a) > 1 else "Salut Yado, c'est Marco.")
        print("voix", nom, "| durée", round(d, 2), "s | synthèse", round(time.time() - t0, 2), "s | mots", mots[:12])
        jouer(ch, attendre=True)
