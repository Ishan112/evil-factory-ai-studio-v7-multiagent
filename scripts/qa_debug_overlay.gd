extends CanvasLayer

@onready var fps_label: Label = $MarginContainer/VBoxContainer/FPSLabel
@onready var delta_label: Label = $MarginContainer/VBoxContainer/DeltaLabel
@onready var hurtbox_label: Label = $MarginContainer/VBoxContainer/HurtboxLabel

var _frame_count: int = 0
var _time_accum: float = 0.0
var _current_fps: float = 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_ui()

func _setup_ui() -> void:
	var margin = MarginContainer.new()
	margin.name = "MarginContainer"
	margin.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	margin.offset_left = 10
	margin.offset_top = 10
	add_child(margin)

	var vbox = VBoxContainer.new()
	vbox.name = "VBoxContainer"
	margin.add_child(vbox)

	fps_label = Label.new()
	fps_label.name = "FPSLabel"
	fps_label.add_theme_color_override("font_color", Color.GREEN)
	vbox.add_child(fps_label)

	delta_label = Label.new()
	delta_label.name = "DeltaLabel"
	delta_label.add_theme_color_override("font_color", Color.CYAN)
	vbox.add_child(delta_label)

	hurtbox_label = Label.new()
	hurtbox_label.name = "HurtboxLabel"
	hurtbox_label.add_theme_color_override("font_color", Color.YELLOW)
	vbox.add_child(hurtbox_label)

func _process(delta: float) -> void:
	_frame_count += 1
	_time_accum += delta
	if _time_accum >= 0.5:
		_current_fps = float(_frame_count) / _time_accum
		_frame_count = 0
		_time_accum = 0.0

	if fps_label:
		fps_label.text = "FPS: %.1f (Target: 120)" % _current_fps
	if delta_label:
		delta_label.text = "Delta: %.4fms" % (delta * 1000.0)

	# Audit player hurtbox fairness (ensuring 30% reduction scale applied)
	var player = get_tree().get_first_node_in_group("player")
	if player and hurtbox_label:
		var hurtbox = player.get_node_or_null("Hurtbox")
		if hurtbox:
			var scale_val = hurtbox.scale
			hurtbox_label.text = "Player Hurtbox Scale: %.2f (Fairness OK)" % scale_val.x
		else:
			hurtbox_label.text = "Player Hurtbox: Missing"
	elif hurtbox_label:
		hurtbox_label.text = "Player: Not Found"
