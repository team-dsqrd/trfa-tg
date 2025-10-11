"""
System prompts for facial analysis.
"""

from pathlib import Path
from typing import Dict, Optional
import structlog

logger = structlog.get_logger()

# Cache for loaded prompts to avoid re-reading files
_prompt_cache: Dict[str, str] = {}


def load_system_prompt(language: str = 'ru') -> str:
    """
    Load the system prompt for the specified language.

    Args:
        language: Language code ('en', 'ru', 'uk')

    Returns:
        The system prompt string in the specified language
    """
    # Check cache first
    if language in _prompt_cache:
        logger.debug(f"Using cached prompt for language: {language}")
        return _prompt_cache[language]

    # Map language codes to prompt files
    language_to_file = {
        'en': 'bot.md',
        'ru': 'bot_RU.md',
        'uk': 'bot_UK.md'
    }

    # Get the appropriate filename or default to English
    prompt_filename = language_to_file.get(language, 'bot.md')
    prompt_file = Path(__file__).parent.parent.parent / prompt_filename

    try:
        if prompt_file.exists():
            with open(prompt_file, 'r', encoding='utf-8') as f:
                prompt = f.read()
                logger.info(f"System prompt loaded from {prompt_filename} for language: {language}")
                _prompt_cache[language] = prompt
                return prompt
        else:
            # If language-specific file doesn't exist, fall back to English
            if language != 'en':
                logger.warning(f"Language-specific prompt not found for {language}, falling back to English")
                return load_system_prompt('en')
    except Exception as e:
        logger.error(f"Failed to load {prompt_filename}", error=str(e))

    # Fallback to embedded prompt if file not found
    logger.warning("Using embedded fallback system prompt")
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