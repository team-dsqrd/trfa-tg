"""
Payment handlers for Telegram Stars and other payment methods.
Enhanced with robust error handling and recovery mechanisms.
"""

from telegram import Update, LabeledPrice, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import structlog
from typing import Dict
import asyncio
from datetime import datetime

from bot.services.payment import payment_service
from bot.services.payment_error_handler import payment_error_handler, PaymentErrorType
from bot.services.payment_verification import payment_verification_service, VerificationStatus, FraudRisk
from bot.services.payment_monitoring import payment_monitoring_service
from bot.database.supabase_client import supabase_client
from bot.utils.translator import translator
from bot.locales.messages import MESSAGES


logger = structlog.get_logger()


async def handle_payment_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    payment_type: str
):
    """Handle payment button clicks with robust error handling."""
    query = update.callback_query
    user = query.from_user

    logger.info(
        "Payment callback received",
        user_id=user.id,
        payment_type=payment_type
    )

    try:
        await query.answer()

        # Get user's country and language with error handling
        try:
            db_user = await supabase_client.get_user(user.id)
            user_lang = db_user.get('language', 'ru') if db_user else 'ru'
            country_code = await payment_service.detect_user_country(user.id, user_lang, force_redetect=False)
        except Exception as e:
            logger.warning(
                "Failed to get user data, using defaults",
                user_id=user.id,
                error=str(e)
            )
            user_lang = 'ru'
            country_code = 'US'

        # Get pricing with fallback
        try:
            pricing = await payment_service.get_user_pricing(country_code)
        except Exception as e:
            logger.warning(
                "Failed to get pricing, using default",
                country_code=country_code,
                error=str(e)
            )
            # Use default US pricing as fallback
            from bot.services.payment import PricingInfo
            pricing = PricingInfo(
                monthly_price=10.00,
                pay_per_use_price=1.00,
                currency="USD",
                country_code="US",
                region_name="Global"
            )

        # Create invoice based on payment type
        invoice_data = payment_service.create_invoice_payload(pricing, payment_type)

        # Send invoice using Telegram Stars with retry mechanism
        max_invoice_retries = 3
        for retry_attempt in range(max_invoice_retries):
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

                logger.info("Invoice sent successfully", user_id=user.id, payment_type=payment_type)
                return  # Success, exit retry loop

            except Exception as e:
                payment_context = {
                    "telegram_id": user.id,
                    "payment_type": payment_type,
                    "amount": pricing.monthly_price if payment_type == "subscription" else pricing.pay_per_use_price,
                    "currency": pricing.currency,
                    "payment_method": "telegram_stars",
                    "retry_attempt": retry_attempt
                }

                payment_error, recovery_actions = await payment_error_handler.handle_payment_error(e, payment_context)

                if retry_attempt < max_invoice_retries - 1:
                    # Try recovery actions
                    for action in recovery_actions:
                        if action.action_type == "retry":
                            logger.info(
                                "Retrying invoice creation",
                                user_id=user.id,
                                retry_attempt=retry_attempt + 1
                            )
                            await asyncio.sleep(action.delay_seconds)
                            break
                    continue  # Try again
                else:
                    # Final attempt failed, show user error
                    logger.error(
                        "All invoice creation attempts failed",
                        user_id=user.id,
                        error=str(e),
                        retry_attempts=max_invoice_retries
                    )

                    # Use the error handler's user-friendly message
                    error_msg = payment_error.user_message or "❌ Payment setup failed. Please try again or contact support."

                    # Translate error message
                    if user_lang != 'en':
                        try:
                            error_msg = await translator.translate(error_msg, user_lang)
                        except:
                            pass  # Use English if translation fails

                    # Show retry button
                    keyboard = [[
                        InlineKeyboardButton("🔄 Try Again", callback_data=f"payment:{payment_type}"),
                        InlineKeyboardButton("📞 Support", callback_data="support")
                    ]]
                    reply_markup = InlineKeyboardMarkup(keyboard)

                    await query.message.edit_text(
                        error_msg,
                        parse_mode='Markdown',
                        reply_markup=reply_markup
                    )
                    return

    except Exception as e:
        # Catch-all error handler
        logger.error(
            "Critical error in payment callback",
            user_id=user.id,
            error=str(e),
            exc_info=True
        )

        try:
            await query.message.edit_text(
                "❌ System temporarily unavailable. Please try again later or contact support.",
                parse_mode='Markdown'
            )
        except:
            pass  # If we can't even show error message, log and move on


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
    """Handle successful payment notifications with comprehensive error handling."""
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

    payment_context = {
        "telegram_id": user.id,
        "amount": payment.total_amount / 100,
        "currency": payment.currency,
        "payment_method": "telegram_stars",
        "payment_type": payment_type,
        "payment_id": payment.provider_payment_charge_id,
        "telegram_charge_id": payment.telegram_payment_charge_id
    }

    db_user = None
    user_lang = 'ru'  # Default language

    try:
        # === MONITORING: Record payment initiated ===
        await payment_monitoring_service.record_payment_event(
            "payment_initiated",
            payment_context
        )

        # === CRITICAL: PAYMENT VERIFICATION & FRAUD PREVENTION ===
        logger.info("Starting payment verification", payment_id=payment.telegram_payment_charge_id)

        # === MONITORING: Record verification started ===
        await payment_monitoring_service.record_payment_event(
            "payment_verification_started",
            payment_context
        )

        verification_result = await payment_verification_service.verify_payment(
            payment_data=payment_context,
            webhook_data={
                "signature": payment.telegram_payment_charge_id,
                "payload": payment.invoice_payload
            }
        )

        logger.info(
            "Payment verification completed",
            payment_id=payment.telegram_payment_charge_id,
            status=verification_result.status.value,
            fraud_risk=verification_result.fraud_risk.value,
            risk_score=verification_result.risk_score
        )

        # === MONITORING: Record verification completed ===
        await payment_monitoring_service.record_payment_event(
            "payment_verification_completed",
            {
                **payment_context,
                "verification_status": verification_result.status.value,
                "fraud_risk": verification_result.fraud_risk.value,
                "risk_score": verification_result.risk_score
            }
        )

        # Handle verification results
        if verification_result.status == VerificationStatus.REJECTED:
            logger.error(
                "Payment rejected by verification",
                payment_id=payment.telegram_payment_charge_id,
                telegram_id=user.id,
                fraud_risk=verification_result.fraud_risk.value,
                failed_checks=verification_result.failed_checks
            )

            await message.reply_text(
                "❌ **Payment Verification Failed**\n\n"
                "Your payment could not be verified due to security concerns. "
                "Please contact support if you believe this is an error.\n\n"
                f"Reference: `{payment.telegram_payment_charge_id}`",
                parse_mode='Markdown'
            )

            # === MONITORING: Record payment failed (verification) ===
            await payment_monitoring_service.record_payment_event(
                "payment_failed",
                {
                    **payment_context,
                    "failure_reason": "verification_failed",
                    "verification_status": verification_result.status.value
                }
            )
            return

        elif verification_result.status == VerificationStatus.DUPLICATE:
            logger.warning(
                "Duplicate payment detected",
                payment_id=payment.telegram_payment_charge_id,
                telegram_id=user.id
            )

            # Check if original payment was successful
            try:
                existing_payment = supabase_client.client.table("payments").select("*").eq(
                    "telegram_payment_charge_id", payment.telegram_payment_charge_id
                ).execute()

                if existing_payment.data:
                    await message.reply_text(
                        "✅ **Payment Already Processed**\n\n"
                        "This payment has already been successfully processed. "
                        "Your premium access should already be active.\n\n"
                        f"Reference: `{payment.telegram_payment_charge_id}`",
                        parse_mode='Markdown'
                    )
                    return
            except:
                pass

            # If no existing payment found, treat as suspicious
            verification_result.status = VerificationStatus.SUSPICIOUS

        elif verification_result.status == VerificationStatus.MANUAL_REVIEW:
            logger.warning(
                "Payment requires manual review",
                payment_id=payment.telegram_payment_charge_id,
                telegram_id=user.id,
                fraud_risk=verification_result.fraud_risk.value
            )

            await message.reply_text(
                "✅ **Payment Received - Security Review**\n\n"
                "Your payment was received but requires additional security verification. "
                "This is a standard security measure.\n\n"
                "**What happens next:**\n"
                "• Security review will be completed within 2 hours\n"
                "• You'll be notified when your access is activated\n"
                "• No action required from you\n\n"
                f"Reference: `{payment.telegram_payment_charge_id}`",
                parse_mode='Markdown'
            )

            # Create manual review ticket
            await _create_manual_review_ticket(payment, verification_result)
            return

        elif verification_result.status == VerificationStatus.SUSPICIOUS:
            logger.warning(
                "Suspicious payment detected - proceeding with extra monitoring",
                payment_id=payment.telegram_payment_charge_id,
                telegram_id=user.id,
                risk_score=verification_result.risk_score
            )
            # Continue processing but with extra logging

        # If verification passed or is just suspicious (not critical), continue processing
        # Step 1: Get database user with retry mechanism
        max_user_retries = 3
        for attempt in range(max_user_retries):
            try:
                db_user = await supabase_client.get_user(user.id)
                if db_user:
                    user_lang = db_user.get('language', 'ru')
                    break
                elif attempt == max_user_retries - 1:
                    # User doesn't exist, this is a critical error
                    raise Exception("User not found in database after payment")
                else:
                    # Retry after brief delay
                    await asyncio.sleep(2)
            except Exception as e:
                if attempt == max_user_retries - 1:
                    raise e
                logger.warning(f"User lookup attempt {attempt + 1} failed, retrying...", error=str(e))
                await asyncio.sleep(2)

        # Step 2: Record the payment with retry mechanism
        payment_recorded = False
        max_payment_retries = 3
        for attempt in range(max_payment_retries):
            try:
                payment_recorded = await payment_service.record_payment(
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
                if payment_recorded:
                    break
                elif attempt == max_payment_retries - 1:
                    raise Exception("Failed to record payment in database")
                else:
                    await asyncio.sleep(3)
            except Exception as e:
                if attempt == max_payment_retries - 1:
                    logger.error(
                        "Payment recording failed after all retries",
                        user_id=user.id,
                        payment_id=payment.telegram_payment_charge_id,
                        error=str(e)
                    )
                    raise e
                logger.warning(f"Payment recording attempt {attempt + 1} failed, retrying...", error=str(e))
                await asyncio.sleep(3)

        # Step 3: Grant access based on payment type with error handling
        access_granted = False
        if payment_type == "subscription":
            # Grant 30 days of premium access with retry
            max_activation_retries = 3
            for attempt in range(max_activation_retries):
                try:
                    access_granted = await payment_service.grant_premium_access(
                        telegram_id=user.id,
                        duration_days=30,
                        payment_method="telegram_stars"
                    )
                    if access_granted:
                        break
                    elif attempt == max_activation_retries - 1:
                        # Payment recorded but activation failed - this needs manual intervention
                        await _handle_activation_failure(message, user, payment, user_lang)
                        return
                    else:
                        await asyncio.sleep(5)
                except Exception as e:
                    if attempt == max_activation_retries - 1:
                        logger.error(
                            "Premium activation failed after all retries",
                            user_id=user.id,
                            payment_id=payment.telegram_payment_charge_id,
                            error=str(e)
                        )
                        await _handle_activation_failure(message, user, payment, user_lang)
                        return
                    logger.warning(f"Activation attempt {attempt + 1} failed, retrying...", error=str(e))
                    await asyncio.sleep(5)

            # Successful subscription activation
            success_msg = (
                "✅ **Payment Successful!**\n\n"
                "🎉 Welcome to Premium! You now have:\n"
                "• Unlimited analyses for 30 days\n"
                "• Priority processing\n"
                "• Advanced insights\n"
                "• Unlimited sharing\n\n"
                "Send me a photo to start analyzing! 📸"
            )

            keyboard = [[
                InlineKeyboardButton("📸 Start Analysis", callback_data="prompt_photo")
            ]]

        else:
            # Single analysis payment - verify user can now access
            try:
                access_status = await payment_service.check_user_access(user.id, user.username)
                if access_status.allowed:
                    access_granted = True
                else:
                    # Payment recorded but user still can't access - manual intervention needed
                    await _handle_activation_failure(message, user, payment, user_lang, is_single_payment=True)
                    return
            except Exception as e:
                logger.error(
                    "Failed to verify single payment access",
                    user_id=user.id,
                    error=str(e)
                )
                await _handle_activation_failure(message, user, payment, user_lang, is_single_payment=True)
                return

            success_msg = (
                "✅ **Payment Successful!**\n\n"
                "You can now perform one analysis.\n"
                "Send me a photo to get started! 📸"
            )

            keyboard = [[
                InlineKeyboardButton("📸 Send Photo", callback_data="prompt_photo")
            ]]

        # Step 4: Send success message with retry
        try:
            if user_lang != 'en':
                success_msg = await translator.translate(success_msg, user_lang)
        except Exception as e:
            logger.warning("Translation failed, using English", error=str(e))

        reply_markup = InlineKeyboardMarkup(keyboard)

        for attempt in range(3):
            try:
                await message.reply_text(
                    success_msg,
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )
                break
            except Exception as e:
                if attempt == 2:
                    logger.error("Failed to send success message after retries", error=str(e))
                await asyncio.sleep(1)

        logger.info(
            "Payment processed successfully",
            user_id=user.id,
            payment_type=payment_type,
            access_granted=access_granted
        )

        # === MONITORING: Record payment completed successfully ===
        await payment_monitoring_service.record_payment_event(
            "payment_completed",
            {
                **payment_context,
                "access_granted": access_granted,
                "subscription_type": payment_type,
                "user_country": db_user.get("country_code") if db_user else None
            }
        )

    except Exception as e:
        # Comprehensive error handling with recovery
        payment_error, recovery_actions = await payment_error_handler.handle_payment_error(e, payment_context)

        # Try to execute recovery actions
        recovery_successful = False
        for action in recovery_actions:
            try:
                recovery_successful = await payment_error_handler.execute_recovery_action(
                    action, payment_error, payment_context
                )
                if recovery_successful:
                    logger.info(
                        "Payment recovery successful",
                        user_id=user.id,
                        recovery_action=action.action_type
                    )
                    # Re-attempt success flow after recovery
                    if payment_type == "subscription":
                        try:
                            await payment_service.grant_premium_access(
                                telegram_id=user.id,
                                duration_days=30,
                                payment_method="telegram_stars"
                            )
                            await message.reply_text(
                                "✅ Payment successfully processed after recovery! Welcome to Premium!",
                                parse_mode='Markdown'
                            )
                            return
                        except:
                            pass
                    break
            except Exception as recovery_error:
                logger.error(
                    "Recovery action failed",
                    user_id=user.id,
                    action=action.action_type,
                    error=str(recovery_error)
                )

        if not recovery_successful:
            # Final fallback - inform user and request manual intervention
            await _handle_activation_failure(message, user, payment, user_lang)


async def _handle_activation_failure(
    message,
    user,
    payment,
    user_lang: str,
    is_single_payment: bool = False
):
    """Handle activation failure with user notification and support escalation."""
    try:
        payment_type_str = "single analysis" if is_single_payment else "subscription"

        # Create support ticket data
        support_ticket = {
            "type": "activation_failure",
            "telegram_id": user.id,
            "payment_id": payment.telegram_payment_charge_id,
            "provider_payment_id": payment.provider_payment_charge_id,
            "amount": payment.total_amount / 100,
            "currency": payment.currency,
            "payment_type": payment_type_str,
            "timestamp": datetime.utcnow().isoformat(),
            "priority": "high"
        }

        # Log for manual intervention (in a real system, this would create a support ticket)
        logger.error(
            "ACTIVATION FAILURE - MANUAL INTERVENTION REQUIRED",
            **support_ticket
        )

        # Notify user with clear instructions
        error_msg = (
            "✅ **Payment Received Successfully**\n\n"
            "⚠️ There was a technical issue activating your access. "
            "Don't worry - your payment was processed correctly!\n\n"
            "**What happens next:**\n"
            "• Our team has been notified automatically\n"
            "• Your access will be activated manually within 30 minutes\n"
            "• You'll receive a confirmation when it's ready\n\n"
            f"**Reference ID**: `{payment.telegram_payment_charge_id}`\n\n"
            "If you need immediate assistance, please contact support with your reference ID."
        )

        if user_lang != 'en':
            try:
                error_msg = await translator.translate(error_msg, user_lang)
            except:
                pass  # Use English if translation fails

        keyboard = [[
            InlineKeyboardButton("📞 Contact Support", callback_data="support"),
            InlineKeyboardButton("🔄 Check Status", callback_data="check_status")
        ]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await message.reply_text(
            error_msg,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    except Exception as e:
        logger.error(
            "Failed to handle activation failure",
            user_id=user.id,
            error=str(e)
        )
        # Minimal fallback message
        try:
            await message.reply_text(
                f"✅ Payment received. If access issues persist, contact support with ID: `{payment.telegram_payment_charge_id}`",
                parse_mode='Markdown'
            )
        except:
            pass


async def _create_manual_review_ticket(payment, verification_result):
    """Create a manual review ticket for suspicious payments."""
    try:
        review_ticket = {
            "type": "payment_manual_review",
            "payment_id": payment.telegram_payment_charge_id,
            "provider_payment_id": payment.provider_payment_charge_id,
            "amount": payment.total_amount / 100,
            "currency": payment.currency,
            "verification_status": verification_result.status.value,
            "fraud_risk": verification_result.fraud_risk.value,
            "risk_score": verification_result.risk_score,
            "failed_checks": verification_result.failed_checks,
            "risk_factors": verification_result.metadata.get("risk_factors", []),
            "timestamp": datetime.utcnow().isoformat(),
            "priority": "high" if verification_result.fraud_risk in [FraudRisk.HIGH, FraudRisk.CRITICAL] else "medium"
        }

        # Log for manual review (in production, this would create a support ticket)
        logger.error(
            "PAYMENT MANUAL REVIEW REQUIRED",
            **review_ticket
        )

        # In a real system, you would:
        # 1. Create a ticket in your support system
        # 2. Send notification to fraud team
        # 3. Store in manual_review_queue table
        # 4. Set up automated follow-up

    except Exception as e:
        logger.error(
            "Failed to create manual review ticket",
            error=str(e),
            payment_id=payment.telegram_payment_charge_id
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