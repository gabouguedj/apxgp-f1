# -*- coding: utf-8 -*-
'LA LANGUETTE DU TÉLÉPHONE :'
import json, math, os
from PIL import Image, ImageDraw
ICI = os.path.dirname(os.path.abspath(__file__)); TETES = os.path.join(os.path.dirname(ICI), "ecrans", "visages_png"); PRETS = os.path.join(ICI, "SECRET_appels_prets.json")
W, H, HAUT = 250, 134, 98
OUVRE_S, RANGE_S, ATTEND_S, TREMBLE_S = .28, .28, .7, .07
ETATS = ("sonne0", "sonne1", "sonne2", "ferme", "ouvert"); VERT = (46, 204, 113); BLEU = (74, 163, 255)
def doux(k): k = max(0.0, min(1.0, k)); return k * k * (3 - 2 * k)
def telephone(o, x, y, r, angle, sonne):
    """Un combiné blanc sur un rond vert ; il tremble tant que ça sonne."""
    o.rond(x, y, r, VERT, (10, 12, 18), 2); a = math.radians(-42 + angle); c, s = math.cos(a), math.sin(a); k = r / 24.0; T = lambda *P: [(x + (px * c - py * s) * k, y + (px * s + py * c) * k) for px, py in P]
    B = (255, 255, 255); o.trait(T(*[(-12 + 2 * i, 2 - 7 * math.sin(math.pi * i / 12.0)) for i in range(13)]), B, 6.5 * k); [o.trait(T((z * 12, 3), (z * 11, 7.5)), B, 9 * k) for z in (-1, 1)]
    if sonne: [o.arc(x, y, r + 5 + 6 * i, b - 32, b + 32, VERT, 3) for i in range(2 if angle else 1) for b in (0, 180)]
def radio(o, x, y, r):
    """Trois ondes blanches sur un rond bleu : il parle dans son casque."""
    o.rond(x, y, r, BLEU, (10, 12, 18), 2); o.rond(x - r * .45, y, r * .16, (255, 255, 255)); [o.arc(x - r * .45, y, r * (.42 + .36 * i), -42, 42, (255, 255, 255), 2.6) for i in range(3)]
def visage(code, humeur, parle):
    n = "inconnu" if code == "inconnu" else "%s_%s" % (code, humeur)
    for f in ((n + "_parle", n, "inconnu") if parle else (n, "inconnu")):
        p = os.path.join(TETES, f + ".png")
        if os.path.exists(p): return Image.open(p).convert("RGBA")
