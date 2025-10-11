"""
Web App handlers for native payment processing.
"""

import json
import uuid
from typing import Dict, Any
from telegram import Update, WebAppInfo, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import structlog

from bot.config import settings
from bot.services.payment import payment_service
from bot.database.memory_client import memory_client as supabase_client
from bot.utils.translator import translator

logger = structlog.get_logger()


async def handle_web_app_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle data received from the web app."""
    user = update.effective_user
    data = json.loads(update.web_app_data.data)

    request_logger = logger.bind(
        user_id=user.id,
        username=user.username,
        action=data.get('action')
    )

    request_logger.info("Web app data received", data=data)

    try:
        action = data.get('action')

        if action == 'telegram_payment':
            await handle_telegram_payment_request(update, context, data)
        elif action == 'payment_success':
            await handle_payment_success(update, context, data)
        else:
            request_logger.warning("Unknown web app action", action=action)

    except Exception as e:
        request_logger.error("Failed to handle web app data", error=str(e))
        await update.message.reply_text(
            "❌ Something went wrong with your payment. Please try again or contact support."
        )


async def handle_telegram_payment_request(update: Update, context: ContextTypes.DEFAULT_TYPE, data: Dict[str, Any]):
    """Handle Telegram Stars payment request from web app."""
    user = update.effective_user
    invoice_data = data.get('invoice', {})

    logger.info(
        "Processing Telegram Stars payment",
        user_id=user.id,
        invoice=invoice_data
    )

    try:
        # Send invoice using Telegram's payment system
        await update.message.reply_invoice(
            title=invoice_data['title'],
            description=invoice_data['description'],
            payload=invoice_data['payload'],
            provider_token=settings.payment_provider_token,
            currency=invoice_data['currency'],
            prices=invoice_data['prices'],
            protect_content=True
        )

        logger.info("Telegram Stars invoice sent", user_id=user.id)

    except Exception as e:
        logger.error("Failed to send Telegram invoice", error=str(e), user_id=user.id)
        await update.message.reply_text(
            "❌ Failed to create payment. Please try again."
        )


async def handle_payment_success(update: Update, context: ContextTypes.DEFAULT_TYPE, data: Dict[str, Any]):
    """Handle successful payment notification from web app."""
    user = update.effective_user
    plan_type = data.get('planType')

    logger.info(
        "Payment success notification",
        user_id=user.id,
        plan_type=plan_type
    )

    # Get user's language preference
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'

    if plan_type == 'monthly':
        message = (
            "🎉 **Premium Activated!**\n\n"
            "✅ Your monthly subscription is now active\n"
            "✅ Unlimited analyses available\n"
            "✅ Priority processing enabled\n\n"
            "Send me a photo to start analyzing! 📸"
        )
    else:
        message = (
            "🎉 **Payment Successful!**\n\n"
            "✅ Single analysis credit added\n"
            "✅ Ready for your next photo analysis\n\n"
            "Send me a photo to analyze! 📸"
        )

    # Translate if needed
    if user_lang != 'en':
        message = await translator.translate(message, user_lang)

    await update.message.reply_text(message, parse_mode='Markdown')


async def create_payment_web_app_button(user_id: int, country_code: str = "US") -> InlineKeyboardMarkup:
    """Create inline keyboard with web app payment button."""

    # Get pricing for user's country
    pricing = await payment_service.get_user_pricing(country_code)

    # Web app URL - in production this would be your deployed web app
    web_app_url = f"{settings.webhook_url}/webapp" if settings.webhook_url else "https://your-domain.com/webapp"

    keyboard = [
        [
            InlineKeyboardButton(
                f"💎 Upgrade to Premium - ${pricing.monthly_price}/mo",
                web_app=WebAppInfo(url=web_app_url)
            )
        ],
        [
            InlineKeyboardButton(
                f"💰 Single Analysis - ${pricing.pay_per_use_price}",
                web_app=WebAppInfo(url=f"{web_app_url}?plan=single")
            )
        ],
        [
            InlineKeyboardButton(
                "⭐ Pay with Telegram Stars",
                callback_data="payment:telegram_stars"
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


async def handle_premium_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle premium upgrade callback button."""
    query = update.callback_query
    user = query.from_user

    await query.answer()

    logger.info("Premium callback triggered", user_id=user.id)

    # Get user's country for pricing
    db_user = await supabase_client.get_user(user.id)
    user_lang = db_user.get('language', 'ru') if db_user else 'ru'
    country_code = await payment_service.detect_user_country(user.id, user_lang)

    # Create web app keyboard
    keyboard = await create_payment_web_app_button(user.id, country_code)

    message = (
        "💎 **Choose Your Premium Plan**\n\n"
        "🔐 **Why Upgrade?**\n"
        "• Unlimited analyses per month\n"
        "• Priority processing (faster results)\n"
        "• Advanced behavioral insights\n"
        "• Share unlimited analysis results\n"
        "• Cancel anytime\n\n"
        "Choose your preferred payment method below:"
    )

    # Translate if needed
    if user_lang != 'en':
        message = await translator.translate(message, user_lang)

    await query.edit_message_text(
        text=message,
        parse_mode='Markdown',
        reply_markup=keyboard
    )


