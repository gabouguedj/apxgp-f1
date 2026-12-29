# -*- coding: utf-8 -*-
'LES BULLES DE VIRAGE, de chaque côté du rétroviseur virtuel .'
import json, math, os, re, sys, threading, time
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw, ImageFont
import styles_panneaux as ST
import croquis_virage as croquis, soleil, languette_appel as LA, a_l_ecran as E
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI)
FICHIER, PROCHAIN, REGLAGES, MODE_ACTIF = os.path.join(ICI, "a_l_ecran.json"), os.path.join(ICI, "prochain_virage.json"), os.path.join(ICI, "bulle_reglages.json"), os.path.join(RAC, "MODE_ACTIF")

R = {"actif": True, "bip": True, "radar_m": 200, "gauche": True, "droite": True, "ecart_du_centre": 0.215, "haut": 0.01, "echelle": 1.0, "opacite": 1.0, "seule_s": 12.0, "decalee_s": 5.0, "suite_s": 25.0, "mini_s": 5.0, "fondu_s": 0.4, "glisse_mini_s": 0.2, "glisse_maxi_s": 0.35, "reste_s": 2.0, "pousse_s": 0.35, "rond": False, "gauche_partout": False}
def regler():
    try: R.update({k: v for k, v in json.load(open(REGLAGES, encoding="utf-8")).items() if k in R})
    except Exception: pass
WL, HL = 470, 266
WG, HG, WC, HC, WD, HD, WM, HM, ECART = 288, 276, 118, 92, 232, 222, 288, 100, 5
def echelle(sh): return sh / 1080.0 * R["echelle"]
_FIGE = [None, 0.0]
def chargement():
    "L'écran de chargement est encore là :"
    if os.environ.get("ACE_BULLE_AU_STAND"): return False
    import ctypes as C
    k = C.windll.kernel32; k.OpenMutexW.restype = C.c_void_p; h = k.OpenMutexW(0x100000, False, "Atelier_ACE_ecran_chargement")
    if h: k.CloseHandle(C.c_void_p(h)); return True
    try:
        import sys; sys.path.insert(0, os.path.join(RAC, "coach")); from lecteur_telemetrie import lire_bloc; from structures_acevo import Graphiques, Physique
        g, p = lire_bloc("Local\\acevo_pmf_graphics", Graphiques), lire_bloc("Local\\acevo_pmf_physics", Physique); 
        if not g or not p: return False
        if g.status not in (2, 3): return True
        if p.packet_id != _FIGE[0]: _FIGE[:] = [p.packet_id, time.time()]
        if g.status == 2 and time.time() - _FIGE[1] > 3: return True
        return bool(g.is_in_pit_box and p.speed_kmh < 3)
    except Exception: return False
def court(n):
    """« Virage 12 » -> « V12 », « Virages 13 et 14 » -> « V13-14 » ; un vrai nom reste entier."""
    return re.sub(r"^Virages? (\d+)(?: (?:et|à) (\d+))?", lambda m: "V" + m[1] + ("-" + m[2] if m[2] else ""), n)
def bord(cote, sw): d = int(R["ecart_du_centre"] * sw); return sw // 2 + d if cote == "droite" else sw // 2 - d
_AIDE = [0, 0.0, 0.0]
def aide_ouverte(t):
    """« Marco Marco » vient d'être dit, ou la souris est dans le coin : aide_memoire.py occupe l'angle en haut à droite (volet\\aide_ouverte.json : jusqu'à quand)."""
    if t - _AIDE[2] > .08:
        _AIDE[2] = t
        try:
            f = os.path.join(ICI, "aide_ouverte.json"); m = os.stat(f).st_mtime_ns
            if m != _AIDE[0]: _AIDE[1] = float(json.load(open(f, encoding="utf-8"))["jusqua"]); _AIDE[0] = m
        except Exception: pass
    return t < _AIDE[1]
def RETRO_SUPPOSE(sw, sh): w = 0.42 * sw; return (int(sw / 2 - w / 2), 0, int(sw / 2 + w / 2), int(0.2 * sh))
FOND, FOND2, BLANC, GRIS, NOIR = (14, 16, 22), (38, 42, 54), (255, 255, 255), (176, 186, 208), (10, 12, 18)
IVOIRE, BLEU, JAUNE, ROUGE, ALERTE, RAIL = (250, 244, 228), (56, 182, 255), (255, 212, 0), (230, 30, 55), (200, 16, 40), (66, 72, 90)
NOTES = {"vert": (46, 204, 113), "vert_pale": (178, 224, 92), "orange": (255, 160, 40), "rouge": (255, 92, 92), "gris": (150, 156, 170)}
def coul(n): return NOTES["gris" if n is None else "vert" if n >= 85 else "vert_pale" if n >= 70 else "orange" if n >= 50 else "rouge"]
PAIRES = {"passé": (NOIR, IVOIRE), "arrive": (NOIR, BLEU), "texte": (BLANC, FOND), "gris": (GRIS, FOND), "danger": (BLANC, ALERTE), "jaune": (JAUNE, FOND), **{"note " + k: (NOIR, v) for k, v in NOTES.items()}, **{"sur noir " + k: (v, FOND) for k, v in NOTES.items()}}
FORMES = {"apres": "trois soleils, pointe à gauche", "avant": "grand cadran, pointe à droite"}
ETIQ = {"bilan": "FIN DE TOUR", "reponse": "RÉPONSE", "scenario": "RADIO", "recompense": "RÉCOMPENSE", "rappel": "RAPPEL", "securite": "ATTENTION"}
UN = {"m": " m", "kmh": " km/h"}
MOMENTS = (("entree", "ENTRÉE"), ("corde", "CORDE"), ("sortie", "SORTIE"))
def _poids():
    try: sys.path.insert(0, os.path.join(RAC, "coach")); import arbre_virage as AV; return AV.POIDS_PHASE
    except Exception: return {}
def sujets(arbre):
    """Les rayons, toujours aux mêmes places : ceux de l'arbre d'aujourd'hui. Un vieil arbre : un sujet d'avant prend la place d'un sujet absent ; sinon la place reste grise."""
    try: sys.path.insert(0, os.path.join(RAC, "coach")); import arbre_virage as AV; base = list(AV.SUJETS)
    except Exception: base = []
    la = []; [la.append(x) for mo, _ in MOMENTS for x in (arbre.get("arbre") or {}).get(mo) or {} if x not in la]; autres = [x for x in la if x not in base]
    out = [x if x in la or not autres else autres.pop(0) for x in base]; return out + autres
def note_moment(arbre, mo, poids=None):
    """La note d'un moment, à lui seul : moyenne de ses branches mesurées, pondérée comme l'arbre."""
    p = _poids() if poids is None else poids; p = p.get(mo, p) if isinstance(p.get(mo), dict) else p; l = [(p.get(s, 0.25), f["note"]) for s, f in (arbre["arbre"].get(mo) or {}).items() if f.get("note") is not None]
    return round(sum(a * n for a, n in l) / sum(a for a, _ in l)) if l and sum(a for a, _ in l) else None
@lru_cache(None)
def police(gras, px):
    n = {"n": "Unbounded-Black.ttf", "b": "Saira-Bold.ttf", "s": "Saira-SemiBold.ttf"}[gras]
    try: return ImageFont.truetype(os.path.join(ICI, "polices", n), px)
    except Exception: return ImageFont.load_default()
@lru_cache(4000)
def largeur(t, f, px): return police(f, px).getlength(t)
@lru_cache(None)
def consignes():
    try: sys.path.insert(0, os.path.join(RAC, "coach")); import parlotte; return {k: b["a"][0] for k, b in parlotte.B.items() if b.get("a")}
    except Exception: return {}
def maj(t): return t[:1].upper() + t[1:]
class Outil:
    """Formes dessinées 2 fois plus grand sur fond transparent puis réduites (bords lisses) ; les textes viennent après, à la vraie taille."""
    def __init__(s, u, w, h): s.k = u; s.t = (int(w * u), int(h * u)); s.g = Image.new("RGBA", (s.t[0] * 2, s.t[1] * 2), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.g); s.q = []; s.J = {"textes": [], "soleils": {}}; s.L = []; s.net = []; s.brut = False; s.c = lambda c, role="fond": c if s.brut else ST.coul(c, role)
    def P(s, xy): z = s.k * 2; return [v * z for v in xy]
    def poly(s, c, *pts): s.d.polygon(s.P(pts), fill=s.c(c, "texte" if c[:3] == NOIR else "fond" if c[:3] in (IVOIRE, BLEU) or max(c[:3]) <= 110 else "trace"))
    def rect(s, x0, y0, x1, y1, c): s.d.rectangle(s.P((x0, y0, x1, y1)), fill=s.c(c))
    def boite(s, x0, y0, x1, y1, r, c, bord=None, e=2.6): (not s.brut and ST.boite(s, x0, y0, x1, y1, r, c, bord, e)) or s.d.rounded_rectangle(s.P((x0, y0, x1, y1)), radius=r * s.k * 2, fill=c, outline=bord, width=max(1, int(e * s.k * 2)) if bord else 0)
    def rond(s, x, y, r, c, bord=None, e=2.0): s.d.ellipse(s.P((x - r, y - r, x + r, y + r)), fill=s.c(c), outline=s.c(bord, "bord"), width=max(1, int(e * s.k * 2)) if bord else 0)
    def arc(s, x, y, r, a0, a1, c, e): s.d.arc(s.P((x - r - e / 2, y - r - e / 2, x + r + e / 2, y + r + e / 2)), a0, a1, fill=s.c(c, "trace"), width=max(1, int(e * s.k * 2)))
    def trait(s, pts, c, e, rond=True):
        s.d.line(s.P([v for p in pts for v in p]), fill=s.c(c, "trace"), width=max(1, int(e * s.k * 2)), joint="curve")
        if rond:
            for p in (pts[0], pts[-1]): z = s.k * 2; s.d.ellipse([(p[0] - e / 2) * z, (p[1] - e / 2) * z, (p[0] + e / 2) * z, (p[1] + e / 2) * z], fill=s.c(c, "trace"))
    def larg(s, t, f, px): return largeur(t, f, int(px * s.k)) / s.k
    def texte(s, x, y, t, f, px, c, place, ancre="ls", mini=0.62, role=None):
        p0 = px; l = s.larg(t, f, px)
        if l > place: px = max(p0 * mini, px * place / l)
        while px > p0 * mini and s.larg(t, f, px) > place: px -= 0.5
        if s.larg(t, f, px) > place:
            while len(t) > 2 and s.larg(t + "…", f, px) > place: t = t[:-1].rstrip()
            t += "…"
        l = s.larg(t, f, px); s.q.append((x * s.k, y * s.k, t, f, int(px * s.k), c, ancre)); s.J["textes"].append({"texte": t, "l": l, "place": place, "y": y, "px": px, "role": role}); return l
    def rendre(s):
        im = ST.matiere(s, s.g.reduce(2)); d = ImageDraw.Draw(im)
        for x, y, t, f, px, c, a in s.q: ST.texte(im, d, x, y, t, police(f, px), px, c, a, s.k)
        return im
