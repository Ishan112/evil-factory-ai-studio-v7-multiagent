import json, os, sys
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