def dessiner(B, a, etat, u, journal=False):
    """B : le module bulle_virage (ses outils, ses polices, ses couleurs)."""
    sonne = etat.startswith("sonne"); ra = bool(a.get("radio")); C = BLEU if ra else VERT; o = B.Outil(u, W, H); o.boite(-30, 1, W - 1, H - 1, 20, B.VERRE, C, 2.6)
    o.boite(9, 9, 91, 91, 16, (58, 64, 82) if a["code"] == "inconnu" else B.IVOIRE); inconnu = a["code"] == "inconnu"
    if inconnu: m = a["nom"].split(" ", 1); o.texte(102, 27, m[0], "n", 17, B.BLANC, W - 114, role="nom"); o.texte(102, 45, m[-1], "n", 17, B.BLANC, W - 114, role="nom")
    else: o.texte(102, 34, a["nom"], "n", 23, B.BLANC, W - 114, role="nom")
    radio(o, 120, 70, 15) if ra else telephone(o, 132, 70, 19 if sonne else 17, {"sonne0": -14, "sonne2": 14}.get(etat, 0), sonne)
    if not sonne: o.texte(143 if ra else 157, 75.5, "à la radio" if ra else "en ligne", "b", 16, C, W - (150 if ra else 168), role="etat")
    if sonne: B.lignes(o, "t'appelle", 12, 94, W - 24, 34, 20, 13, B.BLANC)
    else: B.lignes(o, a["texte"], 12, 93, W - 24, 36, 17, 12, B.BLANC)
    im = o.rendre(); t = visage(a["code"], a["humeur"], etat == "ouvert")
    if t is not None:
        c = int(82 * u); l = int(t.width * c / t.height); t = t.resize((l, c), Image.LANCZOS).crop(((l - c) // 2, 0, (l - c) // 2 + c, c)); m = Image.new("L", (c * 2, c * 2), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, c * 2 - 1, c * 2 - 1), radius=32 * u, fill=255)
        f = Image.new("RGBA", (c, c), (0, 0, 0, 0)); f.paste(t, (0, 0), m.reduce(2)); im.alpha_composite(f, (int(9 * u), int(9 * u)))
    return (im, o.J) if journal else im
def cle(a): return a["code"], a["humeur"], a["nom"], a["texte"], bool(a.get("radio"))
class Languette:
    """recevoir(message) ; vue(t) -> (état, ouverture de 0 à 1) ou None ; image(...) -> la partie sortie, prête à poser."""
    def __init__(s, B): s.B = B; s.a = None; s.t0 = s.fin = s.de = 0.0; s.I = {}; s.u = None; s.prets = []; s.mt = 0; s.coupe = None
    def recevoir(s, m, t):
        a = m["appel"]; k = s.ouverture(t)
        if a.get("fin"):
            if s.a: s.fin = min(s.fin, t)
            return
        s.a = a; s.de = k; s.t0 = max(m["t"], t - .3); s.fin = s.t0 + m["duree_s"] + (ATTEND_S if a.get("suite") else .05)
    def ouverture(s, t):
        if not s.a: return 0.0
        k = s.de + (1 - s.de) * doux((min(t, s.fin) - s.t0) / OUVRE_S); return k if t <= s.fin else k * (1 - doux((t - s.fin) / RANGE_S))
    def vue(s, t):
        if not s.a: return None
        if t >= s.fin + RANGE_S: s.a = None; return None
        d = t - s.t0; n = s.a["sonne_s"]
        if d < n: e = "sonne%d" % (0, 1, 2, 1)[int(d / TREMBLE_S) % 4] if d < n - .3 else "sonne1"
        else: b = s.a["bouche"]; i = int((d - n) / s.a["pas_s"]); e = "ouvert" if t < s.fin and i < len(b) and b[i] == "1" else "ferme"
        return e, s.ouverture(t)
    def bouge(s, t):
        """Vrai pendant la glissade et la sonnerie : l'écran se redessine alors à pleine vitesse."""
        return bool(s.a) and (t < s.t0 + max(OUVRE_S, s.a["sonne_s"]) + .05 or t > s.fin - .1)

    def _im(s, a, e, u):
        if u != s.u: s.u = u; s.I = {}
        k = cle(a), e
        if k not in s.I: s.I[k] = dessiner(s.B, a, e, u).convert("RGBa")
        return s.I[k]
    def relire(s):
        """Une fois par seconde : la liste des appels possibles de la mission."""
        try: mt = os.stat(PRETS).st_mtime_ns
        except OSError: return
        if mt == s.mt: return
        try:
            with open(PRETS, encoding="utf-8") as f: s.prets = json.load(f)
            s.mt = mt; g = {cle(a) for a in s.prets}; s.I = {k: v for k, v in s.I.items() if k[0] in g}
        except (OSError, ValueError): pass
    def preparer(s, u):
        """Dessine d'avance UNE image ; vrai s'il en restait une à faire."""
        for a in s.prets:
            for e in ETATS[3:] if a.get("radio") else ETATS:
                if u != s.u or (cle(a), e) not in s.I: s._im(a, e, u); return True
        return False
    def image(s, v, u):
        """Elle sort du bord : on ne montre que sa partie droite (une fenêtre posée hors de l'écran se verrait sur un deuxième écran)."""
        im = s._im(s.a, v[0], u); x = im.width - max(1, int(im.width * v[1] + .5))
        if x <= 0: return im
        if not s.coupe or s.coupe[0] != (id(im), x): s.coupe = (id(im), x), im.crop((x, 0) + im.size)
        return s.coupe[1]
def cede(v, ouverture, x0, u):
    """Transparence d'une bulle de gauche : elle s'efface si elle passe sous la languette. x0 : bord du rétroviseur, en pixels."""
    return v["alpha"] * (1 - ouverture) if x0 - (v["droite"] + v["w"]) * u < W * u and v["haut"] + v["h"] > HAUT else v["alpha"]
