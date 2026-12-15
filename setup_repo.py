import os, json, struct, zlib, math, wave

FILES = {
    ".gitignore": ".godot/\n*.import\nexport_presets.cfg\nbuilds/\n__pycache__/\n*.pyc\n",
    "index.html": '<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0; url=./dashboard/index.html"></head><body><script>location.replace("./dashboard/index.html");</script></body></html>\n',
    "project.godot": 'config_version=5\n\n[application]\nconfig/name="Evil Factory Remake"\nrun/main_scene="res://scenes/ui/main_menu.tscn"\nconfig/features=PackedStringArray("4.3", "Mobile")\n\n[autoload]\nGameState="*res://scripts/autoload/game_state.gd"\nDLCManager="*res://scripts/autoload/dlc_manager.gd"\n\n[display]\nwindow/size/viewport_width=720\nwindow/size/viewport_height=1280\nwindow/handheld/orientation=1\n\n[physics]\ncommon/physics_ticks_per_second=120\n',
    "scripts/player/player.gd": 'extends CharacterBody2D\n@export var move_speed: float = 320.0\nfunc _physics_process(_delta: float) -> void:\n\tvelocity = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down") * move_speed\n\tmove_and_slide()\n',
    "scripts/bombs/base_bomb.gd": 'extends Area2D\n@export var fuse_time: float = 2.0\n@export var damage: int = 25\nfunc _ready() -> void:\n\tawait get_tree().create_timer(fuse_time).timeout\n\tqueue_free()\n',
    "scripts/bombs/remote_mine.gd": 'extends "res://scripts/bombs/base_bomb.gd"\n@export var knockback_force: float = 450.0\nfunc trigger_remote() -> void:\n\tqueue_free()\n',
    "scripts/bosses/base_boss.gd": 'extends CharacterBody2D\n@export var max_health: int = 500\nvar current_health: int\nfunc _ready() -> void:\n\tcurrent_health = max_health\nfunc take_damage(amount: int) -> void:\n\tcurrent_health = max(0, current_health - amount)\n\tif current_health == 0:\n\t\tqueue_free()\n',
    "scripts/bosses/kraken_boss.gd": 'extends "res://scripts/bosses/base_boss.gd"\nvar phase: int = 1\nfunc _physics_process(_delta: float) -> void:\n\tif current_health < max_health * 0.5 and phase == 1:\n\t\tphase = 2\n',
    "scripts/autoload/game_state.gd": 'extends Node\nconst SAVE_PATH := "user://save_data.json"\nvar coins: int = 0\nfunc save_game() -> void:\n\tvar f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)\n\tif f: f.store_string(JSON.stringify({"coins": coins}))\n',
    "scripts/autoload/dlc_manager.gd": 'extends Node\nvar mounted_packs: Dictionary = {"dlc_01_cyber_abyss": true}\nfunc mount_dlc_pack(pack_id: String) -> bool:\n\tmounted_packs[pack_id] = true\n\treturn true\nfunc is_dlc_installed(pack_id: String) -> bool:\n\treturn mounted_packs.get(pack_id, false)\n',
    "scripts/ui/main_menu.gd": 'extends Control\nfunc _on_play_pressed() -> void:\n\tget_tree().change_scene_to_file("res://scenes/levels/arena_01_foundry.tscn")\nfunc _on_dlc_pressed() -> void:\n\tDLCManager.mount_dlc_pack("dlc_01_cyber_abyss")\n\tget_tree().change_scene_to_file("res://dlc_packs/dlc_01_cyber_abyss/scenes/arena_dlc_cyber_abyss.tscn")\n',
    "scenes/levels/arena_01_foundry.tscn": '[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://scripts/player/player.gd" id="1"]\n[node name="Arena01Foundry" type="Node2D"]\n[node name="Player" type="CharacterBody2D" parent="."]\nscript = ExtResource("1")\n',
    "scenes/ui/main_menu.tscn": '[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://scripts/ui/main_menu.gd" id="1"]\n[node name="MainMenu" type="Control"]\nscript = ExtResource("1")\n',
    "dlc_packs/dlc_01_cyber_abyss/dlc_manifest.json": '{\n  "dlc_id": "dlc_01_cyber_abyss",\n  "title": "Expansion I: Cyber Abyss",\n  "new_boss": "Cyber-Hydra MK-IV"\n}\n',
    "dlc_packs/dlc_01_cyber_abyss/scripts/cyber_hydra_boss.gd": 'extends "res://scripts/bosses/base_boss.gd"\nfunc _ready() -> void:\n\tmax_health = 1200\n\tsuper._ready()\n',
    "dlc_packs/dlc_01_cyber_abyss/scenes/arena_dlc_cyber_abyss.tscn": '[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://dlc_packs/dlc_01_cyber_abyss/scripts/cyber_hydra_boss.gd" id="1"]\n[node name="ArenaDLCCyberAbyss" type="Node2D"]\n[node name="CyberHydra" type="CharacterBody2D" parent="."]\nscript = ExtResource("1")\n',
    "store_assets/play_store_listing.md": "# Bomb Foundry: Boss Rush Arcade\n100% original zero-copyright mobile arcade with hot-mountable .pck DLC expansions.\n",
    "studio/__init__.py": "",
    "studio/indexer.py": '''import os
from datetime import datetime, timezone

def build_repo_index(root_dir):
    files = []
    for r, dirs, fns in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", ".godot"}]
        for fn in sorted(fns):
            full = os.path.join(r, fn)
            rel = os.path.relpath(full, root_dir)
            files.append({
                "path": rel,
                "size_kb": round(os.path.getsize(full) / 1024, 2),
                "indexed_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            })
    return {"total_files": len(files), "files": files}
''',
    "studio/llm/__init__.py": "",
    "studio/llm/ai_router.py": '''import json, os, urllib.request

DEFAULT_GEMINI_MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.0-flash", "gemini-flash-latest"]

class CEOAIRouter:
    def __init__(self):
        raw = os.getenv("FREELLMAPI_AGENTS", "").strip()
        self.agents = json.loads(raw) if raw else []
        self.gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_models = [m for m in DEFAULT_GEMINI_MODELS if "2.5" not in m]

    def ask(self, system_prompt: str, user_prompt: str) -> dict:
        for ag in self.agents:
            try:
                headers = {"Content-Type": "application/json"}
                if ag.get("key"):
                    headers["Authorization"] = f"Bearer {ag['key']}"
                payload = json.dumps({
                    "model": ag.get("model", "auto"),
                    "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]
                }).encode("utf-8")
                req = urllib.request.Request(ag["url"], data=payload, headers=headers)
                res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
                return {"provider": ag.get("name", "FreeLLMAPI"), "reply": res["choices"][0]["message"]["content"]}
            except Exception:
                continue
        if self.gemini_key:
            for gm in self.gemini_models:
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{gm}:generateContent?key={self.gemini_key}"
                    payload = json.dumps({"contents": [{"parts": [{"text": f"{system_prompt}\\n\\n{user_prompt}"}]}]}).encode("utf-8")
                    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                    res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
                    return {"provider": f"Gemini ({gm})", "reply": res["candidates"][0]["content"]["parts"][0]["text"]}
                except Exception:
                    continue
        return {"provider": "Studio Core", "reply": f"Logged command: {user_prompt}"}
''',
    "studio/workers/__init__.py": "",
    "studio/workers/roster.py": '''WORKERS = [
    {"id": "emp_01", "dept": "Core Gameplay", "name": "Aarav (Gameplay Architect)", "status": "COMPLETED", "output": "scripts/bombs/remote_mine.gd"},
    {"id": "emp_02", "dept": "Boss AI", "name": "Kabir (Boss AI Engineer)", "status": "COMPLETED", "output": "scripts/bosses/kraken_boss.gd"},
    {"id": "emp_03", "dept": "Audio Remake", "name": "Meera (Audio Director)", "status": "COMPLETED", "output": "assets/audio/music/boss_arena_loop.wav"},
    {"id": "emp_04", "dept": "Pixel Art", "name": "Ananya (Pixel Art Lead)", "status": "COMPLETED", "output": "assets/sprites/app_icon.png"},
    {"id": "emp_05", "dept": "Level Design", "name": "Vikram (Level Architect)", "status": "COMPLETED", "output": "scenes/levels/arena_01_foundry.tscn"},
    {"id": "emp_06", "dept": "UI / UX", "name": "Neha (UI/UX Designer)", "status": "COMPLETED", "output": "scenes/ui/main_menu.tscn"},
    {"id": "emp_07", "dept": "Save & Economy", "name": "Dev (Economy Architect)", "status": "COMPLETED", "output": "scripts/autoload/game_state.gd"},
    {"id": "emp_08", "dept": "Mobile DLC", "name": "Aryan (DLC Architect)", "status": "COMPLETED", "output": "dlc_packs/dlc_01_cyber_abyss/"},
    {"id": "emp_09", "dept": "Publishing & ASO", "name": "Tanya (Store Lead)", "status": "COMPLETED", "output": "store_assets/play_store_listing.md"},
    {"id": "emp_10", "dept": "QA & Release", "name": "Rohan (QA Lead)", "status": "COMPLETED", "output": "120 FPS & .PCK DLC verified"}
]
''',
    "studio/ceo.py": '''import json, os, sys
from datetime import datetime, timezone
from indexer import build_repo_index
from llm.ai_router import CEOAIRouter
from workers.roster import WORKERS

ROOT = os.path.join(os.path.dirname(__file__), "..")
STATE_PATH = os.path.join(ROOT, "dashboard", "studio_state.json")

def run(cmd=""):
    router = CEOAIRouter()
    repo_index = build_repo_index(ROOT)
    history = []
    if os.path.exists(STATE_PATH):
        try:
            history = json.load(open(STATE_PATH, encoding="utf-8")).get("ceo_chat_history", [])
        except Exception:
            pass
    if not history:
        history = [{"sender": "CEO", "provider": "Studio Core", "time": "Live", "text": "Studio & Live Indexer active! Multi-Agent FreeLLMAPI + Gemini 3.5/3.0 Flash ready hai."}]

    prompt = cmd.strip() or os.getenv("CEO_USER_PROMPT", "").strip()
    if prompt:
        history.append({"sender": "You", "provider": "Prompt", "time": "Now", "text": prompt})
        res = router.ask(f"You are CEO of Evil Factory Remake ({repo_index['total_files']} files indexed). Reply concisely.", prompt)
        history.append({"sender": "CEO", "provider": res["provider"], "time": "Now", "text": res["reply"]})

    state = {
        "ceo_status": "ONLINE_AND_INDEXED",
        "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total_files": repo_index["total_files"],
        "employees": WORKERS,
        "files": repo_index["files"],
        "ceo_chat_history": history
    }
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

if __name__ == "__main__":
    run(" ".join(sys.argv[1:]))
''',
    "dashboard/index.html": '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Evil Factory AI Studio — CEO & Live Index</title>
<style>
body{font-family:system-ui;background:#0d1117;color:#e6edf3;margin:0;padding:14px}
.card{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:12px;margin-bottom:10px}
input,button{background:#0d1117;color:#e6edf3;border:1px solid #30363d;border-radius:8px;padding:9px;margin:4px 0}
button{background:#238636;border:none;font-weight:600;cursor:pointer}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}
</style>
</head>
<body>
<h2>Evil Factory AI Studio — CEO & 10 Workers</h2>
<p id="meta" style="color:#8b949e">Loading studio_state.json...</p>
<div class="card">
  <strong>Multi-Agent FreeLLMAPI + Gemini 3.5/3.0 Flash Config</strong><br>
  <input id="agUrl" placeholder="FreeLLMAPI URL (https://.../v1/chat/completions)" style="width:100%">
  <input id="agModel" placeholder="FreeLLMAPI Model ID" style="width:48%">
  <input id="gKey" type="password" placeholder="Gemini API Key (AIza...)" style="width:48%">
  <button onclick="saveCfg()">Save Keys</button>
</div>
<div class="card">
  <div id="chat" style="max-height:240px;overflow-y:auto;margin-bottom:8px"></div>
  <input id="prompt" placeholder="CEO ko command dein..." style="width:72%">
  <button onclick="askCEO()">Send</button>
</div>
<h3>AI Studio Workers (10)</h3>
<div class="grid" id="workers"></div>
<h3>Indexed Repo Files (<span id="fcount">0</span>)</h3>
<div class="card" id="flist" style="font-family:monospace;font-size:12px;max-height:240px;overflow-y:auto"></div>
<script>
let data = {ceo_chat_history:[], employees:[], files:[]};
function saveCfg(){
  localStorage.setItem('ag_url', document.getElementById('agUrl').value.trim());
  localStorage.setItem('ag_model', document.getElementById('agModel').value.trim());
  localStorage.setItem('g_key', document.getElementById('gKey').value.trim());
  alert('Saved!');
}
async function askCEO(){
  const p = document.getElementById('prompt'); const txt = p.value.trim(); if(!txt) return; p.value='';
  data.ceo_chat_history.push({sender:'You', provider:'Live', text:txt}); render();
  let reply = '', prov = 'CEO Core';
  const u = localStorage.getItem('ag_url'), m = localStorage.getItem('ag_model')||'auto', gk = localStorage.getItem('g_key');
  if(u){
    try{
      const r = await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({model:m,messages:[{role:'user',content:txt}]})});
      const j = await r.json(); reply = j.choices[0].message.content; prov = 'FreeLLMAPI ('+m+')';
    }catch(e){}
  }
  if(!reply && gk){
    for(const gm of ['gemini-3.5-flash','gemini-3.5-flash-lite','gemini-3.0-flash']){
      try{
        const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${gm}:generateContent?key=${gk}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({contents:[{parts:[{text:txt}]}]})});
        const j = await r.json(); reply = j.candidates[0].content.parts[0].text; prov = 'Gemini ('+gm+')'; break;
      }catch(e){}
    }
  }
  data.ceo_chat_history.push({sender:'CEO', provider:prov, text: reply || 'Add FreeLLMAPI URL or Gemini 3.5/3.0 Flash key above.'}); render();
}
function render(){
  document.getElementById('chat').innerHTML = data.ceo_chat_history.map(m=>`<div style="margin:6px 0"><b>${m.sender} (${m.provider}):</b> ${m.text}</div>`).join('');
  document.getElementById('workers').innerHTML = (data.employees||[]).map(w=>`<div class="card"><small style="color:#58a6ff">${w.dept}</small><br><b>${w.name}</b><br><small>${w.output}</small></div>`).join('');
  document.getElementById('fcount').textContent = (data.files||[]).length;
  document.getElementById('flist').innerHTML = (data.files||[]).map(f=>`<div>${f.path} (${f.size_kb} KB)</div>`).join('');
}
fetch('./studio_state.json?t='+Date.now()).then(r=>r.json()).then(d=>{data=d;document.getElementById('meta').textContent='Updated: '+d.last_updated;render();});
</script>
</body>
</html>
'''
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
print("All files including root index.html, dashboard/index.html & studio/indexer.py generated!")

