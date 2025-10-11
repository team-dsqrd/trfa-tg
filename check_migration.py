#!/usr/bin/env python3
"""
Quick script to check geo-pricing migration status.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'bot'))

from bot.database.supabase_client import supabase_client

def check_migration_status():
    """Check if geo-pricing migration has been applied."""
    print("🔍 Checking geo-pricing migration status...\n")

    # Check if pricing_tiers table exists
    required_tables = ['pricing_tiers', 'whitelist_users', 'payments', 'shared_analyses']

    for table in required_tables:
        try:
            result = supabase_client.client.table(table).select("*").limit(1).execute()
            print(f"✅ {table} table exists")
        except Exception as e:
            print(f"❌ {table} table missing: {str(e)}")

    print()

    # Check pricing data if pricing_tiers exists
    try:
        pricing_result = supabase_client.client.table('pricing_tiers').select("country_code, monthly_price, pay_per_use_price").execute()

        if pricing_result.data:
            print("💰 Current Pricing Configuration:")
            for row in pricing_result.data:
                country = row['country_code']
                monthly = row['monthly_price']
                pay_per_use = row['pay_per_use_price']
                print(f"   {country}: ${monthly}/month, ${pay_per_use}/use")
        else:
            print("⚠️  pricing_tiers table exists but is empty")

    except Exception as e:
        print(f"❌ Cannot read pricing_tiers: {str(e)}")

    print()

    # Check if users table has new columns
    try:
        user_result = supabase_client.client.table('users').select("country_code, free_credits_used, payment_method").limit(1).execute()
        print("✅ Users table has geo-pricing columns")
    except Exception as e:
        print(f"❌ Users table missing geo-pricing columns: {str(e)}")

    print()

    # Check whitelist users
    try:
        whitelist_result = supabase_client.client.table('whitelist_users').select("username").execute()
        if whitelist_result.data:
            print("👑 Whitelisted Users:")
            for row in whitelist_result.data:
                print(f"   - {row['username']}")
        else:
            print("⚠️  No whitelisted users found")
    except Exception as e:
        print(f"❌ Cannot read whitelist_users: {str(e)}")

if __name__ == "__main__":
    check_migration_status()