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
# AI Interview Coach

An AI-powered technical interview platform that generates personalized interview questions, evaluates candidate answers, adapts interview difficulty based on performance, and uses resume context to create a more relevant interview experience.

## Overview

AI Interview Coach is a backend-focused AI application built with Python, FastAPI, PostgreSQL, SQLModel, and Google Gemini.

Instead of relying on a fixed question bank, the platform dynamically generates technical interview questions based on the candidate's role, experience level, difficulty, personality, resume context, and previous interview performance.

The system evaluates candidate responses using structured LLM output and continuously adapts the interview based on performance.

## Key Features

### AI-Powered Question Generation

- Dynamic technical interview question generation using Google Gemini
- Role-based question generation
- Experience-level customization
- Configurable interview difficulty
- Interview personality customization
- Contextual follow-up questions

### Adaptive Interview Difficulty

The interview dynamically adjusts the difficulty of subsequent questions based on the candidate's previous answer score.

| Score | Next Difficulty |
|-------|-----------------|
| 8–10  | Hard            |
| 5–7   | Medium          |
| 0–4   | Easy            |

The adaptive interview loop works as follows:

    Candidate Answer
           |
           v
    AI Answer Evaluation
           |
           v
    Performance Score
           |
           v
    Difficulty Selection
           |
           +---- 8–10 ----> Hard
           |
           +---- 5–7 -----> Medium
           |
           +---- 0–4 -----> Easy
           |
           v
    Generate Next Question

### Structured AI Answer Evaluation

Candidate answers are evaluated using Google Gemini based on:

- Technical accuracy
- Completeness
- Clarity of explanation
- Depth of knowledge
- Strengths
- Weaknesses
- Improvement areas
- Ideal answer
- Feedback
- Performance score

The evaluation response is returned as structured data and validated using Pydantic schemas.

### Resume-Aware Interviewing

Candidates can upload resumes that are processed and used as interview context.

Relevant information from the candidate's resume can be retrieved during the interview to generate more personalized questions and follow-up questions.

### Retrieval-Augmented Generation

The application uses Retrieval-Augmented Generation (RAG) to retrieve relevant resume information and provide it as context to the LLM.

    Resume
       |
       v
    Resume Processing
       |
       v
    Document Chunks
       |
       v
    Vector Storage
       |
       v
    Semantic Retrieval
       |
       v
    Relevant Resume Context
       |
       v
    LLM Question Generation

### Contextual Follow-Up Questions

The system maintains interview context and generates follow-up questions based on previous candidate responses.

This allows the interview to continue naturally instead of selecting unrelated questions.

### Interview Session Management

The application maintains interview-specific state including:

- User
- Interview session
- Role
- Experience level
- Difficulty
- Personality
- Questions
- Answers
- Evaluations
- Interview progression

### AI Interview Summary

After an interview, the system generates a structured summary containing:

- Overall assessment
- Strengths
- Weaknesses
- Improvement areas
- Recommended topics

### Authentication and Authorization

The API includes protected resources using:

- JWT authentication
- Password hashing
- Protected endpoints
- User-specific interview sessions
- User-specific resume data

### Persistent Data Storage

PostgreSQL is used for persistent application data.

SQLModel and SQLAlchemy are used for database interaction.

The system stores:

- Users
- Interview sessions
- Questions
- Answers
- Evaluations
- Resume information

### REST API

The application exposes its functionality through FastAPI REST endpoints.

FastAPI also provides automatically generated OpenAPI documentation and Swagger UI.

## Technology Stack

### Backend

- Python
- FastAPI
- Pydantic
- SQLModel
- SQLAlchemy
- PostgreSQL

### AI and LLM

- Google Gemini
- Gemini 2.5 Flash
- Structured LLM output
- LLM-based answer evaluation
- Dynamic question generation
- Adaptive interview logic

### Retrieval

- Retrieval-Augmented Generation (RAG)
- Resume processing
- Semantic retrieval
- Vector storage

### Authentication and Security

- JWT
- Password hashing
- Protected API endpoints
- Environment-based secrets

### Testing and CI

- Pytest
- FastAPI TestClient
- Automated API testing
- GitHub Actions

### Deployment

- Render
- PostgreSQL
- GitHub
- Production environment variables

## Project Structure

    ai_interview_coach/
    |
    +-- .github/
    |   +-- workflows/
    |
    +-- models/
    |
    +-- prompts/
    |
    +-- providers/
    |
    +-- ragengine/
    |
    +-- routers/
    |
    +-- schemas/
    |
    +-- services/
    |
    +-- test/
    |
    +-- uploads/
    |
    +-- app.py
    +-- create_table.py
    +-- database.py
    +-- resume.py
    +-- requirements.txt
    +-- README.md

## Interview Flow

    User Authentication
            |
            v
    Create Interview
            |
            v
    Role / Experience / Difficulty / Personality
            |
            v
    Resume Context Retrieval
            |
            v
    Generate Interview Question
            |
            v
    Candidate Submits Answer
            |
            v
    Gemini Evaluation
            |
            v
    Performance Score
            |
            v
    Adaptive Difficulty
            |
            v
    Generate Contextual Follow-Up
            |
            v
    Continue Interview
            |
            v
    Generate Interview Summary

## API

The application exposes a REST API using FastAPI.

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/signup` | Create a new user |
| POST | `/login` | Authenticate a user and obtain a JWT |

### Resume

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/upload_resume` | Upload and process a resume |

