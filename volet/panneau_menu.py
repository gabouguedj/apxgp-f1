# -*- coding: utf-8 -*-
'CE QUE MONTRE LE PANNEAU DU BORD GAUCHE .'
import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))
import styles_panneaux as ST
import json, os, re, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
for _d in (ICI, os.path.join(A, "coach")): _d in sys.path or sys.path.insert(0, _d)
from PIL import Image, ImageDraw, ImageFont
ROUGE, JAUNE, BLANC, GRIS, NOIR, BOUTON, ETEINT = (230, 30, 55), (255, 212, 0), (255, 255, 255), (154, 168, 199), (14, 16, 22), (38, 42, 54), (24, 26, 34)
MODE = os.path.join(A, "MODE_ACTIF")

TRAVAIL = [("conduite", "CONDUITE", "mode conduite"), ("phases", "TOUT", "mode rapide"), ("decouverte", "DÉCOUVERTE", "mode découverte"), ("qualif", "QUALIF", "mode qualif"), ("freinage", "FREINAGE", "travaille le freinage"), ("trajectoire", "TRAJECTOIRE", "travaille la trajectoire"),
           ("vitesse", "VITESSE", "travaille la vitesse"), ("rapports", "RAPPORTS", "travaille les rapports"), ("gaz", "LES GAZ", "travaille les gaz"),
           ("lignes", "LIGNES DROITES", "travaille les lignes droites"), ("note", "JUSTE LA NOTE", "juste la note"), ("course", "MODE COURSE", "mode course")]
