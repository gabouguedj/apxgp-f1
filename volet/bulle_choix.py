# -*- coding: utf-8 -*-
'LA BULLE DE CHOIX .'
import ctypes as C, json, os, sys, threading, time
from PIL import Image, ImageDraw
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
sys.path.insert(0, ICI); sys.path.insert(0, os.path.join(A, "coach")); sys.path.insert(0, os.path.join(A, "lanceur"))
QUESTIONS, REPONSES = os.path.join(ICI, "questions.json"), os.path.join(ICI, "reponses.json")
REGLAGES, LOG = os.path.join(ICI, "bulle_choix_reglages.json"), os.path.join(ICI, "bulle_choix.log")
REGL = {"actif": True, "cote": "droite", "marge": 0.012, "echelle": 0.8, "attente_s": 1.0, "changer_s": 6.0, "action_s": 3.0}
BASE = 660
CLE, FOND, FOND2, BLANC, GRIS, NOIR = "#010203", (14, 16, 22), (34, 37, 48), (255, 255, 255), (176, 186, 208), (10, 12, 18)
ROUGE, JAUNE, VERT, IVOIRE, ORANGE = (200, 16, 46), (255, 212, 0), (46, 204, 113), (250, 244, 228), (255, 159, 28)
def note(t):
    try: open(LOG, "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + t + "\n")
    except Exception: pass
def lire(p, defaut):
    try: return json.load(open(p, encoding="utf-8"))
    except FileNotFoundError: return defaut
def ecrire(p, x):
    with open(p + ".part", "w", encoding="utf-8") as f: json.dump(x, f, ensure_ascii=False, indent=1)
    os.replace(p + ".part", p)
def chemin(w): return w if os.path.isabs(w) else os.path.join(A, w)

class File:
    """Quelle question poser maintenant ? « plus tard » et la croix ne tiennent que jusqu'a la prochaine fois ou il roule."""
    def __init__(s, q=QUESTIONS, r=REPONSES): s.q, s.r = q, r; s.tard = set(); s.ferme = False
    def roule(s): s.tard.clear(); s.ferme = False
    def suivante(s):
        if s.ferme: return None, 0
        l = [x for x in lire(s.q, []) if x.get("etat", "a_poser") == "a_poser" and x.get("choix") and x["id"] not in s.tard]
        return (l[0], len(l)) if l else (None, 0)
    def _etat(s, i, etat):
        l = lire(s.q, [])
        for x in l:
            if x["id"] == i: x["etat"] = etat
        ecrire(s.q, l)
    def repondre(s, q, ch):
        if q.get("action"): return
        r = lire(s.r, {}); r[q["id"]] = {"cle": ch["cle"], "texte": ch["texte"], "titre": q.get("titre", ""), "heure": time.strftime("%Y-%m-%d %H:%M:%S"), "epoch": round(time.time(), 1)}
        ecrire(s.r, r); s._etat(q["id"], "repondu")
    def annuler(s, q):
        if not q.get("action"): s._etat(q["id"], "a_poser")

_pol = {}
def pol(nom, t):
    if (nom, t) not in _pol:
        import volet as V
        _pol[(nom, t)] = V.police([{"titre": "Unbounded-Black.ttf", "gras": "Saira-Bold.ttf", "demi": "Saira-SemiBold.ttf"}[nom], "bahnschrift.ttf", "segoeuib.ttf"], t)
    return _pol[(nom, t)]
def couper(d, t, f, larg):
    L, cur = [], ""
    for m in t.split():
        if cur and d.textlength(cur + " " + m, font=f) > larg: L.append(cur); cur = m
        else: cur = (cur + " " + m).strip()
    return L + [cur]
def coche(d, P, cx, cy, r, ok, e):
    """Rond vert avec coche, ou rond orange avec point d'exclamation."""
    d.ellipse(P(cx - r, cy - r, cx + r, cy + r), fill=VERT if ok else ORANGE)
    if ok: d.line(P(cx - r * .45, cy + r * .02, cx - r * .1, cy + r * .38, cx + r * .48, cy - r * .36), fill=NOIR, width=max(2, int(r * .24 * e)), joint="curve")
    else: d.rounded_rectangle(P(cx - r * .13, cy - r * .55, cx + r * .13, cy + r * .15), radius=int(r * .12 * e), fill=NOIR); d.ellipse(P(cx - r * .15, cy + r * .3, cx + r * .15, cy + r * .6), fill=NOIR)
def bandeau(titre, res, u):
    """Dès la ligne passée : le résultat, et « appuie sur MENU ». res : {"atteint","titre","detail"} ou None."""
    K = 2; e = u * K; W, H = 860, 176 if res else 112; E = lambda v: int(round(v * e)); P = lambda *a: [v * e for v in a]
    im = Image.new("RGB", (E(W), E(H)), FOND); d = ImageDraw.Draw(im); d.rectangle(P(0, 0, W, 56), fill=ROUGE); d.text((E(W / 2), E(29)), titre.upper(), font=pol("titre", E(27)), fill=BLANC, anchor="mm")
    if res:
        c = VERT if res["atteint"] else ORANGE; coche(d, P, 58, 95, 25, res["atteint"], e); d.text((E(100), E(79)), res["titre"], font=pol("gras", E(28)), fill=c, anchor="lm"); t = 22
        while t > 15 and d.textlength(res["detail"], font=pol("demi", E(t))) > E(W - 130): t -= 1
        d.text((E(100), E(111)), res["detail"], font=pol("demi", E(t)), fill=BLANC, anchor="lm")
    d.rectangle(P(0, H - 42, W, H), fill=IVOIRE); d.text((E(W / 2), E(H - 21)), "Appuie sur MENU pour la suite", font=pol("gras", E(24)), fill=NOIR, anchor="mm")
    im = im.resize((int(W * u), int(H * u)), Image.LANCZOS); mq = Image.new("L", im.size, 0); ImageDraw.Draw(mq).rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), radius=int(18 * u), fill=255)
    im.paste(tuple(int(CLE[i:i + 2], 16) for i in (1, 3, 5)), mask=mq.point(lambda v: 0 if v > 127 else 255)); return im
