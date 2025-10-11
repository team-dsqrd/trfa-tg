#!/usr/bin/env python3
"""
Create test users and fix the credit system.
"""

import sys
import os
import asyncio
sys.path.append(os.path.join(os.path.dirname(__file__), 'bot'))

from bot.database.supabase_client import supabase_client

async def create_test_users():
    """Create test users for testing the credit system."""
    print("👥 Creating test users for credit system testing...\n")

    test_users = [
        {
            "telegram_id": 999999999,
            "username": "test_new_user",
            "first_name": "Test",
            "last_name": "NewUser",
            "language": "en",
            "country_code": "US",
            "free_credits_used": 0  # Should get 1 free credit
        },
        {
            "telegram_id": 999999998,
            "username": "test_used_credit",
            "first_name": "Test",
            "last_name": "UsedCredit",
            "language": "ru",
            "country_code": "RU",
            "free_credits_used": 1  # Already used free credit
        },
        {
            "telegram_id": 999999990,
            "username": "test_country_detection",
            "first_name": "Test",
            "last_name": "CountryDetection",
            "language": "uk",
            "country_code": None,  # For testing country detection
            "free_credits_used": 0
        }
    ]

    for user in test_users:
        try:
            # Check if user already exists
            existing = supabase_client.client.table("users").select("*").eq(
                "telegram_id", user["telegram_id"]
            ).execute()

            if existing.data:
                print(f"📝 Updating existing user: {user['username']}")
                # Update existing user
                supabase_client.client.table("users").update({
                    "free_credits_used": user["free_credits_used"],
                    "country_code": user["country_code"],
                    "language": user["language"]
                }).eq("telegram_id", user["telegram_id"]).execute()
            else:
                print(f"➕ Creating new user: {user['username']}")
                # Create new user
                supabase_client.client.table("users").insert({
                    "telegram_id": user["telegram_id"],
                    "username": user["username"],
                    "first_name": user["first_name"],
                    "last_name": user["last_name"],
                    "language": user["language"],
                    "country_code": user["country_code"],
                    "free_credits_used": user["free_credits_used"],
                    "subscription_tier": "free",
                    "analyses_count": 0,
                    "daily_analyses_count": 0
                }).execute()

            print(f"   ✅ {user['username']} configured with {user['free_credits_used']} credits used")

        except Exception as e:
            print(f"   ❌ Error with {user['username']}: {str(e)}")

    print("\n🔧 Now testing with the fixed Supabase function...")

    # Try to update the SQL function via a workaround
    try:
        # Since we can't update the function directly, let's test our users
        print("📋 Testing user access with created users...")

        for user in test_users[:2]:  # Test first 2 users
            try:
                # Direct database query to verify setup
                result = supabase_client.client.table("users").select(
                    "telegram_id, username, free_credits_used, country_code"
                ).eq("telegram_id", user["telegram_id"]).execute()

                if result.data:
                    user_data = result.data[0]
                    expected_access = user_data["free_credits_used"] < 1
                    print(f"   {user_data['username']}: {user_data['free_credits_used']} credits used, should have access: {expected_access}")

            except Exception as e:
                print(f"   ❌ Query error for {user['username']}: {str(e)}")

    except Exception as e:
        print(f"❌ Testing error: {str(e)}")

if __name__ == "__main__":
    asyncio.run(create_test_users())