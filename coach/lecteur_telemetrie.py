# -*- coding: utf-8 -*-
"""
Lecteur de télémétrie d'Assetto Corsa EVO — EN LECTURE SEULE.

Comment ça marche, en trois idées :
1. Le jeu, quand il roule, crée trois « fichiers en mémoire » nommés Local\\acevo_pmf_*.
2. Nous les OUVRONS seulement (OpenFileMappingW). Nous ne les CRÉONS jamais :
   le jeu prévient que si un outil tiers crée la mémoire avant lui, il n'en fournit plus
   pour la séance. C'est pour ça qu'on n'utilise pas mmap(tagname=...) de Python, qui la créerait.
3. Nous copions les octets dans les « plans » de structures_acevo.py, et on lit les champs par leur nom.

Jeu fermé => pas de mémoire => le programme dit « pas de données » et ne plante pas.
Utilisation :  python coach\\lecteur_telemetrie.py           (une lecture)
               python coach\\lecteur_telemetrie.py --suivre   (10 lectures par seconde, Ctrl+C pour arrêter)
"""
import ctypes as C
import sys, time
from ctypes import wintypes as W
from structures_acevo import Physique, Graphiques, Statique

FILE_MAP_READ = 0x0004
k32 = C.WinDLL("kernel32", use_last_error=True)
k32.OpenFileMappingW.restype = W.HANDLE
k32.OpenFileMappingW.argtypes = [W.DWORD, W.BOOL, W.LPCWSTR]
k32.MapViewOfFile.restype = C.c_void_p
k32.MapViewOfFile.argtypes = [W.HANDLE, W.DWORD, W.DWORD, W.DWORD, C.c_size_t]
k32.UnmapViewOfFile.argtypes = [C.c_void_p]
k32.CloseHandle.argtypes = [W.HANDLE]

def lire_bloc(nom, plan):
    """Ouvre la mémoire `nom` en lecture, copie une photo de ses octets dans `plan`, referme. None si absente."""
    poignee = k32.OpenFileMappingW(FILE_MAP_READ, False, nom)
    if not poignee:
        return None
    try:
        vue = k32.MapViewOfFile(poignee, FILE_MAP_READ, 0, 0, C.sizeof(plan))
        if not vue:
            return None
        try:
            photo = plan()
            C.memmove(C.addressof(photo), vue, C.sizeof(plan))
            return photo
        finally:
            k32.UnmapViewOfFile(vue)
    finally:
        k32.CloseHandle(poignee)

def lire_tout():
    import nom_circuit as NC
    p = lire_bloc("Local\\acevo_pmf_physics", Physique)
    g = lire_bloc("Local\\acevo_pmf_graphics", Graphiques)
    s = lire_bloc("Local\\acevo_pmf_static", Statique)
    if p is None or g is None:
        return None
    return {

        "vitesse_kmh": round(p.speed_kmh, 1), "gaz": round(p.gas, 3), "frein": round(p.brake, 3),
        "volant": round(p.steer_angle, 3), "rapport": p.gear, "regime": p.rpms,
        "glisse_roues": [round(x, 3) for x in p.wheel_slip],
        "patinage_roues": [round(x, 3) for x in p.slip_ratio],
        "drs_ouvert": bool(g.electronics.is_drs_open), "drs_dispo": bool(g.is_drs_available),
        "ers_charge": round(p.kers_charge, 3), "ers_mode": int(g.electronics.ers_deployment_map),
        "position_tour": round(g.npos, 4),
        "temps_tour_ms": g.current_lap_time_ms, "dernier_tour_ms": g.last_laptime_ms,
        "meilleur_tour_ms": g.best_laptime_ms, "ia_au_volant": bool(p.is_ai_controlled),
        "circuit": NC.circuit(s, g)[0],
        "voitures_actives": g.active_cars,
    }

if __name__ == "__main__":
    suivre = "--suivre" in sys.argv
    while True:
        d = lire_tout()
        print("pas de données (le jeu ne tourne pas)" if d is None else d, flush=True)
        if not suivre:
            break
        time.sleep(0.1)
