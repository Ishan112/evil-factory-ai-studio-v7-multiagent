class_name Player
extends CharacterBody2D

signal health_changed(current: int, max_hp: int)
signal died
signal bomb_placed(position: Vector2)
signal dashed

@export_category("Movement")
@export var move_speed: float = 320.0
@export var acceleration: float = 2400.0
@export var friction: float = 2800.0

@export_category("Dash")
@export var dash_speed: float = 800.0
@export var dash_duration: float = 0.18
@export var dash_cooldown: float = 0.45

@export_category("Stats")
@export var max_health: int = 3
@export var current_health: int = 3
@export var hit_invulnerability_duration: float = 1.0

@export_category("Bomb Specs")
@export var max_bombs: int = 3
@export var bomb_scene: PackedScene

# Input Buffering (150ms buffer window)
const INPUT_BUFFER_WINDOW: float = 0.15
var _dash_buffered_time: float = 0.0
var _bomb_buffered_time: float = 0.0

# Floating Virtual Joystick (Portrait 720x1280)
var _joystick_touch_index: int = -1
var _joystick_center: Vector2 = Vector2.ZERO
var _joystick_vector: Vector2 = Vector2.ZERO
const JOYSTICK_MAX_RADIUS: float = 90.0
const JOYSTICK_DEADZONE_SQ: float = 0.04

# Dynamic States & Timers
var is_dashing: bool = false
var is_invulnerable: bool = false
var _dash_timer: float = 0.0
var _dash_cooldown_timer: float = 0.0
var _invulnerable_timer: float = 0.0
var _dash_direction: Vector2 = Vector2.DOWN
var _active_bombs_count: int = 0
var _last_facing_direction: Vector2 = Vector2.DOWN

@onready var sprite: Sprite2D = $Sprite2D if has_node("Sprite2D") else null
@onready var collision_shape: CollisionShape2D = $CollisionShape2D if has_node("CollisionShape2D") else null

func _ready() -> void:
	current_health = max_health
	add_to_group("player")
	health_changed.emit(current_health, max_health)

func _unhandled_input(event: InputEvent) -> void:
	# Touch input handling for mobile floating joystick
	if event is InputEventScreenTouch:
		var touch := event as InputEventScreenTouch
		if touch.pressed:
			# Capture touch on lower/left movement area
			if touch.position.x < 540.0 and _joystick_touch_index == -1:
				_joystick_touch_index = touch.index
				_joystick_center = touch.position
				_joystick_vector = Vector2.ZERO
		else:
			if touch.index == _joystick_touch_index:
				_joystick_touch_index = -1
				_joystick_vector = Vector2.ZERO

	elif event is InputEventScreenDrag:
		var drag := event as InputEventScreenDrag
		if drag.index == _joystick_touch_index:
			var diff := drag.position - _joystick_center
			if diff.length() > JOYSTICK_MAX_RADIUS:
				diff = diff.normalized() * JOYSTICK_MAX_RADIUS
			_joystick_vector = diff / JOYSTICK_MAX_RADIUS

	# Buffer action presses
	if event.is_action_pressed("dash"):
		_dash_buffered_time = INPUT_BUFFER_WINDOW
	if event.is_action_pressed("place_bomb"):
		_bomb_buffered_time = INPUT_BUFFER_WINDOW

func _process(delta: float) -> void:
	# Decay input buffers
	if _dash_buffered_time > 0.0:
		_dash_buffered_time = max(0.0, _dash_buffered_time - delta)
	if _bomb_buffered_time > 0.0:
		_bomb_buffered_time = max(0.0, _bomb_buffered_time - delta)

	# Desktop action buffer fallbacks
	if Input.is_action_just_pressed("dash"):
		_dash_buffered_time = INPUT_BUFFER_WINDOW
	if Input.is_action_just_pressed("place_bomb"):
		_bomb_buffered_time = INPUT_BUFFER_WINDOW

