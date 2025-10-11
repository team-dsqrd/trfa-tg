"""
Command handlers for TheRedFlagApp bot.
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import structlog

from bot.config import Messages, settings
from bot.database.memory_client import memory_client as supabase_client
from bot.utils.rate_limiter import RateLimiter
from bot.utils.translator import translator
from bot.locales.messages import MESSAGES, LANGUAGE_FLAGS, LANGUAGE_NAMES
from bot.services.payment import payment_service


logger = structlog.get_logger()
rate_limiter = RateLimiter()


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    user = update.effective_user

    # Log command usage
    logger.info("Start command received", user_id=user.id, username=user.username)

    # Create or get user in database using Supabase
    user_data = {
        'telegram_id': user.id,
        'username': user.username,
        'first_name': user.first_name,
        'last_name': user.last_name
    }
    db_user = await supabase_client.upsert_user(user_data)

    # Get user's language preference
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'

    # Get localized messages
    messages = MESSAGES.get(user_lang, MESSAGES['en'])

    # Send welcome message with inline keyboard
    keyboard = [
        [InlineKeyboardButton(messages["btn_send_photo"], callback_data="prompt_photo")],
        [InlineKeyboardButton(messages["btn_how_it_works"], callback_data="show_help")],
        [InlineKeyboardButton(messages["btn_safety_tips"], callback_data="show_safety")],
        [InlineKeyboardButton(messages["btn_language"], callback_data="show_languages")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Use localized welcome message
    welcome_msg = messages.get("welcome", Messages.WELCOME)

    await update.message.reply_text(
        welcome_msg,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    user = update.effective_user
    logger.info("Help command received", user_id=user.id)

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    # Add inline keyboard for quick actions
    keyboard = [
        [InlineKeyboardButton(messages.get("btn_start_analysis", "📸 Start Analysis"), callback_data="prompt_photo")],
        [InlineKeyboardButton(messages.get("btn_go_premium", "💎 Go Premium"), callback_data="show_premium")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        messages.get("help_text", Messages.HELP),
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def scan_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /scan command."""
    user = update.effective_user
    logger.info("Scan command received", user_id=user.id)
    
    # Check rate limit
    can_analyze, remaining = await rate_limiter.check_limit(user.id)
    
    if not can_analyze:
        await update.message.reply_text(
            Messages.RATE_LIMIT.format(limit=settings.free_analyses_daily),
            parse_mode='Markdown'
        )
        return
    
    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    await update.message.reply_text(
        messages.get("scan_prompt", "📸 Please send me a clear photo of the person you'd like me to analyze."),
        parse_mode='Markdown'
    )


