extends Area2D
@export var fuse_time: float = 2.0
@export var damage: int = 25
func _ready() -> void:
	await get_tree().create_timer(fuse_time).timeout
	queue_free()
