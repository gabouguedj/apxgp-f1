# -*- coding: utf-8 -*-
"Voix d'Hortense (J-74)."
import comtypes, comtypes.client

def _hortense(v):
    voix = v.GetVoices()
    for i in range(voix.Count):
        if "hortense" in voix.Item(i).GetDescription().lower():
            return voix.Item(i)
    return None

def dire(texte, vitesse=0, volume=100, humeur=None):
    'Dit le texte (et attend la fin).'
    try:
        import voix_piper
        voix_piper.dire(texte, volume=max(0, min(100, volume)) / 100.0, vitesse=1 + vitesse * 0.06, humeur=humeur)
        return "Piper Marco (accent italien)", "sortie par defaut"
    except Exception:
        pass
    try:
        import voix_onecore
        voix_onecore.dire(texte, volume=max(0, min(100, volume)) / 100.0, vitesse=1 + vitesse * 0.06)
        return "Microsoft Paul (OneCore)", "sortie par defaut"
    except Exception:
        pass
    comtypes.CoInitialize()
    v = comtypes.client.CreateObject("SAPI.SpVoice")
    h = _hortense(v)
    if h is not None: v.Voice = h
    v.Rate, v.Volume = vitesse, volume
    sortie = v.AudioOutput.GetDescription()
    v.Speak(texte)
    return (h.GetDescription() if h is not None else "voix par defaut"), sortie

if __name__ == "__main__":
    print(dire("Bonjour Yado, coach prêt"))
