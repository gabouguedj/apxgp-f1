# -*- coding: utf-8 -*-
'PROGRAMMER UNE COURSE DE TEST par fichier .'
import copy, hashlib, json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
def arg(n, d): return type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
CIRCUITS = {"imola_GP": {"modele": "ESSAIS_imola_GP.json", "evenement": "GP Race", "nom": "Imola", "trace": "GP",

    "elements_course": ["content\\tracks\\imola\\containers\\spawnpoints_grid.scene", "content\\tracks\\imola\\containers\\spawnpoints_rolling_start.scene"]}}
VOITURE = "content\\cars\\ks_ferrari_sf_25\\data\\sf25_CarData.car"
PILOTES = [("Pilote", "Modele", "MODE"), ("Rival", "Deux", "RIV2"), ("Rival", "Trois", "RIV3"), ("Rival", "Quatre", "RIV4"), ("Rival", "Cinq", "RIV5")]
import identite
def lire(n): return identite.charger(n)
def ses(j): return j["event_map"]["0"]["session_map"]["0"]
def guid(graine):
    h = hashlib.md5(graine.encode()).hexdigest(); return h, {"a": str(int(h[:16], 16)), "b": str(int(h[16:], 16))}
def tiret(h): return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"
def programmer(nom, circuit, nb_ia, force, minutes, heure, place, dyn=None):
    c = CIRCUITS[circuit]; j = lire("COURSE_nurburgring_24h.json"); e = lire(c["modele"]); s, se = ses(j), ses(e)

    s["scene"] = copy.deepcopy(se["scene"]); s["scene"]["event_name"] = c["evenement"]
    s["scene"]["containers"] = sorted(set(s["scene"]["containers"]) | set(c["elements_course"]))

    j["entrylist"]["competitors"] = copy.deepcopy(e["entrylist"]["competitors"]); j["entrylist"]["cars"] = copy.deepcopy(e["entrylist"]["cars"])
    j["entrylist"]["drivers"] = copy.deepcopy(e["entrylist"]["drivers"]); j["wip_player_car"] = copy.deepcopy(e["wip_player_car"])
    j["event_mutable_data"] = copy.deepcopy(e["event_mutable_data"]); mu = j["event_mutable_data"]["0"]

    s["weather"] = copy.deepcopy(se["weather"]); s["weather"]["initial_date_time"].update(hour=heure, minute=0, second=0); s["weather_type"] = "GameModeSelectionWeatherType_CLEAR"
    if dyn:
        w = s["weather"]; ini = copy.deepcopy(w.pop("static_data")["static_weather"]); ini["is_dynamic_weather"] = True; w["dynamic_data"] = {"initial_weather": ini, "dynamic_weather": dyn}; s["weather_type"] = "GameModeSelectionWeatherType_" + arg("--ciel", "CLEAR"); w["time_multiplier"] = arg("--vitesse", 1.0)

    ia_modele = next(d["ai"] for d in lire("COURSE_nurburgring_24h.json")["entrylist"]["drivers"] if d.get("ai"))
    for i in range(nb_ia):
        p, n, court = PILOTES[i]; cle = tiret(hashlib.md5(("pilote" + nom + str(i)).encode()).hexdigest()); h, pg = guid("voiture" + nom + str(i))
        imm = court + "00" + h[:16] + "-" + h[16:]
        j["entrylist"]["competitors"].append({"competitor_key": cle, "name": f"{p} {n} Team"})
        v = copy.deepcopy(j["entrylist"]["cars"][0]); v.update(competitor_key=cle, registration_key=imm)
        for x in v["car_final_states"]: x["body"]["guid"] = tiret(h); x["body"]["pguid"] = pg
        j["entrylist"]["cars"].append(v)
        d = copy.deepcopy(j["entrylist"]["drivers"][0]); d.update(driver_key=cle, first_name=p, last_name=n, nick_name=court, nation="ITA", overall_strength=force)
        d["ai"] = dict(copy.deepcopy(ia_modele), strength=force, consistency=1.0, accuracy=1.0, mentalStrength=1.0, cornering_push=1.0, traction_skill=1.0); j["entrylist"]["drivers"].append(d)
        mu["cars"].append(dict(copy.deepcopy(mu["cars"][0]), registration_key=imm, assigned_car_number=17 + i))
        mu["session_mutable_data"]["0"]["cars"].append({"registration_key": imm, "usable_driver_keys": [cle], "usable_tyreset_keys": []})
    b = s["specialization"]["base"]; b["starting_position"] = place

    b["session_duration_ms"] = int(minutes * 60000); b["session_laps"] = 0; b["maximum_session_overtime_duration_ms"] = 20000
    return j
