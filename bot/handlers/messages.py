"""
Message handlers for processing photos and text messages.
"""

import io
import uuid
import time
from typing import Dict, Any
from telegram import Update
from telegram.ext import ContextTypes
import structlog

from bot.config import Messages, ERROR_MESSAGES, settings
from bot.analysis.image_validator import image_validator
from bot.analysis.gpt_analyzer import gpt_analyzer
from bot.reports.generator import ReportGenerator
from bot.database.supabase_client import supabase_client
from bot.utils.rate_limiter import RateLimiter


logger = structlog.get_logger()
rate_limiter = RateLimiter()
report_generator = ReportGenerator()


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle photo messages with enhanced logging and error tracking."""
    user = update.effective_user
    message = update.message

    # Generate correlation ID for tracking this request
    correlation_id = str(uuid.uuid4())[:8]
    start_time = time.time()

    # Create a logger with correlation ID
    request_logger = logger.bind(
        correlation_id=correlation_id,
        user_id=user.id,
        username=user.username,
        chat_id=message.chat_id
    )

    request_logger.info(
        "Photo processing started",
        photo_count=len(message.photo),
        largest_photo_size=message.photo[-1].file_size if message.photo else 0
    )

    # Check rate limit
    try:
        can_analyze, remaining = await rate_limiter.check_limit(user.id)
        request_logger.info(
            "Rate limit check",
            can_analyze=can_analyze,
            remaining_analyses=remaining
        )
    except Exception as e:
        request_logger.error(
            "Rate limiter error",
            error=str(e),
            exc_info=e
        )
        # Continue anyway if rate limiter fails
        can_analyze, remaining = True, -1

    if not can_analyze:
        await message.reply_text(
            Messages.RATE_LIMIT.format(limit=settings.free_analyses_daily),
            parse_mode='Markdown'
        )
        request_logger.warning("Rate limit exceeded", remaining=remaining)
        return

    # Send processing message
    processing_msg = await message.reply_text(Messages.PROCESSING)

    try:
        # Stage 1: Download photo
        stage_start = time.time()
        request_logger.info("Stage 1: Downloading photo")

        # Get the largest photo
        photo_file = await message.photo[-1].get_file()

        # Download photo to memory
        photo_bytes = io.BytesIO()
        await photo_file.download_to_memory(photo_bytes)
        photo_bytes.seek(0)
        image_data = photo_bytes.read()

        request_logger.info(
            "Photo downloaded",
            size_bytes=len(image_data),
            duration_ms=int((time.time() - stage_start) * 1000)
        )

        # Stage 2: Validate image
        stage_start = time.time()
        request_logger.info("Stage 2: Validating image")

        validation_result = await image_validator.validate_image(
            image_data,
            user.id
        )

        request_logger.info(
            "Image validation complete",
            valid=validation_result["valid"],
            error=validation_result.get("error"),
            face_count=validation_result.get("face_count", 0),
            quality_score=validation_result.get("quality_score"),
            duration_ms=int((time.time() - stage_start) * 1000)
        )

        if not validation_result["valid"]:
            error_code = validation_result.get("error", "unknown")
            error_message = ERROR_MESSAGES.get(error_code, Messages.ERROR)

            request_logger.warning(
                "Image validation failed",
                error_code=error_code,
                error_message=validation_result.get("message")
            )

            # Add troubleshooting hint based on error
            if error_code == "no_face":
                error_message += "\n\n💡 *Tip:* Make sure the face is clearly visible and well-lit."
            elif error_code == "multiple_faces":
                error_message += "\n\n💡 *Tip:* Please crop the photo to show only one person."
            elif error_code == "low_quality":
                error_message += "\n\n💡 *Tip:* Try taking the photo in better lighting or at a higher resolution."

            await processing_msg.edit_text(error_message, parse_mode='Markdown')
            return
        
        # Stage 3: GPT-4V Analysis
        stage_start = time.time()
        request_logger.info("Stage 3: Starting GPT-4V analysis")

        analysis_result = await gpt_analyzer.analyze_image(
            image_data,
            user.id
        )

        request_logger.info(
            "GPT-4V analysis complete",
            success=analysis_result["success"],
            model_used=analysis_result.get("model_used"),
            confidence_score=analysis_result.get("confidence_score"),
            duration_ms=int((time.time() - stage_start) * 1000),
            error=analysis_result.get("error") if not analysis_result["success"] else None
        )

        if not analysis_result["success"]:
            error_detail = analysis_result.get("error", "Unknown error")
            request_logger.error(
                "GPT analysis failed",
                error=error_detail,
                raw_error=str(error_detail)
            )

            # Provide specific error message based on the type of failure
            if "rate" in str(error_detail).lower():
                error_msg = (
                    "⚠️ The AI service is currently busy. Please try again in a few moments.\n\n"
                    "💡 *Tip:* Peak usage times are 9am-5pm EST. Try during off-peak hours for faster processing."
                )
            elif "api" in str(error_detail).lower() or "key" in str(error_detail).lower():
                error_msg = (
                    "🔧 There's a configuration issue with the AI service.\n\n"
                    "Please contact support using /feedback to report this issue."
                )
            elif "timeout" in str(error_detail).lower():
                error_msg = (
                    "⏱️ The analysis is taking longer than expected.\n\n"
                    "Please try again with a smaller or clearer image."
                )
            else:
                error_msg = (
                    f"😔 Analysis failed: {error_detail[:100]}\n\n"
                    "Please try again or use /feedback to contact support."
                )

            await processing_msg.edit_text(error_msg, parse_mode='Markdown')
            return

        # Stage 4: Generate Report
        stage_start = time.time()
        request_logger.info("Stage 4: Generating report")

        report = await report_generator.format_telegram_message(
            analysis_result["raw_analysis"],
            analysis_result["structured_data"]
        )

        request_logger.info(
            "Report generated",
            report_length=len(report["text"]),
            has_keyboard=report.get("keyboard") is not None,
            duration_ms=int((time.time() - stage_start) * 1000)
        )

        # Stage 5: Save to Database
        stage_start = time.time()
        request_logger.info("Stage 5: Saving to database")

        try:
            # First get or create the user to get their Supabase ID
            user_data = await supabase_client.get_user(user.id)
            if user_data:
                analysis_data = {
                    'user_id': user_data['id'],  # Use Supabase user ID
                    'nickname': analysis_result["structured_data"].get("nickname", "Unknown"),
                    'risk_level': analysis_result["structured_data"].get("risk_level", "MEDIUM"),
                    'analysis_json': analysis_result["structured_data"],
                    'confidence_score': analysis_result["structured_data"].get("confidence_score", 75)
                }
                await supabase_client.save_analysis(analysis_data)
            else:
                request_logger.warning("User not found in database, skipping analysis save")

            request_logger.info(
                "Analysis saved to database",
                duration_ms=int((time.time() - stage_start) * 1000)
            )
        except Exception as db_error:
            request_logger.error(
                "Database save failed",
                error=str(db_error),
                exc_info=db_error
            )
            # Continue anyway - don't fail the entire request

        # Update rate limiter
        try:
            await rate_limiter.record_usage(user.id)
        except Exception as rl_error:
            request_logger.error("Rate limiter update failed", error=str(rl_error))

        # Delete processing message
        await processing_msg.delete()

        # Send the analysis report
        await message.reply_text(
            report["text"],
            parse_mode='Markdown',
            reply_markup=report.get("keyboard")
        )

        # If high risk, send safety reminder
        if analysis_result["structured_data"].get("risk_level") == "HIGH":
            await message.reply_text(
                "⚠️ **Safety Reminder:**\n\n"
                "• Trust your instincts\n"
                "• Meet in public places\n"
                "• Tell a friend your plans\n"
                "• Video chat first\n\n"
                "Your safety is the priority. Use /safety for more tips.",
                parse_mode='Markdown'
            )

        # Log successful completion
        total_duration = time.time() - start_time
        request_logger.info(
            "Photo processing completed successfully",
            risk_level=analysis_result["structured_data"].get("risk_level"),
            confidence=analysis_result["structured_data"].get("confidence_score"),
            total_duration_seconds=round(total_duration, 2),
            correlation_id=correlation_id
        )

    except Exception as e:
        # Calculate how far we got in the pipeline
        elapsed = time.time() - start_time

        request_logger.exception(
            "Photo processing failed with unexpected error",
            error=str(e),
            error_type=type(e).__name__,
            elapsed_seconds=round(elapsed, 2),
            correlation_id=correlation_id,
            exc_info=e
        )

        # Provide helpful error message to user
        error_msg = (
            "😔 Sorry, something unexpected happened while processing your photo.\n\n"
            f"🔍 *Error ID:* `{correlation_id}`\n\n"
            "Please try again or contact support with /feedback and include the Error ID above."
        )
        await processing_msg.edit_text(error_msg, parse_mode='Markdown')


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle text messages."""
    user = update.effective_user
    message = update.message
    text = message.text
    
    # Check if we're expecting feedback
    if context.user_data.get('expecting_feedback'):
        await handle_feedback_text(update, context, text)
        return
    
    # Default response for non-command text
    await message.reply_text(
        "📸 Please send me a photo to analyze, or use /help to see available commands.",
        parse_mode='Markdown'
    )


async def handle_feedback_text(update: Update, context: ContextTypes.DEFAULT_TYPE, feedback: str):
    """Handle feedback text from users."""
    user = update.effective_user
    
    # Log feedback
    logger.info(
        "User feedback received",
        user_id=user.id,
        username=user.username,
        feedback=feedback[:200]  # Log first 200 chars
    )
    
    # Save feedback to database (implement if needed)
    # await save_feedback(user.id, feedback)
    
    # Clear feedback state
    context.user_data['expecting_feedback'] = False
    
    # Thank the user
    await update.message.reply_text(
        "✅ Thank you for your feedback! We appreciate you taking the time to help us improve.\n\n"
        "Our team will review your message and take it into consideration.",
        parse_mode='Markdown'
    )