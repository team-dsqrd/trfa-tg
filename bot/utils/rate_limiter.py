"""
Rate limiting utilities for TheRedFlagApp bot.
"""

from datetime import datetime, timedelta
from typing import Tuple, Optional
import redis.asyncio as redis
import structlog

from bot.config import settings


logger = structlog.get_logger()


class RateLimiter:
    """Handles rate limiting for users."""
    
    def __init__(self):
        """Initialize the rate limiter with Redis connection."""
        self.redis_client = None
        self._connect_redis()
    
    def _connect_redis(self):
        """Connect to Redis if available."""
        try:
            self.redis_client = redis.from_url(
                settings.redis_url,
                max_connections=settings.redis_max_connections,
                decode_responses=True
            )
            logger.info("Redis connected for rate limiting")
        except Exception as e:
            logger.warning("Redis not available, using database for rate limiting", error=str(e))
            self.redis_client = None
    
    async def check_limit(
        self,
        telegram_id: int,
        limit_type: str = "daily"
    ) -> Tuple[bool, int]:
        """
        Check if user has exceeded their rate limit.

        Args:
            telegram_id: Telegram user ID
            limit_type: Type of limit to check (hourly, daily)

        Returns:
            Tuple of (can_proceed, remaining_requests)
        """
        # Use Redis if available, otherwise allow all requests for deployment
        if self.redis_client:
            return await self._check_redis_limit(telegram_id, limit_type)

        # Without Redis and database, allow all requests
        logger.info("Rate limiting disabled - no Redis available")
        return True, 999
    
    async def _check_redis_limit(
        self,
        telegram_id: int,
        limit_type: str
    ) -> Tuple[bool, int]:
        """
        Check rate limit using Redis.
        
        Args:
            telegram_id: Telegram user ID
            limit_type: Type of limit (hourly, daily)
            
        Returns:
            Tuple of (can_proceed, remaining_requests)
        """
        try:
            # Determine limit and window
            if limit_type == "hourly":
                limit = settings.rate_limit_per_user_hourly
                window_seconds = 3600
            else:  # daily
                limit = settings.free_analyses_daily
                window_seconds = 86400
            
            # Create key with expiration window
            now = datetime.utcnow()
            if limit_type == "hourly":
                window_key = now.strftime("%Y%m%d%H")
            else:
                window_key = now.strftime("%Y%m%d")
            
            key = f"rate_limit:{telegram_id}:{limit_type}:{window_key}"
            
            # Get current count
            current_count = await self.redis_client.get(key)
            current_count = int(current_count) if current_count else 0
            
            remaining = limit - current_count
            can_proceed = remaining > 0
            
            return can_proceed, max(0, remaining)
            
        except Exception as e:
            logger.error(
                "Redis rate limit check failed",
                telegram_id=telegram_id,
                error=str(e)
            )
            # Allow on error
            return True, 1
    
    
    async def record_usage(
        self,
        telegram_id: int,
        limit_type: str = "daily"
    ) -> bool:
        """
        Record a usage for rate limiting.

        Args:
            telegram_id: Telegram user ID
            limit_type: Type of limit (hourly, daily)

        Returns:
            Success status
        """
        # Use Redis if available, otherwise just log and return success
        if self.redis_client:
            return await self._record_redis_usage(telegram_id, limit_type)

        # Without Redis, just log and return success for deployment
        logger.info("Rate limiting disabled - no Redis available")
        return True
    
    async def _record_redis_usage(
        self,
        telegram_id: int,
        limit_type: str
    ) -> bool:
        """
        Record usage in Redis.
        
        Args:
            telegram_id: Telegram user ID
            limit_type: Type of limit
            
        Returns:
            Success status
        """
        try:
            # Determine window
            if limit_type == "hourly":
                window_seconds = 3600
                window_key = datetime.utcnow().strftime("%Y%m%d%H")
            else:  # daily
                window_seconds = 86400
                window_key = datetime.utcnow().strftime("%Y%m%d")
            
            key = f"rate_limit:{telegram_id}:{limit_type}:{window_key}"
            
            # Increment counter
            await self.redis_client.incr(key)
            
            # Set expiration if new key
            await self.redis_client.expire(key, window_seconds)
            
            # Also record hourly if recording daily
            if limit_type == "daily":
                await self._record_redis_usage(telegram_id, "hourly")
            
            return True
            
        except Exception as e:
            logger.error(
                "Failed to record Redis usage",
                telegram_id=telegram_id,
                error=str(e)
            )
            return False
    
    
    async def reset_user_limits(self, telegram_id: int):
        """
        Reset all limits for a user (e.g., after upgrade to premium).

        Args:
            telegram_id: Telegram user ID
        """
        # Clear Redis entries if available
        if self.redis_client:
            try:
                pattern = f"rate_limit:{telegram_id}:*"
                cursor = 0
                while True:
                    cursor, keys = await self.redis_client.scan(
                        cursor, match=pattern, count=100
                    )
                    if keys:
                        await self.redis_client.delete(*keys)
                    if cursor == 0:
                        break
            except Exception as e:
                logger.error("Failed to clear Redis limits", error=str(e))
        else:
            logger.info("Rate limiting disabled - no Redis available")