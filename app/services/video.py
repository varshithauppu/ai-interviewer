import re

from app.config import get_settings


class VideoService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def create_session(self, _interview_id: str) -> dict:
        agent_id = self.settings.beyond_presence_agent_id.strip()
        if not agent_id:
            return {
                "available": False,
                "message": "Beyond Presence is not configured. Set BEYOND_PRESENCE_AGENT_ID to your Managed Agent ID.",
            }
        if not re.fullmatch(r"[A-Za-z0-9-]{1,128}", agent_id):
            return {
                "available": False,
                "message": "BEYOND_PRESENCE_AGENT_ID must contain only letters, numbers, and hyphens.",
            }
        return {
            "available": True,
            "embed_url": f"https://bey.chat/{agent_id}",
        }
