# -*- coding: utf-8 -*-
'LA VOIX PLUS NATURELLE DE MARCO .'
import hashlib, json, os, re, socket, subprocess, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); D = os.path.join(RAC, "voix", "pocket"); PH = os.path.join(RAC, "voix", "phrases"); PORT = 47811
PY = os.path.join(RAC, ".venv_voix", "Scripts", "python.exe"); NOMS = {"E": "charles", "F": "juergen", "G": "michael", "H": "george", "M": "marco"}; NIVEAU = 0.30; REPOS_S = 1200
def ecrit(t):
    """Les nombres en lettres, pour que la voix ne se trompe pas."""
    from bilan_tour import lettres
    t = re.sub(r"\d+", lambda m: lettres(int(m.group())) if int(m.group()) < 1000 else m.group(), t); return re.sub(r"\s+", " ", t.replace(" : ", ", ")).strip()
MARCO = os.environ.get("ACE_MARCO_DIR", "marco")
def fichier(voix, t): return os.path.join(PH, MARCO if voix == "marco" else voix, hashlib.md5(t.encode("utf-8")).hexdigest()[:16] + ".wav")
def demander(d, attente=4.0):
    with socket.create_connection(("127.0.0.1", PORT), 0.3) as s:
        s.settimeout(attente); s.sendall((json.dumps(d) + "\n").encode()); b = b""
        while not b.endswith(b"\n"):
            x = s.recv(4096)
            if not x: break
            b += x
    return json.loads(b)
def demarrer():
    try: return demander({"ping": 1}, 1.0)
    except Exception: pass
    if os.path.exists(PY): subprocess.Popen([PY.replace("python.exe", "pythonw.exe"), "-B", os.path.abspath(__file__), "serveur"], close_fds=True, creationflags=0x8 | 0x08000000 | 0x4000)
BLANC = .12
def bouts(t): return [x for x in re.split(r"(?<=[.!?])\s+", t) if x]
def trouver(x):
    """Le fichier d'un bout de remarque, avec ou sans son point final."""
    return next((f for f in (fichier("marco", y) for y in (x, x.rstrip("."), x.rstrip(".") + ".")) if os.path.exists(f)), None)
COLLE = r"([\w-]+|Le virage d.avant)\. (Entrée|Corde|Sortie|Parfait)"
_dc = {}
def serre(t):
    'Voir CLAUDE.md.'
    try: import conduite; return conduite.est(t)
    except Exception: return False
def duree_collee(texte):
    """La durée exacte, en secondes, de ce que fera assembler() ; None s'il manque un son. Chaque bout n'est lu qu'une fois."""
    import array, wave, voix_piper as VP
    t = ecrit(VP.dicible(texte)); B = bouts(t); s = 0.0; colle = re.match(COLLE, t); vite = not colle and serre(t)
    if vite and os.path.exists(fichier("marco", t)):
        with wave.open(fichier("marco", t)) as w: return w.getnframes() / w.getframerate()
    for b in B:
        if b not in _dc:
            f = trouver(b)
            if not f: return None
            with wave.open(f) as w: sr = w.getframerate(); q = array.array("h", w.readframes(w.getnframes()))
            n = len(q)
            while n > 1 and abs(q[n - 1]) < 500: n -= 1
            m = next((z for z in range(n) if abs(q[z]) >= 500), 0); _dc[b] = (len(q) / sr, (min(len(q), n + int(.03 * sr)) - max(0, m - int(.015 * sr))) / sr + .05)
        s += _dc[b][1] if colle else _dc[b][1] + .05 if vite else _dc[b][0] + (.10 if len(B) > 1 else 0)
    return s
def assembler(t):
    """« Tambourello, cinquante-six. Trop lent à la corde. » : les deux phrases prêtes, bout à bout, gardées comme une seule. None s'il en manque une."""
    import wave
    L = [trouver(x) for x in bouts(t)]
    if len(L) < 2 or not all(L): return None
    d = b""; p = None; vite = not re.match(COLLE, t) and serre(t)
    for k, x in enumerate(L):
        with wave.open(x) as w:
            if p and p != w.getparams()[:3]: return None
            p = w.getparams()[:3]; x_ = w.readframes(w.getnframes())
            if vite or re.match(COLLE, t):
                import array; q = array.array("h", x_); n = len(q)
                while n > 1 and abs(q[n - 1]) < 500: n -= 1
                m = next((z for z in range(n) if abs(q[z]) >= 500), 0)
                x_ = q[max(0, m - int(.015 * p[2])):n + int(.03 * p[2])].tobytes() + b"\0" * (int((.10 if vite else .05) * p[2]) * 2)
            d += (b"\0" * (int(.10 * p[2]) * p[1] * p[0]) if k and not vite and "Entrée," not in t and "Corde," not in t and "Sortie," not in t else b"") + x_
    f = fichier("marco", t); y = "%s.%d.part" % (f, os.getpid())
    with wave.open(y, "wb") as w: w.setnchannels(p[0]); w.setsampwidth(p[1]); w.setframerate(p[2]); w.writeframes(d)
    os.replace(y, f); return f
