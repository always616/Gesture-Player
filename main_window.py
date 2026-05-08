import queue
import cv2
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QProgressBar,
    QGroupBox, QFileDialog,
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap, QFont

from gesture_recognizer import GestureRecognizer
from music_player import MusicPlayer
from config import GESTURE_LABELS, GESTURE_COMMANDS, COMMAND_LABELS, MUSIC_DIR


class MainWindow(QMainWindow):
    """Main window for gesture-controlled music player."""

    gesture_signal = pyqtSignal(str)
    frame_signal = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("手势控制音乐播放器")
        self.setMinimumSize(800, 700)

        self.command_queue = queue.Queue(maxsize=5)
        self.frame_queue = queue.Queue(maxsize=2)

        self.recognizer = GestureRecognizer(self.command_queue, self.frame_queue)
        self.player = MusicPlayer()

        self.gesture_signal.connect(self._on_gesture_command)
        self.frame_signal.connect(self._update_frame)

        self._init_ui()
        self._setup_timer()
        self._update_playlist_display()
        self._update_status_display()

    def _init_ui(self):
        """Build the interface layout."""
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(8)

        camera_group = QGroupBox("摄像头画面")
        camera_layout = QVBoxLayout(camera_group)

        self.camera_label = QLabel("点击「启动摄像头」开始手势识别")
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setMinimumHeight(360)
        self.camera_label.setStyleSheet("background-color: #1a1a2e; color: #aaa;")
        camera_layout.addWidget(self.camera_label)

        self.gesture_display = QLabel("当前手势: 无")
        self.gesture_display.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(14)
        self.gesture_display.setFont(font)
        camera_layout.addWidget(self.gesture_display)

        layout.addWidget(camera_group)

        status_group = QGroupBox("播放状态")
        status_layout = QVBoxLayout(status_group)

        self.track_label = QLabel("当前曲目: 无")
        self.track_label.setAlignment(Qt.AlignCenter)
        font2 = QFont()
        font2.setPointSize(12)
        self.track_label.setFont(font2)
        status_layout.addWidget(self.track_label)

        self.status_label = QLabel("状态: 停止")
        self.status_label.setAlignment(Qt.AlignCenter)
        status_layout.addWidget(self.status_label)

        progress_layout = QVBoxLayout()
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        progress_layout.addWidget(self.progress_bar)

        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setAlignment(Qt.AlignCenter)
        progress_layout.addWidget(self.time_label)
        status_layout.addLayout(progress_layout)

        vol_layout = QHBoxLayout()
        vol_layout.addWidget(QLabel("音量:"))
        self.volume_bar = QProgressBar()
        self.volume_bar.setRange(0, 100)
        self.volume_bar.setValue(50)
        self.volume_bar.setTextVisible(True)
        self.volume_bar.setFormat("%v%")
        vol_layout.addWidget(self.volume_bar)
        status_layout.addLayout(vol_layout)

        layout.addWidget(status_group)

        bottom_layout = QHBoxLayout()

        playlist_group = QGroupBox("播放列表")
        pl_layout = QVBoxLayout(playlist_group)
        self.playlist_widget = QListWidget()
        self.playlist_widget.itemDoubleClicked.connect(self._on_playlist_double_click)
        pl_layout.addWidget(self.playlist_widget)

        add_music_btn = QPushButton("添加音乐文件夹")
        add_music_btn.clicked.connect(self._add_music_folder)
        pl_layout.addWidget(add_music_btn)

        bottom_layout.addWidget(playlist_group)

        gesture_group = QGroupBox("手势说明")
        gesture_layout = QVBoxLayout(gesture_group)
        for gesture_name, command in GESTURE_COMMANDS.items():
            g_label = GESTURE_LABELS.get(gesture_name, gesture_name)
            c_label = COMMAND_LABELS.get(command, command)
            gesture_layout.addWidget(QLabel(f"  {g_label} → {c_label}"))
        gesture_layout.addStretch()
        bottom_layout.addWidget(gesture_group)

        layout.addLayout(bottom_layout)

        btn_layout = QHBoxLayout()

        self.camera_btn = QPushButton("启动摄像头")
        self.camera_btn.clicked.connect(self._toggle_camera)
        self.camera_btn.setStyleSheet("padding: 8px 16px; font-size: 13px;")
        btn_layout.addWidget(self.camera_btn)

        for text, cmd in [("播放", "play_pause"), ("暂停", "pause"), ("停止", "stop"),
                          ("上一首", "previous_track"), ("下一首", "next_track"),
                          ("音量+", "volume_up"), ("音量-", "volume_down")]:
            btn = QPushButton(text)
            btn.clicked.connect(lambda checked, c=cmd: self._manual_command(c))
            btn.setStyleSheet("padding: 6px 12px;")
            btn_layout.addWidget(btn)

        layout.addLayout(btn_layout)

    def _setup_timer(self):
        """Set up a timer to poll command and frame queues."""
        self.poll_timer = QTimer()
        self.poll_timer.timeout.connect(self._poll_queues)
        self.poll_timer.start(30)

        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self._refresh_playback_status)
        self.status_timer.start(200)

    def _poll_queues(self):
        """Retrieve data from queues and emit signals to update GUI."""
        try:
            command = self.command_queue.get_nowait()
            self.gesture_signal.emit(command)
        except queue.Empty:
            pass

        try:
            frame = self.frame_queue.get_nowait()
            self.frame_signal.emit(frame)
        except queue.Empty:
            pass

    def _refresh_playback_status(self):
        """Keep progress display current and auto-advance when a track ends."""
        self.player.check_auto_advance()
        self._update_status_display()

    def _on_gesture_command(self, command):
        """Execute music control command from gesture."""
        self.player.execute_command(command)
        command_label = COMMAND_LABELS.get(command, command)
        self.gesture_display.setText(f"当前手势指令: {command_label}")
        self.gesture_display.setStyleSheet("color: #00cc66; font-weight: bold;")
        self._update_status_display()

    def _update_frame(self, frame):
        """Display OpenCV frame in QLabel."""
        if frame is None:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        display_w = self.camera_label.width()
        display_h = self.camera_label.height()
        scale = min(display_w / w, display_h / h)
        new_w, new_h = int(w * scale), int(h * scale)
        rgb = cv2.resize(rgb, (new_w, new_h))

        h, w, ch = rgb.shape
        image = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        self.camera_label.setPixmap(QPixmap.fromImage(image))

    def _update_status_display(self):
        """Update playback status labels."""
        status = self.player.get_status()
        total_tracks = status["total_tracks"]
        if total_tracks:
            self.track_label.setText(
                f"当前曲目: {status['track_name']} ({status['track_index'] + 1}/{total_tracks})"
            )
        else:
            self.track_label.setText("当前曲目: 无")

        if status["is_playing"]:
            state = "播放中"
        elif status["is_paused"]:
            state = "已暂停"
        else:
            state = "停止"
        self.status_label.setText(f"状态: {state}")
        self.volume_bar.setValue(int(status["volume"] * 100))
        self.progress_bar.setValue(int(status["progress_ratio"] * 1000))
        self.time_label.setText(
            f"{self._format_time(status['elapsed_seconds'])} / {self._format_time(status['total_seconds'])}"
        )

        for i in range(self.playlist_widget.count()):
            item = self.playlist_widget.item(i)
            item.setSelected(i == status["track_index"] and total_tracks > 0)

    def _update_playlist_display(self):
        """Refresh the playlist widget."""
        self.playlist_widget.clear()
        import os
        for i, path in enumerate(self.player.playlist):
            name = os.path.splitext(os.path.basename(path))[0]
            self.playlist_widget.addItem(f"{i + 1}. {name}")

    def _toggle_camera(self):
        """Start or stop the camera."""
        if self.recognizer.running:
            self.recognizer.stop()
            self.camera_btn.setText("启动摄像头")
            self.camera_label.clear()
            self.camera_label.setText("摄像头已关闭")
            self.gesture_display.setText("当前手势: 无")
            self.gesture_display.setStyleSheet("")
        else:
            self.recognizer.start()
            self.camera_btn.setText("关闭摄像头")

    def _manual_command(self, command):
        """Execute a manual button command."""
        self.player.execute_command(command)
        self._update_status_display()

    def _on_playlist_double_click(self, item):
        """Double-click playlist item to switch track."""
        index = self.playlist_widget.row(item)
        self.player.play_track(index)
        self._update_status_display()

    def _add_music_folder(self):
        """Open folder dialog to select music directory."""
        folder = QFileDialog.getExistingDirectory(self, "选择音乐文件夹", MUSIC_DIR)
        if folder:
            self.player.music_dir = folder
            self.player.stop()
            self.player.load_playlist()
            self._update_playlist_display()
            self._update_status_display()

    def _format_time(self, seconds):
        total_seconds = max(0, int(seconds))
        minutes = total_seconds // 60
        remaining_seconds = total_seconds % 60
        return f"{minutes:02d}:{remaining_seconds:02d}"

    def closeEvent(self, event):
        self.recognizer.stop()
        self.player.cleanup()
        event.accept()
