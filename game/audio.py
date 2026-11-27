"""Optional sound effects for spell casts and combat feedback."""

from pathlib import Path
import pygame


class SoundBank:
    def __init__(self, asset_directory):
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            audio_dir = Path(asset_directory) / "audio"
            for name in ("fireball", "ice_blast", "lightning", "healing", "impact", "shield", "ui"):
                path = audio_dir / f"{name}.wav"
                if path.exists():
                    self.sounds[name] = pygame.mixer.Sound(str(path))
        except Exception as error:
            print(f"[Audio] Sound is disabled: {error}")

    def play(self, name, volume=0.7):
        sound = self.sounds.get(name)
        if sound is not None:
            sound.set_volume(volume)
            sound.play()
