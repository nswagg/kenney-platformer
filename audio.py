"""Sound effects for actions in the game."""

import pygame

from world import ASSETS

SOUND_LEVELS = {"jump": -6, "step": -10, "coin": -12, "bounce": -4, "success": -6}


class Audio:
    """Plays action sounds and runs footsteps on their own mixer channel."""

    def __init__(self):
        self.sounds = {}
        self.footsteps = None
        if pygame.mixer.get_init():
            # Reserve one channel so action sounds leave the footstep loop alone.
            pygame.mixer.set_reserved(1)
            self.footsteps = pygame.mixer.Channel(0)
            for name, db in SOUND_LEVELS.items():
                sound = pygame.mixer.Sound(ASSETS / "sfx" / f"{name}.wav")
                # Convert decibel setting to Pygame's volume scale.
                sound.set_volume(10 ** (db / 20))
                self.sounds[name] = sound

    def update(self, effects, stepping):
        """Play new sounds and keep footsteps going while the player runs."""
        if self.footsteps is None:
            return
        for effect in effects:
            self.sounds[effect].play()
        if stepping and not self.footsteps.get_busy():
            self.footsteps.play(self.sounds["step"], loops=-1)
        elif not stepping and self.footsteps.get_busy():
            self.footsteps.stop()
