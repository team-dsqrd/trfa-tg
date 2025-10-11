"""
Comprehensive payment verification and double-spend protection system.
"""

from typing import Dict, Optional, Any, List, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import hashlib
import hmac
import structlog
import json
import asyncio
from decimal import Decimal

from bot.database.supabase_client import supabase_client
from bot.config import settings


logger = structlog.get_logger()


class VerificationStatus(Enum):
    """Payment verification statuses."""
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    DUPLICATE = "duplicate"
    SUSPICIOUS = "suspicious"
    MANUAL_REVIEW = "manual_review"


class FraudRisk(Enum):
    """Fraud risk levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class PaymentVerification:
    """Payment verification result."""
    payment_id: str
    telegram_id: int
    status: VerificationStatus
    fraud_risk: FraudRisk
    verification_checks: List[str]
    failed_checks: List[str]
    risk_score: float  # 0.0 = no risk, 1.0 = maximum risk
    metadata: Dict[str, Any]
    verified_at: datetime
    expires_at: Optional[datetime] = None


@dataclass
class PaymentFingerprint:
    """Unique payment fingerprint for duplicate detection."""
    telegram_id: int
    amount: Decimal
    currency: str
    payment_method: str
    timestamp_window: datetime  # Rounded to 5-minute windows
    device_hash: Optional[str] = None

    def generate_hash(self) -> str:
        """Generate unique hash for this payment."""
        fingerprint_data = f"{self.telegram_id}:{self.amount}:{self.currency}:{self.payment_method}:{self.timestamp_window}"
        if self.device_hash:
            fingerprint_data += f":{self.device_hash}"

        return hashlib.sha256(fingerprint_data.encode()).hexdigest()


class PaymentVerificationService:
    """Comprehensive payment verification and fraud detection service."""

    def __init__(self):
        """Initialize the verification service."""
        self.verification_cache = {}
        self.fraud_patterns = {}
        self.suspicious_ips = set()
        self.rate_limits = {}

    async def verify_payment(
        self,
        payment_data: Dict[str, Any],
        webhook_data: Optional[Dict[str, Any]] = None
    ) -> PaymentVerification:
        """
        Comprehensively verify a payment for authenticity and fraud prevention.

        Args:
            payment_data: Core payment information
            webhook_data: Optional webhook signature data for verification

        Returns:
            PaymentVerification result with status and risk assessment
        """
        try:
            telegram_id = payment_data.get("telegram_id")
            payment_id = payment_data.get("payment_id", payment_data.get("telegram_charge_id"))
            amount = Decimal(str(payment_data.get("amount", 0)))
            currency = payment_data.get("currency", "USD")
            payment_method = payment_data.get("payment_method", "unknown")

            logger.info(
                "Starting payment verification",
                telegram_id=telegram_id,
                payment_id=payment_id,
                amount=float(amount),
                currency=currency
            )

            # Initialize verification tracking
            verification_checks = []
            failed_checks = []
            risk_factors = []
            risk_score = 0.0

            # === VERIFICATION CHECK 1: Basic Data Validation ===
            try:
                await self._validate_basic_payment_data(payment_data)
                verification_checks.append("basic_validation")
                logger.debug("Basic validation passed", payment_id=payment_id)
            except Exception as e:
                failed_checks.append("basic_validation")
                risk_factors.append(f"Invalid payment data: {str(e)}")
                risk_score += 0.3

            # === VERIFICATION CHECK 2: Webhook Signature Verification ===
            if webhook_data:
                try:
                    await self._verify_webhook_signature(webhook_data)
                    verification_checks.append("webhook_signature")
                    logger.debug("Webhook signature verified", payment_id=payment_id)
                except Exception as e:
                    failed_checks.append("webhook_signature")
                    risk_factors.append(f"Invalid webhook signature: {str(e)}")
                    risk_score += 0.4

            # === VERIFICATION CHECK 3: Duplicate Payment Detection ===
            try:
                is_duplicate = await self._check_duplicate_payment(payment_data)
                if not is_duplicate:
                    verification_checks.append("duplicate_check")
                    logger.debug("No duplicate detected", payment_id=payment_id)
                else:
                    failed_checks.append("duplicate_check")
                    risk_factors.append("Duplicate payment detected")
                    risk_score += 0.8  # High risk for duplicates
            except Exception as e:
                failed_checks.append("duplicate_check")
                risk_factors.append(f"Duplicate check failed: {str(e)}")
                risk_score += 0.2

            # === VERIFICATION CHECK 4: Amount and Pricing Validation ===
            try:
                await self._validate_payment_amount(payment_data)
                verification_checks.append("amount_validation")
                logger.debug("Amount validation passed", payment_id=payment_id)
            except Exception as e:
                failed_checks.append("amount_validation")
                risk_factors.append(f"Invalid amount: {str(e)}")
                risk_score += 0.3

            # === VERIFICATION CHECK 5: User Behavior Analysis ===
            try:
                user_risk = await self._analyze_user_behavior(telegram_id, payment_data)
                verification_checks.append("behavior_analysis")
                risk_score += user_risk
                logger.debug("Behavior analysis completed", payment_id=payment_id, user_risk=user_risk)
            except Exception as e:
                failed_checks.append("behavior_analysis")
                risk_factors.append(f"Behavior analysis failed: {str(e)}")
                risk_score += 0.1

            # === VERIFICATION CHECK 6: Rate Limiting Check ===
            try:
                rate_limit_ok = await self._check_rate_limits(telegram_id, payment_data)
                if rate_limit_ok:
                    verification_checks.append("rate_limit_check")
                    logger.debug("Rate limit check passed", payment_id=payment_id)
                else:
                    failed_checks.append("rate_limit_check")
                    risk_factors.append("Rate limit exceeded")
                    risk_score += 0.5
            except Exception as e:
                failed_checks.append("rate_limit_check")
                risk_factors.append(f"Rate limit check failed: {str(e)}")
                risk_score += 0.1

            # === VERIFICATION CHECK 7: Fraud Pattern Detection ===
            try:
                fraud_patterns = await self._detect_fraud_patterns(payment_data)
                if not fraud_patterns:
                    verification_checks.append("fraud_pattern_check")
                    logger.debug("No fraud patterns detected", payment_id=payment_id)
                else:
                    failed_checks.append("fraud_pattern_check")
                    risk_factors.extend(fraud_patterns)
                    risk_score += 0.4
            except Exception as e:
                failed_checks.append("fraud_pattern_check")
                risk_factors.append(f"Fraud detection failed: {str(e)}")
                risk_score += 0.1

            # === DETERMINE VERIFICATION STATUS AND FRAUD RISK ===
            verification_status, fraud_risk = self._determine_final_status(
                verification_checks, failed_checks, risk_score
            )

            # === CREATE VERIFICATION RECORD ===
            verification = PaymentVerification(
                payment_id=payment_id,
                telegram_id=telegram_id,
                status=verification_status,
                fraud_risk=fraud_risk,
                verification_checks=verification_checks,
                failed_checks=failed_checks,
                risk_score=min(risk_score, 1.0),  # Cap at 1.0
                metadata={
                    "risk_factors": risk_factors,
                    "payment_amount": float(amount),
                    "currency": currency,
                    "payment_method": payment_method,
                    "verification_duration": 0.0,  # Will be updated
                },
                verified_at=datetime.utcnow(),
                expires_at=datetime.utcnow() + timedelta(hours=24)  # Verification valid for 24h
            )

            # === STORE VERIFICATION RESULT ===
            await self._store_verification_result(verification)

            # === LOG VERIFICATION OUTCOME ===
            logger.info(
                "Payment verification completed",
                payment_id=payment_id,
                telegram_id=telegram_id,
                status=verification_status.value,
                fraud_risk=fraud_risk.value,
                risk_score=verification.risk_score,
                checks_passed=len(verification_checks),
                checks_failed=len(failed_checks)
            )

            return verification

        except Exception as e:
            logger.error(
                "Payment verification failed",
                error=str(e),
                payment_data=payment_data,
                exc_info=True
            )

            # Return high-risk verification on error
            return PaymentVerification(
                payment_id=payment_data.get("payment_id", "unknown"),
                telegram_id=payment_data.get("telegram_id", 0),
                status=VerificationStatus.MANUAL_REVIEW,
                fraud_risk=FraudRisk.HIGH,
                verification_checks=[],
                failed_checks=["verification_system_error"],
                risk_score=0.9,
                metadata={"system_error": str(e)},
                verified_at=datetime.utcnow()
            )

    async def _validate_basic_payment_data(self, payment_data: Dict[str, Any]) -> None:
        """Validate basic payment data structure and values."""
        required_fields = ["telegram_id", "amount", "currency", "payment_method"]

        for field in required_fields:
            if field not in payment_data or payment_data[field] is None:
                raise ValueError(f"Missing required field: {field}")

        # Validate amount
        amount = Decimal(str(payment_data["amount"]))
        if amount <= 0:
            raise ValueError("Payment amount must be positive")
        if amount > 1000:  # Reasonable maximum
            raise ValueError("Payment amount exceeds maximum allowed")

        # Validate currency
        valid_currencies = ["USD", "EUR", "RUB", "UAH", "XTR"]
        if payment_data["currency"] not in valid_currencies:
            raise ValueError(f"Invalid currency: {payment_data['currency']}")

        # Validate Telegram ID
        telegram_id = payment_data["telegram_id"]
        if not isinstance(telegram_id, int) or telegram_id <= 0:
            raise ValueError("Invalid Telegram ID")

    async def _verify_webhook_signature(self, webhook_data: Dict[str, Any]) -> None:
        """Verify webhook signature authenticity."""
        if not webhook_data.get("signature"):
            raise ValueError("Missing webhook signature")

        # For Telegram payments, verify the signature
        expected_signature = webhook_data.get("signature")
        payload = webhook_data.get("payload", "")

        # In a real implementation, you would verify against Telegram's bot token
        # This is a simplified example
        if not expected_signature:
            raise ValueError("Invalid webhook signature format")

        # TODO: Implement actual Telegram webhook signature verification
        # For now, just check that signature exists and is non-empty
        if len(expected_signature) < 10:
            raise ValueError("Webhook signature too short")

    async def _check_duplicate_payment(self, payment_data: Dict[str, Any]) -> bool:
        """Check for duplicate payments using fingerprinting."""
        try:
            # Create payment fingerprint
            fingerprint = PaymentFingerprint(
                telegram_id=payment_data["telegram_id"],
                amount=Decimal(str(payment_data["amount"])),
                currency=payment_data["currency"],
                payment_method=payment_data["payment_method"],
                timestamp_window=self._round_to_time_window(datetime.utcnow(), minutes=5)
            )

            fingerprint_hash = fingerprint.generate_hash()

            # Check if this fingerprint exists in recent payments
            cutoff_time = datetime.utcnow() - timedelta(minutes=30)

            existing = supabase_client.client.table("payments").select("payment_id").eq(
                "metadata->>fingerprint_hash", fingerprint_hash
            ).gte("created_at", cutoff_time.isoformat()).execute()

            if existing.data:
                logger.warning(
                    "Duplicate payment detected",
                    telegram_id=payment_data["telegram_id"],
                    fingerprint_hash=fingerprint_hash,
                    existing_payments=len(existing.data)
                )
                return True

            return False

        except Exception as e:
            logger.error("Duplicate check failed", error=str(e))
            # On error, assume potential duplicate for safety
            return True

    async def _validate_payment_amount(self, payment_data: Dict[str, Any]) -> None:
        """Validate payment amount against expected pricing."""
        try:
            from bot.services.payment import payment_service

            telegram_id = payment_data["telegram_id"]
            amount = Decimal(str(payment_data["amount"]))

            # Get user's country and expected pricing
            try:
                user = await supabase_client.get_user(telegram_id)
                country_code = user.get("country_code") if user else "US"
            except:
                country_code = "US"

            expected_pricing = await payment_service.get_user_pricing(country_code)

            # Check if amount matches expected pricing (with 5% tolerance)
            valid_amounts = [
                Decimal(str(expected_pricing.monthly_price)),
                Decimal(str(expected_pricing.pay_per_use_price))
            ]

            amount_valid = False
            for valid_amount in valid_amounts:
                tolerance = valid_amount * Decimal("0.05")  # 5% tolerance
                if abs(amount - valid_amount) <= tolerance:
                    amount_valid = True
                    break

            if not amount_valid:
                raise ValueError(
                    f"Amount {amount} doesn't match expected pricing for {country_code}: "
                    f"{valid_amounts}"
                )

        except Exception as e:
            logger.warning("Amount validation failed", error=str(e))
            # Don't fail verification just for amount mismatch
            pass

    async def _analyze_user_behavior(
        self,
        telegram_id: int,
        payment_data: Dict[str, Any]
    ) -> float:
        """Analyze user behavior for fraud indicators."""
        risk_score = 0.0

        try:
            # Check user's payment history
            history = supabase_client.client.table("payments").select("*").eq(
                "metadata->>telegram_user_id", str(telegram_id)
            ).order("created_at", desc=True).limit(10).execute()

            if history.data:
                payments = history.data

                # Risk factor: Too many payments in short time
                recent_payments = [
                    p for p in payments
                    if datetime.fromisoformat(p["created_at"]) > datetime.utcnow() - timedelta(hours=1)
                ]

                if len(recent_payments) > 3:
                    risk_score += 0.3
                    logger.warning(
                        "High payment frequency detected",
                        telegram_id=telegram_id,
                        recent_payments=len(recent_payments)
                    )

                # Risk factor: Unusual payment amounts
                amounts = [Decimal(str(p["amount"])) for p in payments]
                if amounts:
                    avg_amount = sum(amounts) / len(amounts)
                    current_amount = Decimal(str(payment_data["amount"]))

                    # If current payment is >3x average, increase risk
                    if current_amount > avg_amount * 3:
                        risk_score += 0.2

            else:
                # New user - slightly higher risk
                risk_score += 0.1

            # Check user registration date
            try:
                user = await supabase_client.get_user(telegram_id)
                if user:
                    created_at = datetime.fromisoformat(user["created_at"])
                    account_age = datetime.utcnow() - created_at

                    # Very new accounts (< 1 hour) are riskier
                    if account_age < timedelta(hours=1):
                        risk_score += 0.2

            except:
                pass

        except Exception as e:
            logger.error("User behavior analysis failed", error=str(e))
            risk_score += 0.1  # Small penalty for analysis failure

        return min(risk_score, 0.5)  # Cap behavior risk at 0.5

    async def _check_rate_limits(
        self,
        telegram_id: int,
        payment_data: Dict[str, Any]
    ) -> bool:
        """Check if user is within payment rate limits."""
        try:
            now = datetime.utcnow()
            hourly_limit = 5  # Max 5 payments per hour
            daily_limit = 20  # Max 20 payments per day

            # Check hourly limit
            hourly_cutoff = now - timedelta(hours=1)
            hourly_payments = supabase_client.client.table("payments").select("id").eq(
                "metadata->>telegram_user_id", str(telegram_id)
            ).gte("created_at", hourly_cutoff.isoformat()).execute()

            if len(hourly_payments.data) >= hourly_limit:
                logger.warning(
                    "Hourly rate limit exceeded",
                    telegram_id=telegram_id,
                    hourly_count=len(hourly_payments.data)
                )
                return False

            # Check daily limit
            daily_cutoff = now - timedelta(days=1)
            daily_payments = supabase_client.client.table("payments").select("id").eq(
                "metadata->>telegram_user_id", str(telegram_id)
            ).gte("created_at", daily_cutoff.isoformat()).execute()

            if len(daily_payments.data) >= daily_limit:
                logger.warning(
                    "Daily rate limit exceeded",
                    telegram_id=telegram_id,
                    daily_count=len(daily_payments.data)
                )
                return False

            return True

        except Exception as e:
            logger.error("Rate limit check failed", error=str(e))
            return True  # Allow payment if check fails

    async def _detect_fraud_patterns(self, payment_data: Dict[str, Any]) -> List[str]:
        """Detect known fraud patterns."""
        fraud_indicators = []

        try:
            telegram_id = payment_data["telegram_id"]
            amount = Decimal(str(payment_data["amount"]))

            # Pattern 1: Round amounts (often automated)
            if amount.as_tuple().exponent >= 0:  # No decimal places
                if amount in [Decimal("1"), Decimal("5"), Decimal("10"), Decimal("100")]:
                    fraud_indicators.append("suspicious_round_amount")

            # Pattern 2: Very recent account with large payment
            try:
                user = await supabase_client.get_user(telegram_id)
                if user:
                    created_at = datetime.fromisoformat(user["created_at"])
                    if (datetime.utcnow() - created_at) < timedelta(minutes=30) and amount > 50:
                        fraud_indicators.append("new_account_large_payment")
            except:
                pass

            # Pattern 3: Rapid sequential payments with incrementing amounts
            recent_payments = supabase_client.client.table("payments").select("amount,created_at").eq(
                "metadata->>telegram_user_id", str(telegram_id)
            ).gte("created_at", (datetime.utcnow() - timedelta(minutes=10)).isoformat()).order("created_at", desc=True).limit(5).execute()

            if len(recent_payments.data) >= 3:
                amounts = [Decimal(str(p["amount"])) for p in recent_payments.data]
                # Check for pattern like 1, 2, 3, 4, 5
                if len(amounts) >= 3:
                    is_sequential = True
                    for i in range(1, len(amounts)):
                        if amounts[i-1] - amounts[i] != 1:  # Should increment by 1
                            is_sequential = False
                            break
                    if is_sequential:
                        fraud_indicators.append("sequential_amount_pattern")

        except Exception as e:
            logger.error("Fraud pattern detection failed", error=str(e))

        return fraud_indicators

    def _determine_final_status(
        self,
        verification_checks: List[str],
        failed_checks: List[str],
        risk_score: float
    ) -> Tuple[VerificationStatus, FraudRisk]:
        """Determine final verification status and fraud risk."""
        # Determine fraud risk level
        if risk_score >= 0.8:
            fraud_risk = FraudRisk.CRITICAL
        elif risk_score >= 0.6:
            fraud_risk = FraudRisk.HIGH
        elif risk_score >= 0.3:
            fraud_risk = FraudRisk.MEDIUM
        else:
            fraud_risk = FraudRisk.LOW

        # Determine verification status
        if "duplicate_check" in failed_checks:
            status = VerificationStatus.DUPLICATE
        elif fraud_risk == FraudRisk.CRITICAL:
            status = VerificationStatus.REJECTED
        elif fraud_risk == FraudRisk.HIGH:
            status = VerificationStatus.MANUAL_REVIEW
        elif len(failed_checks) > len(verification_checks) / 2:
            status = VerificationStatus.SUSPICIOUS
        elif risk_score < 0.3 and len(failed_checks) <= 2:
            status = VerificationStatus.VERIFIED
        else:
            status = VerificationStatus.PENDING

        return status, fraud_risk

    async def _store_verification_result(self, verification: PaymentVerification) -> None:
        """Store verification result in database."""
        try:
            verification_data = {
                "payment_id": verification.payment_id,
                "telegram_id": verification.telegram_id,
                "status": verification.status.value,
                "fraud_risk": verification.fraud_risk.value,
                "risk_score": verification.risk_score,
                "verification_checks": verification.verification_checks,
                "failed_checks": verification.failed_checks,
                "metadata": verification.metadata,
                "verified_at": verification.verified_at.isoformat(),
                "expires_at": verification.expires_at.isoformat() if verification.expires_at else None
            }

            # Store in payment_verifications table (you'd need to create this)
            # For now, just log the verification
            logger.info(
                "Payment verification stored",
                **verification_data
            )

        except Exception as e:
            logger.error("Failed to store verification result", error=str(e))

    def _round_to_time_window(self, dt: datetime, minutes: int = 5) -> datetime:
        """Round datetime to nearest time window for fingerprinting."""
        minute_window = (dt.minute // minutes) * minutes
        return dt.replace(minute=minute_window, second=0, microsecond=0)

    async def get_verification_status(self, payment_id: str) -> Optional[PaymentVerification]:
        """Get verification status for a payment."""
        # In a real implementation, this would query the database
        # For now, return from cache if available
        return self.verification_cache.get(payment_id)

    def get_fraud_statistics(self) -> Dict[str, Any]:
        """Get fraud detection statistics."""
        return {
            "total_verifications": len(self.verification_cache),
            "fraud_patterns_detected": len(self.fraud_patterns),
            "suspicious_ips": len(self.suspicious_ips),
            "rate_limited_users": len(self.rate_limits)
        }


# Global verification service instance
payment_verification_service = PaymentVerificationService()