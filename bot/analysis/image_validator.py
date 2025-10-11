"""
Image validation module for facial detection and quality checks.
"""

import io
from typing import Tuple, Optional, Dict
import numpy as np
from PIL import Image, ImageFilter, ImageStat
import structlog

from bot.config import settings

# Try to import MediaPipe, fall back to PIL-only detection if it fails
try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError as e:
    MEDIAPIPE_AVAILABLE = False
    mp = None


logger = structlog.get_logger()


class ImageValidator:
    """Validates images for facial analysis."""

    def __init__(self):
        """Initialize the image validator with face detection."""
        # Initialize face detection (MediaPipe if available, otherwise PIL-only)
        if MEDIAPIPE_AVAILABLE:
            try:
                self.mp_face_detection = mp.solutions.face_detection
                self.face_detection = self.mp_face_detection.FaceDetection(
                    model_selection=1,  # Full range model
                    min_detection_confidence=0.5
                )
                self.detection_method = "mediapipe"
            except Exception as e:
                logger.warning(f"MediaPipe initialization failed: {e}, falling back to PIL")
                self.face_detection = None
                self.detection_method = "pil"
        else:
            logger.info("MediaPipe not available, using PIL-only face detection")
            self.face_detection = None
            self.detection_method = "pil"
        
    async def validate_image(
        self,
        image_bytes: bytes,
        user_id: int
    ) -> Dict[str, any]:
        """
        Validate an image for facial analysis.
        
        Args:
            image_bytes: Raw image data
            user_id: Telegram user ID for logging
            
        Returns:
            Validation result dictionary
        """
        try:
            # Check file size
            size_mb = len(image_bytes) / (1024 * 1024)
            if size_mb > settings.max_image_size_mb:
                return {
                    "valid": False,
                    "error": "image_too_large",
                    "message": f"Image size {size_mb:.1f}MB exceeds maximum {settings.max_image_size_mb}MB"
                }
            
            # Load image
            image = self._load_image(image_bytes)
            if image is None:
                return {
                    "valid": False,
                    "error": "invalid_image",
                    "message": "Could not process image file"
                }
            
            # Check image quality
            quality_check = self._check_image_quality(image)
            if not quality_check["sufficient"]:
                return {
                    "valid": False,
                    "error": "low_quality",
                    "message": quality_check["message"]
                }
            
            # Detect faces
            faces = self._detect_faces(image)
            
            if len(faces) == 0:
                return {
                    "valid": False,
                    "error": "no_face",
                    "message": "No face detected in the image"
                }
            
            if len(faces) > 1:
                return {
                    "valid": False,
                    "error": "multiple_faces",
                    "message": f"Multiple faces detected ({len(faces)}). Please upload a photo with one person only."
                }
            
            # Get face region for additional validation
            face_region = self._extract_face_region(image, faces[0])
            
            logger.info(
                "Image validation successful",
                user_id=user_id,
                image_size=f"{image.shape[1]}x{image.shape[0]}",
                face_count=len(faces)
            )
            
            return {
                "valid": True,
                "face_count": len(faces),
                "face_region": face_region,
                "image_dimensions": (image.shape[1], image.shape[0]),
                "quality_score": quality_check["score"]
            }
            
        except Exception as e:
            logger.error(
                "Image validation error",
                user_id=user_id,
                error=str(e),
                exc_info=e
            )
            return {
                "valid": False,
                "error": "processing_error",
                "message": "Failed to process image"
            }
    
    def _load_image(self, image_bytes: bytes) -> Optional[np.ndarray]:
        """
        Load image from bytes into RGB numpy array format for MediaPipe.

        Args:
            image_bytes: Raw image bytes

        Returns:
            RGB numpy array or None if failed
        """
        try:
            # Load with PIL
            pil_image = Image.open(io.BytesIO(image_bytes))

            # Convert to RGB if necessary
            if pil_image.mode != 'RGB':
                pil_image = pil_image.convert('RGB')

            # Convert to numpy array (RGB format for MediaPipe)
            image = np.array(pil_image)

            return image

        except Exception as e:
            logger.error("Failed to load image", error=str(e))
            return None
    
    def _check_image_quality(self, image: np.ndarray) -> Dict[str, any]:
        """
        Check if image quality is sufficient for analysis.

        Args:
            image: RGB numpy array

        Returns:
            Quality check result
        """
        height, width = image.shape[:2]

        # Minimum resolution check
        min_dimension = 200
        if width < min_dimension or height < min_dimension:
            return {
                "sufficient": False,
                "score": 0,
                "message": f"Image resolution too low ({width}x{height}). Minimum {min_dimension}px required."
            }

        # Convert to PIL for quality checks
        pil_image = Image.fromarray(image)

        # Convert to grayscale for analysis
        gray_image = pil_image.convert('L')
        gray_array = np.array(gray_image)

        # Check if image is too blurry using variance of Laplacian
        # Using numpy-based Laplacian instead of OpenCV
        kernel = np.array([[0, -1, 0], [-1, 4, -1], [0, -1, 0]])
        laplacian = np.abs(np.convolve(gray_array.flatten(), kernel.flatten(), mode='same'))
        laplacian_var = np.var(laplacian)

        # Threshold for blur detection
        blur_threshold = 50  # Adjusted for numpy-based calculation
        if laplacian_var < blur_threshold:
            return {
                "sufficient": False,
                "score": laplacian_var,
                "message": "Image is too blurry. Please upload a clearer photo."
            }

        # Check brightness
        mean_brightness = np.mean(gray_array)
        if mean_brightness < 40:
            return {
                "sufficient": False,
                "score": mean_brightness,
                "message": "Image is too dark. Please upload a photo with better lighting."
            }

        if mean_brightness > 220:
            return {
                "sufficient": False,
                "score": mean_brightness,
                "message": "Image is overexposed. Please upload a photo with better lighting."
            }

        # Calculate overall quality score
        quality_score = min(100, (laplacian_var / 2))  # Normalize to 0-100

        return {
            "sufficient": True,
            "score": quality_score,
            "message": "Image quality is sufficient"
        }
    
    def _detect_faces(self, image: np.ndarray) -> list:
        """
        Detect faces in the image using MediaPipe or PIL fallback.

        Args:
            image: RGB numpy array

        Returns:
            List of face bounding boxes (x, y, w, h)
        """
        if self.detection_method == "mediapipe" and self.face_detection:
            return self._detect_faces_mediapipe(image)
        else:
            return self._detect_faces_pil_fallback(image)

    def _detect_faces_mediapipe(self, image: np.ndarray) -> list:
        """
        Detect faces using MediaPipe.
        """
        try:
            # MediaPipe expects RGB format
            results = self.face_detection.process(image)

            faces = []
            if results.detections:
                height, width = image.shape[:2]

                for detection in results.detections:
                    bbox = detection.location_data.relative_bounding_box

                    # Convert normalized coordinates to pixel coordinates
                    x = int(bbox.xmin * width)
                    y = int(bbox.ymin * height)
                    w = int(bbox.width * width)
                    h = int(bbox.height * height)

                    # Ensure coordinates are within image bounds
                    x = max(0, x)
                    y = max(0, y)
                    w = min(w, width - x)
                    h = min(h, height - y)

                    faces.append([x, y, w, h])

            return faces

        except Exception as e:
            logger.error("MediaPipe face detection failed", error=str(e))
            # Fall back to PIL method
            return self._detect_faces_pil_fallback(image)

    def _detect_faces_pil_fallback(self, image: np.ndarray) -> list:
        """
        Simple face detection fallback using PIL and basic image analysis.
        This is a simplified approach for cloud deployment where MediaPipe fails.
        """
        try:
            height, width = image.shape[:2]

            # Convert to PIL Image
            pil_image = Image.fromarray(image)

            # Very basic "face detection" - assume image center contains a face
            # This is a simplified approach that assumes the photo is a portrait
            # In production, you might use a different cloud-based face detection API

            # Estimate face region as center 60% of image
            face_width = int(width * 0.6)
            face_height = int(height * 0.6)
            face_x = int((width - face_width) / 2)
            face_y = int((height - face_height) / 2)

            # Basic validation: check if center region has reasonable contrast
            center_region = pil_image.crop((
                face_x, face_y,
                face_x + face_width, face_y + face_height
            ))

            # Convert to grayscale and check if there's sufficient detail
            gray_center = center_region.convert('L')
            pixel_values = list(gray_center.getdata())

            if len(pixel_values) > 0:
                mean_brightness = sum(pixel_values) / len(pixel_values)
                brightness_variance = sum((p - mean_brightness) ** 2 for p in pixel_values) / len(pixel_values)

                # If there's sufficient contrast, assume there's a face
                if brightness_variance > 200:  # Threshold for sufficient detail
                    return [[face_x, face_y, face_width, face_height]]

            # No face detected
            return []

        except Exception as e:
            logger.error("PIL fallback face detection failed", error=str(e))
            return []
    
    def _extract_face_region(
        self,
        image: np.ndarray,
        face_rect: Tuple[int, int, int, int]
    ) -> Dict[str, int]:
        """
        Extract face region with some padding.

        Args:
            image: RGB numpy array
            face_rect: Face rectangle (x, y, w, h)

        Returns:
            Face region coordinates
        """
        x, y, w, h = face_rect
        height, width = image.shape[:2]

        # Add 20% padding around face
        padding = 0.2
        x_pad = int(w * padding)
        y_pad = int(h * padding)

        # Calculate padded coordinates
        x1 = max(0, x - x_pad)
        y1 = max(0, y - y_pad)
        x2 = min(width, x + w + x_pad)
        y2 = min(height, y + h + y_pad)

        return {
            "x1": x1,
            "y1": y1,
            "x2": x2,
            "y2": y2,
            "width": x2 - x1,
            "height": y2 - y1
        }
    
    async def check_gender_detection(
        self,
        image_bytes: bytes
    ) -> Optional[str]:
        """
        Basic gender detection (optional enhancement).
        
        Args:
            image_bytes: Raw image data
            
        Returns:
            Detected gender or None
        """
        # This is a placeholder for gender detection
        # In production, you might use a pre-trained model
        # For now, we'll skip this check
        return None


# Create singleton instance
image_validator = ImageValidator()