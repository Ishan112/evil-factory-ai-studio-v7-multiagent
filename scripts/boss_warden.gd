class_name BossWarden
extends CharacterBody2D

signal boss_damaged(current_hp: float, max_hp: float)
signal boss_died()
signal time_dilation_changed(factor: float)
signal time_rewind_started()

@export var max_health: float = 1600.0
@export var current_health: float = 1600.0
@export var move_speed: float = 140.0
@export var phase2_hp_threshold: float = 0.5

enum State { IDLE, CHRONO_DASH, TIME_DILATION, REWIND, RADIAL_BURST, TIME_STOP, DEAD }
var current_state: State = State.IDLE

var is_phase2: bool = false
var state_timer: float = 0.0
var target_player: Node2D = null

# Rewind tracking
var health_history: Array[float] = []
var position_history: Array[Vector2] = []
var max_history_frames: int = 300

# Dilation Aura
var is_time_dilated: bool = false
var time_scale_factor: float = 1.0

@onready var sprite: Sprite2D = $Sprite2D if has_node("Sprite2D") else null

func _ready() -> void:
	add_to_group("bosses")
	add_to_group("enemies")
	current_health = max_health
	_find_player()

func _find_player() -> void:
	var players = get_tree().get_nodes_in_group("player")
	if players.size() > 0:
		target_player = players[0]

func _physics_process(delta: float) -> void:
	if current_state == State.DEAD:
		return

	if not is_instance_valid(target_player):
		_find_player()

	_record_history()
	state_timer -= delta
	_update_state_machine(delta)
	move_and_slide()

func _record_history() -> void:
	if current_state == State.REWIND:
		return

	health_history.append(current_health)
	position_history.append(global_position)

	if health_history.size() > max_history_frames:
		health_history.pop_front()
		position_history.pop_front()

func _update_state_machine(delta: float) -> void:
	match current_state:
		State.IDLE:
			velocity = velocity.move_toward(Vector2.ZERO, 250.0 * delta)
			if state_timer <= 0:
				_choose_next_attack()

		State.CHRONO_DASH:
			if state_timer <= 0:
				current_state = State.IDLE
				state_timer = 0.4

		State.TIME_DILATION:
			velocity = Vector2.ZERO
			if state_timer <= 0:
				_end_time_dilation()

		State.REWIND:
			velocity = Vector2.ZERO
			_perform_rewind_step()
			if state_timer <= 0 or position_history.size() == 0:
				_end_rewind()

		State.RADIAL_BURST:
			velocity = Vector2.ZERO
			if state_timer <= 0:
				current_state = State.IDLE
				state_timer = 0.8

		State.TIME_STOP:
			velocity = Vector2.ZERO
			if state_timer <= 0:
				current_state = State.IDLE
				state_timer = 1.2

func _choose_next_attack() -> void:
	if current_health <= 0:
		return

	if not is_phase2 and (current_health / max_health) <= phase2_hp_threshold:
		_enter_phase_2()

	var roll = randf()
	if is_phase2 and _should_trigger_rewind() and randf() < 0.4:
		_start_rewind()
		return

	if roll < 0.3:
		_start_chrono_dash()
	elif roll < 0.55:
		_start_time_dilation()
	elif roll < 0.8:
		_start_radial_burst()
	else:
		_start_time_stop()

func _enter_phase_2() -> void:
	is_phase2 = true
	move_speed *= 1.25
	if sprite:
		sprite.modulate = Color(0.4, 0.6, 1.0)
	_start_time_dilation()

func _start_chrono_dash() -> void:
	current_state = State.CHRONO_DASH
	state_timer = 0.5
	if is_instance_valid(target_player):
		var dir = (target_player.global_position - global_position).normalized()
		velocity = dir * (move_speed * 4.0)

func _start_time_dilation() -> void:
	current_state = State.TIME_DILATION
	state_timer = 3.5
	is_time_dilated = true
	time_scale_factor = 0.5 if is_phase2 else 0.7
	time_dilation_changed.emit(time_scale_factor)