### Interview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/start-interview` | Start a new interview |
| POST | `/submit-answer` | Submit and evaluate an answer |
| POST | `/end-interview` | End an interview session |
| GET | `/interview-summary/{session_id}` | Generate an interview summary |

### API Documentation

Interactive Swagger documentation is available at:

https://ai-interview-coach-bv0q.onrender.com/docs

## Testing

The project includes automated API tests using Pytest and FastAPI TestClient.

The test suite covers:

- Authentication
- Signup validation
- Login validation
- Invalid credentials
- Interview creation
- Resume validation
- Protected endpoints
- Answer submission
- Interview completion
- Interview summaries
- Resume upload validation

Run the test suite with:

    pytest

Current test status:

    20 tests passed

## Continuous Integration

GitHub Actions is used to automatically run the test suite.

The CI workflow validates the application in a clean environment and runs automated API tests against PostgreSQL.

This helps ensure that changes do not break existing backend functionality.

## Database

The application uses PostgreSQL for persistent data storage.

SQLModel and SQLAlchemy are used for database modeling and interaction.

Database entities include:

- Users
- Interview sessions
- Questions
- Answers
- Evaluations
- Resume data

Database tables can be initialized using:

    python create_table.py

## Environment Variables

Create a `.env` file locally with the required configuration:

    DATABASE_URL=your_database_url
    GEMINI_KEY=your_gemini_api_key
    GROQ_API_KEY=your_groq_api_key
    SECRET_KEY=your_secret_key

Never commit API keys, database credentials, or `.env` files to the repository.

For production, these values are configured through Render environment variables.

## Local Setup

### 1. Clone the Repository

    git clone https://github.com/anjana-oss/ai_interview_coach.git
    cd ai_interview_coach

### 2. Create a Virtual Environment

Windows:

    python -m venv .venv

Activate:

    .venv\Scripts\activate

macOS/Linux:

    python3 -m venv .venv
    source .venv/bin/activate

### 3. Install Dependencies

    pip install -r requirements.txt

### 4. Configure Environment Variables

Create a `.env` file:

    DATABASE_URL=your_database_url
    GEMINI_KEY=your_gemini_api_key
    GROQ_API_KEY=your_groq_api_key
    SECRET_KEY=your_secret_key

### 5. Initialize the Database

    python create_table.py

### 6. Start the Application

    uvicorn app:app --reload

The API will be available at:

    http://127.0.0.1:8000

Swagger UI:

    http://127.0.0.1:8000/docs

## Deployment

The application is deployed using Render.

Live API:

   https://ai-interview-coach-bv0q.onrender.com

Interactive Swagger documentation:

   https://ai-interview-coach-bv0q.onrender.com/docs

Production configuration uses environment variables for API keys, authentication secrets, and database credentials.

## Engineering Highlights

This project demonstrates practical experience with:

- Backend API development
- REST API design
- FastAPI
- PostgreSQL
- SQLModel
- SQLAlchemy
- JWT authentication
- Password hashing
- Google Gemini
- LLM integration
- Structured LLM output
- Pydantic validation
- Resume processing
- Retrieval-Augmented Generation
- Semantic retrieval
- Context-aware generation
- Adaptive decision logic
- Dynamic interview difficulty
- AI answer evaluation
- Persistent interview sessions
- Automated testing
- Continuous Integration
- Cloud deployment
- Environment-based configuration

## Design Decisions

### FastAPI

FastAPI provides the API layer for the application and automatically generates OpenAPI and Swagger documentation.

### PostgreSQL

PostgreSQL provides persistent relational storage for users, interviews, questions, answers, and evaluations.

### Structured LLM Output

The answer evaluation system uses structured LLM responses so that fields such as scores, strengths, weaknesses, and feedback can be consumed reliably by backend logic.

### Adaptive Difficulty

A static interview does not respond to candidate performance.

The adaptive interview engine uses the evaluation score from the previous answer to determine the difficulty of the next question.

Strong performance increases the difficulty, average performance maintains a moderate level, and weak performance reduces the difficulty.

### Retrieval-Augmented Generation

Resume retrieval provides relevant candidate information to the LLM when generating interview questions.

This allows questions to be personalized around the candidate's actual experience.

## Example Adaptive Interview

A candidate begins with a medium-difficulty question.

    Question
       |
       v
    Candidate Answer
       |
       v
    AI Score: 9/10
       |
       v
    Next Difficulty: Hard
       |
       v
    Generate Next Question

If the candidate performs poorly:

    Question
       |
       v
    Candidate Answer
       |
       v
    AI Score: 3/10
       |
       v
    Next Difficulty: Easy
       |
       v
    Generate Next Question

## Security

Sensitive configuration is stored using environment variables rather than being hardcoded into the application.

The project uses:

- JWT authentication
- Password hashing
- Protected API endpoints
- Environment-based API keys
- Environment-based database credentials
- Environment-based application secrets

Never commit secrets to GitHub.

## Future Improvements

- Real-time voice interviews
- Text-to-speech interview questions
- Advanced interview analytics
- Candidate performance dashboards
- Interview session replay
- Additional LLM providers
- Improved resume retrieval
- Specialized interview modes
- Real-time interview interaction

## Project Goals

AI Interview Coach demonstrates how backend engineering and generative AI can be combined to build an interactive application with:

- Real application state
- Persistent data
- Retrieval systems
- Structured LLM outputs
- Authentication
- Automated testing
- Continuous integration
- Cloud deployment
- Adaptive decision-making

The project focuses on building a complete AI-powered backend workflow rather than a simple chatbot.

## Author

Anjana Nv

Computer Science Engineering Student

GitHub: https://github.com/anjana-oss
