"""
Main application entry point for TheRedFlagApp Telegram bot.
"""

import asyncio
import logging
import structlog
from pathlib import Path
from typing import Optional
import os
import sys
import fcntl
import time

import sentry_sdk
from sentry_sdk.integrations.asyncio import AsyncioIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from telegram import Update, Bot
from telegram.error import Conflict, TelegramError
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    PreCheckoutQueryHandler,
    filters,
)

from bot.config import settings, Messages
from bot.handlers.commands import (
    start_command,
    help_command,
    scan_command,
    history_command,
    safety_command,
    premium_command,
    feedback_command,
    delete_command,
    language_command,
)
from bot.handlers.payments import (
    subscribe_command,
    handle_pre_checkout_query,
    handle_successful_payment,
)
from bot.handlers.messages import handle_photo, handle_text
from bot.handlers.callbacks import handle_callback_query
from bot.handlers.debug import debug_command, test_component_command
# from bot.database.operations import init_database  # Disabled for deployment
from bot.utils.logging_config import configure_logging
from bot.monitoring.health_check import health_checker
from bot.services.sharing import sharing_service

# Import Heroku config if available
try:
    from bot.heroku_config import configure_for_heroku, is_heroku, get_heroku_port
    if is_heroku():
        configure_for_heroku()
except ImportError:
    is_heroku = lambda: False
    get_heroku_port = lambda: 8000

# Configure structured logging
logger = structlog.get_logger()

# Lock file for singleton pattern
LOCK_FILE = "/tmp/theredflagapp_bot.lock"


def configure_sentry():
    """Initialize Sentry error tracking if configured."""
    if settings.sentry_dsn:
        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            environment=settings.sentry_environment,
            integrations=[
                AsyncioIntegration(),
                SqlalchemyIntegration(),
            ],
            traces_sample_rate=0.1 if settings.is_production else 1.0,
            profiles_sample_rate=0.1 if settings.is_production else 1.0,
        )
        logger.info("Sentry initialized", environment=settings.sentry_environment)


async def error_handler(update: Update, context):
    """Handle errors in the bot."""
    error = context.error
    
    # Handle Conflict errors (multiple instances)
    if isinstance(error, Conflict):
        logger.warning(
            "Conflict error - another instance may be running",
            error=str(error),
        )
        # Don't spam user with these errors
        return
    
    logger.error(
        "Bot error occurred",
        error=str(error),
        update=update.to_dict() if update else None,
        exc_info=error,
    )
    
    # Send user-friendly error message
    if update and update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=Messages.ERROR,
        )


async def post_init(application: Application) -> None:
    """Initialize resources after bot starts with validation."""
    logger.info("Initializing bot resources...")

    # Set bot username for sharing service
    bot_info = await application.bot.get_me()
    sharing_service.set_bot_username(bot_info.username)
    logger.info(f"Bot username set: @{bot_info.username}")

    # Run startup health checks
    logger.info("Running startup health checks...")
    health_status = await health_checker.get_health_status(force_refresh=True)

    # Log health status
    logger.info(
        "Startup health check complete",
        status=health_status['status'],
        health_score=health_status.get('health_score', 0),
        components={
            name: comp['status']
            for name, comp in health_status.get('components', {}).items()
        }
    )

    # Check critical components
    critical_components = ['openai', 'database', 'face_detection', 'telegram']
    failed_critical = []

    for component in critical_components:
        if component in health_status.get('components', {}):
            if health_status['components'][component]['status'] != 'healthy':
                failed_critical.append(component)
                logger.error(
                    f"Critical component {component} is not healthy",
                    component=component,
                    details=health_status['components'][component]
                )

    # Warn about non-critical components
    if 'redis' in health_status.get('components', {}):
        if health_status['components']['redis']['status'] != 'healthy':
            logger.warning(
                "Redis is not available - rate limiting will be disabled",
                details=health_status['components']['redis']
            )

    # Decide whether to continue
    if failed_critical:
        logger.critical(
            f"Critical components failed: {', '.join(failed_critical)}",
            failed_components=failed_critical
        )
        if settings.is_production:
            logger.error("Bot startup aborted due to critical component failures")
            raise RuntimeError(f"Critical components not healthy: {', '.join(failed_critical)}")
        else:
            logger.warning("Continuing in development mode despite failures")

    # Database initialization disabled for deployment without Supabase
    # try:
    #     await init_database()
    #     logger.info("Database initialized successfully")
    # except Exception as e:
    #     logger.error("Database initialization failed", error=str(e))
    #     if settings.is_production:
    #         raise
    logger.info("Using in-memory database for deployment")

    # Set bot commands menu
    try:
        await application.bot.set_my_commands([
            ("start", "Welcome message"),
            ("scan", "Analyze a photo"),
            ("history", "View past analyses"),
            ("help", "How to use the bot"),
            ("safety", "Dating safety tips"),
            ("language", "Change language"),
            ("subscribe", "Subscription options"),
            ("premium", "Upgrade to premium"),
            ("feedback", "Send feedback"),
            ("delete", "Delete your data"),
            ("debug", "Run diagnostics (admin only)"),
        ])
        logger.info("Bot commands registered successfully")
    except Exception as e:
        logger.error("Failed to register bot commands", error=str(e))

    # Start background health monitoring
    if settings.is_production:
        asyncio.create_task(health_checker.start_background_monitoring())
        logger.info("Background health monitoring started")

    logger.info(
        "Bot initialization complete",
        environment=settings.environment,
        health_status=health_status['status']
    )


async def post_shutdown(application: Application) -> None:
    """Clean up resources on shutdown."""
    logger.info("Shutting down bot...")
    # Add any cleanup code here (close DB connections, etc.)
    logger.info("Bot shutdown complete")


