# AI Interview Coach

A production-grade, backend-focused AI technical interview platform that generates personalized interview questions using **Hybrid RAG**, evaluates candidate answers with structured LLM output, dynamically adapts difficulty based on performance, and ensures high availability with **automatic LLM failover** and **PostgreSQL observability**.

## Evaluation Metrics

Evaluated via `evals/run_eval.py` against a golden dataset (`evals/dataset.json`) spanning weak, average, and strong backend engineering answers (each scored twice to measure judge consistency):

| Metric | Result | Target |
| :--- | :---: | :---: |
| **Score Range Accuracy** | **100.0% (5/5)** | ≥ 80% |
| **Scoring Consistency (±1 pt)** | **100.0% (5/5)** | ≥ 90% |
| **Avg Score Delta (Run 1 vs Run 2)** | **0.2** | ≤ 0.5 |

## Architecture Highlights

- **Hybrid RAG Pipeline:** Combines **ChromaDB** dense vector search with **BM25** keyword retrieval, merged via **Reciprocal Rank Fusion (RRF)** and refined with **Cross-Encoder reranking** for high-precision resume context retrieval.
- **Resilient LLMOps Failover:** Automatic fallback from **Google Gemini 2.5 Flash** to **Groq (`llama-3.3-70b-versatile`)** on errors, rate limits, or `503 UNAVAILABLE` outages—keeping interviews running without interruption.
- **Observability & Telemetry:** Dedicated PostgreSQL `llm_usage_logs` table tracking `provider`, `model`, `latency_ms`, `total_tokens`, estimated cost, and errors on every LLM call.
- **Adaptive Interview Engine:** Stateful interview loop that adjusts subsequent question difficulty dynamically based on the candidate's previous evaluation score.
- **Standalone Streaming Evaluation:** Decoupled `POST /evaluate/stream` endpoint for rapid, session-less answer grading with real-time streamed feedback.

## System Architecture

```text
User Authentication (JWT / HTTPBearer)
        |
        v
Resume Upload -> Chunking -> ChromaDB + BM25 Index
        |
        v
Start Interview (Role / Experience / Difficulty / Personality)
        |
        v
Hybrid RAG Retrieval (Dense + BM25 -> RRF -> Cross-Encoder Rerank)
        |
        v
Generate Contextual Question (Gemini 2.5 Flash ──failover──> Groq Llama 3.3 70B)
        |
        v
Candidate Submits Answer -> Structured Pydantic Evaluation
        |
        +---- Log telemetry (latency, tokens, provider, error) to llm_usage_logs
        |
        v
Adaptive Difficulty (8–10: Hard | 5–7: Medium | 0–4: Easy)
        |
        v
Generate Follow-Up Question -> ... -> Structured Interview Summary
```

## Key Features

- **Personalized Question Generation:** Dynamic technical questions tailored to target role, experience level, difficulty, interviewer persona (`Friendly`, `Strict`, `FAANG`, `Startup CTO`, `HR`), and retrieved resume context.
- **Adaptive Difficulty Loop:** Dynamically scales question difficulty based on the candidate's previous answer score:

| Score | Next Difficulty |
| :---: | :---: |
| 8–10 | Hard |
| 5–7 | Medium |
| 0–4 | Easy |

- **Structured AI Answer Evaluation:** Returns Pydantic-validated JSON containing technical accuracy, completeness, clarity of explanation, depth of knowledge, strengths, weaknesses, improvement areas, ideal answer, feedback, and numerical score.
- **Resume-Aware Interviewing:** Parses uploaded resumes, indexes them for hybrid retrieval, and grounds questions directly in the candidate's actual projects and experience.
- **Session Management & Summary:** Persists full interview history in PostgreSQL and generates a structured end-of-session summary with overall assessment, strengths, weaknesses, improvement areas, and recommended topics.
- **Secure Authentication:** Password hashing with bcrypt and JWT authentication (`HTTPBearer`), fully integrated with Swagger UI (`/docs`) authorization.

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python, FastAPI, Pydantic, SQLModel, SQLAlchemy |
| **Database** | PostgreSQL (`llm_usage_logs`, users, sessions, Q&A, resumes) |
| **AI & LLMOps** | Google Gemini (`gemini-2.5-flash`), Groq (`llama-3.3-70b-versatile`), automatic failover, structured outputs |
| **Hybrid RAG** | ChromaDB (dense vectors), BM25 (sparse keywords), Reciprocal Rank Fusion (RRF), Cross-Encoder reranking |
| **Auth & Security** | JWT (`HTTPBearer`), bcrypt password hashing, environment-based secrets |
| **Testing & CI** | Pytest, FastAPI `TestClient`, GitHub Actions, custom LLM eval suite (`evals/`) |
| **Deployment** | Render, PostgreSQL, GitHub |

