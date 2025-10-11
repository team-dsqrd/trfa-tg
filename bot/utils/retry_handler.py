"""
Retry handler with exponential backoff and circuit breaker pattern.
"""

import asyncio
import time
from typing import TypeVar, Callable, Optional, Any, Dict
from functools import wraps
import structlog

logger = structlog.get_logger()

T = TypeVar('T')


class CircuitBreaker:
    """Circuit breaker to prevent cascading failures."""

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60,
        expected_exception: type = Exception
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def call(self, func: Callable) -> Any:
        """Execute function with circuit breaker protection."""
        if self.state == "OPEN":
            if self._should_attempt_reset():
                self.state = "HALF_OPEN"
                logger.info("Circuit breaker entering HALF_OPEN state")
            else:
                raise Exception(f"Circuit breaker is OPEN. Service unavailable for {self._time_until_reset()} seconds")

        try:
            result = func()
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise e

    async def async_call(self, func: Callable) -> Any:
        """Execute async function with circuit breaker protection."""
        if self.state == "OPEN":
            if self._should_attempt_reset():
                self.state = "HALF_OPEN"
                logger.info("Circuit breaker entering HALF_OPEN state")
            else:
                raise Exception(f"Circuit breaker is OPEN. Service unavailable for {self._time_until_reset()} seconds")

        try:
            result = await func()
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise e

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset."""
        return (
            self.last_failure_time and
            time.time() - self.last_failure_time >= self.recovery_timeout
        )

    def _time_until_reset(self) -> int:
        """Calculate seconds until circuit breaker can attempt reset."""
        if not self.last_failure_time:
            return 0
        elapsed = time.time() - self.last_failure_time
        return max(0, int(self.recovery_timeout - elapsed))

    def _on_success(self):
        """Reset failure count on successful call."""
        if self.state == "HALF_OPEN":
            logger.info("Circuit breaker recovered, entering CLOSED state")
        self.failure_count = 0
        self.state = "CLOSED"

    def _on_failure(self):
        """Increment failure count and possibly open circuit."""
        self.failure_count += 1
        self.last_failure_time = time.time()

        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning(
                f"Circuit breaker opened after {self.failure_count} failures",
                recovery_timeout=self.recovery_timeout
            )


async def retry_with_backoff(
    func: Callable,
    max_retries: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 30.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
    retriable_exceptions: tuple = (Exception,),
    logger_context: Optional[Dict[str, Any]] = None
) -> Any:
    """
    Retry a function with exponential backoff.

    Args:
        func: Async function to retry
        max_retries: Maximum number of retry attempts
        initial_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries
        exponential_base: Base for exponential backoff
        jitter: Add randomization to delays
        retriable_exceptions: Tuple of exceptions to retry on
        logger_context: Additional context for logging

    Returns:
        Result from successful function call

    Raises:
        Last exception if all retries fail
    """
    retry_logger = logger.bind(**(logger_context or {}))

    last_exception = None
    delay = initial_delay

    for attempt in range(max_retries + 1):
        try:
            # Log retry attempt
            if attempt > 0:
                retry_logger.info(
                    f"Retry attempt {attempt}/{max_retries}",
                    delay_seconds=round(delay, 2)
                )

            # Execute the function
            result = await func()

            # Log success if it was a retry
            if attempt > 0:
                retry_logger.info(
                    f"Retry successful after {attempt} attempts"
                )

            return result

        except retriable_exceptions as e:
            last_exception = e

            # Check if we should retry
            if attempt >= max_retries:
                retry_logger.error(
                    f"All {max_retries} retries exhausted",
                    error=str(e),
                    error_type=type(e).__name__
                )
                break

            # Log the failure
            retry_logger.warning(
                f"Attempt {attempt + 1} failed, will retry",
                error=str(e),
                error_type=type(e).__name__,
                next_delay=round(delay, 2)
            )

            # Wait before retrying
            if jitter:
                # Add random jitter (0-25% of delay)
                import random
                actual_delay = delay * (1 + random.random() * 0.25)
            else:
                actual_delay = delay

            await asyncio.sleep(actual_delay)

            # Calculate next delay
            delay = min(delay * exponential_base, max_delay)

    # Re-raise the last exception
    raise last_exception


def with_retry(
    max_retries: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 30.0,
    exponential_base: float = 2.0,
    retriable_exceptions: tuple = (Exception,)
):
    """
    Decorator for adding retry logic to async functions.

    Usage:
        @with_retry(max_retries=3, initial_delay=1.0)
        async def my_function():
            # function body
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            async def wrapped_func():
                return await func(*args, **kwargs)

            return await retry_with_backoff(
                wrapped_func,
                max_retries=max_retries,
                initial_delay=initial_delay,
                max_delay=max_delay,
                exponential_base=exponential_base,
                retriable_exceptions=retriable_exceptions,
                logger_context={"function": func.__name__}
            )
        return wrapper
    return decorator


# Global circuit breakers for different services
openai_circuit_breaker = CircuitBreaker(
    failure_threshold=5,
    recovery_timeout=60,
    expected_exception=Exception
)

database_circuit_breaker = CircuitBreaker(
    failure_threshold=10,
    recovery_timeout=30,
    expected_exception=Exception
)