# -*- coding: utf-8 -*-
"LA FABRIQUE DE SETUPS de l'Atelier ACE ."
import csv, glob, hashlib, json, math, os, re, shutil, struct, sys, time
A = os.environ.get("ATELIER_ESSAI", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = os.path.join(A, "setups"); BASE = os.path.join(S, "BASE_usine_lu_20261222.carsetup"); BIB = os.path.join(S, "BIBLIOTHEQUE.json")
RETIRES = os.path.join(A, "_retires", "setups"); NOM_POSE = "ACE_CHOISI.carsetup"
PIT = "https://pitsetup.com/en/setups/ferrari-sf-25/"

def charger(nom, defaut):
    try: return json.load(open(os.path.join(S, nom), encoding="utf-8"))
    except (OSError, ValueError): return defaut
def retirer(p):
    """La version d'avant va dans _retires (charte 2) : jamais de suppression."""
    os.makedirs(RETIRES, exist_ok=True)
    d = os.path.join(RETIRES, "%s_%s_%s" % (os.path.basename(os.path.dirname(p)), os.path.basename(p), time.strftime("%Y%m%d_%H%M%S")))
    n = 1
    while os.path.exists(d): d = d + "_%d" % n; n += 1
    os.replace(p, d); return d
def ecrire(p, octets, garder=True):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p):
        if open(p, "rb").read() == octets: return False
        if garder: retirer(p)
    with open(p, "wb") as f: f.write(octets)
    return True
def ecrire_json(nom, d, garder=False): return ecrire(os.path.join(S, nom), json.dumps(d, ensure_ascii=False, indent=1).encode("utf-8"), garder)
def md5(b): return hashlib.md5(b).hexdigest()

def _varint(b, i):
    r = d = 0
    while True:
        x = b[i]; i += 1; r |= (x & 127) << d; d += 7
        if x < 128: return r, i
def _ecrire_varint(n):
    o = bytearray()
    while True:
        o.append((n & 127) | (128 if n > 127 else 0)); n >>= 7
        if not n: return bytes(o)
def champs(b):
    """[numéro, type de fil, valeur] dans l'ordre du fichier."""
    i, L = 0, []
    while i < len(b):
        k, i = _varint(b, i); n, t = k >> 3, k & 7
        if t == 0: v, i = _varint(b, i)
        elif t == 5: v = b[i:i + 4]; i += 4
        elif t == 1: v = b[i:i + 8]; i += 8
        elif t == 2: l, i = _varint(b, i); v = b[i:i + l]; i += l
        else: raise ValueError("type de fil inconnu %d" % t)
        if i > len(b): raise ValueError("fichier coupé")
        L.append([n, t, v])
    return L
def octets(L):
    o = b""
    for n, t, v in L: o += _ecrire_varint(n << 3 | t) + (_ecrire_varint(v) if t == 0 else _ecrire_varint(len(v)) + v if t == 2 else v)
    return o

CHEMINS = {
    "aileron_av": [[(6, 0), (4, 0)]], "aileron_ar": [[(6, 0), (5, 0)]], "hauteur_av": [[(6, 0), (2, 0)]], "hauteur_ar": [[(6, 0), (3, 0)]],
    "frein_av": [[(1, 0), (3, 0), (1, 0)]], "diff_sortie": [[(1, 0), (4, 0), (1, 0)]], "diff_precharge": [[(1, 0), (4, 0), (3, 0)]],
    "carrossage_ar": [[(4, 2), (2, 0)], [(4, 3), (2, 0)]], "pression_gauche": [[(4, 0), (1, 0)], [(4, 2), (1, 0)]], "pression_droite": [[(4, 1), (1, 0)], [(4, 3), (1, 0)]],
    "carte_ers": [[(5, 0), (8, 0)]], "essence": [[(7, 0), (1, 0)]]}
def lire_champ(b, chemin):
    n, rang = chemin[0]; vus = [v for m, _, v in champs(b) if m == n]
    if len(chemin) == 1: return struct.unpack("<f", vus[rang])[0] if len(vus) > rang else 0.0
    return lire_champ(vus[rang], chemin[1:])
def mettre(b, chemin, val):
    L = champs(b); n, rang = chemin[0]; idx = [i for i, c in enumerate(L) if c[0] == n]
    if len(chemin) > 1: L[idx[rang]][2] = mettre(L[idx[rang]][2], chemin[1:], val); return octets(L)
    if idx: L[idx[rang]][2] = struct.pack("<f", val)
    if not idx and val: L.insert(next((i for i, c in enumerate(L) if c[0] > n), len(L)), [n, 5, struct.pack("<f", val)])
    if idx and not val: del L[idx[rang]]
    return octets(L)
def lire_leviers(b): return {k: round(lire_champ(b, c[0]), 3) for k, c in CHEMINS.items()}
def construire(base, valeurs):
    for k, v in valeurs.items():
        for c in CHEMINS[k]: base = mettre(base, c, float(v))
    return base
