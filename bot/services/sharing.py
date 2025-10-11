"""
Sharing service for analysis results.
"""

from typing import Optional, Dict
from datetime import datetime, timedelta
import hashlib
import random
import string
import structlog

from bot.database.memory_client import memory_client as supabase_client
from bot.config import settings


logger = structlog.get_logger()


class SharingService:
    """Handles sharing of analysis results."""

    def __init__(self):
        """Initialize the sharing service."""
        self.bot_username = None  # Will be set when bot starts

    def set_bot_username(self, username: str):
        """Set the bot's username for generating links."""
        self.bot_username = username
        logger.info(f"Bot username set for sharing: @{username}")

    def generate_share_code(self) -> str:
        """Generate a unique share code."""
        # Use combination of timestamp and random for uniqueness
        timestamp = str(int(datetime.utcnow().timestamp()))
        random_str = ''.join(random.choices(string.ascii_letters + string.digits, k=4))
        return f"{random_str}{timestamp[-4:]}"

    async def create_share_link(
        self,
        analysis_id: str,
        user_id: int
    ) -> Optional[str]:
        """
        Create a shareable link for an analysis.

        Args:
            analysis_id: UUID of the analysis
            user_id: Telegram user ID who is sharing

        Returns:
            Share code or None if failed
        """
        try:
            # Get database user
            db_user = await supabase_client.get_user(user_id)
            if not db_user:
                logger.error("User not found", telegram_id=user_id)
                return None

            # Generate unique share code
            share_code = self.generate_share_code()

            # Store in database
            share_data = {
                "analysis_id": analysis_id,
                "share_code": share_code,
                "shared_by_user_id": db_user['id'],
                "expires_at": (datetime.utcnow() + timedelta(days=7)).isoformat(),
                "is_active": True
            }

            response = supabase_client.client.table("shared_analyses").insert(
                share_data
            ).execute()

            if response.data:
                logger.info(
                    "Share link created",
                    share_code=share_code,
                    analysis_id=analysis_id
                )
                return share_code

            return None

        except Exception as e:
            logger.error(
                "Failed to create share link",
                error=str(e),
                analysis_id=analysis_id
            )
            return None

    def format_share_link(self, share_code: str) -> str:
        """
        Format the complete shareable link.

        Args:
            share_code: The share code

        Returns:
            Complete Telegram deep link
        """
        if not self.bot_username:
            logger.warning("Bot username not set")
            return f"Share code: {share_code}"

        return f"https://t.me/{self.bot_username}?start=share_{share_code}"

    async def get_shared_analysis(self, share_code: str) -> Optional[Dict]:
        """
        Retrieve a shared analysis.

        Args:
            share_code: The share code

        Returns:
            Analysis data or None if not found/expired
        """
        try:
            # Get share record
            response = supabase_client.client.table("shared_analyses").select(
                "*, analyses(*)"
            ).eq(
                "share_code", share_code
            ).eq(
                "is_active", True
            ).gte(
                "expires_at", datetime.utcnow().isoformat()
            ).single().execute()

            if response.data:
                # Increment view count
                supabase_client.client.table("shared_analyses").update({
                    "view_count": response.data["view_count"] + 1
                }).eq("share_code", share_code).execute()

                # Log analytics
                await self.track_share_view(share_code)

                return response.data["analyses"]

            return None

        except Exception as e:
            logger.error(
                "Failed to get shared analysis",
                error=str(e),
                share_code=share_code
            )
            return None

    async def track_share_view(
        self,
        share_code: str,
        viewer_telegram_id: Optional[int] = None
    ) -> bool:
        """
        Track analytics for share views.

        Args:
            share_code: The share code
            viewer_telegram_id: Telegram ID of viewer (if available)

        Returns:
            True if tracking was successful
        """
        try:
            analytics_data = {
                "share_code": share_code,
                "viewer_telegram_id": viewer_telegram_id,
                "viewed_at": datetime.utcnow().isoformat()
            }

            supabase_client.client.table("share_analytics").insert(
                analytics_data
            ).execute()

            return True

        except Exception as e:
            logger.error(
                "Failed to track share view",
                error=str(e),
                share_code=share_code
            )
            return False

    async def track_conversion(
        self,
        share_code: str,
        new_user_id: int
    ) -> bool:
        """
        Track when a shared analysis leads to a new user.

        Args:
            share_code: The share code that brought the user
            new_user_id: Telegram ID of the new user

        Returns:
            True if tracking was successful
        """
        try:
            # Update analytics to mark conversion
            supabase_client.client.table("share_analytics").update({
                "converted_to_user": True
            }).eq(
                "share_code", share_code
            ).eq(
                "viewer_telegram_id", new_user_id
            ).execute()

            logger.info(
                "Share conversion tracked",
                share_code=share_code,
                new_user_id=new_user_id
            )

            return True

        except Exception as e:
            logger.error(
                "Failed to track conversion",
                error=str(e),
                share_code=share_code
            )
            return False

    def format_share_message(
        self,
        analysis_summary: str,
        share_link: str,
        include_cta: bool = True
    ) -> str:
        """
        Format a shareable message with analysis and CTA.

        Args:
            analysis_summary: Summary of the analysis
            share_link: The shareable link
            include_cta: Whether to include call-to-action

        Returns:
            Formatted message for sharing
        """
        message = f"🔍 **Risk Analysis Results**\n\n{analysis_summary}\n\n"

        if include_cta:
            message += (
                "──────────────────\n"
                "🚨 **Try TheRedFlagApp NOW!**\n"
                "Get your first analysis FREE!\n\n"
                f"👉 {share_link}\n\n"
                "Protect yourself with AI-powered dating safety analysis. "
                "Know the red flags before it's too late!"
            )

        return message

    async def get_user_shares(
        self,
        user_id: int,
        limit: int = 10
    ) -> list:
        """
        Get list of analyses shared by a user.

        Args:
            user_id: Telegram user ID
            limit: Maximum number of results

        Returns:
            List of shared analyses
        """
        try:
            db_user = await supabase_client.get_user(user_id)
            if not db_user:
                return []

            response = supabase_client.client.table("shared_analyses").select(
                "*, analyses(nickname, risk_level, created_at)"
            ).eq(
                "shared_by_user_id", db_user['id']
            ).order(
                "created_at", desc=True
            ).limit(limit).execute()

            return response.data or []

        except Exception as e:
            logger.error(
                "Failed to get user shares",
                error=str(e),
                user_id=user_id
            )
            return []


# Create singleton instance
sharing_service = SharingService()