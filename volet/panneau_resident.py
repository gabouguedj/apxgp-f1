# -*- coding: utf-8 -*-
'PANNEAU DE GAUCHE RESIDENT .'
import ctypes as C, json, os, sys, threading, time
from ctypes import wintypes as W
T_PROC = float(os.environ.get("ACE_T0", 0)) or time.time()
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
sys.path.insert(0, ICI); sys.path.insert(0, os.path.join(A, "coach"))
from bouton_panneau import EVENEMENT, JEU, jeu_ouvert
import carte_volet as CV
import panneau_menu as PM, ordres_panneau as OP
U = C.WinDLL("user32"); K = C.WinDLL("kernel32", use_last_error=True); P = C.c_void_p
for f, r, a in ((U.SetWindowPos, W.BOOL, [P, P, C.c_int, C.c_int, C.c_int, C.c_int, C.c_uint]), (U.GetParent, P, [P]), (U.GetForegroundWindow, P, []), (U.GetActiveWindow, P, []),
                (U.GetWindowThreadProcessId, W.DWORD, [P, C.POINTER(W.DWORD)]), (U.GetWindowLongPtrW, C.c_ssize_t, [P, C.c_int]), (U.SetWindowLongPtrW, C.c_ssize_t, [P, C.c_int, C.c_ssize_t]),
                (U.SendMessageW, C.c_ssize_t, [P, C.c_uint, C.c_size_t, C.c_ssize_t]), (U.CallWindowProcW, C.c_ssize_t, [P, P, C.c_uint, C.c_size_t, C.c_ssize_t]), (K.CreateEventW, P, [P, W.BOOL, W.BOOL, W.LPCWSTR]), (K.WaitForSingleObject, W.DWORD, [P, W.DWORD]),
                (K.CreateMutexW, P, [P, W.BOOL, W.LPCWSTR]), (K.OpenProcess, P, [W.DWORD, W.BOOL, W.DWORD]), (K.CloseHandle, W.BOOL, [P]), (K.SetEvent, W.BOOL, [P]),
                (K.QueryFullProcessImageNameW, W.BOOL, [P, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)]), (K.GetCurrentThread, P, []), (K.SetThreadPriority, W.BOOL, [P, C.c_int])): f.restype = r; f.argtypes = a
REGL = {"garder_souris_hors_barre": True, "bas_px": 3, "remontee_px": 8, "secondes_montrer": 2.0, "glisse_s": 0.12, "bord_s": 0.05, "fermeture_s": 0.4}
F = {"dernier": os.path.join(ICI, "dernier.json"), "fil": os.path.join(ICI, "fil.json"), "regl": os.path.join(ICI, "panneau_reglages.json"), "chap": os.path.join(A, "lanceur", "chapitre_en_cours.json"),
     "prog": os.path.join(A, "lanceur", "progression.json"), "coach": os.path.join(A, "coach", "reglages_coach.json"), "entr": os.path.join(A, "lanceur", "entrainement_choisi.json"), "mode": os.path.join(A, "MODE_ACTIF"),
     "etat": OP.ETAT, "exo": os.path.join(A, "lanceur", "entrainement_en_cours.json"), "duel": os.path.join(A, "lanceur", "duel_en_cours.json"), "mission": os.path.join(A, "histoire", "sortie", "chapitre.json"), "seance": os.path.join(A, "lanceur", "seance_en_cours.json"), "mix": os.path.join(A, "coach", "mixage.json")}
