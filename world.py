"""The level layout, solid terrain, gems, and bounce pad."""

import json
from pathlib import Path

from pygame import FRect

ASSETS = Path(__file__).resolve().parent / "assets"
GEM_RADIUS = 8
PAD_FRAME_X = (68, 51, 85, 51, 68)
PAD_TICKS_PER_FRAME = 6  # Ten sprite frames per second at 60 physics ticks per second.
PAD_LAST_FRAME_TICK = (len(PAD_FRAME_X) - 1) * PAD_TICKS_PER_FRAME


class World:
    """Loads the level and tracks which gems and pad contacts are active."""

    def __init__(self, tile_size, atlas_stride, spawn, bounce_pad, gems, cells):
        self.tile_size = tile_size
        self.atlas_stride = atlas_stride
        self.spawn = spawn
        self.bounce_pad = bounce_pad
        self.gems = gems
        self.cells = cells
        pad_x, pad_y = bounce_pad
        self._pad_hitbox = FRect(pad_x - 4, pad_y - 6, 8, 13)
        self.reset()

        # Turn each solid tile into a collision box. Decorative tiles have height zero.
        self.solid_tiles = []
        for x, y, _, _, height in cells:
            if height > 0:
                tile = FRect(x * tile_size, y * tile_size, tile_size, height)
                self.solid_tiles.append(tile)

    @classmethod
    def load(cls, path=ASSETS / "room.json"):
        """Read the level exported from Godot."""
        data = json.loads(path.read_text(encoding="utf-8"))
        # JSON gives us lists. Gem coordinates use tuples so they can go in a set.
        gems = tuple((x, y) for x, y in data["gems"])
        cells = tuple(tuple(cell) for cell in data["cells"])
        return cls(
            tile_size=data["tile_size"],
            atlas_stride=data["atlas_stride"],
            spawn=tuple(data["spawn"]),
            bounce_pad=tuple(data["bounce_pad"]),
            gems=gems,
            cells=cells,
        )

    def reset(self):
        """Restore the gems and the resting bounce pad without rebuilding the level."""
        self.remaining_gems = set(self.gems)
        self._player_on_pad = False
        self._pad_animation_tick = PAD_LAST_FRAME_TICK

    def update_bounce_pad(self, hitbox):
        """Advance the animation and report when the player first touches the pad."""
        touching_pad = hitbox.colliderect(self._pad_hitbox)
        entered = touching_pad and not self._player_on_pad
        self._player_on_pad = touching_pad

        # Start on contact and hold the last frame until the next bounce.
        if entered:
            self._pad_animation_tick = 0
        elif self._pad_animation_tick < PAD_LAST_FRAME_TICK:
            self._pad_animation_tick += 1
        return entered

    @property
    def pad_frame_x(self):
        """Give the camera the current frame's X position on the sprite sheet."""
        frame = self._pad_animation_tick // PAD_TICKS_PER_FRAME
        return PAD_FRAME_X[frame]

    def collect_gems(self, hitbox):
        """Remove touched gems and return how many the player picked up."""
        collected = 0
        for gem in self.gems:
            if gem in self.remaining_gems and self._gem_touches_player(gem, hitbox):
                self.remaining_gems.remove(gem)
                collected += 1
        return collected

    @staticmethod
    def _gem_touches_player(gem, hitbox):
        """Check whether the gem's circle reaches the player's rectangle."""
        x, y = gem
        # Keep each coordinate within the hitbox to find its closest point to the gem.
        closest_x = min(max(x, hitbox.left), hitbox.right)
        closest_y = min(max(y, hitbox.top), hitbox.bottom)
        dx = x - closest_x
        dy = y - closest_y
        # Squaring both sides checks the distance without taking a square root.
        return dx * dx + dy * dy <= GEM_RADIUS * GEM_RADIUS
