# -*- coding: utf-8 -*-
"""
Enregistreur de séance — premier jet (J-66). LECTURE SEULE de la mémoire partagée d'EVO.

- Attend que le jeu publie la télémétrie (il ne lance jamais le jeu).
- Enregistre au plus 20 mesures par seconde dans seances/<date_heure>.csv, seulement quand la voiture roule (statut 2).
- À chaque tour bouclé, Hortense dit seulement le temps du tour (« Un minute vingt et une, trois cent quatre »),
  au passage de la ligne, jamais en plein virage. La voix parle dans un fil à part : l'enregistrement ne s'arrête pas.
- S'arrête tout seul : fichier seances/STOP présent, jeu fermé depuis 3 minutes après avoir roulé, ou 4 heures.
  Puis il écrit le résumé (resume_seance.py).
"""
import csv, os, queue, sys, threading, time
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
from lecteur_telemetrie import lire_bloc
from structures_acevo import Physique, Graphiques, Statique
import nom_circuit as NC, types
from coach_virage import CoachVirage
import echelle as EC
from coach_tour import CoachTour
try: from coach_arbre import CoachArbre
except Exception as _e: CoachArbre = None; print("coach arbre : absent", _e, flush=True)
try: from bilan_tour import BilanTour
except Exception as _e: BilanTour = None; print("bilan de tour : absent", _e, flush=True)
CIRCUITS = os.path.join(os.path.dirname(ICI), "circuits")
SEANCES = os.path.join(os.path.dirname(ICI), "seances")
STOP = os.path.join(SEANCES, "STOP")

MODE_ACTIF = os.path.join(os.path.dirname(ICI), "MODE_ACTIF")
PERIODE = 1 / 20

import regie
from bilan_tour import duree_dite
CTX = {"t": 0.0, "avant_frein": None, "virage": False, "frein": False, "roule": 0.0}
_REGIE = regie.Regie(duree_dite); _RV = threading.Lock()
_PANNES = {}
def sur(quoi, f, *a, defaut=None, **k):
    'Voir CLAUDE.md.'
    try: return f(*a, **k)
    except Exception as e:
        n = _PANNES[quoi] = _PANNES.get(quoi, 0) + 1
        if n in (1, 10, 100, 1000, 10000): print("panne (%s, fois %d) : %r" % (quoi, n, e), flush=True)
        return defaut
def fil_vivant(nom, f, avant=None):
    """Lance un fil qui repart tout seul s'il tombe ; un seul de chaque, même si la boucle principale est relancée."""
    def tourner():
        while True:
            try: return f()
            except Exception as e: print("fil %s tombé, il repart : %r" % (nom, e), flush=True); avant and sur(nom, avant); time.sleep(1)
    if not any(t.name == "ace_" + nom and t.is_alive() for t in threading.enumerate()): threading.Thread(target=tourner, name="ace_" + nom, daemon=True).start()
class _Paroles:
    """Même usage qu'avant : put((sujet, texte[, heure])) ; en plus, put_genre(genre, texte, **suivi pour l'écran)."""
    fin = False
    def put(self, x):
        if x is None: self.fin = True; return
        s, x2 = x[:2] if isinstance(x, tuple) else ("autre", x); self.put_genre(regie.genre(s), x2, sujet=s)
    def put_genre(self, g, texte, sujet=None, ecran=None, suite=False):
        with _RV:
            _REGIE.proposer(g, texte, time.time(), sujet=sujet or g, suite=suite); _REGIE.file[-1]["ecran"] = ecran or {}
paroles = _Paroles()
try:
    sys.path.insert(0, os.path.join(os.path.dirname(ICI), "volet")); import a_l_ecran
except Exception as _e: a_l_ecran = None; print("bulle : absente", _e, flush=True)
import conduite as CD
import decouverte_qualif as DQ
import ordres_panneau as OP, ecart_devant as ED
try: import dehors as HV
except Exception as _e: HV = None; print("hors des virages : absent", _e, flush=True)
def rapports_a_dire(t):
    'Voir CLAUDE.md.'
    s_ = getattr(coach_ref[0], "_suite", None); return s_ is not None and s_.presse(t)
def il_parle(t):
    'Voir CLAUDE.md.'
    CV_ = sys.modules.get("commandes_vocales"); return CV_ is not None and CV_.ouverte(t)
_REGIE.retenir = lambda t: il_parle(t) or sur("priorité des rapports", rapports_a_dire, t, defaut=False)
def montrer(genre, texte="", duree_s=0.0, **k):
    if a_l_ecran is not None and os.path.exists(MODE_ACTIF): a_l_ecran.publier(genre, texte=texte, duree_s=duree_s, **k)