LOG = os.path.join(ICI, "panneau_resident.log")
def note(t):
    try: open(LOG, "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + t + "\n")
    except Exception: pass
def lire(p, defaut):
    """Fichier absent = defaut ; fichier a moitie ecrit = erreur (l'appelant garde l'ancien contenu et reessaie)."""
    if not os.path.exists(p): return defaut
    return json.load(open(p, encoding="utf-8"))
def souris():
    pt = W.POINT(); return (pt.x, pt.y) if U.GetCursorPos(C.byref(pt)) else None
class Premier:
    """Le jeu est-il la fenetre de premier plan ? Reponse gardee par fenetre."""
    def __init__(s): s.h = None; s.r = False
    def __call__(s):
        h = U.GetForegroundWindow()
        if h != s.h:
            s.h = h; s.r = False; pid = W.DWORD(); U.GetWindowThreadProcessId(h, C.byref(pid)) if h else 0
            p = K.OpenProcess(0x1000, False, pid.value) if pid.value else None
            if p:
                b = C.create_unicode_buffer(1024); n = W.DWORD(1024)
                if K.QueryFullProcessImageNameW(p, 0, b, C.byref(n)): s.r = b.value.lower().endswith("\\" + JEU.lower())
                K.CloseHandle(p)
        return s.r

PROC = C.WINFUNCTYPE(C.c_ssize_t, P, C.c_uint, C.c_size_t, C.c_ssize_t)
class Panneau:
    def __init__(s, essai=False):
        import tkinter as tk, tkinter.font as tkfont, volet as V
        from PIL import ImageTk
        s.tk, s.tkfont, s.V, s.ImageTk, s.essai = tk, tkfont, V, ImageTk, essai
        for n in ("Saira-SemiBold.ttf", "Saira-Bold.ttf"): C.windll.gdi32.AddFontResourceExW(os.path.join(V.POLICES, n), 0x10, 0)
        s.regl = dict(REGL); s.souris, s.premier, s.placer = souris, Premier(), U.SetCursorPos
        s.ev = K.CreateEventW(None, False, False, EVENEMENT + ("_essai" if essai else ""))
        s.sw, s.sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); gauche = U.GetSystemMetrics(76)
        s.um = s.sh / 1080; s.W, s.H = int((560 + CV.W1 + CV.W2) * s.um), s.sh; s.larg = int(560 * s.um); s.carte = s.carte_posee = None; s.cle = s.voulu = None; s.agr = {}; s.t_cle = 0.0; s.quitte = 0.0; s.quitter = PM.quitter; s.sty = None; s.prise = None; s.tiroir = False; s.taille_vue = None; s.t_taille = 0.0; s.xc = None; s.reveil2 = threading.Event()
        s.gare = min(0, gauche) - s.W - 60; s.glisse = gauche >= 0
        r = s.root = tk.Tk(); r.title("ACE_volet_gauche" + ("_essai" if essai else "")); r.overrideredirect(True); r.configure(bg=V.CLE); r.geometry(f"{s.W}x{s.H}+{s.gare}+0")
        r.wm_attributes("-topmost", True); r.wm_attributes("-transparentcolor", V.CLE)
        s.c = tk.Canvas(r, width=s.W, height=s.H, bg=V.CLE, highlightthickness=0); s.c.pack(); r.update_idletasks()
        s.hwnd = U.GetParent(r.winfo_id()); U.SetWindowLongPtrW(s.hwnd, -20, U.GetWindowLongPtrW(s.hwnd, -20) | 0x80000 | 0x08000000 | 0x80 | 0x8)
        vieux = U.GetWindowLongPtrW(s.hwnd, -4)
        s.proc = PROC(lambda h, m, w, l: 3 if m == 0x21 else U.CallWindowProcW(vieux, h, m, w, l)); U.SetWindowLongPtrW(s.hwnd, -4, C.cast(s.proc, P).value)
        s.x = s.gare; s.anim = None; s.ouvert = False; s.par = ""; s.fin = 0.0; s.dehors = None; s.colle = None; s.arme = False; s.pos0 = None; s.mesures = []
        s.pret = None; s.montre = None; s.stop = False; s.photos = {}; s.verrou = threading.Lock(); s.reveil = threading.Event(); s.t_dessin = []; s.t_pose = []
        s.message = None; s.attend = None; s.confirme = 0.0; s.tenu = None; s.quel = "marco"; s.t_son = 0.0; s.demander, s.recommencer = OP.demander, PM.recommencer
        s.c.bind("<Button-1>", s.clic); s.c.bind("<B1-Motion>", s.tirer); s.c.bind("<ButtonRelease-1>", s.lacher); s.c.configure(cursor="hand2")

    def clic(s, e):
        d = s.montre
        if s.cle == "styles" and s.sty and e.x > s.sty[1]: return s.clic_style(e)
        if not d or e.x > d["w"]: return
        k = PM.zone(d["zones"], e.x, e.y); v = d["vrai"]
        if k is None: return
        if k.startswith("son_"): s.quel = k[4:]; s.tenu = PM_valeur(d["rails"][s.quel], e.x); s.pousser_son(); return
        q = next(z for z in d["zones"] if z[0] == k); m = 2 * d["u"]; s.c.create_rectangle(q[1] + m, q[2] + m, q[3] - m, q[4] - m, outline="#ffd400", width=max(2, int(3 * d["u"])))
        if k == "recommencer":
            if time.time() < s.confirme: s.confirme = 0.0; s.dire("Je ferme le jeu et je relance ta séance. Une minute."); note("recommencer"); threading.Thread(target=s.recommencer, daemon=True).start()
            else: s.confirme = time.time() + 4; s.reveil.set()
            return
        if k == "styles": return s.fermer_agr() if s.cle == "styles" else s.montrer_styles("tout")
        if k == "quitter":
            if time.time() < s.quitte: s.quitte = 0.0; s.dire("Je ferme le jeu et j'ouvre le menu."); note("quitter vers le menu"); threading.Thread(target=s.quitter, daemon=True).start()
            else: s.quitte = time.time() + 4; s.reveil.set()
            return
        p = PM.phrase(k, v); n = s.demander(p) if p else None; note("clic %s -> %s" % (k, p))
        if n: s.attend = (n, time.time() + 3.0); s.message = None
        else: s.dire("Ce bouton n'a pas marché. Réessaie.")
    def dire(s, t): s.message = (t, time.time() + 8); s.reveil.set()
    def tirer(s, e):
        if s.prise: return s.tirer_taille(e)
        if s.tenu is not None: s.tenu = PM_valeur(s.montre["rails"][s.quel], e.x); s.pousser_son()
    def lacher(s, e):
        if s.prise: return s.tirer_taille(e, True)
        if s.tenu is None: return
        s.pousser_son(True); note("son %s : %d %%" % (s.quel, round(100 * s.tenu))); s.tenu = None; s.curseur()
        if s.quel == "voiture": s.dire("Le son de la voiture changera au prochain lancement du jeu." if os.path.exists(os.path.join(A, "lanceur", "son_voiture.json")) and '"champ"' in open(os.path.join(A, "lanceur", "son_voiture.json"), encoding="utf-8").read() else "Pour la voiture, il me faut d'abord ton aide : dans les réglages du son du jeu, mets le moteur à 55 %, puis relance.")
    def pousser_son(s, fin=False):
        """Le curseur suit la souris, et le son aussi, tout de suite."""
        import reglages; t = time.time()
        if fin or t - s.t_son > .12:
            s.t_son = t
            try: reglages.son(s.quel, s.tenu)
            except OSError as x: note("son : %r" % x)
        s.curseur()
    def curseur(s):
        """Les ronds des trois curseurs et leurs pourcentages, posés sur l'image : les tirer ne redessine rien d'autre."""
        import reglages; d = s.montre; u = d["u"]; V_ = reglages.sons(); s.c.delete("mix")
        for cle, _, co in PM.SONS_:
            a, b, y = d["rails"][cle]; ici = s.tenu is not None and s.quel == cle; v = s.tenu if ici else V_[cle]; x = a + (b - a) * v; r = (13 if ici else 11) * u
            s.c.create_rectangle(a, y - 4 * u, x, y + 4 * u, fill="#%02x%02x%02x" % co, outline="", tags="mix"); s.c.create_oval(x - r, y - r, x + r, y + r, fill="#ffffff", outline="", tags="mix"); s.c.create_text(b + 64 * u, y, text="%d %%" % round(100 * v), anchor="e", fill="#ffffff", font=("Segoe UI", -int(17 * u), "bold"), tags="mix")
    def contenu(s, roule):
        v = PM.vrai(roule); fl = lire(F["fil"], [])[-(2 if v["troncons"] else 4):]; t = time.time()
        texte = s.message[0] if s.message and t < s.message[1] else "\n".join(PM.joli(m["texte"]) for m in fl) or "Salut Yado, c'est Marco. Je suis là si tu as besoin."
        h = (fl[-1].get("humeur") if fl else None) or "calme"; u = s.sh / 1080 * (0.85 if roule else 1.0); c = t < s.confirme; q_ = t < s.quitte
        return {"texte": texte, "vrai": v, "confirme": c, "quitte": q_, "cle": (json.dumps(v, ensure_ascii=False), u, c, q_, s.style_vu()), "u": u, "humeur": h if h in s.V.HUMEURS else "calme"}
    def dessiner(s, d):
        t = time.perf_counter(); u = d["u"]; w = int(560 * u); img, zones, rep = PM.dessiner(w, s.H, u, d["vrai"], s.V.portrait(s.V.PERSOS["marco"], "calme", 0, True, int(132 * u)), d["confirme"], d["quitte"])
        s.t_dessin.append(time.perf_counter() - t); return img, zones, rep, w
    def fond(s):
        K.SetThreadPriority(K.GetCurrentThread(), -1); sign = None; roule = False; t_v = t_j = 0.0; vu = time.time(); cache = {}
        try:
            from lecteur_telemetrie import lire_bloc; from structures_acevo import Graphiques, Physique
        except Exception: lire_bloc = None
        while not s.stop:
            t = time.time()
            if t - t_j > 10 and not s.essai:
                t_j = t
                if jeu_ouvert(): vu = t
                elif t - vu > 180: s.stop = True; return
            if t - t_v > 1 and lire_bloc:
                t_v = t
                try: ph, gr = lire_bloc("Local\\acevo_pmf_physics", Physique), lire_bloc("Local\\acevo_pmf_graphics", Graphiques); roule = ph is not None and ph.speed_kmh > 5 and gr is not None and gr.status == 2
                except Exception: roule = False
            if s.attend and OP.etat().get("fait", 0) >= s.attend[0]: s.attend = None
            elif s.attend and t > s.attend[1]: s.attend = None; s.message = ("Marco n'entend pas encore : il écoute dès que tu es en piste.", t + 6)
            n = [roule, t < s.confirme, t < s.quitte, s.style_vu(), s.message[0] if s.message and t < s.message[1] else None] + [os.stat(p).st_mtime_ns if os.path.exists(p) else 0 for p in F.values()]
            if n != sign:
                try:
                    s.regl = {**REGL, **lire(F["regl"], {})}; d = s.contenu(roule)
                    if d["cle"] not in cache:
                        if len(cache) > 3: cache.clear()
                        cache[d["cle"]] = s.dessiner(d)
                    img, zones, rep, w = cache[d["cle"]]; d.update(img=img, zones=zones, w=w, **rep); s.pret = d; sign = n
                except Exception as e: note(f"dessin remis à plus tard : {e!r}"); time.sleep(0.5)
            s.reveil.wait(0.25); s.reveil.clear()

    def circuit(s):
        e = OP.etat() if os.path.exists(F["mode"]) else {}; x = lire(F["exo"], {}) or {}; return e.get("dossier") or (x.get("demande") or {}).get("circuit")
    def fond_carte(s):
        K.SetThreadPriority(K.GetCurrentThread(), -1); vu = tour = None; S = lambda *q: (lambda p: os.stat(p).st_mtime_ns if os.path.exists(p) else 0)(os.path.join(A, *q))
        while not s.stop:
            try:
                c = s.circuit(); t_ = (c, S("sauvegarde", "TOURS.jsonl"), S("volet", "checkup.json")); m = t_ + (S("sauvegarde", "VIRAGES.jsonl"), S("sauvegarde", "NOTES_LIGNES.jsonl"))
                if c and m != vu and (t_ != tour or s.ouvert or vu is None):
                    R = CV.lire(c); im, Z, pt = CV.dessiner(R, s.H, s.um); s.agr = {}; s.carte = {"R": R, "img": im, "Z": Z, "pt": pt, "c": c}; vu, tour = m, t_
                k = s.voulu; q = s.carte
                if k and k != "styles" and q and k not in s.agr: g = CV.agrandir(q["R"], k, s.um, s.H); s.agr = {**dict(list(s.agr.items())[-10:]), k: g}
            except Exception as e: note(f"carte : {e!r}"); vu = tour = (c,) if "c" in dir() else None; time.sleep(1)
            s.reveil2.wait(0.3 if s.ouvert else 1.0); s.reveil2.clear()
    def poser_carte(s):
        """Pose la colonne du circuit à droite du menu (fil principal). Ce qui était agrandi le reste : le menu se redessine souvent."""
        av = s.cle
        q = s.carte; x = s.montre["w"]
        s.c.delete("carte"); s.carte_posee = (q, x); s.xc = x + int(6 * s.um)
        if not q: return
        q["photo"] = q.get("photo") or s.ImageTk.PhotoImage(q["img"]); s.c.create_rectangle(x - int(40 * s.um), 0, x + int(8 * s.um), s.H, fill="#0e1016", outline="", tags=("carte", "dos")); s.c.create_image(s.xc, 0, image=q["photo"], anchor="nw", tags="carte"); s.c.tag_lower("dos"); s.larg = s.xc + q["img"].size[0]; s.cle = None; s.c.delete("agr"); g = s.agr.get(av) if av and av != "styles" else None; g is not None and s.montrer_agr(av, g)
    def style_vu(s):
        import styles_panneaux as ST
        return ST.resume()
    def fermer_agr(s): s.cle = s.voulu = None; s.c.delete("agr"); s.larg = s.xc + int(CV.W1 * s.um)
    def montrer_styles(s, onglet, ouvert=None, vif=None):
        """Les huit styles, à droite de la carte ; un clic choisit, les panneaux changent dans la seconde."""
        ouvert = s.tiroir = s.tiroir if ouvert is None else ouvert; im, Z = CV.styles(s.um, s.H, onglet, ouvert, vif); x0 = s.xc + int((CV.W1 + 10) * s.um); y0 = (s.H - im.size[1]) // 2; s.garde2 = s.ImageTk.PhotoImage(im); s.c.delete("agr"); s.c.create_rectangle(x0 - 4, y0 - 4, x0 + im.size[0] + 4, y0 + im.size[1] + 4, fill="#ffd400", outline="", tags="agr"); s.c.create_image(x0, y0, image=s.garde2, anchor="nw", tags="agr"); s.larg = x0 + im.size[0]; s.cle = s.voulu = "styles"; s.sty = (onglet, x0, y0, Z)
    def clic_style(s, e):
        import styles_panneaux as ST
        o, x0, y0, Z = s.sty; k = next((z[0] for z in Z if z[1] <= e.x - x0 <= z[3] and z[2] <= e.y - y0 <= z[4]), None)
        if k == "fermer": s.fermer_agr()
        elif k and k[:2] == "o:": s.montrer_styles(k[2:])
        elif k == "taille": s.montrer_styles(o, not s.tiroir)
        elif k == "normal": [ST.regler_taille(p, 1.0) for p in ST.PLACES]; note("tailles : normales"); s.montrer_styles(o)
        elif k and k[:2] == "t:": s.prise = next(z for z in Z if z[0] == k); s.taille_vue = None; s.tirer_taille(e)
        elif k: ST.choisir(k[2:], o); note("style %s : %s" % (o, k[2:])); s.montrer_styles(o); s.reveil.set()
    def tirer_taille(s, e, fin=False):
        """Le rond suit la souris ; les panneaux du jeu suivent quatre fois par seconde."""
        import styles_panneaux as ST
        k, a, _, b, _ = s.prise; p = k[2:]; lo, hi = ST.BORNES[p]; v = round((lo + (hi - lo) * max(0.0, min(1.0, (e.x - s.sty[1] - a) / (b - a)))) * 20) / 20.0; t = time.time()
        s.root.wm_attributes("-alpha", 1.0 if fin else .4)
        if v != s.taille_vue: s.taille_vue = v; s.montrer_styles(s.sty[0], True, {p: v})
        if fin or t - s.t_taille > .25: s.t_taille = t; ST.regler_taille(p, v)
        if fin: s.prise = None; note("taille %s : %d %%" % (p, round(v * 100)))
    def survol(s, pos):
        """La souris sur un virage, une ligne droite ou la voiture : sa carte s'ouvre à droite."""
        q = s.carte; t = time.perf_counter()
        if s.cle == "styles": return
        if not q or s.xc is None or not pos: return
        x = pos[0] - s.xc; w = q["img"].size[0]; k = (CV.zone(q["Z"], x, pos[1], s.um) or "").rstrip("|") if 0 <= x < w else ("reste" if x >= w and s.cle else "")
        if k == "reste" or k == s.cle and k: s.t_cle = t; s.voulu = s.cle; return
        if k:
            if s.voulu != k: s.voulu = k; s.reveil2.set()
            g = s.agr.get(k)
            if g is None: return
            s.montrer_agr(k, g)
        elif s.cle and t - s.t_cle > .35: s.cle = s.voulu = None; s.c.delete("agr"); s.larg = s.xc + w
    def montrer_agr(s, k, g):
            q = s.carte; w = q["img"].size[0]; s.cle = s.voulu = k; s.t_cle = time.perf_counter(); s.garde2 = s.ImageTk.PhotoImage(g); c = s.c; c.delete("agr"); m = int(10 * s.um); x0 = s.xc + w + m; h = g.size[1]; p = q["pt"].get(k); y0 = max(m * 2, min(s.H - h - 2 * m, int((p[1] if p else 900) * s.um - h / 2)))
            c.create_rectangle(x0 - 4, y0 - 4, x0 + g.size[0] + 4, y0 + h + 4, fill="#ffd400", outline="", tags="agr"); c.create_image(x0, y0, image=s.garde2, anchor="nw", tags="agr"); s.larg = x0 + g.size[0]
            if p: r = (p[2] + 7) * s.um; X, Y = s.xc + p[0] * s.um, p[1] * s.um; c.create_oval(X - r, Y - r, X + r, Y + r, outline="#ffd400", width=max(3, int(4 * s.um)), tags="agr")

    def photo(s, cle, img):
        if cle not in s.photos:
            if len(s.photos) > 3: s.photos = {k: v for k, v in s.photos.items() if s.montre and k == s.montre["cle"]}
            s.photos[cle] = s.ImageTk.PhotoImage(img)
        return s.photos[cle]
    def lignes(s, texte, u, larg, haut):
        fam = "Saira Atelier SemiBold" if "Saira Atelier SemiBold" in s.tkfont.families() else "Segoe UI Semibold"
        for taille in (30, 28, 26, 24, 22, 20, 18, 16):
            f = s.tkfont.Font(family=fam, size=-int(taille * u)); lh = f.metrics("linespace") * 0.98; L, y = [], 0
            for para in texte.split("\n"):
                cur = ""
                for m in para.split():
                    if cur and f.measure(cur + " " + m) > larg: L.append((y, cur)); y += lh; cur = m
                    else: cur = (cur + " " + m).strip()
                L.append((y, cur)); y += lh * 1.25
            if y - lh * 0.25 <= haut: break
        return f, L, y - lh * 0.25
    def poser(s):
        d, s.pret = s.pret, None; t = time.perf_counter(); c, u, b = s.c, d["u"], d["bulle"]
        fond = s.photo(d["cle"], d["img"]); s.carte_posee = None; f, L, haut = s.lignes(d["texte"], u, b[2] - b[0] - 40 * u, b[3] - b[1] - 20 * u); c.delete("all")
        c.create_image(0, 0, image=fond, anchor="nw")
        y0 = b[1] + (b[3] - b[1] - haut) / 2
        for y, l in L: c.create_text(b[0] + 20 * u, y0 + y, text=l, anchor="nw", font=f, fill="#111111")
        s.montre = d; s.garde = (fond, f); s.larg = d["w"]; sty = s.sty if s.cle == "styles" else None; s.xc = None; s.poser_carte(); sty and s.montrer_styles(sty[0]); s.curseur(); s.root.update_idletasks(); s.t_pose.append(time.perf_counter() - t)
    def aller(s, but, t_dem):
        s.dem = t_dem; s.anim = (s.x if s.x > -s.W else -s.W, but, time.perf_counter()); s.premier_pas = None
        C.windll.winmm.timeBeginPeriod(1)
        if but == 0: U.SetWindowPos(s.hwnd, P(-1), s.gare, 0, 0, 0, 0x0001 | 0x0002 | 0x0010 | 0x0200)
    def glisser(s):
        a, but, t0 = s.anim; dur = s.regl["glisse_s"] if s.glisse else 0; k = 1 if dur <= 0 else min(1, (time.perf_counter() - t0 + 0.008) / dur); s.x = int(a + (but - a) * (1 - (1 - k) ** 3))
        if k >= 1: s.x = 0 if but == 0 else s.gare
        s.bouger(s.x)
        if s.premier_pas is None: s.premier_pas = time.perf_counter() - s.dem
        if k >= 1:
            s.anim = None; C.windll.winmm.timeEndPeriod(1)
            if but == 0: s.mesures.append((s.par, s.premier_pas, time.perf_counter() - s.dem)); s.reveil.set()
    def bouger(s, x): U.SetWindowPos(s.hwnd, None, x, 0, 0, 0, 0x0001 | 0x0004 | 0x0010 | 0x0200)
    def ouvrir(s, par, pos):
        t = time.perf_counter()
        if par == "montrer": s.fin = t + s.regl["secondes_montrer"]
        s.reveil2.set()
        if not s.ouvert: s.ouvert = True; s.par = par; s.pos0 = pos; s.dehors = None; s.arme = False; s.aller(0, t)
    def pas(s):
        t = time.perf_counter(); pos = s.souris(); r = s.regl
        devant = s.premier()
        if K.WaitForSingleObject(s.ev, 0) == 0 and devant: s.ouvrir("montrer", pos)
        if s.ouvert and not devant: s.ouvert = False; s.fin = 0.0; s.aller(s.gare, t)
        if pos:
            x, y = pos; ecran = 0 <= y < s.sh
            if r["garder_souris_hors_barre"] and s.sh - r["bas_px"] <= y < s.sh and 0 <= x < s.sw and s.premier(): s.placer(x, s.sh - r["bas_px"] - r["remontee_px"])
            if not s.ouvert:
                if x > 40 or not ecran: s.arme = True; s.colle = None
                elif devant and s.arme and 0 <= x <= 1:
                    s.colle = s.colle or t
                    if t - s.colle >= r["bord_s"]: s.colle = None; s.ouvrir("souris", pos)
                else: s.colle = None
        if s.ouvert:
            bouge = pos and s.pos0 and (abs(pos[0] - s.pos0[0]) + abs(pos[1] - s.pos0[1]) > 4)
            if s.par == "montrer" and bouge: s.par = "souris"
            sur = s.par == "souris" and pos and 0 <= pos[0] <= s.larg + 30 * s.sh / 1080
            if sur: s.dehors = None
            elif t >= s.fin:
                s.dehors = s.dehors or t
                if s.par == "montrer" or t - s.dehors >= r["fermeture_s"]: s.ouvert = False; s.fin = 0.0; s.aller(s.gare, t)
        if s.anim: s.glisser()
        elif s.pret and s.tenu is None: s.poser()
        elif s.montre and s.carte and (s.carte_posee is None or s.carte_posee[0] is not s.carte): s.poser_carte()
        elif s.ouvert: s.survol(pos)
    def boucle(s):
        if s.stop: s.root.destroy(); return
        try: s.pas()
        except Exception as e:
            if time.time() - getattr(s, "t_err", 0) > 10: s.t_err = time.time(); note(f"erreur : {e!r}")
        if s.mesures and not s.essai and not s.anim:
            for par, a, b in s.mesures: note(f"ouvert par {par} : 1re image {a * 1000:.0f} ms, sorti {b * 1000:.0f} ms")
            s.mesures.clear()
        s.root.after(5 if s.anim else 15, s.boucle)