class Sous:
    """Le même outil, déplacé et réduit : pour poser un pictogramme de croquis_virage.py en petit."""
    def __init__(s, o, x, y, k): s.o, s.x, s.y, s.k = o, x, y, k
    def X(s, p): return [v * s.k + (s.y if i % 2 else s.x) for i, v in enumerate(p)]
    def poly(s, c, *p): s.o.poly(c, *s.X(p))
    def rect(s, x0, y0, x1, y1, c): s.o.rect(*s.X((x0, y0, x1, y1)), c)
    def boite(s, x0, y0, x1, y1, r, c, bord=None): s.o.boite(*s.X((x0, y0, x1, y1)), r * s.k, c, bord, 2.6 * s.k)
    def rond(s, x, y, r, c): s.o.rond(*s.X((x, y)), r * s.k, c)
    def arc(s, x, y, r, a, b, c, e): s.o.arc(*s.X((x, y)), r * s.k, a, b, c, e * s.k)
    def trait(s, pts, c, e, rond=True): s.o.trait([tuple(s.X(p)) for p in pts], c, e * s.k, rond)
    def texte(s, x, y, t, f, px, c, place, ancre="ls", mini=0.62, role=None): return s.o.texte(*s.X((x, y)), t, f, px * s.k, c, place * s.k + 1, ancre, mini, "picto")
def lignes(o, t, x, y, place, haut, grand, petit, c=BLANC, milieu=0.5, ancre="ls"):
    """Le texte sur autant de lignes qu'il faut, dans la plus grande taille qui tient ; deux lignes de longueur proche ; coupé par « … » en dernier recours."""
    t = re.sub(r"(\w) (\d{1,2})\b(?= |$)", "\\1\u00a0\\2", t).replace(" : ", "\u00a0: ")
    for px in range(grand, petit - 1, -1):
        L, cur = [], ""
        for mot in t.split(" "):
            e = (cur + " " + mot).strip(" ")
            if o.larg(e, "b", px) <= place: cur = e
            else: L.append(cur); cur = mot
        L = [l for l in L + [cur] if l]
        if len(L) * px * 1.16 <= haut and all(o.larg(l, "b", px) <= place for l in L): break
    if len(L) == 2:
        m = t.split(" "); k = min(range(1, len(m)), key=lambda i: max(o.larg(" ".join(m[:i]), "b", px), o.larg(" ".join(m[i:]), "b", px))); L = [" ".join(m[:k]), " ".join(m[k:])]
    mx = max(1, int(haut / (px * 1.16)))
    if len(L) > mx: L = L[:mx]; L[-1] = L[-1].rsplit(" ", 1)[0] + "…"
    y0 = y + (haut - len(L) * px * 1.16) * milieu
    for i, l in enumerate(L): o.texte(x, y0 + (i + 0.84) * px * 1.16, l, "b", px, c, place, ancre, role="reproche" if ancre == "ms" else None)
VERRE = FOND + (236,)
def ondes(o, x, y): o.boite(x - 13, y - 12, x + 13, y + 12, 7, NOIR); [o.trait([(x - 8 + i * 4, y - h), (x - 8 + i * 4, y + h)], JAUNE, 2.2) for i, h in enumerate((3, 7, 5, 8, 3))]
def fleche(o, w, h, bout, gauche, c):
    """L'étiquette des styles à l'encre (manga, comics) : une seule flèche, son trait noir tout autour."""
    m = ST.T["trait"] * .5; f = (lambda x: x) if gauche else (lambda x: w - x); P = lambda m: [v for x, y in ((1.7 * m, h / 2), (bout + .4 * m, m), (w - m, m), (w - m, h - m), (bout + .4 * m, h - m)) for v in (f(x), y)]; q = ST.coul(c, "fond"); av = o.brut; o.brut = True; o.poly(ST.T["encre"], *P(0)); o.poly(q, *P(m)); o.brut = av
def etiquette(o, w, gauche, nom, num, parle):
    """Le nom et son numéro en petit, dans une étiquette arrondie dont la pointe dit le sens : derrière (à gauche) ou devant (à droite)."""
    h = 32; c = IVOIRE if gauche else BLEU
    def forme(e, c): f = (lambda x: x) if gauche else (lambda x: w - x); o.boite(*sorted((f(24), f(w - e)))[:1], e, sorted((f(24), f(w - e)))[1], h - e, 16 - e, c); o.poly(c, f(1.5 * e), h / 2, f(17 + e * .4), e, f(60), e, f(60), h - e, f(17 + e * .4), h - e)
    if parle: forme(0, JAUNE)
    fleche(o, w, h, 20, gauche, JAUNE if parle else c) if ST.T.get("trait") else forme(2.6 if parle else 0, c)
    x0, x1 = (20, w - 12) if gauche else (14, w - 20)
    if parle: ondes(o, x1 - 11, 16); x1 -= 30
    num = "" if num and num.lower() == nom.lower() else num; ln = o.larg(num, "s", 12.5) if num else 0; num, ln = (num, ln) if o.larg(nom.upper(), "b", 23 * .72) <= x1 - x0 - ln - 7 else ("", -7); l = o.texte(x0, 24, nom.upper(), "b", 23, NOIR, x1 - x0 - ln - 7, "ls", 0.5, "nom")
    if num: o.texte(x0 + l + 7, 23.5, num, "s", 12.5, NOIR, ln + 1, "ls", 1, "numero")
def num_(m):
    v = m.get("numeros") or []; return "virages %d %s %d" % (v[0], "et" if len(v) == 2 else "à", v[-1]) if len(v) > 1 else "virage %s" % m["numero"] if m.get("numero") else ""
WP, HP, HB, HPD = 176, 184, 58, 184

K2 = 232 / 288.0; PLACE_G = 547
FORMATS = {"grande": (WL, HL), "moyenne": (int(WG * K2 + .5), int(HG * K2)), "petite": (WP, HP), "bande": (WP, HB), "compacte": (WC, HC), "sujet": (400, 266)}
def special(m): return bool(((m or {}).get("arbre") or {}).get("specialite")) and not R["gauche_partout"]
def format_suite(n): return "grande" if not n or n < 2 else "moyenne" if n == 2 else "petite"
SOLEILS_DE = {}
def chrono_de(a):
    """(son temps, celui de l'IA, l'écart) : la clé « temps » du coach si elle est là, sinon « chrono » (chrono_virage.py)."""
    T, c = (a or {}).get("temps") or {}, (a or {}).get("chrono") or {}
    if T.get("toi") is not None: e = T.get("ecart"); return T["toi"], T.get("ia"), e if e is not None or T.get("ia") is None else T["toi"] - T["ia"]
    return c.get("s"), c.get("ia"), c.get("ecart")
def virgule(v): return ("%.2f" % v).replace(".", ",")
def signe(e): return ("+" if e > 0 else "−" if e < 0 else "") + virgule(abs(e))
def coul_ecart(e, ia): p = 100.0 * e / ia; return NOTES["vert" if p <= 3 else "vert_pale" if p <= 8 else "orange" if p <= 16 else "rouge"]
def clignotent(a, dl, F):
    """Ce qui clignote : la plus mauvaise des trois phases, toujours ; et UN chiffre, le plus parlant : l'écart s'il coûte plus de 8 % du temps de l'IA (ou s'il bat l'IA), sinon les points gagnés ou perdus s'il y en a 8 ou plus [C]."""
    s, ia, e = chrono_de(a); q = {F["pire"]} if F["pire"] else set()
    if e is not None and ia and (100.0 * e / ia > 8 or e < 0): q.add("ecart")
    elif abs(dl or 0) >= 8: q.add("points")
    return q
def boite_ecart(o, x, y, w, h, a, on, px, titre=True):
    """L'écart avec l'IA, en gros ; il clignote en s'inversant."""
    s, ia, e = chrono_de(a); xm = x + w / 2
    if e is None or not ia:
        o.boite(x, y, x + w, y + h, 18 if h > 40 else 13, VERRE); o.texte(xm, y + h * .5 + 6, "PAS DE CHRONO" if s is None else "PAS DE TEMPS IA", "b", 16, GRIS, w - 16, "ms", .55, "chrono"); return
    k = coul_ecart(e, ia); o.boite(x, y, x + w, y + h, 18 if h > 40 else 13, k if on else VERRE, k, 2.6); c = NOIR if on else k
    if titre: o.texte(xm, y + 17, "SUR L'IA" if e >= 0 else "PLUS VITE QUE L'IA", "b", 13.5, c, w - 16, "ms", .7)
    o.texte(xm, y + (h - 11 if titre else h / 2 + px * .36), signe(e), "b", px, c, w - 14, "ms", .5, "ecart")
def cellule_phase(o, x, y, w, h, t, f, faute, pire, on):
    """Une phase : son nom, sa note en gros, son reproche dessous ; la plus mauvaise est rouge et clignote."""
    n = f["note"]; c = coul(n); vif = pire and on; o.boite(x, y, x + w, y + h, 15, ALERTE if vif else (58, 14, 24, 246) if pire else VERRE, BLANC if vif else NOTES["rouge"] if pire else c, 2.2); xm = x + w / 2
    pe = f.get("perdu_s") or 0; o.texte(xm, y + 15.5, t + (" +%s" % ("%.1f" % pe).replace(".", ",") if pe >= .05 else ""), "b", 13, BLANC if pire else GRIS, w - 8, "ms", .75, "phase"); o.texte(xm, y + 49, "–" if n is None else str(n), "n", 34, BLANC if vif else c, w - 10, "ms", .6, "note phase")
    lignes(o, (f["texte"] if faute else "Bien" if n is not None else "–") or "–", xm, y + 54, w - 8, h - 58, 17, 11, BLANC if faute or vif else c, ancre="ms")
MIEUX, MOINS_BIEN = (20, 255, 70), (255, 24, 44)
def progres(o, x, y, w, h, ray, dl):
    """L'écart avec le passage d'avant, dans sa propre pastille : flèche et points, vert fluo si c'est mieux, rouge vif si c'est moins bien."""
    c, e = (MIEUX, NOIR) if dl > 0 else (MOINS_BIEN, BLANC); o.boite(x, y, x + w, y + h, ray, c); m = x + w / 2; a = w * .27; y0, y1 = y + h * .14, y + h * .47
    o.poly(e, *((m - a, y1, m + a, y1, m, y0) if dl > 0 else (m - a, y0, m + a, y0, m, y1))); o.texte(m, y + h * .88, "%d" % abs(dl), "b", h * .43, e, w - 6, "ms", role="progres")
