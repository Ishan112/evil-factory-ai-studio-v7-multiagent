extends Control
func _on_play_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/levels/arena_01_foundry.tscn")
func _on_dlc_pressed() -> void:
	DLCManager.mount_dlc_pack("dlc_01_cyber_abyss")
	get_tree().change_scene_to_file("res://dlc_packs/dlc_01_cyber_abyss/scenes/arena_dlc_cyber_abyss.tscn")
