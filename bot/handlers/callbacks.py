"""
Callback query handlers for inline keyboard interactions.
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import structlog

from bot.config import Messages
from bot.database.supabase_client import supabase_client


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
    elif data.startswith("subscribe_"):
        await handle_subscription(query, context, data)
    elif data == "premium_soon":
        await query.answer("Premium features coming soon! 🚀", show_alert=True)
    else:
        await query.answer("Unknown action", show_alert=False)


async def handle_prompt_photo(query, context: ContextTypes.DEFAULT_TYPE):
    """Handle prompt for photo upload."""
    await query.message.reply_text(
        "📸 Please send me a clear photo of the person you'd like me to analyze.\n\n"
        "**Tips for best results:**\n"
        "• Front-facing photo\n"
        "• Good lighting\n"
        "• One person only\n"
        "• Clear facial features visible",
        parse_mode='Markdown'
    )


async def handle_show_help(query, context: ContextTypes.DEFAULT_TYPE):
    """Show help information."""
    keyboard = [
        [InlineKeyboardButton("📸 Start Analysis", callback_data="prompt_photo")],
        [InlineKeyboardButton("💎 Go Premium", callback_data="show_premium")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(
        Messages.HELP,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def handle_show_safety(query, context: ContextTypes.DEFAULT_TYPE):
    """Show safety tips."""
    keyboard = [
        [InlineKeyboardButton("📞 Emergency Hotlines", callback_data="show_hotlines")],
        [InlineKeyboardButton("📚 Learn More", url="https://www.rainn.org/safety-prevention")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(
        Messages.SAFETY_TIPS,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def handle_show_premium(query, context: ContextTypes.DEFAULT_TYPE):
    """Show premium features."""
    premium_text = """
💎 **TheRedFlagApp Premium**

**Premium Benefits:**
• ✅ Unlimited analyses (vs 3/day)
• ✅ Priority processing
• ✅ Detailed insights
• ✅ Pattern comparison
• ✅ PDF exports
• ✅ Priority support

**Pricing:**
• Monthly: $9.99
• Yearly: $99.99 (save 17%)

Invest in your safety today!
"""
    
    keyboard = [
        [InlineKeyboardButton("💳 Subscribe", callback_data="subscribe_monthly")],
        [InlineKeyboardButton("⬅️ Back", callback_data="show_help")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(
        premium_text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def handle_show_hotlines(query, context: ContextTypes.DEFAULT_TYPE):
    """Show emergency hotlines."""
    hotlines_text = """
📞 **Emergency Resources**

**United States:**
• National DV Hotline: 1-800-799-7233
• RAINN: 1-800-656-4673
• Crisis Text: Text HOME to 741741
• Love Is Respect: 1-866-331-9474

**International:**
• UK: 0808 2000 247
• Australia: 1800 737 732
• Canada: 1-866-863-0511
• EU: 116 006

**Online Resources:**
• [RAINN.org](https://www.rainn.org)
• [TheHotline.org](https://www.thehotline.org)
• [LoveIsRespect.org](https://www.loveisrespect.org)

You're not alone. Help is available 24/7.
"""
    
    keyboard = [
        [InlineKeyboardButton("⬅️ Back to Safety", callback_data="show_safety")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(
        hotlines_text,
        reply_markup=reply_markup,
        parse_mode='Markdown',
        disable_web_page_preview=True
    )


async def handle_confirm_delete(query, context: ContextTypes.DEFAULT_TYPE):
    """Handle data deletion confirmation."""
    user_id = query.from_user.id
    
    # Delete all user data
    success = await supabase_client.delete_user_data(user_id)
    
    if success:
        await query.message.edit_text(
            "✅ All your data has been permanently deleted.\n\n"
            "Thank you for using TheRedFlagApp. Stay safe! 💪",
            parse_mode='Markdown'
        )
        logger.info("User data deleted", user_id=user_id)
    else:
        await query.message.edit_text(
            "❌ Failed to delete data. Please try again or contact support.",
            parse_mode='Markdown'
        )


async def handle_cancel_delete(query, context: ContextTypes.DEFAULT_TYPE):
    """Handle deletion cancellation."""
    await query.message.edit_text(
        "❌ Deletion cancelled. Your data is safe.\n\n"
        "Use /help to see available commands.",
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


async def handle_subscription(query, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle subscription callbacks."""
    subscription_type = data.replace("subscribe_", "")
    
    # This would integrate with Telegram Payments API
    await query.answer(
        "Payment processing coming soon! Check back later.",
        show_alert=True
    )