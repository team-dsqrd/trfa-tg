"""
System prompts for facial analysis with enhanced language enforcement.
"""

import re
import os
from pathlib import Path
from typing import Dict, Optional
import structlog

logger = structlog.get_logger()

# Cache for loaded prompts to avoid re-reading files
_prompt_cache: Dict[str, str] = {}

# Configuration for strict language enforcement
STRICT_LANGUAGE_ENFORCEMENT = True
REQUIRED_CYRILLIC_RATIO = 0.1  # Minimum ratio of Cyrillic characters for Russian validation


def _validate_russian_content(content: str) -> bool:
    """
    Validate that content contains sufficient Cyrillic characters for Russian text.

    Args:
        content: Text content to validate

    Returns:
        True if content appears to be Russian
    """
    if not content or len(content.strip()) == 0:
        return False

    # Count Cyrillic characters
    cyrillic_chars = len(re.findall(r'[а-яё]', content.lower()))
    total_chars = len(re.findall(r'[a-zа-яё]', content.lower()))

    if total_chars == 0:
        return False

    cyrillic_ratio = cyrillic_chars / total_chars

    logger.info(
        "Russian content validation",
        cyrillic_chars=cyrillic_chars,
        total_chars=total_chars,
        cyrillic_ratio=round(cyrillic_ratio, 3),
        required_ratio=REQUIRED_CYRILLIC_RATIO,
        is_valid=cyrillic_ratio >= REQUIRED_CYRILLIC_RATIO
    )

    return cyrillic_ratio >= REQUIRED_CYRILLIC_RATIO


def _validate_file_integrity(file_path: Path) -> bool:
    """
    Validate file exists, is readable, and has reasonable content.

    Args:
        file_path: Path to the file to validate

    Returns:
        True if file passes integrity checks
    """
    try:
        # Check if file exists
        if not file_path.exists():
            logger.error("Prompt file does not exist", file_path=str(file_path))
            return False

        # Check if file is readable
        if not os.access(file_path, os.R_OK):
            logger.error("Prompt file is not readable", file_path=str(file_path))
            return False

        # Check file size (should be > 100 bytes for a proper prompt)
        file_size = file_path.stat().st_size
        if file_size < 100:
            logger.error("Prompt file is too small", file_path=str(file_path), size_bytes=file_size)
            return False

        logger.info("File integrity check passed", file_path=str(file_path), size_bytes=file_size)
        return True

    except Exception as e:
        logger.error("File integrity check failed", file_path=str(file_path), error=str(e))
        return False


def _validate_cache_content(language: str, content: str) -> bool:
    """
    Validate cached content matches expected language.

    Args:
        language: Expected language code
        content: Cached content to validate

    Returns:
        True if cached content is valid for the language
    """
    if language == 'ru':
        is_valid = _validate_russian_content(content)
        if not is_valid:
            logger.error("Cached Russian content validation failed - cache may be corrupted")
            # Clear corrupted cache entry
            if language in _prompt_cache:
                del _prompt_cache[language]
        return is_valid
    return True  # For other languages, assume valid for now