def PM_valeur(rail, x): a, b, _ = rail; return max(0.0, min(1.0, (x - a) / max(1, b - a)))
def main():
    for _ in range(40):
        m = K.CreateMutexW(None, False, "Atelier_ACE_volet_bord")
        if m and C.get_last_error() != 183: break
        if m: K.CloseHandle(m)
        time.sleep(5)
    else: return
    try: C.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    try:
        import subprocess
        subprocess.Popen([os.path.join(A, ".venv", "Scripts", "pythonw.exe"), os.path.join(ICI, "bouton_panneau.py")], creationflags=0x08000000, close_fds=True)
    except Exception as e: note(f"bouton de la jante pas lancé : {e!r}")
    p = Panneau()
    def fond():
        while not p.stop:
            try: p.fond()
            except Exception as e: note(f"dessin : erreur, je repars : {e!r}"); time.sleep(1)
    threading.Thread(target=fond, daemon=True).start(); threading.Thread(target=p.fond_carte, daemon=True).start(); note(f"départ {p.sw}x{p.sh}"); p.boucle(); p.root.mainloop(); note("fin")

def bureau_invisible():
    """Attache ce fil a un bureau neuf : aucune fenetre d'ici ne peut paraitre a l'ecran ni prendre le premier plan au jeu."""
    U.CreateDesktopW.restype = P; U.CreateDesktopW.argtypes = [W.LPCWSTR, P, P, W.DWORD, W.DWORD, P]; U.SetThreadDesktop.argtypes = [P]
    h = U.CreateDesktopW("ACE_essai_%d" % os.getpid(), None, None, 0, 0x10000000, None)
    if not h or not U.SetThreadDesktop(h): raise SystemExit("bureau invisible impossible : essai abandonné, rien affiché")
