# AI Interviewer

A FastAPI and JavaScript interview-practice application based on the supplied PRD.

## Features

- Candidate and target-role validation
- Private PDF resume upload and text extraction
- Groq-powered resume analysis, question generation, answer evaluation, and final feedback
- Graceful offline fallback responses when Groq is not configured
- Text interview workflow with saved progress
- Beyond Presence integration hook with a text-mode fallback
- Weighted question and overall scoring
- Account registration and login with salted scrypt password hashes
- Expiring account sessions and account-linked interview history
- Try Demo flow for running interviews without an account
- SQLite persistence and interview session ownership tokens
- OpenAPI documentation and Pytest coverage

## Setup

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>.

## Environment

Copy `.env.example` to `.env` and configure:

- `GROQ_API_KEY` and `GROQ_MODEL` for live AI operations
- `BEYOND_PRESENCE_API_KEY` and `BEYOND_PRESENCE_BASE_URL` for the provider integration
- `MAX_RESUME_SIZE_MB` for upload limits
- `DATABASE_URL` for database configuration

Do not commit `.env` or real API credentials.

## API documentation

When the server is running, open:

- <http://127.0.0.1:8000/docs>
- <http://127.0.0.1:8000/redoc>

Every private interview endpoint requires the `X-Session-Token` response value returned when an interview is created.
Account endpoints use the bearer token returned by `/api/auth/register` or `/api/auth/login`. Passwords are stored as salted scrypt hashes; the browser keeps the returned session token for the signed-in experience.

Create an account from the landing page or use **Try Demo** to begin without signing in. Demo interviews are not attached to an account.

## Tests

```powershell
python -m pytest
```

## Privacy and retention

Uploaded resumes are stored under `data/resumes/` outside the public static directory. Delete an interview through `DELETE /api/interviews/{id}` to remove its database records and local resume file. No video or audio recording is stored in the MVP.
