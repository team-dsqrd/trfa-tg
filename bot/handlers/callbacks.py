"""
Callback query handlers for inline keyboard interactions.
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import structlog

from bot.config import Messages
from bot.database.memory_client import memory_client as supabase_client
from bot.utils.translator import translator
from bot.locales.messages import MESSAGES, LANGUAGE_FLAGS, LANGUAGE_NAMES
from bot.services.sharing import sharing_service
from bot.services.payment import payment_service
from bot.handlers.payments import handle_payment_callback


logger = structlog.get_logger()


async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle callback queries from inline keyboards."""
    query = update.callback_query
    user = query.from_user
    data = query.data
    
    logger.info("Callback query received", user_id=user.id, callback_data=data)
    
    # Answer callback query to remove loading state
    await query.answer()
    
    # Route to appropriate handler
    if data == "prompt_photo":
        await handle_prompt_photo(query, context)
    elif data == "show_help":
        await handle_show_help(query, context)
    elif data == "show_safety":
        await handle_show_safety(query, context)
    elif data == "show_premium":
        await handle_show_premium(query, context)
    elif data == "show_hotlines":
        await handle_show_hotlines(query, context)
    elif data == "confirm_delete":
        await handle_confirm_delete(query, context)
    elif data == "cancel_delete":
        await handle_cancel_delete(query, context)
    elif data == "clear_history":
        await handle_clear_history(query, context)
    elif data == "show_languages":
        await handle_show_languages(query, context)
    elif data.startswith("set_lang:"):
        await handle_set_language(query, context, data)
    elif data.startswith("share:"):
        await handle_share_analysis(query, context, data)
    elif data.startswith("payment:"):
        payment_type = data.replace("payment:", "")
        await handle_payment_callback(update, context, payment_type)
    elif data.startswith("subscribe_"):
        await handle_subscription(query, context, data)
    elif data == "premium_soon":
        await query.answer("Premium features coming soon! 🚀", show_alert=True)
    else:
        await query.answer("Unknown action", show_alert=False)


async def handle_prompt_photo(query, context: ContextTypes.DEFAULT_TYPE):
    """Handle prompt for photo upload."""
    user = query.from_user

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'

    # Get localized message
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    await query.message.reply_text(
        messages["photo_prompt"],
        parse_mode='Markdown'
    )


