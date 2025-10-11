#!/usr/bin/env python3
"""
Test script to verify bot setup without Telegram connection.
"""

import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_setup():
    """Test various components of the bot setup."""
    
    print("🔍 Testing Bot Setup...")
    print("=" * 50)
    
    # 1. Test environment variables
    print("\n1. Environment Variables:")
    env_vars = {
        "TELEGRAM_BOT_TOKEN": os.getenv("TELEGRAM_BOT_TOKEN", "").startswith("your_") == False,
        "OPENAI_API_KEY": bool(os.getenv("OPENAI_API_KEY")) and os.getenv("OPENAI_API_KEY").startswith("sk-"),
        "SUPABASE_URL": bool(os.getenv("SUPABASE_URL")),
        "SUPABASE_KEY": bool(os.getenv("SUPABASE_KEY")),
        "DATABASE_URL": bool(os.getenv("DATABASE_URL")),
    }
    
    for var, status in env_vars.items():
        icon = "✅" if status else "❌"
        print(f"  {icon} {var}: {'Set' if status else 'Missing or Invalid'}")
    
    # 2. Test imports
    print("\n2. Python Imports:")
    imports_ok = True
    try:
        import telegram
        print("  ✅ python-telegram-bot")
    except ImportError:
        print("  ❌ python-telegram-bot")
        imports_ok = False
    
    try:
        import openai
        print("  ✅ openai")
    except ImportError:
        print("  ❌ openai")
        imports_ok = False
    
    try:
        import supabase
        print("  ✅ supabase")
    except ImportError:
        print("  ❌ supabase")
        imports_ok = False
    
    try:
        import redis
        print("  ✅ redis")
    except ImportError:
        print("  ❌ redis")
        imports_ok = False
    
    try:
        import structlog
        print("  ✅ structlog")
    except ImportError:
        print("  ❌ structlog")
        imports_ok = False
    
    # 3. Test Supabase connection
    print("\n3. Database Connection:")
    try:
        from bot.database.supabase_client import supabase_client
        # Try a simple operation
        result = supabase_client.client.table('users').select("*").limit(1).execute()
        print("  ✅ Supabase connection successful")
    except Exception as e:
        print(f"  ❌ Supabase connection failed: {str(e)[:50]}...")
    
    # 4. Test Redis connection
    print("\n4. Redis Connection:")
    try:
        from bot.utils.rate_limiter import RateLimiter
        limiter = RateLimiter()
        # Try a simple operation
        can_proceed = await limiter.check_rate_limit(123456)
        print("  ✅ Redis connection successful")
    except Exception as e:
        print(f"  ⚠️  Redis connection failed (optional): {str(e)[:50]}...")
    
    # 5. Test system prompt
    print("\n5. System Prompt:")
    bot_md_path = Path("bot.md")
    if bot_md_path.exists():
        print(f"  ✅ bot.md exists ({bot_md_path.stat().st_size} bytes)")
    else:
        print("  ❌ bot.md not found")
    
    # 6. Test OpenAI API (if key is valid)
    print("\n6. OpenAI API:")
    if env_vars["OPENAI_API_KEY"]:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            # Just test client creation, not actual API call to save credits
            print("  ✅ OpenAI client initialized")
        except Exception as e:
            print(f"  ❌ OpenAI initialization failed: {str(e)[:50]}...")
    else:
        print("  ⚠️  Skipping - No valid API key")
    
    print("\n" + "=" * 50)
    
    # Final recommendations
    if not env_vars["TELEGRAM_BOT_TOKEN"]:
        print("\n📝 TO GET A TELEGRAM BOT TOKEN:")
        print("1. Open Telegram and search for @BotFather")
        print("2. Send /newbot command")
        print("3. Choose a name for your bot")
        print("4. Choose a username (must end with 'bot')")
        print("5. Copy the token and add to .env file:")
        print("   TELEGRAM_BOT_TOKEN=YOUR_TOKEN_HERE")
        print("\n6. Then run: python3 -m bot.main")
    else:
        print("\n✅ Setup looks good! Run: python3 -m bot.main")

if __name__ == "__main__":
    asyncio.run(test_setup())