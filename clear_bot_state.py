#!/usr/bin/env python3
"""
Script to clear Telegram bot state and reset polling.
This helps resolve conflicts when multiple instances are running.
"""

import asyncio
import os
from dotenv import load_dotenv
from telegram import Bot

# Load environment variables
load_dotenv()

async def clear_bot_state():
    """Clear webhook and pending updates for the bot."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("❌ Error: TELEGRAM_BOT_TOKEN not found in environment")
        return False
    
    bot = Bot(token=token)
    
    try:
        # Delete any existing webhook
        print("🔄 Deleting webhook...")
        await bot.delete_webhook(drop_pending_updates=True)
        print("✅ Webhook deleted successfully")
        
        # Get bot info to verify it's working
        print("🔄 Verifying bot connection...")
        bot_info = await bot.get_me()
        print(f"✅ Bot connected: @{bot_info.username}")
        
        # Clear any pending updates by getting them once
        print("🔄 Clearing pending updates...")
        updates = await bot.get_updates(timeout=1)
        if updates:
            # Get the last update ID and acknowledge all up to that point
            last_update_id = updates[-1].update_id
            await bot.get_updates(offset=last_update_id + 1, timeout=1)
            print(f"✅ Cleared {len(updates)} pending updates")
        else:
            print("✅ No pending updates to clear")
        
        print("\n🎉 Bot state cleared successfully!")
        print("You can now start a single instance of the bot.")
        return True
        
    except Exception as e:
        print(f"❌ Error clearing bot state: {e}")
        return False
    finally:
        await bot.shutdown()

if __name__ == "__main__":
    success = asyncio.run(clear_bot_state())
    exit(0 if success else 1)