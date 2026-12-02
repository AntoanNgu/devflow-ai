from pathlib import Path
import subprocess

ALLOWED_EXTENSIONS = {".py", ".md", ".txt", ".ini", ".toml", ".yml", ".cfg", ".yaml"}
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__"}
MAX_FILE_BYTES = 100 * 1024

def chunk_text(file_path: str, text: str, chunk_size: int = 50) -> list[dict]:
    lines = text.splitlines()
    chunks = []

    for i in range(0, len(lines), chunk_size):
        chunk = lines[i:i + chunk_size]
        start_line = i + 1 
        end_line = i + len(chunk)
        content = "\n".join(chunk)

        chunks.append({"file_path": file_path, "start_line": start_line, "end_line": end_line, "content": content})
    return chunks 
        
def list_files(root: str) -> list[str]:
    root_path = Path(root)
    files = []
    for p in root_path.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root_path)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue 
        if rel.suffix not in ALLOWED_EXTENSIONS:
            continue 
        if p.stat().st_size > MAX_FILE_BYTES:
            continue 
        files.append(str(rel))
    return files

def clone_repo(repo_url: str, requested_ref: str | None, dest: str):
    url = f"https://{repo_url}"
    cmd = ["git", "clone", "--depth", "1"] 
    if requested_ref is not None:
        cmd += ["--branch", requested_ref]
    cmd += [url, dest]
    subprocess.run(cmd, check=True)


             

        