## API Endpoints

### Authentication
| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `POST` | `/signup` | Register a new user account |
| `POST` | `/login` | Authenticate and receive a JWT access token |

### Resume Management
| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `POST` | `/upload_resume` | Upload, parse, and index a candidate resume |
| `GET` | `/my-resumes` | List resumes belonging to the authenticated user |

### Interview Workflow
| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `POST` | `/start-interview` | Initialize a session and generate the first RAG-grounded question |
| `POST` | `/submit-answer` | Evaluate an answer, log telemetry, adapt difficulty, and generate the next question |
| `POST` | `/end-interview` | Close an active interview session |
| `GET` | `/interview-summary/{session_id}` | Generate and retrieve the structured session summary |

### Standalone Evaluation
| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `POST` | `/evaluate/stream` | Stream real-time evaluation feedback for a standalone question/answer pair (no session required) |

## Project Structure

```text
ai_interview_coach/
├── .github/workflows/       # CI pipeline
├── evals/                   # Golden dataset & automated LLM judge evaluation
│   ├── dataset.json
│   └── run_eval.py
├── models/                  # SQLModel database entities
├── prompts/                 # Structured prompt templates
├── providers/               # Gemini/Groq failover client & context builder
├── ragengine/               # Hybrid RAG (ChromaDB + BM25 + RRF + reranker)
├── routers/                 # FastAPI route handlers & JWT auth
├── schemas/                 # Pydantic request/response schemas
├── services/                # Core interview business logic
├── test/                    # Automated Pytest suite
├── app.py                   # FastAPI application entrypoint
├── create_table.py          # Database initialization script
├── database.py              # PostgreSQL engine & session management
├── requirements.txt
└── README.md
```

## Local Setup

### 1. Clone the repository
```bash
git clone [https://github.com/anjana-oss/ai_interview_coach.git](https://github.com/anjana-oss/ai_interview_coach.git)
cd ai_interview_coach
```

### 2. Create and activate a virtual environment
**Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```
**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
Create a `.env` file in the project root:
```env
DATABASE_URL=your_postgresql_connection_url
GEMINI_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
SECRET_KEY=your_jwt_secret_key
```
*(Never commit `.env`, API keys, or database credentials to version control.)*

### 5. Initialize the database
```bash
python create_table.py
```

### 6. Run the server
```bash
uvicorn app:app --reload
```
- **API:** `http://127.0.0.1:8000`
- **Swagger UI:** `http://127.0.0.1:8000/docs`

## Testing & Evaluation

Run the automated API test suite:
```bash
python -m pytest
```
Run the LLM evaluation harness against the golden dataset:
```bash
python evals/run_eval.py
```

## Observability Query Example

Inspect recent LLM calls, latency, token usage, and failover events directly in PostgreSQL:
```sql
SELECT provider, model, latency_ms, total_tokens, error
FROM llm_usage_logs
ORDER BY id DESC
LIMIT 5;
```

## Security

- JWT authentication with `HTTPBearer` and bcrypt password hashing
- Protected user-scoped endpoints for resumes and interview sessions
- Environment-based secrets and credentials (never committed to source control)

## Future Improvements

- Real-time voice interviews and text-to-speech question playback
- Candidate performance dashboards and interview session replay
- Support for additional LLM providers

## Author

**Anjana**  
Computer Science Engineering Student  
GitHub: [https://github.com/anjana-oss](https://github.com/anjana-oss)
````
