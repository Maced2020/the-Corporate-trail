"""Retro text rendering in the text area for Corporate Trail.

Renders text, bordered boxes, numbered choices, stat changes, and prompts
in the lower portion of the game window with a retro pixel-font aesthetic.

Requirements: 8.4, 8.10, 8.11
"""

import pygame


class TextRenderer:
    """Handles all text rendering in the bottom text area of the game window.

    Uses pygame default font with retro sizing. Renders on a white background
    with dark navy text, matching the Apple II Oregon Trail aesthetic.
    """

    # Colors
    DARK_NAVY = (26, 26, 46)
    WHITE = (255, 255, 255)
    GREEN = (0, 200, 0)
    RED = (200, 0, 0)
    GOLD = (255, 215, 0)
    BORDER_COLOR = (26, 26, 46)

    # Font sizes
    BODY_SIZE = 20
    STATUS_SIZE = 16
    HEADER_SIZE = 24

    def __init__(self, surface: pygame.Surface, text_area_rect: pygame.Rect) -> None:
        """Initialize the text renderer.

        Args:
            surface: The pygame surface to render on.
            text_area_rect: The rectangle defining the text area bounds.
        """
        self.surface = surface
        self.text_area_rect = text_area_rect

        # Initialize fonts
        self.font_body = pygame.font.Font(None, self.BODY_SIZE)
        self.font_status = pygame.font.Font(None, self.STATUS_SIZE)
        self.font_header = pygame.font.Font(None, self.HEADER_SIZE)

    def render_text(
        self,
        text: str,
        color: tuple[int, int, int] = (26, 26, 46),
        position: tuple[int, int] = (0, 0),
    ) -> int:
        """Render text with word wrapping at the given position within the text area.

        Args:
            text: The text string to render.
            color: RGB color tuple. Defaults to dark navy.
            position: (x, y) offset relative to text area top-left.

        Returns:
            The total height used by the rendered text (for stacking).
        """
        abs_x = self.text_area_rect.x + position[0]
        abs_y = self.text_area_rect.y + position[1]

        # Calculate available width for wrapping
        max_width = self.text_area_rect.width - position[0] - 20

        # Word wrap the text
        lines = self._wrap_text(text, max_width)
        line_height = self.font_body.get_linesize()

        for i, line in enumerate(lines):
            text_surface = self.font_body.render(line, True, color)
            self.surface.blit(text_surface, (abs_x, abs_y + i * line_height))

        return len(lines) * line_height

    def render_bordered_box(
        self, text: str, x: int, y: int, width: int
    ) -> None:
        """Draw text inside a bordered rectangle (event notification style).

        Args:
            text: The text to display inside the box.
            x: X offset relative to text area left.
            y: Y offset relative to text area top.
            width: Width of the bordered box.
        """
        abs_x = self.text_area_rect.x + x
        abs_y = self.text_area_rect.y + y

        # Word-wrap the text to fit within the box
        lines = self._wrap_text(text, width - 20)
        line_height = self.font_body.get_linesize()
        box_height = len(lines) * line_height + 20  # 10px padding top/bottom

        # Draw border rectangle
        box_rect = pygame.Rect(abs_x, abs_y, width, box_height)
        pygame.draw.rect(self.surface, self.WHITE, box_rect)
        pygame.draw.rect(self.surface, self.BORDER_COLOR, box_rect, 2)

        # Render each line of text inside the box
        for i, line in enumerate(lines):
            line_surface = self.font_body.render(line, True, self.DARK_NAVY)
            self.surface.blit(
                line_surface, (abs_x + 10, abs_y + 10 + i * line_height)
            )

    def render_choices(self, choices: list[str]) -> None:
        """Render numbered choices (1. Option A, 2. Option B, etc.).

        Renders starting from midway down the text area.

        Args:
            choices: List of choice description strings.
        """
        line_height = self.font_body.get_linesize() + 4
        start_y = 120  # Below any event text

        for i, choice in enumerate(choices):
            text = f"{i + 1}. {choice}"
            self.render_text(text, self.DARK_NAVY, (20, start_y + i * line_height))

    def render_stat_changes(self, changes: dict[str, int]) -> None:
        """Show +/- with arrows/colors (green for positive, red for negative).

        Args:
            changes: Dict mapping resource names to integer deltas.
        """
        line_height = self.font_body.get_linesize() + 2
        start_y = self.text_area_rect.height - 80
        x = 20

        for i, (stat, delta) in enumerate(changes.items()):
            if delta > 0:
                indicator = f"▲ {stat}: +{delta}"
                color = self.GREEN
            elif delta < 0:
                indicator = f"▼ {stat}: {delta}"
                color = self.RED
            else:
                indicator = f"  {stat}: 0"
                color = self.DARK_NAVY

            self.render_text(indicator, color, (x, start_y + i * line_height))

    def render_prompt(self, text: str) -> None:
        """Render input prompt at the bottom of the screen in a visible input box.

        Draws a dark box with gold text at the very bottom of the window,
        visible regardless of the current screen layout (menu or in-game).

        Args:
            text: The prompt string (e.g., "> 1_").
        """
        # Draw input box at absolute bottom of screen (always visible)
        input_rect = pygame.Rect(60, 560, 680, 30)
        pygame.draw.rect(self.surface, (0, 0, 0), input_rect)
        pygame.draw.rect(self.surface, (255, 215, 0), input_rect, 1)

        # Render prompt text in gold inside the box
        prompt_surface = self.font_body.render(text, True, (255, 215, 0))
        self.surface.blit(prompt_surface, (70, 565))

    def clear_text_area(self) -> None:
        """Fill the text area with white to clear it."""
        pygame.draw.rect(self.surface, self.WHITE, self.text_area_rect)

    def _wrap_text(self, text: str, max_width: int) -> list[str]:
        """Word-wrap text to fit within a given pixel width.

        Args:
            text: The text to wrap.
            max_width: Maximum pixel width per line.

        Returns:
            List of wrapped lines.
        """
        words = text.split()
        lines: list[str] = []
        current_line = ""

        for word in words:
            test_line = f"{current_line} {word}".strip()
            test_width = self.font_body.size(test_line)[0]

            if test_width <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word

        if current_line:
            lines.append(current_line)

        return lines if lines else [""]
