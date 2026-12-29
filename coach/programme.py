# -*- coding: utf-8 -*-
'LE PROGRAMME DE YADO, REFAIT TOUT SEUL APRÈS CHAQUE SÉANCE .'
import collections, json, math, os, re, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); L = os.path.join(A, "lanceur"); GARDE = os.path.join(A, "sauvegarde", "PROGRAMME.json"); VERSION = 1
for _d in (L, ICI):
    if _d not in sys.path: sys.path.insert(0, _d)
import entrainement as EN

TEMPS = (20, 40, 60)
NOMBRE = {20: 2, 40: 3, 60: 4}
CHARGE_MIN = 2
VIEUX_H = 4
ABSENT_J = 14
BANNI_J = 21; RATES = 2
RECENTS = 12
PART = .25
COUTE = .15
RAPIDE = 88; DEBUTANT = 8
VERIFIER_P, NEUF_P = 3, 5
VIRAGE_PART = .30
CONNU = 3
SEMAINE_J = 7
SANS_DUEL = ("nurburgring_24h", "nordschleife")

FAUTES = {
 "gaz_tard": {"dire": "Tu es à fond trop tard", "court": "À fond trop tard", "marco": "Une seule idée : à fond plus tôt.", "lecon": 5, "sujet": "gaz", "codes": ("gaz_tard", "gaz_absent", "gaz_hesitant", "relance_molle")},
 "corde_lente": {"dire": "Tu passes les virages trop lentement", "court": "Virages trop lents", "marco": "Une seule idée : garde de la vitesse au milieu du virage.", "lecon": None, "sujet": "vitesse", "codes": ("corde_lente",)},
 "frein_tot": {"dire": "Tu freines trop tôt", "court": "Freinage trop tôt", "marco": "Une seule idée : freine plus tard.", "lecon": 4, "sujet": "freinage", "codes": ("frein_tot", "leve_tot")},
 "frein_tard": {"dire": "Tu freines trop tard", "court": "Freinage trop tard", "marco": "Une seule idée : freine un peu plus tôt, et ressors plus vite.", "lecon": None, "sujet": "freinage", "codes": ("frein_tard", "corde_trop_vite", "frein_absent")},
 "patinage": {"dire": "Tes roues patinent à la sortie", "court": "Roues qui patinent", "marco": "Une seule idée : doucement sur les gaz, volant droit d'abord.", "lecon": None, "sujet": "gaz", "codes": ("patinage",)},
 "roue_libre": {"dire": "Tu restes un moment sans frein ni gaz", "court": "Ni frein ni gaz", "marco": "Une seule idée : jamais de trou entre le frein et les gaz.", "lecon": None, "sujet": "gaz", "codes": ("roue_libre",)},
 "blocage": {"dire": "Tu bloques les roues avant au freinage", "court": "Roues bloquées", "marco": "Une seule idée : appuie fort, puis relâche doucement.", "lecon": None, "sujet": "freinage", "codes": ()},
 "rapport_tard": {"dire": "Tu montes tes rapports trop tard", "court": "Rapports trop tard", "marco": "Une seule idée : monte le rapport au bip.", "lecon": 2, "sujet": "rapports", "lignes": True, "codes": ()},
 "drs": {"dire": "Tu ouvres le DRS trop tard, ou jamais", "court": "DRS oublié", "marco": "Une seule idée : le DRS dès les deux bips.", "lecon": 1, "sujet": None, "lignes": True, "codes": ()}}
CONTRAIRE = {"frein_tot": "frein_tard", "frein_tard": "frein_tot", "gaz_tard": "patinage"}
RANGS = {1: "un", 2: "deux", 3: "trois", 4: "quatre"}
MARCO = {"reprise": "Content de te revoir. On reprend en douceur.", "debut": "On prend tes repères, tranquille.", "verif": "Tu avais réglé ça. On vérifie que ça tient.", "neuf": "Un circuit neuf, pour changer.", "chrono": "Tu roules fort. On cherche les derniers dixièmes.", "plaisir": "Et maintenant, on s'amuse.", "baisse": "On y retourne, et je baisse un peu la barre."}
def bout_etape(n): return "Ton programme, étape %s." % RANGS[n]
def phrases():
    """Tous les bouts à fabriquer d'avance pour la voix de Marco, sans doublon. « Je veux 85. » : les buts vont de 5 en 5."""
    X = [bout_etape(n) for n in RANGS] + [f["marco"] for f in FAUTES.values()] + [b for t in MARCO.values() for b in re.split(r"(?<=\.) ", t)] + [f % n for n in range(40, 100, 5) for f in ("Je veux %d.", "Je veux %d de moyenne.")]
    vu = set(); return [x for x in X if not (x in vu or vu.add(x))]