def dessiner_gauche(m, parle=False, u=2.0, journal=False, pousse=1.0):
    'La bulle du virage qui vient de passer, en grand .'
    o = Outil(u, WG, HG); a = m.get("arbre") or {}; n = m.get("note"); dl = m.get("delta"); on = not m.get("_eteint"); F = E.phases_de(a); K = clignotent(a, dl, F); etiquette(o, WG, True, m["virage"], num_(m), parle)
    y = 36; o.boite(0, y, 124, y + 77, 22, coul(n)); o.texte(62, y + 61, "–" if n is None else str(n), "n", 63, NOIR, 112, "ms", 0.5, "note"); x = 129; w = WG - x
    if not a:
        o.boite(x, y, WG, y + 77, 22, VERRE); o.texte(x + w / 2, y + 30, "PAS NOTÉ" if n is None else "NOTE SEULE", "b", 19, GRIS, w - 18, "ms"); m.get("raison") and lignes(o, m["raison"], x + w / 2, y + 34, w - 18, 38, 19, 12, ancre="ms"); return (o.rendre(), o.J) if journal else o.rendre()
    boite_ecart(o, x, y, w, 47 if dl else 77, a, on or "ecart" not in K, 41 if dl else 47, not dl)
    if dl:
        c, e = (MIEUX, NOIR) if dl > 0 else (MOINS_BIEN, BLANC); vif = on or "points" not in K; y0 = y + 51; o.boite(x, y0, WG, y0 + 26, 13, c if vif else VERRE, c, 2.0); e = e if vif else c; t = "%d point%s" % (abs(dl), "s" if abs(dl) > 1 else ""); l = o.larg(t, "b", 18); x0 = x + (w - l - 24) / 2
        o.poly(e, *((x0, y0 + 19, x0 + 17, y0 + 19, x0 + 8.5, y0 + 6) if dl > 0 else (x0, y0 + 7, x0 + 17, y0 + 7, x0 + 8.5, y0 + 20))); o.texte(x0 + 24, y0 + 19.4, t, "b", 18, e, w - 30, role="progres")
    s, ia, _ = chrono_de(a); y = 118
    for i, (t, v, q) in enumerate((("TOI", s, BLANC), ("IA", ia, BLEU))):
        w2 = (WG - 5) / 2.0; x0 = i * (w2 + 5); o.boite(x0, y, x0 + w2, y + 33, 14, VERRE); v = "–" if v is None else virgule(v); lt = o.larg(t, "b", 15); lv = o.larg(v, "b", 29); g = x0 + (w2 - lt - 8 - lv) / 2; o.texte(g, y + 25, t, "b", 15, GRIS, lt + 1); o.texte(g + lt + 8, y + 27, v, "b", 29, q, lv + 1, role="chrono")
    w3 = (WG - 9) / 3.0
    for i, (mo, t) in enumerate(MOMENTS): cellule_phase(o, i * (w3 + 4.5), 156, w3, HG - 156, t, F[mo], mo in F["fautes"], mo == F["pire"], on); f_ = (a.get("arbre") or {}).get(mo) or {}; o.J["soleils"][mo] = {"note": F[mo]["note"], "branches": {k: (f_.get(k) or {}).get("note") for k in sujets(a)}}
    return (o.rendre(), o.J) if journal else o.rendre()
def dessiner_gauche_large(m, parle=False, u=2.0, journal=False):
    'Voir CLAUDE.md.'
    o = Outil(u, WL, HL); a = m.get("arbre") or {}; n = m.get("note"); dl = m.get("delta"); on = not m.get("_eteint"); F = E.phases_de(a); K = clignotent(a, dl, F); etiquette(o, WL, True, m["virage"], num_(m), parle); y = 36
    o.boite(0, y, 148, y + 86, 22, coul(n)); o.texte(74, y + 68, "–" if n is None else str(n), "n", 72, NOIR, 134, "ms", 0.5, "note"); x = 154
    if not a: o.boite(x, y, WL, y + 86, 22, VERRE); o.texte((x + WL) / 2, y + 34, "PAS NOTÉ" if n is None else "NOTE SEULE", "b", 26, GRIS, WL - x - 18, "ms"); m.get("raison") and lignes(o, m["raison"], (x + WL) / 2, y + 40, WL - x - 18, 40, 24, 14, ancre="ms"); return (o.rendre(), o.J) if journal else o.rendre()
    xe = WL - 92 if dl else WL; boite_ecart(o, x, y, xe - x - (6 if dl else 0), 49, a, on or "ecart" not in K, 42, False)
    if dl:
        c, e = (MIEUX, NOIR) if dl > 0 else (MOINS_BIEN, BLANC); vif = on or "points" not in K; o.boite(xe, y, WL, y + 86, 18, c if vif else VERRE, c, 2.0); e = e if vif else c; xm = (xe + WL) / 2
        o.poly(e, *((xm - 20, y + 34, xm + 20, y + 34, xm, y + 9) if dl > 0 else (xm - 20, y + 11, xm + 20, y + 11, xm, y + 36))); o.texte(xm, y + 64, "%d" % abs(dl), "b", 34, e, 80, "ms", role="progres"); o.texte(xm, y + 79, "point%s" % ("s" if abs(dl) > 1 else ""), "b", 13.5, e, 80, "ms")
    s, ia, _ = chrono_de(a); xf = xe - (6 if dl else 0); w2 = (xf - x - 5) / 2.0; y2 = y + 54
    for i, (t, v, q) in enumerate((("TOI", s, BLANC), ("IA", ia, BLEU))): x0 = x + i * (w2 + 5); o.boite(x0, y2, x0 + w2, y + 86, 13, VERRE); v = "–" if v is None else virgule(v); lt = o.larg(t, "b", 14); lv = o.larg(v, "b", 27); g = x0 + (w2 - lt - 7 - lv) / 2; o.texte(g, y2 + 23, t, "b", 14, GRIS, lt + 1); o.texte(g + lt + 7, y2 + 25.5, v, "b", 27, q, lv + 1, role="chrono")
    w3 = (WL - 12) / 3.0; y = 128; h = HL - y
    for i, (mo, t) in enumerate(MOMENTS):
        f = F[mo]; v = f["note"]; c = coul(v); faute = mo in F["fautes"]; pire = mo == F["pire"] or (faute and (v if v is not None else 100) < 70); vif = pire and on; x0 = i * (w3 + 6); xm = x0 + w3 / 2; pe = f.get("perdu_s") or 0
        o.boite(x0, y, x0 + w3, HL, 17, ALERTE if vif else (58, 14, 24, 246) if pire else VERRE, BLANC if vif else NOTES["rouge"] if pire else c, 2.4); o.texte(xm, y + 21, t + (" +%s s" % ("%.1f" % pe).replace(".", ",") if pe >= .05 else ""), "b", 18, BLANC if pire else GRIS, w3 - 12, "ms", .7, "phase"); o.texte(xm, y + 71, "–" if v is None else str(v), "n", 52, BLANC if vif else c, w3 - 14, "ms", .6, "note phase")
        lignes(o, (f["texte"] if faute else "Bien" if v is not None else "–") or "–", xm, y + 78, w3 - 12, h - 82, 26, 15, BLANC if faute or vif else c, ancre="ms"); f_ = (a.get("arbre") or {}).get(mo) or {}; o.J["soleils"][mo] = {"note": v, "branches": {k: (f_.get(k) or {}).get("note") for k in sujets(a)}}
    return (o.rendre(), o.J) if journal else o.rendre()
def dessiner_compacte(m, parle=False, u=2.0, journal=False):
    """La même, resserrée : nom, note, les trois couleurs."""
    o = Outil(u, WC, HC); a = m.get("arbre") or {}; o.boite(0, 0, WC, HC, 24, VERRE, JAUNE if parle else IVOIRE, 3.4 if parle else 1.6); long_ = bool(m.get("numero")) and o.larg(m["virage"].upper(), "b", 17 * .7) > WC - 18; o.texte(WC / 2, 20, ("Virage %s" % m["numero"] if long_ else m["virage"]).upper(), "b", 17, IVOIRE, WC - 18, "ms", 0.6, "nom")
    n = m.get("note"); o.boite(9, 27, 66, 57, 14, coul(n)); o.texte(37.5, 51, "–" if n is None else str(n), "n", 24, NOIR, 50, "ms", role="note"); long_ or m["virage"].startswith("Virage") or not m.get("numero") or (o.texte(72, 40, "virage", "s", 12.5, GRIS, 40, role="numero"), o.texte(72, 54, str(m["numero"]), "s", 12.5, GRIS, 40))
    for i, (mo, t) in enumerate(MOMENTS): v = E.phases_de(a)[mo]["note"] if a else None; x = 24 + i * 35; o.rond(x, 74, 13, coul(v)); o.texte(x, 79, "–" if v is None else str(v), "b", 14.5 if (v or 0) < 100 else 12, NOIR, 24, "ms")
    return (o.rendre(), o.J) if journal else o.rendre()
def etiquette_petite(o, w, gauche, nom, num, parle, c):
    f = (lambda x: x) if gauche else (lambda x: w - x); h = 24
    num = "" if num and num.lower() == nom.lower() else num
    def forme(e, c): o.boite(min(f(18), f(w - e)), e, max(f(18), f(w - e)), h - e, 12 - e, c); o.poly(c, f(1.5 * e), h / 2, f(12 + e * .4), e, f(40), e, f(40), h - e, f(12 + e * .4), h - e)
    if parle: forme(0, JAUNE)
    fleche(o, w, h, 14, gauche, JAUNE if parle else c) if ST.T.get("trait") else forme(2.2 if parle else 0, c); x0, x1 = (15, w - 10) if gauche else (10, w - 15); ln = o.larg(num, "s", 11) if num else 0; num, ln = (num, ln) if o.larg(nom.upper(), "b", 17.5 * .8) <= x1 - x0 - ln - 5 else ("", -5); l = o.texte(x0, 18, nom.upper(), "b", 17.5, NOIR, x1 - x0 - ln - 5, "ls", 0.6, "nom")
    if num: o.texte(x0 + l + 5, 17.8, num, "s", 11, NOIR, ln + 1, "ls", 1, "numero")
