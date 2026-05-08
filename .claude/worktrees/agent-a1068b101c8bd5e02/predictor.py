import cv2
import mediapipe as mp
from image_processor import ImageProcessor
from config import CONFIDENCE_THRESHOLD, GESTURE_LABELS


class Predictor:
    """Gesture predictor based on MediaPipe Hands pretrained model."""

    # MediaPipe hand landmark indices
    THUMB_TIP = 4
    THUMB_IP = 3
    THUMB_MCP = 2
    INDEX_TIP = 8
    INDEX_PIP = 6
    MIDDLE_TIP = 12
    MIDDLE_PIP = 10
    RING_TIP = 16
    RING_PIP = 14
    PINKY_TIP = 20
    PINKY_PIP = 18
    WRIST = 0

    def __init__(self, confidence_threshold=CONFIDENCE_THRESHOLD):
        """Initialize MediaPipe Hands (static image mode).

        Args:
            confidence_threshold: Minimum hand detection confidence.
        """
        self.hands = mp.solutions.hands.Hands(
            static_image_mode=True,
            max_num_hands=1,
            min_detection_confidence=confidence_threshold,
        )
        self.processor = ImageProcessor()

    def predict(self, image_path):
        """Perform gesture prediction on a static image.

        Args:
            image_path: Path to the image file.

        Returns:
            tuple: (gesture_name, confidence)
                gesture_name: Gesture name string.
                confidence: Confidence value 0.0-1.0.
        """
        image = self.processor.read_image(image_path)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self.hands.process(image_rgb)

        if not results.multi_hand_landmarks:
            return ("unknown", 0.0)

        landmarks = results.multi_hand_landmarks[0]
        handedness = results.multi_handedness[0].classification[0].label
        detection_score = results.multi_handedness[0].classification[0].score

        gesture_name = self._classify_landmarks(landmarks, handedness)
        confidence = detection_score * (1.0 if gesture_name != "unknown" else 0.0)

        return (gesture_name, round(confidence, 4))

    def predict_from_frame(self, frame_rgb, results):
        """Predict gesture from existing MediaPipe results (for real-time recognition).

        Args:
            frame_rgb: Frame in RGB format.
            results: MediaPipe Hands processing results.

        Returns:
            tuple: (gesture_name, confidence)
        """
        if not results.multi_hand_landmarks:
            return ("unknown", 0.0)

        landmarks = results.multi_hand_landmarks[0]
        handedness = results.multi_handedness[0].classification[0].label
        detection_score = results.multi_handedness[0].classification[0].score

        gesture_name = self._classify_landmarks(landmarks, handedness)
        confidence = detection_score * (1.0 if gesture_name != "unknown" else 0.0)

        return (gesture_name, round(confidence, 4))

    def _classify_landmarks(self, landmarks, handedness):
        """Classify gesture based on hand landmarks.

        Args:
            landmarks: MediaPipe 21 hand landmarks.
            handedness: "Left" or "Right".

        Returns:
            str: Gesture name.
        """
        fingers = self._count_extended_fingers(landmarks, handedness)
        extended = sum(fingers.values())

        # All 5 fingers extended -> open_palm
        if extended == 5:
            return "open_palm"

        # 0 fingers -> fist
        if extended == 0:
            return "fist"

        # Only index finger -> point_index
        if fingers["index"] and extended == 1:
            return "point_index"

        # Index + middle -> peace
        if (fingers["index"] and fingers["middle"]
                and not fingers["ring"] and not fingers["pinky"]):
            return "peace"

        # OK gesture: thumb and index touch, other fingers extended
        if self._is_ok_gesture(landmarks, fingers):
            return "ok_gesture"

        # Four gesture: four fingers extended, thumb curled
        if self._is_four_gesture(fingers):
            return "four"

        return "unknown"

    def _is_ok_gesture(self, landmarks, fingers):
        """Check if it's OK gesture (thumb and index form a circle)."""
        lm = landmarks.landmark
        thumb_tip = lm[self.THUMB_TIP]
        index_tip = lm[self.INDEX_TIP]

        dist = ((thumb_tip.x - index_tip.x) ** 2 +
                (thumb_tip.y - index_tip.y) ** 2) ** 0.5

        return (fingers["middle"] and fingers["ring"] and fingers["pinky"]
                and not fingers["thumb"] and dist < 0.05)

    def _is_four_gesture(self, fingers):
        """Check if it's gesture 4 (four fingers extended, thumb curled)."""
        return (fingers["index"] and fingers["middle"] and
                fingers["ring"] and fingers["pinky"] and not fingers["thumb"])

    def _count_extended_fingers(self, landmarks, handedness):
        """Determine whether each finger is extended.

        Thumb: compare tip vs IP joint x-coordinate (considering left/right hand mirroring).
        Other four fingers: compare tip vs PIP joint y-coordinate (tip above = extended).

        Args:
            landmarks: MediaPipe hand landmarks.
            handedness: "Left" or "Right".

        Returns:
            dict: {"thumb": bool, "index": bool, "middle": bool,
                   "ring": bool, "pinky": bool}
        """
        lm = landmarks.landmark

        # Thumb: camera feed is mirrored, so left/right detection is inverted
        if handedness == "Right":
            thumb = lm[self.THUMB_TIP].x < lm[self.THUMB_IP].x
        else:
            thumb = lm[self.THUMB_TIP].x > lm[self.THUMB_IP].x

        # Other four fingers: tip y < PIP y means extended (y-axis points downward)
        index = lm[self.INDEX_TIP].y < lm[self.INDEX_PIP].y
        middle = lm[self.MIDDLE_TIP].y < lm[self.MIDDLE_PIP].y
        ring = lm[self.RING_TIP].y < lm[self.RING_PIP].y
        pinky = lm[self.PINKY_TIP].y < lm[self.PINKY_PIP].y

        return {
            "thumb": thumb,
            "index": index,
            "middle": middle,
            "ring": ring,
            "pinky": pinky,
        }

    def close(self):
        """Release MediaPipe resources."""
        self.hands.close()