VITESSE_VOIX = {"securite": 1.1}
def voix():
    """Fil de la voix. Toutes les 30 ms : la régie donne la phrase à dire maintenant (ou rien)."""
    import reglages, commandes_vocales as CV
    try: import baisser_jeu; baisser_jeu.Gardien()
    except Exception as e: print("curseur du jeu : erreur", repr(e), flush=True)
    try: import voix_piper as VP; os.remove(VP.synthetiser("Prêt.")[0])
    except Exception as e: VP = None; print("voix : Piper absent, repli", e, flush=True)
    while not paroles.fin:
        time.sleep(0.03); t = time.time(); frais = t - CTX["t"] < 1.0
        with _RV:
            if not _REGIE.file: continue
        rendre = VP.prendre_parole(0) if VP else (lambda: None)
        if rendre is None: continue
        try:
            with _RV:
                x = _REGIE.prochaine(t, CTX["avant_frein"] if frais else None, (CTX["virage"] or CTX["frein"]) if frais else False); per = _REGIE.perdues[:]; _REGIE.perdues.clear()
            for q in per: print("pas dite (%s) : [%s] %s" % (q[3], q[1], q[2]), flush=True)
            if x is None: continue
            txt, g, sujet = _prenom(x["texte"]), x["g"], (x["sujet"] or "").replace("_bien", ""); r = reglages.lire(); r["volume"] = round(r["volume"] * max(min(1.0, reglages.niveau_marco() * (1.7 if g == "avant" else 1.0)), .4 if g == "securite" else 0)); reglages.POUR_LES_RAPPORTS[0] = g == "avant"; muet = None
            if not os.path.exists(MODE_ACTIF) and not x["ecran"].get("toujours"): muet = "mode inactif"
            elif DQ.tait(coach_ref[0], g, x["sujet"]): muet = "mode " + coach_ref[0].mode()
            elif sur("mode conduite", CD.filtrer, coach_ref[0], g, x["sujet"], txt, defaut=False): muet = "mode conduite"
            elif g != "reponse":
                if (x["sujet"] or "").endswith("_bien") and r["bavardage"] == "discret": muet = "compliment, discret"
                elif not reglages.autorise(sujet, r): muet = "sujet %s coupé" % sujet
                elif CV.SILENCE[0] and g in ("avant", "apres", "compliment"): muet = "silence demandé"
            if muet: print("muet (%s) : %s" % (muet, txt), flush=True); continue
            try: import fil; fil.ajouter(txt)
            except Exception: pass
            with _RV: _REGIE.commence(x, t)
            montrer(g, x["ecran"].get("affiche") or txt, x["d"], **{k: v for k, v in x["ecran"].items() if k not in ("toujours", "affiche", "son", "qui")})
            try:
                if VP is None: raise RuntimeError("Piper absent")
                if x["ecran"].get("son"): import dire_histoire as DH; DH.jouer(x["ecran"]["son"], r["volume"] / 100.0, couper=lambda: _REGIE.urgence() or CTX["virage"]) or (x["ecran"].get("appel") and montrer(g, appel={"fin": True})); quoi = "histoire"
                else: VP.dire(txt, volume=r["volume"] / 100.0, vitesse=VITESSE_VOIX.get(g, 1.0), couper=(lambda: _REGIE.urgence()) if g != "securite" else None, deja=True); quoi = "Piper"
            except Exception as e:
                from voix import dire
                rendre(); rendre = None; quoi = "repli (%s) %s" % (e, dire(txt, vitesse=1, volume=r["volume"])[0])
            with _RV: _REGIE.finie(time.time())
            print("dit [%s, attente %.1f s, %.1f s] : %s | %s | volume %d" % (g, t - x["t"], time.time() - t, txt, quoi, r["volume"]), flush=True)
            if x["ecran"].get("toujours") == "eteindre": CV.eteindre(); print("Marco éteint à la voix", flush=True)
        except Exception as e: print("voix : erreur", repr(e), flush=True)
        finally:
            if rendre: rendre()

commandes = queue.Queue()
JEU = "AssettoCorsaEVO.exe"
_ecoute_proc = [None]
def jeu_ouvert():
    'Vrai si le jeu tourne .'
    try: import jeu_vivant; return jeu_vivant.ouvert()
    except Exception: pass
    import subprocess
    try:
        r = subprocess.run(["tasklist", "/fi", "imagename eq " + JEU, "/fo", "csv", "/nh"], capture_output=True, text=True,
                           creationflags=0x08000000, timeout=15)
        return JEU in r.stdout
    except Exception: return False

def couper_ecoute():
    """Arrête l'écoute (rend le micro). Appelée à la fin de l'enregistreur."""
    p = _ecoute_proc[0]
    if p is not None and p.poll() is None:
        try: p.kill()
        except Exception: pass

def ecoute():
    'Voir CLAUDE.md.'
    import subprocess, atexit
    atexit.register(couper_ecoute); f_parle = os.path.join(ICI, "marco_parle.txt")
    def dire_quand():
        'Voir CLAUDE.md.'
        vu = None
        while True:
            x = _REGIE.libre
            if x != vu:
                try:
                    with open(f_parle, "w") as f: f.write("%.2f" % x)
                    vu = x
                except OSError: pass
            time.sleep(.1)
    threading.Thread(target=dire_quand, daemon=True).start()
    while True:
        if not jeu_ouvert():
            time.sleep(5); continue
        try:
            p = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(ICI, "ecoute_mots.ps1"),
                                  "-Parent", str(os.getpid())],
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                                 creationflags=0x08000000)
        except Exception as e: print("écoute : impossible", e, flush=True); return
        _ecoute_proc[0] = p
        import commandes_vocales as CV
        ec = CV.Ecoute()
        for ligne in p.stdout:
            for quoi, x in ec.recevoir(ligne, time.time(), _REGIE.libre, (_REGIE.dernier or {}).get("g")):
                if quoi == "journal": print(x, flush=True)
                elif quoi == "dire": paroles.put_genre("reponse", x, ecran={"toujours": True})
                else: commandes.put(x)
        p.wait(); _ecoute_proc[0] = None
        time.sleep(5)

def dire_temps(ms):
    from bilan_tour import dire_court; return dire_court(ms)

COLS = ["t_s", "tour", "npos", "vitesse_kmh", "gaz", "frein", "volant", "rapport", "regime", "drs", "drs_dispo",
        "drs_ouvert", "ers_charge", "ers_entree", "ers_carte", "temps_tour_ms", "dernier_tour_ms", "meilleur_tour_ms",
        "tour_valide", "glisse_avg", "glisse_avd", "glisse_arg", "glisse_ard", "patinage_arg", "patinage_ard", "x", "z", "voie"]

