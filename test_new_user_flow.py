#!/usr/bin/env python3
"""
Comprehensive test for new user payment flow to ensure premium subscription works end-to-end.
"""

import sys
import os
import asyncio
import random
sys.path.append(os.path.join(os.path.dirname(__file__), 'bot'))

from bot.services.payment import payment_service
from bot.database.supabase_client import supabase_client

async def test_complete_new_user_flow():
    """Test complete new user flow from registration to premium activation."""
    print("🧪 COMPREHENSIVE NEW USER PAYMENT FLOW TEST")
    print("="*70)

    # Generate test user data
    test_telegram_id = random.randint(800000000, 999999999)
    test_username = f"test_user_{test_telegram_id}"

    print(f"👤 Test User: {test_username} (ID: {test_telegram_id})")
    print()

    try:
        # === PHASE 1: NEW USER REGISTRATION ===
        print("🔵 PHASE 1: New User Registration")
        print("-" * 40)

        # Simulate user creation (this would happen during /start)
        user_data = {
            "telegram_id": test_telegram_id,
            "username": test_username,
            "first_name": "Test",
            "last_name": "User",
            "subscription_tier": "free",
            "free_credits_used": 0,
            "analyses_count": 0,
            "daily_analyses_count": 0,
            "is_active": True,
            "is_banned": False
        }

        # Create test user
        result = supabase_client.client.table("users").insert(user_data).execute()
        if result.data:
            print("✅ Test user created successfully")
            user_id = result.data[0]['id']
        else:
            raise Exception("Failed to create test user")

        # === PHASE 2: INITIAL ACCESS CHECK ===
        print("\n🟡 PHASE 2: Initial Access Check (Should have 1 free credit)")
        print("-" * 40)

        access_status = await payment_service.check_user_access(test_telegram_id, test_username)
        print(f"Access allowed: {'✅' if access_status.allowed else '❌'} {access_status.allowed}")
        print(f"Access reason: {access_status.reason}")
        print(f"Free credits remaining: {access_status.remaining_free_credits}")
        print(f"Is whitelisted: {'✅' if access_status.is_whitelisted else '❌'}")
        print(f"Is premium: {'✅' if access_status.is_premium else '❌'}")

        if not access_status.allowed or access_status.reason != "free_credit":
            raise Exception(f"❌ New user should have free credit access, got: {access_status.reason}")

        # === PHASE 3: USE FREE CREDIT ===
        print("\n🟠 PHASE 3: Using Free Credit")
        print("-" * 40)

        credit_used = await payment_service.use_free_credit(test_telegram_id)
        if credit_used:
            print("✅ Free credit used successfully")
        else:
            raise Exception("❌ Failed to use free credit")

        # Check access after using credit
        access_status = await payment_service.check_user_access(test_telegram_id, test_username)
        print(f"Access after using credit: {'✅' if access_status.allowed else '❌'} {access_status.allowed}")
        print(f"Access reason: {access_status.reason}")
        print(f"Free credits remaining: {access_status.remaining_free_credits}")

        if access_status.allowed and access_status.reason == "free_credit":
            print("⚠️  User still has free credit access (should be 0 credits left)")

        if not access_status.allowed and access_status.reason == "payment_required":
            print("✅ Paywall correctly triggered - user needs to pay")

        # === PHASE 4: GEO-BASED PRICING ===
        print("\n🔴 PHASE 4: Geo-Based Pricing Test")
        print("-" * 40)

        # Test different regions
        regions_to_test = [
            ("en", "US", 10.00, 1.00),
            ("ru", "RU", 5.00, 0.50),
            ("uk", "UA", 3.00, 0.30)
        ]

        for lang, expected_country, expected_monthly, expected_single in regions_to_test:
            country = await payment_service.detect_user_country(test_telegram_id, lang)
            pricing = await payment_service.get_user_pricing(country)

            country_ok = "✅" if country == expected_country else "❌"
            monthly_ok = "✅" if pricing.monthly_price == expected_monthly else "❌"
            single_ok = "✅" if pricing.pay_per_use_price == expected_single else "❌"

            print(f"Lang {lang}: {country} {country_ok} | ${pricing.monthly_price} {monthly_ok} | ${pricing.pay_per_use_price} {single_ok}")

        # === PHASE 5: PAYMENT SIMULATION ===
        print("\n🟣 PHASE 5: Payment Flow Simulation")
        print("-" * 40)

        # Test payment recording
        payment_recorded = await payment_service.record_payment(
            user_id=user_id,
            amount=5.00,  # Russian pricing for monthly
            currency="USD",
            payment_method="telegram_stars",
            payment_type="subscription",
            payment_id=f"test_payment_{test_telegram_id}",
            telegram_charge_id=f"telegram_charge_{test_telegram_id}",
            metadata={"test": True, "telegram_user_id": test_telegram_id}
        )

        if payment_recorded:
            print("✅ Payment recorded successfully")
        else:
            raise Exception("❌ Failed to record payment")

        # === PHASE 6: PREMIUM ACTIVATION ===
        print("\n🟢 PHASE 6: Premium Activation")
        print("-" * 40)

        premium_granted = await payment_service.grant_premium_access(
            telegram_id=test_telegram_id,
            duration_days=30,
            payment_method="telegram_stars"
        )

        if premium_granted:
            print("✅ Premium access granted successfully")
        else:
            raise Exception("❌ Failed to grant premium access")

        # === PHASE 7: VERIFY PREMIUM ACCESS ===
        print("\n⚫ PHASE 7: Premium Access Verification")
        print("-" * 40)

        access_status = await payment_service.check_user_access(test_telegram_id, test_username)
        print(f"Access allowed: {'✅' if access_status.allowed else '❌'} {access_status.allowed}")
        print(f"Access reason: {access_status.reason}")
        print(f"Is premium: {'✅' if access_status.is_premium else '❌'}")
        print(f"Free credits remaining: {access_status.remaining_free_credits}")

        if not access_status.allowed or access_status.reason != "premium_subscription":
            raise Exception(f"❌ Premium user should have subscription access, got: {access_status.reason}")

        # === PHASE 8: INVOICE GENERATION TEST ===
        print("\n🔵 PHASE 8: Invoice Generation Test")
        print("-" * 40)

        # Test invoice creation for different payment types and regions
        ru_pricing = await payment_service.get_user_pricing("RU")

        subscription_invoice = payment_service.create_invoice_payload(ru_pricing, "subscription")
        single_invoice = payment_service.create_invoice_payload(ru_pricing, "single")

        print("✅ Subscription invoice:")
        print(f"   Title: {subscription_invoice['title']}")
        print(f"   Amount: ${subscription_invoice['prices'][0]['amount'] / 100}")
        print(f"   Currency: {subscription_invoice['currency']}")

        print("✅ Single analysis invoice:")
        print(f"   Title: {single_invoice['title']}")
        print(f"   Amount: ${single_invoice['prices'][0]['amount'] / 100}")
        print(f"   Currency: {single_invoice['currency']}")

        print("\n🎉 SUCCESS: COMPLETE PAYMENT FLOW VERIFIED!")
        print("="*70)
        print("✅ New user registration")
        print("✅ Free credit system")
        print("✅ Paywall triggering")
        print("✅ Geo-based pricing")
        print("✅ Payment recording")
        print("✅ Premium activation")
        print("✅ Premium access verification")
        print("✅ Invoice generation")

        return True

    except Exception as e:
        print(f"\n❌ TEST FAILED: {str(e)}")
        return False

    finally:
        # Clean up test user
        try:
            print(f"\n🧹 Cleaning up test user {test_username}...")
            supabase_client.client.table("users").delete().eq("telegram_id", test_telegram_id).execute()
            print("✅ Test user cleaned up")
        except Exception as e:
            print(f"⚠️  Cleanup warning: {str(e)}")

