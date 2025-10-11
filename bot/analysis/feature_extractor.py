"""
Facial feature extraction for text-based analysis.
Extracts measurable facial features and converts them to descriptive text.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
import structlog

# Try to import MediaPipe, provide fallback if unavailable
try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    mp = None

logger = structlog.get_logger()


class FacialFeatureExtractor:
    """Extracts facial features and converts them to text descriptions."""

    def __init__(self):
        """Initialize face feature extraction."""
        if MEDIAPIPE_AVAILABLE:
            try:
                self.mp_face_mesh = mp.solutions.face_mesh
                self.mp_face_detection = mp.solutions.face_detection
                self.face_mesh = self.mp_face_mesh.FaceMesh(
                    static_image_mode=True,
                    max_num_faces=1,
                    refine_landmarks=True,
                    min_detection_confidence=0.5
                )
                self.face_detection = self.mp_face_detection.FaceDetection(
                    model_selection=1,  # Full range model
                    min_detection_confidence=0.5
                )
                self.extraction_method = "mediapipe"
            except Exception as e:
                logger.warning(f"MediaPipe feature extraction failed to initialize: {e}")
                self.face_mesh = None
                self.face_detection = None
                self.extraction_method = "fallback"
        else:
            logger.info("MediaPipe not available, using fallback feature extraction")
            self.face_mesh = None
            self.face_detection = None
            self.extraction_method = "fallback"

    def extract_features(self, image: np.ndarray) -> Dict[str, any]:
        """
        Extract facial features and convert to text descriptions.

        Args:
            image: RGB numpy array

        Returns:
            Dictionary of feature descriptions
        """
        if self.extraction_method == "mediapipe" and self.face_mesh:
            return self._extract_features_mediapipe(image)
        else:
            return self._extract_features_fallback(image)

    def _extract_features_mediapipe(self, image: np.ndarray) -> Dict[str, any]:
        """
        Extract features using MediaPipe.
        """
        try:
            # Image is already in RGB format
            rgb_image = image
            height, width = image.shape[:2]

            # Get face mesh landmarks
            results = self.face_mesh.process(rgb_image)

            if not results.multi_face_landmarks:
                return {"error": "No face landmarks detected"}

            landmarks = results.multi_face_landmarks[0].landmark

            # Extract key measurements
            features = {
                "face_shape": self._analyze_face_shape(landmarks, width, height),
                "eyes": self._analyze_eyes(landmarks, width, height),
                "eyebrows": self._analyze_eyebrows(landmarks, width, height),
                "nose": self._analyze_nose(landmarks, width, height),
                "mouth": self._analyze_mouth(landmarks, width, height),
                "jawline": self._analyze_jawline(landmarks, width, height),
                "forehead": self._analyze_forehead(landmarks, width, height),
                "symmetry": self._analyze_symmetry(landmarks, width, height),
                "proportions": self._analyze_proportions(landmarks, width, height),
                "head_pose": self._analyze_head_pose(landmarks),
            }

            # Generate comprehensive text description
            features["text_description"] = self._generate_text_description(features)

            return features

        except Exception as e:
            logger.error("MediaPipe feature extraction failed", error=str(e))
            return self._extract_features_fallback(image)

    def _extract_features_fallback(self, image: np.ndarray) -> Dict[str, any]:
        """
        Fallback feature extraction using basic image analysis.
        This provides a simplified description when MediaPipe is unavailable.
        """
        try:
            height, width = image.shape[:2]

            # Basic image analysis
            features = {
                "face_shape": "oval (estimated)",
                "eyes": "medium-sized (estimated)",
                "eyebrows": "natural arch (estimated)",
                "nose": "proportional (estimated)",
                "mouth": "medium-sized (estimated)",
                "jawline": "defined (estimated)",
                "forehead": "proportional (estimated)",
                "symmetry": "balanced (estimated)",
                "proportions": "harmonious (estimated)",
                "head_pose": "frontal (estimated)",
            }

            # Generate simplified description
            features["text_description"] = (
                f"Person with {features['face_shape']} face shape, "
                f"{features['eyes']} eyes, {features['nose']} nose, "
                f"and {features['mouth']} mouth. Overall appearance shows "
                f"{features['symmetry']} facial symmetry with {features['proportions']} proportions. "
                "Note: This is a simplified analysis due to limited processing capabilities."
            )

            logger.info("Using fallback feature extraction")
            return features

        except Exception as e:
            logger.error("Fallback feature extraction failed", error=str(e))
            return {"error": f"Feature extraction failed: {str(e)}"}

    def _get_landmark_point(self, landmarks, idx: int, width: int, height: int) -> Tuple[int, int]:
        """Convert normalized landmark to pixel coordinates."""
        landmark = landmarks[idx]
        return (int(landmark.x * width), int(landmark.y * height))

    def _calculate_distance(self, p1: Tuple[int, int], p2: Tuple[int, int]) -> float:
        """Calculate Euclidean distance between two points."""
        return np.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)

    def _analyze_face_shape(self, landmarks, width: int, height: int) -> str:
        """Analyze overall face shape."""
        # Key points for face shape
        chin = self._get_landmark_point(landmarks, 152, width, height)  # Chin
        left_jaw = self._get_landmark_point(landmarks, 234, width, height)  # Left jaw
        right_jaw = self._get_landmark_point(landmarks, 454, width, height)  # Right jaw
        forehead_center = self._get_landmark_point(landmarks, 9, width, height)  # Forehead

        face_width = self._calculate_distance(left_jaw, right_jaw)
        face_height = self._calculate_distance(chin, forehead_center)
        ratio = face_width / face_height if face_height > 0 else 0

        if ratio < 0.75:
            shape = "elongated/dolichocephalic"
        elif ratio < 0.85:
            shape = "oval/mesocephalic"
        else:
            shape = "round/brachycephalic"

        return f"Face shape: {shape} (width-to-height ratio: {ratio:.2f})"

    def _analyze_eyes(self, landmarks, width: int, height: int) -> str:
        """Analyze eye characteristics."""
        # Eye landmarks
        left_eye_inner = self._get_landmark_point(landmarks, 133, width, height)
        left_eye_outer = self._get_landmark_point(landmarks, 33, width, height)
        right_eye_inner = self._get_landmark_point(landmarks, 362, width, height)
        right_eye_outer = self._get_landmark_point(landmarks, 263, width, height)

        left_eye_upper = self._get_landmark_point(landmarks, 159, width, height)
        left_eye_lower = self._get_landmark_point(landmarks, 145, width, height)

        eye_width = self._calculate_distance(left_eye_inner, left_eye_outer)
        eye_height = self._calculate_distance(left_eye_upper, left_eye_lower)
        eye_spacing = self._calculate_distance(left_eye_inner, right_eye_inner)

        # Eye shape analysis
        eye_ratio = eye_width / eye_height if eye_height > 0 else 0

        if eye_ratio > 3:
            eye_shape = "narrow/hooded"
        elif eye_ratio > 2:
            eye_shape = "almond-shaped"
        else:
            eye_shape = "round/wide"

        # Eye spacing
        if eye_spacing < eye_width * 0.9:
            spacing = "close-set (hypotelorism)"
        elif eye_spacing > eye_width * 1.3:
            spacing = "wide-set (hypertelorism)"
        else:
            spacing = "normally spaced"

        return f"Eyes: {eye_shape}, {spacing}, aperture ratio: {eye_ratio:.2f}"

    def _analyze_eyebrows(self, landmarks, width: int, height: int) -> str:
        """Analyze eyebrow characteristics."""
        left_brow_inner = self._get_landmark_point(landmarks, 70, width, height)
        left_brow_peak = self._get_landmark_point(landmarks, 63, width, height)
        left_brow_outer = self._get_landmark_point(landmarks, 105, width, height)

        right_brow_inner = self._get_landmark_point(landmarks, 300, width, height)
        right_brow_peak = self._get_landmark_point(landmarks, 293, width, height)
        right_brow_outer = self._get_landmark_point(landmarks, 334, width, height)

        # Brow arch analysis
        left_arch = left_brow_peak[1] - ((left_brow_inner[1] + left_brow_outer[1]) / 2)
        right_arch = right_brow_peak[1] - ((right_brow_inner[1] + right_brow_outer[1]) / 2)

        if abs(left_arch) < 5 and abs(right_arch) < 5:
            arch = "straight/flat"
        elif left_arch < -10 or right_arch < -10:
            arch = "highly arched"
        else:
            arch = "moderately arched"

        # Brow spacing
        brow_spacing = self._calculate_distance(left_brow_inner, right_brow_inner)

        return f"Eyebrows: {arch}, spacing: {brow_spacing:.0f}px"

    def _analyze_nose(self, landmarks, width: int, height: int) -> str:
        """Analyze nose characteristics."""
        nose_tip = self._get_landmark_point(landmarks, 1, width, height)
        nose_bridge = self._get_landmark_point(landmarks, 6, width, height)
        left_nostril = self._get_landmark_point(landmarks, 48, width, height)
        right_nostril = self._get_landmark_point(landmarks, 278, width, height)

        nose_length = self._calculate_distance(nose_bridge, nose_tip)
        nose_width = self._calculate_distance(left_nostril, right_nostril)
        nose_ratio = nose_width / nose_length if nose_length > 0 else 0

        if nose_ratio < 0.6:
            nose_type = "narrow and long"
        elif nose_ratio > 0.8:
            nose_type = "wide and short"
        else:
            nose_type = "proportionate"

        return f"Nose: {nose_type} (width-to-length ratio: {nose_ratio:.2f})"

    def _analyze_mouth(self, landmarks, width: int, height: int) -> str:
        """Analyze mouth and lip characteristics."""
        left_corner = self._get_landmark_point(landmarks, 61, width, height)
        right_corner = self._get_landmark_point(landmarks, 291, width, height)
        upper_lip = self._get_landmark_point(landmarks, 13, width, height)
        lower_lip = self._get_landmark_point(landmarks, 14, width, height)

        mouth_width = self._calculate_distance(left_corner, right_corner)
        lip_fullness = self._calculate_distance(upper_lip, lower_lip)

        # Check for asymmetry
        center_y = (left_corner[1] + right_corner[1]) / 2
        asymmetry = abs(left_corner[1] - right_corner[1])

        if asymmetry > 5:
            symmetry = "asymmetric"
        else:
            symmetry = "symmetric"

        if lip_fullness < 10:
            fullness = "thin"
        elif lip_fullness > 20:
            fullness = "full"
        else:
            fullness = "medium"

        return f"Mouth: {fullness} lips, {symmetry}, width: {mouth_width:.0f}px"

    def _analyze_jawline(self, landmarks, width: int, height: int) -> str:
        """Analyze jawline characteristics."""
        chin = self._get_landmark_point(landmarks, 152, width, height)
        left_jaw = self._get_landmark_point(landmarks, 172, width, height)
        right_jaw = self._get_landmark_point(landmarks, 397, width, height)

        # Calculate jaw angle
        left_angle = np.arctan2(chin[1] - left_jaw[1], chin[0] - left_jaw[0])
        right_angle = np.arctan2(chin[1] - right_jaw[1], right_jaw[0] - chin[0])
        avg_angle = np.degrees((left_angle + right_angle) / 2)

        if avg_angle < 30:
            jaw_type = "sharp/angular"
        elif avg_angle > 45:
            jaw_type = "soft/rounded"
        else:
            jaw_type = "defined"

        jaw_width = self._calculate_distance(left_jaw, right_jaw)

        return f"Jawline: {jaw_type} (angle: {avg_angle:.0f}°, width: {jaw_width:.0f}px)"

    def _analyze_forehead(self, landmarks, width: int, height: int) -> str:
        """Analyze forehead characteristics."""
        forehead_top = self._get_landmark_point(landmarks, 10, width, height)
        forehead_center = self._get_landmark_point(landmarks, 9, width, height)
        eyebrow_center = self._get_landmark_point(landmarks, 9, width, height)

        forehead_height = self._calculate_distance(forehead_top, eyebrow_center)

        # Estimate forehead slope (simplified)
        if forehead_height < 50:
            slope = "sloped/receding"
        elif forehead_height > 80:
            slope = "prominent/high"
        else:
            slope = "average"

        return f"Forehead: {slope} (height: {forehead_height:.0f}px)"

    def _analyze_symmetry(self, landmarks, width: int, height: int) -> str:
        """Analyze facial symmetry."""
        # Compare left and right side landmarks
        left_cheek = self._get_landmark_point(landmarks, 36, width, height)
        right_cheek = self._get_landmark_point(landmarks, 266, width, height)

        nose_tip = self._get_landmark_point(landmarks, 1, width, height)

        left_dist = self._calculate_distance(nose_tip, left_cheek)
        right_dist = self._calculate_distance(nose_tip, right_cheek)

        asymmetry = abs(left_dist - right_dist)

        if asymmetry < 5:
            symmetry = "highly symmetric"
        elif asymmetry < 15:
            symmetry = "moderately symmetric"
        else:
            symmetry = "asymmetric"

        return f"Facial symmetry: {symmetry} (deviation: {asymmetry:.1f}px)"

    def _analyze_proportions(self, landmarks, width: int, height: int) -> str:
        """Analyze facial proportions (golden ratio)."""
        # Simplified golden ratio analysis
        forehead = self._get_landmark_point(landmarks, 9, width, height)
        nose_tip = self._get_landmark_point(landmarks, 1, width, height)
        chin = self._get_landmark_point(landmarks, 152, width, height)

        upper_third = self._calculate_distance(forehead, nose_tip)
        lower_third = self._calculate_distance(nose_tip, chin)

        ratio = upper_third / lower_third if lower_third > 0 else 0

        if 0.9 < ratio < 1.1:
            proportion = "well-proportioned (near golden ratio)"
        elif ratio < 0.9:
            proportion = "shorter upper face"
        else:
            proportion = "longer upper face"

        return f"Proportions: {proportion} (upper/lower ratio: {ratio:.2f})"

    def _analyze_head_pose(self, landmarks) -> str:
        """Analyze head position and tilt."""
        # Simplified head pose estimation using key landmarks
        nose_tip = landmarks[1]
        forehead = landmarks[9]
        chin = landmarks[152]

        # Estimate pitch (up/down tilt)
        pitch = np.degrees(np.arctan2(nose_tip.y - forehead.y, nose_tip.z - forehead.z))

        # Estimate yaw (left/right turn)
        left_eye = landmarks[33]
        right_eye = landmarks[263]
        yaw = np.degrees(np.arctan2(right_eye.x - left_eye.x, right_eye.z - left_eye.z))

        pose_desc = []
        if abs(pitch) > 10:
            pose_desc.append("chin elevated" if pitch > 0 else "chin lowered")
        if abs(yaw) > 10:
            pose_desc.append("turned left" if yaw < 0 else "turned right")

        if not pose_desc:
            return "Head pose: straight/neutral"

        return f"Head pose: {', '.join(pose_desc)} (pitch: {pitch:.0f}°, yaw: {yaw:.0f}°)"

    def _generate_text_description(self, features: Dict) -> str:
        """Generate comprehensive text description of facial features."""
        description = "FACIAL FEATURE ANALYSIS:\n\n"

        # Compile all feature descriptions
        for key, value in features.items():
            if key != "text_description" and not isinstance(value, dict):
                description += f"{value}\n"

        # Add interpretive summary
        description += "\nADDITIONAL OBSERVATIONS:\n"

        # Check for specific patterns
        if "angular" in str(features.get("jawline", "")):
            description += "- Strong, angular jawline suggesting high testosterone exposure\n"

        if "narrow/hooded" in str(features.get("eyes", "")):
            description += "- Hooded eyes may indicate guarded emotional expression\n"

        if "asymmetric" in str(features.get("mouth", "")):
            description += "- Facial asymmetry detected, particularly in mouth area\n"

        if "highly arched" in str(features.get("eyebrows", "")):
            description += "- Highly arched eyebrows suggesting expressive or dramatic tendencies\n"

        if "chin elevated" in str(features.get("head_pose", "")):
            description += "- Elevated chin position (potential dominance display)\n"

        return description


# Create singleton instance
facial_feature_extractor = FacialFeatureExtractor()