def icone(d, P, cx, cy, r, cle, e):
    """18:53 : une icône par choix. suivante / passer : avancer ; rejouer : flèche qui tourne ; quitter : porte et flèche de sortie."""
    import math
    d.ellipse(P(cx - r, cy - r, cx + r, cy + r), fill={"rejouer": JAUNE, "quitter": (226, 232, 244), "passer": ORANGE}.get(cle, VERT)); g = max(2, int(round(r * .17 * e))); k = r / 28
    if cle == "rejouer":
        q = 13 * k; d.arc(P(cx - q, cy - q, cx + q, cy + q), -20, 270, fill=NOIR, width=g); a = math.radians(270); x, y = cx + (q - g / e / 2) * math.cos(a), cy + (q - g / e / 2) * math.sin(a); d.polygon(P(x - 1 * k, y - 8.5 * k, x - 1 * k, y + 8.5 * k, x + 11 * k, y), fill=NOIR)
    elif cle == "quitter":
        d.line(P(cx + 1 * k, cy - 14 * k, cx - 12 * k, cy - 14 * k, cx - 12 * k, cy + 14 * k, cx + 1 * k, cy + 14 * k), fill=NOIR, width=g, joint="curve"); d.line(P(cx - 4 * k, cy, cx + 9 * k, cy), fill=NOIR, width=g); d.polygon(P(cx + 7 * k, cy - 8 * k, cx + 7 * k, cy + 8 * k, cx + 17 * k, cy), fill=NOIR)
    else:
        for x in (-13, -1): d.polygon(P(cx + x * k, cy - 11 * k, cx + x * k, cy + 11 * k, cx + (x + 12) * k, cy), fill=NOIR)
        d.rectangle(P(cx + 11 * k, cy - 11 * k, cx + 15 * k, cy + 11 * k), fill=NOIR)
