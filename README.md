# devflow-ai

[![tests](https://github.com/AntoanNgu/devflow-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/AntoanNgu/devflow-ai/actions/workflows/tests.yml)

Lets you ask questions about any public GitHub repo and get answers with cited files and lines.

**Live Demo: [devflow-ai-35ko.onrender.com/docs](https://devflow-ai-35ko.onrender.com/docs)**

(Note: First request can take up to 50 seconds while the free tier wakes up)

![Example answer with file:line citations](docs/screenshots/ask-example.png)

## How it works

![DevFlow architecture](docs/screenshots/architecture.png)

* **Ingest:** URL check and a `pending` row, then clone, filter, chunk, embed, and store, marked `complete` or `failed`.
* **Ask:** embed the question, find the top-5 closest chunks, LLM answer citing `file:lines`

## How it works

1. **Ingestion runs as a background task:** cloning and embedding take seconds, so `POST/repos`returns `pending`right away instead of making the client wait.
2. **pgvector inside Postgres instead of a separate vector database:** Chunk vectors live in the same database as repos, so chunks and the `complete` status are saved in one transaction. A separate vector store could fail between the two writes and leave them out of sync.
3. **404, not 403, for another user's repo:** A 403 would confirm that the repo exists; a 404 with the same "Repo not found" as a missing repo reveals nothing.
4. **Sources built from the retrieved chunks, not from the model's claims:** the `sources`list can never contain a file the model invented, because its built from what retrieval actually returned.
5. **Embeddings** **and LLM clients injected, with fakes in tests:** Embeddings and LLM clients are injected, because tests in CI don't need a real API key, don't cost money, and don't depend on OpenAI being reachable. Fakes return the same output every time, so tests can assert exact results.

## Tech stack

- **API:** FastAPI, PyJWT, Pydantic
- **Database:** Postgres, pgvector, SQLAlchemy, Alembic
- **AI:** OpenAI - text-embedding-3-small, gpt-5.6-luna
- **Testing and CI:** GitHub Actions, pytest
- **Deployment:** Render, Neon, Docker, `pgvector/pgvector:pg17`(local deployment)

## Run it locally 

### 1. Prerequisites

* Python 3.13](https://www.python.org/downloads/)
* [Docker](https://docs.docker.com/get-docker/) (for local Postgres with pgvector)
* An OpenAI API key

### 2. Getting code and Python dependencies

* Clone repo - `git clone https://github.com/AntoanNgu/devflow-ai.git`
* Go to correct directory `cd devflow-ai`
* Create venv - `python3.13 -m venv .venv`
* Activate python virtual environment - `source .venv/bin/activate`
* Install requirements - `pip install -r requirements.txt`

### 3. Create your `.env` from the example and fill in your own values

* `cp .env.example .env`
* `OPENAI_API_KEY`: your own key from the OpenAI dashboard
* `JWT_SECRET_KEY`: any long random string, for example from `python -c "import secrets; print(secrets.token_urlsafe(32))"`
* `DATABASE_URL` / `TEST_DATABASE_URL`: fill in the user, password and database names from `docker-compose.yml`

### 4. Start Postgres and create the test database

```bash
   docker compose up -d
   docker compose exec db psql -U Antoan -c "CREATE DATABASE devflow_test;"
```

### 5. Create Tables

* `alembic upgrade head`
* Creates the `users`, `repos` and `chunks` tables and enables pgvector.

### 6. Starting the server

* Start server with `uvicorn app.main:app --reload`from the project root with venv active
* Then open `http://127.0.0.1:8000/docs`

### 7. Running tests

* To run tests: `python -m pytest`
* Tests use fake embedding and LLM clients, so they make no OpenAI calls and cost nothing.

## Limitations

1) **Hosting** - The free Render instance sleeps after inactivity, so the first request can take ~50 s. Next: a paid instance; a keep-alive ping is free but would keep Neon awake and burn its free compute allowance.
2) **Cost and Abuse** - Anyone is able to register as long as they meet the requirements for email and password, OpenAI has a hard limit on budget which stops them from spending. Although hard budget may stop spending, once the limit is hit, OpenAI calls fail for everyone. Next: set a per-user rate-limit.
3) **Reliability** - If the server restarts midway while ingestion is happening, repo status would stay `pending` forever, because the task died before it could mark it `failed`. Next: implement a job queue (redis plus a worker) with retries
4) **Retrieval** - English questions rank docs above code, would use a hybrid search (keyword plus vector). Fixed 50-line chunks can split a function across two chunks; code-aware chunking (one chunk per function or class) would fix this. Next: have code-aware chunking.
5) **Measurement** - Currently answers from the LLM are hand checked. Next: have a recall@5 eval, about 10 questions with known answer files, scored automatically.
6) **The response** - `sources` lists all 5 retrieved chunks even when the answer cites fewer. I'd filter it to the chunks whose `[file:start-end]` label appears in the answer.
7) **Scope** - Frontend is currently not developed and user can only test public GitHub repositories through the backend service. Next: implement a thin frontend, and Github sign-in for private repos
