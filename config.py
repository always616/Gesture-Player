import os

#define the project root diretory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

#routes configuration
MUSIC_DIR = os.path.join(BASE_DIR, "music")
TEST_IMAGES_DIR = os.path.join(BASE_DIR, "test_images")
RESULT_LOG_FILE = os.path.join(BASE_DIR, "result_log.txt")

#supported audio formats
AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac")

#supported image formats
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp")

#camera settings
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

#Mediapipe gesture recognition settings
CONFIDENCE_THRESHOLD = 0.7
GESTURE_HOLD_FRAMES = 15
GESTURE_COOLDOWN_SECONDS = 1.0

#audio settings
DEFAULT_VOLUME = 0.5
VOLUME_STEP = 0.1

#default parameters for image processing
DEFAULT_TARGET_SIZE = (28, 28)
DEFAULT_BINARIZE_THRESHOLD = 127

#gesture --> command mapping
GESTURE_COMMANDS = {
    "open_palm": "play_pause",   # 张开手掌 → 播放
    "fist": "pause",             # 握拳 → 暂停
    "point_index": "volume_down", # 食指指向 → 音量减小
    "peace": "volume_up",         # 比耶 → 音量增大
    "ok_gesture": "next_track",   # OK手势 → 下一首
    "four": "previous_track",     # 比4 → 上一首
}

#gesture Chinese label
GESTURE_LABELS = {
    "open_palm": "张开手掌",
    "fist": "握拳",
    "point_index": "食指指向",
    "peace": "比耶",
    "ok_gesture": "OK手势",
    "four": "比4",
    "unknown": "未识别",
}

#command Chinese label
COMMAND_LABELS = {
    "play_pause": "播放",
    "pause": "暂停",
    "stop": "停止播放",
    "volume_up": "音量增大",
    "volume_down": "音量减小",
    "next_track": "下一首",
    "previous_track": "上一首",
}