def dessiner(q, u, n=1, joue=None, choisi=None):
    """Rend (image, masque, zones cliquables {nom: (x0,y0,x1,y1)}). joue : cle du choix en ecoute ; choisi : choix confirme."""
    K = 2; e = u * K; W = int(BASE * u); E = lambda v: int(round(v * e))
    m0 = ImageDraw.Draw(Image.new("L", (4, 4))); fq, fc, fb, fp, fl = pol("demi", E(27)), pol("gras", E(28)), pol("gras", E(21)), pol("demi", E(19)), pol("titre", E(22))
    tt = 34
    while tt > 18 and m0.textlength(q["titre"].upper(), font=pol("titre", E(tt))) > E(BASE - 190): tt -= 2
    ft = pol("titre", E(tt)); x0, x1 = 30, BASE - 30
    Lq = couper(m0, q["question"], fq, E(x1 - x0 - 108)); hq = 34 * len(Lq) + 30; lignes = []
    for ch in q["choix"]:
        L = couper(m0, ch["texte"], fc, E(x1 - x0 - 96 - 166)); lignes.append((ch, L, max(82, 34 * len(L) + 26)))
    res = q.get("resultat"); Lr = couper(m0, res["detail"], fp, E(x1 - x0 - 100)) if res else []; hr = 62 + 24 * len(Lr) if res else 0; H = 112 + (hr + 12 if res else 0) + hq + 20 + sum(h + 12 for _, _, h in lignes) + 78
    im = Image.new("RGB", (E(BASE), E(H)), FOND); d = ImageDraw.Draw(im); z = {}
    P = lambda *a: [v * e for v in a]
    for k in range(0, H, 4): d.rectangle(P(0, k, BASE, k + 4), fill=(14 + int(10 * k / H), 16 + int(6 * k / H), 22 + int(14 * k / H)))
    for yy in range(0, 200, 10):
        for xx in range(0, 260, 10):
            r = max(0.4, (1 - xx / 260) * 3 * (1 - yy / 200)); d.ellipse(P(xx - r, yy - r, xx + r, yy + r), fill=(78, 20, 34))
    d.polygon(P(44, 24, BASE - 92, 24, BASE - 106, 86, 30, 86), fill=ROUGE)
    d.text((E(58), E(55)), q["titre"].upper(), font=ft, fill=BLANC, anchor="lm")
    cx, cy = BASE - 55, 55; d.ellipse(P(cx - 25, cy - 25, cx + 25, cy + 25), fill=FOND2, outline=GRIS, width=E(2))
    for s in (1, -1): d.line(P(cx - 9, cy - 9 * s, cx + 9, cy + 9 * s), fill=BLANC, width=E(4))
    z["fermer"] = (cx - 30, cy - 30, cx + 30, cy + 30)
    def son(cx, cy, r, actif):
        d.ellipse(P(cx - r, cy - r, cx + r, cy + r), fill=BLANC if actif else JAUNE)
        if actif: k = r * 0.36; d.rectangle(P(cx - k, cy - k, cx + k, cy + k), fill=NOIR)
        else: k = r * 0.5; d.polygon(P(cx - k * 0.7, cy - k, cx - k * 0.7, cy + k, cx + k * 1.1, cy), fill=NOIR)
    y = 104
    if res:
        c = VERT if res["atteint"] else ORANGE; d.rounded_rectangle(P(x0, y, x1, y + hr), radius=E(16), fill=(16, 46, 32) if res["atteint"] else (58, 38, 12), outline=c, width=E(3)); coche(d, P, x0 + 42, y + hr / 2, 25, res["atteint"], e)
        d.text((E(x0 + 82), E(y + 27)), res["titre"], font=pol("gras", E(26)), fill=c, anchor="lm")
        for i, l in enumerate(Lr): d.text((E(x0 + 82), E(y + 56 + 24 * i)), l, font=fp, fill=BLANC, anchor="lm")
        y += hr + 12
    d.rounded_rectangle(P(x0, y, x1, y + hq), radius=E(20), fill=IVOIRE)
    for i, l in enumerate(Lq): d.text((E(x0 + 24), E(y + 15 + 34 * i + 17)), l, font=fq, fill=NOIR, anchor="lm")
    d.ellipse(P(x1 - 68, y + hq / 2 - 25, x1 - 18, y + hq / 2 + 25), fill=NOIR)
    if joue == "?": d.rectangle(P(x1 - 51, y + hq / 2 - 8, x1 - 35, y + hq / 2 + 8), fill=BLANC)
    else: d.polygon(P(x1 - 50, y + hq / 2 - 12, x1 - 50, y + hq / 2 + 12, x1 - 30, y + hq / 2), fill=JAUNE)
    z["ecouter:?"] = (x1 - 74, y + hq / 2 - 32, x1 - 12, y + hq / 2 + 32); y += hq + 20
    for ch, L, h in lignes:
        c, ici = ch["cle"], choisi == ch["cle"]; eteint = choisi is not None and not ici
        d.rounded_rectangle(P(x0, y, x1, y + h), radius=E(16), fill=(18, 62, 40) if ici else FOND2, outline=VERT if ici else JAUNE if joue == c else (72, 78, 98), width=E(3 if ici or joue == c else 2))
        if q.get("action"):
            if not eteint and not ici: icone(d, P, x0 + 46, y + h / 2, 28, c, e)
        elif not eteint and not ici: son(x0 + 46, y + h / 2, 28, joue == c); z["ecouter:" + c] = (x0 + 6, y + 4, x0 + 86, y + h - 4)
        if ici: d.line(P(x0 + 28, y + h / 2, x0 + 42, y + h / 2 + 14, x0 + 66, y + h / 2 - 16), fill=VERT, width=E(8), joint="curve")
        for i, l in enumerate(L): d.text((E(x0 + 94), E(y + h / 2 + 34 * (i - (len(L) - 1) / 2))), l, font=fc, fill=(120, 128, 148) if eteint else BLANC, anchor="lm")
        if choisi is None:
            b = (x1 - 150, y + h / 2 - 27, x1 - 14, y + h / 2 + 27); d.polygon(P(b[0] + 10, b[1], b[2], b[1], b[2] - 10, b[3], b[0], b[3]), fill=ROUGE)
            d.text((E((b[0] + b[2]) / 2), E(y + h / 2)), "CHOISIR", font=fb, fill=BLANC, anchor="mm"); z["choisir:" + c] = (x0 if q.get("action") else b[0] - 6, y + 4, x1 - 4, y + h - 4)
        y += h + 12
    y += 4; b = (x1 - 196, y, x1, y + 50); d.rounded_rectangle(P(*b), radius=E(12), fill=FOND, outline=GRIS, width=E(2))
    d.text((E((b[0] + b[2]) / 2), E(y + 25)), "CHANGER" if choisi is not None else "PLUS TARD", font=fb, fill=BLANC, anchor="mm"); z["changer" if choisi is not None else "tard"] = b
    if choisi is not None: d.text((E(x0 + 4), E(y + 25)), "C'EST PARTI !" if q.get("action") else "C'EST NOTÉ !", font=fl, fill=VERT, anchor="lm")
    else: d.text((E(x0 + 4), E(y + 25)), ("Rien ne part sans ton clic." if q.get("action") else "Écoute d'abord, choisis ensuite." if n < 2 else "Encore %d question%s après." % (n - 1, "s" if n > 2 else "")), font=fp, fill=GRIS, anchor="lm")
    d.rounded_rectangle((E(1.5), E(1.5), E(BASE - 1.5), E(H - 1.5)), radius=E(24), outline=ROUGE, width=E(3))
    im = im.resize((W, int(H * u)), Image.LANCZOS); mq = Image.new("L", im.size, 0); ImageDraw.Draw(mq).rounded_rectangle((0, 0, W - 1, im.size[1] - 1), radius=int(24 * u), fill=255)
    im.paste(tuple(int(CLE[i:i + 2], 16) for i in (1, 3, 5)), mask=mq.point(lambda v: 0 if v > 127 else 255)); return im, {k: tuple(v * u for v in r) for k, r in z.items()}

