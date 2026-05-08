import time
import queue
import threading
import cv2
import mediapipe as mp
from config import (
    CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT,
    CONFIDENCE_THRESHOLD, GESTURE_HOLD_FRAMES,
    GESTURE_COOLDOWN_SECONDS, GESTURE_COMMANDS, GESTURE_CAMERA_LABELS,
)

class GestureRecognizer:
    """Real-time gesture recognizer running in a background thread."""

    # MediaPipe hand landmark indices
    THUMB_TIP, THUMB_IP = 4, 3
    INDEX_TIP, INDEX_PIP = 8, 6
    MIDDLE_TIP, MIDDLE_PIP = 12, 10
    RING_TIP, RING_PIP = 16, 14
    PINKY_TIP, PINKY_PIP = 20, 18

    def __init__(self, command_queue, frame_queue):
        """
        Args:
            command_queue: Output queue for gesture commands.
            frame_queue: Output queue for annotated video frames.
        """
        self.command_queue = command_queue
        self.frame_queue = frame_queue
        self.running = False
        self._thread = None
        self._gesture_history = []
        self._last_command_time = 0.0
        self._last_command_name = ""

    def start(self):
        """Start the recognition thread."""
        if self.running:
            return
        self.running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop the recognition thread."""
        self.running = False
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None

    def _run(self):
        """Main loop: capture frame -> detect hands -> classify gesture -> check stability -> send command."""
        cap = cv2.VideoCapture(CAMERA_INDEX)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)

        if not cap.isOpened():
            print("Error: Cannot open camera")
            self.running = False
            return

        mp_hands = mp.solutions.hands
        hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        mp_draw = mp.solutions.drawing_utils

        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue

            # Horizontal flip (mirror image)
            frame = cv2.flip(frame, 1)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(frame_rgb)

            gesture_name = "unknown"

            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]
                handedness = results.multi_handedness[0].classification[0].label

                # Draw hand landmark points and connections
                mp_draw.draw_landmarks(
                    frame, hand_landmarks, mp.solutions.hands.HAND_CONNECTIONS)

                gesture_name = self._classify_from_landmarks(
                    hand_landmarks, handedness)

            # Display current gesture label at top-left
            label = GESTURE_CAMERA_LABELS.get(gesture_name, "Unknown")
            cv2.putText(frame, label, (10, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)

            # Gesture stability detection: require consistent gesture for N frames
            self._gesture_history.append(gesture_name)
            if len(self._gesture_history) > GESTURE_HOLD_FRAMES:
                self._gesture_history.pop(0)

            if self._is_gesture_stable(gesture_name):
                command = GESTURE_COMMANDS.get(gesture_name)
                if command and self._check_cooldown(gesture_name):
                    try:
                        self.command_queue.put_nowait(command)
                    except queue.Full:
                        pass

            # Send annotated frame to GUI
            try:
                self.frame_queue.put_nowait(frame)
            except queue.Full:
                # Discard old frame and insert new one
                try:
                    self.frame_queue.get_nowait()
                except queue.Empty:
                    pass
                try:
                    self.frame_queue.put_nowait(frame)
                except queue.Full:
                    pass

        cap.release()
        mp_hands.close()

    def _classify_from_landmarks(self, landmarks, handedness):
            """Classify gesture based on hand landmarks."""
            fingers = self._count_extended_fingers(landmarks, handedness)
            extended = sum(fingers.values())

            if extended == 5:
                return "open_palm"
            if extended == 0:
                return "fist"
            if fingers["index"] and extended == 1:
                return "point_index"
            if (fingers["index"] and fingers["middle"]
                    and not fingers["ring"] and not fingers["pinky"]):
                return "peace"
            if self._is_ok_gesture(landmarks, fingers):
                return "ok_gesture"
            if self._is_four_gesture(fingers):
                return "four"

            return "unknown"

    def _is_ok_gesture(self, landmarks, fingers):
        """Check if it's OK gesture (thumb and index form a circle)."""
        lm = landmarks.landmark
        thumb_tip = lm[self.THUMB_TIP]
        index_tip = lm[self.INDEX_TIP]
        thumb_ip = lm[self.THUMB_IP]

        dist = ((thumb_tip.x - index_tip.x) ** 2 +
                (thumb_tip.y - index_tip.y) ** 2) ** 0.5

        return (fingers["middle"] and fingers["ring"] and fingers["pinky"]
                and not fingers["thumb"] and dist < 0.05)

    def _is_four_gesture(self, fingers):
        """Check if it's gesture 4 (four fingers extended, thumb curled)."""
        return (fingers["index"] and fingers["middle"] and
                fingers["ring"] and fingers["pinky"] and not fingers["thumb"])

    def _count_extended_fingers(self, landmarks, handedness):
            """Check whether each finger is extended."""
            lm = landmarks.landmark

            if handedness == "Right":
                thumb = lm[self.THUMB_TIP].x < lm[self.THUMB_IP].x
            else:
                thumb = lm[self.THUMB_TIP].x > lm[self.THUMB_IP].x

            index = lm[self.INDEX_TIP].y < lm[self.INDEX_PIP].y
            middle = lm[self.MIDDLE_TIP].y < lm[self.MIDDLE_PIP].y
            ring = lm[self.RING_TIP].y < lm[self.RING_PIP].y
            pinky = lm[self.PINKY_TIP].y < lm[self.PINKY_PIP].y

            return {
                "thumb": thumb, "index": index, "middle": middle,
                "ring": ring, "pinky": pinky,
            }

    def _is_gesture_stable(self, gesture_name):
            """Check if gesture remains stable for sufficient consecutive frames."""
            if gesture_name == "unknown":
                return False
            if len(self._gesture_history) < GESTURE_HOLD_FRAMES:
                return False
            return all(g == gesture_name for g in self._gesture_history)

    def _check_cooldown(self, gesture_name):
            """Check cooldown to prevent same gesture from triggering consecutively."""
            now = time.time()
            if (gesture_name == self._last_command_name
                    and now - self._last_command_time < GESTURE_COOLDOWN_SECONDS):
                return False
            self._last_command_time = now
            self._last_command_name = gesture_name
            self._gesture_history.clear()
            return True