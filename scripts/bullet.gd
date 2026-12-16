class_name Bullet
extends Area2D

signal bullet_hit(bullet: Bullet, target: Node2D)
signal bullet_expired(bullet: Bullet)

@export var speed: float = 400.0
@export var damage: float = 10.0
@export var is_player_bullet: bool = false
@export var lifespan: float = 5.0

var direction: Vector2 = Vector2.ZERO
var active: bool = false
var time_alive: float = 0.0

# 720x1280 portrait mode arena bounds with safety margin
const BOUNDS_LEFT: float = -100.0
const BOUNDS_RIGHT: float = 820.0
const BOUNDS_TOP: float = -100.0
const BOUNDS_BOTTOM: float = 1380.0

func _ready() -> void:
	body_entered.connect(_on_body_entered)
	area_entered.connect(_on_area_entered)
	set_active(false)

func set_active(p_active: bool) -> void:
	active = p_active
	visible = p_active
	set_process(p_active)
	set_physics_process(p_active)
	monitoring = p_active
	monitorable = p_active
	
	if not p_active:
		direction = Vector2.ZERO
		time_alive = 0.0
		global_position = Vector2(-9999.0, -9999.0)

func spawn(pos: Vector2, dir: Vector2, p_speed: float, p_damage: float, p_is_player_bullet: bool, p_lifespan: float = 5.0) -> void:
	global_position = pos
	direction = dir.normalized()
	speed = p_speed
	damage = p_damage
	is_player_bullet = p_is_player_bullet
	lifespan = p_lifespan
	time_alive = 0.0
	set_active(true)

func _physics_process(delta: float) -> void:
	if not active:
		return
	
	global_position += direction * speed * delta
	time_alive += delta
	
	if time_alive >= lifespan or _is_out_of_bounds():
		bullet_expired.emit(self)

func _is_out_of_bounds() -> bool:
	var pos := global_position
	return pos.x < BOUNDS_LEFT or pos.x > BOUNDS_RIGHT or pos.y < BOUNDS_TOP or pos.y > BOUNDS_BOTTOM

func _on_body_entered(body: Node2D) -> void:
	if not active:
		return
	bullet_hit.emit(self, body)

func _on_area_entered(area: Area2D) -> void:
	if not active or area == self:
		return
	bullet_hit.emit(self, area)