def defaire(b, base, leviers):
    """Remet les leviers cités à leur valeur exacte de la base (0,19999999 et non 0,2) : on doit retrouver la base octet pour octet."""
    for k in leviers:
        for c in CHEMINS[k]: b = mettre(b, c, lire_champ(base, c))
    return b

QUOI = {"aileron_av": ("Aileron avant", "°"), "aileron_ar": ("Aileron arrière", "°"), "hauteur_av": ("Hauteur de l'avant de la voiture", " mm"),
    "hauteur_ar": ("Hauteur de l'arrière de la voiture", " mm"), "frein_av": ("Part du freinage faite par les roues avant", " %"),
    "diff_sortie": ("Roues arrière liées entre elles à l'accélération", " %"), "diff_precharge": ("Roues arrière liées entre elles en permanence", " Nm"),
    "carrossage_ar": ("Inclinaison des roues arrière", "°"), "pression_gauche": ("Pression à froid des deux pneus de gauche", " psi"), "pression_droite": ("Pression à froid des deux pneus de droite", " psi"),
    "carte_ers": ("Façon de dépenser la batterie", ""), "essence": ("Essence au départ", " L")}
EFFET = {
    "aileron_av": ("moins d'air qui appuie sur l'avant : plus rapide tout droit, l'avant tourne un peu moins", "l'avant colle plus à la route : la voiture tourne mieux"),
    "aileron_ar": ("moins d'air qui freine la voiture : plus rapide tout droit, l'arrière tient un peu moins", "l'arrière colle plus à la route : plus stable, un peu moins rapide tout droit"),
    "hauteur_av": ("voiture plus près du sol : l'air la plaque mieux", "voiture plus haute : elle touche moins le sol"),
    "hauteur_ar": ("voiture plus près du sol : elle glisse mieux dans l'air", "arrière plus haut : il touche moins le sol sur les bosses et dans l'eau"),
    "frein_av": ("les roues avant se bloquent moins au freinage", "l'arrière reste plus calme au freinage"),
    "diff_sortie": ("les roues arrière sont plus libres : l'accélération en sortie de virage est plus douce", "les roues arrière poussent plus ensemble : départ de virage plus vif"),
    "diff_precharge": ("la voiture tourne plus facilement à basse vitesse", "l'arrière est plus calme quand tu lèves le pied et dans les longues lignes droites"),
    "carrossage_ar": ("les pneus arrière tiennent mieux dans les virages rapides", "les pneus arrière posent plus à plat en ligne droite"),
    "pression_gauche": ("un tout petit peu moins d'air, comme dans le réglage publié", "un peu plus d'air dans les pneus de gauche"),
    "pression_droite": ("un peu moins d'air dans les pneus de droite", "un peu plus d'air dans les pneus de droite"),
    "carte_ers": ("la batterie donne plus de puissance, mais se vide", "la batterie se garde mieux : du courant pour plusieurs tours"),
    "essence": ("voiture plus légère : elle freine et tourne mieux, mais pour quelques tours seulement", "de quoi rouler plus longtemps, voiture plus lourde")}

BORNES = {"aileron_av": (1, 8), "aileron_ar": (7, 17), "hauteur_av": (47, 50), "hauteur_ar": (60, 70), "frein_av": (52, 58), "diff_sortie": (0.05, 0.35),
    "diff_precharge": (15, 75), "carrossage_ar": (-1.5, -0.9), "pression_gauche": (21, 23), "pression_droite": (21, 23), "carte_ers": (0, 5), "essence": (10, 110)}
BORNES_PUBLIEES = {"aileron_av": (0, 12), "aileron_ar": (6, 20), "hauteur_av": (40, 50), "hauteur_ar": (55, 80), "frein_av": (50, 70), "diff_sortie": (0, 0.5),
    "diff_precharge": (0, 150), "carrossage_ar": (-1.6, -0.8), "pression_gauche": (13, 25), "pression_droite": (13, 25), "carte_ers": (0, 5), "essence": (1, 145)}
def ecrit(k, v):
    if k == "carte_ers": return "carte %d" % round(v + 1)
    if k == "diff_sortie": v = v * 100
    return ("%g" % round(v, 2)).replace(".", ",") + QUOI[k][1]
def changements(base, valeurs):
    L = []
    for k in CHEMINS:
        if k in valeurs and abs(valeurs[k] - base[k]) > 1e-4:
            L.append({"quoi": QUOI[k][0], "avant": ecrit(k, base[k]), "apres": ecrit(k, valeurs[k]), "effet": EFFET[k][valeurs[k] > base[k]], "levier": k, "avant_v": base[k], "apres_v": valeurs[k]})
    return L
