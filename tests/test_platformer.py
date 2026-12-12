from collections import Counter
import os
import runpy
import sys
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from audio import Audio
from camera import Camera, WINDOW_SIZE
from game import Game
from hud import HUD
from world import World


def world_with(*cells, spawn=(8, 8), pad=(100, 100), gems=()):
    return World(16, 17, spawn, pad, gems, tuple(cells))


class MovementTests(unittest.TestCase):
    def test_floor_and_ceiling_keep_the_player_out_of_terrain(self):
        game = Game(world_with((0, 1, 0, 0, 16), (0, -1, 0, 0, 16)))
        game.update()
        self.assertTrue(game.player.grounded)
        self.assertEqual(game.player.hitbox.bottom, 16)

        game.update(jump_pressed=True)
        self.assertEqual(game.player.animation, "jump")
        for _ in range(4):
            game.update()
        self.assertGreaterEqual(game.player.hitbox.top, 0)
        for _ in range(30):
            game.update()
        self.assertTrue(game.player.grounded)
        self.assertEqual(game.player.hitbox.bottom, 16)

    def test_wall_and_partial_platform(self):
        game = Game(world_with((1, 0, 0, 0, 8), spawn=(8, 4)))
        game.player.vertical_speed = -980 / 60
        game.update(1)
        game.update(1)
        self.assertEqual(game.player.hitbox.right, 16)
        for _ in range(20):
            game.update(1)
        self.assertGreater(game.player.hitbox.left, 16)

        game = Game(world_with((0, 0, 0, 0, 8), spawn=(8, -24)))
        for _ in range(30):
            game.update()
        self.assertTrue(game.player.grounded)
        self.assertEqual(game.player.hitbox.bottom, 0)

    def test_decorations_do_not_block(self):
        game = Game(world_with((0, 1, 0, 0, 0), (0, 2, 0, 0, 16)))
        for _ in range(30):
            game.update()
        self.assertTrue(game.player.grounded)
        self.assertEqual(game.player.hitbox.bottom, 32)

    def test_walk_off_coyote_time(self):
        game = Game(world_with((0, 1, 0, 0, 16), spawn=(20, 8)))
        game.update()
        game.update(1)
        self.assertFalse(game.player.grounded)
        self.assertIn("jump", game.update(1, jump_pressed=True))

    def test_second_jump_is_limited_to_the_coyote_window(self):
        world = world_with((0, 1, 0, 0, 16))
        game = Game(world)
        game.update()
        game.update(jump_pressed=True)
        for _ in range(4):
            game.update()
        self.assertIn("jump", game.update(jump_pressed=True))
        self.assertEqual(game.player.vertical_speed, -250)
        self.assertNotIn("jump", game.update(jump_pressed=True))

        game = Game(world)
        game.update()
        game.update(jump_pressed=True)
        for _ in range(5):
            game.update()
        self.assertNotIn("jump", game.update(jump_pressed=True))

    def test_animation_and_footsteps_follow_contact(self):
        game = Game(world_with((0, 1, 0, 0, 16), (1, 1, 0, 0, 16)))
        game.update()
        game.update(1)
        self.assertEqual(game.player.animation, "run")
        self.assertTrue(game.player.walking)

        game.update(-1, jump_pressed=True)
        self.assertEqual(game.player.animation, "jump")
        self.assertTrue(game.player.facing_left)
        self.assertFalse(game.player.walking)

        game.player.vertical_speed = 520
        game.update(1)
        self.assertEqual(game.player.animation, "landing")
        game.update(1)
        self.assertEqual(game.player.animation, "run")