def ms(v): return round(v * 1000, 1)
def mesure():
    bureau_invisible(); C.windll.shcore.SetProcessDpiAwareness(2); t0 = time.perf_counter(); p = Panneau(essai=True); cur = [900, 500]; bas = []
    p.souris = lambda: tuple(cur); p.premier = lambda: True; p.placer = lambda x, y: (bas.append((x, y)), cur.__setitem__(1, y)); clics = []; p.demander = lambda x: clics.append(x) or 1; p.recommencer = lambda: clics.append("recommencer")
    vus = []; vrai = p.bouger; p.bouger = lambda x: (vus.append(x), vrai(x)); th = threading.Thread(target=p.fond, daemon=True); th.start(); p.circuit = lambda: "road_atlanta"; p.quitter = lambda: clics.append("quitter"); threading.Thread(target=p.fond_carte, daemon=True).start(); p.boucle()
    def tourner(s):
        f = time.perf_counter() + s; a = []
        while time.perf_counter() < f: q = time.perf_counter(); p.root.update(); a.append(time.perf_counter() - q); time.sleep(0.001)
        return max(a)
    while not p.montre and time.perf_counter() - t0 < 10: tourner(0.05)
    R = {"pret_apres_ms": ms(time.perf_counter() - t0), "fenetre": [p.W, p.H], "gare_x": p.gare, "dessin_fond_ms": [ms(x) for x in p.t_dessin], "pose_ms": [ms(x) for x in p.t_pose]}
    act = U.GetActiveWindow(); ex = U.GetWindowLongPtrW(p.hwnd, -20); R["styles"] = {"noactivate": bool(ex & 0x08000000), "topmost": bool(ex & 8), "toolwindow": bool(ex & 0x80), "layered": bool(ex & 0x80000)}
    R["clic_active_la_fenetre"] = {1: "oui", 2: "oui", 3: "non", 4: "non"}.get(U.SendMessageW(p.c.winfo_id(), 0x21, p.hwnd, 0x02010001), "?")
    tourner(0.1)
    for i in range(5): cur[0] = 0; tourner(0.4); etat = p.ouvert, p.x; cur[0] = 1500; tourner(0.8)
    R["souris"] = {"ouvertures": [(q, ms(a), ms(b)) for q, a, b in p.mesures], "dernier_ouvert_puis_ferme": [etat, (p.ouvert, p.x)]}; p.mesures.clear()
    cur[:] = [0, 500]; p.arme = False; t = time.perf_counter(); K.SetEvent(p.ev); tourner(1.0); a = p.ouvert; 
    while p.ouvert and time.perf_counter() - t < 4: tourner(0.02)
    R["evenement"] = {"ouvert_a_1s": a, "referme_apres_s": round(time.perf_counter() - t, 2), "mesure": [(q, ms(a), ms(b)) for q, a, b in p.mesures]}; tourner(0.6); R["evenement"]["souris_garee_au_bord_ne_rouvre_pas"] = not p.ouvert
    b = next(z for z in p.montre["zones"] if z[0] in ("gaz", "marco")); xy = int(b[2] + 5) << 16 | int(b[1] + 5)
    for m, w in ((0x200, 0), (0x201, 1), (0x202, 0)):
        t256 = (C.c_uint8 * 256)(); t256[1] = 0x80 if w else 0; U.SetKeyboardState(t256); U.SendMessageW(p.c.winfo_id(), m, w, xy); tourner(0.05)
    R["clic_essai"] = {"action_recue": clics, "fenetre_active_inchangee": U.GetActiveWindow() == act}
    p.pret = p.montre; tourner(0.2); R["pose_suivante_ms"] = ms(p.t_pose[-1])
    cur[:] = [900, 500]; tourner(1.0); cur[:] = [0, 500]; tourner(1.5); q = p.carte; R["carte"] = {"prete": bool(q), "elements": len(q["Z"]) if q else 0, "largeur": p.larg}
    if q:
        import styles_panneaux as ST, tempfile; ST.FICHIER = os.path.join(tempfile.mkdtemp(), "style.json")
        k = next(z for z in q["Z"] if z[0].startswith("v:")); cur[:] = [int(p.xc + (k[1] + k[3]) / 2 * p.um), int((k[2] + k[4]) / 2 * p.um)]; t = time.perf_counter()
        while p.cle is None and time.perf_counter() - t < 4: tourner(0.02)
        R["carte"].update(survol=p.cle,  ouvert_en_ms=ms(time.perf_counter() - t), largeur_ouverte=p.larg); cur[0] = p.larg - 60; tourner(.6); R["carte"]["reste_sur_la_carte"] = p.cle == k[0] and p.ouvert; cur[0] = p.xc + 6; cur[1] = int(660 * p.um); tourner(.7); R["carte"]["se_referme"] = p.cle is None and p.ouvert
        z = next(z for z in p.montre["zones"] if z[0] == "styles"); E_ = type("E", (), {}); e = E_(); e.x, e.y = (z[1] + z[3]) / 2, (z[2] + z[4]) / 2; p.clic(e); tourner(.1); R["carte"]["styles_ouverts"] = p.cle == "styles"; o, sx, sy, Z = p.sty; z = next(z for z in Z if z[0] == "s:manga"); e.x, e.y = sx + (z[1] + z[3]) / 2, sy + (z[2] + z[4]) / 2; p.clic(e); tourner(.6); ST.relire(); R["carte"]["style_choisi"] = ST.resume(); R["carte"]["styles_encore_la"] = p.cle == "styles"
        o, sx, sy, Z = p.sty; z = next(z for z in Z if z[0] == "taille"); e.x, e.y = sx + (z[1] + z[3]) / 2, sy + (z[2] + z[4]) / 2; p.clic(e); tourner(.1); o, sx, sy, Z = p.sty; z = next(z for z in Z if z[0] == "t:centre"); e.x, e.y = sx + z[1] + 5, sy + (z[2] + z[4]) / 2; p.clic(e); e.x = sx + z[3]; p.tirer(e); p.lacher(e); tourner(.1); ST.relire(); R["carte"]["taille_centre"] = ST.taille("centre"); R["carte"]["style_garde"] = ST.resume()
        import reglages; reglages.MIX = os.path.join(tempfile.mkdtemp(), "mixage.json"); p.fermer_agr(); S_ = {}
        for n_, but in (("jeu", .5), ("marco", .25), ("voiture", .9)): a_, b_, y_ = p.montre["rails"][n_]; e.x, e.y = a_ + 3, y_; p.clic(e); e.x = a_ + (b_ - a_) * but; p.tirer(e); p.lacher(e); S_[n_] = reglages.son(n_)
        tourner(.3); R["carte"]["trois_sons"] = S_
        p.fermer_agr(); e.x, e.y = next(((z[1] + z[3]) / 2, (z[2] + z[4]) / 2) for z in p.montre["zones"] if z[0] == "quitter"); p.clic(e); tourner(.5); q0 = "quitter" in clics; p.clic(e); tourner(.3); R["carte"]["quitter_au_2e_clic"] = not q0 and "quitter" in clics
    cur[:] = [1900 if p.sw < 2000 else 3700, p.sh - 1]; tourner(0.1); R["barre"] = {"souris_remontee": bas[:2], "appels": len(bas)}; p.regl["garder_souris_hors_barre"] = False; cur[1] = p.sh - 1; tourner(0.1); R["barre"]["coupee_par_reglage"] = len(bas)
    R["fenetre_active_inchangee"] = U.GetActiveWindow() == act; R["positions_x"] = [min(vus), max(vus), len(vus)]; R["menu_boutons"] = len(p.c.find_all()); p.stop = True; print(json.dumps(R, ensure_ascii=False, indent=1))