func _end_time_dilation() -> void:
	is_time_dilated = false
	time_scale_factor = 1.0
	time_dilation_changed.emit(1.0)
	current_state = State.IDLE
	state_timer = 0.6

func _should_trigger_rewind() -> bool:
	if health_history.size() < 60:
		return false
	var hp_past = health_history[0]
	return (hp_past - current_health) > (max_health * 0.15)

func _start_rewind() -> void:
	current_state = State.REWIND
	state_timer = 1.0
	time_rewind_started.emit()
	if sprite:
		sprite.modulate = Color(0.8, 0.9, 1.0, 0.6)

func _perform_rewind_step() -> void:
	var steps = 3
	for i in range(steps):
		if position_history.size() > 0:
			global_position = position_history.pop_back()
		if health_history.size() > 0:
			var past_hp = health_history.pop_back()
			current_health = lerp(current_health, past_hp, 0.1)
			boss_damaged.emit(current_health, max_health)

func _end_rewind() -> void:
	current_state = State.IDLE
	state_timer = 1.0
	if sprite:
		sprite.modulate = Color(0.4, 0.6, 1.0) if is_phase2 else Color.WHITE

func _start_radial_burst() -> void:
	current_state = State.RADIAL_BURST
	state_timer = 1.5
	var wave_count = 3 if is_phase2 else 2
	for wave in range(wave_count):
		get_tree().create_timer(wave * 0.4).timeout.connect(func():
			if current_state != State.DEAD:
				_fire_clock_radial_ring(wave * 0.15)
		)

func _fire_clock_radial_ring(angle_offset: float) -> void:
	var count = 16
	var bullet_pool = get_tree().get_first_node_in_group("bullet_pool")
	for i in range(count):
		var angle = angle_offset + (i * (TAU / count))
		var dir = Vector2.RIGHT.rotated(angle)
		if bullet_pool and bullet_pool.has_method("spawn_bullet"):
			bullet_pool.spawn_bullet(global_position, dir, 220.0, 12.0, false)

func _start_time_stop() -> void:
	current_state = State.TIME_STOP
	state_timer = 2.0
	var game_state = get_node_or_null("/root/GameState")
	if game_state and game_state.has_method("apply_time_stop"):
		game_state.apply_time_stop(1.5)

	for i in range(6):
		var angle = i * (TAU / 6.0)
		var offset = Vector2.RIGHT.rotated(angle) * 120.0
		_spawn_chrono_rift(global_position + offset)

func _spawn_chrono_rift(pos: Vector2) -> void:
	var rift = Area2D.new()
	rift.global_position = pos
	rift.add_to_group("enemy_hazards")
	get_parent().add_child(rift)

	get_tree().create_timer(1.8).timeout.connect(func():
		if is_instance_valid(rift):
			var bullet_pool = get_tree().get_first_node_in_group("bullet_pool")
			if bullet_pool and bullet_pool.has_method("spawn_bullet"):
				for i in range(4):
					var dir = Vector2.RIGHT.rotated(i * (TAU / 4.0))
					bullet_pool.spawn_bullet(rift.global_position, dir, 300.0, 18.0, false)
			rift.queue_free()
	)

func take_damage(amount: float) -> void:
	if current_state == State.DEAD or current_state == State.REWIND:
		return

	current_health = max(0.0, current_health - amount)
	boss_damaged.emit(current_health, max_health)

	if sprite:
		var original_modulate = sprite.modulate
		sprite.modulate = Color.CYAN
		var tween = create_tween()
		tween.tween_property(sprite, "modulate", original_modulate, 0.08)

	if current_health <= 0.0:
		_die()

func _die() -> void:
	current_state = State.DEAD
	velocity = Vector2.ZERO
	if is_time_dilated:
		_end_time_dilation()
	boss_died.emit()
	queue_free()