def dessiner_petite(m, parle=False, u=2.0, journal=False, pousse=1.0):
    """Un virage d'une suite, tout de suite en petit : nom, note, écart, les trois notes, et le reproche de la pire phase."""
    o = Outil(u, WP, HP); a = m.get("arbre") or {}; n = m.get("note"); dl = m.get("delta"); on = not m.get("_eteint"); F = E.phases_de(a); K = clignotent(a, dl, F); etiquette_petite(o, WP, True, m["virage"], num_(m), parle, IVOIRE); y = 28
    o.boite(0, y, 74, y + 46, 15, coul(n)); o.texte(37, y + 36, "–" if n is None else str(n), "n", 36, NOIR, 66, "ms", 0.5, "note")
    if not a: o.boite(77, y, WP, y + 46, 15, VERRE); o.texte(126, y + 19, "PAS NOTÉ", "b", 14, GRIS, 90, "ms"); m.get("raison") and o.texte(126, y + 37, m["raison"], "b", 14, BLANC, 90, "ms", .6); return (o.rendre(), o.J) if journal else o.rendre()
    boite_ecart(o, 77, y, (WP - 77) - (31 if dl else 0), 46, a, on or "ecart" not in K, 29, False)
    if dl: progres(o, WP - 28, y, 28, 46, 11, dl)
    w = (WP - 6) / 3.0
    for i, (mo, t) in enumerate(MOMENTS):
        v = F[mo]["note"]; x = i * (w + 3); pire = mo == F["pire"]; vif = pire and on; o.boite(x, 77, x + w, 134, 12, ALERTE if vif else (58, 14, 24, 246) if pire else VERRE, BLANC if vif else NOTES["rouge"] if pire else coul(v), 1.8); o.texte(x + w / 2, 92, t, "b", 13, BLANC if pire else GRIS, w - 4, "ms", .8, "phase"); o.texte(x + w / 2, 123, "–" if v is None else str(v), "n", 27, BLANC if vif else coul(v), w - 5, "ms", .6, "note phase")
    p = F["pire"]; o.boite(0, 138, WP, HP, 13, VERRE, NOTES["rouge"] if p else NOTES["vert"], 1.6)
    if p: o.texte(WP / 2, 154, dict(MOMENTS)[p], "b", 14, NOTES["rouge"], WP - 14, "ms", role="phase"); o.texte(WP / 2, 176, maj((F[p]["texte"] or "").lower()), "b", 21, BLANC, WP - 14, "ms", .62, "reproche")
    else: o.texte(WP / 2, 169, "Propre", "b", 22, NOTES["vert"], WP - 14, "ms", .62, "reproche")
    return (o.rendre(), o.J) if journal else o.rendre()
def dessiner_bande(m, parle=False, u=2.0, journal=False):
    """Le ou les virages de la suite passés juste avant : une bande sous le dernier."""
    o = Outil(u, WP, HB); a = m.get("arbre") or {}; o.boite(0, 0, WP, HB, 17, VERRE, JAUNE if parle else IVOIRE, 3 if parle else 1.4); n = m.get("note"); o.texte(12, 21.5, m["virage"].upper(), "b", 17, IVOIRE, 110, "ls", 0.6, "nom"); o.texte(12, 46, num_(m), "s", 11, GRIS, 46, role="numero")
    o.boite(126, 6, 170, 29, 11, coul(n)); o.texte(148, 24.5, "–" if n is None else str(n), "n", 19, NOIR, 38, "ms", role="note")
    for i, (mo, t) in enumerate(MOMENTS): v = E.phases_de(a)[mo]["note"] if a else None; x = 61 + i * 37; o.boite(x, 33, x + 34, 51, 9, coul(v)); o.texte(x + 17, 47.2, "–" if v is None else str(v), "b", 15, NOIR, 30, "ms", role="soleil")
    return (o.rendre(), o.J) if journal else o.rendre()
def style(place):
    """Dessine dans le style choisi pour cette place, puis remet celui d'avant."""
    def deco(f):
        def g(*a, **k):
            av = ST.avec(place)
            try: return f(*a, **k)
            finally: ST.avec(av)
        return g
    return deco
@style("gauche")
def dessin(fmt, m, parle, u, pousse=1.0):
    if fmt == "sujet":
        import panneaux_sujet as PS, panneaux_multi as PM; return (PM if m["arbre"]["specialite"].get("multi") else PS).gauche(m, parle, u)
    return dessiner_gauche_large(m, parle, u) if fmt == "grande" else dessiner_grande_(m, parle, u * K2, pousse) if fmt == "moyenne" else dessiner_petite(m, parle, u, pousse=pousse) if fmt == "petite" else dessiner_bande(m, parle, u) if fmt == "bande" else dessiner_compacte(m, parle, u)
def dessiner_grande_(m, parle, u, pousse): return dessiner_gauche(m, parle, u, pousse=pousse)
def dessiner_message(m, u=2.0, journal=False):
    """Un message sans virage : sa bulle de parole, sous celles de gauche."""
    o = Outil(u, WM, HM); g = m["genre"]; c = ALERTE if g == "securite" else JAUNE if g in ("bilan", "recompense") else IVOIRE; ce = BLANC if g == "securite" else NOIR; o.boite(0, 12, WM, HM, 26, (ALERTE if g == "securite" else FOND) + (240,), c, 2.4); t = ETIQ.get(g, "MARCO"); l = o.larg(t, "b", 15)
    o.boite(18, 0, 38 + l, 23, 11.5, BLANC if g == "securite" else c); o.texte(28, 17, t, "b", 15, ALERTE if g == "securite" else NOIR, l + 2); x = 16
    if g == "bilan" and m.get("note") is not None: o.boite(12, 34, 84, 80, 20, coul(m["note"])); o.texte(48, 70, str(m["note"]), "n", 32, NOIR, 62, "ms"); x = 94
    lignes(o, m.get("texte") or "", x, 26, WM - x - 14, 68, 26, 13); return (o.rendre(), o.J) if journal else o.rendre()

def garde_rond(p): sp = (p or {}).get("specialite") or {}; return bool(R["rond"] or sp.get("multi") or sp.get("enchainement"))
def donnees_large(p):
    """Ce qu'il faut au grand panneau de droite : le sujet travaillé, sinon les vitesses ; None si le circuit n'a pas ces mesures."""
    sp = p.get("specialite")
    if sp: return sp if (sp.get("ia") or sp.get("plan")) and sp.get("cibles") else None
    v = p.get("vitesses")
    if not v or not v.get("ia") or not v.get("cibles"): return None
    d = p.get("derniere"); q = (d or {}).get("defaut"); fa = None
    if q and q.get("moment"):
        try: sys.path.insert(0, os.path.join(RAC, "coach")) if os.path.join(RAC, "coach") not in sys.path else None; import parlotte; t = parlotte.RAFALE.get(q["code"])
        except Exception: t = None
        fa = {"moment": q["moment"], "gros": t or "à revoir", "petit": ""}
    return {"sujet": "vitesse", "cibles": v["cibles"], "ia": v["ia"], "marques": v.get("marques"), "toi": None, "plan": None, "note": (d or {}).get("note"), "faute": fa, "consigne": None}
def dessiner_large(p, S, consigne=None, parle=False, u=2.0, journal=False):
    """Le virage qui arrive, en large : les trois vitesses (ou les trois repères du sujet), la courbe, le reproche. Le morceau raté la dernière fois clignote."""
    import panneaux_sujet as PS; B = sys.modules[__name__]; o = Outil(u, WL, HL); etiquette(o, WL, False, p["virage"] or "", num_(p), parle); fa = (S.get("faute") or {}).get("moment"); al = not p.get("_eteint"); grand = bool(S.get("plan") and S.get("marques")); w = (WL - 12) / 3.0
    if grand: PS.croquis_virage(o, 0, 36, WL, 165, S["plan"], S["marques"], S.get("ecarts"), B, fa, al, probleme=(S["faute"]["gros"], S["faute"]["petit"]) if fa else None, reperes=("Tourne ici, %d m avant" % S["tourne_m"],) if not fa else None)
    else:
        for i, (g, t) in enumerate(S["cibles"]): x0 = i * (w + 6); o.boite(x0, 36, x0 + w, 83, 16, VERRE); o.texte(x0 + w / 2, 62, g, "n", 27, BLANC, w - 16, "ms", .55, "cible"); o.texte(x0 + w / 2, 77, t, "s", 13.5, GRIS, w - 10, "ms", .7)
        PS.courbe(o, 0, 88, WL, 113, S["sujet"], S["ia"], S.get("toi"), S.get("marques"), None, B, faute=fa, allume=al, avant=True)
    q = S.get("faute"); n = S.get("note"); y = 206; o.boite(0, y, WL, HL, 18, VERRE, JAUNE, 2.2); PS.icone(o, S["sujet"], 28, y + 30, 13, JAUNE, B); xt = 52; pl = WL - xt - 14
    if n is not None: pl -= 90; o.boite(WL - 94, y + 6, WL - 7, HL - 6, 13, coul(n)); o.texte(WL - 50.5, y + 32, str(n), "n", 24, NOIR, 70, "ms", .6, "note"); o.texte(WL - 50.5, y + 46.5, "dernière fois", "b", 11.5, NOIR, 74, "ms", .9)
    t = S.get("consigne") or consigne_courte(o, p, consigne, "b", 22, pl)[0]
    if q and not grand: o.texte(xt, y + 18, ("%s : %s %s" % (dict(MOMENTS)[q["moment"]], q["gros"], q["petit"])).strip(), "b", 14, NOTES["rouge"], pl, role="phase"); lignes(o, t, xt, y + 20, pl, 37, 23, 13)
    else: lignes(o, t, xt, y + 4, pl, 52, 23, 13)
    return (o.rendre(), o.J) if journal else o.rendre()
def pastille_corde(z, u, r):
    """À la place du rond, sur les vignettes d'une suite : le rapport à la corde, en gros."""
    k = r / 61.0; d = r * 2 + 2; o = Outil(u, d, d); c = d / 2; g = z.get("rapport"); o.rond(c, c, r, VERRE, BLEU, 4 * k); o.texte(c, c - 24 * k, "À LA CORDE" if k > .8 else "CORDE", "b", 13 * k if k > .8 else 11, GRIS, 92 * k, "ms")
    if g: l = o.larg(str(g), "n", 56 * k); x = c - l / 2 - 7 * k; o.texte(x, c + 28 * k, str(g), "n", 56 * k, BLANC, 70 * k, role="gros"); o.texte(x + l + 1, c + 2 * k, "re" if g == 1 else "e", "b", 24 * k, BLANC, 34 * k)
    else: o.texte(c, c + 20 * k, "–", "n", 40 * k, GRIS, 60 * k, "ms")
    return o.rendre()
CX, CY, CR = 62, 97, 61
def distance(p, t):
    """Mètres avant le repère MAINTENANT : la valeur écrite moins le chemin fait depuis (le retard de lecture ne se voit pas)."""
    return None if p.get("frein_m") is None else p["frein_m"] - (p.get("vitesse_kmh") or 0) / 3.6 * max(0.0, min(0.6, t - p["t"]))
def pedale_frein():
    """La pédale de frein maintenant (0 à 1), lue dans la mémoire du jeu ; 0 si illisible."""
    try:
        import sys as _s; _s.path.insert(0, os.path.join(RAC, "coach")) if os.path.join(RAC, "coach") not in _s.path else None
        from lecteur_telemetrie import lire_bloc; from structures_acevo import Physique; p = lire_bloc("Local\\acevo_pmf_physics", Physique); return float(p.brake) if p else 0.0
    except Exception: return 0.0