def mesure_ancien():
    """volet.py --survol tel quel, sur le bureau invisible ; arrete avant sa fermeture (qui simule Alt et rappelle le jeu)."""
    bureau_invisible(); import io, volet as V; R = {"module_charge_ms": ms(time.time() - T_PROC)}; V.open = lambda p, m="r", *a, **k: io.StringIO() if m != "r" else open(p, m, *a, **k)
    def boucle(root, n=0):
        R["avant_la_1re_image_ms"] = ms(time.time() - T_PROC); f = time.time() + 0.35
        while time.time() < f:
            root.update()
            if root.winfo_x() >= 0 and "sorti_ms" not in R: R["sorti_ms"] = ms(time.time() - T_PROC)
            time.sleep(0.002)
        root.destroy()
    V.tk.Misc.mainloop = boucle; sys.argv = ["volet.py", "--survol"]; V.main(); print(json.dumps(R, ensure_ascii=False))
def parent(q):
    import subprocess
    for _ in range(3 if q == "--mesure-ancien" else 1):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), q + "-fils"], capture_output=True, text=True, encoding="utf-8", timeout=14, env={**os.environ, "ACE_T0": repr(time.time()), "PYTHONIOENCODING": "utf-8"}, creationflags=0x08000000); print(r.stdout.strip(), r.stderr.strip()[-1500:])
if __name__ == "__main__":
    if "--mesure-fils" in sys.argv: mesure()
    elif "--mesure-ancien-fils" in sys.argv: mesure_ancien()
    elif "--mesure-ancien" in sys.argv: parent("--mesure-ancien")
    elif "--mesure" in sys.argv: parent("--mesure")
    else: main()
