"""
Database operations for TheRedFlagApp bot.
Hybrid approach: SQLAlchemy for ORM + Supabase client for special features.
"""

from datetime import datetime, timedelta
from typing import Optional, List, Dict
import uuid

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, update, delete, and_, or_
import structlog

from bot.config import settings
from bot.database.models import Base, User, Analysis, Feedback, FeatureFlag, RateLimit
from bot.database.supabase_client import supabase_client


logger = structlog.get_logger()

# Determine if using Supabase or local PostgreSQL
USE_SUPABASE = settings.supabase_url and settings.database_url and "supabase" in settings.database_url

# Create async engine (works with both Supabase and local PostgreSQL)
if settings.database_url:
    engine = create_async_engine(
        settings.database_url.replace("postgresql://", "postgresql+asyncpg://"),
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_pre_ping=True,
        echo=settings.debug,
    )
else:
    engine = None

# Create async session factory
if engine:
    AsyncSessionLocal = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
else:
    AsyncSessionLocal = None


async def init_database():
    """Initialize database tables."""
    try:
        # Since we're using Supabase, tables should be created via Supabase dashboard
        # Test Supabase connection instead
        from bot.database.supabase_client import supabase_client
        result = supabase_client.client.table('users').select("*").limit(1).execute()
        logger.info("Database connection verified - using Supabase")
    except Exception as e:
        logger.warning(f"Database check: {str(e)[:100]}")
        logger.info("Bot will continue - ensure tables are created in Supabase dashboard")


async def get_or_create_user(
    telegram_id: int,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None
) -> User:
    """
    Get existing user or create new one.
    
    Args:
        telegram_id: Telegram user ID
        username: Telegram username
        first_name: User's first name
        last_name: User's last name
        
    Returns:
        User object
    """
    async with AsyncSessionLocal() as session:
        try:
            # Try to get existing user
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()
            
            if user:
                # Update user info if changed
                updated = False
                if username and user.username != username:
                    user.username = username
                    updated = True
                if first_name and user.first_name != first_name:
                    user.first_name = first_name
                    updated = True
                if last_name and user.last_name != last_name:
                    user.last_name = last_name
                    updated = True
                
                if updated:
                    user.updated_at = datetime.utcnow()
                    await session.commit()
            else:
                # Create new user
                user = User(
                    telegram_id=telegram_id,
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    created_at=datetime.utcnow()
                )
                session.add(user)
                await session.commit()
                logger.info("New user created", telegram_id=telegram_id, username=username)
            
            return user
            
        except Exception as e:
            logger.error("Failed to get/create user", telegram_id=telegram_id, error=str(e))
            await session.rollback()
            raise


