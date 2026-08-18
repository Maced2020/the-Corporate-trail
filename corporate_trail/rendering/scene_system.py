"""Pixel art scene loading and context-based display for Corporate Trail.

Loads PNG scene images from the assets directory, scales them to 800x240
with nearest-neighbor filtering, and selects the appropriate scene based
on the current game context.

Requirements: 21.1, 21.2, 21.3, 21.4, 21.5, 21.6, 21.7, 21.8, 21.9, 21.10
"""

from pathlib import Path

import pygame


class SceneSystem:
    """Load and display pixel art scenes based on game context.

    Caches loaded images to avoid reloading. Uses nearest-neighbor scaling
    to preserve pixel art crispness.
    """

    SCENE_WIDTH = 800
    SCENE_HEIGHT = 240

    # Scene filename mapping by context type and name
    SCENE_MAP: dict[str, dict[str, str]] = {
        "menu": {
            "default": "Menu.png",
        },
        "segment": {
            "cubicle": "cubicle.png",
            "office": "office.png",
            "corner_office": "corner_office.png",
            "commute": "Commute.png",
            "default": "Commute.png",
        },
        "landmark": {
            "conference_room": "conference_room.png",
            "board_room": "Board_room.png",
            "townhall": "townhall.png",
            "offsite": "offsite.png",
            "hr_office": "HR_office.png",
            "reorg": "reorg.png",
            "default": "conference_room.png",
        },
        "event": {
            "managers_office": "Managers_office.png",
            "break_room": "break_room.png",
            "desk_chaos": "desk_chaos.png",
            "hr_office": "HR_office.png",
            "hallway_whispers": "hallway_whispers.png",
            "empty_floor": "empty_floor.png",
            "default": "Managers_office.png",
        },
        "special": {
            "victory": "victory.png",
            "fired": "fired.png",
            "burned_out": "burned_out.png",
            "laid_off": "Laid_off.png",
            "quit": "quit.png",
            "jump_ship": "jump_ship.png",
            "default": "fallback.png",
        },
    }

    # Level-to-segment scene mapping
    LEVEL_SEGMENT_MAP: dict[int, str] = {
        1: "cubicle",
        2: "cubicle",
        3: "office",
        4: "corner_office",
        5: "corner_office",
    }

    def __init__(self, assets_dir: Path) -> None:
        """Store the assets directory path and initialize cache.

        Args:
            assets_dir: Path to the directory containing scene PNG files.
        """
        self.assets_dir = assets_dir
        self._cache: dict[str, pygame.Surface] = {}

    def load_scene(self, filename: str) -> pygame.Surface:
        """Load a PNG and scale to 800x240 with nearest-neighbor.

        If the file is not found, loads fallback.png instead.

        Args:
            filename: The PNG filename to load from assets_dir.

        Returns:
            A pygame.Surface scaled to 800x240.
        """
        # Check cache first
        if filename in self._cache:
            return self._cache[filename]

        filepath = self.assets_dir / filename

        if not filepath.exists():
            # Try fallback
            filepath = self.assets_dir / "fallback.png"
            if not filepath.exists():
                # Create a blank surface if even fallback doesn't exist
                surface = pygame.Surface((self.SCENE_WIDTH, self.SCENE_HEIGHT))
                surface.fill((26, 26, 46))  # Dark navy
                self._cache[filename] = surface
                return surface

        image = pygame.image.load(str(filepath))
        # Scale with nearest-neighbor (pygame.transform.scale does this by default)
        scaled = pygame.transform.scale(
            image, (self.SCENE_WIDTH, self.SCENE_HEIGHT)
        )
        self._cache[filename] = scaled
        return scaled

    def get_scene_for_context(self, context: dict) -> pygame.Surface:
        """Given a context dict, return the appropriate scene surface.

        Context dict keys:
            - "type": One of "segment", "landmark", "event", "menu", "special"
            - "name": Specific scene name (e.g., "cubicle", "conference_room")
            - "level": Career level (used for segment scene selection)

        Args:
            context: Dict describing the current game context.

        Returns:
            The appropriate pygame.Surface for the context.
        """
        scene_type = context.get("type", "segment")
        scene_name = context.get("name", "")
        level = context.get("level", 1)

        # Handle menu
        if scene_type == "menu":
            return self.load_scene("Menu.png")

        # Handle special endings
        if scene_type == "special":
            scenes = self.SCENE_MAP.get("special", {})
            filename = scenes.get(scene_name, scenes.get("default", "fallback.png"))
            return self.load_scene(filename)

        # Handle segments — use level to pick scene if no name given
        if scene_type == "segment":
            if not scene_name:
                scene_name = self.LEVEL_SEGMENT_MAP.get(level, "commute")
            scenes = self.SCENE_MAP.get("segment", {})
            filename = scenes.get(scene_name, scenes.get("default", "Commute.png"))
            return self.load_scene(filename)

        # Handle landmarks and events
        if scene_type in self.SCENE_MAP:
            scenes = self.SCENE_MAP[scene_type]
            filename = scenes.get(scene_name, scenes.get("default", "fallback.png"))
            return self.load_scene(filename)

        # Unknown type — use fallback
        return self.load_scene("fallback.png")
