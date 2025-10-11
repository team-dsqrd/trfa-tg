"""
Image validation module for facial detection and quality checks.
"""

import io
from typing import Tuple, Optional, Dict
import cv2
import numpy as np
from PIL import Image
import structlog

from bot.config import settings


logger = structlog.get_logger()


class ImageValidator:
    """Validates images for facial analysis."""
    
    def __init__(self):
        """Initialize the image validator with face detection models."""
        # Load face detection classifier
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.profile_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_profileface.xml'
        )
        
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
        Load image from bytes into OpenCV format.
        
        Args:
            image_bytes: Raw image bytes
            
        Returns:
            OpenCV image array or None if failed
        """
        try:
            # Convert bytes to numpy array
            nparr = np.frombuffer(image_bytes, np.uint8)
            
            # Decode image
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                # Try with PIL as fallback
                pil_image = Image.open(io.BytesIO(image_bytes))
                
                # Convert to RGB if necessary
                if pil_image.mode != 'RGB':
                    pil_image = pil_image.convert('RGB')
                
                # Convert to OpenCV format
                image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            
            return image
            
        except Exception as e:
            logger.error("Failed to load image", error=str(e))
            return None
    
    def _check_image_quality(self, image: np.ndarray) -> Dict[str, any]:
        """
        Check if image quality is sufficient for analysis.
        
        Args:
            image: OpenCV image array
            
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
        
        # Check if image is too blurry using Laplacian variance
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Threshold for blur detection
        blur_threshold = 100
        if laplacian_var < blur_threshold:
            return {
                "sufficient": False,
                "score": laplacian_var,
                "message": "Image is too blurry. Please upload a clearer photo."
            }
        
        # Check brightness
        mean_brightness = np.mean(gray)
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
        quality_score = min(100, (laplacian_var / 5))  # Normalize to 0-100
        
        return {
            "sufficient": True,
            "score": quality_score,
            "message": "Image quality is sufficient"
        }
    
    def _detect_faces(self, image: np.ndarray) -> list:
        """
        Detect faces in the image.
        
        Args:
            image: OpenCV image array
            
        Returns:
            List of face rectangles (x, y, w, h)
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Detect frontal faces
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(50, 50)
        )
        
        # If no frontal faces, try profile faces
        if len(faces) == 0:
            faces = self.profile_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(50, 50)
            )
        
        return faces.tolist() if len(faces) > 0 else []
    
    def _extract_face_region(
        self,
        image: np.ndarray,
        face_rect: Tuple[int, int, int, int]
    ) -> Dict[str, int]:
        """
        Extract face region with some padding.
        
        Args:
            image: OpenCV image array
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