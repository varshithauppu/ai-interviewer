import httpx
from urllib.parse import urlparse

from app.config import get_settings


class VideoService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def create_session(self, interview_id: str) -> dict:
        if not self.settings.beyond_presence_api_key or not self.settings.beyond_presence_base_url:
            return {
                "available": False,
                "message": "Video/avatar service credentials are not configured. Text interview mode is available.",
            }
        parsed_url = urlparse(self.settings.beyond_presence_base_url)
        if parsed_url.scheme != "https" or not parsed_url.netloc:
            return {
                "available": False,
                "message": "The video provider base URL must be a valid HTTPS URL. Configure the provider's documented API URL or use text mode.",
            }
        try:
            response = httpx.post(
                f"{self.settings.beyond_presence_base_url.rstrip('/')}/sessions",
                headers={"Authorization": f"Bearer {self.settings.beyond_presence_api_key}"},
                json={"metadata": {"interview_id": interview_id}},
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            return {"available": True, "session": data}
        except httpx.TimeoutException:
            return {"available": False, "message": "The video provider timed out. Please use text mode."}
        except httpx.HTTPError:
            return {"available": False, "message": "The video provider is unavailable. Please use text mode."}
