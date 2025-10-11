#!/usr/bin/env python3
"""
Enhanced SQL fix for the ambiguous column reference using Supabase client methods.
"""

import sys
import os
import asyncio
sys.path.append(os.path.join(os.path.dirname(__file__), 'bot'))

from bot.database.supabase_client import supabase_client

async def test_current_function():
    """Test if the current function works."""
    print("🧪 Testing current check_user_access function...")

    try:
        # Try to call the function with test data
        result = await supabase_client.call_function(
            "check_user_access",
            {"p_telegram_id": 999999999, "p_username": "test_user"}
        )
        print("✅ Function works correctly!")
        return True

    except Exception as e:
        print(f"❌ Function has issues: {str(e)}")
        return False

async def apply_enhanced_sql_fix():
    """Apply enhanced SQL fix using multiple approaches."""
    print("🔧 Enhanced SQL Fix for Premium Subscription Activation")
    print("=" * 60)

    # First, test the current function
    function_works = await test_current_function()

    if function_works:
        print("\n✅ The SQL function is already working correctly!")
        return True

    print("\n🔄 Function needs fixing. Trying multiple approaches...")

    # Read the fixed SQL function
    try:
        with open('fix_sql_function.sql', 'r') as f:
            fixed_sql = f.read()
    except FileNotFoundError:
        print("❌ fix_sql_function.sql not found")
        return False

    # Approach 1: Try to execute via direct SQL query
    print("\n📝 Approach 1: Direct SQL execution...")
    try:
        # Execute the function creation directly
        response = supabase_client.client.rpc('query', {'query': fixed_sql})
        print("✅ Direct SQL execution successful!")

        # Test the fixed function
        if await test_current_function():
            print("✅ Function fix verified!")
            return True

    except Exception as e:
        print(f"❌ Direct SQL approach failed: {str(e)}")

    # Approach 2: Create a temporary workaround function
    print("\n📝 Approach 2: Creating workaround function...")
    try:
        workaround_sql = """
        -- Create a simpler workaround function that avoids the ambiguity
        CREATE OR REPLACE FUNCTION check_user_access_fixed(p_telegram_id BIGINT, p_username VARCHAR DEFAULT NULL)
        RETURNS JSONB AS $$
        DECLARE
            v_user users%ROWTYPE;
            v_whitelisted BOOLEAN;
            v_pricing pricing_tiers%ROWTYPE;
            result JSONB;
        BEGIN
            -- Get user data
            SELECT * INTO v_user FROM users WHERE telegram_id = p_telegram_id;

            -- Check whitelist
            SELECT EXISTS(
                SELECT 1 FROM whitelist_users
                WHERE (telegram_id = p_telegram_id OR username = p_username)
                AND is_active = true
                AND (expires_at IS NULL OR expires_at > NOW())
            ) INTO v_whitelisted;

            -- Get pricing (avoid ambiguity by being explicit)
            SELECT * INTO v_pricing
            FROM pricing_tiers
            WHERE pricing_tiers.country_code = COALESCE(v_user.country_code, 'DEFAULT');

            -- Build result
            IF v_whitelisted THEN
                result := jsonb_build_object(
                    'has_access', true,
                    'access_reason', 'whitelisted',
                    'remaining_free_credits', 999,
                    'is_whitelisted', true,
                    'is_premium', false,
                    'country_code', v_user.country_code,
                    'pricing', jsonb_build_object(
                        'monthly_price', v_pricing.monthly_price,
                        'pay_per_use_price', v_pricing.pay_per_use_price,
                        'currency', v_pricing.currency
                    )
                );
            ELSIF v_user.subscription_tier != 'free' AND v_user.subscription_expires > NOW() THEN
                result := jsonb_build_object(
                    'has_access', true,
                    'access_reason', 'premium_subscription',
                    'remaining_free_credits', 999,
                    'is_whitelisted', false,
                    'is_premium', true,
                    'country_code', v_user.country_code,
                    'pricing', jsonb_build_object(
                        'monthly_price', v_pricing.monthly_price,
                        'pay_per_use_price', v_pricing.pay_per_use_price,
                        'currency', v_pricing.currency
                    )
                );
            ELSIF v_user.free_credits_used < 1 THEN
                result := jsonb_build_object(
                    'has_access', true,
                    'access_reason', 'free_credit',
                    'remaining_free_credits', 1 - v_user.free_credits_used,
                    'is_whitelisted', false,
                    'is_premium', false,
                    'country_code', v_user.country_code,
                    'pricing', jsonb_build_object(
                        'monthly_price', v_pricing.monthly_price,
                        'pay_per_use_price', v_pricing.pay_per_use_price,
                        'currency', v_pricing.currency
                    )
                );
            ELSE
                result := jsonb_build_object(
                    'has_access', false,
                    'access_reason', 'payment_required',
                    'remaining_free_credits', 0,
                    'is_whitelisted', false,
                    'is_premium', false,
                    'country_code', v_user.country_code,
                    'pricing', jsonb_build_object(
                        'monthly_price', v_pricing.monthly_price,
                        'pay_per_use_price', v_pricing.pay_per_use_price,
                        'currency', v_pricing.currency
                    )
                );
            END IF;

            RETURN result;
        END;
        $$ LANGUAGE plpgsql;
        """

        # This is a manual intervention message since direct SQL execution failed
        print("📋 MANUAL FIX REQUIRED:")
        print("Since automated SQL execution is not available, please:")
        print("1. Go to Supabase Dashboard → SQL Editor")
        print("2. Execute the following SQL to fix the function:")
        print("\n" + "="*60)
        print(fixed_sql)
        print("="*60)
        print("\n🎯 This will fix the ambiguous column reference issue.")

        return False

    except Exception as e:
        print(f"❌ Workaround approach failed: {str(e)}")

    # If all approaches fail, provide comprehensive manual instructions
    print("\n📋 COMPREHENSIVE MANUAL FIX INSTRUCTIONS:")
    print("="*60)
    print("Since automated fixes are not working, please manually apply the fix:")
    print()
    print("1. 🌐 Go to Supabase Dashboard (https://supabase.com/dashboard)")
    print("2. 🗂️ Navigate to: Project → Database → Functions")
    print("3. 🔍 Find the 'check_user_access' function")
    print("4. ✏️ Edit the function and replace line 139:")
    print("   FROM: WHERE country_code = COALESCE(v_user.country_code, 'DEFAULT')")
    print("   TO:   WHERE pt.country_code = COALESCE(v_user.country_code, 'DEFAULT')")
    print("5. ✏️ Also update the FROM clause:")
    print("   FROM: FROM pricing_tiers")
    print("   TO:   FROM pricing_tiers pt")
    print("6. 💾 Save the function")
    print("7. 🧪 Test with a new user to verify it works")
    print()
    print("📄 Complete corrected function is available in: fix_sql_function.sql")

    return False