RAPPELS = {
    "is_drs_open": "DRS : seulement en ligne droite, il se ferme au freinage.",
    "ers_deployment_map": "Carte ERS changée : le mode fort vide la batterie.",
    "ers_recharge_map": "Recharge ERS changée : le freinage arrière change un peu.",
    "is_ers_overtake_mode_on": "Dépassement : garde-le pour la plus longue ligne droite.",
    "is_ers_heat_charging_on": "Charge MGU-H changée : allumée, la batterie se remplit mieux.",
    "diff_power_level": "Différentiel de sortie changé : un cran à la fois.",
    "diff_coast_level": "Différentiel d'entrée changé : il agit au lever de pied.",
    "brake_bias": "Répartition changée : un cran à la fois, en ligne droite.",
    "engine_map_level": "Carto changée : pense à la remettre.",
    "tc_level": "Antipatinage changé : le pied droit d'abord.",
    "abs_level": "ABS changé : freine progressivement.",
}
def en_ligne_droite(p):
    """Vite, volant presque droit, pas de freinage : jamais en plein virage."""
    return p.speed_kmh > 150 and abs(p.steer_angle) < 0.03 and p.brake < 0.05

def annoncer():
    """Lu 0,8 s après la ligne : le jeu a eu le temps d'écrire le temps du tour fini."""
    g2 = lire_bloc("Local\\acevo_pmf_graphics", Graphiques)
    ms = g2.last_laptime_ms if g2 else 0
    if ms and ms > 0: paroles.put(("chronos", dire_temps(ms)))

def repondre(mot, g, coach_t, dernier_dit):
    """Mots-clés : « prochain virage » / « virage » / « vitesse » / « freinage » → le prochain virage : où freiner,
    jusqu'à combien descendre, à combien ressortir (ton meilleur passage) ; « chrono » ; « objectif » ; « note »
    (dernier virage) ; « répète » ; « silence » / « parle » (coupe ou rallume les remarques de virage)."""
    import json as _j
    CONSEILS = {"freinage trop tôt": "freine un peu plus tard", "freinage trop tard": "freine un peu plus tôt",
                "appuie plus fort sur le frein": "attaque plus fort la pédale de frein", "trop lent à la corde": "garde plus de vitesse à la corde",
                "gaz trop tard": "remets les gaz plus tôt", "patinage, gaz plus doux": "dose les gaz en sortie",
                "remise des gaz hésitante": "remets les gaz franchement", "sortie lente": "ouvre la trajectoire en sortie"}
    if mot in ("prochain virage", "virage", "vitesse", "freinage", "virage suivant", "virage précédent"):
        if not coach_t or not coach_t.actif: return ("info", "Pas de référence pour ce circuit.")
        n = g.npos; L = coach_t.L
        zs = sorted(coach_t.vs, key=lambda z: ((z["debut"] - n) % 1.0))
        venir = [z for z in zs if (z["debut"] - n) % 1.0 > EC.part(0.004, L)] or zs
        if mot == "virage précédent":
            z = max(coach_t.vs, key=lambda z: ((z["debut"] - n) % 1.0)) if not getattr(coach_t, "derniers", None) else \
                next((z for z in sorted(coach_t.vs, key=lambda z: ((n - z["sortie"]) % 1.0)) if z["nom"] in coach_t.derniers), zs[-1])
            d = getattr(coach_t, "derniers", {}).get(z["nom"])
            if not d: return ("info", f"{z['nom']} : pas encore de note.")
            c = CONSEILS.get((d["pertes"] or [""])[0], "garde la même chose, c'était bien")
            return ("info", f"{z['nom']}, {d['note']}. Conseil : {c}.")
        z = venir[1] if mot == "virage suivant" and len(venir) > 1 else venir[0]
        r = coach_t.ref.get(z["nom"]) or {}
        dist = int(((r.get("frein") or z["debut"]) - n) % 1.0 * L)
        rap = r.get("rapport"); rap_txt = f", descends en {rap}" if rap else ""
        phrase = f"{z['nom']} : freine dans {dist} mètres{rap_txt}, {int(r.get('corde', 0))} à la corde, ressors à {int(r.get('sortie', 0))}."
        d = getattr(coach_t, "derniers", {}).get(z["nom"])
        if d and d["pertes"]: phrase += f" Conseil : {CONSEILS.get(d['pertes'][0], d['pertes'][0])}."
        return ("info", phrase)
    if mot == "chrono":
        b = g.best_laptime_ms; d = g.last_laptime_ms
        if not d: return ("info", "Pas encore de tour bouclé.")
        return ("info", f"Dernier tour. {dire_temps(d)}." + (f" Meilleur. {dire_temps(b)}." if b and b != d else " C'est ton meilleur."))
    if mot == "objectif":
        try:
            c = _j.load(open(os.path.join(os.path.dirname(ICI), "lanceur", "chapitre_en_cours.json"), encoding="utf-8"))
            try:
                if _j.load(open(MODE_ACTIF, encoding="utf-8")).get("seance", "").startswith("HIST_"): c = _j.load(open(os.path.join(os.path.dirname(ICI), "histoire", "sortie", "chapitre.json"), encoding="utf-8"))
            except Exception: pass
            return ("info", f"Objectif : {c.get('objectif', 'aucun')}.")
        except Exception: return ("info", "Pas d'objectif.")
    if mot == "note":
        if coach_t and coach_t.notes: nom, nt = coach_t.notes[-1]; return ("info", f"{nom}, {nt}.")
        return ("info", "Pas encore de note.")
    if mot == "répète": return ("info", dernier_dit[0] or "Rien à répéter.")
    if mot in ("silence", "parle"):
        import reglages
        try: r = _j.load(open(reglages.FICHIER, encoding="utf-8"))
        except Exception: r = reglages.lire()
        reglages.remarques(r, mot == "parle"); tmp_ = "%s.%d.part" % (reglages.FICHIER, os.getpid())
        with open(tmp_, "w", encoding="utf-8") as f_: _j.dump(r, f_, ensure_ascii=False, indent=2)
        os.replace(tmp_, reglages.FICHIER)
        return ("info", "D'accord, je me tais dans les virages." if mot == "silence" else "Je reprends les virages.")
    return None

