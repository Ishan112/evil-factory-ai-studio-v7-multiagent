extends Node2D
class_name Arena

@export var boss_scene: PackedScene = preload("res://scenes/boss_kraken.tscn")
@export var player_scene: PackedScene = preload("res://scenes/player.tscn")

@onready var hud: Control = $HUDLayer/HUD
@onready var boss_spawn_point: Marker2D = $BossSpawnPoint
@onready var player_spawn_point: Marker2D = $PlayerSpawnPoint

var current_boss: Node2D = null
var current_player: Node2D = null

func _ready() -> void:
	_spawn_boss()
	_spawn_player()
	if hud:
		hud.connect("restart_requested", Callable(self, "_on_restart_requested"))
		hud.connect("menu_requested", Callable(self, "_on_menu_requested"))

func _spawn_boss() -> void:
	if boss_scene:
		current_boss = boss_scene.instantiate()
		current_boss.global_position = boss_spawn_point.global_position
		add_child(current_boss)
		if current_boss.has_signal("health_changed") and hud:
			current_boss.connect("health_changed", Callable(hud, "_on_boss_health_changed"))
		if current_boss.has_signal("boss_defeated"):
			current_boss.connect("boss_defeated", Callable(self, "_on_boss_defeated"))

func _spawn_player() -> void:
	if player_scene:
		current_player = player_scene.instantiate()
		current_player.global_position = player_spawn_point.global_position
		add_child(current_player)
		if current_player.has_signal("player_died"):
			current_player.connect("player_died", Callable(self, "_on_player_died"))

func _on_boss_defeated() -> void:
	if hud:
		hud.show_victory()

func _on_player_died() -> void:
	if hud:
		hud.show_game_over()

func _on_restart_requested() -> void:
	get_tree().reload_current_scene()

func _on_menu_requested() -> void:
	get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")
