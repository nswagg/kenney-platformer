import os
from random import Random
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from camera import Camera, WINDOW_SIZE
from confetti import COLORS, Confetti, PIECE_COUNT
from game import Game
from player import STEP
from world import World


class ConfettiTests(unittest.TestCase):
    def test_only_the_last_pickup_triggers_a_burst_even_at_zero_points(self):
        world = World(16, 17, (8, 8), (100, 100), ((8, 11), (40, 11)), ())
        game = Game(world)
        game.tuning.gem_value = 0
        self.assertEqual(game.update(), ["coin"])
        self.assertFalse(game.confetti.pieces)

        game.player.hitbox.center = (40, 11)
        self.assertEqual(game.update(), ["coin", "success"])
        self.assertEqual(game.score, 0)
        self.assertEqual(len(game.confetti.pieces), PIECE_COUNT)
        self.assertEqual({piece["color"] for piece in game.confetti.pieces}, set(COLORS))
        self.assertEqual(game.update(), [])
        self.assertEqual(len(game.confetti.pieces), PIECE_COUNT)

        game.restart_level()
        self.assertFalse(game.confetti.pieces)
        self.assertEqual(len(world.remaining_gems), 2)
        game.update()
        game.player.hitbox.center = (40, 11)
        self.assertEqual(game.update(), ["coin", "success"])
        self.assertEqual(len(game.confetti.pieces), PIECE_COUNT)

    def test_camera_draws_the_colors_and_pieces_expire(self):
        pygame.display.init()
        self.addCleanup(pygame.quit)
        screen = pygame.display.set_mode(WINDOW_SIZE)
        game = Game(World.load())
        camera = Camera(game.world)
        confetti = Confetti()
        with patch("confetti.random", Random(7)):
            confetti.burst((0, 0))
        for _ in range(10):
            confetti.update(STEP)
        camera.draw(screen, game.player, game.elapsed, confetti)
        rendered_colors = {
            tuple(camera.canvas.get_at((x, y)))[:3]
            for x in range(174, 211)
            for y in range(82, 109)
        }
        palette = {tuple(pygame.Color(color))[:3] for color in COLORS}
        self.assertEqual(rendered_colors & palette, palette)

        for _ in range(72):
            confetti.update(STEP)
        self.assertFalse(confetti.pieces)