def patienter(texte, maxi_s=22):
    """Hors piste seulement (écran de chargement) : laisse le temps au moteur de faire la phrase. Vrai si elle est prête."""
    t = ecrit(texte); f = fichier("marco", t); t0 = time.time()
    while time.time() - t0 < maxi_s:
        if os.path.exists(f) or assembler(t): return True
        try: demander({"t": t, "voix": "marco"}, maxi_s)
        except (ConnectionRefusedError, socket.timeout, OSError): demarrer(); time.sleep(1.0)
    return os.path.exists(f)
def _pour_plus_tard(t, voix):
    try: demander({"t": t, "voix": voix}, 30.0)
    except (ConnectionRefusedError, OSError): demarrer()
    except Exception: pass
def wav(texte, voix):
    t = ecrit(texte); f = fichier(voix, t)
    if os.path.exists(f): return f
    if voix == "marco":
        g = assembler(t)
        if g: return g
        import threading; threading.Thread(target=_pour_plus_tard, args=(t, voix), daemon=True).start(); raise RuntimeError("pas encore prête")
    try: r = demander({"t": t, "voix": voix})
    except (ConnectionRefusedError, socket.timeout, OSError): demarrer(); raise
    if not r.get("f"): raise RuntimeError(r.get("erreur", "?"))
    return r["f"]
def finir(a, sr, niveau=None, plafond=.92):
    'Le niveau final .'
    import numpy as np
    from scipy.signal import butter, sosfiltfilt
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    a = np.asarray(a, "float64"); env = lambda x, ms: np.sqrt(uniform_filter1d(x * x, max(1, int(ms * sr / 1000))) + 1e-12)
    f = butter(4, 4500, "high", fs=sr, output="sos"); n = int(.008 * sr) | 1; niv = lambda x: np.sqrt((x[np.abs(x) > .02] ** 2).mean())
    for _ in range(3):
        a = a * (niveau or NIVEAU) * .9 / niv(a); h = sosfiltfilt(f, a); g = uniform_filter1d(np.minimum(1.0, .32 * niv(a) / env(h, 6)), int(.006 * sr)); a = a - h * (1 - g)
        g = np.minimum(1.0, plafond / np.maximum(np.abs(a), 1e-9)); g = uniform_filter1d(minimum_filter1d(g, n), n); a = a * g
    return np.clip(a, -plafond, plafond).astype("float32")
