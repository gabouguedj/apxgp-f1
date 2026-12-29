# -*- coding: utf-8 -*-
'ENREGISTRER SA PARTIE .'
import ctypes as C, json, os, shutil, subprocess, sys, threading, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); sys.path[:0] = [ICI, os.path.join(A, "coach"), os.path.join(A, "lanceur")]
ORDRE, ETAT, JOURNAL = (os.path.join(ICI, "enregistreur_" + x) for x in ("ordre.json", "etat.json", "video.log")); MICRO = os.path.join(ICI, "enregistreur_micro.json"); MODE = os.path.join(A, "MODE_ACTIF"); SANS = 0x08000000
R = {"actif": True, "images_s": 60, "qualite": 25, "debit_maxi_mbit": 50, "sous_le_retro": 5, "gain_micro": 1.0, "hauteur": 26, "replie_s": 0.9, "haut": 0.1525, "decalage_son_s": 0.0, "avance_s": 1.5, "place_mini_go": 20}
def note(x):
    try: open(JOURNAL, "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + x + "\n")
    except OSError: pass
def regler():
    try: R.update(json.load(open(os.path.join(ICI, "enregistreur_reglages.json"), encoding="utf-8")))
    except Exception: pass
def dossier():
    b = C.create_unicode_buffer(300); C.windll.shell32.SHGetFolderPathW(None, 14, None, 0, b); d = os.path.join(b.value or os.path.join(os.path.expanduser("~"), "Videos"), "Carriere F1"); os.makedirs(d, exist_ok=True); return d
def ffmpeg():
    for p in (os.path.expandvars(r"%USERPROFILE%\scoop\apps\ffmpeg\current\bin\ffmpeg.exe"), shutil.which("ffmpeg")):
        if p and os.path.exists(p): return p
    raise FileNotFoundError("ffmpeg")
def circuit():
    try:
        from lecteur_telemetrie import lire_bloc; from structures_acevo import Statique
        t = lire_bloc("Local\\acevo_pmf_static", Statique); n = next(getattr(t, k) for k in ("track", "track_name", "circuit") if hasattr(t, k)).decode(errors="replace").strip("\x00 "); return "".join(c for c in n if c.isalnum() or c in " -")[:40].strip() or "Partie"
    except Exception: return "Partie"
def micro(v=None):
    'Voir CLAUDE.md.'
    if v is not None: tmp = MICRO + ".part"; json.dump({"micro": bool(v), "quand": time.strftime("%Y-%m-%d %H:%M:%S")}, open(tmp, "w")); os.replace(tmp, MICRO); return bool(v)
    try: return bool(json.load(open(MICRO))["micro"])
    except Exception: return False
def ordre(o): tmp = ORDRE + ".part"; json.dump({"ordre": o, "t": time.time()}, open(tmp, "w")); os.replace(tmp, ORDRE)
class Film:
    """Un enregistrement en cours."""
    def __init__(s, fichier=None):
        import capture_son, win32pipe; s.tuyau = r"\\.\pipe\ace_son_%d_%d" % (os.getpid(), int(time.time() * 1000)); s.tp = win32pipe.CreateNamedPipe(s.tuyau, 2, 0, 1, 1 << 20, 0, 0, None); s.relie = threading.Event(); s.f = fichier or os.path.join(dossier(), "%s %s.mp4" % (circuit(), time.strftime("%Y-%m-%d %Hh%Mm%S"))); s.t0 = time.time() + R["avance_s"]; p0 = time.perf_counter() + R["avance_s"]; s.err = open(JOURNAL, "ab"); d = R["decalage_son_s"]
        a = [ffmpeg(), "-hide_banner", "-loglevel", "warning", "-y", "-copyts"] + (["-itsoffset", "%.3f" % d] if d else []) + ["-thread_queue_size", "4096", "-probesize", "32", "-analyzeduration", "0", "-f", "f32le", "-ar", "48000", "-ch_layout", "stereo", "-i", s.tuyau, "-f", "lavfi", "-i", "ddagrab=output_idx=0:framerate=%d:draw_mouse=0,setpts=(RTCTIME-%d)/1000000/TB,select=gte(t\\,0)" % (min(240, 2 * R["images_s"]), int(s.t0 * 1e6)),
             "-map", "1:v", "-map", "0:a", "-fps_mode", "cfr", "-r", str(R["images_s"]), "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", str(R["qualite"]), "-b:v", "0", "-maxrate", "%dM" % R["debit_maxi_mbit"], "-bufsize", "%dM" % (2 * R["debit_maxi_mbit"]), "-g", str(2 * R["images_s"]), "-c:a", "aac", "-b:a", "192k", "-movflags", "+frag_keyframe+empty_moov+default_base_moof", s.f]
        s.p = subprocess.Popen(a, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=s.err, creationflags=SANS); threading.Thread(target=s._relier, daemon=True).start(); s.son = capture_son.Capture(s._ecrire); s.son.gain_micro = R["gain_micro"]; s.son.demarrer(p0); s.son.micro(micro()); note("DÉBUT " + s.f + " | sorties son %s" % s.son.S)
    def _relier(s):
        import win32pipe
        try: win32pipe.ConnectNamedPipe(s.tp, None)
        except Exception as e: note("tuyau du son : %r" % e)
        s.relie.set()
    def _ecrire(s, b):
        """Le son passe par un tuyau à part ; l'entrée normale de ffmpeg sert à lui dire « q » (finir proprement)."""
        import win32file
        if not s.relie.wait(20): raise TimeoutError("ffmpeg n'a pas ouvert le son")
        win32file.WriteFile(s.tp, b)
    def vivant(s): return s.p.poll() is None
    def arreter(s):
        try: s.p.stdin.write(b"q\n"); s.p.stdin.flush()
        except OSError: pass
        for _ in range(100):
            if not s.vivant(): break
            time.sleep(0.05)
        s.son.arreter()
        try: s.p.stdin.close(); s.tp.Close()
        except Exception: pass
        try: c = s.p.wait(20)
        except subprocess.TimeoutExpired: s.p.terminate(); c = "forcé"
        o = os.path.getsize(s.f) if os.path.exists(s.f) else 0; note("FIN code %s, %.0f s, %.0f Mo, son %s %s" % (c, time.time() - s.t0, o / 1e6, s.son.vus, s.son.erreurs)); return c == 0 and o > 50000
def chauffer():
    """Le premier démarrage de ffmpeg prend plusieurs secondes (lecture du programme, carte graphique) : on le fait une fois à vide, quand la vignette arrive."""
    try: subprocess.run([ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "ddagrab=framerate=30", "-frames:v", "3", "-c:v", "h264_nvenc", "-f", "null", "-"], creationflags=SANS | 0x4000, timeout=60); note("ffmpeg prêt")
    except Exception as e: note("ffmpeg : %r" % e)

CLE = "#010203"
LARGEURS = (("debut", 5.3), ("fin", 2.9), ("micro", 3.4), ("photo", 3.7), ("son", 3.0)); ENTRE = .22
def places(h):
    """[(nom, début, fin)] en points : les morceaux de la barre dépliée, de gauche à droite."""
    x = 0.0; out = []
    for n, l in LARGEURS: out.append((n, int(x), int(x + l * h))); x += (l + ENTRE) * h
    return out
def largeur_barre(h): return places(h)[-1][2]
def zone(x, h): return next((n for n, a, b in places(h) if a <= x < b), None)
LIGNES_SON = (("jeu", "JEU", (64, 200, 224)), ("marco", "MARCO", (255, 92, 108)), ("voiture", "VOITURE", (255, 190, 60)))
def cadre_son(h): b = largeur_barre(h); return b - int(11.5 * h), int(1.18 * h), b, int(1.18 * h) + int(4.1 * h)
def rail(h): a, _, b, _ = cadre_son(h); return a + int(3.4 * h), b - int(3.0 * h)
def ligne_son(y, h): _, a, _, b = cadre_son(h); i = int((y - a - .25 * h) // (1.2 * h)); return LIGNES_SON[i][0] if a <= y < b and 0 <= i < 3 else None
NOIR_, ROUGE_, VERT_, GRIS_, CLAIR_ = (20, 23, 32), (226, 38, 54), (24, 158, 82), (150, 157, 175), (255, 255, 255)
def _F(px): from PIL import ImageFont; return ImageFont.truetype(os.path.join(ICI, "polices", "Saira-Bold.ttf"), int(px))
def dessiner_rond(d, film_s, mic=False):
    """L'icône repliée : un point rouge dans un anneau blanc ; en rouge vif, et qui bat, quand ça enregistre ; un point vert si le micro est dans le film."""
    from PIL import Image, ImageDraw
    k = 4; D = d * k; im = Image.new("RGB", (D, D), (1, 2, 3)); g = ImageDraw.Draw(im); c = D / 2; en = film_s is not None; bat = en and int(film_s * 2) % 2 == 0
    def rond(r, f, x=c, y=c): g.ellipse((x - r, y - r, x + r, y + r), fill=f)
    rond(c - 1, CLAIR_ if bat else ROUGE_ if en else (88, 96, 118)); rond(c * .87, (150, 12, 28) if en and not bat else ROUGE_ if en else NOIR_); rond(c * .56, CLAIR_); rond(c * .44, ROUGE_ if en else NOIR_); rond(c * .3, CLAIR_ if en else (255, 70, 70))
    if mic and en: rond(c * .26, NOIR_, D * .82, D * .82); rond(c * .19, (60, 230, 130), D * .82, D * .82)
    return im.resize((d, d), Image.LANCZOS)
def dessiner_barre(h, film_s, sur, dit=None, mic=False, sons=None, tenu=None, photo=None):
    """La barre dépliée. sons : None (tiroir fermé) ou {jeu, marco, voiture : 0 à 1} ; tenu : le curseur qu'il tire. photo : None, « … », « GARDÉE » ou « RATÉE »."""
    from PIL import Image, ImageDraw
    k = 3; H = h * k; L = [(n, a * k, b * k) for n, a, b in places(h)]; ht = cadre_son(h)[3] if sons else h; im = Image.new("RGB", (largeur_barre(h) * k, ht * k), (1, 2, 3)); d = ImageDraw.Draw(im); en = film_s is not None; cy = H / 2; f = _F(H * .52); P = {n: (a, b) for n, a, b in L}; survol = (58, 64, 80)
    def fond(n, c): a, b = P[n]; d.rounded_rectangle((a, 0, b - 1, H - 1), H // 2, fill=c, outline=None if c != NOIR_ else (52, 58, 74), width=max(1, k)); return a
    a = fond("debut", (120, 18, 30) if en else survol if sur == "debut" else NOIR_); r = H * .2; cx = a + H * .6
    if not en or int(film_s * 2) % 2 == 0: d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 70, 70))
    d.text((a + H * 1.02, cy), dit or ("%d:%02d" % divmod(int(film_s), 60) if en else "ENREGISTRER"), font=f, fill=CLAIR_, anchor="lm")
    a = fond("fin", ((255, 92, 92) if sur == "fin" else ROUGE_) if en else NOIR_); c = CLAIR_ if en else (110, 117, 135); x = a + H * .62; q = H * .17; d.rectangle((x - q, cy - q, x + q, cy + q), fill=c); d.text((x + H * .4, cy), "STOP", font=f, fill=c, anchor="lm")
    a = fond("micro", ((44, 190, 104) if sur == "micro" else VERT_) if mic else survol if sur == "micro" else NOIR_); c = CLAIR_ if mic else GRIS_; x = a + H * .66; e = max(2, int(H * .07))
    d.rounded_rectangle((x - H * .11, H * .2, x + H * .11, H * .56), int(H * .11), fill=c); d.arc((x - H * .2, H * .28, x + H * .2, H * .68), 0, 180, fill=c, width=e); d.line((x, H * .67, x, H * .8), fill=c, width=e)
    if not mic: d.line((x - H * .26, H * .2, x + H * .26, H * .8), fill=(255, 92, 92), width=e)
    d.text((x + H * .4, cy), "MICRO", font=f, fill=c, anchor="lm")
    cf = {None: survol if sur == "photo" else NOIR_, "…": CLAIR_, "RATÉE": ROUGE_}.get(photo, VERT_); a = fond("photo", cf); c = NOIR_ if photo == "…" else CLAIR_; x = a + H * .76
    d.rounded_rectangle((x - H * .32, H * .31, x + H * .32, H * .75), int(H * .09), fill=c); d.rectangle((x - H * .13, H * .22, x + H * .13, H * .34), fill=c); d.ellipse((x - H * .155, H * .53 - H * .155, x + H * .155, H * .53 + H * .155), fill=cf); d.ellipse((x - H * .08, H * .45, x + H * .08, H * .61), fill=c)
    d.text((x + H * .5, cy), photo or "PHOTO", font=f, fill=c, anchor="lm")
    a = fond("son", (64, 200, 224) if sons else survol if sur == "son" else NOIR_); c = NOIR_ if sons else CLAIR_; x = a + H * .6; d.polygon((x - H * .26, cy - H * .1, x - H * .13, cy - H * .1, x + H * .03, cy - H * .25, x + H * .03, cy + H * .25, x - H * .13, cy + H * .1, x - H * .26, cy + H * .1), fill=c); d.arc((x - H * .1, cy - H * .2, x + H * .26, cy + H * .2), -55, 55, fill=c, width=e); d.text((x + H * .5, cy), "SON", font=f, fill=c, anchor="lm")
    if sons:
        a, y0, b, y1 = (z * k for z in cadre_son(h)); d.rounded_rectangle((a, y0, b - 1, y1 - 1), int(H * .5), fill=NOIR_, outline=(52, 58, 74), width=k); ra, rb = (z * k for z in rail(h)); g = _F(H * .58)
        for i, (cle, t, co) in enumerate(LIGNES_SON):
            cy = y0 + H * (.25 + 1.2 * i + .6); v = sons[cle]; x = ra + (rb - ra) * v; d.text((a + H * .5, cy), t, font=g, fill=co, anchor="lm"); d.rounded_rectangle((ra, cy - H * .1, rb, cy + H * .1), int(H * .1), fill=(70, 77, 95)); d.rounded_rectangle((ra, cy - H * .1, max(ra + H * .1, x), cy + H * .1), int(H * .1), fill=co); r = H * (.42 if tenu == cle else .35); d.ellipse((x - r, cy - r, x + r, cy + r), fill=CLAIR_); d.text((b - H * .5, cy), "%d %%" % round(100 * v), font=g, fill=CLAIR_, anchor="rm")
    return im.resize((largeur_barre(h), ht), Image.LANCZOS)
def prendre_photo(sw, sh, chemin=None):
    """L'écran du jeu, avec nos vignettes (cette barre-ci ne se voit pas). Rend le fichier, ou lève une erreur."""
    from PIL import ImageGrab
    im = ImageGrab.grab(bbox=(0, 0, sw, sh), include_layered_windows=True).convert("RGB")
    if max(b for _, b in im.resize((64, 36)).getextrema()) < 8: raise ValueError("image noire")
    f = chemin or os.path.join(dossier(), "%s %s.jpg" % (circuit(), time.strftime("%Y-%m-%d %Hh%Mm%S"))); im.save(f + ".part", "JPEG", quality=95, subsampling=0); os.replace(f + ".part", f); return f
class Vignette:
    def __init__(s):
        import tkinter as tk, panneau_resident as PR; from PIL import ImageTk
        s.PR, s.IT, U = PR, ImageTk, PR.U; s.sw, s.sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); s.gare = min(0, U.GetSystemMetrics(76)) - 3000; s.premier = PR.Premier(); s.film = None; s.sur = None; s.dit = None; s.cle = None; s.visible = False; s.vu = time.time(); s.tj = 0; s.to = time.time(); s.te = 0; s.occupe = False; s.mic = micro(); s.mesure = None; s.ouvert = False; s.ouvert_le = 0.0; s.photo_ = None; s.tenu = False; s.dessus = 0.0; s.haut_ = 1; s.y_ = 0
        import reglages; s.RG = reglages; s.son_ = None; s.tenu = None; s.t_son = 0.0
        r = s.root = tk.Tk(); r.overrideredirect(True); r.configure(bg=CLE); r.geometry("10x10+%d+0" % s.gare); r.wm_attributes("-topmost", True); r.wm_attributes("-transparentcolor", CLE); s.c = tk.Canvas(r, bg=CLE, highlightthickness=0, cursor="hand2"); s.c.pack(fill="both", expand=True); r.update_idletasks()
        s.h = U.GetParent(r.winfo_id()); U.SetWindowLongPtrW(s.h, -20, U.GetWindowLongPtrW(s.h, -20) | 0x80000 | 0x08000000 | 0x80 | 0x8); v = U.GetWindowLongPtrW(s.h, -4); s.proc = PR.PROC(lambda h, m, w, l: 3 if m == 0x21 else U.CallWindowProcW(v, h, m, w, l)); U.SetWindowLongPtrW(s.h, -4, C.cast(s.proc, PR.P).value)
        C.windll.user32.SetWindowDisplayAffinity.argtypes = [C.c_void_p, C.c_uint]; note("vignette hors de la vidéo : %s" % bool(C.windll.user32.SetWindowDisplayAffinity(s.h, 0x11)))
        s.c.bind("<Button-1>", s.clic); s.c.bind("<Motion>", s.bouge); s.c.bind("<B1-Motion>", s.bouge); s.c.bind("<ButtonRelease-1>", s.lache); s.c.bind("<Leave>", lambda e: setattr(s, "sur", None))

    def valeur(s, x): a, b = rail(s.haut_); return max(0.0, min(1.0, (x - a) / max(1, b - a)))
    def garder(s, fin=False):
        """Le son suit la souris, tout de suite."""
        t = time.time()
        if s.tenu and s.son_ and (fin or t - s.t_son > .12):
            s.t_son = t
            try: s.RG.son(s.tenu, s.son_[s.tenu])
            except OSError: pass
    def clic(s, e):
        if not s.ouvert: s.bouge(e); return
        if time.time() - s.ouvert_le < .3: return
        q = ligne_son(e.y, s.haut_) if s.son_ and e.y >= s.haut_ and e.x >= cadre_son(s.haut_)[0] else None
        if q: s.tenu = q; s.bouge(e); return
        z = s.zone(e.x) if e.y < s.haut_ else None
        if z == "son": s.son_ = None if s.son_ else s.RG.sons(); s.dessus = time.time(); s.peindre()
        elif z: s.agir(z)
    def bouge(s, e):
        s.dessus = time.time()
        if s.tenu: s.son_[s.tenu] = s.valeur(e.x); s.garder()
        elif not s.ouvert: s.ouvert = True; s.ouvert_le = time.time(); s.sur = None; s.son_ = None; s.peindre(); return
        s.sur = s.zone(e.x) if e.y < s.haut_ else None; s.peindre()
    def lache(s, e):
        if s.tenu: s.garder(True); note("son %s : %d %%" % (s.tenu, round(100 * s.son_[s.tenu]))); s.tenu = None; s.peindre()
    def dedans(s):
        """La vraie souris est-elle sur la ligne ? (« Leave » n'arrive pas toujours quand la fenêtre change de taille)"""
        q = (C.c_long * 2)()
        try: C.windll.user32.GetCursorPos(C.byref(q)); x, y = s.root.winfo_rootx(), s.root.winfo_rooty(); return x <= q[0] < x + s.total() and y - 4 <= q[1] < y + s.hauteur() + 4
        except Exception: return False
    def total(s): return largeur_barre(s.haut_) if s.ouvert else s.haut_
    def hauteur(s): return cadre_son(s.haut_)[3] if s.ouvert and s.son_ else s.haut_
    def peindre(s, force=False):
        """Dessine l'icône ou la barre ; ne refait l'image que si quelque chose a changé."""
        if not getattr(s, "vois", False): return
        t = time.time(); h = s.haut_; fs = max(0.0, t - s.film.t0) if s.film else None; dit = s.dit[0] if s.dit and t < s.dit[1] else "…" if s.occupe else None; ph = s.photo_[0] if s.photo_ and t < s.photo_[1] else None; tic = fs is not None and int(fs * 2)
        cle = (s.ouvert, h, bool(s.ouvert and s.son_), fs is not None, tic) + ((s.sur, dit, s.mic, tuple(round(v, 3) for v in s.son_.values()) if s.son_ else None, s.tenu, ph) if s.ouvert else (s.mic,))
        if cle == s.cle and not force: return
        im = dessiner_barre(h, fs, s.sur, dit, s.mic, s.son_, s.tenu, ph) if s.ouvert else dessiner_rond(h, fs, s.mic)
        s.photo = s.IT.PhotoImage(im); s.c.delete("all"); s.c.create_image(0, 0, image=s.photo, anchor="nw"); change = cle[:3] != (s.cle or (None, None, None))[:3]; s.cle = cle
        if change and s.visible: s.PR.U.SetWindowPos(s.h, s.PR.P(-1), (s.sw - s.total()) // 2, s.y_, s.total(), s.hauteur(), 0x0010 | 0x0200)
    def zone(s, x): return zone(x, s.haut_)
    def declencher(s):
        """La photo : un éclair blanc sur le bouton, puis « GARDÉE » en vert."""
        if s.photo_ and s.photo_[0] == "…": return
        s.photo_ = ("…", time.time() + 15); s.ouvert = True; s.dessus = time.time(); s.peindre()
        def f():
            try: g = prendre_photo(s.sw, s.sh); s.photo_ = ("GARDÉE", time.time() + 1.8); note("photo " + g)
            except Exception as e: s.photo_ = ("RATÉE", time.time() + 3); note("photo impossible : %r" % e)
            s.dessus = time.time()
        threading.Thread(target=f, daemon=True).start()
    def dire(s, t, d=2.5): s.dit = (t, time.time() + d); s.ouvert = True; s.dessus = time.time() + d - R["replie_s"]
    def agir(s, o):
        if o in ("micro", "micro_oui", "micro_non"):
            s.mic = micro(not s.mic if o == "micro" else o == "micro_oui"); note("micro %s" % ("allumé" if s.mic else "éteint"))
            if s.film: s.film.son.micro(s.mic)
            return
        if o == "photo": s.declencher(); return
        if s.occupe: return
        if o == "quitter" and not s.film: note("quitter"); s.root.after(50, s.root.destroy); s.fini = True; return
        if o == "debut" and not s.film:
            if shutil.disk_usage(dossier()).free < R["place_mini_go"] * 1e9: s.dire("DISQUE PLEIN"); note("refusé : disque presque plein"); return
            try: s.film = Film()
            except Exception as e: s.film = None; s.dire("IMPOSSIBLE"); note("début impossible : %r" % e)
        elif o == "fin" and s.film:
            f, s.film = s.film, None; s.occupe = True
            def fin(): ok = f.arreter(); s.occupe = False; s.dire("ENREGISTRÉ" if ok else "RATÉ", 3)
            threading.Thread(target=fin).start()
    def haut(s, u):
        """Juste sous le rétroviseur : sa place mesurée ; tant qu'on ne l'a pas mesurée, la place supposée, et la mesure se fait toute seule au premier tour."""
        import place_retro as PL
        if s.mesure is None:
            s.place = PL.lire(s.sw, s.sh); s.mesure = threading.Event()
            if not s.place or s.place["reglage"] != PL.reglage_jeu(): threading.Thread(target=s._mesurer, args=(PL,), daemon=True).start()
        return int(s.place["bas"] + R["sous_le_retro"] * u) if s.place else int(R["haut"] * s.sh)
    def _mesurer(s, PL):
        from lecteur_telemetrie import lire_bloc; from structures_acevo import Physique
        def roule():
            if getattr(s, "fini", False): return None
            try: return bool(s.vois and s.premier.r and lire_bloc("Local\\acevo_pmf_physics", Physique).speed_kmh > 60)
            except Exception: return False
        try: s.place = PL.mesurer(s.sw, s.sh, roule, note) or s.place
        except Exception as e: note("mesure du rétroviseur : %r" % e)
    def tour(s):
        t = time.time(); regler()
        if t - s.tj > 8:
            s.tj = t
            if s.PR.jeu_ouvert(): s.vu = t
            elif s.film: note("jeu fermé : arrêt"); s.agir("fin")
            if t - s.vu > 180 and not s.film and not s.occupe: s.root.destroy(); return
            if s.film and shutil.disk_usage(dossier()).free < R["place_mini_go"] * 1e9: note("disque presque plein : arrêt"); s.agir("fin")
        try: o = json.load(open(ORDRE)); (o["t"] > s.to) and (setattr(s, "to", o["t"]), s.agir(o["ordre"]))
        except Exception: pass
        if s.film and not s.film.vivant(): note("ffmpeg s'est arrêté tout seul"); f, s.film = s.film, None; f.arreter(); s.dire("COUPÉ", 4)
        if t - s.te > 1: s.te = t; tmp = ETAT + ".part"; json.dump({"enregistre": bool(s.film), "depuis": s.film.t0 if s.film else None, "fichier": s.film.f if s.film else None, "micro": s.mic, "t": t}, open(tmp, "w")); os.replace(tmp, ETAT)
        voir = R["actif"] and (os.path.exists(MODE) or s.film) and (s.premier() or s.film); u = s.sh / 1080; h = int(R["hauteur"] * u); s.haut_ = h; s.vois = voir; y = s.y_ = s.haut(u)
        if s.ouvert and not s.tenu:
            if voir and s.dedans(): s.dessus = t
            elif t - s.dessus > R["replie_s"]: s.ouvert = False; s.sur = None; s.son_ = None
        s.peindre()
        if voir != s.visible or voir and t - getattr(s, "tp", 0) > 2: s.tp = t; s.PR.U.SetWindowPos(s.h, s.PR.P(-1), (s.sw - s.total()) // 2 if voir else s.gare, y, s.total(), s.hauteur(), 0x0010 | 0x0200); s.visible = voir
        if not getattr(s, "fini", False): s.root.after(120, s.tour)
def main():
    import panneau_resident as PR
    m = PR.K.CreateMutexW(None, False, "Atelier_ACE_enregistreur_video")
    if not m or C.get_last_error() == 183: return
    try: C.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    regler(); v = Vignette(); note("départ"); threading.Thread(target=chauffer, daemon=True).start(); v.tour(); v.root.mainloop(); note("fin du programme")
if __name__ == "__main__":
    if sys.argv[1:2] in (["debut"], ["fin"], ["photo"], ["quitter"], ["micro_oui"], ["micro_non"]): ordre(sys.argv[1])
    elif sys.argv[1:2] == ["essai"]: regler(); f = Film(sys.argv[3] if len(sys.argv) > 3 else None); time.sleep(float(sys.argv[2])); print("ok", f.arreter(), f.f, os.path.getsize(f.f), f.son.S, f.son.vus, f.son.erreurs)
    elif sys.argv[1:2] == ["dessin"]:
        from PIL import Image
        im = Image.new("RGB", (1300, 420), (90, 110, 140)); [im.paste(dessiner_rond(52, *a), (32 + 80 * i, 20)) for i, a in enumerate(((None,), (75.2, True), (75.6, False)))]; [im.paste(dessiner_barre(52, *a), (32, 100 + 75 * i)) for i, a in enumerate(((None, None), (75.2, "fin", None, True, None, None, "GARDÉE"), (None, None, None, False, {"jeu": 1.0, "marco": .7, "voiture": .55}, "marco")))]; im.save(sys.argv[2])
    else: main()
