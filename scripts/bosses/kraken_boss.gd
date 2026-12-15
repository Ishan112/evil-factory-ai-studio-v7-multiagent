extends "res://scripts/bosses/base_boss.gd"
var phase: int = 1
func _physics_process(_delta: float) -> void:
	if current_health < max_health * 0.5 and phase == 1:
		phase = 2