_OUBLI = {"fini": None, "t": 0.0, "last": 0}
OUBLIE = ("Tour complet, bravo.", "Le jeu ne l'a pas compté, moi si.")
def tour_oublie(bilan, g, _=None):
    """(temps en ms, phrase) quand il a bouclé un tour entier que le jeu n'a pas publié (2,5 s après la ligne) ; None sinon. Un tour entier : 95 % des virages passés, d'une traite."""
    f = bilan.fini
    if f is not None and f is not _OUBLI["fini"]: _OUBLI.update(fini=f, t=time.time(), last=g.last_laptime_ms); return None
    f = _OUBLI["fini"]
    if f is None or f.get("juge") or time.time() - _OUBLI["t"] < 2.5: return None
    f["juge"] = True
    try:
        import json as _j; entr = str(_j.load(open(MODE_ACTIF, encoding="utf-8")).get("seance", "")).startswith("ENTR_")
    except Exception: entr = False
    if not entr: return None
    n = sum(1 for x in bilan.fiches if "c:" + x["nom"] in f["pas"])
    if bilan.fini is not f or g.last_laptime_ms != _OUBLI["last"] or n < .95 * len(bilan.fiches) or f["fin_ms"] < 20000: return None
    from bilan_tour import prete; c = dire_temps(f["fin_ms"]); c = c + "." if prete(c + ".") else ""
    return int(f["fin_ms"]), " ".join(x for x in (OUBLIE[0], c, OUBLIE[1]) if x)
XP_AVANT = [None]
def maj_xp():
    """Après chaque tour, dans un fil à part et en priorité basse : XP et statistiques de séance refaits ; un niveau gagné est annoncé."""
    def faire():
        import json as _j, subprocess
        f = os.path.join(ICI, "XP.json")
        try:
            if XP_AVANT[0] is None: XP_AVANT[0] = _j.load(open(f, encoding="utf-8"))
        except Exception: pass
        try:
            time.sleep(4); subprocess.run([sys.executable.replace("pythonw", "python"), os.path.join(ICI, "xp.py")], capture_output=True, timeout=120, creationflags=0x08000000 | 0x00004000)
            n = _j.load(open(f, encoding="utf-8")); a = XP_AVANT[0] or n; XP_AVANT[0] = n
            print("XP : +%d, total %d, niveau %d" % (n["xp_total"] - a["xp_total"], n["xp_total"], n["niveau"]), flush=True)
            neufs = [int(p) for c, d in n.get("paliers", {}).items() for p in d if p not in a.get("paliers", {}).get(c, {})] if a.get("systeme") == 2 else []
            dit = ["Note %d franchie !" % max(neufs)] if neufs else []
            if n["niveau"] > a["niveau"]: dit.append("Niveau %d, Yado ! %s" % (n["niveau"], ("Tu passes %s." % n["titre"]) if n["titre"] != a["titre"] else "Continue comme ça."))
            if dit: paroles.put_genre("recompense", " ".join(dit))
        except Exception as e: print("XP : erreur", repr(e), flush=True)
    threading.Thread(target=faire, daemon=True).start()

coach_ref = [None]
def _prenom(t):
    'Voir CLAUDE.md.'
    if "Yado" not in t: return t
    try: import json, os; q = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "joueurs", "JOUEUR.json"), encoding="utf-8"))["actif"]
    except Exception: return t
    return t if q == "yado" else t.replace("Yado", q.capitalize())
def position_ou_rien(g, c):
    coach_ref[0] = c; q = ma_position(g); return q if q[0] != "" else None
def ma_position(g):
    """[x, z] de sa voiture en mètres, ou deux cases vides."""
    try:
        import place_piste as PP; q = PP.ma_voiture(g, coach_ref[0].attendu(g.npos) if coach_ref[0] else None)
        if q: return q
    except Exception: pass
    return ["", ""]

