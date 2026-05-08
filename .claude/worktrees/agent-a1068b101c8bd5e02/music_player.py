import os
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

        pygame.mixer.music.set_volume(self.volume)
        self.load_playlist()

    def load_playlist(self):
        """Scan music directory and load all supported audio files."""
        self.playlist = []
        if not os.path.exists(self.music_dir):
            return self.playlist

        for filename in sorted(os.listdir(self.music_dir)):
            if filename.lower().endswith(AUDIO_EXTENSIONS):
                self.playlist.append(os.path.join(self.music_dir, filename))

        return self.playlist

    def play_pause(self):
        """Toggle between play and pause."""
        if not self.playlist:
            return

        if self.is_paused:
            pygame.mixer.music.unpause()
            self.is_paused = False
            self.is_playing = True
        elif self.is_playing:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.is_playing = False
        else:
            self._play_current()

    def stop(self):
        """Stop playback."""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False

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
            return "No track"
        path = self.playlist[self.current_index]
        return os.path.splitext(os.path.basename(path))[0]

    def get_status(self):
        """Get player status.

        Returns:
            dict: Track name, playback state, volume, etc.
        """
        return {
            "track_name": self.get_current_track_name(),
            "is_playing": self.is_playing,
            "is_paused": self.is_paused,
            "volume": self.volume,
            "track_index": self.current_index,
            "total_tracks": len(self.playlist),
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

    def _pause_only(self):
        """Pause playback without toggling resume."""
        if self.is_playing and not self.is_paused:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.is_playing = False

    def _play_current(self):
        """Play the track at current_index."""
        if not self.playlist:
            return
        try:
            pygame.mixer.music.load(self.playlist[self.current_index])
            pygame.mixer.music.play()
            self.is_playing = True
            self.is_paused = False
        except pygame.error as e:
            print(f"Playback failed: {e}")

    def cleanup(self):
        """Release pygame mixer resources."""
        pygame.mixer.music.stop()
        pygame.mixer.quit()