async def save_analysis(
    user_id: int,
    nickname: str,
    risk_level: str,
    analysis_data: Dict,
    confidence_score: Optional[float] = None,
    processing_time_ms: Optional[int] = None
) -> Analysis:
    """
    Save analysis results to database.
    
    Args:
        user_id: User's Telegram ID
        nickname: Generated nickname for subject
        risk_level: Risk assessment level
        analysis_data: Full analysis data
        confidence_score: Confidence percentage
        processing_time_ms: Processing time in milliseconds
        
    Returns:
        Analysis object
    """
    async with AsyncSessionLocal() as session:
        try:
            # Get user
            result = await session.execute(
                select(User).where(User.telegram_id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                user = await get_or_create_user(user_id)
                result = await session.execute(
                    select(User).where(User.telegram_id == user_id)
                )
                user = result.scalar_one()
            
            # Create analysis record
            analysis = Analysis(
                user_id=user.id,
                nickname=nickname,
                risk_level=risk_level,
                confidence_score=confidence_score,
                analysis_json=analysis_data,
                processing_time_ms=processing_time_ms,
                model_version=settings.openai_model,
                created_at=datetime.utcnow()
            )
            
            # Extract and save specific sections if available
            if "sections" in analysis_data:
                sections = analysis_data["sections"]
                analysis.facial_structure = sections.get("facial_structure", "")
                analysis.eyes_expression = sections.get("eyes_brows", "")
                analysis.behavioral_indicators = sections.get("behavioral_indicators", "")
                analysis.cautionary_advice = sections.get("cautionary_advice", "")
            
            if "keywords" in analysis_data:
                analysis.keywords = analysis_data["keywords"]
            
            session.add(analysis)
            await session.commit()
            
            logger.info(
                "Analysis saved",
                user_id=user_id,
                analysis_id=str(analysis.id),
                risk_level=risk_level
            )
            
            return analysis
            
        except Exception as e:
            logger.error("Failed to save analysis", user_id=user_id, error=str(e))
            await session.rollback()
            raise


async def get_user_analyses(
    telegram_id: int,
    limit: int = 10,
    offset: int = 0
) -> List[Analysis]:
    """
    Get user's analysis history.
    
    Args:
        telegram_id: User's Telegram ID
        limit: Maximum number of results
        offset: Results offset
        
    Returns:
        List of Analysis objects
    """
    async with AsyncSessionLocal() as session:
        try:
            # Get user
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                return []
            
            # Get analyses
            result = await session.execute(
                select(Analysis)
                .where(Analysis.user_id == user.id)
                .order_by(Analysis.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
            
            return result.scalars().all()
            
        except Exception as e:
            logger.error("Failed to get user analyses", telegram_id=telegram_id, error=str(e))
            return []


async def increment_user_count(telegram_id: int):
    """
    Increment user's analysis count.
    
    Args:
        telegram_id: User's Telegram ID
    """
    async with AsyncSessionLocal() as session:
        try:
            await session.execute(
                update(User)
                .where(User.telegram_id == telegram_id)
                .values(
                    analyses_count=User.analyses_count + 1,
                    last_analysis_date=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
            )
            await session.commit()
            
        except Exception as e:
            logger.error("Failed to increment user count", telegram_id=telegram_id, error=str(e))
            await session.rollback()


async def check_rate_limit(telegram_id: int) -> tuple[bool, int]:
    """
    Check if user has exceeded rate limit.
    
    Args:
        telegram_id: User's Telegram ID
        
    Returns:
        Tuple of (can_proceed, remaining_limit)
    """
    async with AsyncSessionLocal() as session:
        try:
            # Get user
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()
            
            # Check if premium user
            if user and user.is_premium:
                return True, 999  # Unlimited for premium
            
            # Check daily limit
            today = datetime.utcnow().date()
            window_start = datetime.combine(today, datetime.min.time())
            
            result = await session.execute(
                select(RateLimit)
                .where(
                    and_(
                        RateLimit.telegram_id == telegram_id,
                        RateLimit.window_type == "daily",
                        RateLimit.window_start >= window_start
                    )
                )
            )
            rate_limit = result.scalar_one_or_none()
            
            if rate_limit:
                remaining = settings.free_analyses_daily - rate_limit.request_count
                can_proceed = remaining > 0
                return can_proceed, max(0, remaining)
            else:
                return True, settings.free_analyses_daily
                
        except Exception as e:
            logger.error("Failed to check rate limit", telegram_id=telegram_id, error=str(e))
            return True, 1  # Allow on error


async def delete_user_data(telegram_id: int) -> bool:
    """
    Delete all user data (GDPR compliance).
    
    Args:
        telegram_id: User's Telegram ID
        
    Returns:
        Success status
    """
    async with AsyncSessionLocal() as session:
        try:
            # Get user
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()
            
            if user:
                # Delete user (cascades to analyses and feedback)
                await session.delete(user)
                
                # Delete rate limits
                await session.execute(
                    delete(RateLimit).where(RateLimit.telegram_id == telegram_id)
                )
                
                await session.commit()
                logger.info("User data deleted", telegram_id=telegram_id)
                return True
            
            return False
            
        except Exception as e:
            logger.error("Failed to delete user data", telegram_id=telegram_id, error=str(e))
            await session.rollback()
            return False


async def clear_user_history(telegram_id: int) -> bool:
    """
    Clear user's analysis history.
    
    Args:
        telegram_id: User's Telegram ID
        
    Returns:
        Success status
    """
    async with AsyncSessionLocal() as session:
        try:
            # Get user
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()
            
            if user:
                # Delete all analyses
                await session.execute(
                    delete(Analysis).where(Analysis.user_id == user.id)
                )
                
                # Reset user counts
                user.analyses_count = 0
                user.daily_analyses_count = 0
                
                await session.commit()
                logger.info("User history cleared", telegram_id=telegram_id)
                return True
            
            return False
            
        except Exception as e:
            logger.error("Failed to clear user history", telegram_id=telegram_id, error=str(e))
            await session.rollback()
            return False


async def get_feature_flag(feature_name: str) -> bool:
    """
    Check if a feature flag is enabled.
    
    Args:
        feature_name: Name of the feature
        
    Returns:
        Whether feature is enabled
    """
    async with AsyncSessionLocal() as session:
        try:
            result = await session.execute(
                select(FeatureFlag).where(FeatureFlag.feature_name == feature_name)
            )
            flag = result.scalar_one_or_none()
            
            return flag.enabled if flag else False
            
        except Exception as e:
            logger.error("Failed to get feature flag", feature=feature_name, error=str(e))
            return False