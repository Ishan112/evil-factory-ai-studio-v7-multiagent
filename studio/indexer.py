import os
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
