# AI Interviewer

An interview-practice application with a FastAPI backend and JavaScript website, plus a native Streamlit entry point that can run the same interview workflow in a single Streamlit deployment.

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
- Native Streamlit interface for single-service deployment through Streamlit Community Cloud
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

The native Streamlit interface calls the existing FastAPI application in-process, so no separate backend process or public backend URL is needed:

```powershell
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
streamlit run streamlit_app.py
```

Open the Streamlit URL shown in the terminal, usually <http://localhost:8501>.

## Deploy with Streamlit Community Cloud

1. Deploy this repository to Streamlit Community Cloud.
2. Set **Main file path** to `streamlit_app.py`.
3. In the app's **Secrets** settings, add backend configuration in TOML format. For example:

   ```toml
   APP_ENV = "production"
   DATABASE_URL = "sqlite:///./ai_interviewer.db"
   GROQ_API_KEY = ""
   GROQ_MODEL = "qwen/qwen3.8-27b"
   BEYOND_PRESENCE_API_KEY = ""
   BEYOND_PRESENCE_BASE_URL = ""
   MAX_RESUME_SIZE_MB = 5
   INTERVIEW_QUESTION_COUNT = 3
   ```

Replace the empty `GROQ_API_KEY` value with a valid key if live AI analysis and feedback are required; keep it blank to use the built-in offline fallbacks. Configure the Beyond Presence key and its documented HTTPS base URL only if using that provider. Do not put an API key in the `BEYOND_PRESENCE_BASE_URL` field.

Streamlit Secrets must be valid TOML, unlike `.env` files: text values require quotes, while numbers do not. The sample configuration is in `.streamlit/secrets.toml.example`; the real `.streamlit/secrets.toml` is ignored by Git.

The app runs the interview API in the Streamlit process; it does not require a separate backend URL or hosting service. Streamlit Cloud's local filesystem is not durable storage, so the default SQLite database and uploaded resumes may be lost when the app restarts or redeploys. Reliable persistence requires durable storage.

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