class Bip:
    "Le point de freinage à l'oreille :"
    def __init__(s, jouer=None, frein=None): s.cle = None; s.m = 0; s.der = None; s.etat = "attente"; s.jouer = jouer or s._jouer; s.frein = frein or pedale_frein
    def _jouer(s, quoi):
        import winsound as w
        try: w.PlaySound(None, 0) if quoi == "stop" else w.PlaySound(os.path.join(ICI, "sons", "radar_%s.wav" % quoi), w.SND_FILENAME | w.SND_ASYNC | w.SND_NODEFAULT)
        except Exception: pass
    def suivre(s, p, m, t):
        v = (p.get("vitesse_kmh") or 0) / 3.6
        if m is None or not p.get("gros") or v < 17:
            if s.etat == "continu": s.jouer("stop"); s.etat = "fini"
            return
        if s.cle != p["virage"] or m > s.m + 50: s.cle = p["virage"]; s.etat = "attente"; s.der = None
        s.m = m; x = m / v
        if s.etat == "fini" or m > R["radar_m"]: return
        if s.frein() > 0.12:
            if s.etat == "continu": s.jouer("stop")
            s.etat = "fini"; return
        if s.etat == "continu":
            if t - s.der > 0.75: s.etat = "fini"
        elif x <= 0.12:
            if x < -0.3: s.etat = "fini"; return
            s.jouer("continu"); s.etat = "continu"; s.der = t
        elif s.der is None or t - s.der >= max(0.085, 0.5 * m / R["radar_m"]): s.jouer("bip"); s.der = t
def arrondi(m): return int(round(m / 10.0) * 10) if m >= 200 else int(round(m))
def etat_distance(m): return "" if m is None else "dedans" if m < -35 else "ici" if m < 20 else arrondi(m)
def consigne_de(p):
    q = (p.get("derniere") or {}).get("defaut")
    if not p.get("derniere"): return "Découvre-le proprement"
    if not q: return "Refais pareil"
    a = consignes().get(q["code"]); return maj(a.replace("{rang}", {1: "première", 2: "deuxième", 3: "troisième", 4: "quatrième", 5: "cinquième", 6: "sixième", 7: "septième", 8: "huitième"}.get(q.get("valeur"), "bon rapport"))) if a else ""
def ordinal(o, x, y, r, px, c=BLANC):
    """« 1re », « 2e » : le chiffre en gros, la terminaison en petit, en haut."""
    l = o.texte(x, y, str(r), "n", px, c, 60); return l + 1 + o.texte(x + l + 1, y - px * .38, "re" if r == 1 else "e", "b", px * .58, c, 30)
def consigne_courte(o, p, consigne, f, px, place, mini=0.73):
    """La consigne si elle tient sur la ligne, sinon l'action en deux mots. Rend (texte, défaut ou None)."""
    q = (p.get("derniere") or {}).get("defaut"); t = consigne or consigne_de(p); t = maj((t.split(" : ", 1)[1] if " : " in t else t).strip().rstrip("."))
    if q and q["code"] in croquis.C and o.larg(t, f, px * mini) > place: t = maj(croquis.C[q["code"]][2].lower())
    return t, (q if q and q["code"] in croquis.C else None)
def dessiner_droite(p, consigne=None, parle=False, u=2.0, journal=False):
    """Le virage qui ARRIVE, seul, sans le cadran (posé à part, il est vivant). En gros : le compte à rebours et la vitesse à la corde ; puis les trois rapports."""
    S = donnees_large(p) if p.get("large") and not garde_rond(p) else None
    if S: return dessiner_large(p, S, consigne, parle, u, journal)
    if p.get("specialite"):
        import panneaux_sujet as PS, panneaux_multi as PM; return (PM if p["specialite"].get("multi") else PS).droite(p, consigne, parle, u, journal)
    if p.get("en_suite"): return dessiner_suite(p, consigne, parle, u, journal)
    o = Outil(u, WD, HD); der = p.get("derniere"); etiquette(o, WD, False, p["virage"] or "", num_(p), parle); x = 130; xm = (x + WD) / 2
    if p.get("corde_kmh"): o.boite(x, 36, WD, 80, 18, VERRE); o.texte(xm, 61, str(int(round(p["corde_kmh"]))), "n", 27, BLANC, 90, "ms"); o.texte(xm, 74.5, "km/h à la corde", "s", 12, GRIS, 92, "ms")
    if p.get("frein_corde_m"): o.boite(x, 84, WD, 119, 17, VERRE); soleil.icone(o, "freinage", x + 16, 101.5, 8, NOTES["rouge"]); l = o.texte(x + 29, 100, "%d m" % p["frein_corde_m"], "b", 18, BLANC, 66); o.texte(x + 29, 113, "avant la corde", "s", 11, GRIS, 70)
    if der and der.get("note") is not None: o.boite(x, 123, WD, 156, 16, coul(der["note"])); o.texte(x + 25, 148.5, str(der["note"]), "b", 25, NOIR, 36, "ms"); o.texte(x + 46, 137.5, "dernière", "b", 11.5, NOIR, 52); o.texte(x + 46, 149.5, "fois", "b", 11.5, NOIR, 40)
    elif (p.get("vitesses") or {}).get("cibles"): o.boite(x, 123, WD, 156, 16, VERRE); o.texte(x + 24, 145.5, p["vitesses"]["cibles"][2][0], "b", 20, BLANC, 40, "ms"); o.texte(x + 45, 137.5, "km/h", "b", 11.5, GRIS, 52); o.texte(x + 45, 149.5, "en sortie", "b", 11.5, GRIS, 54)
    y = 160; rg = [(t, p.get(k)) for t, k in (("ENTRÉE", "rapport_entree"), ("CORDE", "rapport"), ("SORTIE", "rapport_sortie"))]
    if any(r for _, r in rg):
        o.boite(0, y, WD, y + 27, 13.5, FOND2 + (240,)); w = (WD - 8) / 3.0
        for i, (t, r) in enumerate(rg):
            if (p.get("rapport_ou") or "") == ("entree", "corde", "sortie")[i]: o.boite(3 + i * w, y + 2, 1 + (i + 1) * w, y + 25, 11.5, (90, 78, 0, 255), JAUNE, 1.6)
            xs = 10 + i * w; l = o.texte(xs, y + 18, t, "b", 10.5, GRIS, 36); ordinal(o, xs + l + 4, y + 21, r, 18) if r else o.texte(xs + l + 6, y + 20, "–", "b", 18, GRIS, 14)
    y = 191; o.boite(0, y, WD, HD, 15.5, VERRE); t, q = consigne_courte(o, p, consigne, "b", 16.5, WD - 62)
    if q: croquis.pictogramme(Sous(o, 10, y + 3, .34), q["code"], NOTES["rouge"], 0, 0, q["valeur"] if q.get("unite") == "rapport" else None); o.texte(50, y + 12, dict(MOMENTS).get(q["moment"], ""), "b", 12, NOTES["rouge"], 90, role="phase"); o.texte(50, y + 26.5, t, "b", 16.5, BLANC, WD - 62, mini=0.73)
    else: lignes(o, t, 16, y + 2, WD - 30, HD - y - 4, 18, 11)
    return (o.rendre(), o.J) if journal else o.rendre()
def dessiner_suite(p, consigne=None, parle=False, u=2.0, journal=False):
    """Des virages qui s'enchaînent : le prochain en petit, en bleu vif, et dessous, dans l'ordre, ceux qui suivent."""
    S = p.get("suite") or []; o = Outil(u, WP, HPD + len(S) * (HB + ECART)); der = p.get("derniere"); etiquette_petite(o, WP, False, p["virage"] or "", num_(p), parle, BLEU); x = 91; xm = (x + WP) / 2
    if p.get("corde_kmh"): o.boite(x, 28, WP, 57, 14, VERRE); l = o.texte(x + 9, 48.5, str(int(round(p["corde_kmh"]))), "n", 17.5, BLANC, 48); o.texte(x + 12 + l, 41, "km/h", "b", 10.5, BLANC, 28); o.texte(x + 12 + l, 51, "corde", "s", 10.5, GRIS, 28)
    if p.get("frein_corde_m"): o.boite(x, 60, WP, 87, 13.5, VERRE); soleil.icone(o, "freinage", x + 13, 73.5, 6.5, NOTES["rouge"]); o.texte(x + 24, 73, "%d m" % p["frein_corde_m"], "b", 14, BLANC, 55); o.texte(x + 24, 83, "avant corde", "s", 10.5, GRIS, 56)
    r3 = [p.get(k) for k in ("rapport_entree", "rapport", "rapport_sortie")]; o.boite(x, 90, WP, 114, 12, FOND2 + (240,))
    for i, r in enumerate(r3): xs = x + 8 + i * 26; ordinal(o, xs, 107, r, 14) if r else o.texte(xs, 107, "–", "b", 14, GRIS, 14)
    y = 118; o.boite(0, y, WP, HPD, 14, VERRE); xt = 12; h = HPD - y
    if der and der.get("note") is not None: o.boite(0, y, 50, HPD, 14, coul(der["note"])); o.texte(25, y + h / 2 + 9, str(der["note"]), "n", 25, NOIR, 44, "ms"); xt = 58
    q = (der or {}).get("defaut"); q = q if q and q["code"] in croquis.C else None
    if q: o.texte(xt, y + 21, dict(MOMENTS).get(q["moment"], ""), "b", 14, NOTES["rouge"], 90, role="phase"); lignes(o, maj(croquis.C[q["code"]][2].lower()), xt, y + 23, WP - xt - 8, h - 27, 21, 12, milieu=.3)
    else: lignes(o, "Refais pareil" if der else "Découvre-le", xt, y + 6, WP - xt - 8, h - 12, 21, 13)
    for i, z in enumerate(S):
        y = HPD + ECART + i * (HB + ECART); o.boite(0, y, WP, y + HB, 17, VERRE, BLEU, 1.4); nn = num_(z); ln = o.larg(nn, "s", 11); l = o.texte(12, y + 21, z["virage"].upper(), "b", 16, BLEU, 130 - ln, "ls", 0.55); o.texte(12 + l + 5, y + 20.8, nn, "s", 11, GRIS, ln + 1)
        soleil.icone(o, "freinage", 17, y + 40.5, 5.5, NOTES["rouge"]); o.texte(25, y + 45.7, "%d m" % z["frein_corde_m"] if z.get("frein_corde_m") else "–", "b", 14, BLANC, 42)
        if z.get("rapport"): ordinal(o, 70, y + 46, z["rapport"], 15)
        if z.get("corde_kmh"): l = o.texte(97, y + 46, str(int(round(z["corde_kmh"]))), "n", 15, BLANC, 42); o.texte(97 + l + 3, y + 45.7, "km/h", "s", 10.5, GRIS, 26)
    return (o.rendre(), o.J) if journal else o.rendre()
