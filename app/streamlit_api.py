import asyncio
import os
from collections.abc import Mapping
from typing import Any

import httpx
from fastapi import FastAPI


BACKEND_SETTING_KEYS = (
    "APP_ENV",
    "DATABASE_URL",
    "GROQ_API_KEY",
    "GROQ_MODEL",
    "BEYOND_PRESENCE_API_KEY",
    "BEYOND_PRESENCE_BASE_URL",
    "BEYOND_PRESENCE_AGENT_ID",
    "MAX_RESUME_SIZE_MB",
    "INTERVIEW_QUESTION_COUNT",
    "CORS_ORIGINS",
)


class APIRequestError(RuntimeError):
    pass


def apply_backend_secrets(secret_values: Mapping[str, object]) -> None:
    for key in BACKEND_SETTING_KEYS:
        value = secret_values.get(key)
        if value is None:
            continue
        if not isinstance(value, (str, int, float, bool)):
            raise ValueError(f"Streamlit secret {key} must be a TOML string or number.")
        os.environ[key] = str(value)


def request_api(
    api_app: FastAPI,
    method: str,
    path: str,
    *,
    headers: Mapping[str, str] | None = None,
    json_body: Any = None,
    files: Mapping[str, tuple[str, bytes, str]] | None = None,
) -> Any:
    async def send_request() -> httpx.Response:
        async with api_app.router.lifespan_context(api_app):
            transport = httpx.ASGITransport(app=api_app)
            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://streamlit.internal",
            ) as client:
                return await client.request(
                    method,
                    path,
                    headers=dict(headers or {}),
                    json=json_body,
                    files=files,
                )

    response = asyncio.run(send_request())

    try:
        payload = response.json()
    except ValueError as exc:
        raise APIRequestError("The interview service returned an invalid response.") from exc

    if not response.is_success:
        detail = payload.get("detail") if isinstance(payload, dict) else None
        raise APIRequestError(str(detail or f"The request failed with status {response.status_code}."))
    return payload
