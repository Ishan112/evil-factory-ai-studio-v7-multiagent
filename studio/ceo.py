import os
import json
import time
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(".")
STUDIO_DIR = ROOT / "studio"
ROADMAP_FILE = STUDIO_DIR / "roadmap.json"
INDEX_FILE = STUDIO_DIR / "repo_index.json"
LOG_FILE = STUDIO_DIR / "ceo_activity.log"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
# Valid Gemini API model IDs with automatic fallback (No Gemini 2.5)
MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-flash-latest"]

A_TO_Z_MASTER_PLAN = [
    {
        "id": 1,
        "worker": "architect_agent",
        "goal": "Create/verify project.godot (Godot 4.3, 720x1280 portrait, 120Hz physics, Nearest pixel filter) and export_presets.cfg for Android APK.",
        "files": ["project.godot", "export_presets.cfg"],
        "status": "PENDING"
    },
    {
        "id": 2,
        "worker": "gameplay_agent",
        "goal": "Build scripts/player.gd with 120Hz floating virtual joystick, 0.18s dash i-frames, input buffering, and bomb kick/place mechanics.",
        "files": ["scripts/player.gd"],
        "status": "PENDING"
    },
    {
        "id": 3,
        "worker": "weapons_agent",
        "goal": "Build scripts/bomb.gd and scenes/bomb.tscn with fuse timer, slide friction, blink warning, blast radius, and 0.04s hit-stop freeze.",
        "files": ["scripts/bomb.gd", "scenes/bomb.tscn"],
        "status": "PENDING"
    },
    {
        "id": 4,
        "worker": "systems_agent",
        "goal": "Build scripts/bullet_pool.gd and scripts/bullet.gd for zero-allocation 400-bullet pooling at locked 120 FPS.",
        "files": ["scripts/bullet_pool.gd", "scripts/bullet.gd"],
        "status": "PENDING"
    },
    {
        "id": 5,
        "worker": "boss_agent_1",
        "goal": "Build scripts/boss_kraken.gd and scenes/boss_kraken.tscn (Boss 1: Mecha-Kraken with 3 phases, radial bursts, and enrage mode).",
        "files": ["scripts/boss_kraken.gd", "scenes/boss_kraken.tscn"],
        "status": "PENDING"
    },
    {
        "id": 6,
        "worker": "boss_agent_2",
        "goal": "Build scripts/boss_valkyrie.gd (Boss 2: Pyro-Valkyrie with laser sweeps & destructible pillars) and scripts/boss_warden.gd (Boss 3: Chrono-Warden).",
        "files": ["scripts/boss_valkyrie.gd", "scripts/boss_warden.gd"],
        "status": "PENDING"
    },
    {
        "id": 7,
        "worker": "arena_ui_agent",
        "goal": "Build scenes/arena.tscn, scripts/arena.gd, and scripts/hud.gd with boss HP bar, touch controls, FPS toggle (60/120), and game-over/victory flow.",
        "files": ["scenes/arena.tscn", "scripts/arena.gd", "scripts/hud.gd"],
        "status": "PENDING"
    },
    {
        "id": 8,
        "worker": "pixel_art_agent",
        "goal": "Create scripts/pixel_sprite_factory.gd that procedurally generates crisp 32x32 and 64x64 retro pixel-art ImageTextures for Player, Bombs, Bullets, and Bosses.",
        "files": ["scripts/pixel_sprite_factory.gd"],
        "status": "PENDING"
    },
    {
        "id": 9,
        "worker": "audio_synth_agent",
        "goal": "Create scripts/synth_audio_engine.gd using AudioStreamGenerator for 100% zero-copyright 140 BPM dark synthwave boss loops and retro explosion SFX.",
        "files": ["scripts/synth_audio_engine.gd"],
        "status": "PENDING"
    },
    {
        "id": 10,
        "worker": "dlc_agent",
        "goal": "Build scripts/dlc_manager.gd and data/dlc_boss_rush_ex.json adding Boss Rush Survival Mode and 2 secret nightmare bosses.",
        "files": ["scripts/dlc_manager.gd", "data/dlc_boss_rush_ex.json"],
        "status": "PENDING"
    },
    {
        "id": 11,
        "worker": "qa_auditor_agent",
        "goal": "Audit all GDScript files for Godot 4.3 syntax errors, missing node paths, 30% smaller player hurtbox fairness, and 120 FPS delta-time safety; fix any bugs.",
        "files": ["scripts/qa_debug_overlay.gd"],
        "status": "PENDING"
    }
]


