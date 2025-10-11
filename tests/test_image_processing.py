"""
Test suite for image processing pipeline.
"""

import asyncio
import pytest
import io
from PIL import Image
import numpy as np
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from bot.analysis.image_validator import ImageValidator
from bot.analysis.gpt_analyzer import GPTAnalyzer
from bot.handlers.messages import handle_photo
from bot.utils.retry_handler import retry_with_backoff, CircuitBreaker


@pytest.fixture
def mock_image_bytes():
    """Create mock image data."""
    img = Image.new('RGB', (500, 500), color='white')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='JPEG')
    img_bytes.seek(0)
    return img_bytes.read()


@pytest.fixture
def mock_update():
    """Create mock Telegram update with photo."""
    update = Mock()
    update.effective_user.id = 123456789
    update.effective_user.username = "test_user"
    update.message.chat_id = 123456789

    # Mock photo
    photo = Mock()
    photo.file_size = 1000000
    photo.get_file = AsyncMock()

    # Mock file
    photo_file = Mock()
    photo_file.download_to_memory = AsyncMock()
    photo.get_file.return_value = photo_file

    update.message.photo = [photo]
    update.message.reply_text = AsyncMock()

    return update


@pytest.fixture
def mock_context():
    """Create mock context."""
    context = Mock()
    context.user_data = {}
    context.bot = Mock()
    return context


class TestImageValidator:
    """Test image validation functionality."""

    @pytest.mark.asyncio
    async def test_validate_valid_image(self, mock_image_bytes):
        """Test validation of a valid image."""
        validator = ImageValidator()

        # Mock face detection to return one face
        with patch.object(validator, '_detect_faces', return_value=[(100, 100, 150, 150)]):
            result = await validator.validate_image(mock_image_bytes, 123456789)

            assert result['valid'] is True
            assert result['face_count'] == 1
            assert 'face_region' in result

    @pytest.mark.asyncio
    async def test_validate_no_face(self, mock_image_bytes):
        """Test validation when no face is detected."""
        validator = ImageValidator()

        # Mock face detection to return no faces
        with patch.object(validator, '_detect_faces', return_value=[]):
            result = await validator.validate_image(mock_image_bytes, 123456789)

            assert result['valid'] is False
            assert result['error'] == 'no_face'

    @pytest.mark.asyncio
    async def test_validate_multiple_faces(self, mock_image_bytes):
        """Test validation when multiple faces are detected."""
        validator = ImageValidator()

        # Mock face detection to return multiple faces
        with patch.object(validator, '_detect_faces', return_value=[(100, 100, 150, 150), (200, 200, 150, 150)]):
            result = await validator.validate_image(mock_image_bytes, 123456789)

            assert result['valid'] is False
            assert result['error'] == 'multiple_faces'

    def test_image_quality_check(self):
        """Test image quality validation."""
        validator = ImageValidator()

        # Test with low resolution image
        small_image = np.ones((100, 100, 3), dtype=np.uint8) * 255
        result = validator._check_image_quality(small_image)
        assert result['sufficient'] is False
        assert 'resolution too low' in result['message']

        # Test with dark image
        dark_image = np.ones((500, 500, 3), dtype=np.uint8) * 10
        result = validator._check_image_quality(dark_image)
        assert result['sufficient'] is False
        assert 'too dark' in result['message']

        # Test with good image
        good_image = np.ones((500, 500, 3), dtype=np.uint8) * 128
        result = validator._check_image_quality(good_image)
        assert result['sufficient'] is True


class TestRetryHandler:
    """Test retry logic and circuit breaker."""

    @pytest.mark.asyncio
    async def test_retry_success_first_attempt(self):
        """Test successful call on first attempt."""
        mock_func = AsyncMock(return_value="success")

        result = await retry_with_backoff(mock_func, max_retries=3)

        assert result == "success"
        mock_func.assert_called_once()

    @pytest.mark.asyncio
    async def test_retry_success_after_failures(self):
        """Test successful call after initial failures."""
        mock_func = AsyncMock(side_effect=[Exception("fail"), Exception("fail"), "success"])

        result = await retry_with_backoff(
            mock_func,
            max_retries=3,
            initial_delay=0.01,  # Fast for testing
            retriable_exceptions=(Exception,)
        )

        assert result == "success"
        assert mock_func.call_count == 3

    @pytest.mark.asyncio
    async def test_retry_exhausted(self):
        """Test when all retries are exhausted."""
        mock_func = AsyncMock(side_effect=Exception("fail"))

        with pytest.raises(Exception) as exc_info:
            await retry_with_backoff(
                mock_func,
                max_retries=2,
                initial_delay=0.01,
                retriable_exceptions=(Exception,)
            )

        assert str(exc_info.value) == "fail"
        assert mock_func.call_count == 3  # Initial + 2 retries

    def test_circuit_breaker_opens_after_failures(self):
        """Test circuit breaker opens after threshold failures."""
        breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=60)

        # Simulate failures
        for _ in range(3):
            with pytest.raises(Exception):
                breaker.call(lambda: (_ for _ in ()).throw(Exception("fail")))

        assert breaker.state == "OPEN"

        # Next call should fail immediately
        with pytest.raises(Exception) as exc_info:
            breaker.call(lambda: "success")

        assert "Circuit breaker is OPEN" in str(exc_info.value)

    def test_circuit_breaker_recovery(self):
        """Test circuit breaker recovery after timeout."""
        breaker = CircuitBreaker(failure_threshold=2, recovery_timeout=0.1)

        # Cause circuit to open
        for _ in range(2):
            with pytest.raises(Exception):
                breaker.call(lambda: (_ for _ in ()).throw(Exception("fail")))

        assert breaker.state == "OPEN"

        # Wait for recovery timeout
        import time
        time.sleep(0.2)

        # Should enter HALF_OPEN and succeed
        result = breaker.call(lambda: "success")
        assert result == "success"
        assert breaker.state == "CLOSED"


