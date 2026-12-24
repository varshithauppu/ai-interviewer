from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.routes import router
from app.config import get_settings
from app.database import engine
from app.models import Base


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "sqlite":
        with engine.begin() as connection:
            columns = {
                row[1]
                for row in connection.execute(text("PRAGMA table_info(candidates)")).fetchall()
            }
            if "email" not in columns:
                connection.execute(text("ALTER TABLE candidates ADD COLUMN email VARCHAR(320)"))
            if "account_id" not in columns:
                connection.execute(
                    text("ALTER TABLE candidates ADD COLUMN account_id VARCHAR REFERENCES users(id)")
                )
            connection.execute(
                text("CREATE INDEX IF NOT EXISTS ix_candidates_account_id ON candidates (account_id)")
            )
    yield


app = FastAPI(
    title="AI Interviewer",
    description="A role-specific practice interview application",
    version="1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)

static_dir = Path(__file__).resolve().parent.parent / "static"
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
