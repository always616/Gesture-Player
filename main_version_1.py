import cv2
import mediapipe as mp
import time

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# Debouncing parameters
COOLDOWN_SEC = 0.8


def fingers_up(hand_landmarks):
    """Determine whether each finger is extended."""
    lm = hand_landmarks.landmark
    tip_ids = [4, 8, 12, 16, 20]
    pip_ids = [3, 6, 10, 14, 18]

    fingers = []

    fingers.append(lm[tip_ids[0]].x > lm[pip_ids[0]].x)

    for i in range(1, 5):
        fingers.append(lm[tip_ids[i]].y < lm[pip_ids[i]].y)

    return fingers


def classify_gesture(fingers):
    """Classify finger states into a gesture category."""
    four = fingers[1:]
    if all(v is False for v in four):
        return "FIST"
    if all(v is True for v in four):
        return "OPEN"
    return "UNKNOWN"


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Cannot open camera. Check permissions or if camera is in use.")

    last_cmd = None
    last_time = 0.0

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6,
    ) as hands:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = hands.process(rgb)

            gesture = "NO_HAND"

            if result.multi_hand_landmarks:
                hand = result.multi_hand_landmarks[0]
                mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

                fingers = fingers_up(hand)
                gesture = classify_gesture(fingers)

                now = time.time()
                if now - last_time >= COOLDOWN_SEC:
                    if gesture == "FIST" and last_cmd != "PLAY_PAUSE":
                        print("PLAY_PAUSE")
                        last_cmd = "PLAY_PAUSE"
                        last_time = now
                    elif gesture == "OPEN" and last_cmd != "NEXT":
                        print("NEXT")
                        last_cmd = "NEXT"
                        last_time = now
                    elif gesture == "UNKNOWN":
                        last_cmd = ""

            cv2.putText(frame, f"Gesture: {gesture}", (10, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            cv2.imshow("Gesture Prototype", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27 or key == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
