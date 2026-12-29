# -*- coding: utf-8 -*-
'SA PLACE SUR LA PISTE .'
import math
import courbes as CO
JOUEUR = 7317433090201781333
def ma_voiture(g, attendu=None):
    """[x, z] de sa voiture. Une seule voiture en piste : c'est la sienne. Plusieurs : la plus proche de l'endroit où il doit être (point de la ligne de l'IA à son avancement). L'identifiant du joueur ne correspond à aucune voiture dans cette version du jeu."""
    try:
        for i in range(min(60, max(1, g.active_cars))):
            if g.car_ids[i][0] == JOUEUR and abs(g.car_coordinates[i][0]) + abs(g.car_coordinates[i][2]) > 0.01: return [round(g.car_coordinates[i][0], 2), round(g.car_coordinates[i][2], 2)]
    except Exception: pass
    n = min(60, max(1, g.active_cars)); L = [(g.car_coordinates[i][0], g.car_coordinates[i][2]) for i in range(n)]; L = [q for q in L if abs(q[0]) + abs(q[1]) > 0.01]
    if len(L) == 1: return [round(L[0][0], 2), round(L[0][1], 2)]
    if not L or not attendu: return None
    q = min(L, key=lambda q: math.hypot(q[0] - attendu[0], q[1] - attendu[1])); return [round(q[0], 2), round(q[1], 2)] if math.hypot(q[0] - attendu[0], q[1] - attendu[1]) < 25 else None
def sens(K):
    """+1 si le virage tourne dans le sens (x -> z) positif, -1 sinon, mesuré autour de la corde."""
    x, z, c = K["x"], K["z"], int(K["marques"]["corde"]); a, b = max(1, c - 8), min(len(x) - 2, c + 6); u = (x[a] - x[a - 1], z[a] - z[a - 1]); v = (x[b + 1] - x[b], z[b + 1] - z[b]); return 1 if u[0] * v[1] - u[1] * v[0] >= 0 else -1
def ecarts(buf, f, L, K):
    """Son écart de côté avec la ligne de l'IA, tous les 5 m (None où il n'est pas passé)."""
    a, N = CO.fenetre(f, L); P = [(((e["npos"] - a + .5) % 1.0 - .5) * L / CO.PAS, e["x"], e["z"]) for e in buf if e.get("x") is not None]; P = [p for p in P if -3 <= p[0] <= N + 2]; s = sens(K); X, Z = K["x"], K["z"]; out = []
    if len(P) < 8: return [None] * N
    for i in range(N):
        i0, i1 = max(0, i - 1), min(N - 1, i + 1); tx, tz = X[i1] - X[i0], Z[i1] - Z[i0]; g = math.hypot(tx, tz) or 1; tx, tz = tx / g, tz / g; best = None
        for p in P:
            if abs(p[0] - i) > 3: continue
            dx, dz = p[1] - X[i], p[2] - Z[i]; av = abs(dx * tx + dz * tz)
            if best is None or av < best[0]: best = (av, -(dz * tx - dx * tz) * s)
        out.append(None if best is None or best[0] > 4 or abs(best[1]) > 20 else round(best[1], 2))
    return out
FAUTES = {("entree", -1): "place_dedans", ("entree", 1): "place_dehors", ("corde", 1): "corde_loin", ("corde", -1): "corde_coupee", ("sortie", -1): "sortie_serree", ("sortie", 1): "sortie_large"}
def noter(a, E, mq):
    """Range a["place"] (une feuille par phase), a["ecarts"], et la note « trace » : moitié le volant (ancienne note de trajectoire), moitié la place. 50 cm de tolérance, puis 20 points par mètre [C]."""
    P = {}; M = mesures(E, mq) if E and mq else {}
    for mo, e in M.items():
        if e is None: continue
        n = round(max(15, 100 - max(0, abs(e) - .5) * 20)); P[mo] = {"note": n, "code": FAUTES[mo, 1 if e > 0 else -1] if n < 85 else None, "valeur": e, "unite": "cote"}
    a["place"] = P; a["ecarts"] = E if P else None; t = a["sujets"].get("trajectoire"); v = [p["note"] for p in P.values()]
    a["sujets"]["trace"] = t if not v else round(sum(v) / len(v)) if t is None else round((t + sum(v) / len(v)) / 2)
def mesures(E, mq):
    """{entree, corde, sortie} : son écart en mètres, ou None."""
    def moy(a, b): v = [x for x in E[max(0, int(round(a))):max(0, int(round(b)) + 1)] if x is not None]; return round(sum(v) / len(v), 1) if v else None
    t, c, s = mq["tourne"], mq["corde"], mq["sortie"]; return {"entree": moy(t - 3, t), "corde": moy(c - 1, c + 1), "sortie": moy(s - 2, s + 1)}
