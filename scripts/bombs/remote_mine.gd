extends "res://scripts/bombs/base_bomb.gd"
@export var knockback_force: float = 450.0
func trigger_remote() -> void:
	queue_free()
