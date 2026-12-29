# -*- coding: utf-8 -*-
"Les « plans » de la mémoire partagée d'Assetto Corsa EVO."
import ctypes as C

f32, i32, u32, i16, u16, i8, u8, u64, b = (C.c_float, C.c_int32, C.c_uint32, C.c_int16,
                                          C.c_uint16, C.c_int8, C.c_uint8, C.c_uint64, C.c_bool)
def tab(t, n): return t * n
def txt(n): return C.c_char * n

class Physique(C.Structure):
    _fields_ = [("packet_id", i32), ("gas", f32), ("brake", f32), ("fuel", f32), ("gear", i32),
        ("rpms", i32), ("steer_angle", f32), ("speed_kmh", f32), ("velocity", tab(f32, 3)),
        ("acc_g", tab(f32, 3)), ("wheel_slip", tab(f32, 4)), ("wheel_load", tab(f32, 4)),
        ("wheels_pressure", tab(f32, 4)), ("wheel_angular_speed", tab(f32, 4)), ("tyre_wear", tab(f32, 4)),
        ("tyre_dirty_level", tab(f32, 4)), ("tyre_core_temperature", tab(f32, 4)), ("camber_rad", tab(f32, 4)),
        ("suspension_travel", tab(f32, 4)), ("drs", f32), ("tc", f32), ("heading", f32), ("pitch", f32),
        ("roll", f32), ("cg_height", f32), ("car_damage", tab(f32, 5)), ("number_of_tyres_out", i32),
        ("pit_limiter_on", i32), ("abs", f32), ("kers_charge", f32), ("kers_input", f32),
        ("auto_shifter_on", i32), ("ride_height", tab(f32, 2)), ("turbo_boost", f32), ("ballast", f32),
        ("air_density", f32), ("air_temp", f32), ("road_temp", f32), ("local_angular_vel", tab(f32, 3)),
        ("final_ff", f32), ("performance_meter", f32), ("engine_brake", i32), ("ers_recovery_level", i32),
        ("ers_power_level", i32), ("ers_heat_charging", i32), ("ers_is_charging", i32), ("kers_current_kj", f32),
        ("drs_available", i32), ("drs_enabled", i32), ("brake_temp", tab(f32, 4)), ("clutch", f32),
        ("tyre_temp_i", tab(f32, 4)), ("tyre_temp_m", tab(f32, 4)), ("tyre_temp_o", tab(f32, 4)),
        ("is_ai_controlled", i32), ("tyre_contact_point", tab(tab(f32, 3), 4)),
        ("tyre_contact_normal", tab(tab(f32, 3), 4)), ("tyre_contact_heading", tab(tab(f32, 3), 4)),
        ("brake_bias", f32), ("local_velocity", tab(f32, 3)), ("p2p_activations", i32), ("p2p_status", i32),
        ("current_max_rpm", i32), ("mz", tab(f32, 4)), ("fx", tab(f32, 4)), ("fy", tab(f32, 4)),
        ("slip_ratio", tab(f32, 4)), ("slip_angle", tab(f32, 4)), ("tcin_action", i32), ("abs_in_action", i32),
        ("suspension_damage", tab(f32, 4)), ("tyre_temp", tab(f32, 4)), ("water_temp", f32),
        ("brake_torque", tab(f32, 4)), ("front_brake_compound", i32), ("rear_brake_compound", i32),
        ("pad_life", tab(f32, 4)), ("disc_life", tab(f32, 4)), ("ignition_on", i32), ("starter_engine_on", i32),
        ("is_engine_running", i32), ("kerb_vibration", f32), ("slip_vibrations", f32), ("road_vibrations", f32),
        ("abs_vibrations", f32)]

class Pneu(C.Structure):
    _fields_ = [("slip", f32), ("lock", b), ("tyre_pressure", f32), ("tyre_temperature_c", f32),
        ("brake_temperature_c", f32), ("brake_pressure", f32), ("tyre_temperature_left", f32),
        ("tyre_temperature_center", f32), ("tyre_temperature_right", f32), ("tyre_compound_front", txt(33)),
        ("tyre_compound_rear", txt(33)), ("tyre_normalized_pressure", f32), ("tyre_normalized_temperature_left", f32),
        ("tyre_normalized_temperature_center", f32), ("tyre_normalized_temperature_right", f32),
        ("brake_normalized_temperature", f32), ("tyre_normalized_temperature_core", f32), ("_pad", tab(u8, 128))]

