import os
import runpy
import sys
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from camera import WINDOW_SIZE
from game import Game
from player import GRAVITY, STEP
from sandbox import PANEL_WIDTH, SLIDERS, Sandbox
from world import World


def world_with(*cells, pad=(100, 100), gems=()):
    return World(16, 17, (8, 8), pad, gems, cells)


class LiveTuningTests(unittest.TestCase):
    def test_run_speed_changes_on_next_tick(self):
        game = Game(world_with())
        game.update(1)
        self.assertAlmostEqual(game.player.hitbox.centerx, 8 + 100 * STEP, places=5)
        x = game.player.hitbox.centerx
        game.tuning.run_speed = 200
        game.update(1)
        self.assertAlmostEqual(game.player.hitbox.centerx, x + 200 * STEP, places=5)

    def test_jump_uses_new_power_at_next_launch(self):
        game = Game(world_with((0, 1, 0, 0, 16)))
        game.update()
        game.tuning.jump_power = 330
        self.assertIn("jump", game.update(jump_pressed=True))
        self.assertEqual(game.player.vertical_speed, -330)
        game.tuning.jump_power = 450
        game.update()
        self.assertAlmostEqual(game.player.vertical_speed, -330 + GRAVITY * STEP)
        self.assertIn("jump", game.update(jump_pressed=True))
        self.assertEqual(game.player.vertical_speed, -450)

    def test_bounce_uses_new_power_on_next_contact(self):
        game = Game(world_with(pad=(8, 8)))
        self.assertIn("bounce", game.update())
        game.tuning.bounce_power = 650
        self.assertNotIn("bounce", game.update())
        self.assertAlmostEqual(game.player.vertical_speed, -400 + GRAVITY * STEP)
        game.player.hitbox.centerx = 80
        game.update()
        game.player.hitbox.center = (8, 8)
        self.assertIn("bounce", game.update())
        self.assertEqual(game.player.vertical_speed, -650)

    def test_gem_value_changes_only_future_pickups(self):
        game = Game(world_with(gems=((8, 11), (40, 11), (72, 11))))
        self.assertIn("coin", game.update())
        game.tuning.gem_value = 12
        self.assertEqual(game.score, 5)
        game.player.hitbox.center = (40, 11)
        self.assertIn("coin", game.update())
        self.assertEqual(game.score, 17)
        game.tuning.gem_value = 0
        game.player.hitbox.center = (72, 11)
        self.assertIn("coin", game.update())
        self.assertEqual(game.score, 17)
        self.assertFalse(game.world.remaining_gems)


class SandboxPanelTests(unittest.TestCase):
    def setUp(self):
        pygame.display.init()
        pygame.font.init()
        self.addCleanup(pygame.quit)
        width, height = WINDOW_SIZE
        self.screen = pygame.Surface((width + PANEL_WIDTH, height))
        self.game = Game(world_with(pad=(8, 8), gems=((8, 11),)))
        self.sandbox = Sandbox(self.game.tuning, self.screen.subsurface((width, 0, PANEL_WIDTH, height)))

    def click(self, x, y):
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(WINDOW_SIZE[0] + x, y))
        return self.sandbox.handle_event(event)

    def test_sliders_clamp_snap_to_steps_and_select_the_code(self):
        for index, slider in enumerate(SLIDERS):
            field = slider["field"]
            minimum, maximum, step = slider["range"]
            y = 154 + index * 79
            with self.subTest(field=field):
                self.assertFalse(self.click(100, y))
                self.assertEqual(self.sandbox.selected, index)
                self.assertEqual((getattr(self.game.tuning, field) - minimum) % step, 0)
                self.assertLessEqual(self.sandbox.code_font.size(slider["code"])[0], 294)
                for x, expected in ((10, minimum), (350, maximum)):
                    event = pygame.event.Event(pygame.MOUSEMOTION, pos=(WINDOW_SIZE[0] + x, y))
                    self.sandbox.handle_event(event)
                    self.assertEqual(getattr(self.game.tuning, field), expected)
                self.sandbox.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1))
                self.sandbox.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(0, y)))
                self.assertEqual(getattr(self.game.tuning, field), maximum)
                self.sandbox.draw()

    def test_restart_clears_run_but_keeps_tuning(self):
        self.game.tuning.gem_value = 11
        self.game.update()
        for _ in range(6):
            self.game.update()
        self.assertEqual(self.game.world.pad_frame_x, 51)
        self.assertEqual(self.game.score, 11)
        self.assertTrue(self.click(85, 592))
        self.game.restart_level()
        self.assertEqual(self.game.score, 0)
        self.assertEqual(self.game.elapsed, 0)
        self.assertEqual(self.game.player.hitbox.center, (8, 11))
        self.assertEqual(self.game.world.remaining_gems, {(8, 11)})
        self.assertEqual(self.game.world.pad_frame_x, 68)
        self.assertEqual(self.game.tuning.gem_value, 11)
        self.assertIn("bounce", self.game.update())
        self.assertEqual(self.game.score, 11)

    def test_restore_defaults_keeps_the_current_run(self):
        tuning = self.game.tuning
        tuning.jump_power = 310
        tuning.run_speed = 120
        tuning.bounce_power = 550
        tuning.gem_value = 11
        self.game.update()
        hitbox = self.game.player.hitbox.copy()
        self.assertFalse(self.click(245, 592))
        self.assertEqual((tuning.jump_power, tuning.run_speed, tuning.bounce_power, tuning.gem_value), (250, 100, 400, 5))
        self.assertIs(self.game.player.tuning, tuning)
        self.assertEqual(self.game.player.hitbox, hitbox)
        self.assertEqual(self.game.player.vertical_speed, -550)
        self.assertEqual(self.game.score, 11)
        self.assertFalse(self.game.world.remaining_gems)

    def test_launch_flag_opens_the_wide_window(self):
        pygame.display.init()
        self.addCleanup(pygame.quit)
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        with patch.object(sys, "argv", ["main.py", "--sandbox"]):
            with patch.object(pygame.display, "set_mode", wraps=pygame.display.set_mode) as set_mode:
                runpy.run_module("main", run_name="__main__")
        set_mode.assert_called_once_with((1504, 648))
