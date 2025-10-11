"""
Heroku-specific configuration handler.
Handles PORT binding and DATABASE_URL parsing for Heroku deployment.
"""

import os
import dj_database_url
from urllib.parse import urlparse
import structlog

logger = structlog.get_logger()


def configure_for_heroku():
    """Configure environment variables for Heroku deployment."""

    # Handle PORT - Heroku provides this dynamically
    port = os.environ.get('PORT', '8000')

    # Set internal port for webhook listener
    os.environ['WEBHOOK_PORT'] = port

    # Handle DATABASE_URL - Heroku provides this for Postgres addon
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        # Heroku uses 'postgres://' but SQLAlchemy needs 'postgresql://'
        if database_url.startswith('postgres://'):
            database_url = database_url.replace('postgres://', 'postgresql://', 1)
            os.environ['DATABASE_URL'] = database_url

        # Parse database URL to extract components if needed
        try:
            db_config = dj_database_url.parse(database_url)
            logger.info(
                "Database configuration parsed",
                host=db_config.get('HOST'),
                port=db_config.get('PORT'),
                database=db_config.get('NAME')
            )
        except Exception as e:
            logger.warning(f"Could not parse DATABASE_URL: {e}")

    # Handle REDIS_URL - Heroku Redis addon provides this
    redis_url = os.environ.get('REDIS_URL')
    if redis_url:
        # Heroku Redis uses 'redis://' which is correct
        logger.info("Redis URL configured from Heroku")
    else:
        # Redis is optional - will fall back to database
        logger.info("Redis not configured, will use database for caching")

    # Set webhook URL from Heroku app name
    app_name = os.environ.get('HEROKU_APP_NAME')
    if app_name and not os.environ.get('WEBHOOK_URL'):
        webhook_url = f"https://{app_name}.herokuapp.com"
        os.environ['WEBHOOK_URL'] = webhook_url
        logger.info(f"Webhook URL set to: {webhook_url}")

    # Ensure production settings
    os.environ['ENVIRONMENT'] = os.environ.get('ENVIRONMENT', 'production')
    os.environ['DEBUG'] = os.environ.get('DEBUG', 'False')

    # Heroku-specific optimizations
    os.environ['PYTHONUNBUFFERED'] = '1'  # Ensure logs are flushed immediately
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'  # Don't write .pyc files

    logger.info(
        "Heroku configuration applied",
        port=port,
        environment=os.environ.get('ENVIRONMENT'),
        has_database=bool(database_url),
        has_redis=bool(redis_url),
        has_webhook_url=bool(os.environ.get('WEBHOOK_URL'))
    )


def get_heroku_port():
    """Get the PORT assigned by Heroku."""
    return int(os.environ.get('PORT', 8000))


def is_heroku():
    """Check if running on Heroku."""
    return 'DYNO' in os.environ


def get_database_config():
    """Get database configuration from DATABASE_URL."""
    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        return None

    # Fix postgres:// to postgresql:// for SQLAlchemy
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)

    try:
        parsed = urlparse(database_url)
        return {
            'host': parsed.hostname,
            'port': parsed.port,
            'database': parsed.path[1:],  # Remove leading slash
            'username': parsed.username,
            'password': parsed.password,
        }
    except Exception as e:
        logger.error(f"Failed to parse DATABASE_URL: {e}")
        return None


# Auto-configure if running on Heroku
if is_heroku():
    configure_for_heroku()