# -*- coding: utf-8 -*-
"L'ECRAN DE CHARGEMENT de la Carriere F1 ."
import ctypes as C, ctypes.wintypes, functools, json, math, os, sys, threading, time
from PIL import Image, ImageDraw
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
for d in ("coach", "lanceur"): sys.path.insert(0, os.path.join(A, d))
sys.path.insert(0, ICI)
REGL = {"actif": True, "voix": True, "depart_sans_clic": True, "maxi_s": 120, "ouverture_s": 75, "stands_s": 6, "memoire_s": 14, "sans_menu_s": 40, "page_s": 7.5, "page_main_s": 14, "survol": True}
CLE_ECHAP = 0x1B

ETAPES = [("clic", "Lancement", 0), ("jeu", "Le jeu s'ouvre", 3), ("fenetre", "Le circuit se charge", 17), ("intro", "Voiture prête", 21), ("avert", "Avertissements du jeu", 27), ("fin_intro", "Sortie des stands", 36), ("debut", "En piste", 38)]
TOTAL = ETAPES[-1][2]
def regler():
    try: return {**REGL, **json.load(open(os.path.join(ICI, "ecran_reglages.json"), encoding="utf-8"))}
    except Exception: return dict(REGL)
def note(t):
    try: open(os.path.join(A, "lanceur", "journal.txt"), "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + "écran de chargement : " + t + "\n")
    except Exception: pass
class Avance:
    """Ou en est le chargement, d'apres les evenements vus. part() ne recule jamais et ne depasse pas l'etape pas encore vue."""
    def __init__(s, t): s.t0 = t; s.i = 0; s.t = t; s.p = 0.0
    def vu(s, nom, t):
        for k, (n, _, _) in enumerate(ETAPES):
            if n == nom and k > s.i: s.i = k; s.t = t
    def part(s, t):
        a = ETAPES[s.i][2]
        if s.i == len(ETAPES) - 1: return 1.0
        b = ETAPES[s.i + 1][2]; x = (t - s.t) / max(0.5, b - a); x = x if x < 0.8 else 0.8 + 0.19 * (1 - math.exp(-(x - 0.8) / 2.5))
        s.p = max(s.p, (a + (b - a) * x) / TOTAL)
        if getattr(s, "fin", None): s.p = max(s.p, min(0.995, s.fin[1] + (0.995 - s.fin[1]) * (t - s.fin[0]) / s.fin[2]))
        return s.p
    def derniers(s, t, duree):
        if not getattr(s, "fin", None): s.fin = (t, s.p, max(1.0, duree))

FOND, BLANC, GRIS, ROUGE, JAUNE, IVOIRE, NOIR = (14, 16, 22), (255, 255, 255), (176, 186, 208), (200, 16, 46), (255, 212, 0), (250, 244, 228), (10, 12, 18)
def lieu():
    """(dossier, nom affiché) du circuit de la séance : celui de l'exercice en cours, sinon Imola."""
    try:
        s = json.load(open(os.path.join(A, "MODE_ACTIF"), encoding="utf-8")).get("seance", ""); x = json.load(open(os.path.join(A, "lanceur", "entrainement_en_cours.json"), encoding="utf-8"))
        if s == x["seance"]: return x["demande"]["circuit"], x["circuit"]
    except Exception: s = ""
    try:
        if not s: s = json.load(open(os.path.join(A, "MODE_ACTIF"), encoding="utf-8")).get("seance", "")
        c = None
        if s.startswith("DUEL_"): x = json.load(open(os.path.join(A, "lanceur", "duel_en_cours.json"), encoding="utf-8")); c = x["circuit"] if x.get("seance") == s else None
        elif s.startswith("HIST_"): c = next((q["circuit"] for q in json.load(open(os.path.join(A, "histoire", "episodes.json"), encoding="utf-8"))["chapitres"] if s[5:].split("_")[0] == q["cle"]), None)
        if c is None: c = next((n for n in sorted(os.listdir(os.path.join(A, "circuits")), key=len, reverse=True) if n in s.lower()), None)
        if c:
            try: import entrainement; return c, entrainement.NOMS.get(c) or c.replace("_", " ").title()
            except Exception: return c, c.replace("_", " ").title()
    except Exception: pass
    return "imola", "Imola"
import re
def mes_notes(c):
    "[(nom du virage, npos de la corde, sa meilleure note ou None)], et le sujet travaillé s'il n'y en a qu'un ."
    import fiches_chargement as FC
    s = None
    try:
        x = json.load(open(os.path.join(A, "lanceur", "entrainement_en_cours.json"), encoding="utf-8")); m = json.load(open(os.path.join(A, "MODE_ACTIF"), encoding="utf-8"))
        if m.get("seance") == x["seance"] and x["demande"]["genre"] == "sujet": s = x["demande"]["sujet"]
    except Exception: pass
    net = lambda n: n.replace(" [C]", ""); B = {}
    for v in [x for l in FC.passages(c, FC.dossier_reperes(c)[1]).values() for x in l]:
        q = v.get("sujets") or {}; S_ = [q.get({"trajectoire": "trace"}.get(x, x), q.get(x)) for x in s.split("+")] if s else []; n = (None if None in S_ else min(S_)) if s else FC.note_passage(v)
        if n is not None: B[net(v["virage"])] = max(n, B.get(net(v["virage"]), 0))
    I = FC.lire(os.path.join(A, "circuits", c, "IDEAL_VIRAGES.json"), {}) or {}
    L = [(net(f["nom"]), f["corde"]["npos"], B.get(net(f["nom"]))) for f in I.get("virages", []) if FC.entiere(f)]
    try:
        import troncons as TR; k = TR.choisi(); t = next((z for z in TR.lire(os.path.join(A, "circuits", c), I.get("virages", [])) if z["id"] == k), None) if k else None
        if t: L = [z for z in L if z[0] in t["virages"]]
    except Exception as e: note("tronçon : %r" % e)
    return L, s
def poser_notes(d, pts, u, pol, W, L):
    """Une étiquette par virage, à côté de la piste : le nom, et la note dans sa couleur. Jamais sur le tracé ni l'une sur l'autre."""
    Z = {}
    C = {"vert": (46, 204, 113), "vert_pale": (178, 224, 92), "orange": (255, 160, 40), "rouge": (255, 92, 92)}; n = len(pts); Z_TOUS = L; gras, fn = pol("gras", 21), pol("gras", 25); H = 36 * u
    x_min, x_max, y_min, y_max = 1068 * u, (W - 14) * u, 78 * u, 772 * u
    if len(L) > 16:
        N = [z for z in L if z[2] is not None]; G = sorted(N, key=lambda z: z[2])[:8] if N else L[::-(-len(L) // 10)]
        for z in L:
            if z in G: continue
            x, y = pts[int(z[1] * n) % n]; r = 7 * u; d.ellipse((x - r, y - r, x + r, y + r), fill=(120, 130, 155) if z[2] is None else C["vert" if z[2] >= 85 else "vert_pale" if z[2] >= 70 else "orange" if z[2] >= 50 else "rouge"], outline=FOND, width=max(1, int(2 * u)))
        L = G

    pas = max(1, n // 420); q_ = [(k, pts[k]) for k in range(0, n, pas)]; m = 15 * u; S = []
    for nom, npos, note_ in sorted(L, key=lambda z: z[1]):
        nom_ = nom
        if len(L) > 8 or len(Z_TOUS) > 16: nom = re.sub(r"^Virages? ", "V ", nom).replace(" et ", "-")
        w1 = d.textlength(nom.upper(), font=gras) + (20 if note_ is not None else 26) * u; w2 = 50 * u if note_ is not None else 0; S.append((nom_, nom, note_, int(npos * n) % n, w1, w2))
    def essai(S):
        R, F, out, total = [], [], [], 0
        for z_ in S:
            _, _, _, i, w1, w2 = z_; px, py = pts[i]; w = w1 + w2; best = None; loin = [q for k, q in q_ if min((k - i) % n, (i - k) % n) > 9]
            for dist in (34, 46, 60, 78, 100, 126, 156, 190, 230):
                if best is not None and dist >= best[0]: break
                for a in range(0, 360, 15):
                    sx, sy = COS[a]; x = px + sx * (dist * u + w / 2 * abs(sx)) - w / 2; y = py + sy * (dist * u + H / 2 * abs(sy)) - H / 2
                    if not (x_min <= x <= x_max - w and y_min <= y <= y_max - H): continue
                    pire = dist + 0.02 * abs(x + w / 2 - px) / u + sum(5000 for r in R if x < r[2] + 8 * u and x + w + 8 * u > r[0] and y < r[3] + 8 * u and y + H + 8 * u > r[1])
                    if best is not None and pire >= best[0]: continue
                    pire += 40 * pas * sum(1 for _, q in q_ if x - m < q[0] < x + w + m and y - m < q[1] < y + H + m)
                    if best is not None and pire >= best[0]: continue
                    ex, ey = max(x, min(x + w, px)), max(y, min(y + H, py)); t = [(px + (ex - px) * z / 14, py + (ey - py) * z / 14) for z in range(2, 15)]
                    pire += 150 * any(abs(q[0] - z[0]) < 9 * u and abs(q[1] - z[1]) < 9 * u for q in loin for z in t) + 900 * any(r[0] < z[0] < r[2] and r[1] < z[1] < r[3] for r in R for z in t) + 900 * any(x < z[0] < x + w and y < z[1] < y + H for l_ in F for z in l_)
                    if best is None or pire < best[0]: best = (pire, x, y, t, ex, ey)
            if best is None: total += 3000; continue
            total += best[0]; F.append(best[3]); R.append((best[1], best[2], best[1] + w, best[2] + H)); out.append((z_, best))
        return total, out
    COS = {a: (math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 15)}; choix = None
    for o in (S, S[::-1], S[len(S) // 2:] + S[:len(S) // 2]):
        e_ = essai(o)
        if choix is None or e_[0] < choix[0]: choix = e_
        if choix[0] < 150 * max(1, len(S)): break
    teinte = lambda v: (120, 130, 155) if v is None else C["vert" if v >= 85 else "vert_pale" if v >= 70 else "orange" if v >= 50 else "rouge"]
    for z_, b in choix[1]: d.line([pts[z_[3]], (b[4], b[5])], fill=teinte(z_[2]), width=max(2, int(3 * u)))
    for z_, b in choix[1]: (px, py), r = pts[z_[3]], 9 * u; d.ellipse((px - r, py - r, px + r, py + r), fill=teinte(z_[2]), outline=FOND, width=max(1, int(2 * u)))
    for (nom_, nom, note_, i, w1, w2), (_, x, y, _, _, _) in choix[1]:
        w = w1 + w2; c = teinte(note_); Z[nom_] = (x, y, x + w, y + H); d.rounded_rectangle((x, y, x + w, y + H), radius=H / 2, fill=(26, 30, 42), outline=c, width=max(1, int(2 * u))); d.text((x + 13 * u, y + H / 2), nom.upper(), font=gras, fill=BLANC, anchor="lm")
        if note_ is not None: d.rounded_rectangle((x + w1, y, x + w, y + H), radius=H / 2, fill=c); d.text((x + w1 + w2 / 2, y + H / 2), str(round(note_)), font=fn, fill=NOIR, anchor="mm")
    return Z
def trace():
    """Le dessin du circuit, d'apres la trajectoire enregistree : liste (x, y) entre 0 et 1, dans l'ordre du tour."""
    try: P = [(p[1], p[2]) for p in json.load(open(os.path.join(A, "circuits", lieu()[0], "TOUR_MODELE_IA.json"), encoding="utf-8"))["trajectoire"]]
    except Exception: return []
    x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P); e = max(x1 - x0, y1 - y0)
    return [((x - x0) / e, (y - y0) / e) for x, y in P[::1 if len(P) < 2000 else 3]]
ZONE = (404, 832)
def dessiner(sw, sh, histoire, bandeau, objectif, nom):
    """Rend (image, points du circuit en pixels, reperes)."""
    import volet as V; from bulle_choix import couper
    u = sh / 1080; E = lambda v: int(round(v * u)); W = sw / u; im = Image.new("RGB", (sw, sh), FOND); d = ImageDraw.Draw(im); P = lambda *a: [v * u for v in a]
    pol = functools.lru_cache(maxsize=None)(lambda n, t: V.police([{"titre": "Unbounded-Black.ttf", "gras": "Saira-Bold.ttf", "demi": "Saira-SemiBold.ttf"}[n], "bahnschrift.ttf", "segoeuib.ttf"], E(t)))
    for k in range(0, 1080, 4): a = k / 1080; d.rectangle(P(0, k, W, k + 4), fill=(14 + int(12 * a), 16 + int(6 * a), 22 + int(18 * a)))
    for yy in range(0, 420, 12):
        for xx in range(0, 560, 12):
            r = max(0.3, (1 - xx / 560) * 4.2 * (1 - yy / 420)); d.ellipse(P(xx - r, yy - r, xx + r, yy + r), fill=(78, 20, 34))
    x0, x1 = 110, 1040
    f = pol("gras", 34); lb = d.textlength(bandeau, font=f) / u + 60; d.polygon(P(x0 + 14, 96, x0 + lb, 96, x0 + lb - 14, 150, x0, 150), fill=ROUGE); d.text((E(x0 + lb / 2), E(123)), bandeau, font=f, fill=BLANC, anchor="mm")
    t = 84
    while t > 40 and d.textlength(nom.upper(), font=pol("titre", t)) > E(x1 - x0): t -= 4
    d.text((E(x0 - 4), E(224)), nom.upper(), font=pol("titre", t), fill=BLANC, anchor="lm")
    if objectif:
        f = pol("demi", 32); txt = "Objectif : " + objectif[:1].lower() + objectif[1:]; d.rectangle(P(x0, 300, x0 + 7, 344), fill=JAUNE); d.text((E(x0 + 24), E(322)), txt, font=f, fill=JAUNE, anchor="lm")
    zone = (E(x0) - 4, E(ZONE[0]), E(x1) + 6, E(ZONE[1])); vierge = im.crop(zone)
    c = 210; y0 = 420; d.polygon(P(x0 + 10, y0, x0 + c, y0, x0 + c - 10, y0 + c, x0, y0 + c), fill=ROUGE)
    try: sys.path.insert(0, os.path.join(A, "ecrans")); import tete_image; qui_dit, tete_dit = tete_image.pour_chargement(histoire, E(c - 24))
    except Exception: qui_dit, tete_dit = "MARCO", None
    im.paste(tete_dit or V.portrait(V.PERSOS["marco"], "content", 0.4, True, E(c - 24)), (E(x0 + 12), E(y0 + 12))); f = pol("gras", 28); d.text((E(x0 + c / 2), E(y0 + c + 30)), qui_dit, font=f, fill=BLANC, anchor="mm")
    bx = x0 + c + 44
    for t in range(33, 17, -1):
        f = pol("demi", t); L = couper(d, histoire, f, E(x1 - bx - 64)); h = t * 1.36 * len(L) + 52
        if h <= 400: break
    h = max(h, 150); d.polygon(P(bx + 6, y0 + 50, bx - 26, y0 + 78, bx + 6, y0 + 100), fill=IVOIRE); d.rounded_rectangle(P(bx, y0, x1, y0 + h), radius=E(26), fill=IVOIRE)
    for i, l in enumerate(L): d.text((E(bx + 32), E(y0 + h / 2 + t * 1.36 * (i - (len(L) - 1) / 2))), l, font=f, fill=NOIR, anchor="lm")
    T = trace(); pts = []; zones = {}; virages = {}
    if T:
        larg, haut = max(p[0] for p in T), max(p[1] for p in T); cote = min(660 / larg, 600 / haut); ox, oy = 1120 + (W - 1120 - 100 - larg * cote) / 2, 120 + (620 - haut * cote) / 2
        pts = [((ox + x * cote) * u, (oy + y * cote) * u) for x, y in T]; K = 2; bo = Image.new("L", (int((W - 1080) * u) * K, E(800) * K), 0); q = [((x - 1080 * u) * K, y * K) for x, y in pts]; q = q + q[:2]
        def ligne(l, coul):
            m = Image.new("L", bo.size, 0); dm = ImageDraw.Draw(m); dm.line(q, fill=255, width=int(l * u * K), joint="curve")
            for x, y in q[::3]: r = l * u * K / 2; dm.ellipse((x - r, y - r, x + r, y + r), fill=255)
            m = m.resize((bo.size[0] // K, bo.size[1] // K), Image.LANCZOS); im.paste(coul, (E(1080), 0), m)
        ligne(26, (44, 50, 68)); ligne(12, (120, 130, 155)); d.text((E(1120 + (W - 1120 - 100) / 2), E(800)), lieu()[1].upper(), font=pol("titre", 38), fill=GRIS, anchor="mm")
        try:
            L, suj = mes_notes(lieu()[0]); d = ImageDraw.Draw(im); zones = (L and poser_notes(d, pts, u, pol, W, L)) or {}; virages = {z[0]: pts[int(z[1] * len(pts)) % len(pts)] for z in L}
            if any(z[2] is not None for z in L): d.text((E(1120 + (W - 1120 - 100) / 2), E(848)), ("Ta meilleure note à chaque virage" if len(L) <= 16 else "Les virages où tu as le plus à gagner") + (", %s" % {"freinage": "au freinage", "trajectoire": "en trajectoire", "vitesse": "en vitesse", "rapports": "aux rapports", "gaz": "aux gaz"}[suj] if suj else ""), font=pol("demi", 26), fill=GRIS, anchor="mm")
        except Exception as e: note("notes du circuit : %r" % e)
    if virages and regler().get("survol", True): invite(d, u, pol, 1120 + (W - 1120 - 100) / 2, "Passe la souris sur un virage")
    b = (x0, 920, W - 110, 934); d.rounded_rectangle(P(*b), radius=E(7), fill=(44, 50, 68))
    d.text((E(W - 110), E(1036)), "Flèches gauche et droite : changer de page      Échap ou un clic : tout passer", font=pol("demi", 24), fill=GRIS, anchor="rm")
    return im, pts, {"barre": [v * u for v in b], "u": u, "zone": zone, "vierge": vierge, "pol": pol, "zones": zones, "virages": virages}
def invite(d, u, pol, cx, texte, fond=(33, 39, 55), encre=(255, 212, 0)):
    """La petite étiquette au-dessus du circuit, avec une flèche de souris."""
    f = pol("demi", 24); l = d.textlength(texte, font=f) / u + 62; x, y = cx - l / 2, 30; d.rounded_rectangle([v * u for v in (x, y, x + l, y + 40)], radius=20 * u, fill=fond)
    d.polygon([(a * u, b * u) for a, b in ((x + 18, y + 9), (x + 18, y + 30), (x + 23, y + 25.5), (x + 27, y + 33), (x + 30.5, y + 31), (x + 26.5, y + 24), (x + 33, y + 23.5))], fill=encre); d.text(((x + 44) * u, (y + 20) * u), texte, font=f, fill=encre, anchor="lm")

class Survol:
    'LA SOURIS SUR LES VIRAGES :'
    RAYON, LACHER, BAS = 46, .35, 874
    def __init__(s, im, pts, r, cartes):
        s.im, s.pts, s.r, s.u = im, pts, r, r["u"]; s.K = {n: k for n, k in cartes.items() if n in r["virages"]}; s.V = {n: r["virages"][n] for n in s.K}; s.ordre = sorted(s.K, key=lambda n: s.K[n]["npos"]); s.Z = {n: z for n, z in r["zones"].items() if n in s.K}; s.fond = None; s.P = {}; s.places = {}
    def vise(s, x, y, actuel=None):
        """Le virage sous la souris, ou None : son étiquette, sinon le rond le plus proche. Un petit avantage à celui déjà ouvert : ça ne clignote pas entre deux ronds voisins."""
        for n, (a, b, c, d) in s.Z.items():
            if a - 6 * s.u <= x <= c + 6 * s.u and b - 6 * s.u <= y <= d + 6 * s.u: return n
        if not s.V: return None
        n, d = min(((n, math.hypot(x - a, y - b) / s.u - (5 if n == actuel else 0)) for n, (a, b) in s.V.items()), key=lambda z: z[1]); return n if d <= s.RAYON else None
    def calme(s):
        """Tout l'écran, éteint : la page de gauche vidée, le circuit et les étiquettes en retrait."""
        if s.fond is None:
            f = s.im.copy(); f.paste(s.r["vierge"], s.r["zone"][:2]); f = Image.blend(f, Image.new("RGB", f.size, FOND), .62); d = ImageDraw.Draw(f); W = f.size[0] / s.u; u = s.u
            b = [int(v * u) for v in (560, 1012, W - 60, 1062)]; f.paste(f.crop((b[0], b[1], b[0] + 1, b[3])).resize((b[2] - b[0], b[3] - b[1])), b[:2]); d.text((int((W - 110) * u), int(1036 * u)), "Un clic sur le virage : sa carte reste ouverte      Échap ou un clic ailleurs : tout passer", font=s.r["pol"]("demi", 24), fill=GRIS, anchor="rm"); s.fond = f
        return s.fond
    def carte(s, n):
        import fiches_chargement as F; from bulle_choix import couper
        return F.dessiner_carte(s.K[n], s.u, s.r["pol"], couper)
    def placer(s, n, w, h):
        """Le coin de la carte : entière à l'écran, à côté du virage, hors du tracé ; sa ligne croise la piste le moins possible."""
        u = s.u; W, m = s.im.size[0] / u, 16; px, py = (v / u for v in s.V[n]); q = [(a / u, b / u) for a, b in s.pts[::max(1, len(s.pts) // 200)]]; loin = [p for p in q if math.hypot(p[0] - px, p[1] - py) > 26]; best = None; w, h = w / u, h / u
        xm, ym = W - m - w, s.BAS - h; X = sorted({m + (xm - m) * i / 44 for i in range(45)}); Y = sorted({m + max(0, ym - m) * i / 14 for i in range(15)} | {min(max(m, py - h / 2), max(m, ym))})
        P = []
        for x in X:
            for y in Y:
                ex, ey = max(x, min(x + w, px)), max(y + 20, min(y + h - 20, py)); P.append((math.hypot(ex - px, ey - py) + .06 * abs(y + h / 2 - py) + 4000 * (x - 34 < px < x + w + 34 and y - 34 < py < y + h + 34), x, y, ex, ey))
        for c, x, y, ex, ey in sorted(P):
            if best and c >= best[0]: break
            c += 45 * sum(x - 20 < a < x + w + 20 and y - 20 < b < y + h + 20 for a, b in q)
            if best and c >= best[0]: continue
            c += 6 * sum(any(abs(a - i) < 9 and abs(b - j) < 9 for a, b in loin) for i, j in [(px + (ex - px) * i / 24, py + (ey - py) * i / 24) for i in range(3, 25)])
            if best is None or c < best[0]: best = (c, x, y, ex, ey)
        return [int(round(v * u)) for v in best[1:]]
    def image(s, n):
        """(image, x, y, carte) à poser sur l'écran calme ; carte = son rectangle à l'écran. Gardée : revenir sur un virage ne coûte rien."""
        if n in s.P: s.P[n] = s.P.pop(n); return s.P[n]
        u = s.u; k = s.K[n]; carte = s.carte(n); w, h = carte.size; x, y, ex, ey = s.placer(n, w, h); px, py = s.V[n]; N = len(s.pts); a, b = k["zone"]; i, j = int(a * N) % N, int(b * N) % N; seg = [s.pts[(i + z) % N] for z in range(((j - i) % N) + 1)]
        if len(seg) > N / 3: seg = [(px, py)]
        r = 34 * u; X = [p[0] for p in seg] + [px, ex]; Y = [p[1] for p in seg] + [py, ey]; S = s.im.size; z_ = s.Z.get(n)
        if z_ and z_[0] < x + w + 8 * u and z_[2] > x - 8 * u and z_[1] < y + h + 8 * u and z_[3] > y - 8 * u: z_ = None
        q = z_ or (px, py, px, py); e = 6 * u; bo = [max(0, int(min(x - e, min(X) - r, q[0]))), max(0, int(min(y - e, min(Y) - r, q[1]))), min(S[0], int(max(x + w + e, max(X) + r, q[2])) + 2), min(S[1], int(max(y + h + e, max(Y) + r, q[3])) + 2)]; im = s.calme().crop(bo); K = 2; import fiches_chargement as F; c = F.couleur(k["note"]) if k["note"] is not None else BLANC
        z = [int(v) for v in (min(X) - r, min(Y) - r, max(X) + r, max(Y) + r)]; g = (z[2] - z[0], z[3] - z[1]); T = lambda p: ((p[0] - z[0]) * K, (p[1] - z[1]) * K); m = Image.new("L", (g[0] * K, g[1] * K), 0); d = ImageDraw.Draw(m); poser = lambda coul: im.paste(coul, (z[0] - bo[0], z[1] - bo[1]), m.resize(g, Image.LANCZOS))
        def rond(rayon, v=255): q = T((px, py)); d.ellipse((q[0] - rayon * u * K, q[1] - rayon * u * K, q[0] + rayon * u * K, q[1] + rayon * u * K), fill=v)
        def bande(l):
            if len(seg) > 1: d.line([T(p) for p in seg], fill=255, width=int(l * u * K), joint="curve")
            for p in seg[::3] + [seg[-1]]: q = T(p); e = l * u * K / 2; d.ellipse((q[0] - e, q[1] - e, q[0] + e, q[1] + e), fill=255)
        bande(22); poser((60, 68, 92)); m.paste(0, (0, 0) + m.size); bande(12); poser(JAUNE); m.paste(0, (0, 0) + m.size)
        d.line([T((px, py)), T((ex, ey))], fill=255, width=int(4 * u * K)); poser(JAUNE); m.paste(0, (0, 0) + m.size); rond(21); poser(FOND); rond(17); poser(JAUNE); m.paste(0, (0, 0) + m.size); rond(12); poser(c)
        for m_, z in s.Z.items():
            z = [int(z[0]), int(z[1]), int(z[2]) + 2, int(z[3]) + 2]
            if m_ != n and bo[0] <= z[0] and z[2] <= bo[2] and bo[1] <= z[1] and z[3] <= bo[3]: im.paste(s.calme().crop(z), (z[0] - bo[0], z[1] - bo[1]))
        if z_: q = [int(z_[0]), int(z_[1]), int(z_[2]) + 2, int(z_[3]) + 2]; im.paste(s.im.crop(q), (q[0] - bo[0], q[1] - bo[1]))
        def cadre(l_, h_, r_):
            q = Image.new("L", (l_, h_), 255); c_ = int(r_) + 2; g_ = Image.new("L", (c_ * 8, c_ * 8), 0); ImageDraw.Draw(g_).ellipse((0, 0, 2 * r_ * 8, 2 * r_ * 8), fill=255); ImageDraw.Draw(g_).rectangle((r_ * 8, 0, c_ * 8, c_ * 8), fill=255); ImageDraw.Draw(g_).rectangle((0, r_ * 8, c_ * 8, c_ * 8), fill=255); g_ = g_.resize((c_, c_), Image.BOX)
            for b_, p_ in ((g_, (0, 0)), (g_.transpose(Image.FLIP_LEFT_RIGHT), (l_ - c_, 0)), (g_.transpose(Image.FLIP_TOP_BOTTOM), (0, h_ - c_)), (g_.transpose(Image.ROTATE_180), (l_ - c_, h_ - c_))): q.paste(b_, p_)
            return q
        e = max(2, int(3 * u)); im.paste(JAUNE, (x - bo[0] - e, y - bo[1] - e), cadre(w + 2 * e, h + 2 * e, int(20 * u))); im.paste(carte, (x - bo[0], y - bo[1]), cadre(w, h, int(20 * u) - e))
        s.P[n] = (im, bo[0], bo[1], (x, y, x + w, y + h))
        while len(s.P) > 8: s.P.pop(next(iter(s.P)))
        return s.P[n]

class Ecran:
    def __init__(s, histoire, bandeau, objectif, nom, essai=False, journal=None):
        import tkinter as tk, tkinter.font as tkf, panneau_resident as PR, journal_jeu
        from PIL import ImageTk
        s.PR, s.essai, s.regl = PR, essai, regler(); U = PR.U; s.sw, s.sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); t = time.perf_counter()
        s.im, s.pts, s.r = dessiner(s.sw, s.sh, histoire, bandeau, objectif, nom); s.t_dessin = time.perf_counter() - t; s.t0 = time.time(); s.av = Avance(s.t0); s.journal = journal or journal_jeu.Suivi(); s.a_nous = False
        for n in ("Saira-Bold.ttf",): C.windll.gdi32.AddFontResourceExW(os.path.join(ICI, "polices", n), 0x10, 0)
        r = s.root = tk.Tk(); r.overrideredirect(True); r.configure(bg="#0e1016"); r.geometry(f"{s.sw}x{s.sh}+{-s.sw - 200}+0"); r.wm_attributes("-topmost", True)
        s.c = tk.Canvas(r, width=s.sw, height=s.sh, bg="#0e1016", highlightthickness=0); s.c.pack(); s.photo = ImageTk.PhotoImage(s.im); s.c.create_image(0, 0, image=s.photo, anchor="nw")
        fam = next((f for f in tkf.families() if f.startswith("Saira")), "Segoe UI"); b, u = s.r["barre"], s.r["u"]; f = lambda t: tkf.Font(family=fam, size=-int(t * u), weight="bold")
        s.barre = s.c.create_rectangle(b[0], b[1], b[0], b[3], fill="#ffd400", outline=""); s.txt = s.c.create_text(b[0], b[1] - 34 * u, text="", anchor="w", fill="#ffffff", font=f(32)); s.pct = s.c.create_text(b[2], b[1] - 34 * u, text="", anchor="e", fill="#ffd400", font=f(32))
        s.pages(); s.preparer_survol(); s.reflet = s.c.create_rectangle(0, 0, 0, 0, fill="#fff3b0", outline=""); s.marque = s.c.create_oval(0, 0, 0, 0, outline="#ff3355", width=int(5 * u), state="hidden")
        q = 15 * u; s.auto = s.c.create_oval(-q, -q, q, q, fill="#ffd400", outline="#0e1016", width=int(4 * u)) if s.pts else None; s.q = q; r.update_idletasks()
        s.hwnd = U.GetParent(r.winfo_id()); U.SetWindowLongPtrW(s.hwnd, -20, U.GetWindowLongPtrW(s.hwnd, -20) | 0x08000000 | 0x80 | 0x8); vieux = U.GetWindowLongPtrW(s.hwnd, -4)
        s.proc = PR.PROC(lambda h, m, w, l: 3 if m == 0x21 else U.CallWindowProcW(vieux, h, m, w, l)); U.SetWindowLongPtrW(s.hwnd, -4, C.cast(s.proc, PR.P).value)
        s.c.bind("<Button>", s.clic); s.touches = lambda: tuple(bool(C.windll.user32.GetAsyncKeyState(k) & 0x8000) for k in (0x25, 0x27)); s.av_t = (False, False); s.pourquoi = None; s.stands = None; s.ouvert = None; s.ferme = None; s.t_jeu = 0; s.echap = lambda: bool(C.windll.user32.GetAsyncKeyState(CLE_ECHAP) & 0x8000); s.jeu = PR.jeu_ouvert; s.mode = lambda: essai or os.path.exists(os.path.join(A, "MODE_ACTIF"))
        U.SetWindowDisplayAffinity(C.c_void_p(s.hwnd), 0x11); s.dep = {"t": 0.0, "menu": 0, "clics": 0, "dernier": 0.0, "piste": 0}
        s.tic(); U.SetWindowPos(s.hwnd, PR.P(-1), 0, 0, s.sw, s.sh, 0x0010 | 0x0200); r.update_idletasks()
    def pages(s):
        """Les pages qui défilent : Marco d'abord, puis le circuit, les virages, les conseils. Une page ratée n'empêche jamais le chargement."""
        from PIL import ImageTk
        z = s.r["zone"]; u = s.r["u"]; s.P = [s.im.crop(z)]; s.lieux = [None]; s.i_page = 0; s.t_page = time.time(); s.attente = 10.0; s.glisse = 0.0
        try:
            import fiches_chargement as F; from bulle_choix import couper
            c, n = lieu(); v = None
            try: x = json.load(open(os.path.join(A, "lanceur", "entrainement_en_cours.json"), encoding="utf-8"))["demande"]; v = x.get("virage") if x.get("circuit") == c else None
            except Exception: pass
            for f in F.fiches(c, n, v): s.P.append(F.dessiner_fiche(s.r["vierge"].copy(), f, u, s.r["pol"], couper)); s.lieux.append(f["npos"])
        except Exception as e: note(f"pages du chargement : {e!r}")
        s.photos = [ImageTk.PhotoImage(p) for p in s.P]; s.page = s.c.create_image(z[0], z[1], image=s.photos[0], anchor="nw"); s.points = []; g = 26 * u; y = 862 * u
        for k in range(len(s.P) if len(s.P) > 1 else 0): x = z[0] + 8 * u + k * g; q = 6 * u; s.points.append(s.c.create_oval(x - q, y - q, x + q, y + q, fill="#ffd400" if k == 0 else "#3a4258", outline=""))

    def preparer_survol(s):
        """Lit les cartes (quelques millièmes de seconde). L'écran calme et les images viennent après l'ouverture."""
        s.sv = None; s.vu = None; s.epingle = False; s.t_vu = 0.0; s.souris0 = None; s.calme = s.carte = s.anneau = None; s.neuves = None; s.t_survol = 0.0
        if not s.regl.get("survol", True) or not s.pts: return
        t = time.perf_counter()
        try:
            import fiches_chargement as F; s.sv = Survol(s.im, s.pts, s.r, F.cartes(lieu()[0]))
            if not s.sv.K: s.sv = None
        except Exception as e: note(f"cartes des virages : {e!r}"); s.sv = None
        s.t_cartes = time.perf_counter() - t
    def eteindre_survol(s, e):
        note(f"survol éteint : {e!r}")
        try: s.fermer()
        except Exception: pass
        s.sv = None; s.vu = None; s.epingle = False
    def souris(s):
        p = C.wintypes.POINT(); return (p.x, p.y) if s.PR.U.GetCursorPos(C.byref(p)) else None
    def ouvrir(s, n):
        """Montre la carte du virage n, à la place de celle d'avant."""
        from PIL import ImageTk
        if s.calme is None:
            s.ph_calme = ImageTk.PhotoImage(s.sv.calme()); s.calme = s.c.create_image(0, 0, image=s.ph_calme, anchor="nw", state="hidden"); s.carte = s.c.create_image(0, 0, anchor="nw", state="hidden"); s.anneau = s.c.create_oval(0, 0, 0, 0, outline="#ffd400", state="hidden")
            s.c.tag_raise(s.calme, s.marque); s.c.tag_raise(s.carte, s.calme); s.c.tag_raise(s.anneau, s.carte)
            for i in (s.barre, s.reflet, s.txt, s.pct): s.c.tag_raise(i)
        im, x, y, s.rect = s.sv.image(n); ph = ImageTk.PhotoImage(im); s.c.coords(s.carte, x, y); s.c.itemconfigure(s.carte, image=ph, state="normal"); s.ph_carte = ph
        s.c.itemconfigure(s.calme, state="normal"); s.c.itemconfigure(s.anneau, state="normal"); s.vu = n; s.t_vu = time.time(); s.c.configure(cursor="hand2")
    def fermer(s):
        s.vu = None; s.epingle = False; s.c.configure(cursor="")
        for i in (s.calme, s.carte, s.anneau):
            if i is not None: s.c.itemconfigure(i, state="hidden")
    def survoler(s, t):
        """À chaque image. Rend vrai tant qu'une carte est ouverte : les pages attendent."""
        if s.sv is None: return False
        if s.neuves:
            import fiches_chargement as F; M, s.neuves = s.neuves, None
            for n, k in s.sv.K.items(): F.poser_perso(k, M.get(n)); s.sv.P.pop(n, None)
            if s.vu: s.ouvrir(s.vu)
        p = s.souris()
        if p is None: return bool(s.vu)
        if s.souris0 is None: s.souris0 = p
        if not s.epingle and (s.souris0 is True or p != s.souris0):
            s.souris0 = True; n = s.sv.vise(p[0], p[1], s.vu); u = 14 * s.r["u"]
            if n is None and s.vu and s.rect[0] - u <= p[0] <= s.rect[2] + u and s.rect[1] - u <= p[1] <= s.rect[3] + u: n = s.vu
            if n and n != s.vu: s.ouvrir(n)
            elif n: s.t_vu = t
            elif s.vu and t - s.t_vu > s.sv.LACHER: s.fermer()
        if s.vu:
            x, y = s.sv.V[s.vu]; q = (25 + (0 if s.epingle else 3.5 * math.sin(t * 5))) * s.r["u"]; s.c.coords(s.anneau, x - q, y - q, x + q, y + q); s.c.itemconfigure(s.anneau, width=max(2, int((5 if s.epingle else 3) * s.r["u"])))
        return bool(s.vu)
    def clic_virage(s, x, y):
        """Vrai si ce clic était pour un virage ou pour sa carte : il ne passe pas l'écran."""
        if s.sv is None: return False
        n = s.sv.vise(x, y, s.vu)
        if n is None: return bool(s.vu and s.rect[0] <= x <= s.rect[2] and s.rect[1] <= y <= s.rect[3])
        if s.epingle and n == s.vu: s.epingle = False; s.t_vu = time.time(); return True
        if n != s.vu: s.ouvrir(n)
        s.epingle = True; return True
    def voisin(s, sens): L = s.sv.ordre; s.ouvrir(L[(L.index(s.vu) + sens) % len(L)])
    def chercher_courbes(s):
        """Ses propres courbes, dans les gros enregistrements : à part, tout doucement, une fois l'écran posé ; elles s'ajoutent aux cartes quand elles sont prêtes."""
        try: s.sv.calme(); import fiches_chargement as F; s.neuves = F.courbes_perso(lieu()[0], lambda: bool(s.pourquoi))
        except Exception as e: note(f"courbes des virages : {e!r}")
    def tourner(s, sens, main=False):
        n = len(s.P)
        if n < 2: return
        s.c.itemconfigure(s.points[s.i_page], fill="#3a4258"); s.i_page = (s.i_page + sens) % n; s.c.itemconfigure(s.points[s.i_page], fill="#ffd400"); s.c.itemconfigure(s.page, image=s.photos[s.i_page]); s.t_page = time.time(); s.glisse = sens * 70 * s.r["u"]; s.attente = s.regl["page_main_s"] if main else s.regl["page_s"]
        p = s.lieux[s.i_page]
        if p is None or not s.pts: s.c.itemconfigure(s.marque, state="hidden")
        else: x, y = s.pts[int(p * (len(s.pts) - 1)) % len(s.pts)]; q = 24 * s.r["u"]; s.c.coords(s.marque, x - q, y - q, x + q, y + q); s.c.itemconfigure(s.marque, state="normal"); s.c.tag_raise(s.marque)
    def clic(s, e):
        z = s.r["zone"]
        try:
            if s.clic_virage(e.x, e.y): return
        except Exception as x: s.eteindre_survol(x)
        if len(s.P) > 1 and z[0] <= e.x <= z[2] and z[1] <= e.y <= z[3] + 50 * s.r["u"]: s.tourner(-1 if e.x < (z[0] + z[2]) / 2 else 1, True)
        else: s.finir("clic")
    def vivre(s, t):
        """Ce qui bouge à chaque image : la page qui glisse, le reflet sur la barre, le rond du virage."""
        a = s.touches()
        try: ouvert = s.survoler(t)
        except Exception as e: s.eteindre_survol(e); ouvert = False
        if ouvert:
            s.t_page = time.time()
            if s.epingle and a != s.av_t and any(a): s.voisin(-1 if a[0] else 1)
            s.av_t = a
        if a[0] and not s.av_t[0]: s.tourner(-1, True)
        elif a[1] and not s.av_t[1]: s.tourner(1, True)
        elif t - s.t_page > s.attente: s.tourner(1)
        s.av_t = a; z, u = s.r["zone"], s.r["u"]
        if s.glisse: s.glisse = s.glisse * 0.6 if abs(s.glisse) > 1.5 else 0.0; s.c.coords(s.page, z[0] + s.glisse, z[1])
        if s.auto and s.sv is not None and s.calme is not None:
            x, y = s.c.coords(s.auto)[:2]; s.c.itemconfigure(s.auto, state="hidden" if ouvert and s.rect[0] - 3 * s.q < x < s.rect[2] + s.q and s.rect[1] - 3 * s.q < y < s.rect[3] + s.q else "normal")
        b = s.c.coords(s.barre); L = b[2] - b[0]; k = (t % 1.6) / 1.6; x = b[0] + k * (L + 90 * u); s.c.coords(s.reflet, max(b[0], x - 90 * u), b[1], min(b[2], x), b[3]) if x - 90 * u < b[2] else s.c.coords(s.reflet, 0, 0, 0, 0)
        if s.lieux[s.i_page] is not None: s.c.itemconfigure(s.marque, width=max(2, int((4 + 2 * math.sin(t * 5)) * u)))
    def finir(s, pourquoi):
        if s.pourquoi: return
        if pourquoi in ("clic", "Échap") and "dire_histoire" in sys.modules: sys.modules["dire_histoire"].passer()
        s.pourquoi = pourquoi; s.duree = time.time() - s.t0; s.PR.U.SetWindowPos(s.hwnd, None, -s.sw - 200, 0, 0, 0, 0x0001 | 0x0004 | 0x0010 | 0x0200)
    def depart(s, t):
        'Voir CLAUDE.md.'
        import conduire as D
        d = s.dep; d["t"] = t; d["piste"] = d["piste"] + 1 if D.en_piste() else 0
        if d["piste"] >= 3: s.finir("en piste, %d clic(s) derrière" % d["clics"]); return
        d["menu"] = d["menu"] + 1 if t - d["dernier"] > 2.5 and D.etat_menu() else 0
        if d["menu"] < 2 or d["clics"] >= 4: return
        U = s.PR.U; h = s.hwnd; av = U.GetWindowLongPtrW(h, -20); U.SetWindowLongPtrW(h, -20, av | 0x80000 | 0x20); U.SetLayeredWindowAttributes(C.c_void_p(h), 0, 255, 2)
        try: D.cliquer(.12)
        finally: U.SetWindowLongPtrW(h, -20, av)
        d["clics"] += 1; d["menu"] = 0; d["dernier"] = time.time(); note("menu des stands derrière l'écran : clic %d sur CONDUIRE" % d["clics"])
    def tic(s):
        """Lit le journal, decide si l'ecran doit partir, avance la barre."""
        t = time.time(); g = s.regl
        for ev in s.journal.lire():
            if ev[0] == "jeu":
                try: s.a_nous = os.path.getmtime(s.journal.f) > s.t0 - 2 and (os.path.getctime(s.journal.f) > s.t0 - 15 or s.essai)
                except OSError: s.a_nous = False
                if s.a_nous: s.av.vu("jeu", t)
            elif s.a_nous:
                s.av.vu(ev[0], t)
                if ev[0] == "stands": s.stands = t
                if ev[0] == "debut" and (s.essai or not g["depart_sans_clic"]): s.finir("départ en piste")
        if t - s.t_jeu > 1.5:
            s.t_jeu = t; o = s.jeu()
            if o: s.ouvert = s.ouvert or t; s.ferme = None
            elif s.ouvert: s.ferme = s.ferme or t
            if not s.mode(): s.finir("mode Marco retiré")
            if not s.essai and s.pret(): s.memoire = getattr(s, "memoire", None) or t; s.av.derniers(s.memoire, g["memoire_s"])
            if getattr(s, "memoire", None) and t - s.memoire > (g["sans_menu_s"] if g["depart_sans_clic"] and not s.essai else g["memoire_s"]): s.finir("stands atteints, vu dans la mémoire du jeu")
        if getattr(s, "memoire", None) and g["depart_sans_clic"] and not s.essai and not s.pourquoi and t - s.dep["t"] > .25: s.depart(t)
        if s.pourquoi: pass
        elif s.echap(): s.finir("Échap")
        elif s.stands and t - s.stands > (25 if g["depart_sans_clic"] and not s.essai else g["stands_s"]): s.finir("stands atteints, pas de départ : à lui de cliquer « conduire »")
        elif t - s.t0 > g["maxi_s"]: s.finir("%d s" % g["maxi_s"])
        elif not s.ouvert and t - s.t0 > g["ouverture_s"]: s.finir("le jeu ne s'est pas ouvert")
        elif s.ferme and t - s.ferme > 15: s.finir("jeu refermé")
        p = s.av.part(t); b = s.r["barre"]; s.c.coords(s.barre, b[0], b[1], b[0] + (b[2] - b[0]) * p, b[3]); s.c.itemconfigure(s.txt, text=ETAPES[s.av.i][1]); s.c.itemconfigure(s.pct, text="%d %%" % (100 * p))
        if s.pts: x, y = s.pts[int(p * (len(s.pts) - 1))]; q = s.q; s.c.coords(s.auto, x - q, y - q, x + q, y + q)
        if not s.pourquoi: s.vivre(t)
    def pret(s):
        try:
            sys.path.insert(0, os.path.join(A, "coach")); from lecteur_telemetrie import lire_bloc; from structures_acevo import Graphiques, Physique; import nom_circuit as NC; vit = NC.bouge("pret", lire_bloc("Local\\acevo_pmf_physics", Physique))
            x = lire_bloc("Local\\acevo_pmf_graphics", Graphiques); return bool(vit and x and x.status == 2 and x.session_state.phase_name.strip(b"\0") and time.time() - s.t0 > 15)
        except Exception: return False
    def boucle(s):
        if s.pourquoi: s.root.destroy(); return
        try: s.tic()
        except Exception as e: note(f"erreur : {e!r}"); s.finir("erreur")
        s.root.after(33, s.boucle)

DITE = os.path.join(A, "lanceur", "accroche_dite.json")
def marquer(texte, fini):
    json.dump({"texte": texte, "epoch": time.time(), "ecran": True, "ecran_fini": fini}, open(DITE + ".part", "w", encoding="utf-8"), ensure_ascii=False); os.replace(DITE + ".part", DITE)
def parler(texte):
    try:
        sys.path.insert(0, os.path.join(A, "histoire")); import dire_histoire as DH
        if DH.dire_le_chargement(texte): return
    except Exception as e: note(f"voix de l'histoire : {e!r}")
    try:
        import voix_piper as vp, reglages
        if vp.voix_naturelle() == "marco":
            import voix_pocket; voix_pocket.patienter(vp.dicible(texte))
        vol = max(0, min(100, reglages.volume_marco())) / 100.0; vp.jouer(vp.synthetiser(texte, volume=vol, humeur="content")[0], attendre=True)
    except Exception as e: note(f"voix impossible : {e!r}")
def musique():
    'Voir CLAUDE.md.'
    try: sys.path.insert(0, os.path.join(A, "musique")); import jouer; return jouer.lancer("fond_chargement", maxi=150) if regler().get("musique", True) else None
    except Exception as e: note(f"musique : {e!r}"); return None
def parler_sur(texte, mus):
    """La voix, et la musique qui se fait petite pendant ce temps (l'ancienne voix ne prend pas la parole : on le dit nous-mêmes)."""
    if mus: mus.voix(True)
    try: parler(texte)
    finally: mus.voix(False) if mus else None
def nom_etape(objectif):
    try: return next(c["titre"] for c in json.load(open(os.path.join(A, "lanceur", "chapitres.json"), encoding="utf-8"))["chapitres"] if c["objectif"] == objectif)
    except Exception: return "Tour libre"
def rendre_la_main():
    'Voir CLAUDE.md.'
    try:
        import panneau_resident as PR; U = C.windll.user32; U.FindWindowW.restype = C.c_void_p; U.GetForegroundWindow.restype = C.c_void_p; p = PR.Premier()
        for _ in range(6):
            if p(): return
            h = U.FindWindowW(None, "Assetto Corsa EVO")
            if not h: return
            U.keybd_event(0xE8, 0, 0, 0); U.keybd_event(0xE8, 0, 2, 0); U.SetForegroundWindow(C.c_void_p(h)); time.sleep(0.5)
        note("le jeu n'a pas repris la main")
    except Exception as e: note(f"rendre la main : {e!r}")
def main():
    g = regler()
    if not g["actif"]: return
    a = sys.argv[1:] + [""] * 4; histoire, bandeau, objectif = a[0] or "Salut Yado, c'est Marco.", a[1] or "CARRIÈRE F1", a[2]
    import panneau_resident as PR
    m = PR.K.CreateMutexW(None, False, "Atelier_ACE_ecran_chargement")
    if not m or C.get_last_error() == 183: return
    if g["depart_sans_clic"]:
        try: json.dump({"emis": int(time.time() * 1000), "duree_ms": 180000, "depart": True}, open(os.path.join(os.environ["USERPROFILE"], "Saved Games", "ACE", "mods", "uiresources", "apps", "paddock", "ordre_test.json"), "w"))
        except OSError as e: note(f"départ sans clic impossible : {e!r}")
    try: C.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    marquer(histoire, None); e = Ecran(histoire, bandeau, objectif, a[3] or nom_etape(objectif)); threading.Thread(target=e.chercher_courbes, daemon=True).start() if e.sv else None; mus = musique(); th = threading.Thread(target=parler_sur, args=(histoire, mus)); th.start() if g["voix"] else None
    e.boucle(); e.root.mainloop(); mus.arreter(1.5) if mus else None; rendre_la_main(); marquer(histoire, time.time()); note(f"enlevé après {e.duree:.0f} s ({e.pourquoi})")
    if th.is_alive(): th.join(180)

def essai_survol(neuf, tourner, dossier, J):
    """17 à 26 : la vraie fenêtre, une souris jouée. Circuits : celui de la séance, puis le Grand Nürburgring."""
    class Clic:
        def __init__(s, p): s.x, s.y = int(p[0]), int(p[1])
    vrai = lieu
    try:
        for c, n in (("road_atlanta", "Road Atlanta"), ("nurburgring_24h", "Nurburgring 24h")):
            globals()["lieu"] = lambda: (c, n); e = neuf(); S = [5, 5]; e.souris = lambda: tuple(S); t = time.perf_counter(); q = c[:4] + " : "; J["17 " + q + "lecture des cartes, ms"] = round(1000 * getattr(e, "t_cartes", 0)); J["dessin " + q + "ms"] = round(1000 * e.t_dessin)
            if e.sv is None: J["18 " + q + "cartes des virages"] = False; e.root.destroy(); continue
            tourner(e, .2); D = []; ok = True
            for v in e.sv.ordre:
                S[:] = [int(z) for z in e.sv.V[v]]; t = time.perf_counter(); e.tic(); e.root.update(); D.append(time.perf_counter() - t); ok &= e.vu == v and e.c.itemcget(e.carte, "state") == "normal" and 0 <= e.rect[0] and 0 <= e.rect[1] and e.rect[2] <= e.sw and e.rect[3] <= e.r["barre"][1]
            J["18 " + q + "chaque virage ouvre sa carte, entière"] = bool(ok); J["19 " + q + "ouvrir une carte, ms (la première, puis la plus longue)"] = [round(1000 * D[0]), round(1000 * max(D[1:]))]
            i, x, y, _ = e.sv.image(e.vu); im = e.sv.calme().copy(); im.paste(i, (x, y)); im.save(os.path.join(dossier, "survol_%s.png" % c)); e.im.save(os.path.join(dossier, "sans_souris_%s.png" % c))
            v = e.sv.ordre[0]; S[:] = [int(z) for z in e.sv.V[v]]; e.tic(); e.clic(Clic(e.sv.V[v])); S[:] = [5, e.sh - 60]; tourner(e, .7); J["20 " + q + "un clic épingle la carte, l'écran reste"] = e.vu == v and e.epingle and e.pourquoi is None
            p = e.i_page; e.attente = .1; tourner(e, .4); J["21 " + q + "les pages attendent"] = e.i_page == p; e.clic(Clic(e.sv.V[v])); tourner(e, .7); J["22 " + q + "un deuxième clic la libère"] = e.vu is None and e.pourquoi is None
            e.neuves = None; t = time.perf_counter(); th = threading.Thread(target=e.chercher_courbes, daemon=True); th.start(); pire = 0
            while th.is_alive() and time.perf_counter() - t < 40: a = time.perf_counter(); e.tic(); e.root.update(); pire = max(pire, time.perf_counter() - a); time.sleep(.03)
            J["23 " + q + "ses courbes, préparées à part (s)"] = round(time.perf_counter() - t, 1); J["24 " + q + "l'image la plus lente pendant ce temps, ms"] = round(1000 * pire); tourner(e, .2); J["25 " + q + "virages avec sa courbe"] = "%d sur %d" % (sum(bool(k["toi"]) for k in e.sv.K.values()), len(e.sv.K))
            e.clic(Clic((20, e.sh - 40))); J["26 " + q + "un clic ailleurs passe l'écran"] = e.pourquoi == "clic"; e.root.destroy()
    finally: globals()["lieu"] = vrai
def essai(dossier):
    import panneau_resident as PR, tempfile, journal_jeu
    PR.bureau_invisible(); C.windll.shcore.SetProcessDpiAwareness(2); globals()["note"] = lambda t: None; os.makedirs(dossier, exist_ok=True); ch = json.load(open(os.path.join(A, "lanceur", "chapitre_en_cours.json"), encoding="utf-8")); J = {}; act = PR.U.GetActiveWindow()
    def neuf(**r):
        d = tempfile.mkdtemp(); L = [os.path.join(d, "log-a.txt")]; open(L[0], "w").write("[x] request made GameModeRequestStart\n"); os.utime(L[0], (time.time() - 500,) * 2)
        e = Ecran(ch["accroche"], "CHAPITRE %d" % ch["numero"], ch["objectif"], ch["titre"], True, journal_jeu.Suivi(d)); e.regl.update(r); e.jeu = lambda: True; e.mode = lambda: True; e.echap = lambda: False; e.d = d; return e
    def ecr(e, x): open(os.path.join(e.d, "log-b.txt"), "a").write("[x] " + x + "\n")
    def tourner(e, s):
        f = time.time() + s
        while time.time() < f and not e.pourquoi: e.tic(); e.root.update(); time.sleep(0.03)
    def photo(e, n):
        im = e.im.copy(); d = ImageDraw.Draw(im); u = e.r["u"]; import volet as V; f = V.police(["Saira-Bold.ttf"], int(32 * u)); b = e.c.coords(e.barre); B = e.r["barre"]; d.rounded_rectangle((b[0], b[1], max(b[2], b[0] + 14 * u), b[3]), radius=7 * u, fill=JAUNE)
        d.text((B[0], B[1] - 34 * u), e.c.itemcget(e.txt, "text"), font=f, fill=BLANC, anchor="lm"); d.text((B[2], B[1] - 34 * u), e.c.itemcget(e.pct, "text"), font=f, fill=JAUNE, anchor="rm"); d.ellipse(e.c.coords(e.auto), fill=JAUNE, outline=FOND, width=int(4 * u)); im.save(os.path.join(dossier, n + ".png"))
    e = neuf(); J["dessin_ms"] = round(e.t_dessin * 1000); tourner(e, 0.6); J["1 l'ancien journal n'enlève rien"] = e.pourquoi is None and e.av.i == 0; ex = PR.U.GetWindowLongPtrW(e.hwnd, -20); J["2 styles, clic sans activation"] = bool(ex & 0x08000000 and ex & 8) and PR.U.SendMessageW(e.c.winfo_id(), 0x21, e.hwnd, 0x02010001) in (3, 4)
    P = []; h = {0: "Build release", 1: "window placed: mode", 2: "Splash setting step to logo"}
    for k in range(3): ecr(e, h[k]); tourner(e, 2.4 if k == 0 else 0.8); P.append(e.av.p)
    J["3 étapes suivies, sans dépasser"] = e.av.i == 3 and P == sorted(P) and e.av.p < ETAPES[4][2] / TOTAL; photo(e, "1_milieu"); ecr(e, "Splash setting step to disclaimer"); ecr(e, "Splash end"); ecr(e, "rootpage PitlanePage"); tourner(e, 0.4); photo(e, "2_fin"); r = PR.W.RECT(); C.windll.user32.GetWindowRect(PR.P(e.hwnd), C.byref(r)); J["4 plein écran"] = (r.left, r.top, r.right, r.bottom) == (0, 0, e.sw, e.sh)
    ecr(e, "request made GameModeRequestStart"); t = time.time(); tourner(e, 3); J["5 départ : enlevé"] = e.pourquoi == "départ en piste"; J["enlevé en ms"] = round(1000 * (time.time() - t)); C.windll.user32.GetWindowRect(PR.P(e.hwnd), C.byref(r)); J["6 plus rien à l'écran"] = r.right <= 0; e.root.destroy()
    e = neuf(page_s=0.6); e.attente = 0.1; vu = set(); f = time.time() + 25
    while time.time() < f and len(vu) < len(e.P):
        e.tic(); e.root.update(); time.sleep(0.02)
        if e.i_page not in vu and not e.glisse: vu.add(e.i_page); im = e.im.copy(); im.paste(e.P[e.i_page], e.r["zone"][:2]); im.resize((1920, 1080)).save(os.path.join(dossier, "page_%d.png" % e.i_page))
    J["14 pages qui défilent"] = len(vu) == len(e.P) >= 5; J["pages"] = len(e.P); a = e.i_page; e.touches = lambda: (False, True); e.t_page = time.time(); e.attente = 99; e.tic(); J["15 flèche droite"] = e.i_page == (a + 1) % len(e.P); p0 = e.av.part(time.time() + 20); J["16 la barre avance encore"] = e.av.part(time.time() + 26) > p0; e.root.destroy()
    e = neuf(stands_s=1); ecr(e, "rootpage PitlanePage"); tourner(e, 6); J["7 stands sans départ : enlevé"] = "conduire" in (e.pourquoi or ""); e.root.destroy()
    e = neuf(); e.echap = lambda: True; tourner(e, 1); J["8 Échap"] = e.pourquoi == "Échap"; e.root.destroy()
    e = neuf(); xy = 500 << 16 | 500
    for m, w in ((0x201, 1), (0x202, 0)): a = (C.c_uint8 * 256)(); a[1] = 0x80 if w else 0; PR.U.SetKeyboardState(a); PR.U.SendMessageW(e.c.winfo_id(), m, w, xy); e.root.update()
    J["9 clic"] = e.pourquoi == "clic"; e.root.destroy()
    e = neuf(maxi_s=1); tourner(e, 3); J["10 durée maxi"] = e.pourquoi == "1 s"; e.root.destroy()
    e = neuf(ouverture_s=1); e.jeu = lambda: False; e.ouvert = None; e.t_jeu = 0; e.ouvert = None; tourner(e, 3); J["11 jeu jamais ouvert"] = e.pourquoi == "le jeu ne s'est pas ouvert"; e.root.destroy()
    e = neuf(); e.mode = lambda: False; e.t_jeu = 0; tourner(e, 2); J["12 mode retiré"] = e.pourquoi == "mode Marco retiré"; e.root.destroy(); J["13 fenêtre active inchangée"] = PR.U.GetActiveWindow() == act
    essai_survol(neuf, tourner, dossier, J)
    print(json.dumps(J, ensure_ascii=False, indent=1))
if __name__ == "__main__":
    if "--essai" in sys.argv: essai(sys.argv[sys.argv.index("--essai") + 1])
    else: main()
