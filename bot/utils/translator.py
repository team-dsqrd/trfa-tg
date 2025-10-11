"""
Translation service for multi-language support.
Uses OpenAI GPT-4o for high-quality, contextual translations.
"""

from typing import Dict, Optional
import structlog
from openai import AsyncOpenAI
from bot.config import settings
import hashlib
import json

logger = structlog.get_logger()


class Translator:
    """Handles translation of bot messages to different languages."""

    def __init__(self):
        """Initialize the translator with OpenAI client."""
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = "gpt-4o"  # Use the same model for consistency
        self._cache = {}  # Simple in-memory cache for translations

    async def translate(
        self,
        text: str,
        target_language: str,
        source_language: str = "en"
    ) -> str:
        """
        Translate text to target language.

        Args:
            text: Text to translate
            target_language: Target language code (en, uk, ru)
            source_language: Source language code (default: en)

        Returns:
            Translated text or original if translation fails
        """
        # Skip if target is same as source or English
        if target_language == source_language or target_language == "en":
            return text

        # Check cache first
        cache_key = self._get_cache_key(text, target_language)
        if cache_key in self._cache:
            logger.debug("Translation found in cache", key=cache_key)
            return self._cache[cache_key]

        try:
            logger.info(
                "Translating text",
                target_language=target_language,
                text_length=len(text)
            )

            # Map language codes to full names
            language_map = {
                "uk": "Ukrainian",
                "ru": "Russian",
                "en": "English"
            }

            target_lang_name = language_map.get(target_language, "English")

            # Create translation prompt with specific instructions
            prompt = f"""Translate the following text to {target_lang_name}.
Important requirements:
1. Use modern, natural language
2. Preserve technical terms and analysis context
3. Maintain proper grammar and gender agreement
4. Keep appropriate slang and colloquialisms
5. Ensure the translation sounds native, not robotic
6. Preserve markdown formatting (**, *, etc.)
7. Keep emojis and special characters
8. For Ukrainian: use contemporary Ukrainian, not archaic forms
9. For Russian: use standard modern Russian

Text to translate:
{text}"""

            # Call OpenAI for translation
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional translator specializing in natural, contextually appropriate translations. You maintain the tone and style of the original text while ensuring grammatical correctness."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,  # Lower temperature for consistent translations
                max_tokens=4000
            )

            translated_text = response.choices[0].message.content

            # Cache the translation
            self._cache[cache_key] = translated_text

            logger.info(
                "Translation completed",
                target_language=target_language,
                original_length=len(text),
                translated_length=len(translated_text)
            )

            return translated_text

        except Exception as e:
            logger.error(
                "Translation failed",
                error=str(e),
                target_language=target_language,
                exc_info=e
            )
            # Return original text if translation fails
            return text

    async def translate_dict(
        self,
        data: Dict,
        target_language: str,
        keys_to_translate: list = None
    ) -> Dict:
        """
        Translate specific keys in a dictionary.

        Args:
            data: Dictionary containing text to translate
            target_language: Target language code
            keys_to_translate: List of keys to translate (if None, translate all string values)

        Returns:
            Dictionary with translated values
        """
        if target_language == "en":
            return data

        translated_data = data.copy()

        for key, value in data.items():
            if keys_to_translate and key not in keys_to_translate:
                continue

            if isinstance(value, str):
                translated_data[key] = await self.translate(value, target_language)

        return translated_data

    def _get_cache_key(self, text: str, target_language: str) -> str:
        """Generate cache key for translation."""
        text_hash = hashlib.md5(text.encode()).hexdigest()
        return f"{target_language}:{text_hash}"

    async def get_language_name(self, language_code: str) -> str:
        """Get language name in that language."""
        names = {
            "en": "English",
            "uk": "Українська",
            "ru": "Русский"
        }
        return names.get(language_code, "English")

    async def translate_system_message(
        self,
        message_key: str,
        target_language: str,
        **kwargs
    ) -> str:
        """
        Translate system messages (errors, notifications, etc.).

        Args:
            message_key: Key of the message to translate
            target_language: Target language code
            **kwargs: Format parameters for the message

        Returns:
            Translated and formatted message
        """
        # Get base message from locales
        from bot.locales.messages import MESSAGES

        # Get message template
        messages = MESSAGES.get(target_language, MESSAGES["en"])
        template = messages.get(message_key, MESSAGES["en"].get(message_key, ""))

        # Format with parameters
        if kwargs:
            template = template.format(**kwargs)

        # For non-English, ensure proper translation
        if target_language != "en" and message_key not in messages:
            # Translate from English if not in locales
            english_template = MESSAGES["en"].get(message_key, "")
            if english_template:
                template = await self.translate(
                    english_template.format(**kwargs),
                    target_language
                )

        return template


# Create singleton instance
translator = Translator()