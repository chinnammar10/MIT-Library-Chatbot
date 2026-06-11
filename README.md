# AI Library Recommendation System

Full-stack DBMS project for an AI-powered library chatbot. Students can ask natural-language questions, search books, view availability, receive personalized recommendations, and get RAG-style exam guidance from book summaries, syllabus snippets, and previous question-paper snippets.

## Stack

- Frontend: React, TypeScript, Tailwind CSS, Zustand, Framer Motion, Recharts, lucide-react
- Backend: FastAPI, SQLAlchemy, JWT auth, hybrid recommendation service
- Database: PostgreSQL in Docker, SQLite fallback for local backend demos
- AI/RAG: Offline response composer by default, with configuration placeholders for OpenAI, Gemini, Ollama, LangChain, ChromaDB, and sentence-transformers

## Quick Start

```bash
docker compose up --build
```

Open:

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/api/docs

Seeded logins:

- Student: `student@example.com` / `password123`
- Librarian: `librarian@example.com` / `password123`
- Admin: `admin@example.com` / `password123`

## Local Development

Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Optional AI/vector dependencies:

```bash
cd backend
pip install -r requirements-ai.txt
```

On Windows, ChromaDB may require Microsoft C++ Build Tools because `chroma-hnswlib` can compile from source. The base backend intentionally runs without those optional packages for smooth classroom demos.

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Core API

- `POST /api/auth/login`
- `POST /api/auth/register`
- `GET /api/books`
- `GET /api/books/{id}`
- `POST /api/books`
- `PUT /api/books/{id}`
- `DELETE /api/books/{id}`
- `GET /api/recommendations/{userId}`
- `POST /api/chat`
- `POST /api/ratings`
- `GET /api/ratings`
- `GET /api/dashboard`
- `GET /api/analytics`
- `GET /api/rag/documents`

## Recommendation Formula

The backend ranks available books using:

```text
Recommendation Score = 0.4 * Similarity + 0.4 * User Preference + 0.2 * Popularity
```

Similarity is content-based from user profile, query, and book metadata. User preference uses borrowing/rating overlap with similar students. Popularity comes from library demand.

## RAG Viva Enhancement

The chat endpoint retrieves context from:

- Book descriptions
- DBMS syllabus snippets
- Previous question-paper snippets

Example:

```text
Which DBMS book should I study for normalization and SQL joins?
```

The bot returns matching DBMS books plus focused exam topics such as normalization, SQL joins, functional dependencies, and transaction schedules.
