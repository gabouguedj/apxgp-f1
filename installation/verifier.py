# -*- coding: utf-8 -*-
"""VÉRIFIE TOUTE L'INSTALLATION sans ouvrir le jeu. Chaque ligne : OK, A FAIRE (par le joueur) ou CASSE (à réparer), avec quoi faire.
  python installation\\verifier.py            code 0 : tout est prêt ; 10 : il reste une chose à faire par le joueur ; 1 : quelque chose est cassé
  python installation\\verifier.py --json     la même chose en JSON"""
import glob, importlib, json, os, subprocess, sys, time, traceback
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PY = os.path.join(A, ".venv", "Scripts", "python.exe"); L = []; SANS = 0x08000000 if os.name == "nt" else 0
def dire(quoi, etat, detail=""):
    L.append({"quoi": quoi, "etat": etat, "detail": detail}); "--json" in sys.argv or print("%-8s %s%s" % (etat, quoi, " : " + detail if detail else ""), flush=True)
def lancer(rel, *a, delai=120):
    r = subprocess.run([PY, os.path.join(A, *rel.split("/")), *a], capture_output=True, timeout=delai, creationflags=SANS, env={**os.environ, "PYTHONIOENCODING": "utf-8"}, cwd=A); t = r.stdout.decode("utf-8", "replace").strip()
    try: return json.loads(t.splitlines()[-1]), r
    except Exception: return {"ok": False, "texte": (t[-200:] + " " + r.stderr.decode("utf-8", "replace")[-600:]).strip()}, r
def essai(quoi, f):
    try: d = f(); dire(quoi, "OK", d or "")
    except AssertionError as e: dire(quoi, "CASSE", str(e))
    except Exception as e: dire(quoi, "CASSE", "%s ; %s" % (repr(e), traceback.format_exc().strip().splitlines()[-2].strip()[:200]))