def cadran_de(p): return (43, 71, 41) if p.get("en_suite") else (CX, CY, CR)
def dessiner_cadran(m, gros=True, u=2.0, corde=None, journal=False, r=None):
    """Le compte à rebours : un anneau qui se vide sur les 300 derniers mètres, et les mètres au milieu. Dans le virage : la vitesse à tenir à la corde."""
    r = r or CR; z = r / 61.0; d = r * 2 + 2; o = Outil(u, d, d); c0 = d / 2; e = etat_distance(m); mot = "FREINE" if gros else "LÈVE"; pt = 13 * z if z > .8 else 11
    if e == "ici": o.rond(c0, c0, r, ALERTE, BLANC, 4 * z); o.texte(c0, c0 + 10 * z, mot + " !", "n", 28 * z, BLANC, 104 * z, "ms")
    else:
        o.rond(c0, c0, r, VERRE); o.arc(c0, c0, r - 5 * z, 0, 360, RAIL, 8 * z)
        if e not in ("", "dedans"):
            c = NOTES["orange"] if m < 100 else BLEU; o.arc(c0, c0, r - 5 * z, -90 - 360 * min(1.0, m / 300.0), -90, c, 8 * z); o.texte(c0, c0 - 20 * z, mot + (" DANS" if z > .8 else ""), "b", pt, GRIS, 92 * z, "ms"); o.texte(c0, c0 + 17 * z, str(e), "n", 38 * z, NOTES["orange"] if m < 100 else BLANC, 98 * z, "ms", 0.6); o.texte(c0, c0 + 35 * z, "mètres", "s", pt, GRIS, 74 * z, "ms")
        elif corde: o.texte(c0, c0 - 20 * z, "À LA CORDE" if z > .8 else "CORDE", "b", pt, GRIS, 92 * z, "ms"); o.texte(c0, c0 + 17 * z, str(int(round(corde))), "n", 38 * z, BLANC, 98 * z, "ms", 0.6); o.texte(c0, c0 + 35 * z, "km/h", "s", pt, GRIS, 74 * z, "ms")
    return (o.rendre(), o.J) if journal else o.rendre()
def poser_cadran(base, cadran, u, p=None): cx, cy, r = cadran_de(p or {}); im = base.copy(); im.alpha_composite(cadran, (int((cx - r - 1) * u), int((cy - r - 1) * u))); return im
def droite_complete(p, m, consigne=None, parle=False, u=2.0): b, X = droite_base(p, consigne, parle, u); return droite_cadrans(b, X, m, u)

def _doux(k): k = max(0.0, min(1.0, k)); return 1 - (1 - k) ** 3
def duree_glisse(proche_s):
    """Plus le freinage suivant est proche, plus ça va vite."""
    a, b = R["glisse_mini_s"], R["glisse_maxi_s"]; return b if proche_s is None else max(a, min(b, a + (b - a) * (proche_s - 1.0) / 3.0))
def traces_la():
    """Le volet des tracés est-il montré à gauche ? (traces_reglages.json, relu toutes les 2 s)"""
    t = time.time()
    if t - _TR["t"] > 2:
        _TR["t"] = t
        try: j = json.load(open(os.path.join(ICI, "traces_reglages.json"), encoding="utf-8"))
        except (OSError, ValueError): j = {}
        _TR["la"] = bool(j.get("actif", True) and j.get("gauche", True))
    return _TR["la"]
_TR = {"t": 0.0, "la": True}
BAS_TRACE = 567.0; U_SUITE = PLACE_G / (3.0 * WP + 2 * ECART)
def taille_trace(t):
    """L'échelle des tracés pour la taille t des panneaux : quand le panneau du haut grandit, le tracé garde juste la place qui reste au-dessus de la carte et du chrono du jeu."""
    return min(t, max(.6, (BAS_TRACE - 1080 * R["haut"] - HL * t - 6) / 284.0))
def place_message(x0, y0, largeur, bas, u, u0, haut=0):
    """Le message (fin de tour, réponse…) : sous les bulles ; avec les tracés, à droite de la ligne droite, sous le tracé."""
    tt = taille_trace(u / u0); tab = min(.668 * 1080, 1080 - 328 * ST.taille("centre")) * u0 - haut - 4 * u0
    return (int((20 + 384 * tt) * u0), int(min(y0 + HL * u + (6 + 284 * tt + 14) * u0, tab))) if traces_la() else (x0 - largeur, y0 + int((bas + 8) * u))
def placer(L):
    """La place de chaque bulle, de la plus récente à la plus ancienne : [(format, bord droit, haut)] en unités depuis le rétroviseur.
    Un virage seul : en grand, les anciens resserrés vers la gauche. Une suite : les vignettes de la suite côte à côte, toutes de la même taille, le reste vers la gauche."""
    if not L: return []
    s = L[0]["m"].get("suite"); f0 = "sujet" if special(L[0]["m"]) else format_suite(len(s) if s else 1); s = None if f0 == "sujet" else s; out = [(f0, 0.0, 0.0)]; x = FORMATS[f0][0] + ECART; suite = bool(s)
    for b in L[1:]:
        suite = suite and b["m"].get("suite") == s and b["m"]["virage"] in s; f = f0 if suite else "compacte"
        if f0 == "grande" and traces_la() and len(out) > 1: out.append(None); continue
        if f0 == "grande": out.append((f, (len(out) - 1) * (WC + ECART), HL + 6.0)); continue
        if x + FORMATS[f][0] > PLACE_G: out.append(None); continue
        out.append((f, x, 0.0)); x += FORMATS[f][0] + ECART
    return out
class Gauche:
    """Les bulles de gauche. vue(t) -> [{m, droite, haut, w, h, de -> fmt (formats, k : avancement), alpha, parle}], du plus récent au plus ancien ; plus le message."""
    def __init__(s): s.L = []; s.F = []; s.msg = None; s.vu = 0; s.parle = (None, 0.0); s.passes = []
    def recevoir(s, m, t, proche_s=None):
        if m["id"] <= s.vu: return
        s.vu = m["id"]
        if m["duree_s"] > 0 and m["genre"] != "avant": s.parle = (m["virage"], t + m["duree_s"])
        if m["genre"] == "avant": return
        if m["genre"] != "apres" or not m["virage"]: s.msg = (m, t, t + max(1.5, m["duree_s"] + R["reste_s"])); return
        for b in s.L + s.F:
            if b["m"]["virage"] == m["virage"] and t - b["ne"] < 25:
                for k in ("arbre", "note", "delta", "couleur"): b["m"][k] = m[k] if m[k] is not None else b["m"][k]
                if b["m"].get("arbre"): b["m"]["raison"] = None
                return
        s.F.append({"m": dict(m), "ne": t, "proche": proche_s}); s._entrer(t)
    def _entrer(s, t):
        """Fait entrer les bulles en attente. À trois, la plus vieille ne part que si elle a eu son temps garanti ; sinon la nouvelle patiente."""
        while s.F:
            L = [b for b in s.L if b["mort"] is None]
            if len(L) >= 3:
                if t < L[-1]["vis"] + R["mini_s"]: return
                L[-1]["mort"] = t; L = L[:-1]
            n = s.F.pop(0); d = duree_glisse(n["proche"]); g = n["m"].get("suite"); reste = bool(g) and g.index(n["m"]["virage"]) < len(g) - 1
            for b in s.L: b["de"], b["depuis"], b["dur"] = s._etat(b, t)[:4] + (b["fmt"],), t, d
            neuf = {"m": n["m"], "ne": n["ne"], "vis": t, "depuis": t, "de": None, "dur": d, "fin": t + (R["suite_s"] if reste else R["seule_s"]), "mort": None}; L = [neuf] + L
            for b, pl in zip(L, placer(L)):
                if pl is None: b["mort"] = t; continue
                f, x, y = pl; b["fmt"], b["x"], b["y"] = f, x, y
                if b is neuf: continue
                b["fin"] = t + (R["suite_s"] if reste else R["decalee_s"] + 1.0) if f in ("moyenne", "petite") else max(t + R["decalee_s"], b["vis"] + R["mini_s"]) if b["fin"] > t + R["decalee_s"] or b is L[1] else b["fin"]
            s.L.insert(0, neuf)
    def _etat(s, b, t):
        """(bord droit, haut, largeur, hauteur, format d'avant, avancement) en ce moment."""
        but = (b["x"], b["y"]) + FORMATS[b["fmt"]]
        if b["de"] is None: return but + (b["fmt"], 1.0)
        k = _doux((t - b["depuis"]) / b["dur"]); return tuple(x + (y - x) * k for x, y in zip(b["de"], but)) + (b["de"][4], k)
    def vue(s, t, arret=False):
        """arret : la voiture ne roule pas ; les bulles restent, le temps de les lire, et repartent avec elle."""
        if s.msg and t >= s.msg[2] + R["fondu_s"]: s.msg = None
        parle = s.parle[0] if t < s.parle[1] else None; s._entrer(t)
        for b in s.L:
            if arret and b["mort"] is None: b["fin"] = max(b["fin"], t + 3.0)
            if b["mort"] is None and t >= b["fin"] and parle != b["m"]["virage"]: b["mort"] = t
        for b in [b for b in s.L if b["mort"] is not None and t >= b["mort"] + R["fondu_s"]]: s.L.remove(b); s.passes.append((b["m"], b["vis"], b["mort"]))
        out = []
        for b in s.L:
            x, y, w, h, f0, k = s._etat(b, t); a = 1.0 if b["mort"] is None else 1.0 - (t - b["mort"]) / R["fondu_s"]
            if b["de"] is None: a *= max(0.0, min(1.0, ((t - b["vis"]) / b["dur"] - 0.45) / 0.55)) if b["dur"] else 1.0
            out.append({"b": b, "m": b["m"], "droite": x, "haut": y, "w": w, "h": h, "de": f0, "fmt": b["fmt"], "k": k, "alpha": max(0.0, a), "pousse": _doux((t - b["vis"] - 0.45 * b["dur"]) / max(0.01, R["pousse_s"])) if b["de"] is None else 1.0, "parle": parle == b["m"]["virage"]})
        return out
    def message(s, t):
        """(message, transparence) ou None."""
        if not s.msg or t >= s.msg[2] + R["fondu_s"]: return None
        m, a, z = s.msg; return m, min(1.0, (t - a) / 0.15 + 0.1) if t < z else max(0.0, 1 - (t - z) / R["fondu_s"])
    def bouge(s, t): return any(t < b["depuis"] + b["dur"] + (R["pousse_s"] if b["de"] is None else 0) + 0.02 or b["mort"] is not None for b in s.L) or bool(s.msg and (t < s.msg[1] + 0.2 or t > s.msg[2]))
class Droite:
    """Quoi montrer à droite. vue(t) -> (virage qui arrive, consigne dite, Marco en parle ?) ou None."""
    def __init__(s): s.p = None; s.c = {}; s.vu = 0; s.seul = None
    def recevoir(s, m, t):
        if m["id"] <= s.vu: return
        s.vu = m["id"]
        if m["genre"] == "avant" and m["virage"]:
            s.c[m["virage"]] = (m["texte"], t, t + m["duree_s"]); a = m["arbre"] or {}
            s.seul = ({"t": t, "numero": m["numero"], "virage": m["virage"], "frein_m": None, "derniere": {"note": m["note"], "defaut": (a.get("defauts") or [None])[0]} if a else None}, t + m["duree_s"] + R["reste_s"])
    def vue(s, t):
        p = s.p if s.p and t - s.p["t"] < 3.0 else s.seul[0] if s.seul and t < s.seul[1] else None
        if not p: return None
        c = s.c.get(p["virage"]); c = c if c and t - c[1] < 20 else None
        return p, c and c[0], bool(c and t < c[2])
    def proche(s, t):
        """Secondes avant le prochain freinage, ou None."""
        if not s.p or t - s.p["t"] > 1.0: return None
        d = distance(s.p, t); return None if d is None else max(0.0, d) / max(15.0, (s.p.get("vitesse_kmh") or 0) / 3.6)