class Degats(C.Structure):
    _fields_ = [("damage_front", f32), ("damage_rear", f32), ("damage_left", f32), ("damage_right", f32),
        ("damage_center", f32), ("damage_suspension_lf", f32), ("damage_suspension_rf", f32),
        ("damage_suspension_lr", f32), ("damage_suspension_rr", f32), ("_pad", tab(u8, 92))]

class Stand(C.Structure):
    _fields_ = [("damage", i8), ("fuel", i8), ("tyres_lf", i8), ("tyres_rf", i8), ("tyres_lr", i8),
        ("tyres_rr", i8), ("_pad", tab(u8, 58))]

class Electronique(C.Structure):
    _fields_ = [("tc_level", i8), ("tc_cut_level", i8), ("abs_level", i8), ("esc_level", i8), ("ebb_level", i8),
        ("brake_bias", f32), ("engine_map_level", i8), ("turbo_level", f32), ("ers_deployment_map", i8),
        ("ers_recharge_map", f32), ("is_ers_heat_charging_on", b), ("is_ers_overtake_mode_on", b),
        ("is_drs_open", b), ("diff_power_level", i8), ("diff_coast_level", i8), ("front_bump_damper_level", i8),
        ("front_rebound_damper_level", i8), ("rear_bump_damper_level", i8), ("rear_rebound_damper_level", i8),
        ("is_ignition_on", b), ("is_pitlimiter_on", b), ("active_performance_mode", i8), ("_pad", tab(u8, 88))]

class Instruments(C.Structure):
    _fields_ = [("main_light_stage", i8), ("special_light_stage", i8), ("cockpit_light_stage", i8),
        ("wiper_level", i8), ("rain_lights", b), ("direction_light_left", b), ("direction_light_right", b),
        ("flashing_lights", b), ("warning_lights", b), ("selected_display_index", i8),
        ("display_current_page_index", tab(i8, 16)), ("are_headlights_visible", b), ("_pad", tab(u8, 101))]

class Seance(C.Structure):
    _fields_ = [("phase_name", txt(33)), ("time_left", txt(15)), ("time_left_ms", i32), ("wait_time", txt(15)),
        ("total_lap", i32), ("current_lap", i32), ("lights_on", i32), ("lights_mode", i32), ("lap_length_km", f32),
        ("end_session_flag", i32), ("time_to_next_session", txt(15)), ("disconnected_from_server", b),
        ("restart_season_enabled", b), ("ui_enable_drive", b), ("ui_enable_setup", b),
        ("is_ready_to_next_blinking", b), ("show_waiting_for_players", b), ("_pad", tab(u8, 143))]

class Chrono(C.Structure):
    _fields_ = [("current_laptime", txt(15)), ("delta_current", txt(15)), ("delta_current_p", i32),
        ("last_laptime", txt(15)), ("delta_last", txt(15)), ("delta_last_p", i32), ("best_laptime", txt(15)),
        ("ideal_laptime", txt(15)), ("total_time", txt(15)), ("is_invalid", b), ("_pad", tab(u8, 138))]

class Aides(C.Structure):
    _fields_ = [("auto_gear", u8), ("auto_blip", u8), ("auto_clutch", u8), ("auto_clutch_on_start", u8),
        ("manual_ignition_e_start", u8), ("auto_pit_limiter", u8), ("standing_start_assist", u8),
        ("auto_steer", f32), ("arcade_stability_control", f32), ("_pad", tab(u8, 48))]

