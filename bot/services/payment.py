"""
Payment service for handling geo-based pricing and access control.
"""

from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
from datetime import datetime, timedelta
import structlog
import hashlib
import random
import string

from bot.config import settings
from bot.database.supabase_client import supabase_client


logger = structlog.get_logger()

# Whitelist usernames with unlimited free access
WHITELIST_USERS = ["kali_shankar", "kpogrebenko"]


@dataclass
class AccessStatus:
    """Represents user's access status."""
    allowed: bool
    reason: str  # whitelisted, premium_subscription, free_credit, payment_required
    remaining_free_credits: int
    is_whitelisted: bool
    is_premium: bool
    pricing: Optional[Dict] = None
    country_code: Optional[str] = None


@dataclass
class PricingInfo:
    """Geo-based pricing information."""
    monthly_price: float
    pay_per_use_price: float
    currency: str
    country_code: str
    region_name: str


class PaymentService:
    """Handles payment logic and access control."""

    def __init__(self):
        """Initialize the payment service."""
        self.telegram_payment_token = settings.payment_provider_token
        self.pricing_cache = {}

    async def check_user_access(
        self,
        telegram_id: int,
        username: Optional[str] = None
    ) -> AccessStatus:
        """
        Check if user has access to perform analysis.

        Args:
            telegram_id: Telegram user ID
            username: Telegram username (for whitelist check)

        Returns:
            AccessStatus object with access details
        """
        try:
            # Check whitelist first (fastest check)
            if username and username in WHITELIST_USERS:
                logger.info(f"Whitelisted user access granted: {username}")
                return AccessStatus(
                    allowed=True,
                    reason="whitelisted",
                    remaining_free_credits=999,
                    is_whitelisted=True,
                    is_premium=False
                )

            # Call Supabase function for comprehensive access check
            result = await supabase_client.call_function(
                "check_user_access",
                {
                    "p_telegram_id": telegram_id,
                    "p_username": username
                }
            )

            if result and len(result) > 0:
                access_data = result[0]
                return AccessStatus(
                    allowed=access_data.get("has_access", False),
                    reason=access_data.get("access_reason", "unknown"),
                    remaining_free_credits=access_data.get("remaining_free_credits", 0),
                    is_whitelisted=access_data.get("is_whitelisted", False),
                    is_premium=access_data.get("is_premium", False),
                    pricing=access_data.get("pricing"),
                    country_code=access_data.get("country_code")
                )

            # Default: no access
            return AccessStatus(
                allowed=False,
                reason="payment_required",
                remaining_free_credits=0,
                is_whitelisted=False,
                is_premium=False
            )

        except Exception as e:
            logger.error(
                "Failed to check user access",
                error=str(e),
                telegram_id=telegram_id
            )
            # On error, be conservative and require payment
            return AccessStatus(
                allowed=False,
                reason="error",
                remaining_free_credits=0,
                is_whitelisted=False,
                is_premium=False
            )

    async def get_user_pricing(
        self,
        country_code: Optional[str] = None
    ) -> PricingInfo:
        """
        Get pricing for a specific country.

        Args:
            country_code: ISO 2-letter country code

        Returns:
            PricingInfo with geo-based prices
        """
        # Check cache
        cache_key = country_code or "DEFAULT"
        if cache_key in self.pricing_cache:
            return self.pricing_cache[cache_key]

        try:
            # Query pricing from database
            response = supabase_client.client.table("pricing_tiers").select("*").eq(
                "country_code", country_code or "DEFAULT"
            ).single().execute()

            if response.data:
                pricing = PricingInfo(
                    monthly_price=response.data["monthly_price"],
                    pay_per_use_price=response.data["pay_per_use_price"],
                    currency=response.data["currency"],
                    country_code=response.data["country_code"],
                    region_name=response.data.get("region_name", "Global")
                )
                self.pricing_cache[cache_key] = pricing
                return pricing

        except Exception as e:
            logger.error(
                "Failed to get pricing",
                error=str(e),
                country_code=country_code
            )

        # Default pricing
        return PricingInfo(
            monthly_price=10.00,
            pay_per_use_price=1.00,
            currency="USD",
            country_code="DEFAULT",
            region_name="Global"
        )

    async def use_free_credit(self, telegram_id: int) -> bool:
        """
        Use one free credit for the user.

        Args:
            telegram_id: Telegram user ID

        Returns:
            True if credit was used successfully
        """
        try:
            result = await supabase_client.call_function(
                "use_free_credit",
                {"p_telegram_id": telegram_id}
            )

            success = result if isinstance(result, bool) else False

            if success:
                logger.info(
                    "Free credit used",
                    telegram_id=telegram_id
                )

            return success

        except Exception as e:
            logger.error(
                "Failed to use free credit",
                error=str(e),
                telegram_id=telegram_id
            )
            return False

    async def record_payment(
        self,
        user_id: int,
        amount: float,
        currency: str,
        payment_method: str,
        payment_type: str,
        payment_id: Optional[str] = None,
        telegram_charge_id: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> bool:
        """
        Record a payment in the database.

        Args:
            user_id: Database user ID (not telegram_id)
            amount: Payment amount
            currency: Currency code
            payment_method: Payment method (telegram_stars, stripe)
            payment_type: Type (subscription, pay_per_use)
            payment_id: External payment ID
            telegram_charge_id: Telegram payment charge ID
            metadata: Additional metadata

        Returns:
            True if payment was recorded successfully
        """
        try:
            payment_data = {
                "user_id": user_id,
                "amount": amount,
                "currency": currency,
                "payment_method": payment_method,
                "payment_type": payment_type,
                "payment_id": payment_id,
                "telegram_payment_charge_id": telegram_charge_id,
                "status": "completed",
                "metadata": metadata,
                "completed_at": datetime.utcnow().isoformat()
            }

            response = supabase_client.client.table("payments").insert(
                payment_data
            ).execute()

            if response.data:
                logger.info(
                    "Payment recorded",
                    user_id=user_id,
                    amount=amount,
                    payment_method=payment_method
                )
                return True

            return False

        except Exception as e:
            logger.error(
                "Failed to record payment",
                error=str(e),
                user_id=user_id
            )
            return False

    async def grant_premium_access(
        self,
        telegram_id: int,
        duration_days: int = 30,
        payment_method: str = "telegram_stars"
    ) -> bool:
        """
        Grant premium access to a user.

        Args:
            telegram_id: Telegram user ID
            duration_days: Duration in days
            payment_method: Payment method used

        Returns:
            True if access was granted successfully
        """
        try:
            expires_at = datetime.utcnow() + timedelta(days=duration_days)

            response = supabase_client.client.table("users").update({
                "subscription_tier": "premium",
                "subscription_expires": expires_at.isoformat(),
                "payment_method": payment_method,
                "updated_at": datetime.utcnow().isoformat()
            }).eq("telegram_id", telegram_id).execute()

            if response.data:
                logger.info(
                    "Premium access granted",
                    telegram_id=telegram_id,
                    duration_days=duration_days
                )
                return True

            return False

        except Exception as e:
            logger.error(
                "Failed to grant premium access",
                error=str(e),
                telegram_id=telegram_id
            )
            return False

    async def detect_user_country(
        self,
        telegram_id: int,
        language_code: Optional[str] = None,
        force_redetect: bool = False
    ) -> str:
        """
        Detect user's country for geo-based pricing.

        Args:
            telegram_id: Telegram user ID
            language_code: User's language code from Telegram
            force_redetect: Force re-detection even if country is already set

        Returns:
            ISO 2-letter country code
        """
        # Map language codes to likely countries
        language_to_country = {
            "ru": "RU",  # Russian -> Russia
            "uk": "UA",  # Ukrainian -> Ukraine
            "be": "UA",  # Belarusian -> Ukraine (similar market)
            "kk": "RU",  # Kazakh -> Russia (similar market)
            "en": "US",  # English -> USA (default)
            "de": "US",  # German -> USA (default tier)
            "fr": "US",  # French -> USA (default tier)
            "es": "US",  # Spanish -> USA (default tier)
        }

        # If language code provided, use it for detection
        if language_code:
            detected_country = language_to_country.get(language_code, "US")

            # Check if we should use cached country or detect fresh
            if not force_redetect:
                try:
                    user = await supabase_client.get_user(telegram_id)
                    if user and user.get("country_code"):
                        # Only return cached if it matches what we would detect
                        cached_country = user["country_code"]
                        if cached_country == detected_country:
                            return cached_country
                        # If cached differs from detected, update it
                except:
                    pass

            # Save newly detected country
            try:
                supabase_client.client.table("users").update({
                    "country_code": detected_country
                }).eq("telegram_id", telegram_id).execute()

                logger.info(
                    "Country detected and saved",
                    telegram_id=telegram_id,
                    language_code=language_code,
                    detected_country=detected_country
                )
            except Exception as e:
                logger.warning(
                    "Failed to save detected country",
                    telegram_id=telegram_id,
                    error=str(e)
                )

            return detected_country

        # No language code provided, check cached or default
        try:
            user = await supabase_client.get_user(telegram_id)
            if user and user.get("country_code"):
                return user["country_code"]
        except:
            pass

        return "US"  # Default to US pricing

    def create_invoice_payload(
        self,
        pricing: PricingInfo,
        payment_type: str = "subscription"
    ) -> Dict:
        """
        Create invoice payload for Telegram payment.

        Args:
            pricing: Pricing information
            payment_type: Type of payment (subscription or pay_per_use)

        Returns:
            Invoice payload dictionary
        """
        if payment_type == "subscription":
            title = "TheRedFlagApp Premium - Monthly"
            description = (
                "✅ Unlimited analyses per month\n"
                "✅ Priority processing\n"
                "✅ Advanced insights\n"
                "✅ Share unlimited analyses"
            )
            amount = int(pricing.monthly_price * 100)  # Convert to cents
            label = f"Monthly Subscription - ${pricing.monthly_price}"
        else:
            title = "TheRedFlagApp - Single Analysis"
            description = (
                "🔍 One professional facial analysis\n"
                "📊 Comprehensive risk assessment\n"
                "💡 Behavioral insights\n"
                "📤 Shareable results"
            )
            amount = int(pricing.pay_per_use_price * 100)  # Convert to cents
            label = f"Single Analysis - ${pricing.pay_per_use_price}"

        return {
            "title": title,
            "description": description,
            "payload": f"{payment_type}_{pricing.country_code}",
            "provider_token": self.telegram_payment_token,
            "currency": pricing.currency,
            "prices": [{"label": label, "amount": amount}],
            "max_tip_amount": 0,
            "suggested_tip_amounts": [],
            "protect_content": True
        }


# Create singleton instance
payment_service = PaymentService()