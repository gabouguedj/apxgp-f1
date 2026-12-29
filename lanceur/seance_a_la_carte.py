# -*- coding: utf-8 -*-
'Écrit la séance « à la carte » :'
import json, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
sys.path.insert(0, os.path.join(A, "outils"))
BASE = os.path.join(ICI, "seances", "ACE_crepuscule.seasondefinition")
SORTIE = os.path.join(ICI, "seances", "ACE_a_la_carte.seasondefinition")
METEO = {
    "soleil": {"cloud_coverage": 0.05, "gloominess": 0.0, "precipitation": 0.0, "fog": 0.0, "humidity": 0.45, "initial_global_wetness": 0.0},
    "nuages": {"cloud_coverage": 0.75, "gloominess": 0.35, "precipitation": 0.0, "fog": 0.05, "humidity": 0.6, "initial_global_wetness": 0.0},
    "pluie":  {"cloud_coverage": 0.95, "gloominess": 0.65, "precipitation": 0.6, "fog": 0.15, "humidity": 0.9, "initial_global_wetness": 0.5},
}
TYPE = {"soleil": "GameModeSelectionWeatherType_CLEAR", "nuages": "GameModeSelectionWeatherType_OVERCAST",
        "pluie": "GameModeSelectionWeatherType_RAIN"}
def arg(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
def main():
    sys.path.insert(0, ICI); import identite; identite.fabriquer_base()
    heure = max(6, min(21, int(arg("--heure", 14)))); minute = max(0, min(59, int(arg("--minute", 0))))
    meteo = arg("--meteo", "soleil"); meteo = meteo if meteo in METEO else "soleil"
    cwd = os.getcwd(); os.chdir(os.path.join(A, "outils"))
    try:
        import decoder
        m = decoder.decode(BASE, "SeasonDefinition")
    finally: os.chdir(cwd)
    w = m.event_map[0].session_map[0].weather
    w.initial_date_time.hour = heure; w.initial_date_time.minute = minute
    sw = w.static_data.static_weather
    for k, v in METEO[meteo].items(): setattr(sw, k, v)

    ses = m.event_map[0].session_map[0]
    enum = ses.DESCRIPTOR.fields_by_name["weather_type"].enum_type
    ses.weather_type = enum.values_by_name[TYPE[meteo]].number
    open(SORTIE, "wb").write(m.SerializeToString())
    j = json.load(open(BASE + ".json", encoding="utf-8"))
    def marcher(o):
        if isinstance(o, dict):
            if "initial_date_time" in o: o["initial_date_time"].update({"hour": heure, "minute": minute})
            if "static_weather" in o and isinstance(o["static_weather"], dict): o["static_weather"].update(METEO[meteo])
            if "weather_type" in o: o["weather_type"] = TYPE[meteo]
            for v in o.values(): marcher(v)
        elif isinstance(o, list):
            for v in o: marcher(v)
    marcher(j); json.dump(j, open(SORTIE + ".json", "w", encoding="utf-8"), indent=1)
    relu = decoder.decode(SORTIE, "SeasonDefinition").event_map[0].session_map[0].weather
    print(json.dumps({"ok": True, "seance": "ACE_a_la_carte", "heure": f"{heure:02d}:{minute:02d}", "meteo": meteo,
                      "relu_heure": relu.initial_date_time.hour, "relu_pluie": round(relu.static_data.static_weather.precipitation, 2),
                      "relu_type": decoder.decode(SORTIE, "SeasonDefinition").event_map[0].session_map[0].weather_type},
                     ensure_ascii=False))
if __name__ == "__main__":
    main()
