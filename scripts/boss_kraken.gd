extends "res://scripts/bosses/base_boss.gd"

@export var bullet_scene: PackedScene = preload("res://scenes/bullet.tscn")

enum Phase { PHASE_1_LASER_SWARM, PHASE_2_RADIAL_BARRAGE, PHASE_3_ENRAGE }
var current_phase: int = Phase.Phase_1_LASER_SWARM

var attack_timer: float = 0.0
var phase_transition_health_threshold_2: float = 0.66
var phase_transition_health_threshold_3: float = 0.33

func _ready() -> void:
	super._ready()
	max_health = 1200.0
	health = max_health
boss_name = "MECHA-KRAKEN"

func _process(delta: float) -> void:
	super._process(delta)
	if is_defeated:
		return
	
	_check_phase_transitions()
	
	attack_timer += delta
	match current_phase:
		Phase.Phase_1_LASER_SWARM:
			if attack_timer >= 2.0:
				attack_timer = 0.0
				_attack_phase_1()
		Phase.Phase_2_RADIAL_BARRAGE:
			if attack_timer >= 1.5:
				attack_timer = 0.0
				_attack_phase_2()
		Phase.Phase_3_ENRAGE:
			if attack_timer >= 0.8:
				attack_timer = 0.0
				_attack_phase_3()

func _check_phase_transitions() -> void:
	var health_pct = health / max_health
	if current_phase == Phase.Phase_1_LASER_SWARM and health_pct <= phase_transition_health_threshold_2:
		current_phase = Phase.Phase_2_RADIAL_BARRAGE
		_trigger_phase_announcement("PHASE 2: RADIAL BARRAGE")
		max_speed *= 1.25
	elif current_phase == Phase.Phase_2_RADIAL_BARRAGE and health_pct <= phase_transition_health_threshold_3:
		current_phase = Phase.Phase_3_ENRAGE
		_trigger_phase_announcement("PHASE 3: ENRAGE OVERLOAD")
		max_speed *= 1.5

func _attack_phase_1() -> void:
	var player = get_tree().get_first_node_in_group("player")
	if not player:
		return
	for i in range(5):
		var b = bullet_scene.instantiate()
		var angle = global_position.angle_to_point(player.global_position) + deg_to_rad((i - 2) * 15)
		get_tree().root.add_child(b)
		b.global_position = global_position
		b.rotation = angle
		b.velocity = Vector2(cos(angle), sin(angle)) * 300.0

func _attack_phase_2() -> void:
	int count = 16
	for i in range(count):
		var b = bullet_scene.instantiate()
		var angle = (TAU / count) * i + (attack_timer * 2.0)
		get_tree().root.add_child(b)
		b.global_position = global_position
		b.rotation = angle
		b.velocity = Vector2(cos(angle), sin(angle)) * 250.0

func _attack_phase_3() -> void:
	_attack_phase_2()
	_attack_phase_1()

func _trigger_phase_announcement(msg: String) -> void:
	var label = Label.new()
	label.text = msg
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", 24)
	label.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	label.position.y += 100
	get_tree().root.add_child(label)
	
	var tw = create_tween()
	tw.tween_property(label, "modulate:a", 0.0, 2.0)
	tw.tween_callback(label.queue_free)
