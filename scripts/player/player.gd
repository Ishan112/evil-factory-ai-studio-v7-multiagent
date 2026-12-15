extends CharacterBody2D
@export var move_speed: float = 320.0
func _physics_process(_delta: float) -> void:
	velocity = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down") * move_speed
	move_and_slide()
