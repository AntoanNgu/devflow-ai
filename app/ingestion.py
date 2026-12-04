from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from app.repositories import ChunkRepository, RepoRepository
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.embeddings import OpenAIEmbedder
from app.db import SessionLocal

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

def ingest_repo(repo, db, embedder):
    try:
        with TemporaryDirectory() as tmp:
            clone_repo(repo.repo_url, repo.requested_ref, tmp)
            files = list_files(tmp)
            all_chunks = []
            for file_path in files:
                text = (Path(tmp) / file_path).read_text()
                all_chunks.extend(chunk_text(file_path, text))
            texts = [chunk["content"] for chunk in all_chunks]
            vectors = embedder.embed(texts)
            ChunkRepository(db).add_chunks(repo.id, all_chunks, vectors)
            RepoRepository(db).set_status(repo, "complete")
            db.commit()
    except Exception as e:
        db.rollback()
        RepoRepository(db).set_status(repo, "failed", error=str(e))
        db.commit()


def run_ingestion(repo_id: int):
    db = SessionLocal()
    try:
        repo = RepoRepository(db).get_by_id(repo_id)
        if repo is None:
            return
        embedder = OpenAIEmbedder(api_key=settings.openai_api_key, embedding_model=settings.embedding_model)
        ingest_repo(repo, db, embedder)
    finally:
        db.close()


             

        