def jauges(v):
    """0 à 10, 5 = réglage d'usine. Poids [C] : ils classent les réglages entre eux, ils ne mesurent rien."""
    av, ar = v["aileron_av"] - 4, v["aileron_ar"] - 12; d = v["diff_sortie"] - 0.2; q = (60 - v["essence"]) / 50
    n = {"pointe": 5 - 0.55 * av - 0.6 * ar, "appui": 5 + 0.6 * av + 0.6 * ar + 0.1 * (65 - v["hauteur_ar"]),
         "stabilite": 5 - 0.35 * av + 0.7 * ar + 0.4 * (v["frein_av"] - 55) - 20 * d + 0.02 * (v["diff_precharge"] - 45),
         "pneus": 5 + 0.25 * (av + ar) - 20 * d + 0.5 * v["carte_ers"] + 0.8 * q}
    return {k: max(0, min(10, round(x))) for k, x in n.items()}

NOMS = {"austin": ("Austin", "Circuit Of The Americas"), "brands_hatch": ("Brands Hatch", "Brands Hatch"), "donington": ("Donington", "Donington Park"),
    "fuji": ("Fuji", "Fuji Speedway"), "imola": ("Imola", "Imola"), "kyalami": ("Kyalami", "Kyalami"), "laguna_seca": ("Laguna Seca", "Laguna Seca"),
    "monza": ("Monza", "Monza"), "mount_panorama": ("Mount Panorama", "Mount Panorama"), "nurburgring_gp": ("Nürburgring", "Nurburgring"),
    "nurburgring_nordschleife": ("Nordschleife", "Nurburgring"), "nurburgring_24h": ("Grand Nürburgring", "Nurburgring"), "oulton_park": ("Oulton Park", "Oulton Park"), "paul_ricard": ("Paul Ricard", "Paul Ricard"),
    "red_bull_ring": ("Red Bull Ring", "Red Bull Ring"), "road_atlanta": ("Road Atlanta", "Road Atlanta"), "sebring": ("Sebring", "Sebring International Raceway"),
    "spa": ("Spa", "Circuit de Spa Francorchamps"), "suzuka": ("Suzuka", "Suzuka"), "watkins_glen": ("Watkins Glen", "Watkins Glen International")}
sys.path.append(os.path.join(A, "outils")); import variantes as VA
NOMS.update({c: (VA.VARIANTES[c]["affiche"], VA.VARIANTES[c]["jeu"]) for c in VA.mesurees(os.path.join(A, "circuits"))})
BOSSUS = ("sebring", "mount_panorama", "nurburgring_nordschleife", "nurburgring_24h", "nordschleife")

PUBLIE = {
    "monza": {"url": PIT + "monza", "sec": {"aileron_av": 2, "aileron_ar": 10, "diff_precharge": 60, "hauteur_av": 49, "hauteur_ar": 62.5, "pression_gauche": 21.9},
        "pluie": {"aileron_av": 3, "aileron_ar": 10, "diff_precharge": 45, "hauteur_av": 50, "hauteur_ar": 65, "frein_av": 53, "pression_gauche": 21.9}},
    "spa": {"url": PIT + "spa-francorchamps", "sec": {"aileron_av": 2, "aileron_ar": 10, "diff_precharge": 60, "hauteur_av": 49, "hauteur_ar": 62.5, "pression_gauche": 21.9, "carrossage_ar": -1.3, "frein_av": 54.4},
        "pluie": {"aileron_av": 3, "aileron_ar": 10, "diff_precharge": 45, "hauteur_av": 50, "hauteur_ar": 65, "pression_gauche": 21.9, "carrossage_ar": -1.3, "frein_av": 52.4}},
    "suzuka": {"url": PIT + "suzuka-gp", "sec": {"diff_precharge": 30, "carrossage_ar": -1.3, "frein_av": 55.2},
        "pluie": {"aileron_av": 5, "aileron_ar": 14, "diff_precharge": 15, "hauteur_ar": 67.5, "carrossage_ar": -1.3, "frein_av": 53.2}}}
def mesurer(c):
    "Ce que l'IA à 100 % fait sur ce circuit."
    d = os.path.join(A, "circuits", c); t = None
    try: t = json.load(open(os.path.join(d, "TOUR_IA100.json"), encoding="utf-8"))
    except OSError: pass
    if t: v, L = t["telemetrie"]["vitesse_kmh"], t["longueur_m"]
    else:
        v = json.load(open(os.path.join(d, "TOUR_MODELE_IA.json"), encoding="utf-8"))["profil_kmh_500"]
        L = next(x["longueur_m"] for x in json.load(open(os.path.join(A, "circuits", "LISTE_OFFICIELLE.json"), encoding="utf-8")) if (x["nom"], x["trace"]) == {"imola": ("Imola", "GP"), "nurburgring_nordschleife": ("Nurburgring", "Nordschleife")}[c])
    n = len(v); dx = L / n; dt = [dx / max(x / 3.6, 5) for x in v]; T = sum(dt)
    if t: fond = [g > 0.95 for g in t["telemetrie"]["gaz"]]; pg = t["plein_gaz_pct"]
    else:
        w = [sum(v[(i + j) % n] for j in range(-2, 3)) / 5 for i in range(n)]
        fond = [(w[(i + 1) % n] - w[i - 1]) / (2 * dx) * w[i] / 12.96 > -0.8 and w[i] > 90 for i in range(n)]
        pg = 100 * sum(fond) / n * 0.83
    best = cur = 0
    for f in fond * 2: cur = cur + dx if f else 0; best = max(best, cur)
    return {"plein_gaz_pct": round(pg, 1), "plus_longue_portion_a_fond_m": round(min(best, L)), "virages_lents_pct": round(100 * sum(a for a, x in zip(dt, v) if x < 130) / T, 1),
        "virages_rapides_pct": round(100 * sum(a for a, x, f in zip(dt, v, fond) if x >= 170 and not f) / T, 1), "vitesse_maxi": t["vitesse_maxi"] if t else round(max(v), 1), "longueur_m": L, "gaz_mesures": bool(t)}
