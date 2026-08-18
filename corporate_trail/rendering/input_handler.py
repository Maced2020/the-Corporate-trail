"""Keyboard input validation within the pygame event loop.

Handles numbered choices, yes/no prompts, text entry, and "press any key"
prompts while keeping the pygame window responsive.

Requirements: 8.5, 8.6, 8.7, 8.8, 8.9, 8.13
"""

import sys

import pygame


class InputHandler:
    """Strict keyboard input validation — matches Requirement 8 criteria.

    All methods pump pygame events to keep the window responsive and check
    for QUIT events to exit gracefully. Never advances game state on invalid
    input.
    """

    def get_numbered_choice(
        self, max_choice: int, screen: pygame.Surface, text_renderer
    ) -> int:
        """Wait for a valid number key press (1 to max_choice).

        Re-prompts on invalid input. Pumps pygame events to keep the
        window responsive.

        Args:
            max_choice: The highest valid number (inclusive).
            screen: The pygame display surface (for flip).
            text_renderer: TextRenderer instance for re-prompting.

        Returns:
            The chosen number (1 to max_choice).
        """
        valid_keys = set(range(1, max_choice + 1))
        prompt_text = f"> _"
        text_renderer.render_prompt(prompt_text)
        pygame.display.flip()

        current_input = ""

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.KEYDOWN:
                    # Enter key — confirm choice
                    if event.key == pygame.K_RETURN:
                        if current_input.isdigit() and int(current_input) in valid_keys:
                            return int(current_input)
                        # Invalid — re-prompt
                        current_input = ""
                        text_renderer.render_prompt("> _")
                        pygame.display.flip()

                    # Backspace — clear input
                    elif event.key == pygame.K_BACKSPACE:
                        current_input = ""
                        text_renderer.render_prompt("> _")
                        pygame.display.flip()

                    # Check numeric keys (both top row and numpad)
                    else:
                        key_value = None
                        if pygame.K_1 <= event.key <= pygame.K_9:
                            key_value = event.key - pygame.K_0
                        elif pygame.K_KP1 <= event.key <= pygame.K_KP9:
                            key_value = event.key - pygame.K_KP0

                        if key_value is not None:
                            current_input = str(key_value)
                            text_renderer.render_prompt(
                                f"> {current_input}_"
                            )
                            pygame.display.flip()

            pygame.time.wait(16)  # ~60fps polling

    def get_yes_no(self, screen: pygame.Surface, text_renderer) -> bool:
        """Wait for 'y' or 'n' key press (case-insensitive).

        Re-prompts on invalid input.

        Args:
            screen: The pygame display surface.
            text_renderer: TextRenderer instance for re-prompting.

        Returns:
            True for 'y', False for 'n'.
        """
        text_renderer.render_prompt("(y/n): ")
        pygame.display.flip()

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_y:
                        return True
                    elif event.key == pygame.K_n:
                        return False
                    else:
                        # Invalid — re-prompt
                        text_renderer.render_prompt("Invalid. Press y or n: ")
                        pygame.display.flip()

            pygame.time.wait(16)

    def get_text_input(
        self, screen: pygame.Surface, text_renderer, max_length: int = 20
    ) -> str:
        """Character name entry with backspace support and enter to confirm.

        Args:
            screen: The pygame display surface.
            text_renderer: TextRenderer instance for display.
            max_length: Maximum characters allowed.

        Returns:
            The entered text string.
        """
        current_text = ""
        text_renderer.render_prompt(f"Name: {current_text}_")
        pygame.display.flip()

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        if current_text.strip():
                            return current_text.strip()
                        # Don't accept empty names
                        text_renderer.render_prompt("Enter a name: _")
                        pygame.display.flip()

                    elif event.key == pygame.K_BACKSPACE:
                        current_text = current_text[:-1]
                        text_renderer.render_prompt(f"Name: {current_text}_")
                        pygame.display.flip()

                    elif event.unicode and event.unicode.isprintable():
                        if len(current_text) < max_length:
                            current_text += event.unicode
                            text_renderer.render_prompt(
                                f"Name: {current_text}_"
                            )
                            pygame.display.flip()

            pygame.time.wait(16)

    def wait_for_key(self, screen: pygame.Surface) -> None:
        """Wait for SPACE BAR press (for "Press SPACE BAR to continue" prompts).

        Args:
            screen: The pygame display surface.
        """
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        return

            pygame.time.wait(16)
