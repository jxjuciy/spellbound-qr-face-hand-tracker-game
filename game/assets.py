"""Asset loading with safe fallbacks and simple sprite animation support."""

from pathlib import Path
import pygame

from .config import ASSET_DIR


class AssetBank:
    """Loads and caches artwork so it is not repeatedly read from disk."""

    def __init__(self):
        self.images = {}
        self.fonts = {}
        self.backgrounds = {}
        self.wizard_frames = []
        self.enemies = {}
        self.spectral_hand = None

    def image(self, relative_path, alpha=True):
        path = ASSET_DIR / relative_path
        cache_key = (str(path), alpha)
        if cache_key not in self.images:
            if path.exists():
                loaded = pygame.image.load(str(path))
                self.images[cache_key] = loaded.convert_alpha() if alpha else loaded.convert()
            else:
                self.images[cache_key] = None
        return self.images[cache_key]

    def font(self, size, bold=False, serif=False):
        key = (size, bold, serif)
        if key not in self.fonts:
            family = "georgia" if serif else "segoeui"
            self.fonts[key] = pygame.font.SysFont(family, size, bold=bold)
        return self.fonts[key]

    def load_all(self):
        for name in ("forgotten_forest", "crystal_temple", "void_citadel"):
            self.backgrounds[name] = self.image(f"backgrounds/{name}.jpg", alpha=False)

        wizard_dir = ASSET_DIR / "characters" / "wizard"
        self.wizard_frames = []
        for index in range(8):
            frame_path = wizard_dir / f"pose_{index:02d}.png"
            if frame_path.exists():
                frame = pygame.image.load(str(frame_path)).convert_alpha()
                self.wizard_frames.append(frame)

        for name in ("hellfang_alpha", "crystal_warden", "void_guardian"):
            self.enemies[name] = self.image(f"enemies/{name}.png")

        self.spectral_hand = self.image("ui/spectral_hand.png")
        return self

    def wizard_animation_frames(self, animation_name):
        """Return indices from the generated wizard pose sheet."""
        sequences = {
            "idle": [0, 1, 5, 7],
            "move": [0, 2, 3, 1],
            "run": [2, 3, 0, 1],
            "cast": [2, 3, 4, 5],
            "hurt": [6, 6, 5],
            "shield": [4, 5],
            "jump": [3, 4],
            "fall": [6, 6, 5],
            "land": [5, 7],
        }
        if not self.wizard_frames:
            return []
        return [self.wizard_frames[index % len(self.wizard_frames)] for index in sequences[animation_name]]


class SpriteAnimation:
    """Small frame player used by characters and animated effects."""

    def __init__(self, frames, frame_duration=0.12, loop=True):
        self.frames = frames
        self.frame_duration = frame_duration
        self.loop = loop
        self.elapsed = 0.0
        self.index = 0
        self.finished = False

    @property
    def image(self):
        if not self.frames:
            return None
        return self.frames[min(self.index, len(self.frames) - 1)]

    def reset(self):
        self.elapsed = 0.0
        self.index = 0
        self.finished = False

    def update(self, delta_time):
        if not self.frames or self.finished:
            return
        self.elapsed += delta_time
        while self.elapsed >= self.frame_duration:
            self.elapsed -= self.frame_duration
            self.index += 1
            if self.index >= len(self.frames):
                if self.loop:
                    self.index = 0
                else:
                    self.index = len(self.frames) - 1
                    self.finished = True
                    break