class TestGPTAnalyzer:
    """Test GPT analyzer with mocked API calls."""

    @pytest.mark.asyncio
    async def test_analyze_image_success(self, mock_image_bytes):
        """Test successful image analysis."""
        analyzer = GPTAnalyzer()

        # Mock the OpenAI client
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Analysis result"))]
        mock_response.usage.total_tokens = 1000

        with patch.object(analyzer.client.chat.completions, 'create', AsyncMock(return_value=mock_response)):
            with patch.object(analyzer, '_parse_analysis', return_value={'risk_level': 'MEDIUM'}):
                result = await analyzer.analyze_image(mock_image_bytes, 123456789)

                assert result['success'] is True
                assert result['raw_analysis'] == "Analysis result"
                assert result['structured_data']['risk_level'] == 'MEDIUM'

    @pytest.mark.asyncio
    async def test_analyze_image_rate_limit(self, mock_image_bytes):
        """Test handling of rate limit errors."""
        analyzer = GPTAnalyzer()

        from openai import RateLimitError

        with patch.object(analyzer.client.chat.completions, 'create', AsyncMock(side_effect=RateLimitError("Rate limit exceeded", response=None, body=None))):
            result = await analyzer.analyze_image(mock_image_bytes, 123456789)

            assert result['success'] is False
            assert result['error_type'] == 'rate_limit'
            assert 'Rate limit exceeded' in result['error']


class TestMessageHandler:
    """Test message handler integration."""

    @pytest.mark.asyncio
    async def test_handle_photo_success(self, mock_update, mock_context, mock_image_bytes):
        """Test successful photo processing."""

        # Mock dependencies
        with patch('bot.handlers.messages.rate_limiter.check_limit', AsyncMock(return_value=(True, 3))):
            with patch('bot.handlers.messages.image_validator.validate_image', AsyncMock(return_value={'valid': True, 'face_count': 1})):
                with patch('bot.handlers.messages.gpt_analyzer.analyze_image', AsyncMock(return_value={
                    'success': True,
                    'raw_analysis': 'Test analysis',
                    'structured_data': {'risk_level': 'LOW', 'confidence_score': 85}
                })):
                    with patch('bot.handlers.messages.report_generator.format_telegram_message', AsyncMock(return_value={
                        'text': 'Formatted report',
                        'keyboard': None
                    })):
                        with patch('bot.handlers.messages.supabase_client.save_analysis', AsyncMock()):
                            with patch('bot.handlers.messages.rate_limiter.record_usage', AsyncMock()):

                                # Mock download_to_memory to write test data
                                async def mock_download(buffer):
                                    buffer.write(mock_image_bytes)

                                mock_update.message.photo[0].get_file.return_value.download_to_memory = mock_download

                                # Create mock processing message
                                processing_msg = Mock()
                                processing_msg.edit_text = AsyncMock()
                                processing_msg.delete = AsyncMock()
                                mock_update.message.reply_text.return_value = processing_msg

                                # Run handler
                                await handle_photo(mock_update, mock_context)

                                # Verify success flow
                                assert mock_update.message.reply_text.call_count >= 2  # Processing + result
                                processing_msg.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_photo_validation_failure(self, mock_update, mock_context, mock_image_bytes):
        """Test photo processing with validation failure."""

        with patch('bot.handlers.messages.rate_limiter.check_limit', AsyncMock(return_value=(True, 3))):
            with patch('bot.handlers.messages.image_validator.validate_image', AsyncMock(return_value={
                'valid': False,
                'error': 'no_face',
                'message': 'No face detected'
            })):
                # Mock download_to_memory
                async def mock_download(buffer):
                    buffer.write(mock_image_bytes)

                mock_update.message.photo[0].get_file.return_value.download_to_memory = mock_download

                # Create mock processing message
                processing_msg = Mock()
                processing_msg.edit_text = AsyncMock()
                mock_update.message.reply_text.return_value = processing_msg

                # Run handler
                await handle_photo(mock_update, mock_context)

                # Verify error message was sent
                processing_msg.edit_text.assert_called_once()
                args = processing_msg.edit_text.call_args[0]
                assert 'face' in args[0].lower()  # Check error message contains face-related text


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])