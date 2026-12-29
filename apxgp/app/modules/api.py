# -*- coding: utf-8 -*-
"""Le lien entre les pages (app/ui) et les programmes. Tout ce qui n'a pas de « _ » devant est visible depuis la page : n'ajoute rien de public sans raison.
Départ d'une partie, deux étapes : « controle » (lanceur/precontrole.py) puis « jeu » (lanceur/lancer_mode_marco.py ouvre Assetto Corsa EVO par Steam)."""
from __future__ import annotations
import ctypes, json, logging, logging.handlers, os, queue, subprocess, threading, time
from datetime import datetime
from pathlib import Path
from app.modules.commun_windows import dossier_donnees, est_windows, processus_en_cours
from app.modules import pilote
APXGP = Path(__file__).resolve().parents[2]; RACINE = APXGP.parent; journal = logging.getLogger("apxgp.api"); SANS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PY = RACINE / ".venv" / "Scripts" / "python.exe"; PYW = RACINE / ".venv" / "Scripts" / "pythonw.exe"; ETAPES = ("controle", "jeu")
DEPARTS = {"ac_evo_entrainement": ("Entraînement", "--entrainement"), "ac_evo_duel": ("Course contre l'IA", "--duel"), "ac_evo_carte": ("À la carte", "ACE_a_la_carte")}
TUILE = {"id": "carriere_f1", "nom": "Carrière F1", "sous_titre": "Assetto Corsa EVO · avec Marco", "couleur_hex": "#FF2D55", "volant_conseille": "fx_pro", "fond": None, "jeu_base": "ac_evo"}
SUJETS = ("trajectoires", "freinage", "gaz", "ers_drs", "chronos", "rappels")
def configurer_journal(niveau: int = logging.INFO) -> Path:
    d = dossier_donnees() / "journal"; d.mkdir(parents=True, exist_ok=True); f = d / "apxgp.log"; r = logging.getLogger("apxgp")
    if not any(isinstance(h, logging.handlers.RotatingFileHandler) for h in r.handlers):
        g = logging.handlers.RotatingFileHandler(f, maxBytes=1_000_000, backupCount=5, encoding="utf-8"); g.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s : %(message)s")); r.addHandler(g)
    r.setLevel(niveau); return f
