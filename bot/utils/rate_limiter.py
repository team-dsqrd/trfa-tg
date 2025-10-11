"""
Rate limiting utilities for TheRedFlagApp bot.
"""

from datetime import datetime, timedelta
from typing import Tuple, Optional
import redis.asyncio as redis
import structlog

from bot.config import settings
from bot.database.operations import AsyncSessionLocal, RateLimit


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
        # Try Redis first if available
        if self.redis_client:
            return await self._check_redis_limit(telegram_id, limit_type)
        
        # Fall back to database
        return await self._check_db_limit(telegram_id, limit_type)
    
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
    
    async def _check_db_limit(
        self,
        telegram_id: int,
        limit_type: str
    ) -> Tuple[bool, int]:
        """
        Check rate limit using database.
        
        Args:
            telegram_id: Telegram user ID
            limit_type: Type of limit (hourly, daily)
            
        Returns:
            Tuple of (can_proceed, remaining_requests)
        """
        from sqlalchemy import select, and_
        
        async with AsyncSessionLocal() as session:
            try:
                # Determine limit and window
                if limit_type == "hourly":
                    limit = settings.rate_limit_per_user_hourly
                    window_start = datetime.utcnow() - timedelta(hours=1)
                else:  # daily
                    limit = settings.free_analyses_daily
                    today = datetime.utcnow().date()
                    window_start = datetime.combine(today, datetime.min.time())
                
                # Query rate limit record
                result = await session.execute(
                    select(RateLimit)
                    .where(
                        and_(
                            RateLimit.telegram_id == telegram_id,
                            RateLimit.window_type == limit_type,
                            RateLimit.window_start >= window_start
                        )
                    )
                )
                rate_limit = result.scalar_one_or_none()
                
                if rate_limit:
                    remaining = limit - rate_limit.request_count
                    can_proceed = remaining > 0
                else:
                    remaining = limit
                    can_proceed = True
                
                return can_proceed, max(0, remaining)
                
            except Exception as e:
                logger.error(
                    "Database rate limit check failed",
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
        # Try Redis first if available
        if self.redis_client:
            return await self._record_redis_usage(telegram_id, limit_type)
        
        # Fall back to database
        return await self._record_db_usage(telegram_id, limit_type)
    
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
    
    async def _record_db_usage(
        self,
        telegram_id: int,
        limit_type: str
    ) -> bool:
        """
        Record usage in database.
        
        Args:
            telegram_id: Telegram user ID
            limit_type: Type of limit
            
        Returns:
            Success status
        """
        from sqlalchemy import select, and_, update
        
        async with AsyncSessionLocal() as session:
            try:
                # Determine window
                if limit_type == "hourly":
                    window_start = datetime.utcnow().replace(
                        minute=0, second=0, microsecond=0
                    )
                else:  # daily
                    today = datetime.utcnow().date()
                    window_start = datetime.combine(today, datetime.min.time())
                
                # Get or create rate limit record
                result = await session.execute(
                    select(RateLimit)
                    .where(
                        and_(
                            RateLimit.telegram_id == telegram_id,
                            RateLimit.window_type == limit_type,
                            RateLimit.window_start == window_start
                        )
                    )
                )
                rate_limit = result.scalar_one_or_none()
                
                if rate_limit:
                    # Update existing record
                    rate_limit.request_count += 1
                else:
                    # Create new record
                    rate_limit = RateLimit(
                        telegram_id=telegram_id,
                        window_start=window_start,
                        window_type=limit_type,
                        request_count=1,
                        created_at=datetime.utcnow()
                    )
                    session.add(rate_limit)
                
                await session.commit()
                
                # Also record hourly if recording daily
                if limit_type == "daily":
                    await self._record_db_usage(telegram_id, "hourly")
                
                return True
                
            except Exception as e:
                logger.error(
                    "Failed to record database usage",
                    telegram_id=telegram_id,
                    error=str(e)
                )
                await session.rollback()
                return False
    
    async def reset_user_limits(self, telegram_id: int):
        """
        Reset all limits for a user (e.g., after upgrade to premium).
        
        Args:
            telegram_id: Telegram user ID
        """
        # Clear Redis entries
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
        
        # Clear database entries
        from sqlalchemy import delete
        
        async with AsyncSessionLocal() as session:
            try:
                await session.execute(
                    delete(RateLimit).where(RateLimit.telegram_id == telegram_id)
                )
                await session.commit()
            except Exception as e:
                logger.error("Failed to clear database limits", error=str(e))
                await session.rollback()