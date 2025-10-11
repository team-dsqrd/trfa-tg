"""
Debug and diagnostic commands for testing bot components.
"""

import asyncio
import time
import traceback
from typing import Dict, Any
from telegram import Update
from telegram.ext import ContextTypes
import structlog
import numpy as np
from PIL import Image
import io

# Try to import MediaPipe for version checking
try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    mp = None

from bot.config import settings
from bot.analysis.image_validator import image_validator
from bot.analysis.gpt_analyzer import gpt_analyzer
from bot.database.memory_client import memory_client as supabase_client
from bot.utils.rate_limiter import RateLimiter

logger = structlog.get_logger()


async def debug_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Comprehensive debug command to test all bot components.
    Only available to admin users.
    """
    user = update.effective_user
    message = update.message

    # Check if user is admin (add your admin user IDs here)
    ADMIN_USER_IDS = [
        # Add your admin Telegram user IDs here
        # Example: 123456789
    ]

    # Allow if no admin IDs are configured (development mode)
    if ADMIN_USER_IDS and user.id not in ADMIN_USER_IDS:
        await message.reply_text("⚠️ This command is only available to administrators.")
        return

    await message.reply_text("🔍 Running diagnostic tests...")

    # Run all diagnostic tests
    results = await run_full_diagnostics(user.id)

    # Format and send results
    report = format_diagnostic_report(results)

    # Split message if too long
    if len(report) > 4000:
        # Send in chunks
        for i in range(0, len(report), 4000):
            await message.reply_text(report[i:i+4000], parse_mode='Markdown')
    else:
        await message.reply_text(report, parse_mode='Markdown')


async def test_component_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Test a specific component.
    Usage: /test_component <component_name>
    """
    user = update.effective_user
    message = update.message

    # Parse component name
    if not context.args:
        await message.reply_text(
            "Usage: /test\\_component <component>\n\n"
            "Available components:\n"
            "• `openai` - Test OpenAI API\n"
            "• `database` - Test database connection\n"
            "• `redis` - Test Redis connection\n"
            "• `face` - Test face detection\n"
            "• `image` - Test image processing",
            parse_mode='Markdown'
        )
        return

    component = context.args[0].lower()

    await message.reply_text(f"Testing {component}...")

    # Run specific test
    if component == "openai":
        result = await test_openai_api()
    elif component == "database":
        result = await test_database()
    elif component == "redis":
        result = await test_redis()
    elif component == "face":
        result = await test_face_detection()
    elif component == "image":
        result = await test_image_processing()
    else:
        await message.reply_text(f"❌ Unknown component: {component}")
        return

    # Send result
    await message.reply_text(format_test_result(component, result), parse_mode='Markdown')


async def run_full_diagnostics(user_id: int) -> Dict[str, Any]:
    """
    Run comprehensive diagnostics on all bot components.
    """
    results = {}
    start_time = time.time()

    # Test 1: Configuration
    results['configuration'] = await test_configuration()

    # Test 2: OpenAI API
    results['openai_api'] = await test_openai_api()

    # Test 3: Database
    results['database'] = await test_database()

    # Test 4: Redis
    results['redis'] = await test_redis()

    # Test 5: Face Detection
    results['face_detection'] = await test_face_detection()

    # Test 6: Image Processing Pipeline
    results['image_processing'] = await test_image_processing()

    # Test 7: Rate Limiting
    results['rate_limiting'] = await test_rate_limiting()

    # Test 8: System Resources
    results['system_resources'] = test_system_resources()

    results['total_time'] = time.time() - start_time
    results['timestamp'] = time.time()

    return results


async def test_configuration() -> Dict[str, Any]:
    """Test configuration and environment variables."""
    result = {
        'status': 'passed',
        'checks': {},
        'errors': []
    }

    try:
        # Check critical environment variables
        critical_vars = {
            'TELEGRAM_BOT_TOKEN': bool(settings.telegram_bot_token),
            'OPENAI_API_KEY': bool(settings.openai_api_key) and settings.openai_api_key.startswith('sk-'),
            'SUPABASE_URL': bool(settings.supabase_url),
            'SUPABASE_KEY': bool(settings.supabase_key),
            'DATABASE_URL': bool(settings.database_url),
        }

        for var, is_set in critical_vars.items():
            result['checks'][var] = 'configured' if is_set else 'missing'
            if not is_set:
                result['status'] = 'failed'
                result['errors'].append(f"{var} is not configured")

        # Check optional configurations
        optional_vars = {
            'REDIS_URL': settings.redis_url,
            'SENTRY_DSN': settings.sentry_dsn,
            'WEBHOOK_URL': settings.webhook_url,
        }

        for var, value in optional_vars.items():
            result['checks'][var] = 'configured' if value else 'not set (optional)'

        # Check settings
        result['checks']['environment'] = settings.environment
        result['checks']['debug_mode'] = settings.debug
        result['checks']['model'] = settings.openai_model

    except Exception as e:
        result['status'] = 'failed'
        result['errors'].append(str(e))

    return result