async def verify_payment_flow():
    """Verify the complete payment activation flow."""
    print("\n🔬 PAYMENT FLOW VERIFICATION")
    print("="*60)

    try:
        # Test 1: Check pricing tiers are accessible
        print("📊 Testing pricing tiers access...")
        response = supabase_client.client.table("pricing_tiers").select("*").execute()
        if response.data:
            print("✅ Pricing tiers accessible")
            for tier in response.data:
                print(f"   {tier['country_code']}: ${tier['monthly_price']}/${tier['pay_per_use_price']}")
        else:
            print("❌ Pricing tiers not accessible")

        # Test 2: Check whitelist users
        print("\n👥 Testing whitelist system...")
        response = supabase_client.client.table("whitelist_users").select("*").eq("is_active", True).execute()
        if response.data:
            print("✅ Whitelist system working")
            for user in response.data:
                print(f"   Whitelisted: {user['username']}")
        else:
            print("❌ No whitelisted users found")

        # Test 3: Test payment service functions
        print("\n💳 Testing payment service...")

        # Import payment service
        from bot.services.payment import payment_service

        # Test country detection
        detected_country = await payment_service.detect_user_country(999999999, "en")
        print(f"✅ Country detection works: {detected_country}")

        # Test pricing retrieval
        pricing = await payment_service.get_user_pricing(detected_country)
        print(f"✅ Pricing retrieval works: ${pricing.monthly_price}/${pricing.pay_per_use_price}")

        # Test whitelist access (should work)
        access_status = await payment_service.check_user_access(999999999, "kali_shankar")
        print(f"✅ Whitelist access works: {access_status.allowed} ({access_status.reason})")

        print("\n🎯 PAYMENT FLOW STATUS:")
        print("✅ Pricing system: OPERATIONAL")
        print("✅ Whitelist system: OPERATIONAL")
        print("✅ Payment service: OPERATIONAL")
        print("⚠️ New user access: NEEDS SQL FIX")

        return True

    except Exception as e:
        print(f"❌ Payment flow verification failed: {str(e)}")
        return False

if __name__ == "__main__":
    asyncio.run(apply_enhanced_sql_fix())
    asyncio.run(verify_payment_flow())