def _duree(s: float) -> str: m = int(s // 60); return f"{m // 60} h {m % 60:02d}" if m >= 60 else f"{m} min"
class ApiApxgp:
    def __init__(self, demo: bool | None = None):
        self._demo = (not est_windows() or os.environ.get("APXGP_DEMO") == "1") if demo is None else demo
        self._fenetre = None; self._agrandie = False; self._quitter_confirme = False; self._verrou = threading.Lock(); self._active = False; self._annulation = threading.Event(); self._arret = threading.Event()
        self._attente = None; self._decisions: queue.Queue = queue.Queue(); self._choix = dossier_donnees() / "dernier_choix.json"; self._coach = RACINE / "coach" / "reglages_coach.json"
    # ------------------------------------------------ les pages
    def lister_jeux(self) -> list: return [dict(TUILE, installe=True if self._demo else PY.is_file())]
    def lister_volants(self) -> list: return [{"id": "fx_pro", "nom": "Ton volant", "type": "formule"}]
    def mode_demo(self) -> bool: return self._demo
    def dernier_choix(self):
        try: d = json.loads(self._choix.read_text(encoding="utf-8")); return {"jeu_id": "carriere_f1", "volant_id": "fx_pro"} if d else None
        except (OSError, ValueError): return None
    def _script(self, chemin: str, *a: str, delai: int = 30) -> dict:
        """Lance un programme du dossier et rend sa dernière ligne, du JSON. {ok: False, texte} sinon, et le détail dans le journal."""
        f = RACINE / chemin
        if not (PY.is_file() and f.is_file()): journal.error("absent : %s ou %s", PY, f); return {"ok": False, "texte": "APXGP n'est pas bien installé : relance INSTALLER.bat"}
        try:
            r = subprocess.run([str(PY), str(f), *a], capture_output=True, timeout=delai, creationflags=SANS, env={**os.environ, "PYTHONIOENCODING": "utf-8"}); t = r.stdout.decode("utf-8", "replace").strip()
            try: return json.loads(t.splitlines()[-1])
            except (ValueError, IndexError): journal.error("%s %s : code %s, sortie %r, erreur %s", chemin, a[:1], r.returncode, t[-300:], r.stderr.decode("utf-8", "replace")[-1500:]); return {"ok": False, "texte": "Un programme d'APXGP s'est arrêté : le détail est dans le journal"}
        except (OSError, subprocess.SubprocessError) as e: journal.error("%s %s : %s", chemin, a[:1], e); return {"ok": False, "texte": "Un programme d'APXGP n'a pas répondu à temps"}
    def stats_mode_marco(self) -> dict:
        r = self._script("lanceur/stats_mode.py"); return r if r.get("ok") else {"ok": True, "stats": {}, "chapitre": {}, "points_faibles": []}
    def lire_reglages_coach(self) -> dict:
        r = {"volume": 100, "bavardage": "normal", "sujets": {k: True for k in SUJETS}}
        try:
            d = json.loads(self._coach.read_text(encoding="utf-8")); r["volume"] = max(0, min(100, int(d.get("volume", 100)))); r["bavardage"] = d.get("bavardage") if d.get("bavardage") in ("discret", "normal", "bavard") else "normal"
            r["sujets"].update({k: bool(v) for k, v in (d.get("sujets") or {}).items() if k in SUJETS})
        except (OSError, ValueError, TypeError, AttributeError): pass
        return r
    def ecrire_reglages_coach(self, reglages: dict) -> dict:
        try:
            d = reglages if isinstance(reglages, dict) else {}; av = {}
            try: av = json.loads(self._coach.read_text(encoding="utf-8"))
            except (OSError, ValueError): pass
            n = {**av, "volume": max(0, min(100, int(d.get("volume", 100)))), "bavardage": d.get("bavardage") if d.get("bavardage") in ("discret", "normal", "bavard") else "normal", "sujets": {**(av.get("sujets") or {}), **{k: bool((d.get("sujets") or {}).get(k, True)) for k in SUJETS}}}
            t = self._coach.with_suffix(".tmp"); t.write_text(json.dumps(n, ensure_ascii=False, indent=2), encoding="utf-8"); os.replace(t, self._coach); return {"ok": True}
        except (OSError, ValueError, TypeError) as e: journal.warning("réglages du coach : %s", e); return {"ok": False, "message": "Réglages de Marco non enregistrés"}
    def preparer_a_la_carte(self, heure: int, minute: int, meteo: str) -> dict:
        r = self._script("lanceur/seance_a_la_carte.py", "--heure", str(int(heure)), "--minute", str(int(minute)), "--meteo", meteo if meteo in ("soleil", "nuages", "pluie") else "soleil"); return r if r.get("ok") else {"ok": False, "message": r.get("texte") or "Séance à la carte non écrite"}
    def preparer_entrainement(self, numero: int) -> dict:
        try: n = max(0, int(numero)); (RACINE / "lanceur" / "entrainement_choisi.json").write_text(json.dumps({"numero": n}), encoding="utf-8"); return {"ok": True, "numero": n}
        except (OSError, ValueError, TypeError): return {"ok": False}
    def _page(self, nom: str) -> dict:
        if not nom or any(c in nom for c in "/\\:") or nom.startswith("."): return {"ok": False, "texte": "Séance inconnue"}
        try: return json.loads((RACINE / "analyseur" / "pages" / f"{nom}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError): return {"ok": False, "texte": "Pas encore de séance analysée"}
    def analyse_seances(self) -> dict: return self._page("INDEX")
    def analyse_seance(self, identifiant: str) -> dict: return self._page(str(identifiant))
    def entrainement_liste(self) -> dict: return self._script("lanceur/entrainement.py", "liste", delai=90)
    def ecole_liste(self) -> dict: return self._script("lanceur/entrainement.py", "ecole", delai=60)
    def entrainement_objectif(self, demande: dict) -> dict: return self._script("lanceur/entrainement.py", "objectif", json.dumps(demande, ensure_ascii=False))
    def entrainement_lancer(self, demande: dict) -> dict: return self._script("lanceur/entrainement.py", "preparer", json.dumps(demande, ensure_ascii=False), delai=60)
    def programme_etat(self, minutes: int = 0) -> dict: return self._script("coach/programme.py", "etat", str(int(minutes or 0)), delai=60)
    def programme_lancer(self, etape: int) -> dict: return self._script("coach/programme.py", "lancer", str(int(etape)), delai=60)
    def preparer_duel(self, identifiant: str) -> dict: return self._script("coach/duels.py", "preparer", str(identifiant), delai=60)
    def lister_setups(self, circuit: str) -> dict: return {"ok": False, "texte": "Le réglage de la voiture se choisit dans le jeu"}
    def choisir_setup(self, circuit: str, identifiant: str) -> dict: return {"ok": False, "texte": "Le réglage de la voiture se choisit dans le jeu"}
    def reglage_essai(self, action: str) -> dict: return self._script("analyseur/conseiller.py", action, delai=60) if action in ("essayer", "continuer", "arreter", "etat") else {"ok": False, "texte": "Action inconnue"}
    def medaille_vue(self) -> dict:
        if PY.is_file(): subprocess.run([str(PY), str(RACINE / "lanceur" / "medailles.py"), "vue"], capture_output=True, timeout=15, creationflags=SANS)
        return {"ok": True}
    def joueur(self, nom: str = "voir") -> dict: return self._script("outils/joueur.py", str(nom), delai=60 if nom == "voir" else 420) if str(nom) in ("voir", "yado", "invite") else {"ok": False, "texte": "Je ne connais pas ce joueur"}
    def ouvrir_enregistrements(self) -> dict:
        try:
            b = ctypes.create_unicode_buffer(300); ctypes.windll.shell32.SHGetFolderPathW(None, 14, None, 0, b); d = os.path.join(b.value or os.path.join(os.path.expanduser("~"), "Videos"), "Carriere F1"); os.makedirs(d, exist_ok=True); os.startfile(d); return {"ok": True, "dossier": d}
        except Exception as e: return {"ok": False, "message": "Le dossier des vidéos ne s'ouvre pas : %s" % e}  # noqa: BLE001
    # ------------------------------------------------ le départ
    def lancer_sequence(self, jeu_id: str, volant_id: str = "") -> dict:
        if jeu_id not in DEPARTS: return {"ok": False, "message": "Choisis d'abord un entraînement ou une course"}
        with self._verrou:
            if self._active: return {"ok": False, "message": "Un départ est déjà en cours"}
            self._active = True; self._annulation = threading.Event(); self._attente = None; self._decisions = queue.Queue()
        try: self._choix.write_text(json.dumps({"jeu_id": jeu_id, "date": datetime.now().isoformat(timespec="seconds")}), encoding="utf-8")
        except OSError: pass
        journal.info("=== Départ demandé : %s ===", jeu_id); threading.Thread(target=self._derouler, args=(jeu_id,), daemon=True).start(); return {"ok": True}
    def reessayer_etape(self, etape: str) -> dict: return self._decider(etape, "reessayer")
    def ignorer_etape(self, etape: str) -> dict: return self._decider(etape, "ignorer")
    def annuler(self) -> dict:
        with self._verrou:
            if not self._active: return {"ok": False, "message": "Aucun départ en cours"}
            self._annulation.set()
            if self._attente is not None: self._attente = None; self._decisions.put("annuler")
        return {"ok": True}
    def _decider(self, etape: str, quoi: str) -> dict:
        with self._verrou:
            if self._attente != etape: return {"ok": False, "message": "Cette étape n'attend rien"}
            self._attente = None; self._decisions.put(quoi)
        return {"ok": True}
    def _derouler(self, jeu_id: str) -> None:
        fin = (False, "Départ interrompu")
        try: fin = self._etapes(jeu_id)
        except Exception as e: journal.exception("départ"); fin = (False, f"Erreur imprévue : {e}")  # noqa: BLE001
        finally:
            with self._verrou: self._active = False; self._attente = None
            self._emettre("onFin", {"ok": fin[0], "message": fin[1]})
        if fin[0]: self._apres(jeu_id)
    def _etapes(self, jeu_id: str) -> tuple:
        for e in ETAPES:
            while True:
                if self._annulation.is_set(): return False, "Lancement annulé"
                self._etape(e, "en_cours", {"controle": "Je vérifie que tout est prêt…", "jeu": "Ouverture d'Assetto Corsa EVO…"}[e]); ok, dit = self._faire(e, jeu_id)
                if self._annulation.is_set(): return False, "Lancement annulé"
                if ok: self._etape(e, "ok", dit); break
                with self._verrou: self._attente = e
                self._etape(e, "echec", dit); q = None
                while q is None:
                    try: q = self._decisions.get(timeout=.5)
                    except queue.Empty: q = "annuler" if self._annulation.is_set() or self._arret.is_set() else None
                if q == "annuler": return False, "Lancement annulé"
                if q == "ignorer":
                    self._etape(e, "ignore", "Étape ignorée")
                    if e == "jeu": return False, "Départ terminé sans ouvrir le jeu"
                    break
        return True, "Assetto Corsa EVO est lancé. Bonne course !"
    def _faire(self, e: str, jeu_id: str) -> tuple:
        if self._demo: time.sleep(1); return True, "[DÉMO] rien n'est lancé"
        if e == "controle": r = self._script("lanceur/precontrole.py", delai=60); return bool(r.get("ok")), str(r.get("texte") or "Contrôle impossible")
        j = {"id": jeu_id, "processus": ["AssettoCorsaEVO.exe"]}
        if pilote.jeu_tourne(j, processus_en_cours): return False, "Le jeu est déjà ouvert : ferme-le, puis réessaie"
        L = RACINE / "lanceur" / "journal.txt"; avant = L.stat().st_size if L.is_file() else 0
        try: p = subprocess.Popen([str(PYW), str(RACINE / "lanceur" / "lancer_mode_marco.py"), DEPARTS[jeu_id][1]], cwd=str(RACINE / "lanceur"))
        except OSError as x: return False, f"Le départ n'a pas pu se faire : {x}"
        t0 = time.time()
        while time.time() - t0 < 150:
            if self._annulation.wait(1): return False, "Annulé"
            if pilote.jeu_tourne(j, processus_en_cours): return True, "Le jeu est ouvert"
            if p.poll() not in (None, 0):
                try: d = L.read_bytes()[avant:].decode("utf-8", "replace").strip().splitlines()[-1][20:]
                except (OSError, IndexError): d = "code %s" % p.returncode
                return False, "Départ refusé : " + d
        return False, "Le jeu ne s'est pas ouvert en deux minutes et demie. Regarde si Steam affiche une question."
    # ------------------------------------------------ la fenêtre
    def quitter(self) -> dict:
        self._quitter_confirme = True; self._arret.set(); self._annulation.set()
        if self._fenetre is not None: self._fenetre.destroy()
        return {"ok": True}
    def _attacher_fenetre(self, f) -> None: self._fenetre = f
    def _emettre(self, fonction: str, d: dict) -> None:
        journal.info("page : %s %s", fonction, d)
        if self._fenetre is None: return
        try: self._fenetre.evaluate_js(f"window.apxgp && window.apxgp.{fonction} && window.apxgp.{fonction}({json.dumps(d, ensure_ascii=False)})")
        except Exception: journal.exception("page injoignable")  # noqa: BLE001
    def _etape(self, e: str, statut: str, message: str) -> None: self._emettre("onEtape", {"etape": e, "statut": statut, "message": message})
    def _apres(self, jeu_id: str) -> None:
        if self._fenetre is not None: m = threading.Timer(3, self._reduire); m.daemon = True; m.start()
        if self._demo: return
        def fini(s: float) -> None:
            if self._fenetre is not None:
                try: self._fenetre.maximize() if self._agrandie else self._fenetre.restore(); self._fenetre.show()
                except Exception: journal.exception("fenêtre")  # noqa: BLE001
            self._emettre("onSessionTerminee", {"jeu_id": jeu_id, "duree_s": round(s), "message": f"Session terminée — {_duree(s)}"})
        pilote.surveiller_jusqu_a_fermeture({"id": jeu_id, "processus": ["AssettoCorsaEVO.exe"]}, fini, self._arret, intervalle_s=3, grace_s=10, lister=processus_en_cours)
    def _reduire(self) -> None:
        self._agrandie = "Maximized" in str(getattr(getattr(self._fenetre, "native", None), "WindowState", ""))
        try: self._fenetre.minimize()
        except Exception: journal.exception("fenêtre")  # noqa: BLE001