async def test_openai_api() -> Dict[str, Any]:
    """Test OpenAI API connectivity and configuration."""
    result = {
        'status': 'passed',
        'response_time': None,
        'model': settings.openai_model,
        'errors': []
    }

    try:
        start = time.time()

        # Test API key validity
        is_valid = await gpt_analyzer.validate_api_key()

        result['response_time'] = time.time() - start
        result['api_key_valid'] = is_valid

        if not is_valid:
            result['status'] = 'failed'
            result['errors'].append("API key validation failed")

        # Test simple completion
        if is_valid:
            start = time.time()
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=settings.openai_api_key)

            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",  # Use cheaper model for testing
                messages=[{"role": "user", "content": "Say 'test successful'"}],
                max_tokens=10
            )

            result['test_response'] = response.choices[0].message.content
            result['completion_time'] = time.time() - start

    except Exception as e:
        result['status'] = 'failed'
        result['errors'].append(str(e))
        result['traceback'] = traceback.format_exc()

    return result


async def test_database() -> Dict[str, Any]:
    """Test database connectivity."""
    result = {
        'status': 'passed',
        'response_time': None,
        'errors': []
    }

    try:
        start = time.time()

        # Try a simple query
        response = supabase_client.client.table('users').select("*").limit(1).execute()

        result['response_time'] = time.time() - start
        result['connection'] = 'successful'
        result['tables_accessible'] = True

    except Exception as e:
        result['status'] = 'failed'
        result['errors'].append(str(e))
        result['connection'] = 'failed'

    return result


async def test_redis() -> Dict[str, Any]:
    """Test Redis connectivity."""
    result = {
        'status': 'passed',
        'response_time': None,
        'errors': []
    }

    try:
        rate_limiter = RateLimiter()
        start = time.time()

        # Test basic Redis operation
        test_key = f"test_{int(time.time())}"
        can_proceed = await rate_limiter.check_rate_limit(test_key)

        result['response_time'] = time.time() - start
        result['connection'] = 'successful'
        result['operation_result'] = can_proceed

    except Exception as e:
        result['status'] = 'warning'  # Redis is optional
        result['errors'].append(str(e))
        result['connection'] = 'failed (optional component)'

    return result


async def test_face_detection() -> Dict[str, Any]:
    """Test face detection capability."""
    result = {
        'status': 'passed',
        'errors': [],
        'method': 'unknown'
    }

    if MEDIAPIPE_AVAILABLE:
        result['mediapipe_version'] = mp.__version__
        result['mediapipe_available'] = True
    else:
        result['mediapipe_available'] = False
        result['note'] = 'MediaPipe not available, using fallback detection'

    try:
        # Check detection method
        detection_method = getattr(image_validator, 'detection_method', 'unknown')
        result['method'] = detection_method

        if detection_method == "mediapipe":
            if hasattr(image_validator, 'face_detection') and image_validator.face_detection is not None:
                result['face_detection'] = 'MediaPipe initialized'
            else:
                result['status'] = 'failed'
                result['errors'].append("MediaPipe face detection not properly initialized")
        elif detection_method == "pil":
            result['face_detection'] = 'PIL fallback mode'
        else:
            result['status'] = 'failed'
            result['errors'].append(f"Unknown detection method: {detection_method}")

        # Test with a simple generated image
        # Create a blank test image (RGB format)
        test_image = np.ones((100, 100, 3), dtype=np.uint8) * 255
        faces = image_validator._detect_faces(test_image)
        result['test_detection'] = f"Detected {len(faces)} faces in test image using {detection_method}"

    except Exception as e:
        result['status'] = 'failed'
        result['errors'].append(str(e))

    return result


async def test_image_processing() -> Dict[str, Any]:
    """Test the full image processing pipeline."""
    result = {
        'status': 'passed',
        'stages': {},
        'errors': []
    }

    try:
        # Create a test image
        img = Image.new('RGB', (300, 300), color='white')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        test_image_data = img_bytes.read()

        # Test validation
        validation_result = await image_validator.validate_image(test_image_data, 0)
        result['stages']['validation'] = {
            'valid': validation_result['valid'],
            'error': validation_result.get('error')
        }

        # Note: We don't test actual GPT-4V analysis here to avoid costs

    except Exception as e:
        result['status'] = 'failed'
        result['errors'].append(str(e))

    return result


