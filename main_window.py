import os
import queue
from collections import deque

import cv2
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QImage, QPixmap
from PyQt5.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from config import COMMAND_LABELS, GESTURE_COMMANDS, GESTURE_LABELS, MUSIC_DIR
from gesture_recognizer import GestureRecognizer
from music_player import MusicPlayer


class MainWindow(QMainWindow):
    """Main window for gesture-controlled music player."""

    command_signal = pyqtSignal(str)
    frame_signal = pyqtSignal(object)
    gesture_status_signal = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("手势控制音乐播放器")
        self.setMinimumSize(1280, 860)
        self.resize(1400, 920)

        self.command_queue = queue.Queue(maxsize=5)
        self.frame_queue = queue.Queue(maxsize=2)
        self.gesture_status_queue = queue.Queue(maxsize=2)
        self.command_history = deque(maxlen=5)

        self.recognizer = GestureRecognizer(
            self.command_queue,
            self.frame_queue,
            self.gesture_status_queue,
        )
        self.player = MusicPlayer()

        self.command_signal.connect(self._on_command_received)
        self.frame_signal.connect(self._update_frame)
        self.gesture_status_signal.connect(self._update_gesture_status)

        self._apply_styles()
        self._init_ui()
        self._setup_timer()
        self._update_playlist_display()
        self._update_status_display()
        self._reset_gesture_status_display()
        self._refresh_command_history()

    def _apply_styles(self):
        """Apply a minimalist desktop style."""
        self.setStyleSheet(
            """
            QMainWindow, QWidget {
                background: #eef2f6;
                color: #111827;
                font-family: 'Microsoft YaHei', 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QFrame#card {
                background: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 18px;
            }
            QLabel#sectionTitle {
                color: #374151;
                font-size: 15px;
                font-weight: 700;
            }
            QLabel#cameraViewport {
                background: #0f172a;
                color: #94a3b8;
                border-radius: 16px;
                padding: 0;
            }
            QLabel#mutedText {
                color: #6b7280;
            }
            QPushButton {
                background: #f8fafc;
                color: #111827;
                border: 1px solid #dbe3ec;
                border-radius: 12px;
                padding: 10px 16px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: #111827;
                color: #ffffff;
                border-color: #111827;
            }
            QPushButton#primaryButton {
                background: #111827;
                color: #ffffff;
                border: none;
                font-weight: 600;
            }
            QPushButton#primaryButton:hover {
                background: #1f2937;
            }
            QListWidget {
                background: transparent;
                border: 1px solid #edf0f3;
                border-radius: 12px;
                padding: 6px;
            }
            QListWidget::item {
                padding: 8px 10px;
                margin: 2px 0;
                border-radius: 8px;
            }
            QListWidget::item:selected {
                background: #e7eefb;
                color: #111827;
            }
            QProgressBar {
                background: #eef2f7;
                border: none;
                border-radius: 7px;
                min-height: 12px;
                text-align: center;
                color: #667085;
            }
            QProgressBar::chunk {
                background: #111827;
                border-radius: 7px;
            }
            """
        )

    def _init_ui(self):
        """Build the interface layout."""
        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(18, 18, 18, 18)
        root_layout.setSpacing(16)

        left_column = QWidget()
        left_layout = QVBoxLayout(left_column)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)
        left_layout.addWidget(self._build_camera_panel())
        left_layout.addWidget(self._build_playlist_panel(), 1)

        right_column = QWidget()
        right_layout = QVBoxLayout(right_column)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)
        right_layout.addWidget(self._build_recognition_panel())
        right_layout.addWidget(self._build_playback_panel())
        right_layout.addWidget(self._build_controls_panel())
        right_layout.addWidget(self._build_guide_panel())
        right_layout.addStretch()

        root_layout.addWidget(left_column, 3)
        root_layout.addWidget(right_column, 2)

    def _build_camera_panel(self):
        """Create the camera preview panel."""
        card, card_layout = self._create_card("摄像头画面")

        self.camera_label = QLabel("点击「启动摄像头」开始手势识别")
        self.camera_label.setObjectName("cameraViewport")
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setMinimumHeight(420)
        self.camera_label.setMaximumHeight(520)
        self.camera_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        card_layout.addWidget(self.camera_label)

        footer_layout = QHBoxLayout()
        footer_layout.setSpacing(10)

        self.camera_btn = QPushButton("启动摄像头")
        self.camera_btn.setObjectName("primaryButton")
        self.camera_btn.clicked.connect(self._toggle_camera)
        footer_layout.addWidget(self.camera_btn)

        self.camera_tip_label = QLabel("镜像预览，能框住整个人即可，不必占满窗口")
        self.camera_tip_label.setObjectName("mutedText")
        self.camera_tip_label.setWordWrap(True)
        footer_layout.addWidget(self.camera_tip_label, 1)

        card_layout.addLayout(footer_layout)
        return card

    def _build_recognition_panel(self):
        """Create the gesture status panel."""
        card, layout = self._create_card("识别状态")

        self.gesture_name_label = QLabel("未检测到手势")
        gesture_font = QFont()
        gesture_font.setPointSize(18)
        gesture_font.setBold(True)
        self.gesture_name_label.setFont(gesture_font)
        self.gesture_name_label.setWordWrap(True)
        layout.addWidget(self.gesture_name_label)

        self.gesture_hint_label = QLabel("启动摄像头后，将实时显示当前手势")
        self.gesture_hint_label.setWordWrap(True)
        self.gesture_hint_label.setObjectName("mutedText")
        layout.addWidget(self.gesture_hint_label)

        self.command_preview_label = QLabel("待执行命令: 无")
        self.command_preview_label.setStyleSheet("color: #1d4ed8; font-weight: 700;")
        self.command_preview_label.setWordWrap(True)
        layout.addWidget(self.command_preview_label)

        self.stability_bar = QProgressBar()
        self.stability_bar.setRange(0, 100)
        self.stability_bar.setValue(0)
        self.stability_bar.setFormat("稳定度 %p%")
        layout.addWidget(self.stability_bar)

        history_title = QLabel("最近执行命令")
        history_title.setStyleSheet("color: #6b7280; font-weight: 700;")
        layout.addWidget(history_title)

        self.command_history_widget = QListWidget()
        self.command_history_widget.setMinimumHeight(130)
        self.command_history_widget.setMaximumHeight(170)
        layout.addWidget(self.command_history_widget)

        return card

    def _build_playback_panel(self):
        """Create the playback status panel."""
        card, layout = self._create_card("播放状态")

        self.track_label = QLabel("当前曲目: 无")
        self.track_label.setWordWrap(True)
        self.track_label.setStyleSheet("font-weight: 700; font-size: 14px;")
        layout.addWidget(self.track_label)

        self.status_label = QLabel("状态: 停止")
        self.status_label.setObjectName("mutedText")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        layout.addWidget(self.progress_bar)

        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setAlignment(Qt.AlignRight)
        self.time_label.setObjectName("mutedText")
        layout.addWidget(self.time_label)

        volume_title = QLabel("音量")
        volume_title.setStyleSheet("color: #6b7280; font-weight: 700;")
        layout.addWidget(volume_title)

        self.volume_bar = QProgressBar()
        self.volume_bar.setRange(0, 100)
        self.volume_bar.setValue(50)
        self.volume_bar.setTextVisible(True)
        self.volume_bar.setFormat("%v%")
        layout.addWidget(self.volume_bar)

        return card

    def _build_controls_panel(self):
        """Create the playback control panel."""
        card, layout = self._create_card("播放控制")
        button_grid = QGridLayout()
        button_grid.setHorizontalSpacing(10)
        button_grid.setVerticalSpacing(10)

        buttons = [
            ("播放", "play_pause", 0, 0),
            ("暂停", "pause", 0, 1),
            ("停止", "stop", 0, 2),
            ("上一首", "previous_track", 1, 0),
            ("下一首", "next_track", 1, 1),
            ("音量+", "volume_up", 1, 2),
            ("音量-", "volume_down", 2, 0),
        ]

        for text, command, row, col in buttons:
            button = QPushButton(text)
            button.clicked.connect(lambda checked, c=command: self._manual_command(c, source="按钮"))
            button_grid.addWidget(button, row, col)

        button_grid.setColumnStretch(0, 1)
        button_grid.setColumnStretch(1, 1)
        button_grid.setColumnStretch(2, 1)
        layout.addLayout(button_grid)

        return card

    def _build_playlist_panel(self):
        """Create the playlist panel."""
        card, layout = self._create_card("播放列表")

        self.playlist_widget = QListWidget()
        self.playlist_widget.itemDoubleClicked.connect(self._on_playlist_double_click)
        layout.addWidget(self.playlist_widget, 1)

        add_music_btn = QPushButton("添加音乐文件夹")
        add_music_btn.clicked.connect(self._add_music_folder)
        layout.addWidget(add_music_btn)

        return card

    def _build_guide_panel(self):
        """Create the gesture guide panel."""
        card, layout = self._create_card("手势说明")

        guide_lines = []
        for gesture_name, command in GESTURE_COMMANDS.items():
            gesture_label = GESTURE_LABELS.get(gesture_name, gesture_name)
            command_label = COMMAND_LABELS.get(command, command)
            guide_lines.append(f"{gesture_label} → {command_label}")

        guide_label = QLabel("\n".join(guide_lines))
        guide_label.setWordWrap(True)
        guide_label.setObjectName("mutedText")
        layout.addWidget(guide_label)

        return card

    def _create_card(self, title):
        """Create a styled card with a title."""
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        title_label = QLabel(title)
        title_label.setObjectName("sectionTitle")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        return card, layout

    def _setup_timer(self):
        """Set up timers for queues and playback status."""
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
            self.command_signal.emit(command)
        except queue.Empty:
            pass

        try:
            frame = self.frame_queue.get_nowait()
            self.frame_signal.emit(frame)
        except queue.Empty:
            pass

        try:
            status = self.gesture_status_queue.get_nowait()
            self.gesture_status_signal.emit(status)
        except queue.Empty:
            pass

    def _refresh_playback_status(self):
        """Keep progress display current and auto-advance when a track ends."""
        self.player.check_auto_advance()
        self._update_status_display()

    def _on_command_received(self, command):
        """Execute a gesture command and record it in history."""
        self.player.execute_command(command)
        self._record_command(command, source="手势")
        self._update_status_display()

    def _update_gesture_status(self, status):
        """Render the current gesture state panel."""
        if not status.get("hand_detected"):
            self.gesture_name_label.setText("未检测到手部")
            self.gesture_hint_label.setText("把手放到摄像头中央区域")
            self.command_preview_label.setText("待执行命令: 无")
            self.stability_bar.setValue(0)
            self.stability_bar.setStyleSheet("")
            return

        gesture_name = status.get("gesture_name", "unknown")
        gesture_label = GESTURE_LABELS.get(gesture_name, "未识别")
        stable_frames = status.get("stable_frames", 0)
        required_frames = max(1, status.get("required_frames", 1))
        progress = min(100, int(stable_frames / required_frames * 100))
        command = GESTURE_COMMANDS.get(gesture_name)
        command_label = COMMAND_LABELS.get(command, "无") if command else "无"

        self.gesture_name_label.setText(gesture_label)
        if gesture_name == "unknown":
            self.gesture_hint_label.setText("已检测到手部，但当前手势不在可识别列表")
            self.command_preview_label.setText("待执行命令: 无")
            self.stability_bar.setValue(0)
            self.stability_bar.setStyleSheet("")
            return

        if status.get("is_stable"):
            self.gesture_hint_label.setText("手势已稳定，已触发或即将触发命令")
            self.command_preview_label.setText(f"执行命令: {command_label}")
            self.stability_bar.setValue(100)
            self.stability_bar.setStyleSheet(
                "QProgressBar::chunk { background-color: #16a34a; border-radius: 7px; }"
            )
        else:
            self.gesture_hint_label.setText(f"手势稳定中：{stable_frames}/{required_frames} 帧")
            self.command_preview_label.setText(f"待执行命令: {command_label}")
            self.stability_bar.setValue(progress)
            self.stability_bar.setStyleSheet(
                "QProgressBar::chunk { background-color: #2563eb; border-radius: 7px; }"
            )

    def _update_frame(self, frame):
        """Display OpenCV frame in QLabel."""
        if frame is None:
            return

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb.shape
        display_width = self.camera_label.width()
        display_height = self.camera_label.height()
        scale = min(display_width / width, display_height / height)
        new_width = int(width * scale)
        new_height = int(height * scale)
        rgb = cv2.resize(rgb, (new_width, new_height))

        height, width, channels = rgb.shape
        image = QImage(rgb.data, width, height, channels * width, QImage.Format_RGB888)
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

        for index in range(self.playlist_widget.count()):
            item = self.playlist_widget.item(index)
            item.setSelected(index == status["track_index"] and total_tracks > 0)

    def _update_playlist_display(self):
        """Refresh the playlist widget."""
        self.playlist_widget.clear()
        for index, path in enumerate(self.player.playlist):
            name = os.path.splitext(os.path.basename(path))[0]
            self.playlist_widget.addItem(f"{index + 1}. {name}")

    def _toggle_camera(self):
        """Start or stop the camera."""
        if self.recognizer.running:
            self.recognizer.stop()
            self.camera_btn.setText("启动摄像头")
            self.camera_label.clear()
            self.camera_label.setText("摄像头已关闭")
            self.camera_tip_label.setText("镜像预览，能框住整个人即可，不必占满窗口")
            self._reset_gesture_status_display()
        else:
            self.recognizer.start()
            self.camera_btn.setText("关闭摄像头")
            self.camera_tip_label.setText("摄像头已启动，保持人与手都在画面内")
            self.gesture_hint_label.setText("摄像头已启动，等待检测手势")

    def _manual_command(self, command, source="按钮"):
        """Execute a manual button command."""
        self.player.execute_command(command)
        self._record_command(command, source=source)
        self._update_status_display()

    def _record_command(self, command, source):
        """Add a new entry to the recent command list."""
        command_label = COMMAND_LABELS.get(command, command)
        self._record_history_entry(f"{source}：{command_label}")

    def _record_history_entry(self, entry):
        """Add a custom history entry."""
        self.command_history.appendleft(entry)
        self._refresh_command_history()

    def _refresh_command_history(self):
        """Refresh the command history widget."""
        self.command_history_widget.clear()
        if not self.command_history:
            item = QListWidgetItem("暂无命令记录")
            item.setForeground(QColor("#888888"))
            self.command_history_widget.addItem(item)
            return

        for entry in self.command_history:
            self.command_history_widget.addItem(entry)

    def _reset_gesture_status_display(self):
        """Reset the gesture status panel to idle state."""
        self.gesture_name_label.setText("未检测到手势")
        self.gesture_hint_label.setText("启动摄像头后，将实时显示当前手势")
        self.command_preview_label.setText("待执行命令: 无")
        self.stability_bar.setValue(0)
        self.stability_bar.setStyleSheet("")

    def _on_playlist_double_click(self, item):
        """Double-click playlist item to switch track."""
        index = self.playlist_widget.row(item)
        self.player.play_track(index)
        track_name = self.player.get_current_track_name()
        self._record_history_entry(f"播放列表：切换到 {track_name}")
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
            self._record_history_entry("系统：已更新音乐文件夹")

    def _format_time(self, seconds):
        total_seconds = max(0, int(seconds))
        minutes = total_seconds // 60
        remaining_seconds = total_seconds % 60
        return f"{minutes:02d}:{remaining_seconds:02d}"

    def closeEvent(self, event):
        self.recognizer.stop()
        self.player.cleanup()
        event.accept()
