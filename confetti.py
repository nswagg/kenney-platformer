"""A small burst of colored paper for collecting the last gem."""

import random

import pygame

COLORS = ("#62f4e0", "#ffdc6a", "#ff83b4", "#b7ed78", "#bda2ff", "#ffa766")
PIECE_COUNT = 30
GRAVITY = 210


class Confetti:
    """Launch, move, and draw short-lived pixel confetti."""

    def __init__(self):
        self.pieces = []

    def burst(self, position):
        """Launch pieces upward and outward from a point in the level."""
        for index in range(PIECE_COUNT):
            # Cycle through the colors so every burst uses the full palette.
            piece = {
                "position": pygame.Vector2(position),
                "velocity": pygame.Vector2(random.uniform(-90, 90), random.uniform(-130, -55)),
                "color": COLORS[index % len(COLORS)],
                "size": random.choice(((2, 2), (2, 3), (3, 2))),
                "time_left": random.uniform(0.65, 1.15),
            }
            self.pieces.append(piece)

    def update(self, seconds):
        """Move the pieces, pull them downward, and remove expired ones."""
        for piece in self.pieces:
            piece["velocity"].y += GRAVITY * seconds
            piece["position"] += piece["velocity"] * seconds
            piece["time_left"] -= seconds
        self.pieces = [piece for piece in self.pieces if piece["time_left"] > 0]

    def draw(self, surface, world_to_canvas):
        """Draw tiny rectangles at the same pixel scale as the level."""
        for piece in self.pieces:
            x, y = world_to_canvas(*piece["position"])
            width, height = piece["size"]
            pygame.draw.rect(surface, piece["color"], (x, y, width, height))
