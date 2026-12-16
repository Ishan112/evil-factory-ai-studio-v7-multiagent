class_name Bomb
extends CharacterBody2D

signal exploded(position: Vector2, damage: float, radius: float)

@export var fuse_time: float = 2.0
@export var damage: float = 50.0
@export var blast_radius: float = 80.0
@export var friction: float = 600.0
@export var initial_velocity: Vector2 = Vector2.ZERO
@export var hit_stop_duration: float = 0.04

@onready var sprite: Sprite2D = $Sprite2D
@onready var blast_area: Area2D = $BlastArea
@onready var blast_shape: CollisionShape2D = $BlastArea/CollisionShape2D
@onready var sfx_player: AudioStreamPlayer2D = $AudioStreamPlayer2D

var _fuse_remaining: float = 0.0
var _is_exploding: bool = false
var _blink_timer: float = 0.0

func _ready() -> void:
	velocity = initial_velocity
	_fuse_remaining = fuse_time
	_setup_blast_shape()

func _setup_blast_shape() -> void:
	if blast_shape:
		if blast_shape.shape is CircleShape2D:
			(blast_shape.shape as CircleShape2D).radius = blast_radius
		else:
			var new_circle = CircleShape2D.new()
			new_circle.radius = blast_radius
			blast_shape.shape = new_circle

func _physics_process(delta: float) -> void:
	if _is_exploding:
		return
	
	# Slide friction
	if velocity.length() > 0.0:
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
		move_and_slide()
	
	# Fuse timer
	_fuse_remaining -= delta
	_update_blink(delta)
	
	if _fuse_remaining <= 0.0:
		explode()

func _update_blink(delta: float) -> void:
	if not sprite:
		return
	_blink_timer += delta
	var progress: float = 1.0 - maxf(0.0, _fuse_remaining / maxf(0.001, fuse_time))
	var blink_speed: float = lerpf(4.0, 28.0, progress * progress)
	var flash: float = sin(_blink_timer * blink_speed)
	
	if flash > 0.0:
		sprite.modulate = Color(1.0, 1.0, 1.0, 1.0)
	else:
		sprite.modulate = Color(1.0, 0.25, 0.25, 1.0)

func push(force: Vector2) -> void:
	velocity = force

func explode() -> void:
	if _is_exploding:
		return
	_is_exploding = true
	
	# Hit-stop freeze frame effect
	await _apply_hit_stop(hit_stop_duration)
	
	# Audio SFX
	if sfx_player and sfx_player.stream:
		sfx_player.play()
	
	# Blast damage application
	_deal_blast_damage()
	
	exploded.emit(global_position, damage, blast_radius)
	
	if sprite:
		sprite.visible = false
	
	if sfx_player and sfx_player.playing:
		await sfx_player.finished
	
	queue_free()

func _apply_hit_stop(duration: float) -> void:
	var prev_scale: float = Engine.time_scale
	Engine.time_scale = 0.05
	await get_tree().create_timer(duration * 0.05, true, false, true).timeout
	Engine.time_scale = prev_scale

func _deal_blast_damage() -> void:
	if not blast_area:
		return
	var bodies: Array[Node2D] = blast_area.get_overlapping_bodies()
	var areas: Array[Area2D] = blast_area.get_overlapping_areas()
	
	var hit_targets: Array[Node] = []
	for body in bodies:
		if body != self and body not in hit_targets:
			hit_targets.append(body)
	for area in areas:
		if area != self and area not in hit_targets:
			hit_targets.append(area)
	
	for target in hit_targets:
		if target.has_method("take_damage"):
			target.take_damage(damage)
		elif target.has_method("apply_damage"):
			target.apply_damage(damage)
		elif target.get_parent() and target.get_parent().has_method("take_damage"):
			target.get_parent().take_damage(damage)