func _physics_process(delta: float) -> void:
	_update_timers(delta)
	
	var move_input := _get_movement_vector()
	if move_input.length_squared() > JOYSTICK_DEADZONE_SQ:
		_last_facing_direction = move_input.normalized()

	# Consume Dash input buffer if ready
	if _dash_buffered_time > 0.0 and not is_dashing and _dash_cooldown_timer <= 0.0:
		_execute_dash(move_input)
		_dash_buffered_time = 0.0

	# Movement logic optimized for high refresh rate (120Hz)
	if is_dashing:
		velocity = _dash_direction * dash_speed
	else:
		if move_input.length_squared() > JOYSTICK_DEADZONE_SQ:
			velocity = velocity.move_toward(move_input * move_speed, acceleration * delta)
		else:
			velocity = velocity.move_toward(Vector2.ZERO, friction * delta)

	move_and_slide()
	_handle_bomb_kicks()

	# Consume Bomb Placement input buffer
	if _bomb_buffered_time > 0.0 and _active_bombs_count < max_bombs:
		_execute_place_bomb()
		_bomb_buffered_time = 0.0

func _get_movement_vector() -> Vector2:
	if _joystick_touch_index != -1 and _joystick_vector.length_squared() > JOYSTICK_DEADZONE_SQ:
		return _joystick_vector
	var key_dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	return key_dir if key_dir.length() <= 1.0 else key_dir.normalized()

func _execute_dash(input_dir: Vector2) -> void:
	is_dashing = true
	is_invulnerable = true
	_dash_timer = dash_duration
	_dash_cooldown_timer = dash_cooldown
	
	_dash_direction = input_dir.normalized() if input_dir.length_squared() > JOYSTICK_DEADZONE_SQ else _last_facing_direction
	
	dashed.emit()
	var game_state = get_node_or_null("/root/GameState")
	if game_state and game_state.has_method("play_sfx"):
		game_state.play_sfx("dash")

func _update_timers(delta: float) -> void:
	if is_dashing:
		_dash_timer -= delta
		if _dash_timer <= 0.0:
			is_dashing = false
			if _invulnerable_timer <= 0.0:
				is_invulnerable = false

	if _dash_cooldown_timer > 0.0:
		_dash_cooldown_timer -= delta

	if _invulnerable_timer > 0.0:
		_invulnerable_timer -= delta
		if _invulnerable_timer <= 0.0 and not is_dashing:
			is_invulnerable = false

func _execute_place_bomb() -> void:
	var bomb_pos := global_position.snapped(Vector2(32, 32))
	var game_state = get_node_or_null("/root/GameState")
	
	if bomb_scene:
		var bomb := bomb_scene.instantiate() as Node2D
		bomb.global_position = bomb_pos
		get_parent().add_child(bomb)
		_active_bombs_count += 1
		bomb.tree_exited.connect(func(): _active_bombs_count = max(0, _active_bombs_count - 1))
	elif game_state and game_state.has_method("spawn_bomb"):
		game_state.spawn_bomb(bomb_pos)
		_active_bombs_count += 1

	bomb_placed.emit(bomb_pos)
	if game_state and game_state.has_method("play_sfx"):
		game_state.play_sfx("bomb_place")

func _handle_bomb_kicks() -> void:
	for i in range(get_slide_collision_count()):
		var collision := get_slide_collision(i)
		var collider := collision.get_collider()
		if collider and collider.is_in_group("bombs"):
			if collider.has_method("kick"):
				var kick_dir := -collision.get_normal()
				var kick_speed := 500.0 if is_dashing else 300.0
				collider.kick(kick_dir, kick_speed)

func take_damage(amount: int) -> void:
	if is_invulnerable:
		return
	
	current_health = max(0, current_health - amount)
	health_changed.emit(current_health, max_health)
	
	is_invulnerable = true
	_invulnerable_timer = hit_invulnerability_duration
	
	var game_state = get_node_or_null("/root/GameState")
	if game_state and game_state.has_method("play_sfx"):
		game_state.play_sfx("player_hit")
	
	if current_health <= 0:
		die()

func die() -> void:
	died.emit()
	queue_free()