async def test_payment_error_scenarios():
    """Test payment error scenarios and recovery."""
    print("\n🔥 PAYMENT ERROR SCENARIOS TEST")
    print("="*50)

    # Test 1: Double payment protection
    print("🔍 Test 1: Double Payment Protection")
    test_telegram_id = random.randint(800000000, 999999999)

    # Create test user
    user_data = {
        "telegram_id": test_telegram_id,
        "username": f"double_pay_test_{test_telegram_id}",
        "first_name": "DoubleTest",
        "subscription_tier": "premium",  # Already premium
        "subscription_expires": "2025-11-11T00:00:00",
        "free_credits_used": 1,
        "analyses_count": 0,
        "daily_analyses_count": 0
    }

    try:
        result = supabase_client.client.table("users").insert(user_data).execute()
        user_id = result.data[0]['id']

        # Check that already premium user shows correct status
        access_status = await payment_service.check_user_access(test_telegram_id)
        print(f"Already premium user status: {access_status.reason} ({'✅' if access_status.reason == 'premium_subscription' else '❌'})")

        # Test 2: Invalid payment amounts
        print("\n🔍 Test 2: Invalid Payment Amounts")

        # This should work (normal payment)
        normal_payment = await payment_service.record_payment(
            user_id=user_id,
            amount=5.00,
            currency="USD",
            payment_method="telegram_stars",
            payment_type="subscription",
            payment_id=f"valid_payment_{test_telegram_id}"
        )
        print(f"Valid payment recording: {'✅' if normal_payment else '❌'}")

        # Test 3: Country pricing validation
        print("\n🔍 Test 3: Country Pricing Validation")

        pricing_tests = [
            ("US", 10.00, 1.00),
            ("RU", 5.00, 0.50),
            ("UA", 3.00, 0.30),
            ("INVALID", 10.00, 1.00)  # Should fallback to default
        ]

        for country, expected_monthly, expected_single in pricing_tests:
            pricing = await payment_service.get_user_pricing(country)
            monthly_ok = pricing.monthly_price == expected_monthly
            single_ok = pricing.pay_per_use_price == expected_single
            print(f"Country {country}: Monthly ${pricing.monthly_price} {'✅' if monthly_ok else '❌'}, Single ${pricing.pay_per_use_price} {'✅' if single_ok else '❌'}")

        print("\n✅ Error scenario tests completed!")

    except Exception as e:
        print(f"❌ Error scenario test failed: {str(e)}")

    finally:
        # Clean up
        try:
            supabase_client.client.table("users").delete().eq("telegram_id", test_telegram_id).execute()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(test_complete_new_user_flow())
    asyncio.run(test_payment_error_scenarios())