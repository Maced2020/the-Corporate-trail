"""Main pygame window manager for Corporate Trail.

Manages the 800x600 game window with a split layout:
- Top 240px: pixel art scene area
- 240-270px: divider bar (dark navy)
- 270-320px: status bar (name/level/week + resource bars) — visible during gameplay
- 320-600px: text content area (choices, events, narratives) + input box

Requirements: 8.1, 8.2, 8.3, 8.10
"""

import pygame

from corporate_trail.models.game_state import GameState


class GameWindow:
    """Pygame window — hybrid pixel art + text layout.

    Layout: Top 40% = pixel art scene, Bottom 60% = text gameplay.
    Mirrors the Apple II Oregon Trail split-screen aesthetic.
    """

    # Color constants
    DARK_NAVY = (26, 26, 46)
    GOLD = (255, 215, 0)
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    GREEN = (0, 200, 0)
    RED = (200, 0, 0)

    # Layout constants
    WIDTH = 800
    HEIGHT = 600
    SCENE_HEIGHT = 240
    DIVIDER_HEIGHT = 30
    STATUS_BAR_HEIGHT = 50
    STATUS_BAR_TOP = 270  # SCENE_HEIGHT + DIVIDER_HEIGHT
    TEXT_AREA_TOP = 320  # STATUS_BAR_TOP + STATUS_BAR_HEIGHT
    TEXT_AREA_HEIGHT = 280  # HEIGHT - TEXT_AREA_TOP (leaves room for input at 560)

    # Legacy constant for non-gameplay screens (no status bar)
    FULL_TEXT_AREA_TOP = 270
    FULL_TEXT_AREA_HEIGHT = 330

    def __init__(self) -> None:
        """Initialize pygame, create the window, and set up surfaces."""
        pygame.init()
        self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("The Corporate Trail")

        # Create sub-surfaces for layout regions
        self.scene_rect = pygame.Rect(0, 0, self.WIDTH, self.SCENE_HEIGHT)
        self.divider_rect = pygame.Rect(
            0, self.SCENE_HEIGHT, self.WIDTH, self.DIVIDER_HEIGHT
        )
        self.status_bar_rect = pygame.Rect(
            0, self.STATUS_BAR_TOP, self.WIDTH, self.STATUS_BAR_HEIGHT
        )
        # text_area_rect used during gameplay (below status bar)
        self.text_area_rect = pygame.Rect(
            0, self.TEXT_AREA_TOP, self.WIDTH, self.TEXT_AREA_HEIGHT
        )
        # Full text area for non-gameplay screens (menu, character creation, game over)
        self.full_text_area_rect = pygame.Rect(
            0, self.FULL_TEXT_AREA_TOP, self.WIDTH, self.FULL_TEXT_AREA_HEIGHT
        )

        # Fonts
        self.font_body = pygame.font.Font(None, 20)
        self.font_status = pygame.font.Font(None, 16)
        self.font_header = pygame.font.Font(None, 24)
        self.font_divider = pygame.font.Font(None, 18)

    def clear(self) -> None:
        """Clear the entire screen."""
        self.screen.fill(self.BLACK)

    def render_scene(self, surface: pygame.Surface) -> None:
        """Blit a scene image in the top 240px area."""
        self.screen.blit(surface, self.scene_rect.topleft)

    def render_divider(self, text: str = "") -> None:
        """Draw divider bar between scene and text area.

        Optionally renders centered text on the divider (e.g.,
        "Press RETURN to size up the situation").
        """
        pygame.draw.rect(self.screen, self.DARK_NAVY, self.divider_rect)

        if text:
            text_surface = self.font_divider.render(text, True, self.GOLD)
            text_rect = text_surface.get_rect(center=self.divider_rect.center)
            self.screen.blit(text_surface, text_rect)

    def render_status_bar(self, state: GameState) -> None:
        """Display player name, level, week, and resource bars.

        Renders in the fixed 50px status strip (270-320px) just below the divider.
        """
        # Fill status bar area with white
        pygame.draw.rect(self.screen, self.WHITE, self.status_bar_rect)

        # Draw a subtle bottom border
        border_y = self.status_bar_rect.bottom - 1
        pygame.draw.line(
            self.screen, (180, 180, 180), (0, border_y), (self.WIDTH, border_y)
        )

        x_start = 10
        y = self.STATUS_BAR_TOP + 5

        # Line 1: Name | Level | Week
        info_text = (
            f"{state.player_name}  |  Level {state.career_level}  |  "
            f"Week {state.total_weeks}"
        )
        info_surface = self.font_status.render(info_text, True, self.DARK_NAVY)
        self.screen.blit(info_surface, (x_start, y))

        y += 20

        # Line 2: Resource bars
        resources = state.resources
        bar_width = 80
        bar_height = 10
        spacing = 150

        resource_data = [
            ("Morale", resources.morale, 100),
            ("Energy", resources.energy, 100),
            ("Rep", resources.reputation, 100),
            ("Network", resources.network, 10),
            ("Budget", resources.budget, 100),
        ]

        for i, (name, value, max_val) in enumerate(resource_data):
            x = x_start + i * spacing

            # Label and value
            label = f"{name}: {value}"
            label_surface = self.font_status.render(label, True, self.DARK_NAVY)
            self.screen.blit(label_surface, (x, y))

            # Bar background (gray)
            bar_y = y + 14
            pygame.draw.rect(
                self.screen, (180, 180, 180), (x, bar_y, bar_width, bar_height)
            )

            # Bar fill (green if healthy, red if low)
            fill_ratio = value / max_val if max_val > 0 else 0
            fill_width = int(bar_width * fill_ratio)
            bar_color = self.GREEN if fill_ratio > 0.3 else self.RED
            pygame.draw.rect(
                self.screen, bar_color, (x, bar_y, fill_width, bar_height)
            )

    def render_game_screen(
        self, state: GameState, scene: pygame.Surface, divider_text: str
    ) -> None:
        """Render the standard gameplay screen layout with status bar.

        This is the unified layout used on every in-game screen:
        - Blits the scene at the top (240px)
        - Draws the divider with text
        - Renders the status bar (name/level/week + resource bars)
        - Fills the text area below with white

        After calling this, the text area (320-560px) is ready for content.

        Args:
            state: Current game state (for status bar data).
            scene: The scene surface to display at top.
            divider_text: Text to show in the divider bar.
        """
        self.clear()
        self.render_scene(scene)
        self.render_divider(divider_text)
        self.render_status_bar(state)
        # Fill the text content area with white
        pygame.draw.rect(self.screen, self.WHITE, self.text_area_rect)

    def flip(self) -> None:
        """Update the display (pygame.display.flip)."""
        pygame.display.flip()

    def get_surface(self) -> pygame.Surface:
        """Return the main screen surface."""
        return self.screen
