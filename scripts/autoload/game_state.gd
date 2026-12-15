extends Node
const SAVE_PATH := "user://save_data.json"
var coins: int = 0
func save_game() -> void:
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify({"coins": coins}))
