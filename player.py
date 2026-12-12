"""Player movement, collisions, and animation frames."""

import pygame

PHYSICS_STEPS_PER_SECOND = 60
STEP = 1 / PHYSICS_STEPS_PER_SECOND
GRAVITY = 980
HARD_LANDING_SPEED = 500
JUMP_WINDOW_TICKS = 6  # One tenth of a second at 60 physics steps per second.
MAX_JUMPS = 2

# Each animation lists its frames per second and each frame's X on the sprite sheet.
PLAYER_FRAMES = {
    "idle": (1, (0, 17)),
    "run": (5, (17, 51)),
    "jump": (5, (51, 68)),
    "falling": (0, (85,)),
    "landing": (0, (102,)),
}


class Player:
    """Moves through the world and picks the sprite that matches its motion."""

    def __init__(self, spawn, tuning):
        self.tuning = tuning
        x, y = spawn
        # The sprite's center sits 3 pixels above the hitbox center.
        self.hitbox = pygame.FRect(x - 5, y - 2, 10, 10)
        self.vertical_speed = 0.0
        self.grounded = False
        self.jump_ticks_left = 0
        self.jumps_used = 0
        self.direction = 0
        self.facing_left = False
        self.animation = "idle"
        self.animation_time = 0.0
        self._landing_speed = 0.0

    @property
    def walking(self):
        """Let the game know when to play footstep sounds."""
        return self.direction != 0 and self.grounded and self.vertical_speed == 0

    def move(self, direction, jump_pressed, solid_tiles):
        """Read movement for one tick and return whether the player jumped."""
        self.direction = direction # Track last frame
        if direction != 0:
            self.facing_left = direction < 0

        # Count down from the last grounded tick. Both jumps use this short window.
        if self.grounded:
            self.jump_ticks_left = JUMP_WINDOW_TICKS
            self.jumps_used = 0
        else: # not grounded. Apply downward force
            self.vertical_speed += GRAVITY * STEP

        jumped = False
        if jump_pressed and self.jump_ticks_left > 0 and self.jumps_used <= MAX_JUMPS:
            # Screen Y increases downward, so a negative speed moves the player up.
            self.vertical_speed = -self.tuning.jump_power # jump force
            self.jump_ticks_left -= 1 # decrement timer now that player is jumping
            self.jumps_used += 1 # increase jump count for tracker
            jumped = True

        # Move one axis at a time so walls and floors can stop motion separately.
        distance = self.tuning.run_speed * STEP

        self._move_horizontal(direction * distance, solid_tiles)
        self._landing_speed = self.vertical_speed
        self._move_vertical(self.vertical_speed * STEP, solid_tiles)

        return jumped

    def update_animation(self):
        """Choose a pose after movement and bounce pads have updated the speed."""
        if self.vertical_speed < 0:
            next_animation = "jump"
        elif self.grounded and self._landing_speed > HARD_LANDING_SPEED:
            next_animation = "landing"
        elif not self.grounded:
            next_animation = "falling"
        elif self.direction != 0:
            next_animation = "run"
        else:
            next_animation = "idle"

        if next_animation == self.animation:
            self.animation_time += STEP
        else:
            self.animation = next_animation
            self.animation_time = 0.0

    def sprite(self, atlas):
        """Return the current frame and its top-left position in the world."""
        fps, frames = PLAYER_FRAMES[self.animation]
        frame_number = int(self.animation_time * fps)
        # Wrap back to the first frame when an animation reaches the end.
        frame_x = frames[frame_number % len(frames)]
        image = atlas.subsurface((frame_x, 221, 16, 16))
        if self.facing_left:
            image = pygame.transform.flip(image, True, False)
        position = (self.hitbox.centerx - 8, self.hitbox.centery - 11)
        return image, position

    def _move_horizontal(self, distance, solid_tiles):
        """Shorten the step if a wall sits in the player's path."""
        if distance == 0:
            return

        body = self.hitbox
        travel = distance
        for tile in solid_tiles:
            # Only tiles at the player's height can block horizontal movement.
            if body.bottom <= tile.top or body.top >= tile.bottom:
                continue
            if distance > 0 and body.right <= tile.left:
                travel = min(travel, tile.left - body.right)
            elif distance < 0 and body.left >= tile.right:
                travel = max(travel, tile.right - body.left)
        body.x += travel

    def _move_vertical(self, distance, solid_tiles):
        """Stop at the nearest floor or ceiling and record floor contact."""
        body = self.hitbox
        travel = distance
        hit = False
        for tile in solid_tiles:
            if body.right <= tile.left or body.left >= tile.right:
                continue

            # Check the gap before moving so fast falls can still hit thin platforms.
            gap_to_floor = tile.top - body.bottom
            gap_to_ceiling = tile.bottom - body.top
            # A zero gap keeps the player grounded when standing still.
            if distance >= 0 and 0 <= gap_to_floor <= travel:
                travel = gap_to_floor
                hit = True
            elif distance < 0 and travel <= gap_to_ceiling <= 0:
                travel = gap_to_ceiling
                hit = True

        body.y += travel
        self.grounded = hit and distance >= 0
        if hit:
            self.vertical_speed = 0.0
