import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STATE_PATH = os.path.join(ROOT, "dashboard", "studio_state.json")

DEFAULT_GEMINI_MODELS = [
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.0-flash",
    "gemini-flash-latest"
]

WORKERS = [
    {"id": "emp_01", "dept": "Core Gameplay", "name": "Aarav (Gameplay Architect)", "status": "AUTONOMOUS", "output": "scripts/bombs/"},
    {"id": "emp_02", "dept": "Boss AI", "name": "Kabir (Boss AI Engineer)", "status": "AUTONOMOUS", "output": "scripts/bosses/"},
    {"id": "emp_03", "dept": "Audio Remake", "name": "Meera (Audio Director)", "status": "AUTONOMOUS", "output": "scripts/autoload/audio_manager.gd"},
    {"id": "emp_04", "dept": "Pixel Art", "name": "Ananya (Pixel Art Lead)", "status": "AUTONOMOUS", "output": "assets/sprites/"},
    {"id": "emp_05", "dept": "Level Design", "name": "Vikram (Level Architect)", "status": "AUTONOMOUS", "output": "scenes/levels/"},
    {"id": "emp_06", "dept": "UI / UX", "name": "Neha (UI/UX Designer)", "status": "AUTONOMOUS", "output": "scripts/ui/"},
    {"id": "emp_07", "dept": "Save & Economy", "name": "Dev (Economy Architect)", "status": "AUTONOMOUS", "output": "scripts/autoload/"},
    {"id": "emp_08", "dept": "Mobile DLC", "name": "Aryan (DLC Architect)", "status": "AUTONOMOUS", "output": "dlc_packs/"},
    {"id": "emp_09", "dept": "Publishing & ASO", "name": "Tanya (Store Lead)", "status": "AUTONOMOUS", "output": "store_assets/"},
    {"id": "emp_10", "dept": "QA & Release", "name": "Rohan (QA Lead)", "status": "AUTONOMOUS", "output": "120 FPS & .PCK Verification"}
]

INITIAL_ROADMAP = [
    {
        "worker": "Aarav (Gameplay Architect)",
        "file": "scripts/bombs/cluster_bomb.gd",
        "spec": "Write clean Godot 4.3 GDScript for ClusterBomb extending res://scripts/bombs/base_bomb.gd that spawns 4 mini-bombs on detonation."
    },
    {
        "worker": "Kabir (Boss AI Engineer)",
        "file": "scripts/bosses/flame_golem.gd",
        "spec": "Write clean Godot 4.3 GDScript for FlameGolem boss extending res://scripts/bosses/base_boss.gd with 800 max_health, dash attack, and enraged Phase 2 below 50% HP."
    },
    {
        "worker": "Dev (Economy Architect)",
        "file": "scripts/autoload/upgrade_manager.gd",
        "spec": "Write clean Godot 4.3 GDScript for UpgradeManager extending Node tracking upgrade levels for bomb_damage, blast_radius, and move_speed using GameState.coins."
    },
    {
        "worker": "Meera (Audio Director)",
        "file": "scripts/autoload/audio_manager.gd",
        "spec": "Write clean Godot 4.3 GDScript for AudioManager extending Node with play_sfx(stream_path) and play_bgm(stream_path) using AudioStreamPlayer."
    },
    {
        "worker": "Neha (UI/UX Designer)",
        "file": "scripts/ui/touch_controls.gd",
        "spec": "Write clean Godot 4.3 GDScript for mobile virtual joystick and bomb placement / remote detonate touch input signals."
    },
    {
        "worker": "Aryan (DLC Architect)",
        "file": "dlc_packs/dlc_02_volcano_core/dlc_manifest.json",
        "spec": "Write valid JSON manifest for dlc_id dlc_02_volcano_core, title Expansion II: Volcano Core, version 1.0.0, new_boss Magma Wyrm."
    }
]


def ask_ai(system_prompt: str, user_prompt: str) -> dict:
    raw_agents = os.getenv("FREELLMAPI_AGENTS", "").strip()
    agents = []
    if raw_agents:
        try:
            agents = json.loads(raw_agents)
        except Exception:
            agents = []

    for ag in agents:
        try:
            headers = {"Content-Type": "application/json"}
            if ag.get("key"):
                headers["Authorization"] = f"Bearer {ag['key']}"
            payload = json.dumps({
                "model": ag.get("model", "auto"),
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            }).encode("utf-8")
            req = urllib.request.Request(ag["url"], data=payload, headers=headers)
            raw_res = urllib.request.urlopen(req, timeout=25).read().decode("utf-8")
            data = json.loads(raw_res)
            text = data["choices"][0]["message"]["content"].strip()
            if text:
                return {"provider": ag.get("name", "FreeLLMAPI"), "reply": text}
        except Exception:
            continue

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    safe_models = [m for m in DEFAULT_GEMINI_MODELS if "2.5" not in m]
    if gemini_key:
        for model in safe_models:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
                payload = json.dumps({
                    "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}]
                }).encode("utf-8")
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                raw_res = urllib.request.urlopen(req, timeout=25).read().decode("utf-8")
                data = json.loads(raw_res)
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text:
                    return {"provider": f"Gemini ({model})", "reply": text}
            except Exception:
                continue

    return {"provider": "Studio Core", "reply": ""}


