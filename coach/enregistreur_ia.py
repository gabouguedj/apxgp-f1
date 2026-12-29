# -*- coding: utf-8 -*-
"Enregistreur des IA — LECTURE SEULE de la mémoire partagée d'EVO, toujours muet."
import json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
DOSSIER = os.path.join(ICI, "enregistrements_ia"); STOP = os.path.join(DOSSIER, "STOP")

def arg(n, d): return type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d

def photo_voitures(g):
    """Liste [id, x, y, z] des emplacements occupés (identifiant non nul)."""
    out = []
    for i in range(60):
        a, b = g.car_ids[i][0], g.car_ids[i][1]
        if a == 0 and b == 0: continue
        x, y, z = g.car_coordinates[i]
        out.append([f"{a}-{b}", round(x, 2), round(y, 2), round(z, 2)])
    return out

def main():
    from lecteur_telemetrie import lire_bloc
    from structures_acevo import Graphiques, Statique
    os.makedirs(DOSSIER, exist_ok=True)
    minutes, hz = arg("--minutes", 240.0), arg("--hz", 20.0)
    import nom_circuit as NC
    periode, debut, f, a_roule, absent_depuis = 1.0 / hz, time.time(), None, False, None; ici = (None, None); vu_nom = 0.0; fige = None
    while time.time() - debut < minutes * 60 and not os.path.exists(STOP):
        t0 = time.time()
        g = lire_bloc("Local\\acevo_pmf_graphics", Graphiques)
        if g is None:
            absent_depuis = absent_depuis or t0
            if a_roule and t0 - absent_depuis > 180: break
            time.sleep(1); continue
        absent_depuis = None
        if g.status != 2:
            time.sleep(0.25); continue
        cle = (g.packet_id, g.npos, g.current_lap_time_ms, tuple(g.car_coordinates[0]))
        if cle == fige: time.sleep(max(0.0, periode - (time.time() - t0))); continue
        fige = cle
        if f is not None and t0 - vu_nom > 5:
            vu_nom = t0; n_, l_, _ = NC.circuit(lire_bloc("Local\\acevo_pmf_static", Statique), g)
            if n_ and not NC.meme(n_, l_, *ici): f.close(); f = None
        if f is None:
            s = lire_bloc("Local\\acevo_pmf_static", Statique)
            piste, long_, _ = NC.circuit(s, g); piste = piste or "inconnu"; ici = (piste, long_); vu_nom = t0
            nom = time.strftime("%Y%m%d_%H%M%S") + "_" + "".join(c if c.isalnum() else "_" for c in piste) + ".jsonl"
            f = open(os.path.join(DOSSIER, nom), "a", encoding="utf-8")
            f.write(json.dumps({"entete": 1, "circuit": piste, "longueur_m": round(long_, 1) if long_ else None,
                                "hz": hz, "debut": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        a_roule = True
        f.write(json.dumps({"t": round(t0 - debut, 3), "np": round(g.npos, 5), "tl": g.total_lap_count,
                            "pid": f"{g.player_car_id_a}-{g.player_car_id_b}", "n": g.active_cars,
                            "c": photo_voitures(g)}, separators=(",", ":")) + "\n")
        time.sleep(max(0.0, periode - (time.time() - t0)))
    if f: f.close()

if __name__ == "__main__":
    main()