def create_application() -> Application:
    """Create and configure the bot application."""
    
    # Create application with bot token
    application = (
        Application.builder()
        .token(settings.telegram_bot_token)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    
    # Command handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("scan", scan_command))
    application.add_handler(CommandHandler("history", history_command))
    application.add_handler(CommandHandler("safety", safety_command))
    application.add_handler(CommandHandler("language", language_command))
    application.add_handler(CommandHandler("subscribe", subscribe_command))
    application.add_handler(CommandHandler("premium", premium_command))
    application.add_handler(CommandHandler("feedback", feedback_command))
    application.add_handler(CommandHandler("delete", delete_command))

    # Debug commands (admin only)
    application.add_handler(CommandHandler("debug", debug_command))
    application.add_handler(CommandHandler("test_component", test_component_command))
    
    # Message handlers
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    
    # Callback query handler for inline keyboards
    application.add_handler(CallbackQueryHandler(handle_callback_query))

    # Payment handlers
    application.add_handler(PreCheckoutQueryHandler(handle_pre_checkout_query))
    application.add_handler(MessageHandler(
        filters.SUCCESSFUL_PAYMENT,
        handle_successful_payment
    ))
    
    # Error handler
    application.add_error_handler(error_handler)
    
    return application


def acquire_lock():
    """Acquire a file lock to ensure only one instance runs."""
    try:
        # Create or open the lock file
        lock_fd = os.open(LOCK_FILE, os.O_CREAT | os.O_RDWR)
        
        # Try to acquire an exclusive lock (non-blocking)
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        
        # Write PID to lock file
        os.write(lock_fd, str(os.getpid()).encode())
        
        return lock_fd
    except BlockingIOError:
        # Lock is held by another process
        try:
            with open(LOCK_FILE, 'r') as f:
                pid = f.read().strip()
            logger.error(f"Another instance is already running (PID: {pid})")
        except:
            logger.error("Another instance is already running")
        return None
    except Exception as e:
        logger.error(f"Failed to acquire lock: {e}")
        return None


async def clear_telegram_state():
    """Clear any existing webhooks and pending updates."""
    try:
        bot = Bot(token=settings.telegram_bot_token)
        
        # Delete webhook with retries
        max_retries = 3
        for attempt in range(max_retries):
            try:
                await bot.delete_webhook(drop_pending_updates=True)
                logger.info("Webhook cleared successfully")
                break
            except Conflict as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Conflict clearing webhook, retrying in {2 ** attempt} seconds...")
                    await asyncio.sleep(2 ** attempt)
                else:
                    logger.error("Failed to clear webhook after retries")
                    raise
            except Exception as e:
                logger.error(f"Error clearing webhook: {e}")
                raise
        
        await bot.shutdown()
        
        # Wait a moment for Telegram to process
        await asyncio.sleep(2)
        
    except Exception as e:
        logger.error(f"Failed to clear Telegram state: {e}")
        # Continue anyway - the bot might still work


async def main():
    """Main entry point for the bot."""
    
    # Configure logging
    configure_logging(settings.log_level)
    
    # Check for singleton instance
    lock_fd = acquire_lock()
    if lock_fd is None:
        logger.error("Cannot start: Another bot instance is already running")
        logger.info("To force restart, delete /tmp/theredflagapp_bot.lock and try again")
        sys.exit(1)
    
    try:
        # Clear any existing Telegram state
        logger.info("Clearing Telegram state...")
        await clear_telegram_state()
        
        # Initialize Sentry
        configure_sentry()
        
        # Create application
        application = create_application()
        
        logger.info(
            "Starting TheRedFlagApp bot",
            environment=settings.environment,
            webhook_url=settings.webhook_url,
        )
        
        if settings.webhook_url:
            # Production mode with webhook
            logger.info("Starting bot in webhook mode", url=settings.webhook_url)
            
            # Start webhook
            port = get_heroku_port() if is_heroku() else 8000
            await application.run_webhook(
                listen="0.0.0.0",
                port=port,
                url_path=f"webhook/{settings.webhook_secret}",
                webhook_url=f"{settings.webhook_url}/webhook/{settings.webhook_secret}",
                secret_token=settings.webhook_secret,
                drop_pending_updates=True,
            )
        else:
            # Development mode with polling
            logger.info("Starting bot in polling mode")
            
            # Start polling with conflict handling
            max_retries = 5
            retry_delay = 5
            
            for attempt in range(max_retries):
                try:
                    await application.run_polling(
                        drop_pending_updates=True,
                        allowed_updates=Update.ALL_TYPES,
                    )
                    break  # If we get here, polling worked
                except Conflict as e:
                    if attempt < max_retries - 1:
                        logger.warning(
                            f"Conflict error on attempt {attempt + 1}, "
                            f"retrying in {retry_delay} seconds..."
                        )
                        await asyncio.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                    else:
                        logger.error("Failed to start polling after maximum retries")
                        raise
                except Exception as e:
                    logger.exception("Unexpected error during polling", exc_info=e)
                    raise
    finally:
        # Release the lock if we have it
        if lock_fd:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
                os.close(lock_fd)
            except:
                pass


if __name__ == "__main__":
    lock_fd = None
    try:
        # For compatibility with python-telegram-bot 20+
        import nest_asyncio
        nest_asyncio.apply()
    except ImportError:
        pass
    
    try:
        # Use asyncio's event loop directly with nest_asyncio
        loop = asyncio.get_event_loop()
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.exception("Fatal error in main", exc_info=e)
        raise
    finally:
        # Clean up lock file
        try:
            if os.path.exists(LOCK_FILE):
                os.remove(LOCK_FILE)
                logger.info("Lock file removed")
        except Exception as e:
            logger.error(f"Failed to remove lock file: {e}")