def note_vitesse(m): return round((m["plein_gaz_pct"] - 70) / 10 + min(1.3, (m["plus_longue_portion_a_fond_m"] - 900) / 600), 2)
def regle(c, m):
    """LA RÈGLE [C]. n = note de vitesse du circuit. Calée pour retrouver Monza, Spa et Suzuka publiés, puis appliquée ailleurs."""
    n = note_vitesse(m); v = {}
    da, dr = (-2, -2) if n >= 1.25 else (-1, -1) if n >= 0.5 else (0, 0) if n > -0.5 else (1, 1) if n > -0.9 else (1, 2)
    if da: v["aileron_av"] = 4 + da; v["aileron_ar"] = 12 + dr
    if c in BOSSUS: v["hauteur_ar"] = 67.5
    elif n >= 1.25: v["hauteur_av"] = 49; v["hauteur_ar"] = 62.5
    if n >= 1.25: v["diff_precharge"] = 60
    elif m["virages_rapides_pct"] >= 15 or m["virages_lents_pct"] >= 15: v["diff_precharge"] = 30
    if m["virages_rapides_pct"] >= 13: v["carrossage_ar"] = -1.3
    return v
def borne(k, x): a, b = BORNES[k]; return round(max(a, min(b, x)), 3)
def famille(c, m, base):
    """Les six réglages, chacun = conseillé + petits pas. Valeurs complètes (leviers non cités = usine)."""
    n = note_vitesse(m); con = dict(PUBLIE[c]["sec"]) if c in PUBLIE else regle(c, m); f = {"conseille": con}; p = {**base, **con}
    def plus(**d): return {**con, **{k: borne(k, p[k] + x) for k, x in d.items()}}
    f["stable"] = plus(aileron_ar=1, diff_sortie=-0.05, frein_av=1)
    f["pointe"] = plus(aileron_av=-1, aileron_ar=-2)
    f["qualif"] = {**con, "essence": max(10, 5 * math.ceil((3 * 0.45 * m["longueur_m"] / 1000 + 3) / 5))}
    f["course"] = {**plus(diff_sortie=-0.05), "carte_ers": 2}
    f["pluie"] = dict(PUBLIE[c]["pluie"]) if c in PUBLIE else plus(aileron_av=1, aileron_ar=0 if n >= 1.25 else 2, frein_av=-2, diff_precharge=-15, hauteur_av=1, hauteur_ar=2.5)
    return f
TEXTES = {
    "conseille": ("Conseillé", None),
    "stable": ("Stable", "La voiture pardonne plus : l'arrière reste en place au freinage et en sortie de virage. Pour apprendre le circuit."),
    "pointe": ("Rapide en ligne droite", "Plus rapide tout droit pour doubler, mais elle glisse plus dans les virages."),
    "qualif": ("Qualif", "Très peu d'essence : une voiture légère pour un seul tour rapide. Ne tient pas une course."),
    "course": ("Course", "Garde du courant dans la batterie et ménage les pneus arrière, tour après tour."),
    "pluie": ("Pluie", "Pour piste mouillée : voiture plus haute, et roues avant moins freinées pour ne pas les bloquer. Choisis aussi les pneus pluie au garage, ce fichier ne les met pas.")}
def phrase_conseille(c, m, ch):
    n = note_vitesse(m); g = "la voiture est à fond pendant %d %% du tour" % round(m["plein_gaz_pct"])
    if not m["gaz_mesures"]: g = "la voiture est à fond pendant environ %d %% du tour" % round(m["plein_gaz_pct"])
    if n >= 1.25: s = "Ici, %s, avec de longues lignes droites : on baisse les ailerons pour aller plus vite." % g
    elif n >= 0.5: s = "Ici, %s : on baisse un peu les ailerons." % g
    elif n > -0.5: s = "Un équilibre entre vitesse et tenue de route : ici, %s." % g
    else: s = "Beaucoup de virages (ici, %s) : on relève les ailerons pour que la voiture colle à la route." % g
    if not ch: s = s[:-1] + ". Le réglage d'usine convient, on n'y touche pas."
    return s + " Commence par celui-là."
def bibliotheque():
    b0 = open(BASE, "rb").read(); base = lire_leviers(b0); R = {}
    for c in sorted(NOMS):
        m = mesurer(c); fam = famille(c, m, base); L = []
        for i, val in fam.items():
            nom, ph = TEXTES[i]; pub = c in PUBLIE
            src = (("valeurs publiées par pitsetup.com" if i in ("conseille", "pluie") else "valeurs publiées par pitsetup.com + pas de la tour [C]") if pub
                   else "règle de la tour [C] sur la télémétrie de l'IA à 100 % ; " + ("écarts pluie de pitsetup.com" if i == "pluie" else "calée sur pitsetup.com"))
            ch = changements(base, val)
            L.append({"id": i, "nom": nom, "phrase": ph or phrase_conseille(c, m, ch), "jauges": jauges({**base, **val}), "conseille": i == "conseille", "change": ch,
                "source": src + ((" ; " + PUBLIE[c]["url"]) if pub else ""), "statut": "a_essayer", "fichier": "setups/%s/%s.carsetup" % (c, i)})
        R[c] = {"nom": NOMS[c][0], "nom_du_jeu": NOMS[c][1], "dossier_vu": NOMS[c][1] == "Nurburgring", "mesures": m, "note_vitesse": note_vitesse(m), "bosses": c in BOSSUS, "setups": L}
    d = {"version": 1, "voiture": "Ferrari SF-25", "jeu": "0.10.2", "base": {"fichier": os.path.basename(BASE), "md5": md5(b0), "leviers": base}, "bornes_prudentes": BORNES, "bornes_publiees": BORNES_PUBLIEES,
        "regle": {"note_vitesse": "(plein gaz % - 70) / 10 + min(1,3 ; (plus longue portion à fond en m - 900) / 600)",
            "ailerons": "note >= 1,25 : -2/-2 ; >= 0,5 : -1/-1 ; > -0,5 : usine ; > -0,9 : +1/+1 ; sinon +1/+2", "hauteurs": "note >= 1,25 : 49 / 62,5 ; circuit bosselé : arrière 67,5",
            "roues arrière liées en permanence": "note >= 1,25 : 60 ; virages rapides >= 15 % ou lents >= 15 % du temps : 30 ; sinon 45", "inclinaison arrière": "virages rapides (170 km/h et plus, pas à fond) >= 13 % du temps : -1,3",
            "marque": "[C] : seuils choisis par la tour, calés sur trois circuits seulement"},
        "sources": [{"url": PUBLIE[c]["url"], "lu_le": "2026-12-23", "valeurs": {"sec": PUBLIE[c]["sec"], "pluie": PUBLIE[c]["pluie"]}} for c in PUBLIE], "circuits": R}
    ecrire_json("BIBLIOTHEQUE.json", d, garder=True); return {"ok": True, "circuits": len(R), "setups": sum(len(x["setups"]) for x in R.values())}

def tous(c):
    """Bibliothèque + réglages personnels nés de « conseiller --fabriquer »."""
    return charger("BIBLIOTHEQUE.json", {"circuits": {}})["circuits"].get(c, {}).get("setups", []) + charger("PERSO.json", {}).get(c, [])
def fabriquer(circuits=None):
    base = open(BASE, "rb").read(); bib = charger("BIBLIOTHEQUE.json", None)
    if not bib: return {"ok": False, "erreur": "BIBLIOTHEQUE.json absent : lance d'abord « setups.py bibliotheque »"}
    if md5(base) != bib["base"]["md5"]: return {"ok": False, "erreur": "la base a changé depuis la bibliothèque : relance « setups.py bibliotheque »"}
    man, neufs = {}, 0
    for c in circuits or bib["circuits"]:
        for s in tous(c):
            v = {x["levier"]: x["apres_v"] for x in s["change"]}; b = construire(base, v); p = os.path.join(A, *s["fichier"].split("/"))
            neufs += ecrire(p, b); lu = open(p, "rb").read(); L, L0 = lire_leviers(lu), lire_leviers(base)
            ok = lu == b and all(abs(L[k] - v.get(k, L0[k])) < 1e-3 for k in L) and defaire(lu, base, v) == base
            man[s["fichier"]] = {"octets": len(lu), "md5": md5(lu), "relu": ok}
    if circuits: man = {**charger("MANIFESTE_FICHIERS.json", {}), **man}
    ecrire_json("MANIFESTE_FICHIERS.json", man); rates = [k for k, x in man.items() if not x["relu"]]
    return {"ok": not rates, "fichiers": len(man), "ecrits": neufs, "rates": rates}

