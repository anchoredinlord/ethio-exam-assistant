# Ethio Exam Assistant 🇪🇹

An AI-powered Ethiopian university entrance examination preparation platform delivered through Telegram.

Built for Grade 11 and Grade 12 students preparing for the Ethiopian University Entrance Examination (EUEE).

---

## What it does

- Practice multiple-choice questions across five subjects (Biology, Mathematics, Physics, Chemistry, English)
- Select difficulty level (Easy / Medium / Hard)
- Receive immediate feedback after each answer
- Get AI-generated explanations for incorrect answers via Groq (Llama)
- Track performance and quiz history with `/progress`
- Simulate timed exam conditions

---

## Tech Stack

| Layer | Technology |
|---|---|
| Bot Interface | Telegram Bot API via `python-telegram-bot` |
| Backend | Python 3.11 · FastAPI · Uvicorn |
| Database | PostgreSQL 16 · SQLAlchemy (async) · Alembic |
| AI | Groq API (Llama 3.1) |
| Config | Pydantic Settings · python-dotenv |
| Logging | structlog |
| Containerisation | Docker · Docker Compose |

---

## Project Structure

```
ethio-exam-assistant/
├── app/
│   ├── main.py                  # FastAPI app factory + lifespan
│   ├── core/
│   │   ├── config.py            # All settings from .env
│   │   ├── logging.py           # Structured logging (structlog)
│   │   └── security.py          # Webhook auth + admin checks
│   ├── api/
│   │   └── health.py            # GET /health endpoint
│   ├── bot/
│   │   ├── handlers/            # Telegram update handlers (Phase 2)
│   │   ├── keyboards/           # Inline & reply keyboard builders
│   │   └── messages/            # Message templates
│   ├── models/                  # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── subject.py
│   │   ├── topic.py
│   │   ├── question.py
│   │   ├── quiz_session.py
│   │   ├── user_answer.py
│   │   ├── user_progress.py
│   │   └── ai_log.py
│   ├── schemas/                 # Pydantic request/response schemas
│   ├── repositories/            # Database query layer
│   ├── services/                # Business logic layer
│   └── database/
│       ├── connection.py        # Async SQLAlchemy engine + session
│       └── migrations/          # Alembic migration scripts
├── scripts/
│   └── seed_questions.py        # Seed initial question bank (Phase 3)
├── tests/
├── .env.example                 # Environment variable template
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
└── docker-compose.yml
```

---

## Local Development Setup

### 1. Prerequisites

- Python 3.11+
- PostgreSQL 14+ (or Docker)
- A Telegram bot token from [@BotFather](https://t.me/BotFather)
- A free Groq API key from [console.groq.com](https://console.groq.com)

### 2. Clone and set up environment

```bash
git clone https://github.com/anchoredinlord/ethio-exam-assistant.git
cd ethio-exam-assistant

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
# Edit .env and fill in:
#   TELEGRAM_BOT_TOKEN
#   GROQ_API_KEY
#   DATABASE_URL
#   DATABASE_URL_SYNC
#   ADMIN_TELEGRAM_IDS
```

### 4. Start PostgreSQL

**Option A — Docker (recommended):**
```bash
docker compose up -d db
```

**Option B — System PostgreSQL:**
```bash
sudo -u postgres createdb ethio_exam_db
```

### 5. Run database migrations

```bash
alembic upgrade head
```

This creates all 8 tables: `users`, `subjects`, `topics`, `questions`, `quiz_sessions`, `user_answers`, `user_progress`, `ai_explanation_logs`.

### 6. Start the FastAPI server

```bash
uvicorn app.main:app --reload
```

Verify it's running:
```bash
curl http://localhost:8000/health
```

### 7. Connect the Telegram webhook (local development)

Install [cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/) or [ngrok](https://ngrok.com/download) and expose port 8000:

```bash
# cloudflared
cloudflared tunnel --url http://localhost:8000

# or ngrok
ngrok http 8000
```

Copy the HTTPS URL into `.env` as `WEBHOOK_BASE_URL`, then restart the server.

---

## Database Schema

Eight tables with explicit relationships, indexes, and constraints:

```
users ──────────────────────────────────────┐
  │                                          │
  ├── quiz_sessions ── user_answers          │
  │       │                │                 │
  │       └── subject      └── question ◄───┤
  │                                          │
  ├── user_progress (per subject)            │
  └── ai_explanation_logs ◄─────────────────┘
```

Key design decisions:
- `questions.correct_option` is the **only** source of truth for scoring. The AI never determines correct answers.
- `questions.is_verified` must be `true` before a question is served to students.
- `quiz_sessions.question_ids` stores the full ordered question sequence, so sessions survive server restarts.
- `user_progress` is a summary table updated after each session — `/progress` is fast regardless of answer history size.

---

## Development Phases

- [x] **Phase 1** — Foundation (FastAPI, PostgreSQL, SQLAlchemy, Alembic, models)
- [x] **Phase 2** — Telegram Bot Integration (/start, /help, keyboards)
- [x] **Phase 3** — Question Bank and Quiz Engine
- [x] **Phase 4** — Groq AI Integration (explanations + question generation)
- [x] **Phase 5** — Student Progress + Exam Simulation (timed exams, review screens)
- [x] **Phase 6** — Admin Commands (generation pipeline, review queue, stats)
- [ ] **Phase 7** — Testing and QA (pytest suite)
- [ ] **Phase 8** — Production Deployment (Render + Supabase)

## Bot Commands

Student commands:

| Command | Description |
|---|---|
| `/start` | Register and show the main menu |
| `/help` | Instructions for using the bot |
| `/progress` | Learning statistics per subject |

Admin commands (restricted via `ADMIN_TELEGRAM_IDS`):

| Command | Description |
|---|---|
| `/genquestions SUBJECT \| TOPIC \| COUNT \| DIFFICULTY` | Draft AI-generated questions, stored unverified |
| `/reviewqueue` | Browse unverified questions with Approve/Reject buttons |
| `/verify <id>` | Approve a question — it becomes visible to students immediately |
| `/reject <id>` | Reject a question — hidden from students and queue |
| `/stats` | Platform-wide statistics |

Question lifecycle: AI-generated questions are stored at generation time
with `is_verified = false`; approving flips that flag on the same row —
no re-insertion. Student quizzes select only `is_verified = true`
questions, and scoring always reads `correct_option` from PostgreSQL,
never from the AI.

---

## Environment Variables

See `.env.example` for the full list. Key variables:

| Variable | Description |
|---|---|
| `TELEGRAM_BOT_TOKEN` | From @BotFather |
| `WEBHOOK_BASE_URL` | Public HTTPS URL for the webhook |
| `DATABASE_URL` | PostgreSQL async URL (`postgresql+asyncpg://...`) |
| `DATABASE_URL_SYNC` | PostgreSQL sync URL for Alembic (`postgresql+psycopg2://...`) |
| `GROQ_API_KEY` | From console.groq.com |
| `GROQ_MODEL` | Default: `llama-3.1-8b-instant` |
| `ADMIN_TELEGRAM_IDS` | Comma-separated admin Telegram user IDs |

---

## License

MIT
