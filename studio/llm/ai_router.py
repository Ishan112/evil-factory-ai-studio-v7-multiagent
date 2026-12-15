import json, os, urllib.request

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
                    payload = json.dumps({"contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}]}).encode("utf-8")
                    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                    res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
                    return {"provider": f"Gemini ({gm})", "reply": res["candidates"][0]["content"]["parts"][0]["text"]}
                except Exception:
                    continue
        return {"provider": "Studio Core", "reply": f"Logged command: {user_prompt}"}
