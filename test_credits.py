#!/usr/bin/env python3
"""
Test script for 1 free credit limitation system.
"""

import sys
import os
import asyncio
sys.path.append(os.path.join(os.path.dirname(__file__), 'bot'))

from bot.services.payment import payment_service
from bot.database.supabase_client import supabase_client

async def test_free_credit_system():
    """Test the 1 free credit limitation system."""
    print("🧪 Testing 1 Free Credit Limitation System\n")

    # Test scenarios
    test_cases = [
        {"name": "New User Test", "telegram_id": 999999999, "username": "test_new_user"},
        {"name": "Used Credit Test", "telegram_id": 999999998, "username": "test_used_credit"},
        {"name": "Whitelisted User Test", "telegram_id": 999999997, "username": "kali_shankar"}
    ]

    for test_case in test_cases:
        print(f"🔍 {test_case['name']}")
        print(f"   Telegram ID: {test_case['telegram_id']}")
        print(f"   Username: {test_case['username']}")

        try:
            # Check initial access
            access_status = await payment_service.check_user_access(
                test_case['telegram_id'],
                test_case['username']
            )

            print(f"   Initial Access: {'✅' if access_status.allowed else '❌'}")
            print(f"   Reason: {access_status.reason}")
            print(f"   Free Credits Remaining: {access_status.remaining_free_credits}")
            print(f"   Is Whitelisted: {'✅' if access_status.is_whitelisted else '❌'}")
            print(f"   Is Premium: {'✅' if access_status.is_premium else '❌'}")

            # If user has free credit and is not whitelisted, try using it
            if (access_status.reason == "free_credit" and
                not access_status.is_whitelisted and
                access_status.remaining_free_credits > 0):

                print(f"   🔄 Attempting to use free credit...")
                credit_used = await payment_service.use_free_credit(test_case['telegram_id'])
                print(f"   Credit Used: {'✅' if credit_used else '❌'}")

                # Check access again after using credit
                new_access = await payment_service.check_user_access(
                    test_case['telegram_id'],
                    test_case['username']
                )
                print(f"   Access After Credit Use: {'✅' if new_access.allowed else '❌'}")
                print(f"   New Reason: {new_access.reason}")
                print(f"   Remaining Credits: {new_access.remaining_free_credits}")

        except Exception as e:
            print(f"   ❌ Error: {str(e)}")

        print()

    # Test geo-based pricing
    print("🌍 Testing Geo-Based Pricing")
    test_countries = ["US", "RU", "UA", "DEFAULT"]

    for country in test_countries:
        try:
            pricing = await payment_service.get_user_pricing(country)
            print(f"   {country}: ${pricing.monthly_price}/month, ${pricing.pay_per_use_price}/use ({pricing.region_name})")
        except Exception as e:
            print(f"   {country}: ❌ Error - {str(e)}")

    print()

    # Test country detection
    print("🗺️ Testing Country Detection")
    test_languages = [
        {"lang": "ru", "expected": "RU"},
        {"lang": "uk", "expected": "UA"},
        {"lang": "en", "expected": "US"},
        {"lang": "fr", "expected": "US"}  # Should default to US
    ]

    for test in test_languages:
        try:
            detected = await payment_service.detect_user_country(
                telegram_id=999999990,  # Test user
                language_code=test["lang"]
            )
            status = "✅" if detected == test["expected"] else "❌"
            print(f"   {test['lang']} → {detected} {status} (expected: {test['expected']})")
        except Exception as e:
            print(f"   {test['lang']}: ❌ Error - {str(e)}")

if __name__ == "__main__":
    asyncio.run(test_free_credit_system())