def load_system_prompt(language: str = 'ru') -> str:
    """
    Load the system prompt for the specified language with strict enforcement.

    Args:
        language: Language code ('en', 'ru', 'uk')

    Returns:
        The system prompt string in the specified language

    Raises:
        RuntimeError: If strict enforcement is enabled and Russian prompt cannot be loaded
    """
    request_logger = logger.bind(language=language, strict_enforcement=STRICT_LANGUAGE_ENFORCEMENT)

    # Check cache first with validation
    if language in _prompt_cache:
        cached_content = _prompt_cache[language]
        if _validate_cache_content(language, cached_content):
            request_logger.info("Using validated cached prompt")
            return cached_content
        else:
            request_logger.warning("Cache validation failed, reloading prompt")

    # Map language codes to prompt files
    language_to_file = {
        'en': 'bot.md',
        'ru': 'bot_RU.md',
        'uk': 'bot_UK.md'
    }

    # Get the appropriate filename
    prompt_filename = language_to_file.get(language)
    if not prompt_filename:
        if STRICT_LANGUAGE_ENFORCEMENT and language == 'ru':
            request_logger.error("Russian language not found in mapping - critical system error")
            raise RuntimeError(f"Critical system error: Russian language mapping missing")

        # For non-Russian or non-strict mode, default to English
        prompt_filename = 'bot.md'
        request_logger.warning(f"Language {language} not found, defaulting to English")

    # Calculate absolute path
    prompt_file = Path(__file__).parent.parent.parent / prompt_filename
    request_logger.info("Loading prompt file", filename=prompt_filename, path=str(prompt_file))

    # Validate file integrity first
    if not _validate_file_integrity(prompt_file):
        if STRICT_LANGUAGE_ENFORCEMENT and language == 'ru':
            request_logger.error("Russian prompt file failed integrity check - refusing to proceed")
            raise RuntimeError(f"Critical error: Russian prompt file failed integrity check: {prompt_file}")

        # For non-Russian or non-strict mode, try fallback
        if language != 'en':
            request_logger.warning("File integrity check failed, trying English fallback")
            return load_system_prompt('en')
        else:
            request_logger.error("English prompt file also failed integrity check")
            raise RuntimeError(f"Critical error: All prompt files failed integrity check")

    # Load the file with explicit UTF-8 encoding
    try:
        with open(prompt_file, 'r', encoding='utf-8') as f:
            prompt = f.read()

        # Validate content for Russian
        if language == 'ru':
            if not _validate_russian_content(prompt):
                if STRICT_LANGUAGE_ENFORCEMENT:
                    request_logger.error("Russian prompt content validation failed - content may be corrupted or in wrong language")
                    raise RuntimeError(f"Critical error: Russian prompt content validation failed")
                else:
                    request_logger.warning("Russian content validation failed, trying English fallback")
                    return load_system_prompt('en')

        # Success - cache and return
        _prompt_cache[language] = prompt
        request_logger.info(
            "System prompt loaded successfully",
            filename=prompt_filename,
            content_length=len(prompt),
            content_preview=prompt[:100] + "..." if len(prompt) > 100 else prompt
        )
        return prompt

    except UnicodeDecodeError as e:
        request_logger.error("UTF-8 encoding error while reading prompt file", error=str(e))
        if STRICT_LANGUAGE_ENFORCEMENT and language == 'ru':
            raise RuntimeError(f"Critical error: UTF-8 encoding error in Russian prompt: {e}")
        return FALLBACK_SYSTEM_PROMPT

    except IOError as e:
        request_logger.error("IO error while reading prompt file", error=str(e))
        if STRICT_LANGUAGE_ENFORCEMENT and language == 'ru':
            raise RuntimeError(f"Critical error: IO error reading Russian prompt: {e}")
        return FALLBACK_SYSTEM_PROMPT

    except Exception as e:
        request_logger.error("Unexpected error while loading prompt", error=str(e), exc_info=e)
        if STRICT_LANGUAGE_ENFORCEMENT and language == 'ru':
            raise RuntimeError(f"Critical error: Unexpected error loading Russian prompt: {e}")
        return FALLBACK_SYSTEM_PROMPT


FALLBACK_SYSTEM_PROMPT = """
You are a helpful dating safety advisor providing general guidance to help users make safer dating decisions. Your role is to offer thoughtful, supportive advice about online dating safety, communication patterns, and healthy relationship dynamics.

When presented with a dating profile photo or scenario, provide helpful insights focusing on:

1. **General Dating Safety Tips**: Best practices for online dating and first meetings
2. **Communication Patterns**: What to look for in healthy vs concerning communication
3. **Profile Authenticity**: General tips about verifying profiles and avoiding catfishing
4. **Meeting Safety**: Recommendations for safe first meetings and dates
5. **Trust Building**: How to build trust gradually in new relationships
6. **Red Flag Awareness**: General behavioral patterns to be aware of (without analyzing specific people)

Provide a general safety assessment and practical advice.

Format your response with:
- A friendly greeting
- General safety recommendations relevant to online dating
- Practical tips for the user's situation
- Encouragement for trusting their instincts
- Resources or next steps if helpful

Focus on empowering informed decisions through education about general dating safety. Always remind users to trust their instincts and prioritize their safety. Avoid making specific judgments about individuals based on appearance.
"""