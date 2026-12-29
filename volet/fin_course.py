# -*- coding: utf-8 -*-
'LA COURSE EST-ELLE FINIE POUR LUI ? .'
DERNIER = ("waiting_last_lap", "overtime")
FINI = ("waiting_for_pitbox", "end", "over_", "finish")
class Fin:
    def __init__(s): s.raz()
    def raz(s): s.fini = False; s.av = None; s.t = None; s.arret = None; s.cpt = None; s.repart = None; s.abandon = False
    def pas(s, t, statut, phase, stand, v, npos=0.0, tours=0, voulus=0):
        """tours : tours bouclés d'après le jeu ; voulus : tours de la course (0 si au temps)."""
        if statut == 0 or not phase or phase.startswith(("start", "waiting_for_start", "waiting_for_players")): s.raz(); return "rien"
        ligne = (s.av is not None and s.av > 0.85 and npos < 0.15) or (s.cpt is not None and tours > s.cpt)
        if phase == "session" and s.fini and not (voulus and tours >= voulus): s.raz()
        if not s.fini and (phase.startswith(FINI) or (phase.startswith(DERNIER) and ligne) or (voulus and tours >= voulus)): s.fini = True; s.t = t; s.abandon = v < 2 and not ligne and not (voulus and tours >= voulus)
        s.av, s.cpt = npos, tours
        if not s.fini: return "rien"
        s.arret = (s.arret or t) if v < 2 else None
        if statut == 3 or (stand and s.arret and t - s.arret > 1.0): return "fenetre"
        return "bandeau"
def juger():
    f = Fin(); ko = 0; t = [0.0]
    def x(nom, voulu, *a, pas=1, **k):
        nonlocal ko
        for _ in range(pas): t[0] += .3; r = f.pas(t[0], *a, **k)
        ok = r == voulu; ko += not ok; print("OK" if ok else "KO", nom, "->", r)
    x("avant le départ", "rien", 2, "waiting_for_start", True, 0); x("en piste", "rien", 2, "session", False, 200, .5); x("pause en pleine séance", "rien", 3, "session", False, 0, .5); x("passe la ligne en séance", "rien", 2, "session", False, 280, .01, 1)
    x("temps écoulé, finit son tour", "rien", 2, "waiting_last_lap", False, 280, .4, 1); x("pause avant la ligne", "rien", 3, "waiting_last_lap", False, 0, .4, 1); x("presque la ligne", "rien", 2, "waiting_last_lap", False, 280, .99, 1)
    x("il passe la ligne", "bandeau", 2, "waiting_last_lap", False, 280, .003, 2); x("tour de rentrée", "bandeau", 2, "waiting_last_lap", False, 150, .3, 2, pas=40); x("MENU", "fenetre", 3, "waiting_last_lap", False, 0, .3, 2); x("il reprend", "bandeau", 2, "waiting_last_lap", False, 60, .31, 2)
    x("menu principal", "rien", 0, "", False, 0); x("départ de course", "rien", 2, "start_countdown_lights_on", False, 0); x("course", "rien", 2, "session", False, 200, .5); x("course finie aux tours", "bandeau", 2, "session", False, 280, .01, 3, 3); x("pause", "fenetre", 3, "session", False, 0, .1, 3, 3)
    x("autre course", "rien", 2, "start_spawn_on_position", False, 0); x("en course", "rien", 2, "session", False, 90, .5, 3, 5); x("le premier a fini", "rien", 2, "overtime_waiting_for_leader", False, 200, .7, 3, 5); x("il finit", "bandeau", 2, "overtime_waiting_for_leader", False, 260, .01, 4, 5); x("aux stands, arrêté", "fenetre", 2, "ended", True, 0, .02, 4, 5, pas=6); x("recommencer", "rien", 2, "waiting_for_start", True, 0); x("neuve", "rien", 2, "session", False, 100, .1, 0, 5)
    print("échecs :", ko); return ko
if __name__ == "__main__": juger()
