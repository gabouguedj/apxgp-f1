# -*- coding: utf-8 -*-
'SUIVI DU JOURNAL DU JEU , lecture seule :'
import glob, json, os, re, time
DOSSIER = os.path.join(os.environ.get("USERPROFILE", ""), "Saved Games", "ACE", "Logs")
REGLES = [(re.compile(r"request made GameModeRequestStart\b"), "debut"), (re.compile(r"END_SESSS?ION|request made GameModeRequestTerminateSession"), "fin"), (re.compile(r"request made GameModeRequestExit\b"), "menu"),
          (re.compile(r"\[Monitor\] window placed|window placed: mode"), "fenetre"), (re.compile(r"Splash setting step to logo"), "intro"), (re.compile(r"Splash setting step to disclaimer"), "avert"),
          (re.compile(r"Splash end\b"), "fin_intro"), (re.compile(r"rootpage PitlanePage"), "stands")]
CMD = re.compile(r"\[Atelier ACE\] CMD (\{.*?\})\s*$")
class Suivi:
    def __init__(s, dossier=DOSSIER, depuis_le_debut=True): s.d = dossier; s.f = None; s.pos = 0; s.reste = b""; s.t = 0; s.tout = depuis_le_debut
    def lire(s):
        out = []; t = time.time()
        if t - s.t > 2 or s.f is None:
            s.t = t; l = glob.glob(os.path.join(s.d, "log-*.txt")); f = max(l, key=os.path.getmtime) if l else None
            if f and f != s.f:
                premier = s.f is None; s.f = f; s.reste = b""; s.pos = 0 if s.tout or not premier else os.path.getsize(f); out.append(("jeu", os.path.basename(f)))
        if not s.f: return out
        try:
            if os.path.getsize(s.f) <= s.pos: return out
            with open(s.f, "rb") as h: h.seek(s.pos); b = h.read(); s.pos = h.tell()
        except OSError: return out
        l = (s.reste + b).split(b"\n"); s.reste = l.pop()[-20000:]
        for x in l:
            x = x[:4000].decode("utf-8", "replace").rstrip()
            m = CMD.search(x)
            if m:
                try: out.append(("cmd", json.loads(m.group(1))))
                except ValueError: pass
                continue
            for r, nom in REGLES:
                if r.search(x): out.append((nom,)); break
        return out
