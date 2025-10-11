#!/usr/bin/env python3
"""
Test country detection for geo-based pricing.
"""

import sys
import os
import asyncio
import random
sys.path.append(os.path.join(os.path.dirname(__file__), 'bot'))

from bot.services.payment import payment_service

async def test_country_detection():
    """Test country detection with force_redetect to ensure proper language mapping."""
    print("🌍 COUNTRY DETECTION TEST")
    print("="*40)

    test_cases = [
        ("en", "US", "English → United States"),
        ("ru", "RU", "Russian → Russia"),
        ("uk", "UA", "Ukrainian → Ukraine"),
        ("be", "UA", "Belarusian → Ukraine"),
        ("kk", "RU", "Kazakh → Russia"),
        ("de", "US", "German → United States (default)"),
        ("fr", "US", "French → United States (default)"),
        ("es", "US", "Spanish → United States (default)"),
        ("xyz", "US", "Unknown → United States (fallback)"),
    ]

    for lang_code, expected_country, description in test_cases:
        test_telegram_id = random.randint(700000000, 799999999)

        # Test with force_redetect=True to ensure fresh detection
        detected_country = await payment_service.detect_user_country(
            test_telegram_id,
            lang_code,
            force_redetect=True
        )

        status = "✅" if detected_country == expected_country else "❌"
        print(f"{status} {description}: {detected_country}")

        if detected_country != expected_country:
            print(f"   Expected: {expected_country}, Got: {detected_country}")

    print("\n💰 PRICING VERIFICATION")
    print("="*40)

    pricing_tests = [
        ("RU", 5.00, 0.50, "Russia"),
        ("UA", 3.00, 0.30, "Ukraine"),
        ("US", 10.00, 1.00, "United States"),
    ]

    for country, expected_monthly, expected_single, name in pricing_tests:
        pricing = await payment_service.get_user_pricing(country)

        monthly_ok = pricing.monthly_price == expected_monthly
        single_ok = pricing.pay_per_use_price == expected_single

        monthly_status = "✅" if monthly_ok else "❌"
        single_status = "✅" if single_ok else "❌"

        print(f"{name} ({country}):")
        print(f"  Monthly: ${pricing.monthly_price} {monthly_status} (expected: ${expected_monthly})")
        print(f"  Single:  ${pricing.pay_per_use_price} {single_status} (expected: ${expected_single})")
        print(f"  Region:  {pricing.region_name}")

    print("\n🔗 END-TO-END LANGUAGE → COUNTRY → PRICING TEST")
    print("="*50)

    language_pricing_tests = [
        ("ru", "RU", 5.00, 0.50, "Russian user gets Russia pricing"),
        ("uk", "UA", 3.00, 0.30, "Ukrainian user gets Ukraine pricing"),
        ("en", "US", 10.00, 1.00, "English user gets US pricing"),
    ]

    for lang, expected_country, expected_monthly, expected_single, description in language_pricing_tests:
        test_telegram_id = random.randint(600000000, 699999999)

        # Step 1: Detect country from language
        detected_country = await payment_service.detect_user_country(
            test_telegram_id,
            lang,
            force_redetect=True
        )

        # Step 2: Get pricing for detected country
        pricing = await payment_service.get_user_pricing(detected_country)

        country_ok = detected_country == expected_country
        monthly_ok = pricing.monthly_price == expected_monthly
        single_ok = pricing.pay_per_use_price == expected_single

        overall_status = "✅" if country_ok and monthly_ok and single_ok else "❌"

        print(f"{overall_status} {description}")
        print(f"   Language: {lang} → Country: {detected_country} → Monthly: ${pricing.monthly_price}, Single: ${pricing.pay_per_use_price}")

    print("\n🎯 Country detection and pricing integration test completed!")

if __name__ == "__main__":
    asyncio.run(test_country_detection())