"""
Payment handlers for Telegram Stars and other payment methods.
"""

from telegram import Update, LabeledPrice, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import structlog
from typing import Dict

from bot.services.payment import payment_service
from bot.database.memory_client import memory_client as supabase_client
from bot.utils.translator import translator
from bot.locales.messages import MESSAGES


logger = structlog.get_logger()


async def handle_payment_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    payment_type: str
):
    """Handle payment button clicks."""
    query = update.callback_query
    user = query.from_user

    logger.info(
        "Payment callback received",
        user_id=user.id,
        payment_type=payment_type
    )

    await query.answer()

    # Get user's country and language
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    country_code = await payment_service.detect_user_country(user.id, user_lang)

    # Get pricing
    pricing = await payment_service.get_user_pricing(country_code)

    # Create invoice based on payment type
    invoice_data = payment_service.create_invoice_payload(pricing, payment_type)

    # Send invoice using Telegram Stars
    try:
        if payment_type == "subscription":
            prices = [LabeledPrice(
                label=f"Monthly Subscription",
                amount=int(pricing.monthly_price * 100)
            )]
        else:
            prices = [LabeledPrice(
                label=f"Single Analysis",
                amount=int(pricing.pay_per_use_price * 100)
            )]

        await context.bot.send_invoice(
            chat_id=user.id,
            title=invoice_data["title"],
            description=invoice_data["description"],
            payload=invoice_data["payload"],
            provider_token=invoice_data["provider_token"],
            currency=invoice_data["currency"],
            prices=prices,
            max_tip_amount=0,
            protect_content=True
        )

        logger.info("Invoice sent", user_id=user.id, payment_type=payment_type)

    except Exception as e:
        logger.error(
            "Failed to send invoice",
            error=str(e),
            user_id=user.id
        )

        error_msg = "❌ Payment setup failed. Please try again or contact support."
        if user_lang != 'en':
            error_msg = await translator.translate(error_msg, user_lang)

        await query.message.edit_text(error_msg, parse_mode='Markdown')


async def handle_pre_checkout_query(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Handle pre-checkout queries from Telegram."""
    query = update.pre_checkout_query

    logger.info(
        "Pre-checkout query received",
        user_id=query.from_user.id,
        invoice_payload=query.invoice_payload,
        total_amount=query.total_amount,
        currency=query.currency
    )

    # Always answer True to confirm the payment
    # You can add additional validation here if needed
    await query.answer(ok=True)


async def handle_successful_payment(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Handle successful payment notifications."""
    message = update.message
    user = message.from_user
    payment = message.successful_payment

    logger.info(
        "Payment successful",
        user_id=user.id,
        total_amount=payment.total_amount,
        currency=payment.currency,
        invoice_payload=payment.invoice_payload,
        telegram_payment_charge_id=payment.telegram_payment_charge_id,
        provider_payment_charge_id=payment.provider_payment_charge_id
    )

    # Parse payment type from payload
    payment_type = "subscription" if "subscription" in payment.invoice_payload else "pay_per_use"

    try:
        # Get database user
        db_user = await supabase_client.get_user(user.id)
        if not db_user:
            raise Exception("User not found in database")

        # Record the payment
        await payment_service.record_payment(
            user_id=db_user['id'],
            amount=payment.total_amount / 100,  # Convert from cents
            currency=payment.currency,
            payment_method="telegram_stars",
            payment_type=payment_type,
            payment_id=payment.provider_payment_charge_id,
            telegram_charge_id=payment.telegram_payment_charge_id,
            metadata={
                "invoice_payload": payment.invoice_payload,
                "telegram_user_id": user.id
            }
        )

        # Grant access based on payment type
        if payment_type == "subscription":
            # Grant 30 days of premium access
            await payment_service.grant_premium_access(
                telegram_id=user.id,
                duration_days=30,
                payment_method="telegram_stars"
            )

            # Get user language for message
            user_lang = db_user.get('language', 'ru')

            success_msg = (
                "✅ **Payment Successful!**\n\n"
                "🎉 Welcome to Premium! You now have:\n"
                "• Unlimited analyses for 30 days\n"
                "• Priority processing\n"
                "• Advanced insights\n"
                "• Unlimited sharing\n\n"
                "Send me a photo to start analyzing! 📸"
            )

            if user_lang != 'en':
                success_msg = await translator.translate(success_msg, user_lang)

            keyboard = [[
                InlineKeyboardButton("📸 Start Analysis", callback_data="prompt_photo")
            ]]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await message.reply_text(
                success_msg,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )

        else:
            # Single analysis payment - no need to grant subscription
            # The user can now perform one analysis

            user_lang = db_user.get('language', 'ru')

            success_msg = (
                "✅ **Payment Successful!**\n\n"
                "You can now perform one analysis.\n"
                "Send me a photo to get started! 📸"
            )

            if user_lang != 'en':
                success_msg = await translator.translate(success_msg, user_lang)

            keyboard = [[
                InlineKeyboardButton("📸 Send Photo", callback_data="prompt_photo")
            ]]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await message.reply_text(
                success_msg,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )

        logger.info(
            "Payment processed successfully",
            user_id=user.id,
            payment_type=payment_type
        )

    except Exception as e:
        logger.error(
            "Failed to process payment",
            error=str(e),
            user_id=user.id,
            exc_info=e
        )

        await message.reply_text(
            "✅ Payment received but there was an issue with activation. "
            "Please contact support with your payment ID: "
            f"`{payment.telegram_payment_charge_id}`",
            parse_mode='Markdown'
        )


async def subscribe_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /subscribe command."""
    user = update.effective_user

    logger.info("Subscribe command received", user_id=user.id)

    # Get user's country and language
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    country_code = await payment_service.detect_user_country(user.id, user_lang)

    # Get pricing
    pricing = await payment_service.get_user_pricing(country_code)

    # Check current subscription status
    access_status = await payment_service.check_user_access(user.id, user.username)

    if access_status.is_whitelisted:
        msg = "🎉 You have lifetime unlimited access!"
    elif access_status.is_premium:
        msg = (
            "✅ **Active Premium Subscription**\n\n"
            "You have unlimited access to all features.\n"
            "Your subscription is currently active."
        )
    else:
        msg = (
            "💎 **TheRedFlagApp Premium**\n\n"
            f"**Your region**: {pricing.region_name}\n\n"
            f"**Monthly Unlimited**: ${pricing.monthly_price}/month\n"
            "• Unlimited analyses\n"
            "• Priority processing\n"
            "• Advanced insights\n"
            "• Share unlimited results\n\n"
            f"**Pay Per Use**: ${pricing.pay_per_use_price} per analysis\n"
            "• Perfect for occasional use\n"
            "• No commitment\n\n"
            "Choose your preferred payment option below:"
        )

    # Translate if needed
    if user_lang != 'en':
        msg = await translator.translate(msg, user_lang)

    # Create keyboard based on subscription status
    if not access_status.is_premium and not access_status.is_whitelisted:
        keyboard = [
            [InlineKeyboardButton(
                f"💎 Subscribe ${pricing.monthly_price}/mo",
                callback_data="payment:subscription"
            )],
            [InlineKeyboardButton(
                f"💰 Single Analysis ${pricing.pay_per_use_price}",
                callback_data="payment:single"
            )]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
    else:
        reply_markup = None

    await update.message.reply_text(
        msg,
        parse_mode='Markdown',
        reply_markup=reply_markup
    )