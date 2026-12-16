class_name BulletPool
extends Node2D

## High performance zero-allocation bullet pool for locked 120 FPS target.

@export var pool_capacity: int = 400
@export var bullet_scene: PackedScene

var _pool: Array[Bullet] = []
var _available_bullets: Array[Bullet] = []
var _active_bullets: Array[Bullet] = []

static var instance: BulletPool = null

func _enter_tree() -> void:
	if instance == null:
		instance = self

func _ready() -> void:
	_initialize_pool()

func _initialize_pool() -> void:
	_pool.clear()
	_available_bullets.clear()
	_active_bullets.clear()
	
	_pool.resize(pool_capacity)
	_available_bullets.resize(pool_capacity)
	
	for i in range(pool_capacity):
		var bullet: Bullet
		if bullet_scene:
			bullet = bullet_scene.instantiate() as Bullet
		else:
			bullet = Bullet.new()
			var col := CollisionShape2D.new()
			var circle := CircleShape2D.new()
			circle.radius = 4.0
			col.shape = circle
			bullet.add_child(col)
		
		add_child(bullet)
		bullet.bullet_expired.connect(_on_bullet_expired)
		bullet.bullet_hit.connect(_on_bullet_hit)
		bullet.set_active(false)
		
		_pool[i] = bullet
		_available_bullets[i] = bullet

func spawn_bullet(pos: Vector2, dir: Vector2, speed: float, damage: float, is_player: bool, lifespan: float = 5.0) -> Bullet:
	if _available_bullets.is_empty():
		if not _active_bullets.is_empty():
			var oldest: Bullet = _active_bullets.pop_front()
			oldest.set_active(false)
			_available_bullets.append(oldest)
		else:
			return null
	
	var bullet: Bullet = _available_bullets.pop_back()
	_active_bullets.append(bullet)
	bullet.spawn(pos, dir, speed, damage, is_player, lifespan)
	return bullet

func recycle_bullet(bullet: Bullet) -> void:
	if bullet == null or not bullet.active:
		return
	
	bullet.set_active(false)
	var idx := _active_bullets.find(bullet)
	if idx != -1:
		_active_bullets.remove_at(idx)
		_available_bullets.append(bullet)

func clear_all_bullets() -> void:
	for i in range(_active_bullets.size() - 1, -1, -1):
		var bullet := _active_bullets[i]
		bullet.set_active(false)
		_available_bullets.append(bullet)
	_active_bullets.clear()

func get_active_count() -> int:
	return _active_bullets.size()

func _on_bullet_expired(bullet: Bullet) -> void:
	recycle_bullet(bullet)

func _on_bullet_hit(bullet: Bullet, target: Node2D) -> void:
	if target.has_method("take_damage"):
		target.take_damage(bullet.damage)
	recycle_bullet(bullet)
