"""
SQLAlchemy database models for TheRedFlagApp.
"""

from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy import (
    Column, String, Integer, BigInteger, DateTime, 
    Boolean, Text, Float, JSON, ForeignKey, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship


Base = declarative_base()


class User(Base):
    """User model for storing Telegram user information."""
    
    __tablename__ = "users"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    subscription_tier = Column(String(50), default="free", nullable=False)
    subscription_expires = Column(DateTime, nullable=True)
    analyses_count = Column(Integer, default=0, nullable=False)
    daily_analyses_count = Column(Integer, default=0, nullable=False)
    last_analysis_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True, nullable=False)
    is_banned = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    analyses = relationship("Analysis", back_populates="user", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(telegram_id={self.telegram_id}, username={self.username})>"
    
    @property
    def is_premium(self) -> bool:
        """Check if user has active premium subscription."""
        if self.subscription_tier != "free":
            if self.subscription_expires:
                return self.subscription_expires > datetime.utcnow()
            return True
        return False


class Analysis(Base):
    """Analysis model for storing facial analysis results."""
    
    __tablename__ = "analyses"
    __table_args__ = (
        Index('idx_user_created', 'user_id', 'created_at'),
    )
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    nickname = Column(String(100), nullable=False)
    risk_level = Column(String(20), nullable=False)  # HIGH, MEDIUM, LOW
    confidence_score = Column(Float, nullable=True)
    analysis_json = Column(JSON, nullable=False)  # Full analysis data
    
    # Analysis sections (for quick access/filtering)
    facial_structure = Column(Text, nullable=True)
    eyes_expression = Column(Text, nullable=True)
    behavioral_indicators = Column(Text, nullable=True)
    cautionary_advice = Column(Text, nullable=True)
    keywords = Column(JSON, nullable=True)  # All keywords from analysis
    
    # Metadata
    image_hash = Column(String(64), nullable=True)  # For duplicate detection
    processing_time_ms = Column(Integer, nullable=True)
    model_version = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="analyses")
    
    def __repr__(self):
        return f"<Analysis(id={self.id}, nickname={self.nickname}, risk={self.risk_level})>"


class Feedback(Base):
    """Feedback model for storing user feedback."""
    
    __tablename__ = "feedback"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(50), nullable=True)  # bug, feature, general, etc.
    status = Column(String(50), default="pending")  # pending, reviewed, resolved
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="feedback")
    
    def __repr__(self):
        return f"<Feedback(id={self.id}, user_id={self.user_id}, status={self.status})>"


class FeatureFlag(Base):
    """Feature flags for controlling bot features."""
    
    __tablename__ = "feature_flags"
    
    feature_name = Column(String(100), primary_key=True)
    enabled = Column(Boolean, default=False, nullable=False)
    rollout_percentage = Column(Integer, default=0, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<FeatureFlag(name={self.feature_name}, enabled={self.enabled})>"


class RateLimit(Base):
    """Rate limiting tracking for users."""
    
    __tablename__ = "rate_limits"
    __table_args__ = (
        Index('idx_telegram_window', 'telegram_id', 'window_start'),
    )
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, nullable=False)
    window_start = Column(DateTime, nullable=False)
    window_type = Column(String(20), nullable=False)  # hourly, daily
    request_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<RateLimit(telegram_id={self.telegram_id}, type={self.window_type}, count={self.request_count})>"


class Subscription(Base):
    """Subscription transactions and history."""
    
    __tablename__ = "subscriptions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    plan_type = Column(String(50), nullable=False)  # monthly, yearly
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="USD", nullable=False)
    payment_provider = Column(String(50), nullable=True)  # telegram, stripe, etc.
    payment_id = Column(String(255), nullable=True)  # External payment ID
    status = Column(String(50), nullable=False)  # pending, active, cancelled, expired
    started_at = Column(DateTime, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    cancelled_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<Subscription(id={self.id}, user_id={self.user_id}, status={self.status})>"