async def handle_show_help(query, context: ContextTypes.DEFAULT_TYPE):
    """Show help information."""
    user = query.from_user

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    keyboard = [
        [InlineKeyboardButton(messages.get("btn_start_analysis", "📸 Start Analysis"), callback_data="prompt_photo")],
        [InlineKeyboardButton(messages.get("btn_go_premium", "💎 Go Premium"), callback_data="show_premium")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.edit_text(
        messages.get("help_text", Messages.HELP),
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def handle_show_safety(query, context: ContextTypes.DEFAULT_TYPE):
    """Show safety tips."""
    user = query.from_user

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    keyboard = [
        [InlineKeyboardButton(messages.get("btn_emergency_hotlines", "📞 Emergency Hotlines"), callback_data="show_hotlines")],
        [InlineKeyboardButton(messages.get("btn_learn_more", "📚 Learn More"), url="https://www.rainn.org/safety-prevention")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.edit_text(
        messages.get("safety_tips", Messages.SAFETY_TIPS),
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def handle_show_premium(query, context: ContextTypes.DEFAULT_TYPE):
    """Show premium features with dynamic geo-based pricing."""
    user = query.from_user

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

        # Add back button
        if keyboard:
            keyboard.append([InlineKeyboardButton(messages.get("btn_back", "⬅️ Back"), callback_data="show_help")])
        else:
            keyboard = [[InlineKeyboardButton(messages.get("btn_back", "⬅️ Back"), callback_data="show_help")]]

        # Translate if needed (though we're using Russian template)
        if user_lang != 'ru':
            premium_text = await translator.translate(premium_text, user_lang)

        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.edit_text(
            premium_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

        logger.info(
            "Premium callback completed",
            user_id=user.id,
            country_code=country_code,
            monthly_price=pricing.monthly_price,
            pay_per_use_price=pricing.pay_per_use_price
        )

    except Exception as e:
        logger.error(
            "Error in premium callback",
            error=str(e),
            user_id=user.id,
            exc_info=e
        )

        # Fallback message
        await query.message.edit_text(
            "😔 Произошла ошибка при загрузке информации о Premium. "
            "Пожалуйста, попробуйте еще раз позже или свяжитесь с поддержкой.",
            parse_mode='Markdown'
        )


async def handle_show_hotlines(query, context: ContextTypes.DEFAULT_TYPE):
    """Show emergency hotlines."""
    user = query.from_user

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    keyboard = [
        [InlineKeyboardButton(messages.get("btn_back_to_safety", "⬅️ Back to Safety"), callback_data="show_safety")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.edit_text(
        messages.get("hotlines_text", "📞 **Emergency Resources**\n\nHelp is available 24/7."),
        reply_markup=reply_markup,
        parse_mode='Markdown',
        disable_web_page_preview=True
    )


async def handle_confirm_delete(query, context: ContextTypes.DEFAULT_TYPE):
    """Handle data deletion confirmation."""
    user = query.from_user

    # Get user's language preference first
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    # Delete all user data
    success = await supabase_client.delete_user_data(user.id)

    if success:
        await query.message.edit_text(
            messages.get("data_deleted", "✅ All your data has been permanently deleted.\n\nThank you for using TheRedFlagApp. Stay safe! 💪"),
            parse_mode='Markdown'
        )
        logger.info("User data deleted", user_id=user.id)
    else:
        await query.message.edit_text(
            "❌ Failed to delete data. Please try again or contact support.",
            parse_mode='Markdown'
        )


async def handle_cancel_delete(query, context: ContextTypes.DEFAULT_TYPE):
    """Handle deletion cancellation."""
    user = query.from_user

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    messages = MESSAGES.get(user_lang, MESSAGES['ru'])

    await query.message.edit_text(
        messages.get("deletion_cancelled", "❌ Deletion cancelled. Your data is safe.\n\nUse /help to see available commands."),
        parse_mode='Markdown'
    )


async def handle_clear_history(query, context: ContextTypes.DEFAULT_TYPE):
    """Handle history clearing."""
    user_id = query.from_user.id
    
    # TODO: Implement clear history via Supabase
    # For now, we'll just inform the user
    await query.answer("⚠️ This feature is being updated", show_alert=True)
    await query.message.edit_text(
        "⚠️ History clearing is temporarily unavailable.\n\n"
        "This feature will be back soon!",
        parse_mode='Markdown'
    )


async def handle_show_languages(query, context: ContextTypes.DEFAULT_TYPE):
    """Show language selection menu."""
    user = query.from_user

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

    # Add back button
    keyboard.append([
        InlineKeyboardButton("⬅️ Back", callback_data="prompt_photo")
    ])

    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.edit_text(
        messages["language_selection"],
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def handle_set_language(query, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle language change."""
    user = query.from_user
    new_lang = data.replace("set_lang:", "")

    logger.info(
        "Language change requested",
        user_id=user.id,
        username=user.username,
        new_language=new_lang,
        prompt_file=f"bot{'_' + new_lang.upper() if new_lang != 'en' else ''}.md"
    )

    # Validate language code
    if new_lang not in LANGUAGE_FLAGS:
        logger.warning(
            "Invalid language code",
            user_id=user.id,
            invalid_code=new_lang
        )
        await query.answer("Invalid language", show_alert=True)
        return

    # Update language preference in database
    success = await supabase_client.update_user_language(user.id, new_lang)

    if success:
        # Get localized confirmation message
        messages = MESSAGES.get(new_lang, MESSAGES['en'])
        await query.answer(messages["language_changed"], show_alert=True)

        # Update the message with new language
        await handle_show_languages(query, context)

        logger.info(
            "User language updated successfully",
            user_id=user.id,
            username=user.username,
            language=new_lang,
            will_use_prompt=f"bot{'_' + new_lang.upper() if new_lang != 'en' else ''}.md"
        )
    else:
        logger.error(
            "Failed to update language preference",
            user_id=user.id,
            attempted_language=new_lang
        )
        await query.answer("Failed to update language", show_alert=True)


async def handle_share_analysis(query, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle share analysis button."""
    user = query.from_user
    analysis_id = data.replace("share:", "")

    logger.info("Share analysis requested", user_id=user.id, analysis_id=analysis_id)

    # Create share link
    share_code = await sharing_service.create_share_link(
        analysis_id=analysis_id,
        user_id=user.id
    )

    if share_code:
        share_link = sharing_service.format_share_link(share_code)

        # Get user language
        db_user = await supabase_client.get_user(user.id)
        user_lang = db_user.get('language', 'ru') if db_user else 'ru'

        share_msg = (
            "👤 **Share Your Analysis**\n\n"
            "Share this analysis with friends to help them stay safe too!\n\n"
            f"🔗 **Share Link:**\n`{share_link}`\n\n"
            "This link will expire in 7 days.\n\n"
            "💡 **Tip:** They'll get their first analysis FREE!"
        )

        # Translate if needed
        if user_lang != 'en':
            share_msg = await translator.translate(share_msg, user_lang)

        # Create buttons for sharing
        keyboard = [
            [InlineKeyboardButton(
                "📤 Copy Link",
                callback_data="copy_share_link"
            )],
            [InlineKeyboardButton(
                "⬅️ Back",
                callback_data="close_share"
            )]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.edit_text(
            share_msg,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

        await query.answer("✅ Share link created!", show_alert=False)
    else:
        await query.answer("❌ Failed to create share link", show_alert=True)


async def handle_subscription(query, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle subscription callbacks."""
    subscription_type = data.replace("subscribe_", "")

    # This would integrate with Telegram Payments API
    await query.answer(
        "Payment processing coming soon! Check back later.",
        show_alert=True
    )