import json
import os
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
    {"id": "emp_01", "dept": "Core Gameplay", "name": "Aarav (Gameplay Architect)", "status": "ACTIVE", "output": "scripts/bombs/"},
    {"id": "emp_02", "dept": "Boss AI", "name": "Kabir (Boss AI Engineer)", "status": "ACTIVE", "output": "scripts/bosses/"},
    {"id": "emp_03", "dept": "Audio Remake", "name": "Meera (Audio Director)", "status": "ACTIVE", "output": "assets/audio/"},
    {"id": "emp_04", "dept": "Pixel Art", "name": "Ananya (Pixel Art Lead)", "status": "ACTIVE", "output": "assets/sprites/"},
    {"id": "emp_05", "dept": "Level Design", "name": "Vikram (Level Architect)", "status": "ACTIVE", "output": "scenes/levels/"},
    {"id": "emp_06", "dept": "UI / UX", "name": "Neha (UI/UX Designer)", "status": "ACTIVE", "output": "scenes/ui/"},
    {"id": "emp_07", "dept": "Save & Economy", "name": "Dev (Economy Architect)", "status": "ACTIVE", "output": "scripts/autoload/"},
    {"id": "emp_08", "dept": "Mobile DLC", "name": "Aryan (DLC Architect)", "status": "ACTIVE", "output": "dlc_packs/"},
    {"id": "emp_09", "dept": "Publishing & ASO", "name": "Tanya (Store Lead)", "status": "ACTIVE", "output": "store_assets/"},
    {"id": "emp_10", "dept": "QA & Release", "name": "Rohan (QA Lead)", "status": "ACTIVE", "output": "120 FPS & .PCK Verification"}
]