def relire(j):
    s = ses(j); b = s["specialization"].get("base", {}); el = j["entrylist"]; w = s["weather"]["initial_date_time"]
    return {"circuit": s["scene"]["track_content_data"]["name"], "trace": s["scene"]["track_layout_name"], "voitures": sorted({x["car_data"] for v in el["cars"] for x in v["car_final_states"]}),
            "voiture_du_menu": j["wip_player_car"]["car_data"], "heure": f"{w.get('hour', 0):02d}:{w.get('minute', 0):02d}", "meteo": s["weather_type"].split("_", 1)[1], "type": j["gamemode_type"], "reglage": s["specialization"]["@type"],
            "pilotes": len(el["drivers"]), "voitures_nb": len(el["cars"]), "numeros_distincts": len({x["body"]["guid"] for v in el["cars"] for x in v["car_final_states"]}), "place_joueur": b.get("starting_position"),
            "forces_ia": [round(d["ai"]["strength"], 3) for d in el["drivers"] if d.get("ai")], "minutes": b["session_duration_ms"] / 60000, "elements": len(s["scene"]["containers"]), "vitesse_horloge": s["weather"].get("time_multiplier"), "dynamique": s["weather"].get("dynamic_data", {}).get("dynamic_weather")}
def main():
    nom = sys.argv[1]; circuit = arg("--circuit", "imola_GP"); nb, force, mn, h = arg("--ia", 1), arg("--force", 1.0), arg("--minutes", 8.0), arg("--heure", 12); place = arg("--place", nb + 1)
    dyn = json.loads(arg("--dynamique", "")) if "--dynamique" in sys.argv else None
    j = programmer(nom, circuit, nb, force, mn, h, place, dyn); c = CIRCUITS[circuit]; dst = os.path.join(ICI, "seances", nom + ".seasondefinition")

    os.chdir(os.path.join(A, "outils")); sys.path.insert(0, os.getcwd())
    import decoder; from google.protobuf import json_format, message_factory
    cls = message_factory.GetMessageClass(decoder.pool.FindMessageTypeByName("SeasonDefinition"))
    m = json_format.ParseDict(j, cls(), descriptor_pool=decoder.pool); open(dst, "wb").write(m.SerializeToString()); json.dump(j, open(dst + ".json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    r = json_format.MessageToDict(decoder.decode(dst, "SeasonDefinition"), preserving_proto_field_name=True, always_print_fields_with_no_presence=True, descriptor_pool=decoder.pool); vu = relire(r); vu_json = relire(json.load(open(dst + ".json", encoding="utf-8")))
    voulu = {"circuit": c["nom"], "trace": c["trace"], "voitures": [VOITURE], "voiture_du_menu": VOITURE, "heure": f"{h:02d}:00", "meteo": arg("--ciel", "CLEAR"), "type": "GameModeType_INSTANT_RACE", "reglage": "type.googleapis.com/InstantRace.Specialization",
             "pilotes": nb + 1, "voitures_nb": nb + 1, "numeros_distincts": nb + 1, "place_joueur": place, "forces_ia": [round(force, 3)] * nb, "minutes": mn}
    ecarts = {k: [v, vu_json.get(k)] for k, v in voulu.items() if vu_json.get(k) != v}
    ecarts.update({"binaire_" + k: [v, vu.get(k)] for k, v in voulu.items() if vu.get(k) != v})
    fiche = {"seance": nom, "pret": not ecarts, "ecrite_le": time.strftime("%Y-%m-%d %H:%M:%S"), "md5": hashlib.md5(open(dst + ".json", "rb").read()).hexdigest(), "demande": voulu, "relu": vu_json, "ecarts": ecarts}
    json.dump(fiche, open(os.path.join(ICI, "fiches_course", nom + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(json.dumps(fiche, ensure_ascii=False, indent=1)); return 0 if not ecarts else 2
if __name__ == "__main__": sys.exit(main())
