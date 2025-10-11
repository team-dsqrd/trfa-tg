"""
Message handlers for processing photos and text messages.
"""

import io
import uuid
import time
import asyncio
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
from bot.utils.translator import translator
from bot.locales.messages import MESSAGES
from bot.services.payment import payment_service
from telegram import InlineKeyboardButton, InlineKeyboardMarkup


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

    # Check user access with payment service
    access_status = await payment_service.check_user_access(
        telegram_id=user.id,
        username=user.username
    )

    request_logger.info(
        "Access check",
        allowed=access_status.allowed,
        reason=access_status.reason,
        is_whitelisted=access_status.is_whitelisted,
        remaining_credits=access_status.remaining_free_credits
    )

    # If no access, show payment options
    if not access_status.allowed:
        # Get user's country for pricing
        db_user = await supabase_client.get_user(user.id)
        user_lang = db_user.get('language', 'ru') if db_user else 'ru'
        country_code = await payment_service.detect_user_country(user.id, user_lang)
        pricing = await payment_service.get_user_pricing(country_code)

        # Create payment message with native formatting
        payment_msg = (
            "🔒 ⚡ ДОСТУП ТРЕБУЕТСЯ ⚡\n\n"
            "Вы использовали бесплатный анализ. Выберите опцию для продолжения:\n\n"
            f"💎 ✨ Месячная подписка ✨: ${pricing.monthly_price}/месяц\n"
            f"💰 ✨ Разовый анализ ✨: ${pricing.pay_per_use_price}\n\n"
            "Нажмите ниже для оплаты:"
        )

        # Translate if needed
        if user_lang != 'en':
            payment_msg = await translator.translate(payment_msg, user_lang)

        # Create payment keyboard
        keyboard = [
            [
                InlineKeyboardButton(
                    f"💎 Subscribe ${pricing.monthly_price}/mo",
                    callback_data="payment:subscription"
                )
            ],
            [
                InlineKeyboardButton(
                    f"💰 Pay ${pricing.pay_per_use_price} Once",
                    callback_data="payment:single"
                )
            ],
            [
                InlineKeyboardButton(
                    "❓ Learn More",
                    callback_data="show_premium"
                )
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await message.reply_text(
            payment_msg,
            reply_markup=reply_markup
        )

        request_logger.info("Payment required, options shown", country_code=country_code)
        return

    # If using free credit, deduct it
    if access_status.reason == "free_credit":
        credit_used = await payment_service.use_free_credit(user.id)
        if credit_used:
            request_logger.info("Free credit used", telegram_id=user.id)
        else:
            request_logger.error("Failed to use free credit", telegram_id=user.id)

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'

    request_logger.info(
        "User language preference",
        language=user_lang,
        has_db_user=db_user is not None,
        will_use_prompt=f"bot{'_' + user_lang.upper() if user_lang != 'en' else ''}.md"
    )

    # Get localized processing message
    processing_text = await translator.translate_system_message(
        "processing",
        user_lang
    )

    # Send processing message
    processing_msg = await message.reply_text(processing_text)

    try:
        # Stage 1: Download photo with retry logic
        stage_start = time.time()
        request_logger.info("Stage 1: Downloading photo")

        # Get the largest photo
        photo_file = await message.photo[-1].get_file()

        # Download photo to memory with retry logic
        photo_bytes = io.BytesIO()
        download_attempts = 3
        for attempt in range(download_attempts):
            try:
                await photo_file.download_to_memory(photo_bytes)
                break
            except Exception as download_error:
                request_logger.warning(
                    f"Photo download attempt {attempt + 1} failed",
                    error=str(download_error),
                    attempt=attempt + 1,
                    max_attempts=download_attempts
                )
                if attempt == download_attempts - 1:
                    # Last attempt failed
                    error_msg = (
                        "😔 Не удалось загрузить фото. Возникла проблема с сетью.\n\n"
                        "Пожалуйста, попробуйте еще раз через несколько секунд."
                    )
                    await processing_msg.edit_text(error_msg, parse_mode='Markdown')
                    return
                # Wait before retry
                await asyncio.sleep(2 ** attempt)
                photo_bytes = io.BytesIO()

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

            # Add troubleshooting hint based on error with native formatting
            if error_code == "no_face":
                error_message += "\n\n💡 ✨ Совет ✨: Убедитесь, что лицо четко видно и хорошо освещено."
            elif error_code == "multiple_faces":
                error_message += "\n\n💡 ✨ Совет ✨: Обрежьте фото, чтобы показать только одного человека."
            elif error_code == "low_quality":
                error_message += "\n\n💡 ✨ Совет ✨: Попробуйте сделать фото при лучшем освещении или с более высоким разрешением."

            # Translate error message if needed
            if user_lang != 'en':
                error_message = await translator.translate(error_message, user_lang)

            await processing_msg.edit_text(error_message)
            return
        
        # Stage 3: GPT-4o Analysis - FORCE RUSSIAN
        stage_start = time.time()
        request_logger.info(
            "Stage 3: Starting GPT-4o analysis (Russian forced)",
            user_language=user_lang,
            analysis_language='ru',
            prompt_file='bot_RU.md'
        )

        # ALWAYS use Russian for analysis regardless of user language preference
        analysis_result = await gpt_analyzer.analyze_image(
            image_data,
            user.id,
            language='ru'  # Force Russian prompt
        )

        request_logger.info(
            "GPT-4o analysis complete",
            success=analysis_result["success"],
            model_used=analysis_result.get("model_used"),
            language_used=user_lang,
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
                    "⚠️ ▌Сервис ИИ в данный момент занят. Попробуйте еще раз через несколько минут.\n\n"
                    "💡 ✨ Совет ✨: Пиковые часы 9:00-17:00 по МСК. Попробуйте в нерабочее время для более быстрой обработки."
                )
            elif "api" in str(error_detail).lower() or "key" in str(error_detail).lower():
                error_msg = (
                    "🔧 ▌Проблема конфигурации сервиса ИИ.\n\n"
                    "Пожалуйста, свяжитесь с поддержкой через /feedback для сообщения об этой проблеме."
                )
            elif "timeout" in str(error_detail).lower():
                error_msg = (
                    "⏱️ ▌Анализ занимает больше времени, чем ожидалось.\n\n"
                    "Попробуйте еще раз с изображением меньшего размера или лучшего качества."
                )
            else:
                error_msg = (
                    f"😔 ▌Анализ не удался: {error_detail[:100]}\n\n"
                    "Попробуйте еще раз или используйте /feedback для связи с поддержкой."
                )

            await processing_msg.edit_text(error_msg)
            return

        # Stage 4: Generate Report (Russian analysis forced)
        stage_start = time.time()
        request_logger.info(
            "Stage 4: Generating report",
            analysis_language='ru',  # Always Russian
            user_ui_language=user_lang,
            native_prompt_used=True
        )

        # Analysis is always in Russian since we force bot_RU.md
        # No translation needed - output is already in Russian
        translated_analysis = analysis_result["raw_analysis"]

        # Log that we're using Russian analysis
        request_logger.info(
            "Using Russian analysis output",
            forced_language='ru'
        )

        # Stage 5: Save to Database FIRST (before generating report)
        stage_start = time.time()
        request_logger.info("Stage 5: Saving to database")

        saved_analysis = None
        try:
            # First get or create the user to get their database ID
            user_data = await supabase_client.get_user(user.id)
            if user_data:
                # Handle both Supabase (has 'id') and memory client (has 'telegram_id') structures
                user_db_id = user_data.get('id', user_data.get('telegram_id', user.id))

                analysis_data = {
                    'user_id': user_db_id,
                    'nickname': analysis_result["structured_data"].get("nickname", "Unknown"),
                    'risk_level': analysis_result["structured_data"].get("risk_level", "MEDIUM"),
                    'analysis_json': analysis_result["structured_data"],
                    'confidence_score': analysis_result["structured_data"].get("confidence_score", 75)
                }

                request_logger.info(
                    "Preparing to save analysis",
                    user_db_id=user_db_id,
                    has_supabase_id='id' in user_data,
                    client_type='Supabase' if 'id' in user_data else 'Memory'
                )

                saved_analysis = await supabase_client.save_analysis(analysis_data)
            else:
                request_logger.warning("User not found in database, skipping analysis save")

            request_logger.info(
                "Analysis saved to database",
                analysis_id=saved_analysis.get("id") if saved_analysis else None,
                duration_ms=int((time.time() - stage_start) * 1000)
            )
        except Exception as db_error:
            request_logger.error(
                "Database save failed",
                error=str(db_error),
                exc_info=db_error
            )
            # Continue anyway - don't fail the entire request

        # Generate report with analysis ID for sharing
        stage_start = time.time()
        request_logger.info("Stage 6: Generating report (multi-message format)")

        analysis_id = saved_analysis.get("id") if saved_analysis else None

        # Use the new multi-message format
        messages = await report_generator.format_telegram_messages(
            translated_analysis,
            analysis_result["structured_data"],
            analysis_id=analysis_id
        )

        request_logger.info(
            "Reports generated",
            message_count=len(messages),
            has_share_button=analysis_id is not None,
            duration_ms=int((time.time() - stage_start) * 1000)
        )

        # Update rate limiter
        try:
            await rate_limiter.record_usage(user.id)
        except Exception as rl_error:
            request_logger.error("Rate limiter update failed", error=str(rl_error))

        # Delete processing message
        await processing_msg.delete()

        # Send analysis as multiple messages with small delay
        request_logger.info(f"Sending {len(messages)} messages")

        for i, msg in enumerate(messages):
            try:
                # Check if this is the last message (which should have the keyboard)
                if i == len(messages) - 1 and msg.get("keyboard"):
                    await message.reply_text(
                        msg["text"],
                        reply_markup=msg.get("keyboard")
                    )
                else:
                    await message.reply_text(
                        msg["text"]
                    )

                request_logger.info(
                    f"Sent message {i+1}/{len(messages)}",
                    message_type=msg.get("type", "unknown"),
                    message_length=len(msg["text"])
                )

                # Add small delay between messages (except for the last one)
                if i < len(messages) - 1:
                    await asyncio.sleep(0.5)

            except Exception as send_error:
                request_logger.error(
                    f"Failed to send message {i+1}/{len(messages)}",
                    error=str(send_error),
                    message_type=msg.get("type", "unknown")
                )
                # Continue sending other messages even if one fails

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

        # Provide helpful error message to user with native formatting
        error_msg = (
            "😔 ▌Извините, произошла неожиданная ошибка при обработке вашего фото.\n\n"
            f"🔍 ✨ ID ошибки ✨: ｢{correlation_id}｣\n\n"
            "Попробуйте еще раз или свяжитесь с поддержкой через /feedback, указав ID ошибки выше."
        )
        await processing_msg.edit_text(error_msg)


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle text messages."""
    user = update.effective_user
    message = update.message
    text = message.text

    # Check if we're expecting feedback
    if context.user_data.get('expecting_feedback'):
        await handle_feedback_text(update, context, text)
        return

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    # Default response for non-command text with native formatting
    default_response = messages.get("default_text_response",
        "📸 ✨ Пожалуйста, отправьте мне фото для анализа ✨\n\n"
        "🔍 ▌Или используйте /help для просмотра доступных команд"
    )
    await message.reply_text(default_response)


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
    
    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    # Thank the user with native formatting
    feedback_response = messages.get("feedback_received",
        "✅ ▌Спасибо за ваш отзыв!\n\n"
        "🙏 ✨ Мы ценим, что вы нашли время помочь нам стать лучше ✨"
    )
    await update.message.reply_text(feedback_response)