def main():
    dire("Python", "OK" if sys.version_info[:2] == (3, 12) and os.path.normcase(sys.prefix) == os.path.normcase(os.path.join(A, ".venv")) else "CASSE", sys.version.split()[0] + " dans " + sys.prefix)
    for m in ("numpy", "scipy", "pandas", "PIL", "google.protobuf", "comtypes", "psutil", "webview", "piper", "win32file"):
        essai("bibliothèque " + m, lambda m=m: importlib.import_module(m) and "")
    r, _ = lancer("lanceur/precontrole.py")
    for p in r.get("points") or []: dire({"jeu": "Assetto Corsa EVO", "version": "version du jeu", "evoforge": "EvoForge", "plans": "plans du jeu", "joueur": "identité du joueur", "ferme": "jeu fermé"}[p["nom"]], "OK" if p["ok"] else "A FAIRE", p["dit"])
    if not r.get("points"): dire("contrôle avant départ", "CASSE", r.get("texte", ""))
    pret = {p["nom"] for p in r.get("points") or [] if p["ok"]}
    code = "import sys,os,glob,importlib.util\nA=%r\nsys.argv=['x']\nmal=[]\nfor d in ('coach','lanceur','volet','analyseur'): sys.path.insert(0,os.path.join(A,d))\nimport ast\nfor f in sorted(sum([glob.glob(os.path.join(A,d,'*.py')) for d in ('coach','lanceur','volet','analyseur','outils','histoire')],[])):\n  try: ast.parse(open(f,encoding='utf-8').read())\n  except Exception as e: mal.append((os.path.basename(f),repr(e)))\nfor m in ('enregistreur_seance','coach_arbre','commandes_vocales','duels','programme','lecons','points','voix_piper','entrainement','etape_suivante','bulle_virage','bulle_choix','panneau_menu','panneau_resident','tableau_de_bord','traces','aide_memoire','ecran_chargement','enregistreur_video','boite_noire','analyser'):\n  try: __import__(m)\n  except Exception as e: mal.append((m,repr(e)))\nimport json\nprint(json.dumps({'ok':not mal,'mal':mal}))" % A
    def modules():
        x = subprocess.run([PY, "-c", code], capture_output=True, timeout=180, creationflags=SANS, cwd=A); t = x.stdout.decode("utf-8", "replace").strip().splitlines(); assert t, x.stderr.decode("utf-8", "replace")[-400:]; j = json.loads(t[-1]); assert j["ok"], str(j["mal"])[:500]; return "tous se chargent"
    essai("programmes", modules)
    def liste():
        r, _ = lancer("lanceur/entrainement.py", "liste"); assert r.get("ok"), r.get("texte", "")[:400]; C = r.get("circuits") or []; p = [c for c in C if c.get("pret", True)]; assert len(p) >= 30, "%d circuits prêts seulement" % len(p); return "%d circuits prêts" % len(p)
    essai("entraînement", liste)
    if {"plans", "joueur"} <= pret:
        S = os.path.join(A, "lanceur", "seances")
        def seance():
            sys.path.insert(0, os.path.join(A, "lanceur")); import identite; q = identite.lire(); ex = os.path.join(A, "lanceur", "entrainement_choisi.json"); garde = {f: open(f, "rb").read() for f in (ex, os.path.join(A, "lanceur", "entrainement_en_cours.json")) if os.path.exists(f)}
            r, _ = lancer("lanceur/entrainement.py", "preparer", json.dumps({"circuit": "monza", "genre": "libre"})); [open(f, "wb").write(b) for f, b in garde.items()]
            assert r.get("ok"), (r.get("texte", "") + " " + str(r.get("ecarts") or ""))[:400]; t = open(os.path.join(S, "ENTR_monza.seasondefinition.json"), encoding="utf-8").read(); b = open(os.path.join(S, "ENTR_monza.seasondefinition"), "rb").read(); assert "@" not in "".join(x for x in ("@STEAM_ID@", "@CLE_JOUEUR@", "@PRENOM@") if x in t), "repères non remplacés"; assert q["steam"] in t and q["steam"].encode() in b and q["cle"] in t, "identité du joueur absente de la séance"; return "séance de Monza écrite avec ton identité"
        essai("écriture d'un entraînement", seance)
        def duel():
            f = os.path.join(A, "lanceur", "duel_en_cours.json"); g = open(f, "rb").read() if os.path.exists(f) else None; r, _ = lancer("coach/duels.py", "preparer", "imola_50")
            if g is not None: open(f, "wb").write(g)
            assert r.get("ok"), str(r)[:400]; return "course contre l'IA écrite (Imola, premier adversaire)"
        essai("écriture d'une course", duel)
        def carte(): r, _ = lancer("lanceur/seance_a_la_carte.py", "--heure", "18", "--meteo", "pluie"); assert r.get("ok"), str(r)[:400]; return "séance à la carte écrite"
        essai("à la carte", carte)
    def stats(): r, _ = lancer("lanceur/stats_mode.py"); assert r.get("ok"), str(r)[:400]; return ""
    essai("statistiques", stats)
    def joueur(): r, _ = lancer("outils/joueur.py", "voir"); assert r.get("ok"), str(r)[:400]; return "au volant : " + next(j["nom"] for j in r["joueurs"] if j["actif"])
    essai("fiche du joueur", joueur)
    if os.path.exists(os.path.join(A, "voix", "fr_FR-upmc-medium.onnx")):
        def voix():
            c = "import sys;sys.path.insert(0,%r);import voix_piper as V;f,d,m,n=V.synthetiser('Virage suivant, troisième à la corde.',volume=0.5);import os;print(round(d,1),os.path.getsize(f));os.remove(f)" % os.path.join(A, "coach"); x = subprocess.run([PY, "-c", c], capture_output=True, timeout=120, creationflags=SANS); assert x.returncode == 0, x.stderr.decode("utf-8", "replace")[-300:]; return "phrase d'essai fabriquée (%s s)" % x.stdout.decode().split()[0]
        essai("voix de Marco", voix)
    else: dire("voix de Marco", "A FAIRE", "relance INSTALLER.bat avec Internet ; en attendant, la voix de Windows parle")
    def lanceur_():
        c = "import sys;sys.path.insert(0,%r);from app.modules.api import ApiApxgp as X;a=X(demo=False);assert a.lister_jeux()[0]['installe'];import app.main;assert app.main.FICHIER_INTERFACE.is_file();print('ok')" % os.path.join(A, "apxgp"); x = subprocess.run([PY, "-c", c], capture_output=True, timeout=60, creationflags=SANS); assert x.returncode == 0, x.stderr.decode("utf-8", "replace")[-300:]; return ""
    essai("lanceur APXGP", lanceur_)
    c = [x for x in L if x["etat"] == "CASSE"]; f = [x for x in L if x["etat"] == "A FAIRE"]; code_ = 1 if c else 10 if f else 0
    if "--json" in sys.argv: print(json.dumps({"code": code_, "points": L}, ensure_ascii=False))
    else: print("\n" + ("TOUT EST PRÊT. Double-clique sur l'icône « APXGP F1 »." if not code_ else "CASSÉ : %d point(s) à réparer (voir CLAUDE.md, section 6)." % len(c) if c else "INSTALLÉ. Il reste à faire : " + " | ".join(x["detail"] for x in f)))
    return code_
if __name__ == "__main__": sys.exit(main())