async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /history command."""
    user = update.effective_user
    logger.info("History command received", user_id=user.id)
    
    # Get user's analysis history using Supabase
    analyses = await supabase_client.get_user_analyses(user.id, limit=10)
    
    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    if not analyses:
        await update.message.reply_text(
            messages.get("history_empty", "📊 You haven't performed any analyses yet.\n\nSend me a photo to get started!"),
            parse_mode='Markdown'
        )
        return

    # Format history message
    history_text = messages.get("history_header", "📊 **Your Recent Analyses:**\n\n")
    
    for i, analysis in enumerate(analyses, 1):
        risk_level = analysis.get('risk_level', 'UNKNOWN')
        risk_emoji = {
            "HIGH": "🔴",
            "MEDIUM": "🟡",
            "LOW": "🟢"
        }.get(risk_level, "⚪")
        
        created_at = analysis.get('created_at', '')
        date_str = created_at.split('T')[0] if created_at else 'Unknown'
        
        history_text += (
            f"{i}. {risk_emoji} **{analysis.get('nickname', 'Unknown')}**\n"
            f"   Risk: {risk_level} | "
            f"   Date: {date_str}\n\n"
        )
    
    # Add inline keyboard for actions
    keyboard = [
        [InlineKeyboardButton(messages.get("btn_start_analysis", "📸 New Analysis"), callback_data="prompt_photo")],
        [InlineKeyboardButton("🗑️ Clear History", callback_data="clear_history")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        history_text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def safety_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /safety command."""
    user = update.effective_user
    logger.info("Safety command received", user_id=user.id)
    
    # Add inline keyboard for emergency resources
    keyboard = [
        [InlineKeyboardButton("📞 Emergency Hotlines", callback_data="show_hotlines")],
        [InlineKeyboardButton("📚 Learn More", url="https://www.rainn.org/safety-prevention")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        Messages.SAFETY_TIPS,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def premium_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /premium command with dynamic geo-based pricing."""
    user = update.effective_user
    logger.info("Premium command received", user_id=user.id)

    try:
        # Get user's database record for language preference
        db_user = await supabase_client.get_user(user.id)
        user_lang = db_user.get('language', 'ru') if db_user else 'ru'

        # Detect user's country and get pricing
        country_code = await payment_service.detect_user_country(user.id, user_lang)
        pricing = await payment_service.get_user_pricing(country_code)

        # Check current subscription status
        access_status = await payment_service.check_user_access(user.id, user.username)

        # Get messages for user's language
        messages = MESSAGES.get(user_lang, MESSAGES['ru'])

        if access_status.is_whitelisted:
            premium_text = "🎉 У вас есть пожизненный неограниченный доступ!"
            keyboard = []
        elif access_status.is_premium:
            premium_text = (
                "✅ **Активная Premium подписка**\n\n"
                "У вас есть неограниченный доступ ко всем функциям.\n"
                "Ваша подписка в настоящее время активна."
            )
            keyboard = []
        else:
            # Use the template from messages and populate with dynamic pricing
            premium_template = messages.get("premium_text_template", MESSAGES['ru']["premium_text_template"])
            premium_text = premium_template.format(
                region_name=pricing.region_name,
                monthly_price=pricing.monthly_price,
                pay_per_use_price=pricing.pay_per_use_price
            )

            # Create payment buttons with dynamic pricing
            keyboard = [
                [InlineKeyboardButton(
                    f"💎 Подписка ${pricing.monthly_price}/мес",
                    callback_data="payment:subscription"
                )],
                [InlineKeyboardButton(
                    f"💰 Разовый анализ ${pricing.pay_per_use_price}",
                    callback_data="payment:single"
                )]
            ]

        # Translate if needed (though we're using Russian template)
        if user_lang != 'ru':
            premium_text = await translator.translate(premium_text, user_lang)

        reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None

        await update.message.reply_text(
            premium_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

        logger.info(
            "Premium command completed",
            user_id=user.id,
            country_code=country_code,
            monthly_price=pricing.monthly_price,
            pay_per_use_price=pricing.pay_per_use_price
        )

    except Exception as e:
        logger.error(
            "Error in premium command",
            error=str(e),
            user_id=user.id,
            exc_info=e
        )

        # Fallback message
        await update.message.reply_text(
            "😔 Произошла ошибка при загрузке информации о Premium. "
            "Пожалуйста, попробуйте еще раз позже или свяжитесь с поддержкой.",
            parse_mode='Markdown'
        )


async def feedback_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /feedback command."""
    user = update.effective_user
    logger.info("Feedback command received", user_id=user.id)

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    # Set conversation state to expect feedback
    context.user_data['expecting_feedback'] = True

    await update.message.reply_text(
        messages.get("feedback_prompt", "💬 **Share Your Feedback**\n\nYour experience matters!"),
        parse_mode='Markdown'
    )


async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /delete command."""
    user = update.effective_user
    logger.info("Delete command received", user_id=user.id)

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    # Confirmation keyboard
    keyboard = [
        [
            InlineKeyboardButton(messages.get("btn_yes_delete", "✅ Yes, Delete All"), callback_data="confirm_delete"),
            InlineKeyboardButton(messages.get("btn_cancel", "❌ Cancel"), callback_data="cancel_delete")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        messages.get("data_deletion_warning", "⚠️ **Data Deletion Warning**\n\nThis will permanently delete all your data."),
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def language_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /language command."""
    user = update.effective_user
    logger.info("Language command received", user_id=user.id)

    # Get current language
    db_user = await supabase_client.get_user(user.id)
    current_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(current_lang, MESSAGES['en'])

    # Create language selection keyboard
    keyboard = []
    for lang_code, flag in LANGUAGE_FLAGS.items():
        name = LANGUAGE_NAMES[lang_code]
        # Add checkmark to current language
        check = "✅ " if lang_code == current_lang else ""
        keyboard.append([
            InlineKeyboardButton(
                f"{flag} {check}{name}",
                callback_data=f"set_lang:{lang_code}"
            )
        ])

    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        messages["language_selection"],
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )