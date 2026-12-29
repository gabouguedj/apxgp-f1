# -*- coding: utf-8 -*-
'LA BOÎTE NOIRE .'
import ctypes as C, json, os, subprocess, sys, time
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); D = os.path.join(ICI, "brut"); sys.path.insert(0, os.path.join(A, "coach")); HZ = 60
from lecteur_telemetrie import lire_bloc; from structures_acevo import Physique, Graphiques, Statique; import nom_circuit as NC
ROUES = ("avg", "avd", "arg", "ard")
P1 = ["gas", "brake", "fuel", "gear", "rpms", "steer_angle", "speed_kmh", "drs", "tc", "abs", "kers_charge", "kers_input", "kers_current_kj", "clutch", "heading", "pitch", "roll", "number_of_tyres_out", "air_temp", "road_temp", "air_density", "brake_bias", "final_ff", "ers_recovery_level", "ers_power_level", "drs_available", "drs_enabled", "engine_brake", "current_max_rpm", "water_temp", "turbo_boost", "ballast"]
P3 = ["acc_g", "local_angular_vel", "local_velocity"]; P2 = ["ride_height"]
P4 = ["wheel_slip", "wheel_load", "wheels_pressure", "wheel_angular_speed", "tyre_wear", "tyre_core_temperature", "suspension_travel", "brake_temp", "slip_ratio", "slip_angle", "tyre_temp_i", "tyre_temp_m", "tyre_temp_o", "camber_rad", "fx", "fy", "mz"]
G1 = ["npos", "total_lap_count", "current_lap_time_ms", "last_laptime_ms", "is_valid_lap", "is_drs_available", "steer_degrees", "kers_charge_perc", "kers_current_perc", "current_bhp", "current_torque", "fuel_liter_current_quantity", "status", "is_in_pit_lane", "player_fps", "rpm_percent", "gear_int", "is_change_up_rpm", "is_rpm_limiter_on"]
E1 = ["is_drs_open", "ers_deployment_map", "ers_recharge_map", "is_ers_overtake_mode_on", "is_ers_heat_charging_on", "diff_power_level", "diff_coast_level", "engine_map_level", "tc_level", "abs_level"]
COL = ["t"] + P1 + ["%s_%s" % (k, x) for k in P3 for x in "xyz"] + ["%s_%s" % (k, x) for k in P2 for x in ("av", "ar")] + ["%s_%s" % (k, r) for k in P4 for r in ROUES] + G1 + E1 + ["pos_x", "pos_y", "pos_z"]
def ligne(t):
    p = lire_bloc("Local\\acevo_pmf_physics", Physique); g = lire_bloc("Local\\acevo_pmf_graphics", Graphiques)
    if p is None or g is None: return None, None, None
    e = g.electronics; L = [t] + [float(getattr(p, k)) for k in P1]
    for k in P3 + P2 + P4: L.extend(getattr(p, k))
    L += [float(getattr(g, k)) for k in G1] + [float(getattr(e, k)) for k in E1]
    moi = (g.player_car_id_a, g.player_car_id_b); i = next((j for j in range(min(60, g.active_cars)) if (g.car_ids[j][0], g.car_ids[j][1]) == moi or g.car_ids[j][0] == 7317433090201781333), 0); L += list(g.car_coordinates[i]); return L, p.packet_id, g
def jeu(): import jeu_vivant; return jeu_vivant.ouvert()
def texte(b): return b.decode(errors="replace").strip("\x00 ").split("\x00")[0]
def main(essai=0):
    k = C.WinDLL("kernel32"); m = k.CreateMutexW(None, False, "Atelier_ACE_boite_noire" + ("_essai" if essai else ""))
    if k.GetLastError() == 183:
        t0 = time.time()
        while time.time() - t0 < 180:
            k.CloseHandle(C.c_void_p(m)); time.sleep(1); m = k.CreateMutexW(None, False, "Atelier_ACE_boite_noire" + ("_essai" if essai else ""))
            if k.GetLastError() != 183: break
        else: return
    os.makedirs(D, exist_ok=True); C.windll.winmm.timeBeginPeriod(1); k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)
    reveil = NC.Reveil(); t0 = time.perf_counter(); vu = time.time(); f = None; tampon = []; dernier = None; n = 0; prochain = t0; dj = 0; ouvert = True
    while True:
        t = time.perf_counter()
        if essai and t - t0 > essai: break
        if time.time() - dj > 10:
            dj = time.time(); ouvert = jeu()
            if ouvert: vu = time.time()
            elif time.time() - vu > (12 if n else 240): break
        L, paquet, g = ligne(t - t0) if ouvert else (None, None, None)
        if L is not None and f is None and not essai and not reveil.compte(paquet, g.packet_id): L = None
        if L is not None and paquet != dernier and (g.status or essai):
            dernier = paquet
            if f is None:
                s = lire_bloc("Local\\acevo_pmf_static", Statique); nom = os.path.join(D, ("ESSAI_" if essai else "BN_") + time.strftime("%Y%m%d_%H%M%S")); f = open(nom + ".f32", "ab", buffering=0)
                nc = NC.fiche(s, g); json.dump({"colonnes": COL, "hz": HZ, "debut": time.strftime("%Y-%m-%d %H:%M:%S"), "circuit": nc["circuit"], "trace": nc["trace"], "longueur_m": nc["longueur_m"] or 0, "voiture": texte(g.car_model_name)}, open(nom + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            tampon.append(L); n += 1
            if len(tampon) >= HZ: f.write(np.asarray(tampon, "<f4").tobytes()); os.fsync(f.fileno()); tampon = []
        prochain += 1 / HZ; d = prochain - time.perf_counter()
        if d > 0: time.sleep(d)
        elif d < -1: prochain = time.perf_counter()
    if f:
        if tampon: f.write(np.asarray(tampon, "<f4").tobytes())
        f.close(); print("mesures", n, "en %.0f s" % (time.perf_counter() - t0), "colonnes", len(COL)); return nom
if __name__ == "__main__":
    if sys.argv[1:2] == ["essai"]:
        c0 = time.process_time(); n = main(float(sys.argv[2])); print("processeur : %.1f %% d'un cœur" % (100 * (time.process_time() - c0) / float(sys.argv[2])))
        if n:
            M = np.fromfile(n + ".f32", "<f4").reshape(-1, len(COL)); print(open(n + ".json", encoding="utf-8").read()[-200:])
            print("muets (toujours 0) :", [c for i, c in enumerate(COL) if not M[:, i].any()]); print("vivants :", {c: round(float(np.median(M[:, i])), 3) for i, c in enumerate(COL) if M[:, i].any()})
    else:
        n = main()
        if n:
            with open(os.path.join(ICI, "analyse.log"), "a", encoding="utf-8") as o: o.write(time.strftime("%Y-%m-%d %H:%M:%S ") + os.path.basename(n) + "\n"); subprocess.run([sys.executable.replace("pythonw", "python"), "-B", os.path.join(ICI, "analyser.py")], stdout=o, stderr=o, creationflags=0x08000000 | 0x4000, timeout=600); subprocess.run([sys.executable.replace("pythonw", "python"), "-B", os.path.join(ICI, "verifier_boite.py")], stdout=o, stderr=o, creationflags=0x08000000 | 0x4000, timeout=300)
