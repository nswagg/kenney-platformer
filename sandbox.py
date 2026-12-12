"""The live tuning panel drawn beside the platformer."""

import pygame

PANEL_WIDTH = 352
SLIDERS = (
    {
        "field": "jump_power", "label": "Jump power", "range": (100, 500, 10), "unit": "px/s",
        "code": "-self.tuning.jump_power", "effect": "Takes effect on the next valid jump.",
    },
    {
        "field": "run_speed", "label": "Run speed", "range": (25, 250, 5), "unit": "px/s",
        "code": "self.tuning.run_speed * STEP", "effect": "Takes effect on the next movement tick.",
    },
    {
        "field": "bounce_power", "label": "Bounce power", "range": (150, 700, 25), "unit": "px/s",
        "code": "-self.tuning.bounce_power", "effect": "Takes effect on the next bounce.",
    },
    {
        "field": "gem_value", "label": "Gem value", "range": (0, 20, 1), "unit": "pts",
        "code": "self.tuning.gem_value", "effect": "Applies to the next gem you pick up.",
    },
)

BACKGROUND = "#1c2329"
ACTIVE_ROW = "#273940"
TRACK = "#52676e"
ACCENT = "#76e7db"
TEXT = "#f1f5f3"
MUTED = "#bccbcf"


class Sandbox:
    """Display tuning values and apply slider changes while the game runs."""

    def __init__(self, tuning, panel):
        self.tuning = tuning
        self.panel = panel
        self.selected = 0
        self.dragged = None
        self.title_font = pygame.font.SysFont("segoeui", 34, bold=True)
        self.label_font = pygame.font.SysFont("segoeui", 20, bold=True)
        self.body_font = pygame.font.SysFont("segoeui", 17)
        self.code_font = pygame.font.SysFont("consolas", 16)
        self.restart_button = pygame.Rect(20, 570, 151, 44)
        self.defaults_button = pygame.Rect(181, 570, 151, 44)

    def handle_event(self, event):
        """Handle a panel event and tell the game when to restart the level."""
        if event.type == pygame.WINDOWFOCUSLOST:
            self.dragged = None
        elif event.type == pygame.MOUSEMOTION and self.dragged is not None:
            x, _ = self._panel_position(event.pos)
            self._set_slider(self.dragged, x)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragged = None
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            x, y = self._panel_position(event.pos)
            if self.restart_button.collidepoint(x, y):
                return True
            if self.defaults_button.collidepoint(x, y):
                self.tuning.restore_defaults()
                return False

            for index in range(len(SLIDERS)):
                row = self._slider_row(index)
                if row.collidepoint(x, y):
                    self.selected = index
                    if abs(y - self._track_y(row)) <= 15:
                        self.dragged = index
                        self._set_slider(index, x)
                    break
        return False

    def _panel_position(self, window_position):
        """Convert window mouse coordinates to positions inside the panel."""
        x, y = window_position
        panel_x, panel_y = self.panel.get_abs_offset()
        return x - panel_x, y - panel_y

    @staticmethod
    def _slider_row(index):
        return pygame.Rect(14, 106 + index * 79, PANEL_WIDTH - 28, 66)

    @staticmethod
    def _track_y(row):
        return row.bottom - 18

    def _set_slider(self, index, x):
        slider = SLIDERS[index]
        minimum, maximum, step = slider["range"]
        row = self._slider_row(index)
        left, right = row.left + 14, row.right - 14
        # Keep the handle on the track and round to the closest allowed step.
        fraction = (x - left) / (right - left)
        fraction = max(0, min(1, fraction))
        step_number = round(fraction * (maximum - minimum) / step)
        # Each slider names the field it edits on the shared tuning object.
        setattr(self.tuning, slider["field"], minimum + step_number * step)

    def draw(self):
        self.panel.fill(BACKGROUND)
        pygame.draw.line(self.panel, TRACK, (0, 0), (0, self.panel.get_height()))
        self.panel.blit(self.title_font.render("Sandbox", True, TEXT), (20, 19))
        self.panel.blit(self.body_font.render("Drag a slider and try it in the level.", True, MUTED), (21, 69))

        for index, slider in enumerate(SLIDERS):
            self._draw_slider(index, slider)

        selected = SLIDERS[self.selected]
        self.panel.blit(self.label_font.render("Python", True, TEXT), (20, 434))
        code_box = pygame.Rect(20, 464, 312, 47)
        pygame.draw.rect(self.panel, "#10171d", code_box, border_radius=6)
        code = self.code_font.render(selected["code"], True, ACCENT)
        self.panel.blit(code, code.get_rect(midleft=(29, code_box.centery)))
        self.panel.blit(self.body_font.render(selected["effect"], True, MUTED), (21, 523))

        mouse_position = self._panel_position(pygame.mouse.get_pos())
        self._draw_button(self.restart_button, "Restart level", mouse_position)
        self._draw_button(self.defaults_button, "Restore defaults", mouse_position)

    def _draw_slider(self, index, slider):
        row = self._slider_row(index)
        if index == self.selected:
            pygame.draw.rect(self.panel, ACTIVE_ROW, row, border_radius=8)
        value = getattr(self.tuning, slider["field"])
        label = self.label_font.render(slider["label"], True, TEXT)
        current = self.label_font.render(f"{value} {slider['unit']}", True, ACCENT)
        self.panel.blit(label, (row.left + 14, row.top + 2))
        self.panel.blit(current, current.get_rect(topright=(row.right - 14, row.top + 2)))

        left, right = row.left + 14, row.right - 14
        y = self._track_y(row)
        minimum, maximum, _ = slider["range"]
        fraction = (value - minimum) / (maximum - minimum)
        handle = left + round(fraction * (right - left))
        pygame.draw.line(self.panel, TRACK, (left, y), (right, y), 5)
        pygame.draw.line(self.panel, ACCENT, (left, y), (handle, y), 5)
        pygame.draw.circle(self.panel, ACCENT, (handle, y), 8)

    def _draw_button(self, button, label, mouse_position):
        color = "#38555d" if button.collidepoint(mouse_position) else ACTIVE_ROW
        pygame.draw.rect(self.panel, color, button, border_radius=6)
        pygame.draw.rect(self.panel, TRACK, button, width=1, border_radius=6)
        text = self.body_font.render(label, True, TEXT)
        self.panel.blit(text, text.get_rect(center=button.center))
