"""
Configuration management for TheRedFlagApp bot.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Telegram Bot Configuration
    telegram_bot_token: str = Field(..., env="TELEGRAM_BOT_TOKEN")
    webhook_url: Optional[str] = Field(None, env="WEBHOOK_URL")
    webhook_secret: Optional[str] = Field(None, env="WEBHOOK_SECRET")
    
    # OpenAI Configuration
    openai_api_key: str = Field(..., env="OPENAI_API_KEY")
    openai_model: str = Field("gpt-4o", env="OPENAI_MODEL")
    openai_max_tokens: int = Field(4000, env="OPENAI_MAX_TOKENS")
    
    # Supabase Configuration (optional for in-memory deployment)
    supabase_url: Optional[str] = Field(None, env="SUPABASE_URL")
    supabase_key: Optional[str] = Field(None, env="SUPABASE_KEY")
    supabase_service_key: Optional[str] = Field(None, env="SUPABASE_SERVICE_KEY")

    # Database Configuration (optional for in-memory deployment)
    database_url: Optional[str] = Field(None, env="DATABASE_URL")
    database_pool_size: int = Field(20, env="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(40, env="DATABASE_MAX_OVERFLOW")
    
    # Redis Configuration
    redis_url: str = Field("redis://localhost:6379/0", env="REDIS_URL")
    redis_max_connections: int = Field(50, env="REDIS_MAX_CONNECTIONS")
    
    # Application Settings
    environment: str = Field("development", env="ENVIRONMENT")
    debug: bool = Field(True, env="DEBUG")
    log_level: str = Field("INFO", env="LOG_LEVEL")
    
    # Security Settings (optional for in-memory deployment)
    secret_key: Optional[str] = Field(None, env="SECRET_KEY")
    allowed_hosts: list[str] = Field(["localhost"], env="ALLOWED_HOSTS")
    
    # Rate Limiting
    rate_limit_per_user_hourly: int = Field(10, env="RATE_LIMIT_PER_USER_HOURLY")
    rate_limit_per_user_daily: int = Field(30, env="RATE_LIMIT_PER_USER_DAILY")
    
    # Premium Features
    premium_analyses_daily: str = Field("unlimited", env="PREMIUM_ANALYSES_DAILY")
    free_analyses_daily: int = Field(3, env="FREE_ANALYSES_DAILY")
    
    # Monitoring
    sentry_dsn: Optional[str] = Field(None, env="SENTRY_DSN")
    sentry_environment: str = Field("development", env="SENTRY_ENVIRONMENT")
    
    # Storage Settings
    image_auto_delete_hours: int = Field(24, env="IMAGE_AUTO_DELETE_HOURS")
    max_image_size_mb: int = Field(10, env="MAX_IMAGE_SIZE_MB")
    allowed_image_formats: list[str] = Field(
        ["jpeg", "jpg", "png"], 
        env="ALLOWED_IMAGE_FORMATS"
    )
    
    # Feature Flags
    enable_voice_analysis: bool = Field(False, env="ENABLE_VOICE_ANALYSIS")
    enable_community_features: bool = Field(False, env="ENABLE_COMMUNITY_FEATURES")
    enable_pdf_export: bool = Field(False, env="ENABLE_PDF_EXPORT")
    
    # Payment Settings (these are fallback defaults - actual pricing is geo-based)
    payment_provider_token: Optional[str] = Field(None, env="PAYMENT_PROVIDER_TOKEN")
    premium_monthly_price_usd: float = Field(10.00, env="PREMIUM_MONTHLY_PRICE_USD")  # Default US pricing
    premium_yearly_price_usd: float = Field(120.00, env="PREMIUM_YEARLY_PRICE_USD")  # 12 months at US rate
    
    @validator("allowed_hosts", pre=True)
    def parse_allowed_hosts(cls, v):
        if isinstance(v, str):
            return [host.strip() for host in v.split(",")]
        return v
    
    @validator("allowed_image_formats", pre=True)
    def parse_image_formats(cls, v):
        if isinstance(v, str):
            return [fmt.strip() for fmt in v.split(",")]
        return v
    
    @property
    def max_image_size_bytes(self) -> int:
        """Convert MB to bytes for image size limit."""
        return self.max_image_size_mb * 1024 * 1024
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment.lower() == "development"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Create global settings instance
settings = Settings()


# Bot messages and templates
class Messages:
    """Bot message templates."""
    
    WELCOME = """
🔍 Welcome to TheRedFlagApp - Your Dating Safety Companion

Exhausted by fake profiles and hidden red flags? I analyze facial features to identify potential behavioral risks in your matches.

⚠️ Remember: This is ONE tool in your safety toolkit. Always trust your instincts and meet in public places.

Send me a photo to start your analysis or use /help for more information.
"""
    
    HELP = """
📚 How to use TheRedFlagApp:

📸 **Send a Photo**: Upload a clear photo of your potential match
🔍 **Get Analysis**: Receive detailed behavioral risk assessment
💡 **Safety Tips**: Get personalized dating safety recommendations

**Commands:**
/start - Welcome message
/scan - Start new analysis
/history - View your past analyses
/safety - Dating safety tips
/premium - Unlock unlimited analyses
/feedback - Share your experience
/delete - Delete all your data

**Privacy:**
• Photos are auto-deleted after 24 hours
• Only analysis results are stored
• GDPR compliant - delete anytime

Stay safe! 💪
"""
    
    SAFETY_TIPS = """
🛡️ **Dating Safety Tips:**

1. **Trust Your Instincts** 🎯
   If something feels off, it probably is.

2. **Video Chat First** 📹
   See if they match their photos and vibe.

3. **Meet in Public** ☕
   Choose busy, familiar places for first dates.

4. **Tell a Friend** 👭
   Share your location and check in regularly.

5. **Watch for Red Flags** 🚩
   • Love-bombing (too much too soon)
   • Boundary pushing
   • Inconsistent stories
   • Isolation attempts
   • Anger issues

6. **Take Your Time** ⏰
   Don't rush into anything you're not ready for.

**Emergency Resources:**
• National DV Hotline: 1-800-799-7233
• Crisis Text: Text HOME to 741741

Stay empowered! 💪
"""
    
    RATE_LIMIT = """
⏰ You've reached your daily limit of {limit} analyses.

Upgrade to Premium for unlimited analyses and advanced features!
Use /premium to learn more.
"""
    
    PROCESSING = "🔍 Analyzing facial features... This may take a few seconds."
    
    NO_FACE_DETECTED = "🤔 I couldn't detect a face in this image. Please upload a clear photo with a visible face."
    
    MULTIPLE_FACES = "👥 Multiple faces detected. Please upload a photo with only one person."
    
    LOW_QUALITY = "📸 The image quality is too low for accurate analysis. Please upload a clearer photo."
    
    ERROR = "😔 Something went wrong with the analysis. Please try again or contact support with /feedback."
    
    SUBSCRIPTION_SUCCESS = "✅ Welcome to Premium! You now have unlimited analyses."
    
    DATA_DELETED = "🗑️ All your data has been permanently deleted."


# Error messages
ERROR_MESSAGES = {
    "no_face": Messages.NO_FACE_DETECTED,
    "multiple_faces": Messages.MULTIPLE_FACES,
    "low_quality": Messages.LOW_QUALITY,
    "rate_limit": Messages.RATE_LIMIT,
    "server_error": Messages.ERROR,
    "invalid_image": "⚠️ Please upload a valid image file (JPEG or PNG).",
    "image_too_large": f"📏 Image too large. Maximum size is {settings.max_image_size_mb}MB.",
}