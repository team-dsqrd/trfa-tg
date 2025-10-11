"""
ChatGPT integration for facial analysis using GPT-4o with enhanced error handling and retry logic.
"""

import json
import time
import io
from pathlib import Path
from typing import Dict, Optional, Tuple
import structlog
from openai import AsyncOpenAI, RateLimitError, APIError, APIConnectionError, APITimeoutError
from PIL import Image

from bot.config import settings
from bot.analysis.prompts import load_system_prompt
from bot.utils.retry_handler import retry_with_backoff, openai_circuit_breaker
from bot.analysis.feature_extractor import facial_feature_extractor
import numpy as np


logger = structlog.get_logger()


class GPTAnalyzer:
    """Handles facial analysis using OpenAI's GPT-4o text-only API with facial feature extraction."""
    
    def __init__(self):
        """Initialize the GPT analyzer with OpenAI client."""
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens

        # Validate that only text-only models are used (no vision models)
        allowed_models = ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo"]
        vision_models = ["gpt-4-vision-preview", "gpt-4-turbo-vision", "gpt-4-vision"]

        if self.model in vision_models:
            raise ValueError(f"Vision model '{self.model}' is not allowed. This system uses text-only analysis with facial feature extraction. Use one of: {allowed_models}")

        if self.model not in allowed_models:
            logger.warning(f"Model '{self.model}' is not in the approved list. Approved models: {allowed_models}")

        logger.info(f"GPT Analyzer initialized with text-only model: {self.model}")
        # System prompt will be loaded per request based on user language
    
    async def analyze_image(
        self,
        image_bytes: bytes,
        user_id: int,
        language: str = 'en',
    ) -> Dict[str, any]:
        """
        Analyze a facial image using GPT-4o (text-only) with facial feature extraction.

        Args:
            image_bytes: The image data as bytes
            user_id: Telegram user ID for logging
            language: Language code ('en', 'ru', 'uk') for system prompt selection

        Returns:
            Dictionary containing analysis results
        """
        start_time = time.time()
        request_logger = logger.bind(user_id=user_id, language=language, function="analyze_image")

        # Load system prompt based on user language
        system_prompt = load_system_prompt(language)
        request_logger.info(
            "Loading system prompt",
            requested_language=language,
            prompt_file=f'bot_{language.upper()}.md' if language != 'en' else 'bot.md',
            system_prompt_length=len(system_prompt),
            system_prompt_preview=system_prompt[:200] + "..." if len(system_prompt) > 200 else system_prompt
        )

        try:
            # Extract facial features from image
            request_logger.info(
                "Extracting facial features for text-based analysis",
                image_size=len(image_bytes),
                model=self.model
            )

            # Convert image bytes to RGB numpy array for feature extraction
            pil_image = Image.open(io.BytesIO(image_bytes))

            # Convert to RGB if necessary
            if pil_image.mode != 'RGB':
                pil_image = pil_image.convert('RGB')

            # Convert to numpy array (RGB format)
            image = np.array(pil_image)

            if image is None or image.size == 0:
                raise ValueError("Failed to decode image")

            # Extract facial features as text
            features = facial_feature_extractor.extract_features(image)

            if "error" in features:
                request_logger.error(
                    "Feature extraction failed",
                    error=features["error"]
                )
                return {
                    "success": False,
                    "error": f"Failed to extract facial features: {features['error']}",
                    "error_type": "feature_extraction",
                    "raw_analysis": None,
                    "structured_data": None,
                }

            feature_description = features.get("text_description", "")

            request_logger.info(
                "Features extracted successfully",
                description_length=len(feature_description)
            )

            # Define the API call as an async function for retry logic
            async def make_api_call():
                # Check circuit breaker
                async def api_request():
                    # Create language-specific analysis prompt
                    analysis_prompt = self._create_analysis_prompt(feature_description, language)

                    # Debug: Log the full conversation being sent to GPT-4o
                    request_logger.info(
                        "Sending conversation to GPT-4o",
                        analysis_prompt_length=len(analysis_prompt),
                        analysis_prompt_preview=analysis_prompt[:300] + "..." if len(analysis_prompt) > 300 else analysis_prompt
                    )

                    return await self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            {
                                "role": "system",
                                "content": system_prompt
                            },
                            {
                                "role": "user",
                                "content": analysis_prompt
                            }
                        ],
                        max_tokens=self.max_tokens,
                        temperature=0.7,
                        timeout=30  # 30 second timeout for the API call
                    )

                return await openai_circuit_breaker.async_call(api_request)

            # Execute with retry logic
            response = await retry_with_backoff(
                make_api_call,
                max_retries=3,
                initial_delay=1.0,
                max_delay=10.0,
                retriable_exceptions=(
                    RateLimitError,
                    APIConnectionError,
                    APITimeoutError,
                ),
                logger_context={"user_id": user_id, "operation": "gpt_analysis"}
            )

            # Extract the analysis text
            analysis_text = response.choices[0].message.content

            # Calculate processing time
            processing_time = time.time() - start_time

            # Validate response length based on language and expected format
            length_validation = self._validate_response_length(analysis_text, language)

            request_logger.info(
                "GPT-4o text analysis complete",
                language=language,
                response_length=len(analysis_text),
                processing_time_seconds=round(processing_time, 2),
                tokens_used=response.usage.total_tokens if hasattr(response, 'usage') else None,
                prompt_language=language,
                length_validation=length_validation
            )

            # Skip parsing - return raw analysis as-is
            # analysis_data = self._parse_analysis(analysis_text)

            return {
                "success": True,
                "raw_analysis": analysis_text,
                "structured_data": {},  # Empty dict since we're not parsing
                "model_used": self.model,
                "confidence_score": None,  # No parsing means no confidence score
                "processing_time": processing_time,
                "tokens_used": response.usage.total_tokens if hasattr(response, 'usage') else None
            }

        except RateLimitError as e:
            request_logger.error(
                "OpenAI rate limit exceeded",
                error=str(e),
                retry_after=e.response.headers.get('retry-after') if hasattr(e, 'response') else None
            )
            return {
                "success": False,
                "error": "Rate limit exceeded. Please try again later.",
                "error_type": "rate_limit",
                "raw_analysis": None,
                "structured_data": None,
            }

        except APIError as e:
            request_logger.error(
                "OpenAI API error",
                error=str(e),
                status_code=e.status_code if hasattr(e, 'status_code') else None
            )
            return {
                "success": False,
                "error": f"API error: {str(e)}",
                "error_type": "api_error",
                "raw_analysis": None,
                "structured_data": None,
            }

        except APIConnectionError as e:
            request_logger.error(
                "OpenAI connection error",
                error=str(e)
            )
            return {
                "success": False,
                "error": "Connection to AI service failed. Please try again.",
                "error_type": "connection_error",
                "raw_analysis": None,
                "structured_data": None,
            }

        except APITimeoutError as e:
            request_logger.error(
                "OpenAI request timeout",
                error=str(e)
            )
            return {
                "success": False,
                "error": "AI analysis timed out. Please try with a smaller image.",
                "error_type": "timeout",
                "raw_analysis": None,
                "structured_data": None,
            }

        except Exception as e:
            request_logger.exception(
                "Unexpected error in GPT-4o analysis",
                error=str(e),
                error_type=type(e).__name__,
                exc_info=e
            )

            return {
                "success": False,
                "error": str(e),
                "error_type": "unexpected_error",
                "raw_analysis": None,
                "structured_data": None,
            }

    def _create_analysis_prompt(self, feature_description: str, language: str) -> str:
        """
        Create language-specific analysis prompt to match the system prompt structure.

        Args:
            feature_description: Extracted facial features description
            language: Language code ('en', 'ru', 'uk')

        Returns:
            Analysis prompt string in the appropriate language
        """
        if language == 'ru':
            # Russian prompt for bot_RU.md (suspicion mode)
            return f"""На основе следующего детального анализа черт лица, проведите всестороннее исследование в режиме повышенной подозрительности:

{feature_description}

Проанализируйте эти черты с позиции профайлера спецслужб и предоставьте подробную оценку согласно структуре:

1. Краткий физиогномический комментарий - какие конкретные черты лица указывают на потенциальные риски

2. Потенциальные риски и опасные наклонности - какие психологические патологии, скрытая агрессия, нарциссические черты, антисоциальные импульсы могут проявляться

3. Тайные мотивы и скрытые черты - что этот человек может тщательно скрывать, какая тень наиболее активна, какие травмы или комплексы прячет

4. На что стоит обратить внимание при взаимодействии - как избежать попадания под влияние, уязвимые точки, характерный стиль управления

Рассматривайте лицо как улику, ищите признаки патологической лжи, эмоциональной холодности, способности к аморальным поступкам. Будьте максимально подозрительными и детальными в анализе."""

        elif language == 'uk':
            # Ukrainian prompt (similar structure to Russian but in Ukrainian)
            return f"""На основі наступного детального аналізу рис обличчя, проведіть всебічне дослідження в режимі підвищеної підозрілості:

{feature_description}

Проаналізуйте ці риси з позиції профайлера спецслужб та надайте детальну оцінку згідно структури:

1. Короткий фізіогномічний коментар - які конкретні риси обличчя вказують на потенційні ризики

2. Потенційні ризики та небезпечні схильності - які психологічні патології, прихована агресія, нарцисичні риси, антисоціальні імпульси можуть проявлятися

3. Таємні мотиви та приховані риси - що ця людина може ретельно приховувати, яка тінь найбільш активна, які травми або комплекси ховає

4. На що варто звернути увагу при взаємодії - як уникнути потрапляння під вплив, уразливі точки, характерний стиль управління

Розглядайте обличчя як улику, шукайте ознаки патологічної брехні, емоційної холодності, здатності до аморальних вчинків. Будьте максимально підозрілими та детальними в аналізі."""

        else:
            # English prompt for bot.md (6-point framework)
            return f"""Based on the following detailed facial feature analysis, provide a comprehensive behavioral risk assessment according to your 6-point framework:

{feature_description}

Please analyze these features for potential behavioral red flags, narcissistic traits, manipulation potential, and emotional availability indicators. Follow your established framework:

1. Facial Structure & Bone Composition - analyze bone structure, facial symmetry, and developmental patterns
2. Eyes, Brows & Expression - evaluate gaze patterns, orbital characteristics, and expression authenticity
3. Nose, Lips & Forehead - assess morphological features and tension patterns
4. Behavioral Indicators - identify signs of narcissistic, manipulative, or emotionally unavailable traits
5. Risk Assessment - evaluate potential relationship risks and red flags
6. Cautionary Advice - provide specific recommendations and safety considerations

Provide a thorough risk assessment with specific cautionary advice based on criminological facial analysis principles."""

    def _validate_response_length(self, analysis_text: str, language: str) -> Dict[str, any]:
        """
        Validate that the analysis response meets expected length requirements.

        Args:
            analysis_text: The analysis response text
            language: Language code ('en', 'ru', 'uk')

        Returns:
            Validation result dictionary
        """
        response_length = len(analysis_text)

        # Define minimum expected lengths based on format complexity
        expected_lengths = {
            'ru': 2000,  # Russian suspicion mode should be very detailed
            'uk': 2000,  # Ukrainian suspicion mode similar to Russian
            'en': 1500   # English 6-point framework should be thorough
        }

        min_length = expected_lengths.get(language, 1500)
        is_adequate = response_length >= min_length
        length_ratio = response_length / min_length

        validation_result = {
            'is_adequate': is_adequate,
            'actual_length': response_length,
            'expected_min_length': min_length,
            'length_ratio': round(length_ratio, 2),
            'status': 'adequate' if is_adequate else 'too_short',
            'warning': None
        }

        if not is_adequate:
            validation_result['warning'] = f"Analysis response is suspiciously short ({response_length} chars) for {language.upper()} format. Expected minimum: {min_length} chars."

            # Log detailed warning for troubleshooting
            logger.warning(
                "Analysis response length validation failed",
                language=language,
                actual_length=response_length,
                expected_min_length=min_length,
                length_ratio=length_ratio,
                response_preview=analysis_text[:300] + "..." if len(analysis_text) > 300 else analysis_text
            )

        return validation_result


    def _parse_analysis(self, analysis_text: str) -> Dict[str, any]:
        """
        Parse the GPT analysis text into structured data.
        Now handles general dating safety advice format.

        Args:
            analysis_text: Raw analysis from GPT

        Returns:
            Structured analysis data
        """
        # Check if this is a safety refusal response
        if self._is_safety_refusal(analysis_text):
            return {
                "is_safety_response": True,
                "advice_type": "general_safety",
                "content": analysis_text,
                "sections": {"general_advice": analysis_text},
                "keywords": {},
                "safety_tips": self._extract_safety_tips(analysis_text)
            }

        # For the new dating safety format
        data = {
            "is_safety_response": False,
            "advice_type": "dating_safety",
            "content": analysis_text,
            "sections": {},
            "keywords": {},
            "safety_tips": [],
        }

        try:
            # Extract main sections from the new format
            if "Key Safety Insights" in analysis_text:
                insights_start = analysis_text.find("Key Safety Insights")
                insights_end = analysis_text.find("Practical Action Steps") if "Practical Action Steps" in analysis_text else len(analysis_text)
                data["sections"]["safety_insights"] = analysis_text[insights_start:insights_end]

            if "Practical Action Steps" in analysis_text:
                actions_start = analysis_text.find("Practical Action Steps")
                actions_end = analysis_text.find("Positive Reinforcement") if "Positive Reinforcement" in analysis_text else len(analysis_text)
                data["sections"]["action_steps"] = analysis_text[actions_start:actions_end]

            if "Additional Resources" in analysis_text:
                resources_start = analysis_text.find("Additional Resources")
                data["sections"]["resources"] = analysis_text[resources_start:]

            # Extract safety tips from the content
            data["safety_tips"] = self._extract_safety_tips(analysis_text)

            # Set a general safety level based on content
            if any(word in analysis_text.lower() for word in ["urgent", "immediate", "danger", "red flag"]):
                data["risk_awareness_level"] = "HIGH"
            elif any(word in analysis_text.lower() for word in ["caution", "careful", "mindful", "aware"]):
                data["risk_awareness_level"] = "MEDIUM"
            else:
                data["risk_awareness_level"] = "LOW"

        except Exception as e:
            logger.warning(
                "Failed to parse some analysis fields",
                error=str(e),
            )

        return data

    def _is_safety_refusal(self, text: str) -> bool:
        """
        Check if the response is a safety refusal from the AI.

        Args:
            text: Response text to check

        Returns:
            True if this is a safety refusal
        """
        refusal_indicators = [
            "I'm unable to analyze",
            "I cannot analyze",
            "I can't analyze",
            "unable to identify people",
            "cannot identify people",
            "I cannot make judgments about",
            "I'm not able to assess",
            "I cannot evaluate people based on"
        ]

        return any(indicator in text for indicator in refusal_indicators)

    def _extract_safety_tips(self, text: str) -> list:
        """
        Extract safety tips from the response.

        Args:
            text: Response text

        Returns:
            List of safety tips
        """
        tips = []

        # Look for bullet points or numbered items
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if line and any(line.startswith(marker) for marker in ['•', '-', '*', '1.', '2.', '3.', '4.', '5.']):
                # Clean up the line
                for marker in ['•', '-', '*']:
                    if line.startswith(marker):
                        line = line[1:].strip()
                        break
                if line and len(line) > 10:  # Avoid very short items
                    tips.append(line)

        return tips[:10]  # Limit to 10 tips
    
    async def validate_api_key(self) -> bool:
        """
        Validate that the OpenAI API key works.
        
        Returns:
            True if API key is valid
        """
        try:
            # Try a simple API call
            response = await self.client.models.list()
            return True
        except Exception as e:
            logger.error("OpenAI API key validation failed", error=str(e))
            return False


# Create singleton instance
gpt_analyzer = GPTAnalyzer()