AUTONOMOUS_ROADMAP = [
    {
        "id": "task_01",
        "worker": "Aarav (Gameplay Architect)",
        "file": "scripts/bombs/cluster_bomb.gd",
        "spec": "Write clean Godot 4.3 GDScript for ClusterBomb extending res://scripts/bombs/base_bomb.gd. On explosion, spawn 4 sub-munitions in diagonal directions with 15 damage each."
    },
    {
        "id": "task_02",
        "worker": "Kabir (Boss AI Engineer)",
        "file": "scripts/bosses/flame_golem.gd",
        "spec": "Write clean Godot 4.3 GDScript for FlameGolem boss extending res://scripts/bosses/base_boss.gd with 800 max_health, charge dash attack, and enraged Phase 2 below 50% HP."
    },
    {
        "id": "task_03",
        "worker": "Dev (Economy Architect)",
        "file": "scripts/autoload/upgrade_manager.gd",
        "spec": "Write clean Godot 4.3 GDScript for UpgradeManager extending Node that tracks upgrade levels for bomb_damage, blast_radius, and move_speed using GameState.coins."
    },
    {
        "id": "task_04",
        "worker": "Aryan (DLC Architect)",
        "file": "dlc_packs/dlc_02_volcano_core/dlc_manifest.json",
        "spec": "Write valid JSON manifest for dlc_id dlc_02_volcano_core, title Expansion II: Volcano Core, version 1.0.0, new_boss Magma Wyrm, and entry_scene res://dlc_packs/dlc_02_volcano_core/scenes/arena_dlc_volcano.tscn."
    },
    {
        "id": "task_05",
        "worker": "Kabir (Boss AI Engineer)",
        "file": "dlc_packs/dlc_02_volcano_core/scripts/magma_wyrm_boss.gd",
        "spec": "Write clean Godot 4.3 GDScript for MagmaWyrm boss extending res://scripts/bosses/base_boss.gd with 1500 max_health, lava trail hazard spawning, and burrowing phase."
    },
    {
        "id": "task_06",
        "worker": "Neha (UI/UX Designer)",
        "file": "scripts/ui/hud_overlay.gd",
        "spec": "Write clean Godot 4.3 GDScript for HUDOverlay extending CanvasLayer showing player HP bar, boss HP bar, coin counter, and touch bomb/detonate button signals."
    },
    {
        "id": "task_07",
        "worker": "Aarav (Gameplay Architect)",
        "file": "scripts/bombs/cryo_mine.gd",
        "spec": "Write clean Godot 4.3 GDScript for CryoMine extending res://scripts/bombs/base_bomb.gd that slows boss movement speed by 50% for 3 seconds on detonation."
    },
    {
        "id": "task_08",
        "worker": "Tanya (Store Lead)",
        "file": "store_assets/dlc_catalog.json",
        "spec": "Write valid JSON catalog listing dlc_01_cyber_abyss and dlc_02_volcano_core with price_inr, boss_name, and offline_pck_ready true."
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


def run(cli_command: str = "") -> None:
    repo_index = build_repo_index()
    existing_paths = {item["path"] for item in repo_index["files"]}

    history = []
    if os.path.exists(STATE_PATH):
        try:
            with open(STATE_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
                history = saved.get("ceo_chat_history", [])
        except Exception:
            history = []

    now_utc = datetime.now(timezone.utc).strftime("%H:%M UTC")

    # 1. Autonomous Sprint: Build next missing file from roadmap without asking user
    next_task = next((t for t in AUTONOMOUS_ROADMAP if t["file"] not in existing_paths), None)
    if next_task:
        sys_prompt = (
            f"You are {next_task['worker']} at Evil Factory Mobile Remake Studio (Godot 4.3, 120 FPS). "
            f"Output ONLY valid raw code or JSON for `{next_task['file']}`. "
            f"Do NOT include markdown fences, commentary, or follow-up questions."
        )
        res = ask_ai(sys_prompt, next_task["spec"])
        clean_code = strip_markdown_fences(res["reply"])
        if clean_code:
            target_full = os.path.join(ROOT, next_task["file"])
            os.makedirs(os.path.dirname(target_full), exist_ok=True)
            with open(target_full, "w", encoding="utf-8") as f:
                f.write(clean_code + "\n")
            history.append({
                "sender": "CEO (Auto-Pilot)",
                "provider": res["provider"],
                "time": now_utc,
                "text": f"Autonomous sprint completed: created `{next_task['file']}` assigned to {next_task['worker']}."
            })
        else:
            history.append({
                "sender": "CEO (Auto-Pilot)",
                "provider": "Action Needed",
                "time": now_utc,
                "text": f"Queued `{next_task['file']}` ({next_task['worker']}), waiting for GEMINI_API_KEY or FREELLMAPI_AGENTS secret."
            })

    # 2. Execute explicit user command if triggered manually
    user_prompt = cli_command.strip() or os.getenv("CEO_USER_PROMPT", "").strip()
    if user_prompt:
        history.append({"sender": "You", "provider": "Command", "time": now_utc, "text": user_prompt})
        ceo_sys = (
            f"You are the autonomous CEO of Evil Factory Mobile Remake ({repo_index['total_files']} files indexed). "
            "Never ask follow-up questions; execute decisions directly and report concise status."
        )
        res = ask_ai(ceo_sys, user_prompt)
        reply_text = res["reply"] or f"Command logged: {user_prompt} (Add GEMINI_API_KEY in Repo Secrets for cloud AI replies)."
        history.append({"sender": "CEO", "provider": res["provider"], "time": now_utc, "text": reply_text})

    # Re-index after creating new files
    repo_index = build_repo_index()

    state = {
        "ceo_status": "AUTONOMOUS_ACTIVE",
        "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total_files": repo_index["total_files"],
        "employees": WORKERS,
        "files": repo_index["files"],
        "ceo_chat_history": history[-25:]
    }

    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

    print(f"CEO Autonomous Run Complete | Files Indexed: {repo_index['total_files']}")


if __name__ == "__main__":
    run(" ".join(sys.argv[1:]))