class WebAppPaymentAPI:
    """API endpoints for web app payment processing."""

    @staticmethod
    async def process_native_payment(payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process native payment (Apple Pay, Google Pay, Credit Card).

        Args:
            payment_data: Payment information from web app

        Returns:
            Payment result
        """
        try:
            telegram_id = payment_data['telegramId']
            plan_type = payment_data['planType']
            payment_method = payment_data['paymentMethod']
            pricing = payment_data['pricing']

            logger.info(
                "Processing native payment",
                telegram_id=telegram_id,
                plan_type=plan_type,
                payment_method=payment_method
            )

            # Get user from database
            db_user = await supabase_client.get_user(telegram_id)
            if not db_user:
                return {"success": False, "error": "User not found"}

            # Process payment with external provider (Stripe, etc.)
            payment_result = await WebAppPaymentAPI._process_external_payment(
                payment_data, db_user
            )

            if not payment_result['success']:
                return payment_result

            # Record payment in database
            payment_recorded = await payment_service.record_payment(
                user_id=db_user['id'],
                amount=pricing['price'],
                currency=pricing['currency'],
                payment_method=payment_method,
                payment_type=plan_type,
                payment_id=payment_result['payment_id'],
                metadata=payment_result.get('metadata')
            )

            if not payment_recorded:
                logger.error("Failed to record payment", telegram_id=telegram_id)
                return {"success": False, "error": "Failed to record payment"}

            # Grant access
            if plan_type == 'monthly':
                access_granted = await payment_service.grant_premium_access(
                    telegram_id=telegram_id,
                    duration_days=30,
                    payment_method=payment_method
                )
            else:
                # For single analysis, this would increment analysis credits
                # For now, we'll just mark it as successful
                access_granted = True

            if access_granted:
                logger.info(
                    "Payment processed successfully",
                    telegram_id=telegram_id,
                    plan_type=plan_type
                )
                return {"success": True, "payment_id": payment_result['payment_id']}
            else:
                return {"success": False, "error": "Failed to grant access"}

        except Exception as e:
            logger.error("Native payment processing failed", error=str(e))
            return {"success": False, "error": "Payment processing failed"}

    @staticmethod
    async def _process_external_payment(payment_data: Dict[str, Any], user: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process payment with external provider (Stripe, Apple Pay, Google Pay).

        This is a placeholder - implement actual payment processing here.
        """
        payment_method = payment_data['paymentMethod']

        try:
            if payment_method == 'apple_pay':
                # Process Apple Pay payment
                # In production, you would validate the Apple Pay payment token
                # and process it through your payment processor
                payment_id = f"apple_pay_{uuid.uuid4().hex[:8]}"

            elif payment_method == 'google_pay':
                # Process Google Pay payment
                # In production, you would validate the Google Pay payment token
                # and process it through your payment processor
                payment_id = f"google_pay_{uuid.uuid4().hex[:8]}"

            elif payment_method == 'card':
                # Process credit card payment through Stripe
                # In production, you would create a PaymentIntent with Stripe
                payment_id = f"stripe_{uuid.uuid4().hex[:8]}"

            else:
                return {"success": False, "error": "Unsupported payment method"}

            # Simulate successful payment
            return {
                "success": True,
                "payment_id": payment_id,
                "metadata": {
                    "payment_method": payment_method,
                    "processed_at": "2023-01-01T00:00:00Z"
                }
            }

        except Exception as e:
            logger.error("External payment processing failed", error=str(e))
            return {"success": False, "error": str(e)}


# API instance for external use
web_app_payment_api = WebAppPaymentAPI()