QUESTIONS = [("q_perds", "Où je perds le plus ?", "où je perds"), ("q_record", "Mon meilleur tour ?", "record"), ("q_ecart", "L'écart devant ?", "l'écart devant"), ("q_virage", "Le prochain virage ?", "prochain virage")]
AUTRES = {"complet": "Il parle avant et après chaque virage.", "avant": "Il parle seulement avant les virages.", "apres": "Il parle seulement après les virages.", "defaut": "Il dit seulement les grosses erreurs.", "decouverte": "Il t'apprend le circuit.", "qualif": "Il se tait jusqu'à la ligne."}
def _js(p, d=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except Exception: return d
def travail(r):
    """(mode, [sujets]) : la même règle que coach_arbre.CoachArbre.mode()."""
    import specialite as SP, decouverte_qualif as DQ
    if DQ.choisi(r): return DQ.choisi(r), []
    if SP.lignes_droites(r): return "lignes", []
    s = SP.choisi(r)
    if s: return "sujet", s.split("+")
    m = r.get("mode_coach"); return (m if m in ("conduite", "complet", "avant", "apres", "note", "defaut", "course") else "phases"), []
def seance():
    """{genre, titre, objectif, circuit} de la partie en cours ; genre None = Marco éteint."""
    m = _js(MODE)
    if not isinstance(m, dict): return {"genre": None, "titre": "Marco est éteint", "objectif": "", "circuit": ""}
    s = str(m.get("seance") or ""); L = os.path.join(A, "lanceur"); x = _js(os.path.join(L, "entrainement_en_cours.json"), {}) or {}
    if s and s == x.get("seance"):
        g = (x.get("demande") or {}).get("genre"); return {"genre": {"lecon": "L'ÉCOLE DE MARCO", "troncon": "UN TRONÇON", "virage": "UN VIRAGE", "decouverte": "DÉCOUVERTE", "qualif": "QUALIF"}.get(g, "ENTRAÎNEMENT"), "titre": x.get("titre", ""), "objectif": x.get("objectif", ""), "circuit": x.get("circuit", "")}
    x = _js(os.path.join(L, "duel_en_cours.json"), {}) or {}
    if s and s == x.get("seance"): return {"genre": "DUEL", "titre": "Contre le " + x["adversaire"] if x.get("adversaire") else x.get("titre", ""), "objectif": x.get("objectif", ""), "circuit": x.get("circuit_nom", "")}
    if s.startswith("HIST_"): x = _js(os.path.join(A, "histoire", "sortie", "chapitre.json"), {}) or {}; return {"genre": "L'AVENTURE", "titre": x.get("titre", ""), "objectif": x.get("objectif", ""), "circuit": ""}
    x = _js(os.path.join(L, "chapitre_en_cours.json"), {}) or {}; n = (_js(os.path.join(L, "seance_en_cours.json"), {}) or {})
    if s and s == x.get("seance") and n.get("genre") in ("carriere", None): return {"genre": "CHAPITRE %s" % x.get("numero", ""), "titre": x.get("titre", ""), "objectif": x.get("objectif", ""), "circuit": ""}
    if s and n.get("genre") == "entrainement":
        c = next((c for c in (_js(os.path.join(L, "chapitres.json"), {}) or {}).get("chapitres", []) if c.get("numero") == n.get("numero")), None); return {"genre": "ENTRAÎNEMENT", "titre": c["titre"] if c else "Tour libre", "objectif": c["objectif"] if c else "", "circuit": ""}
    return {"genre": "PARTIE LIBRE", "titre": "Roule à ton rythme", "objectif": "", "circuit": ""}
def noms_circuits():
    """Les noms de la page Entraînement ; vide si on ne peut pas les lire."""
    try: d = os.path.join(A, "lanceur"); d in sys.path or sys.path.insert(0, d); import entrainement; return entrainement.NOMS
    except Exception: return {}
def joli(t):
    """« Devant, 3 secondes. 4. » se dit ainsi ; ça s'écrit « Devant, 3,4 secondes. »"""
    return re.sub(r"(\d+|une) secondes?\. (\d)\.", lambda m: "%s,%s secondes." % (m[1].replace("une", "1"), m[2]), t)
def vrai(roule=False):
    """Tout ce que le panneau montre. Ne garde que ce qui se lit ; ce qui manque est vide."""
    import reglages, troncons as TR
    e = _js(os.path.join(ICI, "panneau_etat.json"), {}) or {}; s = seance(); r = _js(reglages.FICHIER, {}) or {}; g = reglages.lire(); mo, su = travail(r) if s["genre"] else ("", []); T = []
    if e.get("dossier"): T = TR.lire(os.path.join(A, "circuits", e["dossier"]), [])
    ch = TR.choisi() if T else None; n = noms_circuits().get(e.get("dossier")) if e.get("dossier") else None; ms = e.get("record_ms")
    return {"marco": bool(s["genre"]), "circuit": s["circuit"] or n or e.get("circuit") or "", "genre": s["genre"] or "", "titre": s["titre"], "objectif": s["objectif"], "mode": mo, "sujets": su, "troncons": [(t["id"], t["n"], t["nom"]) for t in T], "troncon": ch if any(t["id"] == ch for t in T) else None,
            "volume": g["volume"], "remarques": g["sujets"]["trajectoires"] and not e.get("silence"), "record": "%d:%06.3f" % (ms // 60000, ms % 60000 / 1000) if ms else "", "mission": s["genre"] == "L'AVENTURE", "recommencer": bool(s["genre"]) and s["genre"] != "PARTIE LIBRE" and not roule}

_F = {}
def police(n, t):
    k = (n, int(t))
    if k not in _F:
        try: _F[k] = ImageFont.truetype(os.path.join(ICI, "polices", {"n": "Unbounded-Black.ttf", "b": "Saira-Bold.ttf", "s": "Saira-SemiBold.ttf"}[n]), max(6, int(t)))
        except OSError: _F[k] = ImageFont.load_default()
    return _F[k]
def tient(d, t, n, taille, larg, mini=12):
    """La plus grande police où t tient sur la largeur ; au plus petit, on coupe."""
    while taille > mini and d.textlength(t, font=police(n, taille)) > larg: taille *= .94
    f = police(n, taille)
    if d.textlength(t, font=f) > larg:
        while t and d.textlength(t + "…", font=f) > larg: t = t[:-1]
        t = t.rstrip() + "…"
    return t, f
def couper(d, t, f, larg, maxi):
    L, cur = [], ""
    for m in t.split():
        if cur and d.textlength(cur + " " + m, font=f) > larg: L.append(cur); cur = m
        else: cur = (cur + " " + m).strip()
    L += [cur] if cur else []
    if len(L) > maxi: L = L[:maxi]; L[-1] = L[-1].rstrip(" ,.") + "…"
    return L
_fonds = {}
def socle(W, H, u):
    """Le fond : dessiné une fois par taille, puis recopié."""
    k = (W, H)
    if k not in _fonds:
        im = Image.new("RGB", (W * 2, H * 2), (1, 2, 3)); d = ImageDraw.Draw(im); S = lambda *xy: [v * 2 for v in xy]; ob = 34 * u
        d.polygon(S(0, 0, W, 0, W - ob, H, 0, H), fill=NOIR)
        for yy in range(0, int(150 * u), int(10 * u)):
            for xx in range(0, int(260 * u), int(10 * u)):
                q = max(.4, (1 - xx / (260 * u)) * 2.6 * u * (1 - yy / (150 * u))); d.ellipse(S(xx - q, yy - q, xx + q, yy + q), fill=(64, 18, 30))
        d.line(S(W, 0, W - ob, H), fill=ROUGE, width=int(14 * u)); d.line(S(W - 10 * u, 0, W - ob - 10 * u, H), fill=JAUNE, width=int(4 * u))
        if len(_fonds) > 1: _fonds.clear()
        _fonds[k] = im.resize((W, H), Image.LANCZOS)
    return _fonds[k].copy()
SONS_ = (("jeu", "JEU", (64, 200, 224)), ("marco", "MARCO", (255, 92, 108)), ("voiture", "VOITURE", (255, 190, 60)))
def dessiner(W, H, u, v, tete=None, confirme=False, quitte=False):
    """(image, zones, repères). zones : [(clé, x0, y0, x1, y1)] ; repères : la bulle et le rail du curseur, que la fenêtre remplit elle-même."""
    im = socle(W, H, u); d = ImageDraw.Draw(im); x0, x1 = 26 * u, W - 34 * u - 26 * u; Z = []
    def rr(a, b, c, e, r, fill, bord=None): d.rounded_rectangle((int(a), int(b), int(c), int(e)), int(r), fill=fill, outline=bord, width=max(1, int(2 * u)) if bord else 0)
    def bouton(cle, a, b, c, e, t, on=False, ok=True, taille=18, n="b"):
        rr(a, b, c, e, 8 * u, ROUGE if on else BOUTON if ok else ETEINT, None if on or not ok else (66, 72, 92)); t, f = tient(d, t, n, taille * u, c - a - 12 * u); d.text(((a + c) / 2, (b + e) / 2), t, font=f, fill=BLANC if ok else (92, 98, 116), anchor="mm")
        if ok: Z.append((cle, a, b, c, e))
    def grille(L, y, h, col, ec=8, **k):
        w = (x1 - x0 - (col - 1) * ec * u) / col
        for i, (cle, t, on, ok) in enumerate(L): a = x0 + (i % col) * (w + ec * u); b = y + (i // col) * (h + ec) * u; bouton(cle, a, b, a + w, b + h * u, t, on, ok, **k)
        return y + ((len(L) + col - 1) // col) * (h + ec) * u - ec * u
    def titre(t, y, droite=""):
        d.text((x0, y), t, font=police("b", 17 * u), fill=JAUNE, anchor="lt")
        if droite: a = x0 + d.textlength(t, font=police("b", 17 * u)) + 16 * u; q, f = tient(d, droite, "s", 15 * u, x1 - a); d.text((x1, y + 1 * u), q, font=f, fill=GRIS, anchor="rt")
        return y + 24 * u

    y = 26 * u; c = int(132 * u)
    if tete is not None: im.paste(tete.resize((c, c), Image.LANCZOS) if tete.size != (c, c) else tete, (int(x0), int(y)))
    d.rectangle((x0, y, x0 + c, y + c), outline=ROUGE, width=max(2, int(3 * u))); a = x0 + c + 18 * u; lg = x1 - a
    d.text((a, y), v["genre"] or "MARCO", font=police("b", 18 * u), fill=JAUNE, anchor="lt")
    t, f = tient(d, (v["circuit"] or "Pas encore en piste").upper(), "n", 27 * u, lg); d.text((a, y + 28 * u), t, font=f, fill=BLANC, anchor="lt")
    t, f = tient(d, v["titre"], "b", 22 * u, lg); d.text((a, y + 61 * u), t, font=f, fill=BLANC, anchor="lt"); f = police("s", 16 * u)
    for k, l in enumerate(couper(d, ("Objectif : " + v["objectif"][0].lower() + v["objectif"][1:]) if v["objectif"] else "", f, lg, 2)): d.text((a, y + (88 + 20 * k) * u), l, font=f, fill=GRIS, anchor="lt")
    y += c + 28 * u; ok = v["marco"]; T = v["troncons"]; hb = (96 if T else 190) * u
    bulle = (x0, y, x1, y + hb); rr(*bulle, 20 * u, BLANC); q = x0 + 62 * u; d.polygon((q - 14 * u, y + 2, q + 4 * u, y - 18 * u, q + 16 * u, y + 2), fill=BLANC); y += hb + 16 * u
    y = titre("DEMANDE À MARCO", y, "Ton record ici : " + v["record"] if v["record"] else ""); y = grille([(k, t, False, ok) for k, t, _ in QUESTIONS], y, 42, 2, taille=19, n="s") + 16 * u
    autre = AUTRES.get(v["mode"], ""); y = titre("CE QU'ON TRAVAILLE", y, autre); y = grille([(k, t, k == v["mode"] or k in v["sujets"], ok) for k, t, _ in TRAVAIL], y, 38, 3, taille=17) + 16 * u
    if T: y = titre("QUEL TRONÇON", y, "Il ne parle que là" if v["troncon"] else "Tout le tour"); y = grille([("t_0", "TOUT LE TOUR", v["troncon"] is None, ok)] + [(i, "%d. %s" % (n, m), v["troncon"] == i, ok) for i, n, m in T], y, 34, 3, taille=16) + 16 * u
    y = titre("LE SON", y); h = 32 * u; rails = {}
    for cle, t, co in SONS_:
        d.text((x0, y + h / 2), t, font=police("b", 17 * u), fill=co, anchor="lm"); ra, rb = x0 + 92 * u, x1 - 66 * u; cy = y + h / 2; rr(ra, cy - 4 * u, rb, cy + 4 * u, 4 * u, (70, 77, 95)); rails[cle] = (ra, rb, cy); Z.append(("son_" + cle, ra - 16 * u, y, rb + 16 * u, y + h)); y += h
    y += 12 * u
    L = [("marco", "MARCO ALLUMÉ" if ok else "ALLUMER MARCO", ok, True), ("remarques", "REMARQUES : OUI" if v["remarques"] else "REMARQUES : NON", ok and v["remarques"], ok)]
    y = grille(L, y, 40, 2, taille=17) + 8 * u; re = v["recommencer"]
    xm = x1 if confirme and re else (x0 + x1) / 2 - 4 * u
    if xm < x1: bouton("styles", xm + 8 * u, y, x1, y + 38 * u, "STYLE : " + ST.resume().upper(), taille=16)
    bouton("recommencer", x0, y, xm, y + 38 * u, "SÛR ? LE JEU SE FERME ET REVIENT : CLIQUE ENCORE" if confirme and re else "RECOMMENCER" if re or not ok else "RECOMMENCER : ARRÊTE-TOI D'ABORD" if v["genre"] != "PARTIE LIBRE" else "RECOMMENCER : PAS EN PARTIE LIBRE", on=confirme and re, ok=re, taille=16); y += 46 * u
    bouton("quitter", x0, y, x1, y + 40 * u, "SÛR ? LE JEU SE FERME, LE MENU S'OUVRE : CLIQUE ENCORE" if quitte else "QUITTER : MENU DU JEU", on=quitte, taille=18); y += 40 * u
    return im, Z, {"bulle": bulle, "rails": rails, "bas": y}
def zone(Z, x, y): return next((k for k, a, b, c, e in Z if a <= x <= c and b <= y <= e), None)
def phrase(cle, v):
    """La phrase à donner à Marco pour ce bouton, ou None."""
    P = {k: p for k, _, p in TRAVAIL + QUESTIONS}
    if cle in P: return P[cle]
    n = "" if cle == "t_0" else next((str(n) for i, n, _ in v["troncons"] if i == cle), None)
    if n is not None: import commandes_vocales as CV; return next((p for p, c in CV.SOURIS.items() if c == "troncon_" + n), None)
    return {"marco": "éteins-toi" if v["marco"] else "allume-toi", "remarques": "silence" if v["remarques"] else "parle"}.get(cle)
APXGP = os.path.join(os.environ.get("ACE_APXGP", (_APX_ + '\\apxgp')))
def quitter():
    'Voir CLAUDE.md.'
    import subprocess
    subprocess.run([os.path.join(A, ".venv", "Scripts", "pythonw.exe"), os.path.join(A, "lanceur", "etape_suivante.py"), "quitter"], creationflags=0x08000000, timeout=90)
    subprocess.Popen([os.path.join(A, ".venv", "Scripts", "pythonw.exe"), os.path.join(ICI, "ouvrir_menu.py")], close_fds=True, creationflags=0x08000000); return True
def recommencer():
    """Le même chemin que « Rejouer » dans la fenêtre de fin de séance (bulle_choix.py) : le jeu est fermé comme avec sa croix, puis relancé. Un seul à la fois (etape_suivante.py a son verrou)."""
    import subprocess
    subprocess.Popen([os.path.join(A, ".venv", "Scripts", "pythonw.exe"), os.path.join(A, "lanceur", "etape_suivante.py"), "rejouer"], close_fds=True, creationflags=0x08000000); return True
