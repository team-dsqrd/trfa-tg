"""
ChatGPT integration for facial analysis using GPT-4 Vision with enhanced error handling and retry logic.
"""

import base64
import json
import time
from pathlib import Path
from typing import Dict, Optional, Tuple
import structlog
from openai import AsyncOpenAI, RateLimitError, APIError, APIConnectionError, APITimeoutError
from PIL import Image
import io

from bot.config import settings
from bot.analysis.prompts import load_system_prompt
from bot.utils.retry_handler import retry_with_backoff, openai_circuit_breaker
from bot.analysis.feature_extractor import facial_feature_extractor
import cv2
import numpy as np


logger = structlog.get_logger()


class GPTAnalyzer:
    """Handles facial analysis using OpenAI's GPT-4 Vision API."""
    
    def __init__(self):
        """Initialize the GPT analyzer with OpenAI client."""
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens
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

        # FORCE RUSSIAN PROMPT - Always use bot_RU.md regardless of user language
        system_prompt = load_system_prompt('ru')  # Always load Russian prompt
        request_logger.info(
            "Loading Russian prompt (forced)",
            requested_language=language,
            actual_language='ru',
            prompt_file='bot_RU.md'
        )

        try:
            # Extract facial features from image
            request_logger.info(
                "Extracting facial features for text-based analysis",
                image_size=len(image_bytes),
                model=self.model
            )

            # Convert image bytes to OpenCV format
            nparr = np.frombuffer(image_bytes, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if image is None:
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
                    # Create analysis prompt with extracted features
                    analysis_prompt = f"""Based on the following detailed facial feature analysis, provide a comprehensive behavioral risk assessment according to your 6-point framework:

{feature_description}

Please analyze these features for potential behavioral red flags, narcissistic traits, manipulation potential, and emotional availability indicators. Provide a risk assessment with specific cautionary advice."""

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

            request_logger.info(
                "GPT-4o text analysis complete",
                language=language,
                response_length=len(analysis_text),
                processing_time_seconds=round(processing_time, 2),
                tokens_used=response.usage.total_tokens if hasattr(response, 'usage') else None,
                prompt_language=language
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
                "Unexpected error in GPT-4V analysis",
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
    
    def _encode_image(self, image_bytes: bytes) -> str:
        """
        Encode image to base64 and optionally compress if needed.
        
        Args:
            image_bytes: Raw image bytes
            
        Returns:
            Base64 encoded string
        """
        try:
            # Open image with Pillow to verify and potentially compress
            img = Image.open(io.BytesIO(image_bytes))
            
            # Convert RGBA to RGB if necessary
            if img.mode == 'RGBA':
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                rgb_img.paste(img, mask=img.split()[3])
                img = rgb_img
            
            # Resize if image is too large (max 2048px on longest side)
            max_size = 2048
            if max(img.size) > max_size:
                img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                logger.info("Image resized for API", original_size=img.size)
            
            # Save to bytes
            buffer = io.BytesIO()
            img.save(buffer, format='JPEG', quality=95, optimize=True)
            image_bytes = buffer.getvalue()
            
        except Exception as e:
            logger.warning("Image processing failed, using original", error=str(e))
        
        # Encode to base64
        return base64.b64encode(image_bytes).decode('utf-8')
    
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