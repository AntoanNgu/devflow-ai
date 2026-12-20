from fastapi.testclient import TestClient
from app.main import app
from app.repositories import RepoRepository, ChunkRepository
from tests.fakes import FakeEmbedder, FakeLLM
from app.dependencies import get_llm_client

client = TestClient(app)
question = "How does load_dotenv find the .env file"
def test_missing_repo(fake_llm, auth_headers):
    response = client.post("/repos/-1/ask", json={"question": question}, headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Repo not found"

def test_another_users_repo(fake_llm, auth_headers, db_session):
    register_response = client.post("/auth/register", json={"email": "userb@example.com", "password": "passwordispassword"})
    data = register_response.json()
    user_id = data["id"]
    repo_b = RepoRepository(db_session).create(user_id, repo_url="github.com/theskumar/python-dotenv", requested_ref=None)
    response = client.post(f"/repos/{repo_b.id}/ask", json={"question": question}, headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Repo not found"

def test_status_is_pending(fake_llm, auth_headers, db_session):
    user_id = client.get("/auth/me", headers=auth_headers).json()["id"]
    repo = RepoRepository(db_session).create(user_id, repo_url="github.com/theskumar/python-dotenv", requested_ref=None)
    response = client.post(f"/repos/{repo.id}/ask", json={"question": question}, headers=auth_headers)
    assert response.status_code == 409
    assert response.json()["detail"] == "Still indexing, try again shortly"

def test_status_is_failed(fake_llm, auth_headers, db_session):
    user_id = client.get("/auth/me", headers=auth_headers).json()["id"]
    repo = RepoRepository(db_session).create(user_id, repo_url="github.com/theskumar/python-dotenv", requested_ref=None)
    RepoRepository(db_session).set_status(repo, "failed")
    db_session.commit()
    response = client.post(f"/repos/{repo.id}/ask", json={"question": question}, headers=auth_headers)
    assert response.status_code == 409
    assert response.json()["detail"] == "Indexing failed. Submit the repo again."

def test_llm_response_is_none(fake_llm, auth_headers, db_session):
    user_id = client.get("/auth/me", headers=auth_headers).json()["id"]
    repo = RepoRepository(db_session).create(user_id, repo_url="github.com/theskumar/python-dotenv", requested_ref=None)
    RepoRepository(db_session).set_status(repo, "complete")
    db_session.commit()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLM(answer=None)
    response = client.post(f"/repos/{repo.id}/ask", json={"question": question}, headers=auth_headers)
    assert response.status_code == 502
    assert response.json()["detail"] == "Answer could not be generated, try again"

def test_happy_path(fake_llm, auth_headers, db_session):
    user_id = client.get("/auth/me", headers=auth_headers).json()["id"]
    repo = RepoRepository(db_session).create(user_id, repo_url="github.com/theskumar/python-dotenv", requested_ref=None)
    RepoRepository(db_session).set_status(repo, "complete")
    db_session.commit()
    chunk_dict = {"file_path": "src/dotenv/main.py", "start_line": 1, "end_line": 50, "content": "import io..."}
    ChunkRepository(db_session).add_chunks(repo.id, [chunk_dict], [[0.1] * 1536])
    db_session.commit()
    response = client.post(f"/repos/{repo.id}/ask", json={"question": question}, headers=auth_headers)
    data = response.json()
    assert response.status_code == 200
    assert data["sources"] == [
        {"file_path": "src/dotenv/main.py", "start_line": 1, "end_line": 50}
    ]
    assert data["answer"] == fake_llm.answer
    assert "[src/dotenv/main.py:1-50]" in fake_llm.prompts[0]
    assert question in fake_llm.prompts[0]