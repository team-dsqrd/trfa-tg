"""
Robust error handling and recovery system for payment processing.
"""

from typing import Dict, Optional, Any, List, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import structlog
import asyncio
import json

from bot.database.supabase_client import supabase_client
from bot.config import settings


logger = structlog.get_logger()


class PaymentErrorType(Enum):
    """Types of payment errors."""
    NETWORK_ERROR = "network_error"
    VALIDATION_ERROR = "validation_error"
    PROCESSOR_ERROR = "processor_error"
    DATABASE_ERROR = "database_error"
    TIMEOUT_ERROR = "timeout_error"
    DUPLICATE_PAYMENT = "duplicate_payment"
    INSUFFICIENT_FUNDS = "insufficient_funds"
    ACTIVATION_FAILURE = "activation_failure"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class PaymentError:
    """Payment error information."""
    error_type: PaymentErrorType
    message: str
    telegram_id: int
    payment_amount: Optional[float] = None
    currency: Optional[str] = None
    payment_method: Optional[str] = None
    payment_id: Optional[str] = None
    timestamp: datetime = None
    retry_count: int = 0
    max_retries: int = 3
    is_recoverable: bool = True
    user_message: Optional[str] = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


@dataclass
class RecoveryAction:
    """Recovery action for failed payments."""
    action_type: str  # retry, refund, manual_intervention, notify_support
    description: str
    delay_seconds: int = 0
    requires_user_action: bool = False
    success_probability: float = 0.0


