import os, json, struct, zlib, math, random, wave

FILES = {
    ".gitignore": ".godot/\n*.import\nexport_presets.cfg\nbuilds/\n__pycache__/\n*.pyc\n",
    "project.godot": 'config_version=5\n\n[application]\nconfig/name="Evil Factory Remake"\nrun/main_scene="res://scenes/ui/main_menu.tscn"\nconfig/features=PackedStringArray("4.3", "Mobile")\n\n[autoload]\nGameState="*res://scripts/autoload/game_state.gd"\nDLCManager="*res://scripts/autoload/dlc_manager.gd"\n\n[display]\nwindow/size/viewport_width=720\nwindow/size/viewport_height=1280\nwindow/handheld/orientation=1\n\n[physics]\ncommon/physics_ticks_per_second=120\n',
    "scripts/player/player.gd": 'extends CharacterBody2D\n@export var move_speed: float = 320.0\nfunc _physics_process(_delta: float) -> void:\n\tvelocity = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down") * move_speed\n\tmove_and_slide()\n',
    "scripts/bombs/base_bomb.gd": 'extends Area2D\n@export var fuse_time: float = 2.0\n@export var damage: int = 25\nfunc _ready() -> void:\n\tawait get_tree().create_timer(fuse_time).timeout\n\tqueue_free()\n',
    "scripts/bombs/remote_mine.gd": 'extends "res://scripts/bombs/base_bomb.gd"\n@export var knockback_force: float = 450.0\nfunc trigger_remote() -> void:\n\tqueue_free()\n',
    "scripts/bosses/base_boss.gd": 'extends CharacterBody2D\n@export var max_health: int = 500\nvar current_health: int\nfunc _ready() -> void:\n\tcurrent_health = max_health\nfunc take_damage(amount: int) -> void:\n\tcurrent_health = max(0, current_health - amount)\n\tif current_health == 0:\n\t\tqueue_free()\n',
    "scripts/bosses/kraken_boss.gd": 'extends "res://scripts/bosses/base_boss.gd"\nvar phase: int = 1\nfunc _physics_process(_delta: float) -> void:\n\tif current_health < max_health * 0.5 and phase == 1:\n\t\tphase = 2\n',
    "scripts/autoload/game_state.gd": 'extends Node\nconst SAVE_PATH := "user://save_data.json"\nvar coins: int = 0\nfunc save_game() -> void:\n\tvar f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)\n\tif f: f.store_string(JSON.stringify({"coins": coins}))\n',
    "scripts/autoload/dlc_manager.gd": 'extends Node\nvar mounted_packs: Dictionary = {"dlc_01_cyber_abyss": true}\nfunc mount_dlc_pack(pack_id: String) -> bool:\n\tmounted_packs[pack_id] = true\n\treturn true\nfunc is_dlc_installed(pack_id: String) -> bool:\n\treturn mounted_packs.get(pack_id, false)\n',
    "scripts/ui/main_menu.gd": 'extends Control\nfunc _on_play_pressed() -> void:\n\tget_tree().change_scene_to_file("res://scenes/levels/arena_01_foundry.tscn")\nfunc _on_dlc_pressed() -> void:\n\tDLCManager.mount_dlc_pack("dlc_01_cyber_abyss")\n\tget_tree().change_scene_to_file("res://dlc_packs/dlc_01_cyber_abyss/scenes/arena_dlc_cyber_abyss.tscn")\n',
    "dlc_packs/dlc_01_cyber_abyss/dlc_manifest.json": '{\n  "dlc_id": "dlc_01_cyber_abyss",\n  "title": "Expansion I: Cyber Abyss",\n  "new_boss": "Cyber-Hydra MK-IV"\n}\n',
    "dlc_packs/dlc_01_cyber_abyss/scripts/cyber_hydra_boss.gd": 'extends "res://scripts/bosses/base_boss.gd"\nfunc _ready() -> void:\n\tmax_health = 1200\n\tsuper._ready()\n',
    "store_assets/play_store_listing.md": "# Bomb Foundry: Boss Rush Arcade\n100% original zero-copyright mobile arcade with hot-mountable .pck DLC expansions.\n"
}

for path, content in FILES.items():
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

def make_png(path, w, h, color):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = b"".join(b"\x00" + bytes(color) * w for _ in range(h))
    chunk = lambda t, d: struct.pack("!I", len(d)) + t + d + struct.pack("!I", zlib.crc32(t + d) & 0xffffffff)
    ihdr = struct.pack("!IIBBBBB", w, h, 8, 6, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

make_png("assets/sprites/player_hero.png", 32, 32, [56, 189, 248, 255])
make_png("assets/sprites/boss_kraken.png", 64, 64, [220, 38, 38, 255])
make_png("assets/sprites/bomb_classic.png", 24, 24, [31, 41, 55, 255])
make_png("assets/sprites/app_icon.png", 128, 128, [185, 28, 28, 255])
make_png("dlc_packs/dlc_01_cyber_abyss/assets/boss_cyber_hydra.png", 64, 64, [124, 58, 237, 255])

def make_wav(path, freq=140.0):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(44100)
        samples = [int(math.sin(2 * math.pi * freq * (i / 44100)) * math.exp(-4 * (i / 44100)) * 20000) for i in range(22050)]
        wf.writeframes(b"".join(struct.pack("<h", s) for s in samples))

make_wav("assets/audio/sfx/bomb_explosion.wav", 85.0)
make_wav("assets/audio/sfx/boss_hit.wav", 260.0)
make_wav("assets/audio/music/boss_arena_loop.wav", 110.0)
make_wav("dlc_packs/dlc_01_cyber_abyss/assets/cyber_abyss_theme.wav", 146.8)
print("All project folders, sprites & audio unpacked successfully!")
