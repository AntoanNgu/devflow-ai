from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from app.db import engine, get_db 
from app.schemas import RegisterRequest, UserResponse, LoginRequest, TokenResponse, RepoResponse, RepoCreate, AskRequest, SourceResponse, AskResponse
from app.repositories import UserRepository, RepoRepository, ChunkRepository
from app.services import AuthService
from app.prompts import build_prompt
from app.embeddings import OpenAIEmbedder
from app.llm import OpenAIChatClient
from app.exceptions import EmailAlreadyRegistered, InvalidCredentials
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pwdlib import PasswordHash
from app.config import settings
from app.dependencies import get_current_user, get_embedder, get_llm_client
from app.models import User
from app.ingestion import run_ingestion

app = FastAPI(title="devflow-ai")

@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok"}
    except OperationalError:
        response = JSONResponse(status_code=503, content={"status": "error", "database": "unreachable"})
        return response

@app.post("/auth/register", status_code=201, response_model=UserResponse)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    service = AuthService(UserRepository(db), PasswordHash.recommended(), secret_key=settings.jwt_secret_key, algorithm=settings.jwt_algorithm, expire_minutes=settings.access_token_expire_minutes)
    try:
        return service.register(body.email, body.password)
    except EmailAlreadyRegistered:
        raise HTTPException(status_code=409, detail="Email already registered")

@app.post("/auth/login", status_code=200, response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    service = AuthService(UserRepository(db), PasswordHash.recommended(), secret_key=settings.jwt_secret_key, algorithm=settings.jwt_algorithm, expire_minutes=settings.access_token_expire_minutes)
    try:
        token = service.login(body.email, body.password)
        return TokenResponse(access_token=token)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail="Incorrect email or password")

@app.get("/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@app.post("/repos", status_code=201, response_model=RepoResponse)
def create_repo(body: RepoCreate, background_tasks: BackgroundTasks, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    repo = RepoRepository(db).create(current_user.id, body.repo_url, body.requested_ref)
    background_tasks.add_task(run_ingestion, repo.id)
    return repo

@app.post("/repos/{repo_id}/ask", status_code=200, response_model=AskResponse)
def ask_repo(body: AskRequest, repo_id: int, current_user: User = Depends(get_current_user), embedder: OpenAIEmbedder = Depends(get_embedder), llm: OpenAIChatClient = Depends(get_llm_client), db: Session = Depends(get_db)):
    repo = RepoRepository(db).get_by_id(repo_id)
    if repo is None or current_user.id != repo.user_id:
        raise HTTPException(status_code=404, detail="Repo not found")
    if repo.status == "pending":
        raise HTTPException(status_code=409, detail="Still indexing, try again shortly")
    if repo.status == "failed":
        raise HTTPException(status_code=409, detail="Indexing failed. Submit the repo again.")
    response = embedder.embed([body.question])
    question_vector = response[0]
    chunks = ChunkRepository(db).search(repo.id, question_vector)
    prompt = build_prompt(body.question, chunks)
    llm_response = llm.chat(prompt)
    if llm_response is None:
        raise HTTPException(status_code=502, detail="Answer could not be generated, try again")
    sources = [SourceResponse(file_path=chunk.file_path, start_line=chunk.start_line, end_line=chunk.end_line) for chunk in chunks]
    return AskResponse(answer=llm_response, sources=sources)


    
    

    