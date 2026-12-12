"""The gem counter drawn above the world."""

import pygame

from world import ASSETS


class HUD:
    """Draws the gem count in the lower-left corner of the window."""

    def __init__(self):
        icon = pygame.image.load(ASSETS / "tile_0082.png").convert_alpha()
        icon.fill((0, 255, 255, 255), special_flags=pygame.BLEND_RGBA_MULT)
        icon = pygame.transform.scale(icon, (24, 24))
        self.font = pygame.font.Font(None, 32)

        # Build the panel once. The shadow, fill, border, and icon stay the same.
        self.panel = pygame.Surface((64, 50), pygame.SRCALPHA)
        pygame.draw.rect(self.panel, (0, 0, 0, 160), (0, 2, 64, 48), border_radius=4)
        pygame.draw.rect(self.panel, (134, 134, 134, 128), (0, 0, 64, 48), border_radius=4)
        pygame.draw.rect(self.panel, (204, 204, 204), (0, 0, 64, 48), 2, border_radius=4)
        self.panel.blit(icon, (6, 12))
        self.last_score = None
        self.score_text = None

    def draw(self, screen, score):
        """Render the number when it changes and draw the counter at window size."""
        if score != self.last_score:
            self.last_score = score
            self.score_text = self.font.render(str(score), True, (255, 255, 255))
        screen.blit(self.panel, (16, screen.get_height() - 64))
        text_position = self.score_text.get_rect(center=(61, screen.get_height() - 40))
        screen.blit(self.score_text, text_position)