async def test_rate_limiting() -> Dict[str, Any]:
    """Test rate limiting functionality."""
    result = {
        'status': 'passed',
        'errors': []
    }

    try:
        rate_limiter = RateLimiter()
        test_user_id = 999999999  # Test user ID

        # Check rate limit
        can_analyze, remaining = await rate_limiter.check_limit(test_user_id)

        result['can_analyze'] = can_analyze
        result['remaining'] = remaining
        result['daily_limit'] = settings.free_analyses_daily

    except Exception as e:
        result['status'] = 'warning'
        result['errors'].append(str(e))
        result['note'] = "Rate limiting unavailable (Redis issue)"

    return result


def test_system_resources() -> Dict[str, Any]:
    """Check system resources."""
    import psutil

    result = {
        'status': 'passed',
        'resources': {}
    }

    try:
        # CPU usage
        result['resources']['cpu_percent'] = psutil.cpu_percent(interval=1)

        # Memory usage
        memory = psutil.virtual_memory()
        result['resources']['memory_percent'] = memory.percent
        result['resources']['memory_available_mb'] = memory.available // (1024 * 1024)

        # Disk usage
        disk = psutil.disk_usage('/')
        result['resources']['disk_percent'] = disk.percent
        result['resources']['disk_free_gb'] = disk.free // (1024 * 1024 * 1024)

        # Check if resources are sufficient
        if memory.percent > 90:
            result['status'] = 'warning'
            result['warnings'] = result.get('warnings', []) + ["High memory usage"]

        if disk.percent > 90:
            result['status'] = 'warning'
            result['warnings'] = result.get('warnings', []) + ["Low disk space"]

    except ImportError:
        result['status'] = 'skipped'
        result['note'] = "psutil not installed"
    except Exception as e:
        result['status'] = 'failed'
        result['error'] = str(e)

    return result


def format_diagnostic_report(results: Dict[str, Any]) -> str:
    """Format diagnostic results into a readable report."""
    report = "🔍 **Diagnostic Report**\n"
    report += "=" * 30 + "\n\n"

    # Overall status
    failed_tests = sum(1 for r in results.values() if isinstance(r, dict) and r.get('status') == 'failed')
    warning_tests = sum(1 for r in results.values() if isinstance(r, dict) and r.get('status') == 'warning')

    if failed_tests > 0:
        report += f"❌ **Status: FAILED** ({failed_tests} critical issues)\n\n"
    elif warning_tests > 0:
        report += f"⚠️ **Status: WARNING** ({warning_tests} warnings)\n\n"
    else:
        report += "✅ **Status: HEALTHY**\n\n"

    # Individual test results
    for test_name, result in results.items():
        if test_name in ['total_time', 'timestamp']:
            continue

        if isinstance(result, dict):
            status_emoji = {
                'passed': '✅',
                'failed': '❌',
                'warning': '⚠️',
                'skipped': '⏭️'
            }.get(result.get('status', 'unknown'), '❓')

            report += f"{status_emoji} **{test_name.replace('_', ' ').title()}**\n"

            # Add details
            if result.get('errors'):
                report += f"  Errors: {', '.join(result['errors'])}\n"

            if result.get('response_time'):
                report += f"  Response time: {result['response_time']:.2f}s\n"

            if result.get('checks'):
                for check, value in result['checks'].items():
                    check_emoji = '✅' if value == 'configured' or value == 'successful' else '⚠️'
                    report += f"  {check_emoji} {check}: {value}\n"

            report += "\n"

    # Summary
    report += f"\n⏱️ Total diagnostic time: {results.get('total_time', 0):.2f} seconds\n"

    return report


def format_test_result(component: str, result: Dict[str, Any]) -> str:
    """Format a single test result."""
    status_emoji = {
        'passed': '✅',
        'failed': '❌',
        'warning': '⚠️',
        'skipped': '⏭️'
    }.get(result.get('status', 'unknown'), '❓')

    report = f"{status_emoji} **{component.upper()} Test**\n\n"

    # Add details
    for key, value in result.items():
        if key == 'status':
            continue
        if key == 'errors' and value:
            report += f"**Errors:**\n"
            for error in value:
                report += f"  • {error}\n"
        elif key == 'traceback':
            # Skip detailed traceback in user-facing output
            continue
        else:
            report += f"**{key.replace('_', ' ').title()}:** {value}\n"

    return report