def moteur():
    """Charge le modèle et rend faire(texte, voix) -> fichier. Sert au serveur et à la préparation d'avance."""
    import wave, numpy as np, torch
    torch.set_num_threads(2)
    from pocket_tts import TTSModel
    m = TTSModel.load_model(config=os.path.join(ICI, "pocket_francais.yaml")); V = {}
    def faire(t, voix):
        f = fichier(voix, t)
        if os.path.exists(f): return f
        vraie = "juergen" if voix == "marco" else voix
        if vraie not in V: V[vraie] = m.get_state_for_audio_prompt(os.path.join(D, vraie + ".safetensors"))
        a = m.generate_audio(V[vraie], t).numpy().astype("float32")
        if voix == "marco":
            import voix_melodie as VM; a = VM.marco(a.astype("float64"), m.sample_rate, t).astype("float32")
        fort = np.abs(a) > 0.02; i = np.flatnonzero(fort)
        if not len(i): raise RuntimeError("silence")
        sr = m.sample_rate; a = a[max(0, i[0] - int(.03 * sr)):i[-1] + int(.12 * sr)]; fort = np.abs(a) > 0.02
        a = finir(a, sr)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with wave.open(f + ".part", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
        os.replace(f + ".part", f); open(os.path.join(os.path.dirname(f), "LISTE.txt"), "a", encoding="utf-8").write(os.path.basename(f) + " " + t + "\n"); return f
    return faire
def serveur():
    s = socket.socket(); s.bind(("127.0.0.1", PORT)); s.listen(8)
    faire = moteur(); s.settimeout(REPOS_S)
    while True:
        try: c, _ = s.accept()
        except socket.timeout: return
        try:
            c.settimeout(2); b = b""
            while not b.endswith(b"\n") and len(b) < 8000: b += c.recv(4096) or b"\n"
            d = json.loads(b)
            if d.get("stop"): c.sendall(b"{}\n"); return
            r = {"pret": 1} if d.get("ping") else {"f": faire(d["t"], d["voix"] if d["voix"] in NOMS.values() else "charles")}
        except Exception as e: r = {"erreur": repr(e)[:200]}
        try: c.sendall((json.dumps(r) + "\n").encode())
        except Exception: pass
        c.close()
def _dos(c): return os.path.join(RAC, "pluie", "circuits", c[6:]) if c.startswith("pluie/") else os.path.join(RAC, "circuits", c)
def phrases(circuit="imola"):
    """Toutes les phrases fixes d'un circuit : notes, annonces, remarques, chronos, pertes."""
    sys.path.insert(0, ICI); import parlotte as P, bilan_tour as B, voix_piper as VP
    d = json.load(open(os.path.join(_dos(circuit), "IDEAL_VIRAGES.json"), encoding="utf-8")); L = d["longueur_m"]; out = []; p = P.Parlotte()
    for f in d["virages"]:
        p.rep = P.reperes(f, L); out.append(P.rapports_dits(p.rep))
        for c in P.B:
            for mo in (("entree", "corde", "sortie") if "{ou}" in str(P.B[c]) else ("",)):
                for rg in ((1, 2, 3, 4, 5, 6) if "{rang}" in str(P.B[c]) else (3,)):
                    e = {"code": c, "valeur": rg, "unite": "rapport", "moment": mo}
                    out += [p._prend(c, "o", e), p._prend(c, "k", e)]; 
                    for k in range(len(P.B[c]["a"])):
                        p.tours[(c, "a")] = k; x = p._prend(c, "a", e); out += [f["dire"] + " : " + x + ".", x[0].upper() + x[1:] + "."]
        for n in range(40, 101): out.append("%s, %d." % (f["dire"], n))
        for k in range(1, 26): out.append("%s à gagner %s." % ((lambda t: t[0].upper() + t[1:])(B.dixiemes(k / 10)), B.a_dit({"virage": f["nom"], "dire": f["dire"]})))
    try: K = json.load(open(os.path.join(_dos(circuit), "CONSEILS_VIRAGES.json"), encoding="utf-8"))["virages"]
    except Exception: K = {}
    for f in d["virages"]:
        for x in (K.get(f["nom"].replace(" [C]", "")) or {}).get("conseils", []): out += [f["dire"] + " : " + x[0].lower() + x[1:], x]
    out += ["%d." % n for n in range(0, 101)] + ["%s, %s." % (nom, x) for _, nom in P.PHASES for x in sorted(set(P.RAFALE.values())) if x != "à fond trop tard" or nom == "Sortie"] + ["Parfait."] + sorted({P.rappel_(mo, c) for mo in P.LIEU for c in P.RAFALE}) + [a + (b if not a else b.lower()) + " " + c for a in ("Virage suivant, ", "") for b in P.ORDINAL.values() for c in ("à l'entrée.", "à la corde.")]
    out += P.BIEN["vert"] + P.BIEN["vert_pale"]
    import enchainement as EN; EC = EN.phrases(EN.lire(os.path.join(_dos(circuit))))
    import specialite as SP, multi_sujets as MS; out += SP.phrases(d["virages"], L) + EC + MS.phrases_neuves() + __import__("lignes_direct").toutes() + __import__("lecons").toutes() + __import__("stands_course").toutes() + __import__("programme").phrases() + ["On travaille %s." % x for x in ("le freinage", "la trajectoire", "la vitesse", "les rapports", "les gaz")] + ["Je te détaille tout.", "Le rapport avant, la note et le pire après."]
    out += P.BRAVO + ["Non valide.", "Le meilleur du jour.", "Meilleur tour de la séance.", "Ton meilleur aujourd'hui.", "Record !", "On est en piste.", "À toi !"]
    out += chronos(circuit)
    out += __import__("ecart_devant").phrases() + __import__("commandes_vocales").REPONSES
    out += __import__("troncons").phrases(_dos(circuit))
    out += __import__("decouverte_qualif").phrases(_dos(circuit))
    out += __import__("conduite").phrases(d["virages"], L)
    vu = set(); return [x for x in out if not (x in vu or vu.add(x))]
def chronos(circuit):
    'Les chronos dits en fin de tour :'
    import bilan_tour as B
    try: t = json.load(open(os.path.join(_dos(circuit), "TOUR_IA100.json"), encoding="utf-8"))["meilleur_s"]
    except Exception: t = 80.0
    return [B.dire_court(ms) + "." for ms in range(int(t * 9.9) * 100, int(t * 13) * 100, 100)]
def nouvelles(circuit):
    'Voir CLAUDE.md.'
    import parlotte as P, specialite as SP; d = json.load(open(os.path.join(_dos(circuit), "IDEAL_VIRAGES.json"), encoding="utf-8")); import enchainement as EN; L = set(__import__("lignes_direct").toutes() + __import__("lecons").toutes() + __import__("stands_course").toutes() + __import__("programme").phrases() + SP.phrases(d["virages"], d["longueur_m"]) + EN.phrases(EN.lire(os.path.join(_dos(circuit)))) + __import__("troncons").phrases(_dos(circuit)) + __import__("decouverte_qualif").phrases(_dos(circuit)))
    F = [x for x in phrases(circuit) if x in L or re.fullmatch(r"\d+\.|(Entrée|Corde|Sortie), .+|Parfait\.|(Virage suivant, )?\w+ (à l'entrée|à la corde)\.|La dernière fois, .+|On travaille .+|J'(ajoute|enlève) .+|On ne travaillait .+|Trois sujets, pas plus\.|Il me faut .+|Je te détaille tout\.|Le rapport avant.+", x)]
    try: plus = json.load(open(os.path.join(ICI, "SECRET_PHRASES_EN_PLUS.json"), encoding="utf-8"))["marco"]
    except Exception: plus = []
    plus = plus + __import__("conduite").phrases(d["virages"], d["longueur_m"]) + chronos(circuit); G = set(F); return F + [x for x in plus if x not in G]
def equipe(circuit, part, sur):
    """Préparation d'avance à plusieurs (jeu fermé) : cet ouvrier fait les phrases part, part + sur, part + 2 sur… S'arrête dès que le jeu s'ouvre. Une fois tout fait, le circuit est inscrit dans PRETS.json."""
    phrases_ = nouvelles if os.environ.get("ACE_NOUVELLES") else phrases; L = phrases_(circuit); L = [x for x in L if not os.path.exists(fichier("marco", ecrit(x)))]; M = L[part::sur]; t0 = time.time(); faire = moteur(); n = 0
    for x in M:
        if n % 10 == 0 and (os.path.exists(os.path.join(RAC, "MODE_ACTIF")) or "AssettoCorsaEVO.exe" in subprocess.run(["tasklist", "/fi", "imagename eq AssettoCorsaEVO.exe", "/fo", "csv", "/nh"], capture_output=True, text=True, creationflags=0x08000000).stdout): print("jeu ouvert : arrêt", flush=True); return
        try: faire(ecrit(x), "marco"); n += 1
        except Exception as e: print("ratée", x, repr(e)[:100], flush=True)
        if n % 25 == 0: print(circuit, part, n, "sur", len(M), "en %.0f s" % (time.time() - t0), flush=True)
    reste = [x for x in phrases_(circuit) if not os.path.exists(fichier("marco", ecrit(x)))]; print(circuit, "ouvrier", part, "fini, il en reste", len(reste), flush=True)
    if len(reste) <= 5:
        f = os.path.join(PH, MARCO, "PRETS.json")
        try: p = json.load(open(f))
        except Exception: p = []
        q = "%s.%d" % (f, os.getpid())
        for _ in range(20):
            try:
                try: p = json.load(open(f))
                except FileNotFoundError: p = []
                with open(q, "w") as h: json.dump(sorted(set(p) | {circuit}), h)
                os.replace(q, f); break
            except (OSError, ValueError): time.sleep(.2 + .1 * part)
def preparer(voix):
    ok = rate = 0; t0 = time.time(); demarrer()
    for _ in range(60):
        try: demander({"ping": 1}, 1.0); break
        except Exception: time.sleep(1)
    for x in phrases():
        if os.path.exists(os.path.join(RAC, "MODE_ACTIF")): print("Yado joue : arrêt"); break
        try: wav(x, voix); ok += 1
        except Exception as e: rate += 1; print(x, repr(e)[:80])
    print("phrases prêtes", ok, "ratées", rate, "en", round(time.time() - t0), "s")
if __name__ == "__main__":
    a = sys.argv[1:]; sys.path.insert(0, ICI)
    if a[:1] == ["serveur"]: serveur()
    elif a[:1] == ["preparer"]: preparer(a[1])
    elif a[:1] == ["equipe"]: [equipe(c, int(a[2]), int(a[3])) for c in a[1].split(",")]
    elif a[:1] == ["stop"]: print(demander({"stop": 1}))
    elif a[:1] == ["compter"]: l = phrases(); print(len(l), l[:3], l[-2:])
    elif a[:1] == ["essai"]:
        demarrer()
        for _ in range(60):
            try: demander({"ping": 1}, 1.0); break
            except Exception: time.sleep(1)
        for x in a[2:]:
            t = time.time(); f = wav(x, a[1]); d = time.time() - t; t = time.time(); wav(x, a[1]); print("%.2f s, puis %.3f s" % (d, time.time() - t), ecrit(x), os.path.getsize(f) // 48, "ms")
