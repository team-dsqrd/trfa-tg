"""
In-memory database client for deployment without Supabase.
This is a temporary solution - data will be lost on restart.
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import structlog

logger = structlog.get_logger()

class MemoryClient:
    """In-memory database client that mimics Supabase interface."""

    def __init__(self):
        self.users: Dict[int, Dict] = {}
        self.analyses: List[Dict] = []
        self.whitelist: Dict[str, Dict] = {
            # Whitelisted user from the test
            "kali_shankar": {"username": "kali_shankar", "telegram_id": 777777002}
        }
        logger.info("In-memory database initialized")

    async def upsert_user(self, user_data: Dict) -> Dict:
        """Create or update user."""
        telegram_id = user_data["telegram_id"]

        if telegram_id in self.users:
            # Update existing user
            self.users[telegram_id].update(user_data)
        else:
            # Create new user with defaults
            self.users[telegram_id] = {
                **user_data,
                "language": "ru",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }

        logger.info("User upserted", telegram_id=telegram_id, username=user_data.get("username"))
        return self.users[telegram_id]

    async def get_user(self, telegram_id: int) -> Optional[Dict]:
        """Get user by telegram ID."""
        return self.users.get(telegram_id)

    async def update_user_language(self, telegram_id: int, language: str) -> bool:
        """Update user language preference."""
        if telegram_id in self.users:
            self.users[telegram_id]["language"] = language
            self.users[telegram_id]["updated_at"] = datetime.now().isoformat()
            logger.info("User language updated", telegram_id=telegram_id, language=language)
            return True
        return False

    async def get_user_analyses(self, telegram_id: int, limit: int = 10) -> List[Dict]:
        """Get user's analysis history."""
        user_analyses = [
            analysis for analysis in self.analyses
            if analysis.get("telegram_id") == telegram_id
        ]
        return sorted(user_analyses, key=lambda x: x.get("created_at", ""), reverse=True)[:limit]

    async def delete_user_data(self, telegram_id: int) -> bool:
        """Delete all user data."""
        try:
            # Remove user
            if telegram_id in self.users:
                del self.users[telegram_id]

            # Remove user's analyses
            self.analyses = [
                analysis for analysis in self.analyses
                if analysis.get("telegram_id") != telegram_id
            ]

            logger.info("User data deleted", telegram_id=telegram_id)
            return True
        except Exception as e:
            logger.error("Failed to delete user data", telegram_id=telegram_id, error=str(e))
            return False

    async def check_whitelist(self, username: str) -> bool:
        """Check if username is whitelisted."""
        return username in self.whitelist if username else False

# Create global instance
memory_client = MemoryClient()