def main():
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace"); sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
    os.makedirs(SEANCES, exist_ok=True)
    fil_vivant("voix", voix)
    fil_vivant("ecoute", ecoute, couper_ecoute)
    debut = time.time(); f = w = None; chemin = None
    vu_jeu, absent_depuis, dernier_pkt = False, None, None; reveil = NC.Reveil()
    tour, npos_prec, dernier_annonce = 0, None, None
    ref, deja, en_attente, dernier_rappel = None, set(), [], 0.0
    coach, phrase_coach, coach_t = None, None, None
    coach_d = None
    coach_a = None
    bilan = None
    essai = [1]; best_vu = [0]; recit = None
    lignes = None; stands = None; lecon = None; lecon_n = (0, None); dernier_dit = [None]; dernier_bilan = [None]; zones = []
    try: from sauvegarde import Sauvegarde; sauve = Sauvegarde()
    except Exception as e_s: sauve = None; print("sauvegarde : absente", e_s, flush=True)
    boite = OP.Boite(); ecart = ED.Suivi(); import commandes_vocales as CV; CV.ECART[0] = ecart
    def servir(g):
        'Répond aux commandes :'
        for n, x in boite.prendre(): print("panneau :", x, flush=True); commandes.put((n, x))
        while not commandes.empty():
            mot = commandes.get(); n = None
            if isinstance(mot, tuple): n, mot = mot
            try: txt_c, cle = CV.repondre(mot, g, coach_a, dernier_bilan[0], bilan.ref["temps_ms"] if bilan and bilan.ref else (g.best_laptime_ms or None), dire_temps)
            except Exception as e_c: txt_c, cle = None, None; print("commande : erreur", repr(e_c), flush=True)
            if n: OP.publier(fait=n)
            if cle == "eteint": print("Marco éteint, commande ignorée :", mot, flush=True); continue
            if txt_c: paroles.put_genre("reponse", txt_c, ecran={"toujours": "eteindre" if cle == "eteins" else True}); continue
            rep = repondre(cle or mot, g, coach_t, dernier_dit) if cle != "panneau" else None
            if rep: paroles.put_genre("reponse", rep[1]); dernier_dit[0] = rep[1]
        if f is not None: OP.publier(circuit=info.strip(), dossier=os.path.basename(coach_a.dossier) if coach_a is not None and coach_a.actif else None, silence=CV.SILENCE[0], record_ms=bilan.ref["temps_ms"] if bilan and bilan.ref else None)
    def oublier(*sujets):
        """Ce qui attendait d'être dit ne vaut plus rien : autre circuit (tout, sauf une réponse), ou nouveau chrono (« Record ! » du tour d'avant)."""
        with _RV: _REGIE.file[:] = [x for x in _REGIE.file if x["g"] in ("reponse", "scenario") or sujets and x["sujet"] not in sujets]
    print("enregistreur prêt, j'attends le jeu", flush=True)
    while True:
        if os.path.exists(STOP) or time.time() - max(debut, CTX["roule"]) > 4 * 3600: print("arrêt demandé ou 4 h", flush=True); break
        p = lire_bloc("Local\\acevo_pmf_physics", Physique); g = lire_bloc("Local\\acevo_pmf_graphics", Graphiques)
        if p is None or g is None:
            if vu_jeu:
                absent_depuis = absent_depuis or time.time()
                if time.time() - absent_depuis > 180: print("jeu fermé depuis 3 min", flush=True); break
            time.sleep(2); continue
        absent_depuis = None
        if g.status != 2 or p.packet_id == dernier_pkt:
            if f is not None and g.status != 2: sur("disque", f.flush); sur("commandes", servir, g)
            time.sleep(PERIODE); continue
        dernier_pkt = p.packet_id
        if not reveil.vivant(p, g): time.sleep(PERIODE); continue
        if f is not None and time.time() - globals().get("_vu_piste", 0) > 5:
            globals()["_vu_piste"] = time.time()
            s2 = lire_bloc("Local\\acevo_pmf_static", Statique)
            nv, lv, _so = NC.circuit(s2, g)
            if nv and not NC.meme(nv, lv, info.strip(), long_c):
                print("circuit changé :", info.strip(), "->", nv, flush=True)
                sur("disque", f.close); f = None; coach_t = None; coach_a = None; bilan = None; lignes = stands = None; coach_ref[0] = None; oublier()
        if f is None:
            vu_jeu = True
            s = lire_bloc("Local\\acevo_pmf_static", Statique)
            nom = time.strftime("%Y%m%d_%H%M%S")
            chemin = os.path.join(SEANCES, nom + ".csv")
            f = open(chemin, "w", newline="", encoding="utf-8"); w = csv.writer(f); w.writerow(COLS)
            info, long_c, src = NC.circuit(s, g); s = types.SimpleNamespace(track_length_m=long_c)
            print("séance", chemin, "circuit", info, "voiture", g.car_model_name.decode(errors="replace"), "| nom donné par :", src or "personne", "| longueur", long_c, flush=True)
            coach = CoachVirage(CIRCUITS, info.strip())
            print("coach virage :", "actif (Rivazza)" if coach.actif else "pas de carte pour ce circuit", flush=True)
            try:
                import subprocess as _sp
                _sp.Popen([os.path.join(os.path.dirname(ICI), ".venv", "Scripts", "pythonw.exe"), os.path.join(os.path.dirname(ICI), "volet", "panneau_resident.py")],
                          close_fds=True, creationflags=0x00000008 | 0x08000000)
                for prog in ("bulle_virage.py", "tableau_de_bord.py", "traces.py", "aide_memoire.py", "bulle_choix.py"):
                    if os.path.exists(os.path.join(os.path.dirname(ICI), "volet", prog)):
                        _sp.Popen([os.path.join(os.path.dirname(ICI), ".venv", "Scripts", "pythonw.exe"), os.path.join(os.path.dirname(ICI), "volet", prog)], close_fds=True, creationflags=0x00000008 | 0x08000000)
            except Exception as e: print("bord gauche : impossible", e, flush=True)
            if sauve is not None: sauve.longueur = getattr(s, "track_length_m", None) if s else None
            coach_t = sur("coach de tour", CoachTour, CIRCUITS, info.strip(), getattr(s, "track_length_m", None) if s else None, defaut=types.SimpleNamespace(actif=False, notes=[]))
            print("coach à chaque virage :", "actif" if coach_t.actif else "pas de référence pour ce circuit", flush=True)
            try:
                import meteo as _me; coach_a = None
                if CoachArbre and _me.pluie(): coach_a = CoachArbre(_me.MOUILLE, info.strip(), getattr(s, "track_length_m", None) if s else None); print("pluie :", "repères de la pluie" if coach_a.actif else "pas encore mesurée ici, repères du sec", flush=True)
                if coach_a is not None and coach_a.actif: coach_t = CoachTour(_me.MOUILLE, info.strip(), getattr(s, "track_length_m", None) if s else None)
            except Exception as e_m: coach_a = None; print("pluie : erreur", repr(e_m), flush=True)
            try: coach_a = coach_a if coach_a is not None and coach_a.actif else CoachArbre(CIRCUITS, info.strip(), getattr(s, "track_length_m", None) if s else None) if CoachArbre else None
            except Exception as e_a: coach_a = None; print("coach arbre : erreur", e_a, flush=True)
            print("coach arbre (12 notes) :", "actif" if coach_a and coach_a.actif else "pas de fiche idéale pour ce circuit, ancien coach gardé", flush=True)
            zones = regie.freinages(coach_a) if coach_a and coach_a.actif else []
            if zones: import conseils as CO_; sur("conseils", CO_._de, coach_a)
            try: recit = None
            except Exception as e_r: recit = None; print("répliques en course : erreur", repr(e_r), flush=True)
            try: bilan = BilanTour(coach_a.dossier, coach_a, g.car_model_name.decode(errors="replace")) if BilanTour and coach_a and coach_a.actif else None
            except Exception as e_b: bilan = None; print("bilan de tour : erreur", e_b, flush=True)
            print("bilan de tour :", "actif, meilleur tour %s ms" % (bilan.ref["temps_ms"] if bilan.ref else "aucun") if bilan else "non (chrono seul)", flush=True)
        if best_vu[0] > 0 and g.best_laptime_ms <= 0 and g.last_laptime_ms <= 0: essai[0] += 1; print("entraînement relancé : essai", essai[0], flush=True)
        best_vu[0] = g.best_laptime_ms
        if zones: import multi_sujets as MS; af, vi = regie.contexte(zones, coach_a.L, g.npos, p.speed_kmh); af = MS.temps_libre(coach_a, g.npos, p.speed_kmh, af)
        else: af, vi = None, p.speed_kmh > 60 and (p.brake > 0.1 or abs(p.steer_angle) > 0.12)
        if p.speed_kmh < 25: af, vi = None, False
        CTX.update(avant_frein=af, virage=vi, t=time.time(), frein=p.brake > 0.12 and p.speed_kmh > 60, roule=time.time() if p.speed_kmh > 5 else CTX["roule"])
        if recit is not None:
            try:
                with _RV: recit.tic(_REGIE, time.time(), g, p, af, vi or (not zones and p.speed_kmh > 60 and p.brake > 0.05))
            except Exception as e_r: recit = None; print("répliques en course : erreur", repr(e_r), flush=True)
        if a_l_ecran is not None and coach_a is not None and coach_a.actif and os.path.exists(MODE_ACTIF):
            try: HV is not None and HV.radar(a_l_ecran, p.speed_kmh) or a_l_ecran.suivre(coach_a, g.npos, p.speed_kmh)
            except Exception as e_v: print("bulle de droite : erreur", repr(e_v), flush=True)

        if bilan is not None:
            try: bilan.mesure(g.npos, g.current_lap_time_ms, int(g.is_valid_lap))
            except Exception as e_b: bilan = None; print("bilan de tour : erreur", e_b, flush=True)
            x_n = sur("tour oublié", tour_oublie, bilan, g, npos_prec)
            if x_n:
                tour += 1; paroles.put_genre("bilan", x_n[1], sujet="tour_oublie", ecran={"affiche": "Tour complet : %d:%06.3f (pas compté par le jeu)" % (x_n[0] // 60000, x_n[0] % 60000 / 1000)}); print("tour non compté par le jeu :", x_n, flush=True)
                try: sauve and sauve.tour({"heure": time.strftime("%Y-%m-%d %H:%M:%S"), "temps_ms": x_n[0], "chrono": dire_temps(x_n[0]), "complet": False, "valide": False}, os.path.basename(chemin)[:-4] + ("#%d" % essai[0] if essai[0] > 1 else ""), info.strip(), g.car_model_name.decode(errors="replace"), tour)
                except Exception as e_s: print("sauvegarde : erreur", repr(e_s), flush=True)
        if g.last_laptime_ms > 0 and g.last_laptime_ms != dernier_annonce:
            if dernier_annonce is not None or tour > 0 or g.current_lap_time_ms < 5000:
                tour += 1
                txt_b = None; oublier("chronos")
                if bilan is not None:
                    try: txt_b, jb = bilan.ligne(g.last_laptime_ms, g.npos, p.speed_kmh)
                    except Exception as e_b: print("bilan de tour : erreur", e_b, flush=True)
                if txt_b:
                    txt_e = txt_b
                    if sur("mode conduite", CD.actif, coach_a, defaut=False): txt_b = CD.bilan(txt_b); coach_a.parle -= max(0.0, duree_dite(txt_e) - duree_dite(txt_b))
                    paroles.put_genre("bilan", txt_b, sujet="chronos", ecran={"note": jb.get("note"), "affiche": DQ.affiche(jb) if coach_a.mode() == "qualif" else "%d:%06.3f%s%s" % (jb["temps_ms"] // 60000, jb["temps_ms"] % 60000 / 1000, "" if jb.get("valide") else " non valide", " : %s -%.1f s" % (jb["plus_grosse_perte"]["virage"], jb["pertes"][jb["plus_grosse_perte"]["virage"]]["s"]) if jb.get("plus_grosse_perte") else "")}); dernier_dit[0] = dernier_bilan[0] = sur("bilan entier", bilan.phrase, jb["temps_ms"], jb, 99.0, defaut=txt_b) if jb.get("temps_ms") and jb.get("complet") else txt_b
                    rst = sur("suite du bilan", bilan.reste, jb, txt_e) if txt_e == txt_b else None
                    if rst:
                        with _RV: _REGIE.proposer("rappel", rst, time.time(), sujet="chronos", peremption=200.0); _REGIE.file[-1]["ecran"] = {}
                    try: sauve and sauve.tour(jb, os.path.basename(chemin)[:-4] + ("#%d" % essai[0] if essai[0] > 1 else ""), info.strip(), g.car_model_name.decode(errors="replace"), tour)
                    except Exception as e_s: print("sauvegarde : erreur", repr(e_s), flush=True)
                    print("bilan :", {k: jb.get(k) for k in ("temps_ms", "valide", "record", "ecart_s", "note", "budget_s")}, "|", txt_b, flush=True)
                    maj_xp()
                else:
                    maj_xp(); paroles.put(("chronos", dire_temps(g.last_laptime_ms)))
                    try: sauve and sauve.tour({"heure": time.strftime("%Y-%m-%d %H:%M:%S"), "temps_ms": g.last_laptime_ms, "chrono": dire_temps(g.last_laptime_ms), "valide": bool(g.is_valid_lap)}, os.path.basename(chemin)[:-4] + ("#%d" % essai[0] if essai[0] > 1 else ""), info.strip(), g.car_model_name.decode(errors="replace"), tour)
                    except Exception as e_s: print("sauvegarde : erreur", repr(e_s), flush=True)
            dernier_annonce = g.last_laptime_ms
        e = g.electronics
        val = {k: round(float(getattr(e, k)), 3) for k in RAPPELS}
        if ref is None: ref = val
        for k, v in val.items():
            if k not in deja and v != ref[k]:
                deja.add(k); en_attente.append(k)
        try:
            if stands is None: import stands_course as SC; stands = SC.Suivi(lambda x: sauve and sauve._ajouter("STANDS.jsonl", {"heure": time.strftime("%Y-%m-%d %H:%M:%S"), "seance": os.path.basename(chemin)[:-4] + ("#%d" % essai[0] if essai[0] > 1 else ""), "circuit": info.strip(), **x}), SC.preuves())
            x_s = stands.tic(time.time(), g, p); x_s = HV.pas_si_rouge(x_s) if HV is not None else x_s
            if x_s:
                with _RV: _REGIE.proposer("rappel", x_s, time.time(), sujet="chronos", peremption=60.0); _REGIE.file[-1]["ecran"] = {}
                print("stands :", x_s, flush=True)
        except Exception as e_s2: print("stands : erreur", repr(e_s2), flush=True)
        if HV is not None and coach_a is not None and coach_a.actif:
            for ge_h, x_h, su_h, pe_h in sur("hors des virages", HV.tic, time.time(), g, p, coach_a, af, vi, ma_position(g), _REGIE.dernier, duree_dite, lecon is not None, lambda nf, x: sauve and sauve._ajouter(nf, {"heure": time.strftime("%Y-%m-%d %H:%M:%S"), "seance": os.path.basename(chemin)[:-4] + ("#%d" % essai[0] if essai[0] > 1 else ""), "circuit": info.strip(), "tour": tour, **x}), defaut=[]):
                with _RV: _REGIE.proposer(ge_h, x_h, time.time(), sujet=su_h, peremption=pe_h); _REGIE.file[-1]["ecran"] = {}
                print("hors des virages :", x_h, flush=True)
        try:
            if coach_d is None or coach_d.circuit != info.strip():
                from coach_depart import CoachDepart; coach_d = CoachDepart(info.strip())
            pd = coach_d.mesure(time.time(), p.speed_kmh, p.gas, max(p.slip_ratio[2], p.slip_ratio[3]),
                                bool(getattr(g, "is_in_pit_box", 0) or getattr(g, "is_in_pit_lane", 0)),
                                getattr(getattr(g, "session_state", None), "lights_on", None))
            if pd:
                paroles.put((pd[0], pd[1])); print("départ :", pd[2], flush=True)
                if pd[2].get("rappel"):
                    with _RV: [q.update(limite=time.time() + 4.5) for q in _REGIE.file if q["texte"] == pd[1]]
        except Exception as e_d: print("départ : erreur", e_d, flush=True)
        if coach_t is not None and coach_t.actif or coach_a is not None and coach_a.actif:
            pt = sur("coach de tour", coach_t.mesure, g.npos, p.speed_kmh, p.gas, p.brake, max(p.slip_ratio[2], p.slip_ratio[3])) if coach_t is not None and coach_t.actif else None
            arbre_actif = coach_a is not None and coach_a.actif
            try:
                import lecons as LE
                if LE.en_cours() != lecon_n: lecon_n = LE.en_cours(); lecon = LE.Lecon(*lecon_n) if lecon_n[0] else None; print("leçon :", lecon_n, flush=True)
                el = lecon.mesure(time.time(), g.npos, p.speed_kmh, p.gas, p.brake, p.gear - 1, p.rpms, bool(g.is_drs_available), bool(g.electronics.is_drs_open) or p.drs > 0, max(p.slip_ratio[2], p.slip_ratio[3]), g.kers_charge_perc, g.kers_current_perc, bool(g.is_valid_lap), bool(g.is_in_pit_lane) or bool(g.is_in_pit_box), place=bool(g.is_in_pit_box), limiteur=bool(g.electronics.is_pitlimiter_on), repart=p.brake_bias) if lecon else None
                if el:
                    print("essai :", el, flush=True)
                    sauve and sauve._ajouter("ECOLE.jsonl", {"heure": time.strftime("%Y-%m-%d %H:%M:%S"), "seance": os.path.basename(chemin)[:-4] + ("#%d" % essai[0] if essai[0] > 1 else ""), "circuit": info.strip(), "tour": tour, **el})
                    if el["dit"]:
                        with _RV: _REGIE.proposer("apres", el["dit"], time.time(), sujet="lignes", peremption=60.0); _REGIE.file[-1]["ecran"] = {}
            except Exception as e_l: print("école : erreur", repr(e_l), flush=True)
            try:
                if lignes is None: import lignes_direct as LD; lignes = LD.Lignes()
                bl = lignes.mesure(time.time(), g.npos, p.speed_kmh, p.gas, p.gear - 1, p.rpms, bool(g.is_drs_available), bool(g.electronics.is_drs_open) or p.drs > 0)
                if bl:
                    sauve and sauve._ajouter("LIGNES.jsonl", {"heure": time.strftime("%Y-%m-%d %H:%M:%S"), "seance": os.path.basename(chemin)[:-4] + ("#%d" % essai[0] if essai[0] > 1 else ""), "circuit": info.strip(), "voiture": g.car_model_name.decode(errors="replace").strip("\x00"), "tour": tour, **bl})
                    if arbre_actif and coach_a.mode() == "lignes" and lecon is None and not (HV is not None and HV.note_les_lignes()):
                        with _RV: _REGIE.proposer("apres", LD.phrase(bl), time.time(), sujet="lignes", peremption=18.0); _REGIE.file[-1]["ecran"] = {}
                        print("ligne droite :", bl, flush=True)
            except Exception as e_l: print("lignes droites : erreur", repr(e_l), flush=True)
            if pt and not arbre_actif: paroles.put((pt[0], pt[1], time.time())); print("virage :", pt[2], flush=True)
            if arbre_actif:
                try:
                    coach_a.occupe = _REGIE.fin_scenario + regie.APRES_SCENARIO_S if _REGIE.fin_scenario > 0 else 0.0
                    for sj, txt, jr in coach_a.mesure(g.npos, p.speed_kmh, p.gas, p.brake, p.steer_angle, p.gear, p.rpms, max(p.slip_ratio[2], p.slip_ratio[3]), xz=position_ou_rien(g, coach_a)):
                        print("virage (arbre) :", jr, "|", txt, flush=True)
                        if not txt: continue
                        ge, nom_v = coach_a.quoi.pop(txt, ("apres", None)); a_v = None if coach_a.sans_note() else coach_a.derniers.get(nom_v)
                        fi_v = next((f_ for f_ in coach_a.fiches if f_["nom"] == nom_v), {})
                        if ge == "apres": coach_a.dernier_nom = nom_v
                        paroles.put_genre("compliment" if sj.endswith("_bien") else ge, txt, sujet=sj, ecran={"arbre": a_v, "numero": fi_v.get("numero"), "virage": nom_v, "delta": (a_v["note"] - coach_a.p.avant_note) if ge == "apres" and a_v and getattr(coach_a.p, "avant_note", None) is not None else None})
                    try:
                        if getattr(coach_a, "troncons", None) is None: import troncons as TR; coach_a.troncons = TR.Suivi(coach_a)
                        x_t = coach_a.troncons.mesure(time.time(), g.npos, p.speed_kmh, af)
                        if x_t:
                            with _RV: _REGIE.proposer("bilan", x_t, time.time(), sujet="trajectoires", peremption=6.0); _REGIE.file[-1]["ecran"] = {}
                            print("tronçon :", x_t, flush=True)
                    except Exception as e_t: print("tronçon : erreur", repr(e_t), flush=True)
                    while getattr(coach_a, "a_montrer", None): coach_a.dernier_nom = None; montrer("apres", arbre=coach_a.a_montrer.pop(0))
                    while coach_a.finis:
                        a_v = coach_a.finis.pop(0); sauve and sauve.virage(a_v, os.path.basename(chemin)[:-4] + ("#%d" % essai[0] if essai[0] > 1 else ""), info.strip(), g.car_model_name.decode(errors="replace"), tour)
                        if coach_a.mode() != "avant" and not coach_a.muet(a_v["nom"]) and not any(q.get("ecran", {}).get("virage") == a_v["nom"] for q in list(_REGIE.file)) and getattr(coach_a, "dernier_nom", None) != a_v["nom"]:
                            coach_a.dernier_nom = a_v["nom"]; montrer("apres", arbre=a_v)
                except Exception as e_a: print("coach arbre : erreur", e_a, flush=True)
            ph = None
        else:
            ph = sur("premier coach", coach.mesure, g.npos, p.gas, max(p.slip_ratio[2], p.slip_ratio[3])) if coach else None
        if ph: phrase_coach = ph; print("coach :", coach.dernier, flush=True)
        sur("écart", ecart.lire, time.time(), g); sur("commandes", servir, g)
        if phrase_coach and en_ligne_droite(p):
            paroles.put(("gaz", phrase_coach)); phrase_coach = None; dernier_rappel = time.time()
        elif en_attente and en_ligne_droite(p) and time.time() - dernier_rappel > 5:
            k = en_attente.pop(0); dernier_rappel = time.time()
            paroles.put(("ers_drs" if ("drs" in k or "ers" in k) else "rappels", RAPPELS[k]))
            print("rappel :", k, flush=True)
        sur("mesures", w.writerow, [round(time.time() - debut, 3), tour, round(g.npos, 5), round(p.speed_kmh, 2), round(p.gas, 3),
                    round(p.brake, 3), round(p.steer_angle, 4), p.gear, p.rpms, round(p.drs, 2), int(g.is_drs_available),
                    int(e.is_drs_open), round(g.kers_charge_perc, 3), round(g.kers_current_perc, 3), int(e.ers_deployment_map),
                    g.current_lap_time_ms, g.last_laptime_ms, g.best_laptime_ms, int(g.is_valid_lap)]
                   + [round(x, 3) for x in p.wheel_slip] + [round(p.slip_ratio[2], 3), round(p.slip_ratio[3], 3)] + ma_position(g) + [int(bool(g.is_in_pit_lane) or bool(g.is_in_pit_box))])
        time.sleep(PERIODE)
    if f: f.close()
    paroles.put(None)
    if chemin:
        import resume_seance; from dossier_circuit import nom_trace; print(resume_seance.resumer(chemin, nom_trace(info.strip(), long_c)), flush=True)

if __name__ == "__main__":
    while True:
        try: main(); break
        except Exception:
            import traceback; print("PANNE, je repars :", traceback.format_exc(), flush=True); time.sleep(3)