class Son:
    def __init__(s, muet=False): s.cle = None; s.fin = 0.0; s.n = 0; s.muet = muet; s.joues = []; s.verrou = threading.Lock()
    def jouer(s, cle, wav, texte):
        s.n += 1; n = s.n; s.cle = cle; s.fin = time.time() + 30; threading.Thread(target=s._fil, args=(n, wav, texte), daemon=True).start()
    def _fil(s, n, wav, texte):
        try:
            import wave
            p = chemin(wav) if wav else None
            if not p or not os.path.exists(p):
                if s.muet: raise FileNotFoundError(p)
                import voix_piper; p = voix_piper.synthetiser(texte)[0]
            with wave.open(p) as w: duree = w.getnframes() / float(w.getframerate())
            with s.verrou:
                if n != s.n: return
                if not s.muet:
                    import winsound; winsound.PlaySound(p, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                s.joues.append(os.path.basename(p)); s.fin = time.time() + duree
        except Exception as e:
            note(f"écoute impossible : {e!r}")
            if n == s.n: s.cle = None
    def arreter(s):
        with s.verrou:
            s.n += 1
            if s.cle is not None and not s.muet:
                import winsound; winsound.PlaySound(None, 0)
            s.cle = None
    def tic(s):
        if s.cle is not None and time.time() > s.fin: s.cle = None

class Bulle:
    def __init__(s, essai=False, fichiers=()):
        import tkinter as tk, panneau_resident as PR
        from PIL import ImageTk
        s.PR, s.ImageTk, s.essai = PR, ImageTk, essai; U = PR.U; s.file = File(*fichiers); s.son = Son(muet=essai); s.regl = dict(REGL)
        s.sw, s.sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); s.premier = PR.Premier(); s.gare = min(0, U.GetSystemMetrics(76)) - 3000
        r = s.root = tk.Tk(); r.overrideredirect(True); r.configure(bg=CLE); r.geometry(f"10x10+{s.gare}+0"); r.wm_attributes("-topmost", True); r.wm_attributes("-transparentcolor", CLE)
        s.c = tk.Canvas(r, bg=CLE, highlightthickness=0, cursor="hand2"); s.c.pack(fill="both", expand=True); r.update_idletasks()
        P = PR.P; s.hwnd = U.GetParent(r.winfo_id()); U.SetWindowLongPtrW(s.hwnd, -20, U.GetWindowLongPtrW(s.hwnd, -20) | 0x80000 | 0x08000000 | 0x80 | 0x8)
        vieux = U.GetWindowLongPtrW(s.hwnd, -4)
        s.proc = PR.PROC(lambda h, m, w, l: 3 if m == 0x21 else U.CallWindowProcW(vieux, h, m, w, l)); U.SetWindowLongPtrW(s.hwnd, -4, C.cast(s.proc, P).value)
        s.c.bind("<Button-1>", s.clic); s.c.bind("<Motion>", s.survol); s.c.bind("<Leave>", lambda e: s.cadre(None))
        s.q = None; s.n = 0; s.choisi = None; s.t_choisi = 0; s.visible = False; s.cle = None; s.zones = {}; s.hors_piste = None; s.vu = time.time(); s.t_jeu = 0; s.erreur = 0; s.t_dessin = []; s.sur = None
        s.journal = None; s.fini = False; s.qfin = None; s.t_fin = 0; s.fait = False
        import fin_course; s.fc = fin_course.Fin(); s.moment = "rien"; s.t_band = None; s.cle_b = None
    def etat(s):
        """(statut, phase, aux stands ?, vitesse) d'apres la memoire du jeu ; None = le jeu n'ecrit rien."""
        from lecteur_telemetrie import lire_bloc; from structures_acevo import Graphiques, Physique; import nom_circuit as NC
        g = lire_bloc("Local\\acevo_pmf_graphics", Graphiques); p = lire_bloc("Local\\acevo_pmf_physics", Physique)
        if g is None: return None
        z = g.session_state; s.cpt = (g.npos, g.total_lap_count, z.total_lap if z.total_lap >= 2 and z.time_left_ms <= 0 else 0, *(NC.ma_place(g) or (0, g.total_drivers)))
        ph = g.session_state.phase_name.decode(errors="replace").strip("\x00 ").lower()
        return g.status, ph, bool(g.is_in_pit_box or g.is_in_pit_lane), (p.speed_kmh if p else 0.0), (g.car_location, bool(g.session_state.ui_enable_drive), bool(g.session_state.restart_season_enabled))
    def statut(s): e = s.etat(); s.e = e; return None if e is None else e[0]
    def suivre(s, st):
        """Au bon moment ? La phase publiee par le jeu est « Ended », la voiture est arretee, et elle est aux stands (ou, si le jeu ne le dit pas, immobile depuis 4 s)."""
        t = time.time()
        if s.essai:
            for ev in s.journal.lire():
                if ev[0] in ("jeu", "debut"): s.fini = False; s.qfin = None; s.fait = False
                elif ev[0] in ("fin", "menu"): s.fini = True; s.t_fin = 0
        else:
            e = getattr(s, "e", None)
            if e != getattr(s, "e_vu", 0) and (e is None or s.e_vu is None or e[:3] + e[4:] != s.e_vu[:3] + s.e_vu[4:] if getattr(s, "e_vu", 0) != 0 else True): note(f"etat du jeu : {e}")
            s.e_vu = e; m = s.fc.pas(t, e[0], e[1], e[2], e[3], *s.cpt[:3]) if e else s.fc.pas(t, 0, "", False, 0)
            if m != s.moment: note(f"fin de course : {s.moment} -> {m} {getattr(s, 'cpt', '')}")
            if m == "rien": s.fini = False; s.qfin = None; s.fait = False; s.t_band = None
            elif s.moment == "rien": s.fini = True; s.t_fin = 0; s.fait = False; s.t_band = t; s.file.roule(); s.place_fin = s.cpt[3:5]
            s.moment = m; s.hors_piste = (s.hors_piste or t) if m == "fenetre" else None
        if s.fini and not s.fait and t - s.t_fin > 2 and s.choisi is None:
            s.t_fin = t; import etape_suivante as E
            s.qfin = E.question_fin(s.avec_place(E.ecrire_etat()) if not s.essai else None) if s.essai or os.path.exists(E.MODE) else None
    def avec_place(s, e):
        pl = getattr(s, "place_fin", (0, 0)); return {**e, "fin_le": round(s.t_band or 0), "abandon": bool(getattr(s.fc, "abandon", False)), "course": pl[1] > 1, "place": pl if pl[1] > 1 and 0 < pl[0] <= pl[1] else None}
    def montrer_bandeau(s):
        """Vrai si le bandeau est à l'écran. Seulement mode Marco allumé, 90 s au plus, sous le rétroviseur et la vignette."""
        if s.essai or s.moment != "bandeau" or not s.qfin or s.fait or time.time() - s.t_band > 90 or not s.regl["actif"] or not s.premier(): s.cle_b = None; return False
        u = s.sh / 1080 * s.regl["echelle"]; k = json.dumps([s.qfin["titre"], s.qfin["resultat"], u])
        if k != s.cle_b:
            im = bandeau(s.qfin["titre"], s.qfin["resultat"], u); s.photo = s.ImageTk.PhotoImage(im); s.c.delete("all"); s.zones = {}; s.sur = None; s.cle = None; s.c.create_image(0, 0, image=s.photo, anchor="nw"); s.cle_b = k
            w, h = im.size; s.PR.U.SetWindowPos(s.hwnd, s.PR.P(-1), (s.sw - w) // 2, int(s.sh * 0.27), w, h, 0x0010 | 0x0200)
            if not s.visible: s.visible = True; note("bandeau : %s" % (s.qfin["resultat"] or {}).get("titre"))
        return True
    def agir(s, cle):
        import etape_suivante as E, subprocess
        note(f"action {cle}"); s.fait = True; s.qfin = None
        if s.essai: s.actions.append(cle); return
        subprocess.Popen([E.PYW, os.path.join(A, "lanceur", "etape_suivante.py"), cle], close_fds=True, creationflags=0x08000000)
    def zone(s, x, y): return next((k for k, r in s.zones.items() if r[0] <= x <= r[2] and r[1] <= y <= r[3]), None)
    def cadre(s, k):
        if k == s.sur: return
        s.sur = k; s.c.delete("sur")
        if k and not k.startswith("ecouter") : r = s.zones[k]; s.c.create_rectangle(*r, outline="#ffffff", width=max(2, int(3 * s.sh / 1080)), tags="sur")
        elif k: r = s.zones[k]; s.c.create_oval((r[0] + r[2]) / 2 - 33 * s.sh / 1080, (r[1] + r[3]) / 2 - 33 * s.sh / 1080, (r[0] + r[2]) / 2 + 33 * s.sh / 1080, (r[1] + r[3]) / 2 + 33 * s.sh / 1080, outline="#ffffff", width=max(2, int(3 * s.sh / 1080)), tags="sur")
    def survol(s, e): s.cadre(s.zone(e.x, e.y))
    def clic(s, e):
        k = s.zone(e.x, e.y)
        if not k or not s.q: return
        quoi, _, c = k.partition(":"); note(f"clic {k} ({s.q['id']})")
        if getattr(s, "recit", None): s.recit.arreter(); s.recit = None
        try:
            if quoi == "ecouter":
                if s.son.cle == c: s.son.arreter()
                else:
                    ch = next((x for x in s.q["choix"] if x["cle"] == c), None); s.son.arreter()
                    s.son.jouer(c, ch.get("wav") if ch else s.q.get("question_wav"), ch["texte"] if ch else s.q["question"])
            elif quoi == "choisir": s.son.arreter(); s.file.repondre(s.q, next(x for x in s.q["choix"] if x["cle"] == c)); s.choisi = c; s.t_choisi = time.time()
            elif quoi == "changer": s.file.annuler(s.q); s.choisi = None; s.t_fin = 0
            elif quoi == "tard": s.son.arreter(); s.file.tard.add(s.q["id"]); s.q = None
            elif quoi == "fermer": s.son.arreter(); s.file.ferme = True; s.q = None; s.choisi = None
        except Exception as x: note(f"clic refusé : {x!r}")
        s.jour()
    def jour(s):
        """Choisit quoi montrer, redessine si quelque chose a change, montre ou range la fenetre."""
        if s.montrer_bandeau(): return
        s.son.tic(); t = time.time(); voir = s.hors_piste is not None and t - s.hors_piste >= s.regl["attente_s"] and s.regl["actif"] and s.premier()
        if s.choisi is not None and s.q and s.q.get("action") and t - s.t_choisi > s.regl["action_s"]: c = s.choisi; s.choisi = None; s.q = None; s.agir(c)
        if s.choisi is not None and t - s.t_choisi > s.regl["changer_s"]: s.choisi = None; s.q = None
        if voir and s.choisi is None:
            q, s.n = s.file.suivante()
            if s.fini and s.qfin and not s.fait and not s.file.ferme and "fin_seance" not in s.file.tard: q, s.n = s.qfin, 1
            if q != s.q: s.q = q; s.son.arreter() if s.son.cle is not None else None
        if not voir or not s.q:
            if s.visible: s.PR.U.SetWindowPos(s.hwnd, None, s.gare, 0, 0, 0, 0x0001 | 0x0004 | 0x0010 | 0x0200); s.visible = False; s.son.arreter(); note("rangée")
            return
        u = s.sh / 1080 * s.regl["echelle"]; cle = json.dumps([s.q, s.n, s.son.cle, s.choisi, u], sort_keys=True)
        if cle != s.cle:
            t0 = time.perf_counter(); im, s.zones = dessiner(s.q, u, s.n, s.son.cle, s.choisi)
            if im.size[1] > s.sh * 0.94: k = s.sh * 0.94 / im.size[1]; im, s.zones = dessiner(s.q, u * k, s.n, s.son.cle, s.choisi)
            s.im = im; s.photo = s.ImageTk.PhotoImage(im); s.c.delete("all"); s.sur = None; s.c.create_image(0, 0, image=s.photo, anchor="nw"); s.cle = cle; s.taille = im.size; s.t_dessin.append(time.perf_counter() - t0)
            s.place(); s.root.update_idletasks()
        elif not s.visible: s.place()
        if s.q is s.qfin and s.qfin and s.qfin.get("recit") and getattr(s, "recit_de", None) != s.qfin["recit"] and not s.essai:
            s.recit_de = s.qfin["recit"]
            try: sys.path.insert(0, os.path.join(A, "histoire")); import dire_histoire as DH; s.recit = DH.dire_la_fin()
            except Exception as x: note(f"fin racontée : {x!r}")
    def place(s):
        w, h = s.taille; m = int(s.regl["marge"] * s.sw); x = s.sw - w - m if s.regl["cote"] == "droite" else m
        s.PR.U.SetWindowPos(s.hwnd, s.PR.P(-1), x, (s.sh - h) // 2, w, h, 0x0010 | 0x0200)
        if not s.visible: s.visible = True; note(f"montrée : {s.q['id']} en {x},{(s.sh - h) // 2} {w}x{h}")
    def pas(s):
        t = time.time()
        if not s.essai and t - s.t_jeu > 10:
            s.t_jeu = t
            if s.PR.jeu_ouvert(): s.vu = t
            elif t - s.vu > 180: s.son.arreter(); return False
        s.regl = {**REGL, **lire(REGLAGES, {})}; st = s.statut()
        if not s.essai:
            if st is None or (s.e and s.e[3] > 5 and s.choisi is not None): s.choisi = None; s.q = None
        elif st == 2 or st is None:
            if st == 2:
                s.file.roule()
                if s.choisi is not None: s.choisi = None; s.q = None
            s.hors_piste = None
        elif s.essai and s.hors_piste is None: s.hors_piste = t
        s.suivre(st); s.jour(); return True
    def boucle(s):
        try:
            if not s.pas(): s.root.destroy(); return
        except Exception as e:
            if time.time() - s.erreur > 30: s.erreur = time.time(); note(f"erreur : {e!r}")
        s.root.after(300 if not s.visible else 150, s.boucle)

def main():
    import panneau_resident as PR
    m = PR.K.CreateMutexW(None, False, "Atelier_ACE_bulle_choix")
    if not m or C.get_last_error() == 183: return
    try: C.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    b = Bulle(); note(f"départ {b.sw}x{b.sh}"); b.boucle(); b.root.mainloop(); note("fin")

def essai(dossier):
    import panneau_resident as PR, tempfile, shutil
    PR.bureau_invisible(); C.windll.shcore.SetProcessDpiAwareness(2); globals()["note"] = lambda t: None; os.makedirs(dossier, exist_ok=True)
    tmp = tempfile.mkdtemp(); fq, fr = os.path.join(tmp, "q.json"), os.path.join(tmp, "r.json"); l = lire(QUESTIONS, []); l[0]["etat"] = "a_poser"
    l.append({"id": "essai2", "titre": "Deuxième question d'essai", "question": "Une question un peu plus longue, pour voir si le texte passe bien à la ligne dans la bulle ?", "choix": [{"cle": "oui", "texte": "Oui"}, {"cle": "non", "texte": "Non, et voici une réponse longue qui doit tenir sur deux lignes"}]}); ecrire(fq, l)
    b = Bulle(True, (fq, fr)); et = [2]; b.actions = []; jd = os.path.join(tmp, "Logs"); os.makedirs(jd)
    import journal_jeu; b.journal = journal_jeu.Suivi(jd)
    def journal(x, nom="log-1.txt"): open(os.path.join(jd, nom), "a", encoding="utf-8").write("[2026-12-23 15:00:00.000] [gameface] [info] " + x + "\n")
    journal("request made GameModeRequestStart")
    b.statut = lambda: et[0]; prem = [True]; b.premier = lambda: prem[0]; b.boucle(); J = {}; U = PR.U; act = U.GetActiveWindow()
    def x(): r = PR.W.RECT(); C.windll.user32.GetWindowRect(PR.P(b.hwnd), C.byref(r)); return r.left, r.top, r.right, r.bottom
    def tourner(sec):
        f = time.time() + sec
        while time.time() < f: b.root.update(); time.sleep(0.004)
    def clic(k):
        r = b.zones[k]; xy = int((r[1] + r[3]) / 2) << 16 | int((r[0] + r[2]) / 2)
        for m, w in ((0x200, 0), (0x201, 1), (0x202, 0)): a = (C.c_uint8 * 256)(); a[1] = 0x80 if w else 0; U.SetKeyboardState(a); U.SendMessageW(b.c.winfo_id(), m, w, xy); tourner(0.05)
    img = lambda n: b.im.save(os.path.join(dossier, n + ".png"))
    tourner(1.6); J["1 en piste : cachée"] = x()[0] < 0
    et[0] = 3; t = time.time()
    while not b.visible and time.time() - t < 5: tourner(0.02)
    J["2 pause : montrée après 1 s"] = 1.0 <= time.time() - t < 1.8; J["temps_avant_montrer_s"] = round(time.time() - t, 2); r = x(); J["place"] = r; J["3 tout dans l'écran"] = r[0] >= 0 and r[2] <= b.sw and r[1] >= 0 and r[3] <= b.sh; img("1_question")
    J["4 clic sans activation"] = U.SendMessageW(b.c.winfo_id(), 0x21, b.hwnd, 0x02010001) in (3, 4)
    clic("ecouter:A"); tourner(0.3); a1 = b.son.cle; img("2_ecoute"); clic("ecouter:C"); tourner(0.3); J["5 une seule écoute à la fois"] = a1 == "A" and b.son.cle == "C" and b.son.joues == ["A.wav", "C.wav"]
    clic("ecouter:C"); J["6 recliquer arrête"] = b.son.cle is None
    clic("tard"); tourner(0.4); J["7 plus tard : question suivante"] = b.q["id"] == "essai2"; img("3_longue")
    clic("fermer"); tourner(0.5); J["8 croix : rangée"] = not b.visible and x()[0] < 0
    et[0] = 2; tourner(0.7); et[0] = 3; tourner(1.8); J["9 pause suivante : revient"] = b.visible and b.q["id"] == l[0]["id"]
    clic("choisir:B"); tourner(0.3); img("4_choisi"); rep = lire(fr, {}).get(l[0]["id"], {}); J["10 réponse écrite avec l'heure"] = rep.get("cle") == "B" and bool(rep.get("heure")); clic("changer"); tourner(0.3); J["11 changer : la question revient"] = b.q["id"] == l[0]["id"] and b.choisi is None
    clic("choisir:D"); et[0] = 2; tourner(0.7); J["12 il roule : cachée"] = x()[0] < 0; J["13 marquée répondue"] = [q["etat"] for q in lire(fq, [])[:1]] == ["repondu"] and lire(fr, {})[l[0]["id"]]["cle"] == "D"
    et[0] = 3; tourner(1.8); J["14 question suivante seulement"] = b.visible and b.q["id"] == "essai2"; prem[0] = False; tourner(0.6); J["15 jeu pas devant : cachée"] = x()[0] < 0
    prem[0] = True; journal("request made GameModeRequestTerminateSession"); tourner(1.2); J["18 fin de séance : proposée d'abord"] = b.visible and b.q["id"] == "fin_seance"; J["choix"] = [c["texte"] for c in b.q["choix"]]; img("5_fin")
    clic("choisir:rejouer"); tourner(1.0); img("6_parti"); clic("changer"); tourner(2.6); J["19 changer annule l'action"] = b.actions == [] and b.q["id"] == "fin_seance"
    clic("choisir:rejouer"); tourner(3.6); J["20 action partie après 3 s, une fois"] = b.actions == ["rejouer"]; tourner(2.5); J["21 pas reposée"] = b.actions == ["rejouer"] and (not b.q or b.q["id"] != "fin_seance")
    journal("request made GameModeRequestStart"); et[0] = 2; tourner(0.7); et[0] = 3; tourner(1.8); J["22 simple pause : pas de question de fin"] = not b.q or b.q["id"] != "fin_seance"
    J["16 fenêtre active inchangée"] = U.GetActiveWindow() == act; J["dessin_ms"] = [round(v * 1000) for v in b.t_dessin]; ex = U.GetWindowLongPtrW(b.hwnd, -20); J["17 styles"] = all(ex & v for v in (0x08000000, 8, 0x80))
    print(json.dumps(J, ensure_ascii=False, indent=1)); shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__":
    if "--essai" in sys.argv: essai(sys.argv[sys.argv.index("--essai") + 1])
    else: main()
