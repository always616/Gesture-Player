import os

# Project root directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Path configuration
MUSIC_DIR = os.path.join(BASE_DIR, "music")
TEST_IMAGES_DIR = os.path.join(BASE_DIR, "test_images")
RESULT_LOG_FILE = os.path.join(BASE_DIR, "result_log.txt")

# Supported audio formats
AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac")

# Supported image formats
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp")

# Camera settings
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

# MediaPipe gesture recognition settings
CONFIDENCE_THRESHOLD = 0.7
GESTURE_HOLD_FRAMES = 15
GESTURE_COOLDOWN_SECONDS = 1.0

# Audio settings
DEFAULT_VOLUME = 0.5
VOLUME_STEP = 0.1

# Default image processing parameters
DEFAULT_TARGET_SIZE = (28, 28)
DEFAULT_BINARIZE_THRESHOLD = 127

# Gesture -> command mapping
GESTURE_COMMANDS = {
    "open_palm": "play_pause",
    "fist": "pause",
    "point_index": "volume_down",
    "peace": "volume_up",
    "ok_gesture": "next_track",
    "four": "previous_track",
}

# Gesture labels for camera overlay (English, compatible with cv2.putText)
GESTURE_CAMERA_LABELS = {
    "open_palm": "Open Palm",
    "fist": "Fist",
    "point_index": "Point Index",
    "peace": "Peace / V",
    "ok_gesture": "OK",
    "four": "Four",
    "unknown": "Unknown",
}

# Gesture labels for GUI (Chinese)
GESTURE_LABELS = {
    "open_palm": "张开手掌",
    "fist": "握拳",
    "point_index": "食指指向",
    "peace": "比耶",
    "ok_gesture": "OK手势",
    "four": "比4",
    "unknown": "未识别",
}

# Command labels for GUI (Chinese)
COMMAND_LABELS = {
    "play_pause": "播放 / 暂停",
    "pause": "暂停",
    "stop": "停止播放",
    "volume_up": "音量增大",
    "volume_down": "音量减小",
    "next_track": "下一首",
    "previous_track": "上一首",
}
