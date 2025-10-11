#!/usr/bin/env python3
"""
Apply SQL fix for the ambiguous column reference.
"""

import sys
import os
import asyncio
sys.path.append(os.path.join(os.path.dirname(__file__), 'bot'))

from bot.database.supabase_client import supabase_client

async def apply_sql_fix():
    """Apply the SQL fix to the database."""
    print("🔧 Applying SQL fix for ambiguous column reference...")

    # Read the SQL fix
    with open('fix_sql_function.sql', 'r') as f:
        sql_fix = f.read()

    try:
        # Execute the SQL fix using Supabase RPC
        result = supabase_client.client.rpc('exec', {'sql': sql_fix}).execute()
        print("✅ SQL fix applied successfully")
        return True

    except Exception as e:
        print(f"❌ Error applying SQL fix: {str(e)}")

        # Try alternative approach using direct SQL execution
        try:
            print("🔄 Trying alternative approach...")

            # Since we can't execute DDL via RPC, let's just note what needs to be done
            print("📝 Manual fix required:")
            print("   The SQL function needs to be updated in Supabase dashboard:")
            print("   1. Go to Supabase dashboard → Database → Functions")
            print("   2. Find 'check_user_access' function")
            print("   3. Replace line 'WHERE country_code = ...' with 'WHERE pt.country_code = ...'")
            print("   4. Add table alias 'pt' to pricing_tiers table")

            return False

        except Exception as e2:
            print(f"❌ Alternative approach also failed: {str(e2)}")
            return False

if __name__ == "__main__":
    asyncio.run(apply_sql_fix())