class PaymentErrorHandler:
    """Comprehensive payment error handling and recovery system."""

    def __init__(self):
        """Initialize the error handler."""
        self.retry_delays = [5, 15, 30, 60]  # Exponential backoff in seconds
        self.error_stats = {}

    async def handle_payment_error(
        self,
        error: Exception,
        context: Dict[str, Any]
    ) -> Tuple[PaymentError, List[RecoveryAction]]:
        """
        Handle and categorize payment errors, return recovery actions.

        Args:
            error: The exception that occurred
            context: Payment context (telegram_id, amount, etc.)

        Returns:
            Tuple of (PaymentError, List[RecoveryAction])
        """
        try:
            payment_error = await self._categorize_error(error, context)
            recovery_actions = await self._determine_recovery_actions(payment_error)

            # Log the error
            await self._log_payment_error(payment_error, recovery_actions)

            # Update error statistics
            await self._update_error_stats(payment_error)

            return payment_error, recovery_actions

        except Exception as e:
            logger.error(
                "Error in payment error handler",
                error=str(e),
                original_error=str(error),
                context=context
            )
            # Fallback error handling
            fallback_error = PaymentError(
                error_type=PaymentErrorType.UNKNOWN_ERROR,
                message="Error handler failure",
                telegram_id=context.get("telegram_id", 0),
                user_message="Payment system temporarily unavailable. Please try again later."
            )
            return fallback_error, [RecoveryAction(
                action_type="manual_intervention",
                description="Error handler failed, requires manual review"
            )]

    async def _categorize_error(
        self,
        error: Exception,
        context: Dict[str, Any]
    ) -> PaymentError:
        """Categorize the error and create PaymentError object."""
        error_str = str(error).lower()
        error_type = error.__class__.__name__

        telegram_id = context.get("telegram_id", 0)
        amount = context.get("amount")
        currency = context.get("currency")
        payment_method = context.get("payment_method")
        payment_id = context.get("payment_id")

        # Network-related errors
        if any(keyword in error_str for keyword in [
            "connection", "timeout", "network", "unreachable", "dns"
        ]):
            return PaymentError(
                error_type=PaymentErrorType.NETWORK_ERROR,
                message=f"Network error: {str(error)}",
                telegram_id=telegram_id,
                payment_amount=amount,
                currency=currency,
                payment_method=payment_method,
                payment_id=payment_id,
                is_recoverable=True,
                user_message="Connection issue. Please try again."
            )

        # Validation errors
        if any(keyword in error_str for keyword in [
            "invalid", "validation", "format", "required", "missing"
        ]):
            return PaymentError(
                error_type=PaymentErrorType.VALIDATION_ERROR,
                message=f"Validation error: {str(error)}",
                telegram_id=telegram_id,
                payment_amount=amount,
                currency=currency,
                payment_method=payment_method,
                is_recoverable=False,
                user_message="Payment information invalid. Please check and try again."
            )

        # Database errors
        if any(keyword in error_str for keyword in [
            "database", "sql", "connection pool", "deadlock", "constraint"
        ]):
            return PaymentError(
                error_type=PaymentErrorType.DATABASE_ERROR,
                message=f"Database error: {str(error)}",
                telegram_id=telegram_id,
                payment_amount=amount,
                currency=currency,
                payment_method=payment_method,
                payment_id=payment_id,
                is_recoverable=True,
                user_message="System temporarily busy. Please try again."
            )

        # Duplicate payment detection
        if any(keyword in error_str for keyword in [
            "duplicate", "already exists", "unique constraint"
        ]):
            return PaymentError(
                error_type=PaymentErrorType.DUPLICATE_PAYMENT,
                message=f"Duplicate payment: {str(error)}",
                telegram_id=telegram_id,
                payment_amount=amount,
                currency=currency,
                payment_method=payment_method,
                payment_id=payment_id,
                is_recoverable=False,
                user_message="This payment was already processed."
            )

        # Payment processor errors
        if any(keyword in error_str for keyword in [
            "payment failed", "declined", "insufficient funds", "card"
        ]):
            return PaymentError(
                error_type=PaymentErrorType.PROCESSOR_ERROR,
                message=f"Payment processor error: {str(error)}",
                telegram_id=telegram_id,
                payment_amount=amount,
                currency=currency,
                payment_method=payment_method,
                payment_id=payment_id,
                is_recoverable=False,
                user_message="Payment could not be processed. Please check your payment method."
            )

        # Timeout errors
        if "timeout" in error_str or error_type in ["TimeoutError", "asyncio.TimeoutError"]:
            return PaymentError(
                error_type=PaymentErrorType.TIMEOUT_ERROR,
                message=f"Timeout error: {str(error)}",
                telegram_id=telegram_id,
                payment_amount=amount,
                currency=currency,
                payment_method=payment_method,
                payment_id=payment_id,
                is_recoverable=True,
                user_message="Payment processing timed out. Please try again."
            )

        # Default to unknown error
        return PaymentError(
            error_type=PaymentErrorType.UNKNOWN_ERROR,
            message=f"Unknown error: {str(error)}",
            telegram_id=telegram_id,
            payment_amount=amount,
            currency=currency,
            payment_method=payment_method,
            payment_id=payment_id,
            is_recoverable=True,
            user_message="An unexpected error occurred. Please try again or contact support."
        )

    async def _determine_recovery_actions(
        self,
        payment_error: PaymentError
    ) -> List[RecoveryAction]:
        """Determine appropriate recovery actions for the error."""
        actions = []

        if payment_error.error_type == PaymentErrorType.NETWORK_ERROR:
            actions.extend([
                RecoveryAction(
                    action_type="retry",
                    description="Retry payment after network delay",
                    delay_seconds=10,
                    success_probability=0.8
                ),
                RecoveryAction(
                    action_type="notify_support",
                    description="Notify support if network issues persist",
                    delay_seconds=300,
                    success_probability=0.9
                )
            ])

        elif payment_error.error_type == PaymentErrorType.DATABASE_ERROR:
            actions.extend([
                RecoveryAction(
                    action_type="retry",
                    description="Retry after database connection recovery",
                    delay_seconds=5,
                    success_probability=0.7
                ),
                RecoveryAction(
                    action_type="manual_intervention",
                    description="Database admin intervention required",
                    delay_seconds=0,
                    requires_user_action=False,
                    success_probability=0.95
                )
            ])

        elif payment_error.error_type == PaymentErrorType.TIMEOUT_ERROR:
            actions.extend([
                RecoveryAction(
                    action_type="retry",
                    description="Retry with extended timeout",
                    delay_seconds=30,
                    success_probability=0.6
                )
            ])

        elif payment_error.error_type == PaymentErrorType.DUPLICATE_PAYMENT:
            actions.extend([
                RecoveryAction(
                    action_type="verify_existing",
                    description="Check if original payment succeeded",
                    delay_seconds=0,
                    success_probability=0.9
                )
            ])

        elif payment_error.error_type == PaymentErrorType.VALIDATION_ERROR:
            actions.extend([
                RecoveryAction(
                    action_type="request_correction",
                    description="Request user to correct payment information",
                    delay_seconds=0,
                    requires_user_action=True,
                    success_probability=0.8
                )
            ])

        elif payment_error.error_type == PaymentErrorType.PROCESSOR_ERROR:
            actions.extend([
                RecoveryAction(
                    action_type="suggest_alternative",
                    description="Suggest alternative payment method",
                    delay_seconds=0,
                    requires_user_action=True,
                    success_probability=0.7
                )
            ])

        elif payment_error.error_type == PaymentErrorType.ACTIVATION_FAILURE:
            actions.extend([
                RecoveryAction(
                    action_type="manual_activation",
                    description="Manually activate subscription after successful payment",
                    delay_seconds=0,
                    success_probability=0.95
                )
            ])

        # Default recovery action
        if not actions:
            actions.append(
                RecoveryAction(
                    action_type="manual_intervention",
                    description="Manual review required",
                    delay_seconds=0,
                    success_probability=0.9
                )
            )

        return actions

    async def execute_recovery_action(
        self,
        action: RecoveryAction,
        payment_error: PaymentError,
        context: Dict[str, Any]
    ) -> bool:
        """
        Execute a recovery action.

        Args:
            action: Recovery action to execute
            payment_error: Original payment error
            context: Payment context

        Returns:
            True if recovery action succeeded
        """
        try:
            if action.delay_seconds > 0:
                await asyncio.sleep(action.delay_seconds)

            if action.action_type == "retry":
                return await self._retry_payment(payment_error, context)

            elif action.action_type == "verify_existing":
                return await self._verify_existing_payment(payment_error, context)

            elif action.action_type == "manual_activation":
                return await self._manual_activation(payment_error, context)

            elif action.action_type == "notify_support":
                return await self._notify_support(payment_error, context)

            elif action.action_type == "manual_intervention":
                return await self._log_for_manual_review(payment_error, context)

            else:
                logger.warning(f"Unknown recovery action: {action.action_type}")
                return False

        except Exception as e:
            logger.error(
                "Recovery action failed",
                action_type=action.action_type,
                error=str(e),
                payment_error=payment_error
            )
            return False

    async def _retry_payment(
        self,
        payment_error: PaymentError,
        context: Dict[str, Any]
    ) -> bool:
        """Retry the failed payment."""
        if payment_error.retry_count >= payment_error.max_retries:
            logger.warning(
                "Payment retry limit exceeded",
                telegram_id=payment_error.telegram_id,
                retry_count=payment_error.retry_count
            )
            return False

        # Implement retry logic here
        # This would call the original payment function again
        logger.info(
            "Retrying payment",
            telegram_id=payment_error.telegram_id,
            retry_count=payment_error.retry_count + 1
        )

        # For now, just log the retry attempt
        return True

    async def _verify_existing_payment(
        self,
        payment_error: PaymentError,
        context: Dict[str, Any]
    ) -> bool:
        """Verify if the payment already exists and succeeded."""
        try:
            if payment_error.payment_id:
                # Check if payment exists in database
                result = supabase_client.client.table("payments").select("*").eq(
                    "payment_id", payment_error.payment_id
                ).execute()

                if result.data:
                    payment = result.data[0]
                    if payment["status"] == "completed":
                        logger.info(
                            "Duplicate payment already completed",
                            payment_id=payment_error.payment_id,
                            telegram_id=payment_error.telegram_id
                        )
                        return True

        except Exception as e:
            logger.error(
                "Failed to verify existing payment",
                error=str(e),
                payment_id=payment_error.payment_id
            )

        return False

    async def _manual_activation(
        self,
        payment_error: PaymentError,
        context: Dict[str, Any]
    ) -> bool:
        """Manually activate premium subscription."""
        try:
            # Import here to avoid circular imports
            from bot.services.payment import payment_service

            success = await payment_service.grant_premium_access(
                telegram_id=payment_error.telegram_id,
                duration_days=30,
                payment_method=payment_error.payment_method or "manual_recovery"
            )

            if success:
                logger.info(
                    "Manual premium activation successful",
                    telegram_id=payment_error.telegram_id
                )

            return success

        except Exception as e:
            logger.error(
                "Manual activation failed",
                error=str(e),
                telegram_id=payment_error.telegram_id
            )
            return False

    async def _notify_support(
        self,
        payment_error: PaymentError,
        context: Dict[str, Any]
    ) -> bool:
        """Notify support team of payment issue."""
        try:
            # Create support ticket or notification
            support_data = {
                "type": "payment_error",
                "telegram_id": payment_error.telegram_id,
                "error_type": payment_error.error_type.value,
                "error_message": payment_error.message,
                "payment_amount": payment_error.payment_amount,
                "currency": payment_error.currency,
                "payment_method": payment_error.payment_method,
                "payment_id": payment_error.payment_id,
                "timestamp": payment_error.timestamp.isoformat(),
                "priority": "high" if payment_error.payment_amount and payment_error.payment_amount > 0 else "medium",
                "context": json.dumps(context, default=str)
            }

            # Store in support tickets table (you would create this)
            # For now, just log it prominently
            logger.error(
                "PAYMENT SUPPORT REQUIRED",
                **support_data
            )

            return True

        except Exception as e:
            logger.error(
                "Failed to notify support",
                error=str(e),
                payment_error=payment_error
            )
            return False

    async def _log_for_manual_review(
        self,
        payment_error: PaymentError,
        context: Dict[str, Any]
    ) -> bool:
        """Log payment error for manual review."""
        try:
            review_data = {
                "telegram_id": payment_error.telegram_id,
                "error_type": payment_error.error_type.value,
                "error_message": payment_error.message,
                "payment_details": {
                    "amount": payment_error.payment_amount,
                    "currency": payment_error.currency,
                    "method": payment_error.payment_method,
                    "payment_id": payment_error.payment_id
                },
                "context": context,
                "timestamp": payment_error.timestamp.isoformat(),
                "requires_manual_review": True
            }

            logger.error(
                "MANUAL REVIEW REQUIRED",
                **review_data
            )

            return True

        except Exception as e:
            logger.error(
                "Failed to log for manual review",
                error=str(e),
                payment_error=payment_error
            )
            return False

    async def _log_payment_error(
        self,
        payment_error: PaymentError,
        recovery_actions: List[RecoveryAction]
    ) -> None:
        """Log payment error with recovery actions."""
        logger.error(
            "Payment error occurred",
            error_type=payment_error.error_type.value,
            message=payment_error.message,
            telegram_id=payment_error.telegram_id,
            payment_amount=payment_error.payment_amount,
            currency=payment_error.currency,
            payment_method=payment_error.payment_method,
            payment_id=payment_error.payment_id,
            is_recoverable=payment_error.is_recoverable,
            retry_count=payment_error.retry_count,
            recovery_actions=[action.action_type for action in recovery_actions]
        )

    async def _update_error_stats(self, payment_error: PaymentError) -> None:
        """Update error statistics for monitoring."""
        error_type = payment_error.error_type.value

        if error_type not in self.error_stats:
            self.error_stats[error_type] = {
                "count": 0,
                "last_occurrence": None,
                "affected_users": set()
            }

        self.error_stats[error_type]["count"] += 1
        self.error_stats[error_type]["last_occurrence"] = datetime.utcnow()
        self.error_stats[error_type]["affected_users"].add(payment_error.telegram_id)

    def get_error_statistics(self) -> Dict[str, Any]:
        """Get current error statistics."""
        stats = {}
        for error_type, data in self.error_stats.items():
            stats[error_type] = {
                "count": data["count"],
                "last_occurrence": data["last_occurrence"].isoformat() if data["last_occurrence"] else None,
                "unique_users_affected": len(data["affected_users"])
            }
        return stats


# Global error handler instance
payment_error_handler = PaymentErrorHandler()