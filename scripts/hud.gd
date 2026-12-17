extends Control
class_name HUD

signal restart_requested
signal menu_requested

@onready var boss_hp_bar: ProgressBar = $BossHPBar
@onready var score_label: Label = $ScoreLabel
@onready var fps_toggle_btn: Button = $FPSToggleButton
@onready var game_over_panel: Panel = $GameOverPanel
@onready var restart_button: Button = $GameOverPanel/VBoxContainer/RestartButton
@onready var menu_button: Button = $GameOverPanel/VBoxContainer/MenuButton
@onready var plant_bomb_btn: Button = $PlantBombButton

var is_120fps: bool = true

func _ready() -> void:
	if fps_toggle_btn:
		fps_toggle_btn.connect("pressed", Callable(self, "_on_fps_toggle_pressed"))
	if restart_button:
		restart_button.connect("pressed", Callable(self, "_on_restart_pressed"))
	if menu_button:
		menu_button.connect("pressed", Callable(self, "_on_menu_pressed"))
	update_fps_display()

func _on_boss_health_changed(current_hp: float, max_hp: float) -> void:
	if boss_hp_bar:
		boss_hp_bar.max_value = max_hp
		boss_hp_bar.value = current_hp

func _on_fps_toggle_pressed() -> void:
	is_120fps = !is_120fps
	if is_120fps:
		Engine.max_fps = 120
	else:
		Engine.max_fps = 60
	update_fps_display()

func update_fps_display() -> void:
	if fps_toggle_btn:
		fps_toggle_btn.text = "FPS: " + str(Engine.max_fps)

func show_game_over() -> void:
	if game_over_panel:
		game_over_panel.visible = true
		var label = game_over_panel.get_node_or_null("VBoxContainer/GameOverLabel")
		if label:
			label.text = "DEFEATED"

func show_victory() -> void:
	if game_over_panel:
		game_over_panel.visible = true
		var label = game_over_panel.get_node_or_null("VBoxContainer/GameOverLabel")
		if label:
			label.text = "VICTORY!"

func _on_restart_pressed() -> void:
	emit_signal("restart_requested")

func _on_menu_pressed() -> void:
	emit_signal("menu_requested")
