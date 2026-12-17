class_name DLCManager
extends Node

signal dlc_loaded(dlc_id: String)
signal dlc_unlocked(dlc_id: String)
signal boss_rush_started(mode_data: Dictionary)
signal wave_completed(wave_index: int, total_waves: int)
signal boss_rush_completed(score: int)

const DLC_DIR := "res://dlc_packs/"
const BOSS_RUSH_DATA_PATH := "res://data/dlc_boss_rush_ex.json"

var loaded_dlcs: Dictionary = {}
var current_boss_rush: Dictionary = {}
var current_wave_index: int = 0
var is_boss_rush_active: bool = false
var boss_rush_score: int = 0

func _ready() -> void:
	scan_and_load_dlcs()
	load_boss_rush_data()

func scan_and_load_dlcs() -> Array[String]:
	var found_dlcs: Array[String] = []
	var dir := DirAccess.open(DLC_DIR)
	if dir:
		dir.list_dir_begin()
		var file_name := dir.get_next()
		while file_name != "":
			if dir.current_is_dir() and not file_name.begins_with("."):
				var manifest_path := DLC_DIR + file_name + "/dlc_manifest.json"
				if FileAccess.file_exists(manifest_path):
					load_dlc_from_manifest(manifest_path)
					found_dlcs.append(file_name)
			file_name = dir.get_next()
		dir.list_dir_end()
	return found_dlcs

func load_dlc_from_manifest(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file:
		var content := file.get_as_text()
		file.close()
		var json := JSON.new()
		if json.parse(content) == OK:
			var data: Dictionary = json.get_data()
			var dlc_id: String = data.get("dlc_id", path.get_base_dir().get_file())
			loaded_dlcs[dlc_id] = data
			dlc_loaded.emit(dlc_id)
			return data
	return {}

func load_boss_rush_data() -> Dictionary:
	if not FileAccess.file_exists(BOSS_RUSH_DATA_PATH):
		push_warning("Boss Rush data file not found at: " + BOSS_RUSH_DATA_PATH)
		return {}

	var file := FileAccess.open(BOSS_RUSH_DATA_PATH, FileAccess.READ)
	if file:
		var content := file.get_as_text()
		file.close()
		var json := JSON.new()
		if json.parse(content) == OK:
			var data: Dictionary = json.get_data()
			loaded_dlcs["dlc_boss_rush_ex"] = data
			dlc_loaded.emit("dlc_boss_rush_ex")
			return data
	return {}

func is_dlc_unlocked(dlc_id: String) -> bool:
	if loaded_dlcs.has(dlc_id):
		return loaded_dlcs[dlc_id].get("is_unlocked", true)
	return false

func start_boss_rush() -> bool:
	if not loaded_dlcs.has("dlc_boss_rush_ex"):
		load_boss_rush_data()

	current_boss_rush = loaded_dlcs.get("dlc_boss_rush_ex", {})
	if current_boss_rush.is_empty():
		push_error("Failed to start Boss Rush EX: Data missing.")
		return false

	current_wave_index = 0
	is_boss_rush_active = true
	boss_rush_score = 0
	boss_rush_started.emit(current_boss_rush)
	return true

func get_current_wave() -> Dictionary:
	if not is_boss_rush_active or current_boss_rush.is_empty():
		return {}

	var waves: Array = current_boss_rush.get("waves", [])
	if current_wave_index >= 0 and current_wave_index < waves.size():
		return waves[current_wave_index]
	return {}

func advance_wave(wave_score: int = 1000) -> Dictionary:
	if not is_boss_rush_active:
		return {}

	boss_rush_score += wave_score
	var waves: Array = current_boss_rush.get("waves", [])
	wave_completed.emit(current_wave_index + 1, waves.size())

	current_wave_index += 1
	if current_wave_index >= waves.size():
		is_boss_rush_active = false
		boss_rush_completed.emit(boss_rush_score)
		return {}

	return waves[current_wave_index]

func get_secret_boss_info(boss_id: String) -> Dictionary:
	if not loaded_dlcs.has("dlc_boss_rush_ex"):
		return {}

	var secret_bosses: Array = loaded_dlcs["dlc_boss_rush_ex"].get("secret_bosses", [])
	for boss in secret_bosses:
		if boss.get("id") == boss_id:
			return boss
	return {}

func get_available_dlcs() -> Array[Dictionary]:
	var dlc_list: Array[Dictionary] = []
	for key in loaded_dlcs.keys():
		dlc_list.append(loaded_dlcs[key])
	return dlc_list
