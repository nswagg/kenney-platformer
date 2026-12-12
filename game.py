"""The game loop and how it connects input, gameplay, drawing, and sound."""

import pygame

from audio import Audio
from camera import Camera, WINDOW_SIZE
from confetti import Confetti
from hud import HUD
from player import Player, STEP
from sandbox import PANEL_WIDTH, Sandbox
from tuning import GameTuning
from world import World

LEFT_KEYS = (pygame.K_a, pygame.K_LEFT)
RIGHT_KEYS = (pygame.K_d, pygame.K_RIGHT)
JUMP_KEYS = (pygame.K_SPACE, pygame.K_w, pygame.K_UP)


class Game:
    """Runs one playthrough and passes information between its parts."""

    def __init__(self, world):
        self.world = world
        self.tuning = GameTuning()
        self.restart_level()

    def restart_level(self):
        """Start a fresh run with the current tuning values."""
        self.world.reset()
        self.player = Player(self.world.spawn, self.tuning)
        self.confetti = Confetti()
        self.score = 0
        self.elapsed = 0.0

    def update(self, direction=0, jump_pressed=False):
        """Move the player, check world interactions, and return sounds to play."""
        self.elapsed += STEP
        self.confetti.update(STEP)
        sounds = []
        if self.player.move(direction, jump_pressed, self.world.solid_tiles):
            sounds.append("jump")

        # Check the pad and gems at the position the player just moved to.
        if self.world.update_bounce_pad(self.player.hitbox):
            self.player.vertical_speed = -self.tuning.bounce_power
            sounds.append("bounce")
        gems_collected = self.world.collect_gems(self.player.hitbox)
        for _ in range(gems_collected):
            self.score += self.tuning.gem_value
            sounds.append("coin")
        # The last pickup triggers the burst even if gems are worth zero points.
        if gems_collected and not self.world.remaining_gems:
            self.confetti.burst(self.player.hitbox.midtop)
            sounds.append("success")

        self.player.update_animation()
        return sounds

    def run(self, screen, sandbox_enabled=False):
        """Run the game until the player closes the window or presses Esc."""
        camera = Camera(self.world)
        hud = HUD()
        audio = Audio()
        gameplay_area = screen
        sandbox = None
        if sandbox_enabled:
            width, height = WINDOW_SIZE
            # Keep the camera and HUD at their normal size inside the wider window.
            gameplay_area = screen.subsurface((0, 0, width, height))
            panel = screen.subsurface((width, 0, PANEL_WIDTH, height))
            sandbox = Sandbox(self.tuning, panel)

        clock = pygame.time.Clock()
        time_until_caught_up = 0.0
        held_keys = set()
        pending_jump = False

        while True:
            # Save time for physics, with a cap after a pause or slow frame.
            time_until_caught_up += min(clock.tick(120) / 1000, 0.25)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if sandbox is not None and sandbox.handle_event(event):
                    self.restart_level()
                    held_keys.clear()
                    pending_jump = False
                    time_until_caught_up = 0.0
                    audio.update((), False)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return
                    if event.key in JUMP_KEYS:
                        jump_is_held = any(key in held_keys for key in JUMP_KEYS)
                        if not jump_is_held:
                            # Save a new press until the next physics step can use it.
                            pending_jump = True
                    held_keys.add(event.key)
                elif event.type == pygame.KEYUP:
                    held_keys.discard(event.key)
                elif event.type == pygame.WINDOWFOCUSLOST:
                    # Clear held keys so switching windows can't leave movement stuck.
                    held_keys.clear()
                    pending_jump = False

            left_held = any(key in held_keys for key in LEFT_KEYS)
            right_held = any(key in held_keys for key in RIGHT_KEYS)
            direction = 0
            if left_held and not right_held:
                direction = -1
            elif right_held and not left_held:
                direction = 1

            # Advance physics in 1/60-second steps, even if drawing runs faster or slower.
            while time_until_caught_up >= STEP:
                effects = self.update(direction, pending_jump)
                audio.update(effects, self.player.walking)
                pending_jump = False
                time_until_caught_up -= STEP

            camera.draw(gameplay_area, self.player, self.elapsed, self.confetti)
            hud.draw(gameplay_area, self.score)
            if sandbox is not None:
                sandbox.draw()
            pygame.display.flip()


def run(sandbox_enabled=False):
    """Open the window and start the game with the exported world."""
    pygame.mixer.pre_init(44100)
    pygame.init()
    try:
        width, height = WINDOW_SIZE
        if sandbox_enabled:
            width += PANEL_WIDTH
        screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Platformer | Sandbox" if sandbox_enabled else "Platformer")
        game = Game(World.load())
        game.run(screen, sandbox_enabled)
    finally:
        pygame.quit()