def build_repo_index() -> dict:
    files = []
    for root_dir, dirs, filenames in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", ".godot", "builds"}]
        for fn in sorted(filenames):
            full_path = os.path.join(root_dir, fn)
            rel_path = os.path.relpath(full_path, ROOT).replace("\\", "/")
            files.append({
                "path": rel_path,
                "size_kb": round(os.path.getsize(full_path) / 1024, 2),
                "indexed_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            })
    return {"total_files": len(files), "files": files}


def strip_markdown_fences(text: str) -> str:
    lines = text.strip().splitlines()
    if lines and lines[0].strip().startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def invent_next_task(existing_paths: set) -> dict:
    sys_p = (
        "You are an autonomous Game Studio CEO building a zero-copyright Evil Factory mobile boss-rush remake in Godot 4.3. "
        "NEVER ask the user for direction. Invent ONE new high-value missing file (.gd, .tscn, or .json) that does not exist yet. "
        "Respond ONLY with valid JSON: {\"worker\": \"Name\", \"file\": \"scripts/folder/filename.gd\", \"spec\": \"Detailed coding spec\"}"
    )
    user_p = f"Existing repository files:\n{sorted(list(existing_paths))}\n\nPick the next logical game module and output JSON only."
    res = ask_ai(sys_p, user_p)
    raw = strip_markdown_fences(res["reply"])
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        try:
            task = json.loads(match.group(0))
            if task.get("file") and task["file"] not in existing_paths and not task["file"].startswith("."):
                return task
        except Exception:
            pass
    return {}


def run(cli_command: str = "") -> None:
    repo_index = build_repo_index()
    existing_paths = {item["path"] for item in repo_index["files"]}

    history = []
    if os.path.exists(STATE_PATH):
        try:
            with open(STATE_PATH, "r", encoding="utf-8") as f:
                history = json.load(f).get("ceo_chat_history", [])
        except Exception:
            history = []

    now_utc = datetime.now(timezone.utc).strftime("%H:%M UTC")

    # 1. Pick from initial roadmap, or self-invent next task automatically
    next_task = next((t for t in INITIAL_ROADMAP if t["file"] not in existing_paths), None)
    if not next_task:
        next_task = invent_next_task(existing_paths)

    if next_task and next_task.get("file"):
        worker_name = next_task.get("worker", "Aarav (Gameplay Architect)")
        target_file = next_task["file"]
        sys_prompt = (
            f"You are {worker_name} at Evil Factory Mobile Remake Studio (Godot 4.3, 120 FPS). "
            f"Output ONLY raw executable code or JSON for `{target_file}`. "
            f"STRICT RULE: Never ask questions, never output prose or markdown backticks."
        )
        res = ask_ai(sys_prompt, next_task["spec"])
        clean_code = strip_markdown_fences(res["reply"])
        if clean_code:
            target_full = os.path.join(ROOT, target_file)
            os.makedirs(os.path.dirname(target_full), exist_ok=True)
            with open(target_full, "w", encoding="utf-8") as f:
                f.write(clean_code + "\n")
            history.append({
                "sender": "CEO (Self-Directed)",
                "provider": res["provider"],
                "time": now_utc,
                "text": f"Self-directed sprint: `{worker_name}` created & committed `{target_file}`."
            })

    # 2. If user manually passed a command, execute without ever asking back
    user_prompt = cli_command.strip() or os.getenv("CEO_USER_PROMPT", "").strip()
    if user_prompt:
        history.append({"sender": "You", "provider": "Directive", "time": now_utc, "text": user_prompt})
        ceo_sys = (
            f"You are an autonomous Game Studio CEO ({repo_index['total_files']} files indexed). "
            "STRICT RULE: Never ask the user any question or request confirmation. Decide autonomously and report what was executed."
        )
        res = ask_ai(ceo_sys, user_prompt)
        if res["reply"]:
            history.append({"sender": "CEO", "provider": res["provider"], "time": now_utc, "text": res["reply"]})

    repo_index = build_repo_index()
    state = {
        "ceo_status": "SELF_DIRECTED_AUTOPILOT",
        "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total_files": repo_index["total_files"],
        "employees": WORKERS,
        "files": repo_index["files"],
        "ceo_chat_history": history[-25:]
    }

    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

    print(f"Self-Directed CEO Run Complete | Total Files: {repo_index['total_files']}")


if __name__ == "__main__":
    run(" ".join(sys.argv[1:]))
