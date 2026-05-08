import os
import time

import pygame

from config import MUSIC_DIR, AUDIO_EXTENSIONS, DEFAULT_VOLUME, VOLUME_STEP


class MusicPlayer:
    """Local music player based on pygame."""

    def __init__(self, music_dir=MUSIC_DIR):
        """Initialize the player."""
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        self.music_dir = music_dir
        self.playlist = []
        self.current_index = 0
        self.volume = DEFAULT_VOLUME
        self.is_playing = False
        self.is_paused = False
        self.track_lengths = {}
        self._playback_started_at = None
        self._paused_at = None
        self._accumulated_pause_seconds = 0.0

        pygame.mixer.music.set_volume(self.volume)
        self.load_playlist()

    def load_playlist(self):
        """Scan music directory and load all supported audio files."""
        self.playlist = []
        if not os.path.exists(self.music_dir):
            self.track_lengths = {}
            self.current_index = 0
            return self.playlist

        for filename in sorted(os.listdir(self.music_dir)):
            if filename.lower().endswith(AUDIO_EXTENSIONS):
                self.playlist.append(os.path.join(self.music_dir, filename))

        self.track_lengths = {
            path: length
            for path, length in self.track_lengths.items()
            if path in self.playlist
        }

        if not self.playlist:
            self.current_index = 0
        elif self.current_index >= len(self.playlist):
            self.current_index = 0

        return self.playlist

    def play_pause(self):
        """Toggle between play and pause."""
        if not self.playlist:
            return

        if self.is_paused:
            pygame.mixer.music.unpause()
            self._resume_playback_clock()
            self.is_paused = False
            self.is_playing = True
        elif self.is_playing:
            pygame.mixer.music.pause()
            self._pause_playback_clock()
            self.is_paused = True
            self.is_playing = False
        else:
            self._play_current()

    def stop(self):
        """Stop playback."""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        self._reset_playback_clock()

    def play_track(self, index):
        """Play a track by playlist index."""
        if not self.playlist or not 0 <= index < len(self.playlist):
            return
        self.current_index = index
        self._play_current()

    def next_track(self):
        """Skip to next track (loop)."""
        if not self.playlist:
            return
        self.current_index = (self.current_index + 1) % len(self.playlist)
        self._play_current()

    def previous_track(self):
        """Skip to previous track (loop)."""
        if not self.playlist:
            return
        self.current_index = (self.current_index - 1) % len(self.playlist)
        self._play_current()

    def volume_up(self):
        """Increase volume."""
        self.volume = min(1.0, self.volume + VOLUME_STEP)
        pygame.mixer.music.set_volume(self.volume)

    def volume_down(self):
        """Decrease volume."""
        self.volume = max(0.0, self.volume - VOLUME_STEP)
        pygame.mixer.music.set_volume(self.volume)

    def get_current_track_name(self):
        """Get the name of the currently loaded track."""
        if not self.playlist:
            return "无"
        path = self.playlist[self.current_index]
        return os.path.splitext(os.path.basename(path))[0]

    def get_status(self):
        """Get player status."""
        total_seconds = self._get_current_track_length()
        elapsed_seconds = min(self._get_elapsed_seconds(), total_seconds) if total_seconds > 0 else 0.0
        progress_ratio = (elapsed_seconds / total_seconds) if total_seconds > 0 else 0.0

        return {
            "track_name": self.get_current_track_name(),
            "is_playing": self.is_playing,
            "is_paused": self.is_paused,
            "volume": self.volume,
            "track_index": self.current_index,
            "total_tracks": len(self.playlist),
            "elapsed_seconds": elapsed_seconds,
            "total_seconds": total_seconds,
            "progress_ratio": progress_ratio,
        }

    def execute_command(self, command):
        """Dispatch a command string to the corresponding method."""
        actions = {
            "play_pause": self.play_pause,
            "pause": self._pause_only,
            "stop": self.stop,
            "volume_up": self.volume_up,
            "volume_down": self.volume_down,
            "next_track": self.next_track,
            "previous_track": self.previous_track,
        }
        action = actions.get(command)
        if action:
            action()

    def check_auto_advance(self):
        """Advance to the next track when the current one finishes."""
        if not self.playlist or not self.is_playing or self.is_paused:
            return False
        if pygame.mixer.music.get_busy():
            return False
        self.next_track()
        return True

    def _pause_only(self):
        """Pause playback without toggling resume."""
        if self.is_playing and not self.is_paused:
            pygame.mixer.music.pause()
            self._pause_playback_clock()
            self.is_paused = True
            self.is_playing = False

    def _play_current(self):
        """Play the track at current_index."""
        if not self.playlist:
            return
        try:
            pygame.mixer.music.load(self.playlist[self.current_index])
            pygame.mixer.music.play()
            self._start_playback_clock()
            self.is_playing = True
            self.is_paused = False
        except pygame.error as e:
            self.stop()
            print(f"Playback failed: {e}")

    def _get_current_track_length(self):
        if not self.playlist:
            return 0.0

        path = self.playlist[self.current_index]
        if path not in self.track_lengths:
            try:
                self.track_lengths[path] = pygame.mixer.Sound(path).get_length()
            except pygame.error:
                self.track_lengths[path] = 0.0

        return self.track_lengths[path]

    def _start_playback_clock(self):
        self._playback_started_at = time.monotonic()
        self._paused_at = None
        self._accumulated_pause_seconds = 0.0

    def _pause_playback_clock(self):
        if self._playback_started_at is not None and self._paused_at is None:
            self._paused_at = time.monotonic()

    def _resume_playback_clock(self):
        if self._paused_at is None:
            return
        self._accumulated_pause_seconds += time.monotonic() - self._paused_at
        self._paused_at = None

    def _reset_playback_clock(self):
        self._playback_started_at = None
        self._paused_at = None
        self._accumulated_pause_seconds = 0.0

    def _get_elapsed_seconds(self):
        if self._playback_started_at is None:
            return 0.0
        if self.is_paused and self._paused_at is not None:
            return max(
                0.0,
                self._paused_at - self._playback_started_at - self._accumulated_pause_seconds,
            )
        if self.is_playing:
            return max(
                0.0,
                time.monotonic() - self._playback_started_at - self._accumulated_pause_seconds,
            )
        return 0.0

    def cleanup(self):
        """Release pygame mixer resources."""
        pygame.mixer.music.stop()
        pygame.mixer.quit()
