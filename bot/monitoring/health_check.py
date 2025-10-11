"""
Health check system for monitoring bot status and dependencies.
"""

import asyncio
import time
import json
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import structlog

from bot.config import settings
from bot.analysis.gpt_analyzer import gpt_analyzer
from bot.database.memory_client import memory_client as supabase_client
from bot.utils.rate_limiter import RateLimiter

logger = structlog.get_logger()


class HealthChecker:
    """Manages health checks for the bot and its dependencies."""

    def __init__(self):
        self.last_check: Optional[datetime] = None
        self.last_results: Optional[Dict[str, Any]] = None
        self.check_interval = 60  # seconds
        self.failure_counts: Dict[str, int] = {}
        self.alert_thresholds = {
            'openai': 3,
            'database': 5,
            'redis': 10,  # Less critical
        }

    async def get_health_status(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Get the current health status of all components.

        Args:
            force_refresh: Force a fresh check instead of using cached results

        Returns:
            Health status dictionary
        """
        # Use cached results if recent enough
        if not force_refresh and self.last_check:
            time_since_check = (datetime.now() - self.last_check).total_seconds()
            if time_since_check < self.check_interval:
                return self.last_results

        # Run health checks
        results = await self._run_health_checks()

        # Update cache
        self.last_check = datetime.now()
        self.last_results = results

        # Check for alerts
        self._check_alerts(results)

        return results

    async def _run_health_checks(self) -> Dict[str, Any]:
        """Run health checks on all components."""
        start_time = time.time()

        checks = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'components': {},
            'metrics': await self._get_metrics(),
        }

        # Check OpenAI
        openai_health = await self._check_openai()
        checks['components']['openai'] = openai_health
        if openai_health['status'] != 'healthy':
            checks['status'] = 'degraded' if checks['status'] == 'healthy' else 'unhealthy'

        # Check Database
        db_health = await self._check_database()
        checks['components']['database'] = db_health
        if db_health['status'] != 'healthy':
            checks['status'] = 'degraded' if checks['status'] == 'healthy' else 'unhealthy'

        # Check Redis
        redis_health = await self._check_redis()
        checks['components']['redis'] = redis_health
        # Redis is optional, so only mark as degraded
        if redis_health['status'] != 'healthy' and checks['status'] == 'healthy':
            checks['status'] = 'degraded'

        # Check Face Detection
        face_health = await self._check_face_detection()
        checks['components']['face_detection'] = face_health
        if face_health['status'] != 'healthy':
            checks['status'] = 'unhealthy'

        # Check Telegram Bot API
        telegram_health = await self._check_telegram()
        checks['components']['telegram'] = telegram_health
        if telegram_health['status'] != 'healthy':
            checks['status'] = 'unhealthy'

        # Calculate overall health score
        healthy_components = sum(
            1 for c in checks['components'].values()
            if c['status'] == 'healthy'
        )
        total_components = len(checks['components'])
        checks['health_score'] = (healthy_components / total_components) * 100

        checks['check_duration_ms'] = int((time.time() - start_time) * 1000)

        return checks

    async def _check_openai(self) -> Dict[str, Any]:
        """Check OpenAI API health."""
        try:
            start = time.time()
            is_valid = await gpt_analyzer.validate_api_key()
            response_time = time.time() - start

            if is_valid:
                self.failure_counts['openai'] = 0
                return {
                    'status': 'healthy',
                    'response_time_ms': int(response_time * 1000),
                    'model': settings.openai_model,
                }
            else:
                self.failure_counts['openai'] = self.failure_counts.get('openai', 0) + 1
                return {
                    'status': 'unhealthy',
                    'error': 'API key validation failed',
                    'consecutive_failures': self.failure_counts['openai'],
                }
        except Exception as e:
            self.failure_counts['openai'] = self.failure_counts.get('openai', 0) + 1
            return {
                'status': 'unhealthy',
                'error': str(e),
                'consecutive_failures': self.failure_counts['openai'],
            }

    async def _check_database(self) -> Dict[str, Any]:
        """Check database health."""
        try:
            start = time.time()
            # Simple query to test connection
            result = supabase_client.client.table('users').select("count").limit(1).execute()
            response_time = time.time() - start

            self.failure_counts['database'] = 0
            return {
                'status': 'healthy',
                'response_time_ms': int(response_time * 1000),
            }
        except Exception as e:
            self.failure_counts['database'] = self.failure_counts.get('database', 0) + 1
            return {
                'status': 'unhealthy',
                'error': str(e),
                'consecutive_failures': self.failure_counts['database'],
            }

    async def _check_redis(self) -> Dict[str, Any]:
        """Check Redis health."""
        try:
            rate_limiter = RateLimiter()
            start = time.time()

            # Test Redis operation
            test_key = f"health_check_{int(time.time())}"
            can_proceed = await rate_limiter.check_rate_limit(test_key)
            response_time = time.time() - start

            self.failure_counts['redis'] = 0
            return {
                'status': 'healthy',
                'response_time_ms': int(response_time * 1000),
            }
        except Exception as e:
            self.failure_counts['redis'] = self.failure_counts.get('redis', 0) + 1
            return {
                'status': 'degraded',  # Redis is optional
                'error': str(e),
                'consecutive_failures': self.failure_counts['redis'],
                'note': 'Redis is optional, bot can function without it',
            }

    async def _check_face_detection(self) -> Dict[str, Any]:
        """Check face detection capability."""
        try:
            from bot.analysis.image_validator import image_validator, MEDIAPIPE_AVAILABLE

            # Check detection method and status
            detection_method = getattr(image_validator, 'detection_method', 'unknown')

            if detection_method == "mediapipe":
                try:
                    import mediapipe as mp
                    return {
                        'status': 'healthy',
                        'method': 'mediapipe',
                        'mediapipe_version': mp.__version__,
                        'note': 'Full MediaPipe face detection available'
                    }
                except ImportError:
                    return {
                        'status': 'degraded',
                        'method': 'pil_fallback',
                        'note': 'Using PIL fallback due to MediaPipe import issues'
                    }
            elif detection_method == "pil":
                return {
                    'status': 'degraded',
                    'method': 'pil_fallback',
                    'note': 'Using PIL fallback - basic face detection only'
                }
            else:
                return {
                    'status': 'unhealthy',
                    'error': 'Face detection not properly initialized',
                    'method': detection_method
                }

        except Exception as e:
            return {
                'status': 'unhealthy',
                'error': str(e),
            }

    async def _check_telegram(self) -> Dict[str, Any]:
        """Check Telegram Bot API connectivity."""
        try:
            if not settings.telegram_bot_token:
                return {
                    'status': 'unhealthy',
                    'error': 'Bot token not configured',
                }

            # We can't actually test the connection without the bot instance
            # But we can verify the token format
            if settings.telegram_bot_token.count(':') == 1:
                return {
                    'status': 'healthy',
                    'token_format': 'valid',
                }
            else:
                return {
                    'status': 'unhealthy',
                    'error': 'Invalid token format',
                }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'error': str(e),
            }

    async def _get_metrics(self) -> Dict[str, Any]:
        """Get current system metrics."""
        try:
            import psutil

            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            return {
                'cpu_usage_percent': cpu_percent,
                'memory_usage_percent': memory.percent,
                'memory_available_mb': memory.available // (1024 * 1024),
                'disk_usage_percent': disk.percent,
                'disk_free_gb': disk.free // (1024 * 1024 * 1024),
            }
        except:
            return {}

    def _check_alerts(self, results: Dict[str, Any]):
        """Check if any components need alerting."""
        for component, health in results.get('components', {}).items():
            if health['status'] != 'healthy':
                failures = self.failure_counts.get(component, 0)
                threshold = self.alert_thresholds.get(component, 5)

                if failures >= threshold:
                    logger.critical(
                        f"Component {component} has failed {failures} times consecutively",
                        component=component,
                        health=health,
                        threshold=threshold
                    )
                    # Here you would trigger actual alerts (email, Slack, etc.)

    async def start_background_monitoring(self):
        """Start background health monitoring task."""
        while True:
            try:
                await asyncio.sleep(self.check_interval)
                await self.get_health_status()
            except Exception as e:
                logger.error("Error in background health monitoring", error=str(e))


class HealthEndpoint:
    """HTTP endpoint for health checks (if using webhook mode)."""

    @staticmethod
    async def handle_health_check(request) -> Dict[str, Any]:
        """
        Handle health check requests.

        This can be integrated with your webhook server to provide
        a /health endpoint for monitoring services.
        """
        health_checker = HealthChecker()
        results = await health_checker.get_health_status()

        # Return appropriate HTTP status code
        if results['status'] == 'healthy':
            status_code = 200
        elif results['status'] == 'degraded':
            status_code = 200  # Still return 200 for degraded
        else:
            status_code = 503  # Service unavailable

        return {
            'status_code': status_code,
            'body': results
        }


# Global health checker instance
health_checker = HealthChecker()


async def periodic_health_check():
    """Run periodic health checks in the background."""
    await health_checker.start_background_monitoring()


def format_health_status_message(health_status: Dict[str, Any]) -> str:
    """Format health status for Telegram message."""
    status_emoji = {
        'healthy': '✅',
        'degraded': '⚠️',
        'unhealthy': '❌'
    }.get(health_status['status'], '❓')

    message = f"{status_emoji} **Bot Health Status**\n\n"
    message += f"**Overall Status:** {health_status['status'].upper()}\n"
    message += f"**Health Score:** {health_status.get('health_score', 0):.0f}%\n"
    message += f"**Checked:** {health_status['timestamp']}\n\n"

    message += "**Components:**\n"
    for component, status in health_status.get('components', {}).items():
        comp_emoji = '✅' if status['status'] == 'healthy' else '❌'
        message += f"{comp_emoji} {component}: {status['status']}\n"
        if status.get('response_time_ms'):
            message += f"  Response: {status['response_time_ms']}ms\n"
        if status.get('error'):
            message += f"  Error: {status['error'][:50]}\n"

    if health_status.get('metrics'):
        message += "\n**System Metrics:**\n"
        metrics = health_status['metrics']
        if 'cpu_usage_percent' in metrics:
            message += f"CPU: {metrics['cpu_usage_percent']:.1f}%\n"
        if 'memory_usage_percent' in metrics:
            message += f"Memory: {metrics['memory_usage_percent']:.1f}%\n"
        if 'disk_usage_percent' in metrics:
            message += f"Disk: {metrics['disk_usage_percent']:.1f}%\n"

    return message