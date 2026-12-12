"""The fixed camera and world drawing."""

import pygame

from world import ASSETS

VIEW_SIZE = (384, 216)
WINDOW_SIZE = (1152, 648)
BACKGROUND = (77, 77, 77)


class Camera:
    """Draws the level and its moving sprites at the game's pixel scale."""

    def __init__(self, world):
        self.world = world
        self.canvas = pygame.Surface(VIEW_SIZE).convert()
        self.terrain = self.canvas.copy()
        self.terrain.fill(BACKGROUND)
        self.atlas = pygame.image.load(ASSETS / "monochrome_tilemap_transparent.png").convert_alpha()

        # The terrain stays still, so build its image once. The atlas has a one-pixel gap.
        size = world.tile_size
        stride = world.atlas_stride
        for x, y, col, row, _ in world.cells:
            position = self.world_to_canvas(x * size, y * size)
            atlas_area = (col * stride, row * stride, size, size)
            self.terrain.blit(self.atlas, position, atlas_area)

        self.gem_frames = []
        for y in (68, 51):
            image = self.atlas.subsurface((34, y, 16, 16)).copy()
            image.fill((0, 255, 255, 255), special_flags=pygame.BLEND_RGBA_MULT)
            self.gem_frames.append(image)

    @staticmethod
    def world_to_canvas(x, y):
        """Put world position (0, 0) in the center of the picture."""
        return round(x) + VIEW_SIZE[0] // 2, round(y) + VIEW_SIZE[1] // 2

    def draw(self, screen, player, elapsed, confetti=None):
        """Draw the world first so the HUD can be added above it."""
        self.canvas.blit(self.terrain, (0, 0))
        x, y = self.world.bounce_pad
        pad_area = (self.world.pad_frame_x, 136, 16, 16)
        self.canvas.blit(self.atlas, self.world_to_canvas(x - 8, y - 8), pad_area)

        # Give each gem a different starting point in the animation.
        for index, gem in enumerate(self.world.gems):
            if gem in self.world.remaining_gems:
                frame_number = int(elapsed * 1.5 + index / 4)
                image = self.gem_frames[frame_number % len(self.gem_frames)]
                x, y = gem
                self.canvas.blit(image, self.world_to_canvas(x - 8, y - 8))

        image, position = player.sprite(self.atlas)
        self.canvas.blit(image, self.world_to_canvas(*position))
        if confetti is not None:
            confetti.draw(self.canvas, self.world_to_canvas)
        # Scale the whole view up in one step to keep the pixels crisp.
        pygame.transform.scale(self.canvas, WINDOW_SIZE, screen)
