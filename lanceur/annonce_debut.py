# -*- coding: utf-8 -*-
"""J-85 : attend que la séance lancée par le lanceur soit chargée (le jeu publie la télémétrie, voiture en piste ou au
stand), note ce qui est chargé (circuit, voiture, type de séance), puis fait parler Marco dans la bulle.
Lecture seule de la mémoire partagée. Abandonne au bout de 10 min. Ne fait rien sans MODE_ACTIF."""
import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))
import os, subprocess, sys, time
sys.path.insert(0, (_APX_ + '\\coach'))
from lecteur_telemetrie import lire_bloc
from structures_acevo import Graphiques, Physique, Statique
import nom_circuit as NC
A = (_APX_)
def note(m): open(os.path.join(A, "lanceur", "journal.txt"), "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + m + "\n")
texte = sys.argv[1] if len(sys.argv) > 1 else "Salut Yado, c'est Marco. Si tu me vois, on est prêts."
t0 = time.time(); vu = None; reveil = NC.Reveil()
while time.time() - t0 < 600:
    if not os.path.exists(os.path.join(A, "MODE_ACTIF")): note("annonce : MODE_ACTIF absent, rien dit"); sys.exit(0)
    g = lire_bloc("Local\\acevo_pmf_graphics", Graphiques)
    if g is not None and vu is None:
        vu = time.time(); note(f"annonce : le jeu publie (statut {g.status}) après {vu - t0:.0f} s")
    p = lire_bloc("Local\\acevo_pmf_physics", Physique) if g is not None and g.status == 2 else None
    if p is not None and not reveil.vivant(p, g): time.sleep(0.2); continue
    if g is not None and g.status == 2:
        s = lire_bloc("Local\\acevo_pmf_static", Statique)
        piste, _l, src = NC.circuit(s, g); piste = (piste or "?") + (" (nom pris dans la séance, le jeu ne le dit pas)" if src == "séance" else "")
        note(f"annonce : SÉANCE CHARGÉE après {time.time() - t0:.0f} s : circuit {piste}, voiture {g.car_model_name.decode(errors='replace')}, séance « {getattr(s, 'session_name', b'').decode(errors='replace') if s else '?'} »")
        time.sleep(3)
        try:
            import json; d = json.load(open(os.path.join(A, "lanceur", "accroche_dite.json"), encoding="utf-8"))
            if time.time() - d["epoch"] < 300 and d["texte"] == texte:
                t1 = time.time()
                while d.get("ecran") and not d.get("ecran_fini") and time.time() - t1 < 100:
                    time.sleep(0.5); d = json.load(open(os.path.join(A, "lanceur", "accroche_dite.json"), encoding="utf-8"))
                texte = "On est en piste. À toi !"
        except Exception: pass
        volet = os.path.join(A, "volet", "volet.py")
        cmd = [(_APX_ + '\\.venv\\Scripts\\pythonw.exe'), volet, texte, "--humeur", "content"] if os.path.exists(volet) else \
              [(_APX_ + '\\.venv\\Scripts\\pythonw.exe'), os.path.join(A, "bulle", "bulle.py"), texte]
        if os.path.exists(volet) and len(sys.argv) > 2: cmd += ["--titre", sys.argv[2]]
        if os.path.exists(volet) and len(sys.argv) > 3 and sys.argv[3]: cmd += ["--objectif", sys.argv[3]]
        r = subprocess.run(cmd,
                           capture_output=True, text=True, errors="replace", creationflags=0x08000000)
        note(f"annonce : bulle terminée (code {r.returncode}) {r.stderr[-300:]}"); sys.exit(0)
    time.sleep(2)
note("annonce : aucune séance en piste en 10 min (menu d'accueil ?) : rien dit")
