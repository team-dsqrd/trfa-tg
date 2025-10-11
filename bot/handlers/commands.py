"""
Command handlers for TheRedFlagApp bot.
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import structlog

from bot.config import Messages, settings
from bot.database.supabase_client import supabase_client
from bot.utils.rate_limiter import RateLimiter
from bot.utils.translator import translator
from bot.locales.messages import MESSAGES, LANGUAGE_FLAGS, LANGUAGE_NAMES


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
    """Handle /premium command."""
    user = update.effective_user
    logger.info("Premium command received", user_id=user.id)
    
    premium_text = """
💎 **TheRedFlagApp Premium**

Unlock unlimited power to protect yourself:

**Free Plan:**
• 3 analyses per day
• Basic risk assessment
• Standard processing

**Premium Plan - $9.99/month:**
• ✅ Unlimited analyses
• ✅ Priority processing
• ✅ Detailed psychological insights
• ✅ Pattern comparison across photos
• ✅ Export reports as PDF
• ✅ Voice note analysis (coming soon)
• ✅ Priority support

**Special Offer:** Get 2 months free with yearly plan!

Empower yourself with knowledge. Stay safe, stay informed.
"""
    
    # Add payment button (if payment token configured)
    if settings.payment_provider_token:
        keyboard = [
            [InlineKeyboardButton("💳 Subscribe Monthly", callback_data="subscribe_monthly")],
            [InlineKeyboardButton("💰 Subscribe Yearly (Save 17%)", callback_data="subscribe_yearly")],
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("🔜 Coming Soon", callback_data="premium_soon")],
        ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        premium_text,
        reply_markup=reply_markup,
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