def lister(circuit):
    L = tous(circuit)
    if not L: return {"ok": False, "erreur": "circuit inconnu : " + str(circuit), "impose": None, "choisi": None, "setups": []}
    ids = [s["id"] for s in L]; imp = charger("IMPOSE.json", {}); imp = imp.get("id") if imp.get("circuit") == circuit and imp.get("id") in ids else None
    ch = charger("CHOIX.json", {}).get(circuit); ch = imp or (ch if ch in ids else "conseille"); E = charger("ESSAIS.json", {}).get(circuit, {})
    return {"ok": True, "impose": imp, "choisi": ch, "setups": [{"id": s["id"], "nom": s["nom"], "phrase": s["phrase"], "jauges": dict(s["jauges"]), "conseille": bool(s["conseille"]),
        "meilleur_ms": E.get(s["id"], {}).get("meilleur_ms"), "essais": E.get(s["id"], {}).get("essais", 0), "change": [{k: x[k] for k in ("quoi", "avant", "apres", "effet")} for x in s["change"]]} for s in L]}
def _refus(circuit, texte): return {**lister(circuit), "ok": False, "erreur": texte}
def choisir(circuit, id):
    r = lister(circuit)
    if not r["ok"]: return r
    if r["impose"] and id != r["impose"]: return _refus(circuit, "L'aventure impose ce réglage pour cette course.")
    if id not in [s["id"] for s in r["setups"]]: return _refus(circuit, "réglage inconnu : " + str(id))
    if not r["impose"]: d = charger("CHOIX.json", {}); d[circuit] = id; ecrire_json("CHOIX.json", d)
    return lister(circuit)
def imposer(circuit, id):
    r = lister(circuit)
    if not r["ok"] or id not in [s["id"] for s in r["setups"]]: return _refus(circuit, "réglage inconnu : %s / %s" % (circuit, id))
    ecrire_json("IMPOSE.json", {"circuit": circuit, "id": id, "depuis": time.strftime("%Y-%m-%d %H:%M:%S")}); return lister(circuit)
def liberer(): ecrire_json("IMPOSE.json", {}); return {"ok": True, "impose": None}
def noter(circuit, id, ms):
    if id not in [s["id"] for s in tous(circuit)]: return _refus(circuit, "réglage inconnu : " + str(id))
    d = charger("ESSAIS.json", {}); e = d.setdefault(circuit, {}).setdefault(id, {"essais": 0, "meilleur_ms": None}); ms = int(ms)
    e["essais"] += 1; e["dernier"] = time.strftime("%Y-%m-%d %H:%M:%S")
    if ms > 0: e["meilleur_ms"] = min(ms, e["meilleur_ms"] or ms)
    ecrire_json("ESSAIS.json", d); return lister(circuit)

def poser(circuit, a_blanc=False, creer=False, racine=None):
    r = lister(circuit)
    if not r["ok"]: return r
    racine = racine or os.path.join(os.environ.get("USERPROFILE", ""), "Saved Games", "ACE", "Car Setups", "Ferrari SF25")
    s = next(x for x in tous(circuit) if x["id"] == r["choisi"]); src = os.path.join(A, *s["fichier"].split("/")); dos = os.path.join(racine, NOMS[circuit][1]); d = os.path.join(dos, NOM_POSE)
    P = charger("POSES.json", {"poses": []}); f = {"ok": False, "a_blanc": a_blanc, "circuit": circuit, "id": s["id"], "de": src, "vers": d, "fait": []}
    def non(t): return {**f, "erreur": t}
    if not os.path.isfile(src): return non("fichier pas encore fabriqué")
    b = open(src, "rb").read()
    if md5(b) != charger("MANIFESTE_FICHIERS.json", {}).get(s["fichier"], {}).get("md5"): return non("le fichier a changé depuis sa fabrication")
    if not os.path.isdir(racine): return non("dossier des réglages de la SF-25 introuvable")
    if not os.path.isdir(dos):
        if not creer: return non("le jeu n'a pas encore créé le dossier « %s » (nom supposé [C]) : enregistrer une fois un réglage sur ce circuit, ou --creer" % NOMS[circuit][1])
        f["fait"].append("créer le dossier " + dos)
    vieux = None
    if os.path.lexists(d):
        if os.path.islink(d) or not os.path.isfile(d): return non("ACE_CHOISI n'est pas un simple fichier : pas touché")
        vieux = open(d, "rb").read(); mien = [x for x in P["poses"] if x["fichier"] == d]
        if vieux == b: return {**f, "ok": True, "fait": ["déjà en place"]}
        if not mien or mien[-1]["md5"] != md5(vieux): return non("ACE_CHOISI a été enregistré ou modifié par Yado : je n'y touche pas")
        f["fait"].append("ranger l'ancien ACE_CHOISI dans _retires/setups")
    f["fait"].append("copier " + os.path.basename(src))
    if a_blanc: return {**f, "ok": True}
    if not os.path.isdir(dos): os.makedirs(dos)
    if vieux is not None: retirer(d)
    with open(d, "xb") as g: g.write(b)
    if open(d, "rb").read() != b: return non("relecture différente")
    P["poses"].append({"fichier": d, "md5": md5(b), "circuit": circuit, "id": s["id"], "date": time.strftime("%Y-%m-%d %H:%M:%S")}); ecrire_json("POSES.json", P)
    return {**f, "ok": True}