class InteractionTests(unittest.TestCase):
    def test_pad_bounces_once_per_entry(self):
        game = Game(world_with(pad=(8, 8)))
        self.assertEqual(game.update(), ["bounce"])
        self.assertEqual(game.player.vertical_speed, -400)
        self.assertEqual(game.update(), [])
        self.assertGreater(game.player.vertical_speed, -400)
        for _ in range(90):
            if "bounce" in game.update():
                break
        else:
            self.fail("Returning to the pad should trigger a new bounce")
        for _ in range(6):
            game.update()
        self.assertEqual(game.world.pad_frame_x, 51)

    def test_each_gem_scores_once(self):
        game = Game(world_with(gems=((8, 11), (36, 11))))
        self.assertEqual(game.update(), ["coin"])
        self.assertEqual(game.update(), [])
        self.assertEqual(game.score, 5)

        game.player.hitbox.center = (36, 11)
        self.assertEqual(game.update(), ["coin", "success"])
        self.assertEqual(game.score, 10)
        self.assertFalse(game.world.remaining_gems)


class WorldAndStartupTests(unittest.TestCase):
    def test_saved_world_counts_and_positions(self):
        world = World.load()
        self.assertEqual(Counter(cell[-1] for cell in world.cells), {0: 46, 8: 8, 16: 172})
        self.assertEqual(len({cell[:2] for cell in world.cells}), 226)
        self.assertEqual(world.spawn, (24, 16))
        self.assertEqual(world.bounce_pad, (104, 89))
        self.assertEqual(world.gems, ((-88, 40), (-24, -56), (40, -56), (166, 88)))

    def test_headless_camera_and_hud_draw_terrain_gems_and_counter(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        screen = pygame.display.set_mode(WINDOW_SIZE)
        game = Game(World.load())
        camera = Camera(game.world)
        hud = HUD()
        camera.draw(screen, game.player, game.elapsed)
        hud.draw(screen, game.score)
        self.assertEqual(screen.get_size(), (1152, 648))
        self.assertEqual(screen.get_at((200, 150))[:3], (77, 77, 77))
        self.assertGreater(pygame.mask.from_threshold(screen, (0, 255, 255), (1, 1, 1)).count(), 200)
        self.assertEqual(hud.last_score, 0)
        game.score = 20
        camera.draw(screen, game.player, game.elapsed)
        hud.draw(screen, game.score)
        self.assertEqual(hud.last_score, 20)

    def test_mixer_loads_effects_and_gates_footsteps(self):
        pygame.mixer.init()
        self.addCleanup(pygame.mixer.quit)
        audio = Audio()
        self.assertEqual(set(audio.sounds), {"jump", "step", "coin", "bounce", "success"})
        audio.update(("jump", "coin", "bounce", "success"), True)
        self.assertGreater(audio.sounds["success"].get_num_channels(), 0)
        self.assertTrue(audio.footsteps.get_busy())
        audio.update((), False)
        self.assertFalse(audio.footsteps.get_busy())

    def test_pad_draws_godot_frames_once_then_rests(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        screen = pygame.display.set_mode(WINDOW_SIZE)
        game = Game(world_with(spawn=(80, 8), pad=(8, 8)))
        camera = Camera(game.world)
        pad_rect = (192, 108, 16, 16)

        def check_frame(atlas_x):
            camera.draw(screen, game.player, game.elapsed)
            expected = pygame.Surface((16, 16))
            expected.fill((77, 77, 77))
            expected.blit(camera.atlas, (0, 0), (atlas_x, 136, 16, 16))
            actual = camera.canvas.subsurface(pad_rect)
            self.assertEqual(pygame.image.tobytes(actual, "RGB"), pygame.image.tobytes(expected, "RGB"))

        check_frame(68)
        game.player.hitbox.center = (8, 8)
        self.assertIn("bounce", game.update())
        game.player.hitbox.centerx = 80  # Keep the player sprite out of the pad crop.

        for atlas_x in (68, 51, 85, 51, 68):
            for _ in range(6):
                check_frame(atlas_x)
                game.update()

        for _ in range(30):
            game.update()
        check_frame(68)

    def test_entry_point_loads_and_closes_headlessly(self):
        pygame.display.init()
        self.addCleanup(pygame.quit)
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        with patch.object(sys, "argv", ["main.py"]):
            runpy.run_module("main", run_name="__main__")
        self.assertFalse(pygame.get_init())


if __name__ == "__main__":
    unittest.main()
