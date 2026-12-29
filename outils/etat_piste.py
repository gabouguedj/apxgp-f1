import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))

import sys, json
sys.path.insert(0, (_APX_ + '\\coach'))
from lecteur_telemetrie import lire_bloc
from structures_acevo import Graphiques, Statique, Physique
g = lire_bloc("Local\\acevo_pmf_graphics", Graphiques); s = lire_bloc("Local\\acevo_pmf_static", Statique); p = lire_bloc("Local\\acevo_pmf_physics", Physique)
out = {"jeu": g is not None}
if g is not None:
    for k in ("status", "time_of_day_hours", "time_of_day_minutes", "wiper_level", "rain_lights", "air_temperature_c", "active_cars", "npos"):
        if hasattr(g, k): out[k] = getattr(g, k)
if p is not None:
    for k in ("air_temp", "road_temp", "speed_kmh"): 
        if hasattr(p, k): out[k] = round(getattr(p, k), 1)
if s is not None:
    out["circuit"] = s.track.decode(errors="replace").strip("\x00")
    for k in ("starting_grip", "starting_ambient_temperature_c"):
        if hasattr(s, k): out[k] = getattr(s, k)
print(json.dumps(out, ensure_ascii=False, default=str))
