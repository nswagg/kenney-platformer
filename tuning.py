"""Values shared by the game, player, and live sandbox controls."""


class GameTuning:
    """Hold the editable gameplay values for one session."""

    def __init__(self):
        self.restore_defaults()

    def restore_defaults(self):
        """Update the shared values so the player sees the reset too."""
        self.jump_power = 250
        self.run_speed = 100
        self.bounce_power = 400
        self.gem_value = 5