class Graphiques(C.Structure):
    _fields_ = [("packet_id", i32), ("status", i32), ("focused_car_id_a", u64), ("focused_car_id_b", u64),
        ("player_car_id_a", u64), ("player_car_id_b", u64), ("rpm", u16), ("is_rpm_limiter_on", b),
        ("is_change_up_rpm", b), ("is_change_down_rpm", b), ("tc_active", b), ("abs_active", b), ("esc_active", b),
        ("launch_active", b), ("is_ignition_on", b), ("is_engine_running", b), ("kers_is_charging", b),
        ("is_wrong_way", b), ("is_drs_available", b), ("battery_is_charging", b), ("is_max_kj_per_lap_reached", b),
        ("is_max_charge_kj_per_lap_reached", b), ("display_speed_kmh", i16), ("display_speed_mph", i16),
        ("display_speed_ms", i16), ("pitspeeding_delta", f32), ("gear_int", i16), ("rpm_percent", f32),
        ("gas_percent", f32), ("brake_percent", f32), ("handbrake_percent", f32), ("clutch_percent", f32),
        ("steering_percent", f32), ("ffb_strength", f32), ("car_ffb_multiplier", f32),
        ("water_temperature_percent", f32), ("water_pressure_bar", f32), ("fuel_pressure_bar", f32),
        ("water_temperature_c", i8), ("air_temperature_c", i8), ("oil_temperature_c", f32), ("oil_pressure_bar", f32),
        ("exhaust_temperature_c", f32), ("g_forces_x", f32), ("g_forces_y", f32), ("g_forces_z", f32),
        ("turbo_boost", f32), ("turbo_boost_level", f32), ("turbo_boost_perc", f32), ("steer_degrees", i32),
        ("current_km", f32), ("total_km", u32), ("total_driving_time_s", u32), ("time_of_day_hours", i32),
        ("time_of_day_minutes", i32), ("time_of_day_seconds", i32), ("delta_time_ms", i32),
        ("current_lap_time_ms", i32), ("predicted_lap_time_ms", i32), ("fuel_liter_current_quantity", f32),
        ("fuel_liter_current_quantity_percent", f32), ("fuel_liter_per_km", f32), ("km_per_fuel_liter", f32),
        ("current_torque", f32), ("current_bhp", i32), ("tyre_lf", Pneu), ("tyre_rf", Pneu), ("tyre_lr", Pneu),
        ("tyre_rr", Pneu), ("npos", f32), ("kers_charge_perc", f32), ("kers_current_perc", f32),
        ("control_lock_time", f32), ("car_damage", Degats), ("car_location", i32), ("pit_info", Stand),
        ("fuel_liter_used", f32), ("fuel_liter_per_lap", f32), ("laps_possible_with_fuel", f32),
        ("battery_temperature", f32), ("battery_voltage", f32), ("instantaneous_fuel_liter_per_km", f32),
        ("instantaneous_km_per_fuel_liter", f32), ("gear_rpm_window", f32), ("instrumentation", Instruments),
        ("instrumentation_min_limit", Instruments), ("instrumentation_max_limit", Instruments),
        ("electronics", Electronique), ("electronics_min_limit", Electronique),
        ("electronics_max_limit", Electronique), ("electronics_is_modifiable", Electronique),
        ("total_lap_count", i32), ("current_pos", u32), ("total_drivers", u32), ("last_laptime_ms", i32),
        ("best_laptime_ms", i32), ("flag", i32), ("global_flag", i32), ("max_gears", u32), ("engine_type", i32),
        ("has_kers", b), ("is_last_lap", b), ("performance_mode_name", txt(33)), ("diff_coast_raw_value", f32),
        ("diff_power_raw_value", f32), ("race_cut_gained_time_ms", i32), ("distance_to_deadline", i32),
        ("race_cut_current_delta", f32), ("session_state", Seance), ("timing_state", Chrono),
        ("player_ping", i32), ("player_latency", i32), ("player_cpu_usage", i32), ("player_cpu_usage_avg", i32),
        ("player_qos", i32), ("player_qos_avg", i32), ("player_fps", i32), ("player_fps_avg", i32),
        ("driver_name", txt(33)), ("driver_surname", txt(33)), ("car_model_name", txt(33)),
        ("is_in_pit_box", b), ("is_in_pit_lane", b), ("is_valid_lap", b),
        ("car_coordinates", tab(tab(f32, 3), 60)), ("gap_ahead", f32), ("gap_behind", f32), ("active_cars", u8),
        ("fuel_per_lap", f32), ("fuel_estimated_laps", f32), ("assists_state", Aides), ("max_fuel", f32),
        ("max_turbo_boost", f32), ("use_single_compound", b), ("car_ids", tab(tab(u64, 2), 60))]

class Statique(C.Structure):
    _fields_ = [("sm_version", txt(15)), ("ac_evo_version", txt(15)), ("session", i32), ("session_name", txt(33)),
        ("event_id", u8), ("session_id", u8), ("starting_grip", i32), ("starting_ambient_temperature_c", f32),
        ("starting_ground_temperature_c", f32), ("is_static_weather", b), ("is_timed_race", b), ("is_online", b),
        ("number_of_sessions", i32), ("nation", txt(33)), ("longitude", f32), ("latitude", f32), ("track", txt(33)),
        ("track_configuration", txt(33)), ("track_length_m", f32)]

if __name__ == "__main__":

    for cls, attendu in [(Pneu, 256), (Degats, 128), (Stand, 64)]:
        print(cls.__name__, C.sizeof(cls), "attendu", attendu, "OK" if C.sizeof(cls) == attendu else "ÉCART")
    for cls in (Physique, Graphiques, Statique):
        print(cls.__name__, C.sizeof(cls), "octets")