SEUILS = {"patinage": 3.0, "blocage_av": 1.5, "blocage_ar": 1.0, "survirage": 4.0, "sousvirage": 4.0, "pointe": 8.0}
PAS_VISIBLE = ["pressions et températures des pneus : le jeu les donne, l'enregistreur ne les écrit pas ; la consigne de 25 psi à chaud ne peut pas être vérifiée",
    "le réglage vraiment chargé pendant la séance : je pars du réglage choisi dans APXGP", "l'usure des pneus, l'essence restante, le vent et la pluie",
    "la part du pilote : freiner trop fort ou accélérer trop tôt donne les mêmes chiffres qu'un mauvais réglage"]
def circuit_de(p):
    """Le nom du circuit n'est pas dans le CSV : on le lit dans le journal de l'enregistreur."""
    n = os.path.basename(p); t = ""
    try: t = open(os.path.join(A, "seances", "enregistreur.log"), encoding="utf-8", errors="replace").read()
    except OSError: pass
    l = re.findall(re.escape(n) + r" circuit (.+?) voiture.*longueur ([\d.]+)", t); v = VA.variante(l[-1][0], float(l[-1][1])) if l else None
    if v: return v if v in NOMS else None
    m = re.findall(re.escape(n) + r" circuit (.+?) voiture", t)
    if m: return next((c for c, x in NOMS.items() if x[1] == m[-1].strip()), None)
    return None