def log(msg: str) -> None:
    STUDIO_DIR.mkdir(parents=True, exist_ok=True)
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def call_gemini(prompt: str) -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY secret missing in GitHub Actions!")

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json"
        }
    }
    data = json.dumps(payload).encode("utf-8")
    last_err = None

    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        for attempt in range(3):
            req = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"}
            )
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                    return res["candidates"][0]["content"]["parts"][0]["text"]
            except urllib.error.HTTPError as e:
                last_err = e
                if e.code in (429, 500, 502, 503, 504):
                    wait = (attempt + 1) * 5
                    log(f"Model {model} returned {e.code}, retrying in {wait}s...")
                    time.sleep(wait)
                    continue
                log(f"Model {model} failed ({e}), switching model...")
                break
            except Exception as e:
                last_err = e
                log(f"Model {model} error ({e}), switching model...")
                break

    raise RuntimeError(f"All Gemini models failed: {last_err}")


def load_or_init_roadmap() -> dict:
    STUDIO_DIR.mkdir(parents=True, exist_ok=True)
    if not ROADMAP_FILE.exists():
        roadmap = {
            "project": "Evil Factory Mobile Remake",
            "autonomous": True,
            "tasks": A_TO_Z_MASTER_PLAN
        }
        ROADMAP_FILE.write_text(json.dumps(roadmap, indent=2), encoding="utf-8")
        return roadmap
    return json.loads(ROADMAP_FILE.read_text(encoding="utf-8"))


def rebuild_index() -> list:
    STUDIO_DIR.mkdir(parents=True, exist_ok=True)
    files = []
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and ".git" not in p.parts:
            files.append({"path": str(p.as_posix()), "bytes": p.stat().st_size})
    INDEX_FILE.write_text(
        json.dumps({"total_files": len(files), "files": files}, indent=2),
        encoding="utf-8"
    )
    return files


def run_autonomous_cycle() -> None:
    roadmap = load_or_init_roadmap()
    pending = [t for t in roadmap["tasks"] if t["status"] != "DONE"]

    if not pending:
        next_id = len(roadmap["tasks"]) + 1
        pending = [{
            "id": next_id,
            "worker": "polish_agent",
            "goal": "Optimize particle effects, screen shake juice, and boss attack patterns across existing scripts.",
            "files": ["scripts/arena.gd"],
            "status": "PENDING"
        }]
        roadmap["tasks"].extend(pending)

    # Execute up to 2 tasks per cycle for steady, reliable progress
    batch = pending[:2]
    existing_files = [f["path"] for f in rebuild_index()]

    for task in batch:
        log(f"CEO dispatching Task #{task['id']} to [{task['worker']}]: {task['goal']}")
        prompt = f"""
You are an AUTONOMOUS Godot 4.3 Game Studio CEO & Senior Developer.
NEVER ask questions. NEVER ask for user confirmation. Execute immediately.

Project: Evil Factory Mobile Spiritual Successor (Portrait 720x1280, 120 FPS, Retro Pixel Art, Zero-Copyright Procedural Synth Audio).
Existing repo files: {json.dumps(existing_files)}
Current Task ({task['worker']}): {task['goal']}
Target files to write/update: {json.dumps(task['files'])}

Return ONLY valid JSON with this exact schema:
{{
  "summary": "1-line summary of what was built",
  "files": [
    {{
      "path": "relative/path/to/file.gd",
      "content": "complete, production-ready, error-free file content"
    }}
  ]
}}
"""
        raw = call_gemini(prompt)
        result = json.loads(raw)
        for fobj in result.get("files", []):
            fpath = ROOT / fobj["path"]
            fpath.parent.mkdir(parents=True, exist_ok=True)
            fpath.write_text(fobj["content"], encoding="utf-8")
            log(f"Wrote {fobj['path']} ({len(fobj['content'])} chars)")
        task["status"] = "DONE"
        task["summary"] = result.get("summary", "Completed")

    ROADMAP_FILE.write_text(json.dumps(roadmap, indent=2), encoding="utf-8")
    rebuild_index()
    log("Autonomous cycle completed successfully.")


if __name__ == "__main__":
    run_autonomous_cycle()
