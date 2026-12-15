extends CharacterBody2D
@export var max_health: int = 500
var current_health: int
func _ready() -> void:
	current_health = max_health
func take_damage(amount: int) -> void:
	current_health = max(0, current_health - amount)
	if current_health == 0:
		queue_free()