def mesurer_seance(p):
    X = {k: [] for k in ("t_s", "tour", "vitesse_kmh", "gaz", "frein", "volant", "ers_charge", "dernier_tour_ms", "glisse_avg", "glisse_avd", "glisse_arg", "glisse_ard", "patinage_arg", "patinage_ard")}
    with open(p, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            try: v = {k: float(r[k]) for k in X}
            except (TypeError, ValueError, KeyError): continue
            if v["vitesse_kmh"] > 60:
                for k in X: X[k].append(v[k])
    n = len(X["t_s"]); pat = [max(a, b) for a, b in zip(X["patinage_arg"], X["patinage_ard"])]
    G = list(zip(X["glisse_avg"], X["glisse_avd"], X["glisse_arg"], X["glisse_ard"])); sain = [max(g) < 8 for g in G]
    def part(ou, quoi): I = [i for i in range(n) if sain[i] and ou(i)]; return (round(100 * sum(1 for i in I if quoi(i)) / len(I), 1) if len(I) >= 100 else None), len(I)
    f, g, v, s = X["frein"], X["gaz"], X["vitesse_kmh"], X["volant"]; fr = lambda i: f[i] > 0.5 and v[i] > 90; so = lambda i: g[i] > 0.4 and v[i] < 220 and f[i] < 0.05; vi = lambda i: abs(s[i]) > 0.12 and f[i] < 0.1
    av = [(a + b) / 2 for a, b, _, _ in G]; ar = [(c + d) / 2 for _, _, c, d in G]; vs = sorted(v)
    tours = sorted({x for x in X["dernier_tour_ms"] if x > 0})
    return {"minutes_roulees": round(n * 0.05 / 60, 1), "tours": len(tours), "meilleur_ms": int(tours[0]) if tours else None, "pointe_kmh": round(vs[int(0.999 * (n - 1))], 1) if n else 0,
        "patinage": part(so, lambda i: pat[i] > 0.15)[0], "blocage_av": part(fr, lambda i: max(G[i][:2]) > 1.5)[0], "blocage_ar": part(fr, lambda i: max(G[i][2:]) > 1.5)[0],
        "sousvirage": part(vi, lambda i: av[i] > 1 and av[i] > 1.6 * ar[i])[0], "survirage": part(vi, lambda i: ar[i] > 1 and ar[i] > 1.2 * av[i])[0],
        "batterie_en_ligne_droite": round(sorted(b)[len(b) // 2], 2) if (b := [e for e, x in zip(X["ers_charge"], v) if x > 200]) and max(X["ers_charge"]) > 0 else None}
REMEDE = {"patinage": [("diff_sortie", -0.05), ("aileron_ar", 1)], "blocage_av": [("frein_av", -1)], "blocage_ar": [("frein_av", 1)], "survirage": [("aileron_ar", 1), ("aileron_av", -1)],
    "sousvirage": [("aileron_av", 1), ("aileron_ar", -1)], "pointe": [("aileron_ar", -1), ("aileron_av", -1)]}
RAISON = {"patinage": "Tes roues arrière patinent pendant %s %% de tes accélérations en sortie de virage : on les rend plus libres pour adoucir la poussée.",
    "blocage_av": "Tes roues avant glissent ou se bloquent pendant %s %% de tes gros freinages : on leur donne un peu moins de frein.", "blocage_ar": "Tes roues arrière glissent ou se bloquent pendant %s %% de tes gros freinages : on envoie plus de frein à l'avant.",
    "survirage": "L'arrière glisse plus que l'avant pendant %s %% du temps en virage : on le plaque plus au sol.", "sousvirage": "L'avant glisse tout droit pendant %s %% du temps en virage : on l'aide à tourner.",
    "pointe": "Tu roules %s km/h moins vite que l'IA en bout de ligne droite : on enlève un peu d'aileron."}
def conseiller(p, circuit=None, fabriquer_aussi=False):
    c = circuit or circuit_de(p); r = {"ok": False, "seance": os.path.basename(p), "circuit": c, "proposition": None, "pas_visible": PAS_VISIBLE}
    if not os.path.isfile(p): return {**r, "erreur": "séance introuvable"}
    if c not in NOMS or not tous(c): return {**r, "erreur": "circuit inconnu : ajoute --circuit <nom> (par exemple imola)"}
    m = mesurer_seance(p); r["mesures"] = m
    if m["tours"] < 2 or m["minutes_roulees"] < 3: return {**r, "ok": True, "phrase": "Pas assez de tours complets pour conseiller : roule au moins deux tours."}
    ia = charger("BIBLIOTHEQUE.json", {})["circuits"][c]["mesures"]["vitesse_maxi"]; m["pointe_ia_kmh"] = ia; m["pointe"] = round(max(0, ia - m["pointe_kmh"]), 1)
    ch = lister(c)["choisi"]; s = next(x for x in tous(c) if x["id"] == ch); base = lire_leviers(open(BASE, "rb").read()); v = {**base, **{x["levier"]: x["apres_v"] for x in s["change"]}}
    G = sorted(((m[k] or 0) / SEUILS[k], k) for k in SEUILS)[::-1]; r.update(ok=True, reglage_de_depart=ch, gravites={k: round(x, 2) for x, k in G})
    if m["batterie_en_ligne_droite"] is None: r["a_savoir"] = "La batterie n'est pas enregistrée dans cette séance : impossible de dire si la vitesse de pointe vient d'elle ou des ailerons."
    elif m["batterie_en_ligne_droite"] < 0.1: r["a_savoir"] = "La batterie est lue presque vide en ligne droite : la vitesse de pointe peut venir d'elle, pas des ailerons."
    for x, k in G:
        if x < 1: break
        if k == "pointe" and "a_savoir" in r: continue
        for lev, pas in REMEDE[k]:
            y = borne(lev, v[lev] + pas)
            if abs(y - v[lev]) < 1e-6: continue
            r["proposition"] = {"quoi": QUOI[lev][0], "avant": ecrit(lev, v[lev]), "apres": ecrit(lev, y), "effet": EFFET[lev][y > v[lev]], "levier": lev, "apres_v": y, "defaut": k}
            r["phrase"] = RAISON[k] % ("%g" % m[k]).replace(".", ","); break
        if r["proposition"]: break
    if not r["proposition"]: r["phrase"] = "Rien ne dépasse les seuils : garde ce réglage et travaille ta conduite."
    elif fabriquer_aussi: r["cree"] = _perso(c, s, base, {**v, lev: y}, r)
    return r
def _perso(c, s, base, v, r):
    P = charger("PERSO.json", {}); L = P.setdefault(c, []); ch = changements(base, v)
    for x in L:
        if x["change"] == ch: return x["id"]
    i = "perso_%d" % (len(L) + 1); q = r["proposition"]
    L.append({"id": i, "nom": "À toi n° %d" % (len(L) + 1), "phrase": "Né de ta séance, à partir de « %s ». %s" % (s["nom"], r["phrase"]), "jauges": jauges(v), "conseille": False, "change": ch,
        "source": "séance " + r["seance"], "statut": "a_essayer", "fichier": "setups/%s/%s.carsetup" % (c, i)})
    ecrire_json("PERSO.json", P); fabriquer([c]); return i

def main(a):
    o = [x for x in a if x.startswith("--")]; circ = a[a.index("--circuit") + 1] if "--circuit" in a else None
    b = [x for i, x in enumerate(a) if not x.startswith("--") and not (i and a[i - 1] == "--circuit")]; n = b[0] if b else ""
    F = {"bibliotheque": (0, bibliotheque), "fabriquer": (0, fabriquer), "lister": (1, lister), "choisir": (2, choisir), "imposer": (2, imposer), "liberer": (0, liberer), "noter": (3, noter),
        "poser": (1, lambda c: poser(c, "--a-blanc" in o, "--creer" in o)), "conseiller": (1, lambda p: conseiller(p, circ, "--fabriquer" in o))}
    inconnues = [x for x in o if x not in ("--a-blanc", "--creer", "--circuit", "--fabriquer")]
    if n not in F or len(b) - 1 != F[n][0] or inconnues: print(__doc__); return 2
    r = F[n][1](*b[1:]); print(json.dumps(r, ensure_ascii=False)); return 0 if r.get("ok") else 1
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    sys.exit(main(sys.argv[1:]))