def rangee(p):
    """À droite : le virage qui arrive et ceux de sa suite, l'un à côté de l'autre, tous de la même taille. Rend [(message, échelle, petite ?)]."""
    if p.get("specialite"): return [(dict(p, suite=[], en_suite=False, large=True), 1.0)]
    n = p.get("n_suite") or (1 + len(p.get("suite") or []) if p.get("en_suite") else 1); f = format_suite(n)
    return [(dict(z, suite=[], en_suite=f == "petite", large=f == "grande"), 1.0) for z in [p] + (p.get("suite") or [])[:2]]
@style("droite")
def droite_base(p, consigne=None, parle=False, u=2.0):
    """La rangée de droite sans les cadrans. Rend (image, [(x en points, message, échelle)])."""
    ims = []; X = []; x = 0
    for i, (z, k) in enumerate(rangee(p)): im = dessiner_droite(z, consigne if i == 0 else None, parle and i == 0, u * k); X.append((x, z, k)); ims.append(im); x += im.width + int(ECART * u)
    out = Image.new("RGBA", (x - int(ECART * u), max(i.height for i in ims)), (0, 0, 0, 0)); [out.paste(im, (a[0], 0)) for a, im in zip(X, ims)]; return out, X
@style("droite")
def droite_cadrans(base, X, m, u):
    """Pose les comptes à rebours : chaque vignette a le sien (la distance jusqu'à SON freinage)."""
    im = base.copy(); f0 = X[0][1].get("frein_m")
    for x, z, k in X:
        if not garde_rond(z):
            if not (z.get("large") and donnees_large(z)): cx, cy, r = cadran_de(z); im.alpha_composite(pastille_corde(z, u * k, r), (x + int((cx - r - 1) * u * k), int((cy - r - 1) * u * k)))
            continue
        d = m if z is X[0][1] else None if m is None or z.get("frein_m") is None or f0 is None else m + z["frein_m"] - f0; cx, cy, r = cadran_de(z); im.alpha_composite(dessiner_cadran(d, z.get("gros", True), u * k, z.get("corde_kmh"), r=r), (x + int((cx - r - 1) * u * k), int((cy - r - 1) * u * k)))
    return im
def bas_gauche(vue): return max([HL] + [v["haut"] + v["h"] for v in vue if v["droite"] < WG])
def melange(grande, petite, k, w, h):
    """L'image d'une bulle en train de se resserrer (images déjà prémultipliées)."""
    f = lambda im: im if im.size == (w, h) else im.resize((w, h), Image.BILINEAR)
    b = (k - 0.42) / 0.16
    return f(grande) if b <= 0 else f(petite) if b >= 1 else Image.blend(f(grande), f(petite), b)
