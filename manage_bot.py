#!/usr/bin/env python3
"""
Bot management script for TheRedFlagApp.
Provides utilities for managing bot instances and resolving conflicts.
"""

import os
import sys
import subprocess
import signal
import time
import asyncio
import argparse
from pathlib import Path
from dotenv import load_dotenv
from telegram import Bot
from telegram.error import TelegramError

# Load environment variables
load_dotenv()

LOCK_FILE = "/tmp/theredflagapp_bot.lock"


def check_bot_status():
    """Check if the bot is currently running."""
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE, 'r') as f:
                pid = f.read().strip()
                # Check if process is actually running
                os.kill(int(pid), 0)
                return True, pid
        except (ProcessLookupError, ValueError):
            # PID in lock file but process not running
            print("⚠️  Stale lock file found (process not running)")
            return False, None
        except Exception:
            return False, None
    return False, None


def stop_bot():
    """Stop the running bot instance."""
    is_running, pid = check_bot_status()
    
    if not is_running:
        print("ℹ️  Bot is not currently running")
        return True
    
    print(f"🛑 Stopping bot (PID: {pid})...")
    
    try:
        # Send SIGTERM for graceful shutdown
        os.kill(int(pid), signal.SIGTERM)
        
        # Wait for process to terminate
        for i in range(10):
            time.sleep(1)
            try:
                os.kill(int(pid), 0)  # Check if still running
            except ProcessLookupError:
                # Process terminated
                break
        else:
            # Force kill if still running
            print("⚠️  Bot didn't stop gracefully, forcing...")
            os.kill(int(pid), signal.SIGKILL)
            time.sleep(1)
        
        # Remove lock file
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
        
        print("✅ Bot stopped successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error stopping bot: {e}")
        return False


def start_bot(background=True):
    """Start the bot."""
    is_running, pid = check_bot_status()
    
    if is_running:
        print(f"⚠️  Bot is already running (PID: {pid})")
        return False
    
    # Clean up stale lock file if exists
    if os.path.exists(LOCK_FILE):
        os.remove(LOCK_FILE)
    
    print("🚀 Starting bot...")
    
    if background:
        # Start in background
        process = subprocess.Popen(
            [sys.executable, "-m", "bot.main"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )
        
        # Wait a moment to check if it started successfully
        time.sleep(3)
        
        is_running, pid = check_bot_status()
        if is_running:
            print(f"✅ Bot started successfully (PID: {pid})")
            return True
        else:
            print("❌ Bot failed to start. Check logs for details.")
            return False
    else:
        # Run in foreground
        subprocess.run([sys.executable, "-m", "bot.main"])
        return True


def restart_bot():
    """Restart the bot."""
    print("🔄 Restarting bot...")
    
    if stop_bot():
        time.sleep(2)  # Wait a moment before restarting
        return start_bot()
    
    return False


async def clear_telegram_state():
    """Clear Telegram webhook and pending updates."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("❌ Error: TELEGRAM_BOT_TOKEN not found")
        return False
    
    bot = Bot(token=token)
    
    try:
        print("🔄 Clearing Telegram state...")
        
        # Stop any running bot first
        stop_bot()
        time.sleep(2)
        
        # Delete webhook
        await bot.delete_webhook(drop_pending_updates=True)
        print("✅ Webhook cleared")
        
        # Try to clear pending updates
        try:
            updates = await bot.get_updates(timeout=1, limit=1)
            if updates:
                last_id = updates[-1].update_id
                await bot.get_updates(offset=last_id + 1, timeout=1)
                print("✅ Pending updates cleared")
        except TelegramError as e:
            if "Conflict" in str(e):
                print("⚠️  Another instance may still be running elsewhere")
            else:
                print(f"⚠️  Could not clear updates: {e}")
        
        await bot.shutdown()
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        await bot.shutdown()
        return False


def show_status():
    """Show bot status."""
    is_running, pid = check_bot_status()
    
    print("\n📊 Bot Status")
    print("=" * 40)
    
    if is_running:
        print(f"✅ Status: RUNNING")
        print(f"📝 PID: {pid}")
        print(f"🔒 Lock file: {LOCK_FILE}")
    else:
        print("⭕ Status: STOPPED")
    
    # Check environment
    print("\n🔧 Environment")
    print("=" * 40)
    print(f"📁 Working directory: {os.getcwd()}")
    print(f"🐍 Python: {sys.executable}")
    print(f"🤖 Bot token: {'✅ Configured' if os.getenv('TELEGRAM_BOT_TOKEN') else '❌ Not configured'}")
    print(f"🔑 OpenAI key: {'✅ Configured' if os.getenv('OPENAI_API_KEY') else '❌ Not configured'}")
    print(f"🗄️ Database: {'✅ Configured' if os.getenv('DATABASE_URL') else '❌ Not configured'}")


def main():
    """Main entry point for the management script."""
    parser = argparse.ArgumentParser(description="Manage TheRedFlagApp bot")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    subparsers.add_parser("start", help="Start the bot")
    subparsers.add_parser("stop", help="Stop the bot")
    subparsers.add_parser("restart", help="Restart the bot")
    subparsers.add_parser("status", help="Show bot status")
    subparsers.add_parser("clear", help="Clear Telegram state and conflicts")
    subparsers.add_parser("run", help="Run bot in foreground")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    if args.command == "start":
        success = start_bot()
        sys.exit(0 if success else 1)
    
    elif args.command == "stop":
        success = stop_bot()
        sys.exit(0 if success else 1)
    
    elif args.command == "restart":
        success = restart_bot()
        sys.exit(0 if success else 1)
    
    elif args.command == "status":
        show_status()
        sys.exit(0)
    
    elif args.command == "clear":
        success = asyncio.run(clear_telegram_state())
        sys.exit(0 if success else 1)
    
    elif args.command == "run":
        success = start_bot(background=False)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()