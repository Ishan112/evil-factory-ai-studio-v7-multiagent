class_name BossValkyrie
extends CharacterBody2D

signal boss_damaged(current_hp: float, max_hp: float)
signal boss_died()
signal laser_sweep_started()
signal laser_sweep_ended()

@export var max_health: float = 1200.0
@export var current_health: float = 1200.0
@export var move_speed: float = 180.0
@export var phase2_hp_threshold: float = 0.5

enum State { IDLE, MOVING, DASHING, LASER_SWEEP, FIREBALL_BURST, PILLAR_SUMMON, DEAD }
var current_state: State = State.IDLE

var is_phase2: bool = false
var state_timer: float = 0.0
var attack_cooldown: float = 2.0
var target_player: Node2D = null

# Laser sweep variables
var laser_angle: float = 0.0
var laser_sweep_speed: float = 2.0
var is_laser_active: bool = false
var laser_length: float = 600.0

# Visuals & pillars
@onready var sprite: Sprite2D = $Sprite2D if has_node("Sprite2D") else null
@onready var collision: CollisionShape2D = $CollisionShape2D if has_node("CollisionShape2D") else null
var spawned_pillars: Array[Node2D] = []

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

	state_timer -= delta
	_update_state_machine(delta)
	move_and_slide()

func _update_state_machine(delta: float) -> void:
	match current_state:
		State.IDLE:
			velocity = velocity.move_toward(Vector2.ZERO, 300.0 * delta)
			if state_timer <= 0:
				_choose_next_attack()

		State.MOVING:
			if is_instance_valid(target_player):
				var dir = (target_player.global_position - global_position).normalized()
				velocity = dir * move_speed
				if global_position.distance_to(target_player.global_position) < 150.0 or state_timer <= 0:
					_choose_next_attack()
			else:
				velocity = Vector2.ZERO

		State.DASHING:
			if state_timer <= 0:
				current_state = State.IDLE
				state_timer = 0.5

		State.LASER_SWEEP:
			velocity = Vector2.ZERO
			laser_angle += laser_sweep_speed * delta
			queue_redraw()
			if state_timer <= 0:
				_stop_laser_sweep()

		State.FIREBALL_BURST:
			velocity = Vector2.ZERO
			if state_timer <= 0:
				current_state = State.IDLE
				state_timer = 1.0

		State.PILLAR_SUMMON:
			velocity = Vector2.ZERO
			if state_timer <= 0:
				current_state = State.IDLE
				state_timer = 1.0

func _choose_next_attack() -> void:
	if current_health <= 0:
		return

	var roll = randf()
	if not is_phase2 and (current_health / max_health) <= phase2_hp_threshold:
		_enter_phase_2()

	if is_phase2 and randf() < 0.3 and spawned_pillars.size() < 3:
		_start_pillar_summon()
	elif roll < 0.35:
		_start_dash_attack()
	elif roll < 0.7:
		_start_fireball_burst()
	else:
		_start_laser_sweep()

func _enter_phase_2() -> void:
	is_phase2 = true
	move_speed *= 1.3
	laser_sweep_speed *= 1.4
	if sprite:
		sprite.modulate = Color(1.0, 0.4, 0.2)
	_start_pillar_summon()

func _start_dash_attack() -> void:
	current_state = State.DASHING
	state_timer = 0.6
	if is_instance_valid(target_player):
		var dash_dir = (target_player.global_position - global_position).normalized()
		velocity = dash_dir * (move_speed * 3.5)

func _start_fireball_burst() -> void:
	current_state = State.FIREBALL_BURST
	state_timer = 1.2
	var count = 12 if is_phase2 else 8
	var base_angle = randf() * TAU
	for i in range(count):
		var angle = base_angle + (i * (TAU / count))
		var dir = Vector2.RIGHT.rotated(angle)
		_spawn_fireball(global_position, dir)

func _start_laser_sweep() -> void:
	current_state = State.LASER_SWEEP
	state_timer = 3.0
	is_laser_active = true
	laser_angle = randf() * TAU
	laser_sweep_started.emit()

func _stop_laser_sweep() -> void:
	is_laser_active = false
	queue_redraw()
	laser_sweep_ended.emit()
	current_state = State.IDLE
	state_timer = 1.0

func _start_pillar_summon() -> void:
	current_state = State.PILLAR_SUMMON
	state_timer = 1.0
	_spawn_pyro_pillar()

func _spawn_fireball(spawn_pos: Vector2, direction: Vector2) -> void:
	var bullet_pool = get_tree().get_first_node_in_group("bullet_pool")
	if bullet_pool and bullet_pool.has_method("spawn_bullet"):
		bullet_pool.spawn_bullet(spawn_pos, direction, 280.0, 15.0, false)
	else:
		var area = Area2D.new()
		area.global_position = spawn_pos
		area.add_to_group("enemy_bullets")
		get_parent().add_child(area)

func _spawn_pyro_pillar() -> void:
	var center = global_position
	var offset = Vector2(randf_range(-150, 150), randf_range(-150, 150))
	var pillar_pos = center + offset

	var pillar = Node2D.new()
	pillar.name = "PyroPillar"
	pillar.global_position = pillar_pos
	pillar.add_to_group("destructible_pillars")
	get_parent().add_child(pillar)
	spawned_pillars.append(pillar)
	pillar.tree_exited.connect(func(): spawned_pillars.erase(pillar))

func take_damage(amount: float) -> void:
	if current_state == State.DEAD:
		return

	current_health = max(0.0, current_health - amount)
	boss_damaged.emit(current_health, max_health)

	if sprite:
		var original_modulate = sprite.modulate
		sprite.modulate = Color.WHITE
		var tween = create_tween()
		tween.tween_property(sprite, "modulate", original_modulate, 0.1)

	if current_health <= 0.0:
		_die()

func _die() -> void:
	current_state = State.DEAD
	velocity = Vector2.ZERO
	boss_died.emit()
	queue_free()

func _draw() -> void:
	if is_laser_active:
		var end_point = Vector2.RIGHT.rotated(laser_angle) * laser_length
		draw_line(Vector2.ZERO, end_point, Color(1.0, 0.2, 0.1, 0.8), 6.0)
		draw_line(Vector2.ZERO, end_point, Color(1.0, 0.9, 0.4, 0.9), 2.0)
