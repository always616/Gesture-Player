import os
import pygame
from config import MUSIC_DIR, AUDIO_EXTENSIONS, DEFAULT_VOLUME, VOLUME_STEP

class MusicPlayer:
    """local music player"""

    def __init__(self, music_dir=MUSIC_DIR):
        """initialize the player"""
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
        """scan the music catalogue:load all audio files in supported formats"""
        self.playlist = []
        if not os.path.exists(self.music_dir):
            return self.playlist

        for filename in sorted(os.listdir(self.music_dir)):
            if filename.lower().endswith(AUDIO_EXTENSIONS):
                self.playlist.append(os.path.join(self.music_dir, filename))

        return self.playlist

    def play_pause(self):
        """switch between play/pause mode"""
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
        """stop playing"""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False

    def next_track(self):
        """next song(loop)"""
        if not self.playlist:
            return
        self.current_index = (self.current_index + 1) % len(self.playlist)
        self._play_current()

    def previous_track(self):
        """previous song(loop)"""
        if not self.playlist:
            return
        self.current_index = (self.current_index - 1) % len(self.playlist)
        self._play_current()

    def volume_up(self):
        """turn up the volume"""
        self.volume = min(1.0, self.volume + VOLUME_STEP)
        pygame.mixer.music.set_volume(self.volume)

    def volume_down(self):
        """turn down the volume"""
        self.volume = max(0.0, self.volume - VOLUME_STEP)
        pygame.mixer.music.set_volume(self.volume)

    def get_current_track_name(self):
        """get the name of the current track"""
        if not self.playlist:
            return "无曲目"
        path = self.playlist[self.current_index]
        return os.path.splitext(os.path.basename(path))[0]

    def get_status(self):
        """obtain the player status

        Returns:
            dict: including information such as track_name,playback status,and volume levels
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
        """pause only, don't resume"""
        if self.is_playing and not self.is_paused:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.is_playing = False

    def _play_current(self):
        """play the current indexed track"""
        if not self.playlist:
            return
        try:
            pygame.mixer.music.load(self.playlist[self.current_index])
            pygame.mixer.music.play()
            self.is_playing = True
            self.is_paused = False
        except pygame.error as e:
            print(f"播放失败: {e}")

    def cleanup(self):
        pygame.mixer.music.stop()
        pygame.mixer.quit()