def main(essai=False):
    global FICHIER, PROCHAIN
    import ctypes as C, subprocess
    from ctypes import wintypes as WT
    U, K, G = C.WinDLL("user32", use_last_error=True), C.WinDLL("kernel32", use_last_error=True), C.WinDLL("gdi32"); P = C.c_void_p; LR = C.c_ssize_t
    PROC = C.WINFUNCTYPE(LR, P, C.c_uint, C.c_size_t, LR)
    class WC_(C.Structure): _fields_ = [("cb", C.c_uint), ("style", C.c_uint), ("proc", PROC), ("a", C.c_int), ("b", C.c_int), ("inst", P), ("ico", P), ("cur", P), ("br", P), ("menu", WT.LPCWSTR), ("nom", WT.LPCWSTR), ("ico2", P)]
    class BH(C.Structure): _fields_ = [("sz", WT.DWORD), ("w", C.c_long), ("h", C.c_long), ("pl", WT.WORD), ("bits", WT.WORD), ("comp", WT.DWORD), ("si", WT.DWORD), ("x", C.c_long), ("y", C.c_long), ("u", WT.DWORD), ("i", WT.DWORD)]
    class BF(C.Structure): _fields_ = [("op", C.c_ubyte), ("fl", C.c_ubyte), ("a", C.c_ubyte), ("af", C.c_ubyte)]
    for f, r, a in ((K.CreateMutexW, P, [P, WT.BOOL, WT.LPCWSTR]), (K.GetModuleHandleW, P, [WT.LPCWSTR]), (U.RegisterClassExW, WT.ATOM, [P]), (U.CreateWindowExW, P, [WT.DWORD, WT.LPCWSTR, WT.LPCWSTR, WT.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, P, P, P, P]), (U.DefWindowProcW, LR, [P, C.c_uint, C.c_size_t, LR]),
                    (U.GetDC, P, [P]), (G.CreateCompatibleDC, P, [P]), (G.CreateDIBSection, P, [P, P, C.c_uint, P, P, WT.DWORD]), (G.SelectObject, P, [P, P]), (G.DeleteObject, WT.BOOL, [P]), (U.UpdateLayeredWindow, WT.BOOL, [P, P, P, P, P, P, WT.DWORD, P, WT.DWORD]), (U.ShowWindow, WT.BOOL, [P, C.c_int]),
                    (U.SetWindowPos, WT.BOOL, [P, P, C.c_int, C.c_int, C.c_int, C.c_int, C.c_uint]), (U.PeekMessageW, WT.BOOL, [P, P, C.c_uint, C.c_uint, C.c_uint]), (U.DispatchMessageW, LR, [P]), (U.IsWindowVisible, WT.BOOL, [P]), (U.GetWindowRect, WT.BOOL, [P, P]), (U.GetWindowLongPtrW, LR, [P, C.c_int]), (U.GetActiveWindow, P, []), (U.GetForegroundWindow, P, []),
                    (U.CreateDesktopW, P, [WT.LPCWSTR, P, P, WT.DWORD, WT.DWORD, P]), (U.SetThreadDesktop, WT.BOOL, [P])): f.restype, f.argtypes = r, a
    if essai:
        h = U.CreateDesktopW("ACE_bulle_%d" % os.getpid(), None, None, 0, 0x10000000, None)
        if not h or not U.SetThreadDesktop(h): raise SystemExit("bureau invisible impossible : essai abandonné, rien affiché")
    else:
        verrou = K.CreateMutexW(None, False, "Atelier_ACE_bulle_virage" + os.environ.get("ACE_BULLE_AU_STAND", ""))
        if not verrou or C.get_last_error() == 183: return
    try: C.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    regler(); etat = {"vu_jeu": time.time(), "fin": False}
    def jeu():
        while True:
            try:
                COACH_ = os.path.join(RAC, "coach"); COACH_ in sys.path or sys.path.insert(0, COACH_)
                if __import__("jeu_vivant").ouvert(): etat["vu_jeu"] = time.time()
            except Exception: pass
            if time.time() - etat["vu_jeu"] > 180: etat["fin"] = True; return
            time.sleep(10)
    if not essai: threading.Thread(target=jeu, daemon=True).start()
    sw, sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); inst = K.GetModuleHandleW(None); proc = PROC(lambda h, m, w, l: 3 if m == 0x21 else U.DefWindowProcW(h, m, w, l)); cl = WC_(C.sizeof(WC_), 0, proc, 0, 0, inst, None, None, None, None, "ACE_bulle", None); U.RegisterClassExW(C.byref(cl)); ecran = U.GetDC(None); mem = G.CreateCompatibleDC(ecran)
    class Fen:
        """Une fenêtre à transparence par pixel. LAYERED, TRANSPARENT (clics), NOACTIVATE, TOOLWINDOW, TOPMOST ; montrée sans être activée."""
        def __init__(s): s.h = U.CreateWindowExW(0x80000 | 0x20 | 0x08000000 | 0x80 | 0x8, "ACE_bulle", "", 0x80000000, 0, 0, 1, 1, None, None, inst, None); s.vis = False; s.der = None
        def poser(s, im, x, y, alpha):
            """im : image prémultipliée (RGBa)."""
            cle = (id(im), x, y, int(alpha * 255))
            if cle == s.der: return
            w, h = im.size; bh = BH(C.sizeof(BH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); bits = P(); bmp = G.CreateDIBSection(mem, C.byref(bh), 0, C.byref(bits), None, 0); d = im.tobytes("raw", "BGRa"); C.memmove(bits, d, len(d)); old = G.SelectObject(mem, bmp)
            U.UpdateLayeredWindow(s.h, ecran, C.byref(WT.POINT(x, y)), C.byref(WT.SIZE(w, h)), mem, C.byref(WT.POINT(0, 0)), 0, C.byref(BF(0, 0, int(alpha * R["opacite"] * 255), 1)), 2); G.SelectObject(mem, old); G.DeleteObject(bmp); s.der = cle; s.im = im
            if not s.vis: ST.dessus(U, s.h, True); s.vis = True
        def cacher(s):
            if s.vis: U.ShowWindow(s.h, 0); s.vis = False; s.der = None
        def dessus(s): s.vis and ST.dessus(U, s.h)
    pre = lambda im: im.convert("RGBa"); ue = echelle(sh); A0 = {"id": 0, "genre": "apres", "note": 88, "numero": 1, "virage": "A", "texte": "", "delta": 1, "duree_s": 0, "arbre": None}
    dessiner_gauche(A0, True, ue); dessiner_compacte(A0, False, ue); dessiner_message(dict(A0, genre="bilan", texte="1:35"), ue); [dessiner_droite({"virage": "A", "numero": 1, "rapport": 3, "rapport_entree": 1, "rapport_sortie": 4, "frein_corde_m": 99, "corde_kmh": 100, "en_suite": z}, None, True, ue) for z in (False, True)]; dessiner_petite(A0, False, ue); dessiner_bande(A0, False, ue); [dessiner_cadran(m, True, ue, 100) for m in (200, 0, -50)]
    fg = [Fen() for _ in range(5)]; fm, fd, fa = Fen(), Fen(), Fen(); ga, dr = Gauche(), Droite(); ap = LA.Languette(sys.modules[__name__]); bip = Bip(None if not essai else lambda d: None); S = {"m1": 0, "m2": 0, "mr": 0, "reg": 0.0, "mode": False}; T = {"dessin": [], "anim": [], "ecart": [], "cadran": []}; cache = {}; dro = {"cle": None, "e": None, "ne": 0.0}; ms_ = {"cle": None}
    try: ga.vu = dr.vu = json.load(open(FICHIER, encoding="utf-8"))["id"]
    except Exception: pass
    def lire(ch, cle):
        try: mt = os.stat(ch).st_mtime_ns
        except OSError: return None
        if mt == S[cle]: return None
        try:
            with open(ch, encoding="utf-8") as fi: j = json.load(fi)
            S[cle] = mt; return j
        except (OSError, ValueError): return None
    def tour(t, u):
        if t - S["reg"] > 1.0:
            S["reg"] = t; mr = os.path.getmtime(REGLAGES) if os.path.exists(REGLAGES) else 0
            if ST.relire() or mr != S["mr"]: S["mr"] = mr; regler(); cache.clear(); dro["cle"] = ms_["cle"] = None
            S["mode"] = R["actif"] and (essai or os.path.exists(MODE_ACTIF) and not chargement()); [f.dessus() for f in fg + [fm, fd, fa]]; ap.relire()
        j = lire(PROCHAIN, "m2"); dr.p = j or dr.p; j = lire(FICHIER, "m1")
        for m in (j.get("suite") or [j]) if j else []:
            if m.get("appel"):
                if m["id"] > ga.vu and t - m["t"] < 6: ap.recevoir(m, t)
                ga.vu = max(ga.vu, m["id"]); continue
            if t - m["t"] < 6: ga.recevoir(m, t, dr.proche(t)); dr.recevoir(m, max(m["t"], t - 0.3))
        u0 = u; u = u0 * ST.taille("gauche"); X0, Y0 = bord("gauche", sw), int(R["haut"] * sh); vue = ga.vue(t, bool(dr.p) and (dr.p.get("vitesse_kmh") or 0) < 30) if S["mode"] and R["gauche"] else []; u = min(u, u0 * U_SUITE) if any(v["fmt"] == "petite" or v["de"] == "petite" for v in vue) else u; ug = u0 * ST.taille("gauche"); va = ap.vue(t); bouge = ga.bouge(t) or ap.bouge(t); q0 = time.perf_counter(); neuf = False
        if va and S["mode"]:
            fa.poser(ap.image(va, u), 0, Y0 + int(LA.HAUT * u), 1.0)
            for v in vue: v["alpha"] = LA.cede(v, va[1], X0, u)
        else:
            fa.cacher()
            if not bouge: ap.preparer(u)
        for i, f in enumerate(fg):
            if i >= len(vue): f.cacher(); continue
            v = vue[i]; m = v["m"]; w, h = max(2, int(v["w"] * u)), max(2, int(v["h"] * u)); c = cache.setdefault((m["id"], v["parle"], m["note"], m["delta"], id(m.get("arbre")), u), {})
            def img(f, p=1.0):
                nonlocal neuf
                if (f, p) not in c: q = time.perf_counter(); c[f, p] = dessin(f, m, v["parle"], u, p); T["dessin"].append(time.perf_counter() - q); neuf = True
                return c[f, p]
            def prem(f): c[f, "p"] = c.get((f, "p")) or pre(img(f)); return c[f, "p"]
            if v["pousse"] < 1 and v["fmt"] in SOLEILS_DE: so = SOLEILS_DE[v["fmt"]]; im = pre(soleil.reveler(img(v["fmt"], 0.0), img(v["fmt"]), [(sx * u, (sy - soleil.MONTE * sr) * u) for sx, sy, sr in so], so[0][2] * u, v["pousse"]))
            else: im = prem(v["fmt"]) if v["k"] >= 0.98 or (v["de"] == v["fmt"] and FORMATS[v["fmt"]] == (v["w"], v["h"])) else melange(prem(v["de"]), prem(v["fmt"]), v["k"], w, h)
            if v["fmt"] in ("sujet", "grande", "moyenne", "petite") and m.get("arbre") and v["k"] >= 0.98 and int(t * 2.6) % 2:
                e_ = ("eteint", v["fmt"])
                if e_ not in c: q = time.perf_counter(); c[e_] = pre(dessin(v["fmt"], dict(m, _eteint=True), v["parle"], u)); T["dessin"].append(time.perf_counter() - q); neuf = True
                im = c[e_]
            f.poser(im, X0 - int(v["droite"] * u) - im.width, Y0 + int(v["haut"] * u), v["alpha"])
        if len(cache) > 14: [cache.pop(k) for k in list(cache)[:4]]
        mm = ga.message(t) if S["mode"] and R["gauche"] else None
        if mm:
            if ms_["cle"] != mm[0]["id"]: ms_["cle"] = mm[0]["id"]; ms_["im"] = pre(style("gauche")(dessiner_message)(mm[0], u0 * taille_trace(ug / u0) if traces_la() else u)); neuf = True
            fm.poser(ms_["im"], *place_message(X0, Y0, ms_["im"].width, bas_gauche(vue), ug, u0, ms_["im"].height), mm[1])
        else: fm.cacher()
        if bouge and not neuf: T["anim"].append(time.perf_counter() - q0)
        u = u0 * ST.taille("droite")
        v = dr.vue(t) if S["mode"] and R["droite"] and not aide_ouverte(t) else None
        if not v: fd.cacher(); dro["cle"] = None; S["compte"] = False; return bouge
        p, cons, parle = v; u = min(u, u0 * U_SUITE) if len(rangee(p)) > 2 else u; de = p.get("derniere") or {}; cle = (p["virage"], cons, parle, de.get("note"), json.dumps(de.get("defaut")), p.get("en_suite"), tuple(z["virage"] for z in p.get("suite") or []), json.dumps([(p.get("specialite") or {}).get(z) for z in ("sujet", "note", "consigne")])); m = distance(p, t); av = dro.get("m")
        if m is not None and av and av[0] == p["virage"] and av[1] < m < av[1] + 15: m = av[1]
        dro["m"] = (p["virage"], m) if m is not None else None
        if R["bip"]: bip.suivre(p, m, t)
        e = (garde_rond(p) and etat_distance(m), garde_rond(p) and m is not None and 0 < m < 300 and int(m / (1 if m < 200 else 5)), bool(dro.get("eteint")) and int(t * 2.6) % 2); q = time.perf_counter()
        if cle != dro["cle"]: dro["ne"] = t if not dro["cle"] or dro["cle"][0] != p["virage"] else dro["ne"]; dro["base"], dro["X"] = droite_base(p, cons, parle, u); dro["eteint"] = droite_base(dict(p, _eteint=True), cons, parle, u)[0] if (p.get("specialite") or {}).get("faute") or (not p.get("specialite") and de.get("defaut") and not p.get("en_suite")) else None; dro["f"] = [z.get("frein_m") for _, z, _ in dro["X"]]; dro["cle"] = cle; dro["e"] = None; T["dessin"].append(time.perf_counter() - q); q = time.perf_counter()
        if e != dro["e"]: dro["im"] = pre(droite_cadrans(dro["eteint"] if dro.get("eteint") is not None and e[-1] else dro["base"], dro["X"], m, u)); dro["e"] = e; T["cadran"].append(time.perf_counter() - q)
        S["compte"] = 0 if m is None or not 0 < m < 600 or (p.get("vitesse_kmh") or 0) < 30 else 0.012 if m < 220 else 0.025; k = min(1.0, (t - dro["ne"]) / 0.2 + 0.15); fd.poser(dro["im"], bord("droite", sw), Y0, k); return bouge or k < 1
    msg = (C.c_byte * 64)(); fin1 = [False]
    def boucle(jusqua=None, chaque=None):
        der = None
        while not etat["fin"]:
            t = time.time()
            if jusqua and t > jusqua: return
            if chaque: chaque(t)
            try: vite = tour(t, echelle(sh))
            except Exception as e:
                if essai: raise
                vite = False
                try: open(os.path.join(ICI, "bulle.log"), "a", encoding="utf-8").write(time.strftime("%d/%m %H:%M:%S ") + repr(e) + "\n")
                except Exception: pass
            while U.PeekMessageW(msg, None, 0, 0, 1): U.DispatchMessageW(msg)
            if vite != fin1[0]: C.windll.winmm.timeBeginPeriod(1) if vite else C.windll.winmm.timeEndPeriod(1); fin1[0] = vite
            n = time.perf_counter()
            if vite and der: T["ecart"].append(n - der)
            der = n if vite else None; time.sleep(max(0.001, 0.0155 - (time.time() - t)) if vite else (S.get("compte") or (0.04 if ap.a else 0.1)) if not essai else 0.05)
    if not essai: boucle(); return

    import tempfile, a_l_ecran as E, coach_arbre as CA
    tmp = tempfile.mkdtemp(); FICHIER, PROCHAIN = os.path.join(tmp, "a.json"), os.path.join(tmp, "p.json"); act, av = U.GetActiveWindow(), U.GetForegroundWindow(); c = CA.CoachArbre(os.path.join(RAC, "circuits"), "imola"); arb = json.load(open(os.path.join(ICI, "bulle_apercus", "arbre_essai.json"), encoding="utf-8"))["arbres"]; t0 = time.time(); st = {"i": 0}; vus = []
    def rect(f): r = (C.c_long * 4)(); U.GetWindowRect(f.h, C.byref(r)); return list(r)
    def chaque(t):
        dt = t - t0; E.suivre(c, (0.60 + dt * 260 / 3.6 / c.L) % 1, 260, chemin=PROCHAIN, chemin_notes=os.path.join(tmp, "n.json")); i = st["i"]
        if i < 3 and dt > 1 + 2 * i: E.publier("apres", arbre=arb[i], delta=3, chemin=FICHIER); st["i"] += 1
        if i == 3 and dt > 6.2: E.publier("reponse", texte="Dernier tour : 1:27,412", duree_s=1.5, chemin=FICHIER); st["i"] += 1
        vus.append([rect(f) for f in fg if f.vis])
    boucle(t0 + 12, chaque); ms = lambda l: {"mediane": round(1000 * sorted(l)[len(l) // 2], 1), "p95": round(1000 * sorted(l)[int(len(l) * .95)], 1), "maxi": round(1000 * max(l), 1), "n": len(l)} if l else None; ex = [U.GetWindowLongPtrW(f.h, -20) for f in fg + [fm, fd]]; plus = max(vus, key=len)
    print(json.dumps({"ecran": [sw, sh], "trois_bulles": plus, "x_mini": min(r[0] for v in vus for r in v), "droite_maxi": max(r[2] for v in vus for r in v), "bulle_droite": rect(fd), "styles_ok": all(e & b for e in ex for b in (0x80000, 0x20, 0x08000000, 0x80, 0x8)), "fenetre_active_inchangee": U.GetActiveWindow() == act, "premier_plan_inchange": U.GetForegroundWindow() == av,
                      "calcul_par_image_ms": ms(T["anim"]), "entre_deux_images_ms": ms(T["ecart"]), "dessin_neuf_ms": ms(T["dessin"]), "cadran_ms": ms(T["cadran"])}, ensure_ascii=False, indent=1))
if __name__ == "__main__":
    if "--essai" in sys.argv: sys.path.insert(0, os.path.join(RAC, "coach"))
    main("--essai" in sys.argv)
