# AI Interviewer

A FastAPI and JavaScript interview-practice application based on the supplied PRD.
The optional Streamlit entry point wraps the existing website without changing its UI or interview workflow.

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
- Streamlit wrapper for deployment through Streamlit Community Cloud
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

## Run with Streamlit

The Streamlit page embeds the existing FastAPI-hosted website. Run both processes locally:

```powershell
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
uvicorn app.main:app --reload
```

In a second terminal, run:

```powershell
streamlit run streamlit_app.py
```

Open the Streamlit URL shown in the terminal, usually <http://localhost:8501>.

## Deploy with Streamlit Community Cloud

1. Deploy the FastAPI application separately and make its website URL publicly accessible.
2. In Streamlit Community Cloud, set **Main file path** to `streamlit_app.py`.
3. In the Streamlit app's secrets, set the FastAPI deployment's root URL:

   ```toml
   AI_INTERVIEWER_WEB_URL = "https://your-deployed-fastapi-site.example.com"
   ```

Use TOML syntax as shown; do not paste `.env` lines such as `KEY=value` into this field. The Streamlit wrapper only needs `AI_INTERVIEWER_WEB_URL`. Configure backend variables such as API keys and the database on the FastAPI hosting service, not in Streamlit secrets.

The URL must point to the website root (the same FastAPI service serves the frontend and `/api` endpoints). `.streamlit/secrets.toml` is ignored by Git.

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
