# -*- coding: utf-8 -*-
'Médailles du mode Marco .'
import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))
import glob, json, os, re, subprocess, sys, time
A = os.environ.get("ATELIER_ESSAI", (_APX_))
L = os.path.join(A, "lanceur")
RANG = ["aucune", "bronze", "argent", "or", "marco"]
NOM = {"bronze": "Médaille de bronze", "argent": "Médaille d'argent", "or": "Médaille d'or", "marco": "Médaille Marco"}

def note(m):
    try: open(os.path.join(L, "journal.txt"), "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + "médailles : " + m + "\n")
    except Exception: pass

def charger(nom, defaut):
    try: return json.load(open(os.path.join(L, nom), encoding="utf-8"))
    except Exception: return defaut

def carnet(): return charger("chapitres.json", {"chapitres": []})
def progression(): return charger("progression.json", {"chapitres": {}, "nouvelle": None})

def ecrire_progression(p):
    tmp = os.path.join(L, "progression.json.tmp")
    json.dump(p, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, os.path.join(L, "progression.json"))

def chapitre(n=None):
    ch = carnet()["chapitres"]
    if n is None: n = charger("chapitre_en_cours.json", {}).get("numero", 1)
    return next((c for c in ch if c["numero"] == int(n)), ch[0] if ch else None)

def zone(mesure):
    """Bornes (npos) de la zone mesurée, lues dans la carte d'Imola (noms suivis de [C])."""
    try: v = json.load(open(os.path.join(A, "circuits", "imola", "CARTE.json"), encoding="utf-8"))["virages"]
    except Exception: v = []
    par = {x["nom"].replace(" [C]", ""): x for x in v if x.get("nom")}
    if mesure["type"] == "patinage_max":
        a, b = par.get(mesure["de"]), par.get(mesure["a"])
        return (a["npos_debut_freinage"] if a else 0.80, (b["npos_sortie"] + 0.02) if b else 0.92)
    x = par.get(mesure["virage"])
    return (x["npos_sortie"], x["npos_sortie"]) if x else (0.0, 0.0)

class Juge:
    """Reçoit les lignes une à une (flux), découpe les tours, juge chaque tour, tient la médaille gagnée."""
    def __init__(self, ch):
        self.ch, self.m = ch, ch["mesure"]; self.z = zone(self.m)
        self.prec = None; self.tour = []; self.attente = None; self.tours = []; self.serie = 0; self.medaille = "aucune"
    def valeur(self, seg):
        if self.m["type"] == "patinage_max":
            v = [max(r["pa"], r["pb"]) for r in seg if self.z[0] <= r["npos"] <= self.z[1]]
            return round(max(v), 3) if v else None
        cible = self.z[0]; av = [r for r in seg if r["npos"] <= cible]; ap = [r for r in seg if r["npos"] >= cible]
        if not av or not ap: return None
        a, b = av[-1], ap[0]
        if b["npos"] == a["npos"]: return round(a["v"], 1)
        return round(a["v"] + (b["v"] - a["v"]) * (cible - a["npos"]) / (b["npos"] - a["npos"]), 1)
    def reussi(self, val):
        if val is None: return False
        return val < self.m["seuil"] if self.m["type"] == "patinage_max" else val >= self.m["seuil"]
    def ligne(self, r):
        """r : dict t_s, npos, v, pa, pb, valide, dernier. Renvoie la nouvelle médaille si elle vient d'être gagnée."""
        gagne = None
        if self.prec is not None and self.prec["npos"] - r["npos"] > 0.5:
            seg = self.tour
            if seg and seg[0]["npos"] <= 0.01 and seg[-1]["npos"] >= 0.99: self.attente = (seg, seg[0]["dernier"], 0)
            self.tour = []
        if self.attente:
            seg, avant, n = self.attente
            if r["dernier"] != avant and r["dernier"] > 0:
                gagne = self.juger(seg, r["dernier"]); self.attente = None
            elif n > 60: self.attente = None
            else: self.attente = (seg, avant, n + 1)
        self.tour.append(r); self.prec = r
        return gagne
    def juger(self, seg, temps):
        duree = seg[-1]["t_s"] - seg[0]["t_s"]
        if abs(temps / 1000 - duree) >= 1.5: return None
        val = self.valeur(seg); ok = bool(seg[-1]["valide"]) and self.reussi(val)
        self.serie = self.serie + 1 if ok else 0
        self.tours.append({"temps_ms": temps, "valide": bool(seg[-1]["valide"]), "valeur": val, "reussi": ok})
        ref = self.ch.get("reference_ms") or 10 ** 9
        m = self.medaille
        if ok and RANG.index(m) < 1: m = "bronze"
        if self.serie >= 3 and RANG.index(m) < 2: m = "argent"
        if ok and RANG.index(m) >= 2 and temps <= ref + 1000 and RANG.index(m) < 3: m = "or"
        if ok and RANG.index(m) >= 3 and temps < ref: m = "marco"
        if ok and temps < ref and RANG.index(m) == 2:
            m = "marco"
        if m != self.medaille: self.medaille = m; return m
        return None

def ligne_csv(x):
    return {"t_s": float(x["t_s"]), "npos": float(x["npos"]), "v": float(x["vitesse_kmh"]),
            "pa": float(x["patinage_arg"]), "pb": float(x["patinage_ard"]),
            "valide": int(x["tour_valide"]), "dernier": int(x["dernier_tour_ms"])}

def dit(ch, val):
    """La mesure en clair : « 131 km/h », « 0,12 de patinage »."""
    if val is None: return None
    return ("%.2f" % val).replace(".", ",") + " de patinage" if ch["mesure"]["type"] == "patinage_max" else "%d km/h" % int(val)
def bilan(ch, j, source=""):
    'Ce que la fenêtre de fin de course affiche .'
    v = [t["valeur"] for t in j.tours if t["valide"] and t["valeur"] is not None]; bas = ch["mesure"]["type"] == "patinage_max"
    s = m = 0
    for t in j.tours: s = s + 1 if t["reussi"] else 0; m = max(m, s)
    return {"chapitre": ch["numero"], "titre": ch["titre"], "objectif": ch["objectif"], "vise": dit(ch, ch["mesure"]["seuil"]), "mieux": dit(ch, (min(v) if bas else max(v)) if v else None), "tours": len(j.tours), "reussis": sum(t["reussi"] for t in j.tours), "suite": m,
            "medaille": j.medaille, "atteint": RANG.index(j.medaille) >= 2, "source": source, "epoch": round(time.time(), 1)}
def ecrire_bilan(ch, j, source=""):
    p = os.path.join(L, "resultat_seance.json"); b = bilan(ch, j, source); json.dump(b, open(p + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".part", p); return b
def noter_essai(b):
    """Garde la meilleure valeur et le nombre de tours par chapitre, même sans médaille : c'est ce que disent Compétences et Statistiques."""
    p = progression(); c = p.setdefault("essais", {}).setdefault(str(b["chapitre"]), {"seances": {}}); c["seances"][b["source"] or "?"] = {"tours": b["tours"], "reussis": b["reussis"], "suite": b["suite"], "mieux": b["mieux"]}; ecrire_progression(p)

def evaluer(chemin, n=None):
    import csv
    ch = chapitre(n); j = Juge(ch)
    for x in csv.DictReader(open(chemin, encoding="utf-8")):
        try: j.ligne(ligne_csv(x))
        except (KeyError, ValueError): continue
    return {"chapitre": ch["numero"], "objectif": ch["objectif"], "medaille": j.medaille, "tours": j.tours}

def enregistrer(ch, medaille, tours, source):
    """Garde la meilleure médaille du chapitre ; l'argent débloque le chapitre suivant (comme un permis)."""
    p = progression(); k = str(ch["numero"]); avant = p["chapitres"].get(k, {}).get("medaille", "aucune")
    meilleur = min([t["temps_ms"] for t in tours if t["reussi"]] or [0]) or None
    if RANG.index(medaille) > RANG.index(avant):
        m_ = re.match(r"\d{4}(\d\d)(\d\d)_(\d\d)(\d\d)", source or "")
        quand = f"{m_.group(2)}/{m_.group(1)} {m_.group(3)}:{m_.group(4)}" if m_ else time.strftime("%d/%m %H:%M")
        p["chapitres"][k] = {**{x: y for x, y in p["chapitres"].get(k, {}).items() if x == "passe"}, "medaille": medaille, "date": quand, "source": source,
                             "meilleur_reussi_ms": meilleur}
        p["nouvelle"] = {"chapitre": ch["numero"], "medaille": medaille, "vue": False}
        note(f"chapitre {k} : {medaille} (avant : {avant})")
    ecrire_progression(p)
    if RANG.index(medaille) >= 2:
        suivant = chapitre(ch["numero"] + 1)
        if suivant and suivant["numero"] == ch["numero"] + 1:
            actuel = charger("chapitre_en_cours.json", {})
            if actuel.get("numero", 1) <= ch["numero"]:
                os.makedirs(os.path.join(A, "_retires", "chapitre_en_cours"), exist_ok=True)
                json.dump(actuel, open(os.path.join(A, "_retires", "chapitre_en_cours", time.strftime("%Y%m%d_%H%M%S.json")), "w", encoding="utf-8"), ensure_ascii=False)
                json.dump({c: suivant[c] for c in ("numero", "titre", "seance", "objectif", "accroche")},
                          open(os.path.join(L, "chapitre_en_cours.json"), "w", encoding="utf-8"), ensure_ascii=False)
                note(f"chapitre {suivant['numero']} débloqué : {suivant['titre']}")

def passer(n):
    "Il avance sans avoir rempli l'objectif :"
    p = progression(); c = p["chapitres"].setdefault(str(n), {"medaille": "aucune"})
    if RANG.index(c.get("medaille", "aucune")) < 2: c["passe"] = time.strftime("%d/%m %H:%M"); ecrire_progression(p); note("chapitre %s passé sans l'objectif" % n)
def etat():
    p = progression(); out = []; ouvert = True; ici = charger("chapitre_en_cours.json", {}).get("numero", 1)
    for c in carnet()["chapitres"]:
        m = p["chapitres"].get(str(c["numero"]), {}).get("medaille", "aucune")
        out.append({"numero": c["numero"], "titre": c["titre"], "objectif": c["objectif"], "medaille": m, "ouvert": ouvert or c["numero"] <= ici})
        ok = RANG.index(m) >= 2; se = p.get("essais", {}).get(str(c["numero"]), {}).get("seances", {}); de = list(se.values())
        val = [x["mieux"] for x in de if x.get("mieux")]; nb = lambda x: float(x.split()[0].replace(",", "."))
        out[-1].update({"etat": "complet" if ok else "passe" if p["chapitres"].get(str(c["numero"]), {}).get("passe") or c["numero"] < ici else "en_cours" if c["numero"] == ici else "a_faire", "vise": dit(c, c["mesure"]["seuil"]) + ", 3 fois",
            "valeur": (min if c["mesure"]["type"] == "patinage_max" else max)(val, key=nb) + ", %d fois" % min(3, max(x["suite"] for x in de)) if val else None, "atteint": True if ok else False if de else None, "essais": sum(x["tours"] for x in de), "suite": max([x["suite"] for x in de] or [0])})
        ouvert = ouvert and ok
    return {"complets": sum(x["etat"] == "complet" for x in out), "commences": sum(x["etat"] != "a_faire" for x in out), "chapitres": out, "nouvelle": p.get("nouvelle"), "regles": carnet().get("medailles", {})}

def parler(texte, humeur, titre, medaille=None, objectif=None):
    'Voir CLAUDE.md.'
    volet = os.path.join(A, "volet", "volet.py")
    if not os.path.exists(os.path.join(A, "MODE_ACTIF")): return
    cmd = [os.path.join(A, ".venv", "Scripts", "pythonw.exe"), volet, texte, "--humeur", humeur, "--titre", titre]
    if medaille: cmd += ["--recompense", medaille, "--info", f"PALIER|{RANG.index(medaille)} / 4"]
    if objectif: cmd += ["--objectif", objectif]
    subprocess.Popen(cmd, close_fds=True, creationflags=0x08000000)

PHRASES = {
    "bronze": ("{nom} ! Un premier tour propre. Maintenant, enchaîne-en trois.", "content"),
    "argent": ("{nom} ! Trois tours propres de suite. Le chapitre suivant est ouvert.", "content"),
    "or": ("{nom} ! Propre, et à moins d'une seconde de ton record. Magnifique.", "surpris"),
    "marco": ("{nom} ! Tu as battu ton record en restant propre. Celle-là, très peu la gagnent.", "surpris"),
}

def bon_circuit(ch):
    'Le jeu est-il sur le circuit du chapitre ? None :'
    try:
        sys.path.insert(0, os.path.join(A, "coach")); from lecteur_telemetrie import lire_bloc; from structures_acevo import Statique
        import nom_circuit as NC; n, l_, _ = NC.circuit(lire_bloc("Local\\acevo_pmf_static", Statique)); n = n.lower(); sys.path.append(os.path.join(A, "outils")); from dossier_circuit import variante
        if variante(n, l_): return False

    except Exception: return None
    return ch.get("circuit", "imola").lower().split("_")[0] in n if n else None
def guetter(n=None):
    """Suit le fichier de séance le plus récent (créé après le départ), sans le relire en entier : lecture par la fin."""
    import csv, io
    sys.path.insert(0, os.path.join(A, "lanceur"))
    from lancer_chapitre import jeu_ouvert
    ch = chapitre(n); j = Juge(ch); depart = time.time(); fichier = None; pos = 0; entete = None; reste = ""
    note(f"guet du chapitre {ch['numero']} ({ch['objectif']})"); ecrire_bilan(ch, j); vus = 0; la = True
    t_jeu = time.time(); jeton = "%d-%s" % (os.getpid(), depart); fj = os.path.join(L, "guet_jeton.txt")
    open(fj, "w", encoding="utf-8").write(jeton)
    while True:
        try: remplace = open(fj, encoding="utf-8").read() != jeton
        except OSError: remplace = False
        if remplace: note(f"guet du chapitre {ch['numero']} remplacé par un plus récent"); break
        ouvert = jeu_ouvert()
        if ouvert: t_jeu = time.time()
        elif time.time() - t_jeu > 20 and time.time() - depart > 300: break
        if fichier is None:
            c = [f for f in glob.glob(os.path.join(A, "seances", "*.csv")) if os.path.getmtime(f) > depart - 60]
            if c:
                fichier = max(c, key=os.path.getmtime); note("fichier suivi : " + os.path.basename(fichier))
                if os.path.getctime(fichier) < depart - 60:
                    with open(fichier, encoding="utf-8", errors="replace") as f: entete = f.readline().strip().split(","); f.seek(0, 2); pos = f.tell()
        if fichier:
            with open(fichier, encoding="utf-8", errors="replace") as f:
                f.seek(pos); bloc = f.read(); pos = f.tell()
            lignes = (reste + bloc).split("\n"); reste = lignes.pop()
            c_ = bon_circuit(ch); la = c_ if c_ is not None else la
            for brut in lignes:
                if not brut.strip(): continue
                if entete is None: entete = brut.strip().split(","); continue
                x = dict(zip(entete, brut.strip().split(",")))
                if not la: continue
                try: m = j.ligne(ligne_csv(x))
                except (KeyError, ValueError): continue
                if m:
                    phrase, humeur = PHRASES[m]; parler(phrase.format(nom=NOM[m]), humeur, NOM[m].upper(), m, ch.get("objectif"))
                    note(f"nouvelle médaille en piste : {m}")
                    enregistrer(ch, m, j.tours, os.path.basename(fichier))
            if len(j.tours) != vus: vus = len(j.tours); noter_essai(ecrire_bilan(ch, j, os.path.basename(fichier)))
        time.sleep(2)
    if fichier and j.tours: enregistrer(ch, j.medaille, j.tours, os.path.basename(fichier))
    note(f"fin du guet : {j.medaille}, {len(j.tours)} tours jugés")

if __name__ == "__main__":
    a = sys.argv[1:] or ["etat"]
    if a[0] == "evaluer": print(json.dumps(evaluer(a[1], a[2] if len(a) > 2 else None), ensure_ascii=False))
    elif a[0] == "guetter":
        try: os.nice(10)
        except Exception: pass
        guetter(a[1] if len(a) > 1 else None)
    elif a[0] == "vue":
        p = progression()
        if p.get("nouvelle"): p["nouvelle"]["vue"] = True; ecrire_progression(p)
        print(json.dumps({"ok": True}))
    elif a[0] == "rattraper":
        for f in sorted(glob.glob(os.path.join(A, "seances", "2*.csv"))):
            ch = chapitre()
            r = evaluer(f, ch["numero"])
            if r["tours"]: enregistrer(ch, r["medaille"], r["tours"], os.path.basename(f))
            print(os.path.basename(f), ch["numero"], r["medaille"], len(r["tours"]))
        print(json.dumps(etat(), ensure_ascii=False))
    else: print(json.dumps(etat(), ensure_ascii=False))