def virg(x, n=1): return ("%.*f" % (n, x)).replace(".", ",")
def milieu(l): l = sorted(x for x in l if x is not None); return l[(len(l) - 1) // 2] if l else None
def epoque(t):
    try: return time.mktime(time.strptime(str(t)[:19], "%Y-%m-%d %H:%M:%S"))
    except ValueError: return None
def debut_seance(s):
    try: return time.mktime(time.strptime(str(s).split("#")[0], "%Y%m%d_%H%M%S"))
    except ValueError: return None
def bas(t): return t[0].lower() + t[1:]

def lire_monde(maintenant=None):
    """Chaque morceau absent reste vide : le programme se fait avec ce qu'il y a."""
    import lecons as LE
    M = {"maintenant": maintenant or time.time(), "T": EN.lignes("TOURS.jsonl"), "V": EN.lignes("VIRAGES.jsonl"), "L": EN.lignes("LIGNES.jsonl"), "E": LE.carnet(), "R": EN.lire(os.path.join(A, "analyseur", "RAPPORT.json"), {}) or {}, "chronos": {}, "duels": [], "garde": EN.lire(GARDE, {}) or {}}
    for n in ("T", "V", "L"):
        for x in M[n]: x["circuit"] = EN.id_circuit(x["circuit"])
    try: import chronos_virages; M["chronos"] = chronos_virages.etat()["circuits"]
    except Exception as e: print("programme : chronos :", repr(e), file=sys.stderr)
    try: import duels; M["duels"] = duels.etat()["duels"]
    except Exception as e: print("programme : duels :", repr(e), file=sys.stderr)
    M["prets"] = [c for c in EN.NOMS if os.path.exists(os.path.join(L, "modeles", EN.modele(c))) and os.path.exists(os.path.join(EN.CI, c, "IDEAL_VIRAGES.json"))]
    M["modes"] = [g for g in ("decouverte", "qualif") if existe(g)]; return M
def existe(genre):
    """Ce genre est-il vraiment dans lanceur\\entrainement.py ? On lui demande son titre."""
    try: return bool(EN.titre(EN.verifier({"circuit": "imola", "genre": genre})))
    except Exception: return False
def soirees(T):
    """Ses moments de jeu : [(début, fin)], coupés dès qu'il s'arrête trois quarts d'heure."""
    S = collections.OrderedDict(); out = []
    for t in T: S.setdefault(str(t["seance"]).split("#")[0], []).append(t)
    for s in sorted(S):
        a = debut_seance(s)
        if a is None: continue
        b = max([a + sum((t.get("temps_ms") or 0) for t in S[s]) / 1000] + [e for e in (epoque(t.get("heure")) for t in S[s]) if e])
        if out and a - out[-1][1] < 2700: out[-1][1] = max(b, out[-1][1])
        else: out.append([a, b])
    return out
def temps_habituel(T):
    """20, 40 ou 60 : la moyenne de ses six derniers vrais moments de jeu (il joue une heure ou vingt minutes) ; trois minutes ne sont pas une soirée. Sans rien : 20."""
    l = [(b - a) / 60 for a, b in soirees(T) if b - a >= 900][-6:]; return min(TEMPS, key=lambda x: abs(x - sum(l) / len(l))) if l else TEMPS[0]
def derniere_fois(M): return max([x for x in [epoque(t.get("heure")) for t in M["T"]] + [epoque(e.get("heure")) for e in M["E"]] if x], default=None)

def tours_par_seance(l): d = collections.defaultdict(set); [d[x["seance"]].add(x["tour"]) for x in l]; return d
def couts_virages(V, garde=None):
    """D'après ses derniers passages (les 4 dernières séances) : {faute: secondes par tour}. Le temps perdu dans un virage se partage entre ses reproches, du plus grave au plus léger. Rend aussi la part des passages touchés."""
    S = []; [S.append(v["seance"]) for v in V if v["seance"] not in S]; W = [v for v in V if v["seance"] in S[-4:]]; n = sum(len(x) for x in tours_par_seance(W).values()); C = collections.Counter(); F = collections.Counter()
    for v in W:
        for f, s in partage(v).items(): C[f] += s; F[f] += 1
    return ({f: c / n for f, c in C.items()}, {f: k / len(W) for f, k in F.items()}) if n else ({}, {})
def partage(v):
    """Un passage : {faute: secondes}. 100 moins la note du reproche = sa gravité."""
    e = (v.get("chrono") or {}).get("ecart"); G = collections.Counter(); D = {c: f for f, x in FAUTES.items() for c in x["codes"]}
    for r in v.get("reproches") or []: G[D.get(r["code"], "autre")] += max(1, 100 - (r.get("note") if r.get("note") is not None else 50))
    s = sum(G.values()); return {f: max(0.0, e or 0.0) * g / s for f, g in G.items() if f != "autre"} if s else {}
def cout_lignes(l):
    """Le DRS, sur ses derniers tours où il était permis : (secondes par tour, part du temps permis où l'aile était ouverte). Une course en duel (DRS interdit) ne compte pas."""
    g = collections.OrderedDict()
    for x in l: g.setdefault((x["seance"], x["tour"]), []).append(x)
    P = [t for t in g.values() if sum(x.get("drs_permis_s") or 0 for x in t) >= 3][-8:]
    if len(P) < 3: return 0.0, None
    return sum(sum(x.get("perdu_drs_s") or 0 for x in t) for t in P) / len(P), sum(x.get("drs_ouvert_s") or 0 for t in P for x in t) / sum(x.get("drs_permis_s") or 0 for t in P for x in t)
def chantiers(M):
    """Ses fautes, de la plus chère à la moins chère : [{"faute", "cout_s", "regle", "source"}]. L'analyse d'abord (elle voit la sortie et la ligne droite) ; ce qu'elle ne sait pas compter vient des virages et des lignes droites."""
    H = {h["faute"]: h for h in (M["R"].get("habitudes") or []) if h.get("faute") in FAUTES}; C, F = couts_virages(M["V"]); out = []
    for f, h in H.items(): out.append({"faute": f, "cout_s": h.get("cout_s") or 0.0, "regle": bool(h.get("regle")), "source": "analyse"})
    for f, c in C.items():
        if f not in H and F[f] >= .2: out.append({"faute": f, "cout_s": round(c, 2), "regle": False, "source": "virages"})
    c, part = cout_lignes(M["L"])
    if part is not None: out.append({"faute": "drs", "cout_s": round(c, 2), "regle": False, "source": "lignes"})
    out.sort(key=lambda x: -x["cout_s"]); P = {x["faute"]: x for x in out}
    for f, g in CONTRAIRE.items():
        if f in P and g in P and f in F and g in F and F[g] >= .35 and (F[g] > F[f] or f == "gaz_tard"): out = [x for x in out if x["faute"] != f]
    return out

def tours_de(M, c): return [t for t in M["T"] if t["circuit"] == c and t.get("complet", True)]
def connus(M): return [c for c in M["prets"] if len(tours_de(M, c)) >= CONNU]
def pertes(M, faute, c):
    """{virage: secondes} perdues par cette faute sur ce circuit : la relance du chronomètre pour les gaz, sinon le partage des reproches de ses 5 derniers passages."""
    if faute == "gaz_tard" and c in M["chronos"]: return {v["virage"]: max(0.0, v["relance_ecart"] or 0.0) for v in M["chronos"][c]["virages"]}
    d = collections.defaultdict(list); [d[v["virage"]].append(v) for v in M["V"] if v["circuit"] == c]; return {n: sum(partage(v).get(faute, 0.0) for v in l[-5:]) / len(l[-5:]) for n, l in d.items()}
def circuits_pour(M, faute, H, pris):
    """Les circuits où cette faute se travaille, le meilleur d'abord. On varie : un circuit déjà dans ce programme, ou dans les deux derniers, passe après."""
    recents = [[e.get("circuit") for e in p.get("etapes", []) if e.get("role") != "plaisir"] for p in H[-2:]]; out = []
    for c in connus(M):
        if c in SANS_DUEL: continue
        s = sum(pertes(M, faute, c).values()) if not FAUTES[faute].get("lignes") else 1.0
        s *= min(1.0, math.sqrt(len(tours_de(M, c)) / 10)) * (.25 if c in pris else 1) * math.prod(.55 for l in recents if c in l); out.append((round(s, 3), c))
    return [c for s, c in sorted(out, key=lambda x: (-x[0], x[1])) if s > 0]
def cle(q): return "|".join(str(q.get(k) or "") for k in ("circuit", "genre", "virage", "sujet", "lecon", "duel"))
def passe(H, k):
    """Ce qu'a donné cette étape avant, du plus ancien au plus récent : [(réussie, but, quand)]."""
    return [(e["etat"] == "reussie", e.get("vise"), p.get("fini") or p.get("ecrit") or 0) for p in H for e in p.get("etapes", []) if e.get("cle") == k and e.get("etat") in ("reussie", "ratee")]
def rates(H, k): n = 0; l = passe(H, k); [n := n + 1 if not ok else 0 for ok, _, _ in l]; return n, (l[-1][2] if l else 0), (l[-1][1] if l else None)
def bannie(M, H, q): n, quand, _ = rates(H, cle(q)); return n >= RATES and M["maintenant"] - quand < BANNI_J * 86400

def notes(M, q): return EN.valeurs(dict(q, _lignes=M["L"]) if q["genre"] == "lignes" else q, M["V"], M["T"])
def but(l, tenir=False, baisse=None):
    """tenir : ce qu'il fait déjà une fois sur deux. Sinon le premier multiple de 5 qu'il n'atteint qu'une fois sur quatre au plus. baisse : le but manqué la dernière fois : on descend de 5, sans tomber sous ce qu'il fait d'habitude."""
    l = [x for x in l if x is not None][-RECENTS:]
    if not l: return None
    m = max(40, int(milieu(l) // 5 * 5))
    if tenir: return min(95, m)
    n = next((n for n in range(40, 100, 5) if sum(x >= n for x in l) <= PART * len(l)), 95); return max(m, min(n, baisse - 5)) if baisse else n
def but_ailleurs(M, q):
    """Pas encore de note ici : ce qu'il fait d'habitude ailleurs dans le même exercice, arrondi en dessous. Rien nulle part : 60 [C]."""
    l = [milieu(notes(M, dict(q, circuit=c, virage=None)) [-RECENTS:]) for c in connus(M) if c != q["circuit"]] if q["genre"] != "virage" else [t.get("note") for t in M["T"][-10:]]; m = milieu(l); return 60 if m is None else max(40, min(90, int(m // 5 * 5)))
def bouge(M, H, q, tenir=False):
    """(le but, sa note d'habitude ici, vrai si on a baissé la barre)."""
    v = notes(M, q); n, _, b = rates(H, cle(q)); return (but(v, tenir, b if n else None) or but_ailleurs(M, q)), milieu(v[-RECENTS:]), n > 0

def etape(M, H, role, q, minutes, raison, marco, faute=None, tenir=False):
    """Une étape complète, ou None si elle a déjà été ratée deux fois de suite ou si le lanceur n'en veut pas."""
    if bannie(M, H, q): return None
    base = {"role": role, "faute": faute, "genre": q["genre"], "circuit": q.get("circuit"), "lieu": EN.NOMS.get(q.get("circuit"), ""), "minutes": minutes, "raison": raison, "marco": marco, "cle": cle(q), "etat": "a_faire", "essais": 0, "mieux": None}
    if q["genre"] == "duel": d = q["_d"]; return {**base, "demande": {"genre": "duel", "duel": q["duel"]}, "titre": "Duel : " + d["adversaire"], "but": "Finir devant, en %d tours" % d["tours"], "vise": None, "avant": None}
    if q["genre"] == "aventure": return {**base, "demande": {"genre": "aventure"}, "titre": "Ton aventure", "lieu": "", "but": "La suite de ta saison", "vise": None, "avant": None}
    try: d = EN.verifier(dict(q, minutes=max(5, minutes))); t = EN.titre(d)
    except Exception: return None
    if q["genre"] == "lecon": return {**base, "demande": d, "titre": t, "but": "Trois réussites de suite", "vise": 3, "avant": None}
    if q["genre"] in ("decouverte", "qualif"):
        o = EN.objectif(d, M["V"], M["T"]); return {**base, "demande": d, "titre": t, "but": o["objectif"], "vise": o["vise"], "avant": o.get("mieux_avant")}
    n, m, baisse = bouge(M, H, q, tenir); de = {"virage": "un passage noté %d", "sujet": "un tour noté %d", "lignes": "un tour noté %d", "libre": "un tour valide noté %d"}[q["genre"]] % n
    return {**base, "demande": d, "titre": t, "but": de[0].upper() + de[1:], "vise": n, "avant": m, "marco": MARCO["baisse"] if baisse and role != "verif" else marco, "baisse": baisse}
def lecon_due(M, H, faute):
    """Sa leçon à l'école : une seule fois apprise, plus jamais donnée."""
    import lecons as LE; n = FAUTES[faute]["lecon"]
    if any(e.get("cle") == cle({"circuit": LE.CIRCUIT, "genre": "lecon", "lecon": n}) and e.get("etat") == "reussie" for p in H for e in p.get("etapes", [])): return None
    return n if n and LE.meilleure_serie([e for e in M["E"] if e.get("lecon") == n]) < LE.SUITE else None
def lecon(M, H, faute, minutes, dire=None):
    n = lecon_due(M, H, faute); import lecons as LE
    return etape(M, H, "geste", {"circuit": LE.CIRCUIT, "genre": "lecon", "lecon": n}, minutes, dire or "%s. À l'école, on n'apprend que ça." % FAUTES[faute]["dire"], FAUTES[faute]["marco"], faute) if n else None
def terrain(M, H, faute, minutes, pris, tete=False, ailleurs=True):
    """La même faute sur un vrai circuit : le virage qui coûte le plus s'il pèse lourd, sinon le sujet sur tout le tour. ailleurs : jamais un circuit déjà dans ce programme."""
    f = FAUTES[faute]; dire = f["dire"] + (" : c'est ce qui te coûte le plus." if tete else ".")
    for c in circuits_pour(M, faute, H, pris):
        if ailleurs and c in pris: continue
        P = sorted(((s, v) for v, s in pertes(M, faute, c).items() if s > 0), reverse=True); tot = sum(s for s, _ in P); Q = []
        if f.get("lignes"): Q.append(({"circuit": c, "genre": "lignes"}, dire))
        elif P and P[0][0] >= VIRAGE_PART * tot and P[0][0] >= .3: Q.append(({"circuit": c, "genre": "virage", "virage": P[0][1]}, "%s. Ici, ça te coûte %s s par tour." % (f["dire"], virg(P[0][0]))))
        if f["sujet"]: Q.append(({"circuit": c, "genre": "sujet", "sujet": f["sujet"]}, dire))
        for q, r in Q:
            e = etape(M, H, "terrain", q, minutes, r, f["marco"], faute)
            if e: return e
    return None
def a_verifier(M, H, C):
    """Une ancienne faute réglée, pas vérifiée depuis longtemps : dite « réglée » par l'analyse, ou travaillée ici et tombée sous 0,15 s par tour."""
    if any(e.get("role") == "verif" for p in H[-VERIFIER_P + 1:] for e in p.get("etapes", [])): return None
    cout = {x["faute"]: x for x in C}; faits = {e.get("faute") for p in H for e in p.get("etapes", []) if e.get("role") in ("geste", "terrain") and e.get("etat") == "reussie"}
    L_ = [x["faute"] for x in C if x["regle"]] + [f for f in faits if f in cout and cout[f]["cout_s"] < COUTE and not cout[f]["regle"]]; vu = lambda f: max([p.get("ecrit") or 0 for p in H for e in p.get("etapes", []) if e.get("role") == "verif" and e.get("faute") == f], default=0)
    return min(L_, key=vu) if L_ else None
def verif(M, H, faute, minutes, pris):
    for c in [c for c in connus(M) if c not in pris and c not in SANS_DUEL] or connus(M):
        f = FAUTES[faute]; q = {"circuit": c, "genre": "sujet", "sujet": f["sujet"]} if f["sujet"] else {"circuit": c, "genre": "lignes"}
        if not notes(M, q): continue
        e = etape(M, H, "verif", q, minutes, "« %s » : c'était réglé. On regarde si ça tient." % f["court"], MARCO["verif"], faute, tenir=True)
        if e: return e
    return None
FACILES = ("red_bull_ring", "monza", "brands_hatch", "spa", "imola", "suzuka", "watkins_glen", "austin", "fuji", "donington", "laguna_seca", "road_atlanta", "paul_ricard", "nurburgring_gp", "oulton_park", "kyalami", "sebring", "mount_panorama")
def neuf(M, H, minutes, pris=(), raison="Tu n'as jamais roulé ici. On apprend le circuit.", role="neuf"):
    for c in [c for c in FACILES if c in M["prets"] and c not in connus(M) and c not in pris]:
        e = etape(M, H, role, {"circuit": c, "genre": "decouverte" if "decouverte" in M["modes"] else "libre"}, minutes, raison, MARCO["neuf"])
        if e: return e
    return None
def plaisir(M, H, pris):
    """Un duel à sa taille ou l'aventure, à tour de rôle. À sa taille : le palier ouvert le plus haut qui ne dépasse pas sa note habituelle ici ; perdu deux fois, on descend d'un palier."""
    avant = [e for p in H for e in p.get("etapes", []) if e.get("role") == "plaisir"]; D = [d for d in M["duels"] if not d["gagne"] and d["circuit"] not in SANS_DUEL]; choix = []
    for c in sorted({d["circuit"] for d in D}):
        m = milieu([t.get("note") for t in M["T"] if t["circuit"] == c and t.get("valide")][-10:]) or 0; l = sorted((d for d in D if d["circuit"] == c and d["palier"] <= max(m, 50)), key=lambda d: -d["palier"]) or sorted((d for d in D if d["circuit"] == c), key=lambda d: d["palier"])[:1]
        l = [d for d in l if (d.get("essais") or 0) < 2] or l[-1:]; choix.append((c in pris, sum(1 for e in avant[-3:] if e.get("circuit") == c), -l[0]["palier"], c, l[0]))
    veut_duel = not (avant and avant[-1]["genre"] == "duel" and avant[-1].get("etat") != "a_faire")
    if choix and veut_duel:
        d = min(choix, key=lambda x: x[:4])[4]; e = etape(M, H, "plaisir", {"genre": "duel", "duel": d["id"], "circuit": d["circuit"], "_d": d}, max(5, int(math.ceil((d.get("minutes") or 5) + 1))), "Assez travaillé. Un adversaire à ta taille t'attend.", MARCO["plaisir"])
        if e: return e
    return etape(M, H, "plaisir", {"genre": "aventure"}, 10, "Assez travaillé. Ta saison t'attend.", MARCO["plaisir"])

def profil(M):
    n = milieu([t["note"] for t in M["T"] if t.get("valide") and t.get("note") is not None][-10:]); d = derniere_fois(M)
    if d and M["maintenant"] - d > ABSENT_J * 86400: return "retour"
    if sum(t.get("note") is not None for t in M["T"]) < DEBUTANT: return "debutant"
    return "rapide" if n >= RAPIDE else "normal"
def durees(n, dispo, fin):
    """Les minutes de chaque étape de travail : ce qui reste après le plaisir et les chargements, par morceaux de 5, 10, 15 ou 20."""
    reste = max(5 * n, dispo - n * CHARGE_MIN - CHARGE_MIN - fin); m = min(20, max(5, int(reste / n // 5 * 5))); l = [m] * n; k = n - 1
    while sum(l) + 5 <= reste and k >= 0: l[k] = min(20, l[k] + 5); k -= 1
    return l
def construire(M, minutes=None):
    """Le programme : {"etapes", "profil", "chantiers", ...}. Pur calcul."""
    import lecons as LE
    ch = M["garde"].get("temps_choisi") or {}; dispo = minutes if minutes in TEMPS else ch["min"] if ch.get("min") in TEMPS and M["maintenant"] - ch["le"] < ABSENT_J * 86400 else temps_habituel(M["T"]); H = M["garde"].get("historique", []); C = chantiers(M); vifs = [x["faute"] for x in C if not x["regle"] and x["cout_s"] >= COUTE]; pr = profil(M); N = NOMBRE[dispo]; E = []; pris = []
    jeu = plaisir(M, H, []); D = durees(N - 1, dispo, jeu["minutes"] if jeu else 0); derniers = [{e.get("role") for e in p.get("etapes", [])} for p in H]
    def mettre(e):
        if e and len(E) < N - 1 and e["cle"] not in [x["cle"] for x in E]: E.append(e); pris.append(e["circuit"]); return True
        return False
    d = lambda: D[min(len(E), len(D) - 1)]
    if pr == "retour":
        k = collections.Counter(t["circuit"] for t in M["T"] if t.get("complet", True) and t["circuit"] in M["prets"]).most_common(1)
        if k: mettre(etape(M, H, "reprise", {"circuit": k[0][0], "genre": "libre"}, d(), "Ça fait longtemps. On reprend sur le circuit que tu connais le mieux.", MARCO["reprise"], tenir=True))
    if pr == "debutant":
        q = {"circuit": LE.CIRCUIT, "genre": "decouverte" if "decouverte" in M["modes"] and len(tours_de(M, LE.CIRCUIT)) < CONNU else "libre"}; mettre(etape(M, H, "debut", q, d(), "On commence ici : le circuit est court, tu le connaîtras vite.", MARCO["debut"]))
        for n in [l["n"] for l in LE.LECONS if LE.meilleure_serie([e for e in M["E"] if e.get("lecon") == l["n"]]) < LE.SUITE]: mettre(etape(M, H, "geste", {"circuit": LE.CIRCUIT, "genre": "lecon", "lecon": n}, d(), "Un geste à la fois : %s." % bas(LE.PAR_N[n]["court"]), MARCO["debut"]))
    if pr == "rapide": mettre(etape(M, H, "chrono", {"circuit": min(connus(M), key=lambda c: (c in {e.get("circuit") for p in H[-2:] for e in p.get("etapes", [])}, -len(tours_de(M, c)))), "genre": "qualif"}, d(), "Tu roules fort. Un tour rapide, et je me tais jusqu'à la ligne.", MARCO["chrono"])) if "qualif" in M["modes"] else None
    if pr != "debutant":
        tete = vifs[:1]; ecole_ok = pr == "normal" and (dispo == 60 or not any(e.get("role") == "geste" for p in H[-1:] for e in p.get("etapes", [])))
        appris = ecole_ok and tete and mettre(lecon(M, H, tete[0], d()))
        for f in tete: mettre(terrain(M, H, f, d(), pris, tete=True))
        if ecole_ok and not appris:
            for f in vifs[1:]:
                if mettre(lecon(M, H, f, d())): break
        k = len(H); v = a_verifier(M, H, C)
        if v and k and dispo > 20: mettre(verif(M, H, v, d(), pris))
        if dispo > 20 and (pr == "rapide" or k >= NEUF_P - 1) and not any("neuf" in r for r in derniers[-NEUF_P + 1:]): mettre(neuf(M, H, d(), pris))
        def completer(ailleurs):
            for f in vifs[1:] + tete: mettre(terrain(M, H, f, d(), pris, ailleurs=ailleurs))
        completer(True)
        if v: mettre(verif(M, H, v, d(), pris))
        for c in connus(M):
            if c not in pris and c not in SANS_DUEL: mettre(etape(M, H, "chrono", {"circuit": c, "genre": "libre"}, d(), "Un tour propre, du début à la fin.", MARCO["chrono"] if pr == "rapide" else MARCO["debut"]))
        if len(connus(M)) < 3: completer(False)
        for _ in range(N): mettre(neuf(M, H, d(), pris))
        completer(False)
    j = plaisir(M, H, pris); E += [j] if j else []
    for i, e in enumerate(E, 1): e["n"] = i
    return {"version": VERSION, "id": time.strftime("%Y%m%d_%H%M%S", time.localtime(M["maintenant"])), "ecrit": round(M["maintenant"]), "minutes": dispo, "total": sum(e["minutes"] for e in E) + CHARGE_MIN * len(E), "profil": pr, "chantiers": C, "etapes": E}

MINI = {"virage": 3, "sujet": 2, "lignes": 2, "libre": 2, "troncon": 2, "lecon": 3, "qualif": 2, "decouverte": 3}
FINIES = ("reussie", "ratee", "faite")
def lancees(P): return [e for e in P.get("etapes", []) if e.get("lancee")]
def finie(P): return bool(P.get("etapes")) and all(e["etat"] in FINIES for e in P["etapes"])
def actuelle(P): return next((e for e in P.get("etapes", []) if e["etat"] not in FINIES), None)
def noter(e, b):
    """Pendant la partie, entrainement.py (guetter) apporte le bilan de l'exercice en cours : l'étape du programme avance avec lui."""
    pr = (e.get("demande") or {}).get("programme"); g = EN.lire(GARDE, {}) or {}; P = g.get("programme") or {}
    if not pr or P.get("id") != pr.get("id"): return False
    x = next((x for x in P["etapes"] if x["n"] == pr.get("n")), None)
    if not x or x["etat"] == "reussie": return False
    y = juger(x["genre"], b)
    if y["essais"] == 0 and x["etat"] in FINIES: return False
    if y["mieux"] is None: y["mieux"] = x.get("mieux")
    x.update(y); P["vu"] = round(time.time()); ecrire(g); return True
def juger(genre, b):
    n = b.get("tours") or 0; ok = bool(b.get("atteint")); assez = n >= MINI.get(genre, 2)
    return {"etat": "reussie" if ok else "en_cours" if not assez else "faite" if genre == "decouverte" else "ratee", "essais": n, "mieux": b.get("mieux")}
def suivre_plaisir(P, M):
    """Un duel ou l'aventure : le jeu ne passe pas par l'exercice. Un duel de plus dans DUELS.json, ou des tours roulés depuis le départ."""
    for e in P.get("etapes", []):
        if e["role"] != "plaisir" or not e.get("lancee") or e["etat"] in FINIES: continue
        d = next((d for d in M["duels"] if d["id"] == e["demande"].get("duel")), None)
        if d and (d.get("essais") or 0) > (e.get("essais_avant") or 0): e.update(etat="reussie" if d["gagne"] else "faite", essais=1)
        elif e["genre"] == "aventure" and any((epoque(t.get("heure")) or 0) > e["lancee"] for t in M["T"]): e.update(etat="faite", essais=1)
def ranger(g, P, quand):
    """Le programme fini ou laissé part dans l'historique : seulement ce qui sert à choisir la suite."""
    if not P or not lancees(P): return
    P = dict(P, fini=round(quand)); P.pop("chantiers", None); P["etapes"] = [{k: e.get(k) for k in ("n", "role", "faute", "genre", "circuit", "cle", "titre", "lieu", "vise", "mieux", "essais", "etat")} for e in P["etapes"] if e.get("lancee")]; g["historique"] = (g.get("historique") or [])[-59:] + [P]
def a_refaire(P, M, minutes=None):
    """Faut-il un programme neuf ?"""
    if not P or P.get("version") != VERSION or not P.get("etapes"): return True
    if finie(P) or (minutes in TEMPS and minutes != P["minutes"]): return True
    d = derniere_fois(M); der = max([e["lancee"] for e in lancees(P)] + [P.get("vu") or 0, d or 0]) if lancees(P) else None
    return M["maintenant"] - der > VIEUX_H * 3600 if der else M["maintenant"] - P["ecrit"] > 20 * 3600 or bool(d and d > P["ecrit"]) or (M["R"].get("ecrit_le") or "") > time.strftime("%Y-%m-%d %H:%M", time.localtime(P["ecrit"]))
def a_jour(M, minutes=None):
    g = M["garde"]; P = g.get("programme"); neuf_ = False
    if P: suivre_plaisir(P, M)
    if a_refaire(P, M, minutes): ranger(g, P, M["maintenant"]); g["programme"] = P = construire(M, minutes); neuf_ = True
    elif lancees(P):
        for e in P["etapes"]:
            if e["etat"] == "a_faire" and not e.get("lancee") and e["genre"] in ("virage", "sujet", "lignes", "libre"):
                q = {k: e["demande"].get(k) for k in ("circuit", "genre", "virage", "sujet")}; n, m, _ = bouge(M, g.get("historique", []), q, e["role"] in ("verif", "reprise"))
                if n != e["vise"]: e["but"] = e["but"].replace(str(e["vise"]), str(n)); e["vise"] = n
                e["avant"] = m
    return g, P, neuf_
def ecrire(g): EN.ecrire(GARDE, g)

def courbe(R, maintenant=None):
    """Pour la faute la plus chère du premier jour encore suivie : un point par jour, chaque point = la moyenne des 4 dernières séances, comme sur la page Analyse. Vide avant une semaine."""
    S = {s["seance"]: s["le"] for s in R.get("seances") or []}; J = sorted({l[:10] for l in S.values()})
    if not J: return {"pret": False, "dans_j": None}
    jour = lambda x: time.mktime(time.strptime(x, "%Y-%m-%d")); ecart = round((jour(J[-1]) - jour(J[0])) / 86400); X = []
    if ecart < SEMAINE_J: return {"pret": False, "dans_j": max(0, SEMAINE_J - round(((maintenant or time.time()) - jour(J[0])) // 86400))}
    for h in R.get("habitudes") or []:
        c = h.get("cout_par_seance") or {}; O = sorted((s for s in S if s in c), key=lambda s: S[s]); pts = []
        for j in J:
            k = [c[s] for s in O if S[s][:10] <= j][-4:]
            if k: pts.append([j, round(sum(k) / len(k), 2)])
        if len(pts) >= 2 and h["faute"] in FAUTES: X.append({"faute": h["faute"], "nom": FAUTES[h["faute"]]["court"], "points": pts, "avant": pts[0][1], "apres": pts[-1][1]})
    if not X: return {"pret": False, "dans_j": None}
    X.sort(key=lambda x: -x["avant"]); x = X[0]; ph = "%s : toujours %s s par tour." % (x["nom"], virg(x["apres"])) if abs(x["avant"] - x["apres"]) < .15 else "%s : %s s par tour, puis %s." % (x["nom"], virg(x["avant"]), virg(x["apres"])); return {"pret": True, "courbes": X[:3], "phrase": ph}

def dernier(g):
    H = g.get("historique") or []
    if not H: return None
    p = H[-1]; E = p["etapes"]; return {"faites": sum(e["etat"] in FINIES for e in E), "reussies": sum(e["etat"] == "reussie" for e in E), "ratees": [e["titre"] for e in E if e["etat"] == "ratee"], "le": p.get("fini")}
def etat(minutes=None, maintenant=None):
    M = lire_monde(maintenant); av = json.dumps(M["garde"], sort_keys=True)
    if minutes in TEMPS: M["garde"]["temps_choisi"] = {"min": minutes, "le": round(M["maintenant"])}
    g, P, _ = a_jour(M, minutes)
    if json.dumps(g, sort_keys=True) != av: ecrire(g)
    x = actuelle(P); return {"ok": True, "id": P["id"], "minutes": P["minutes"], "temps": list(TEMPS), "total": P["total"], "etapes": P["etapes"], "ici": x["n"] if x else None, "commence": bool(lancees(P)), "dernier": dernier(g), "courbe": courbe(M["R"], M["maintenant"])}
def lancer(n, essai=False):
    """Prépare l'étape : la séance est écrite, rien n'est lancé. Rend le jeu caché qu'APXGP doit ouvrir, ou la page à montrer."""
    g = EN.lire(GARDE, {}) or {}; P = g.get("programme") or {}; e = next((e for e in P.get("etapes", []) if e["n"] == int(n)), None)
    if not e: return {"ok": False, "texte": "Ce programme a changé. Regarde le nouveau."}
    if e["genre"] == "duel":
        import duels
        r = {"ok": True} if essai else duels.preparer(e["demande"]["duel"])
        if not r.get("ok"): return {"ok": False, "texte": r.get("message") or "Le duel n'est pas prêt."}
        e["essais_avant"] = ((EN.lire(duels.GARDE, {}) or {}).get(e["demande"]["duel"]) or {}).get("essais", 0); d = EN.lire(duels.COURS, None)
        if d and not essai: EN.ecrire(duels.COURS, dict(d, accroche="%s %s %s" % (bout_etape(e["n"]), e["marco"], d["accroche"])))
        out = {"ok": True, "jeu_id": "ac_evo_duel", "nom": e["titre"]}
    elif e["genre"] == "aventure": out = {"ok": True, "page": "histoire", "nom": e["titre"]}
    else:
        r = {"ok": True} if essai else EN.preparer(dict(e["demande"], programme={"id": P["id"], "n": e["n"], "but": e["vise"], "dire": "%s %s" % (bout_etape(e["n"]), e["marco"])}))
        if not r.get("ok"): return r
        out = {"ok": True, "jeu_id": "ac_evo_entrainement", "nom": "Programme · " + (e["lieu"] or e["titre"])}
    e["lancee"] = round(time.time()); e["etat"] = "en_cours" if e["etat"] == "a_faire" else e["etat"]; ecrire(g); return out
def marquer(q, o, pr):
    """Pour entrainement.preparer : la marque du programme reste sur la demande, et son but remplace le palier habituel."""
    if not pr: return q, o
    q["programme"] = pr
    if pr.get("but") and q["genre"] in ("virage", "sujet", "lignes", "libre"): n = pr["but"]; o = {**o, "objectif": EN.dit(q) % n, "vise": n, "palier": next((p for p, x in reversed(EN.PALIERS) if n >= x), "bronze")}
    return q, o
def accroche(q, texte): return "%s %s" % (q["programme"]["dire"], texte) if (q.get("programme") or {}).get("dire") else texte
def suivante(q, r):
    """Fin d'une étape, dans le jeu : « Marco te propose » la suivante du programme. {"genre", "titre", "raison", "demande"} ; None : pas une étape du programme ; {} : c'était la dernière, ou la suite se choisit dans APXGP."""
    pr = q.get("programme"); P = (EN.lire(GARDE, {}) or {}).get("programme") or {}
    if not pr or P.get("id") != pr.get("id"): return None
    e = next((e for e in P["etapes"] if e["n"] > pr["n"] and e["etat"] not in FINIES), None)
    if not e or e["genre"] == "aventure": return {}
    return {"n": e["n"], "genre": e["genre"], "titre": "%s, %s" % (e["titre"], e["lieu"]), "raison": e["raison"]}
def dire(P):
    out = ["%d minutes, profil %s" % (P["minutes"], P["profil"])] + ["  faute %-13s %.2f s par tour%s (%s)" % (c["faute"], c["cout_s"], ", réglée" if c["regle"] else "", c["source"]) for c in P.get("chantiers", [])]
    return "\n".join(out + ["%d. [%s] %s · %s · %d min · %s (d'habitude : %s) · %s\n   Marco : %s %s" % (e["n"], e["role"], e["titre"], e["lieu"], e["minutes"], e["but"], e["avant"], e["raison"], bout_etape(e["n"]), e["marco"]) for e in P["etapes"]])
def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    a = sys.argv[1:] or ["voir"]
    try:
        if a[0] == "voir": M = lire_monde(); print(dire(construire(M, int(a[1]) if len(a) > 1 else None))); return 0
        if a[0] == "phrases": print("\n".join(phrases())); return 0
        r = etat(int(a[1]) if len(a) > 1 and a[1].isdigit() and int(a[1]) else None) if a[0] in ("etat", "refaire") else lancer(a[1]) if a[0] == "lancer" else {"ok": False, "texte": "Commande inconnue."}
    except Exception as x: r = {"ok": False, "texte": "Je n'ai pas réussi à faire ton programme.", "erreur": repr(x)}
    print(json.dumps(r, ensure_ascii=False)); return 0 if r.get("ok") else 2
if __name__ == "__main__": sys.exit(main())
