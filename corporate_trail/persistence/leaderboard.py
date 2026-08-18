"""Leaderboard system for Corporate Trail.

Manages the top-10 high score leaderboard, stored as a JSON file.
"""

import json
from pathlib import Path

from corporate_trail.models.constants import LEADERBOARD_MAX_ENTRIES


LEADERBOARD_VERSION = 1


def load_leaderboard(filepath: Path) -> list[dict]:
    """Load top-10 entries from JSON file.

    Returns empty list if file doesn't exist or is corrupted.
    Each entry has: player_name, score, rating, education, weeks_elapsed.
    """
    if not filepath.exists():
        return []

    try:
        text = filepath.read_text()
        data = json.loads(text)
    except (json.JSONDecodeError, OSError):
        return []

    if not isinstance(data, dict):
        return []

    if data.get("version") != LEADERBOARD_VERSION:
        return []

    entries = data.get("entries", [])
    if not isinstance(entries, list):
        return []

    return entries[:LEADERBOARD_MAX_ENTRIES]


def save_leaderboard(entries: list[dict], filepath: Path) -> None:
    """Save entries to JSON file with version field."""
    data = {
        "version": LEADERBOARD_VERSION,
        "entries": entries,
    }

    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(json.dumps(data, indent=2))


def add_to_leaderboard(
    filepath: Path,
    player_name: str,
    score: int,
    rating: str,
    education: str,
    weeks_elapsed: int,
) -> list[dict]:
    """Add a new entry to the leaderboard.

    Loads existing leaderboard, adds new entry, sorts by score descending,
    keeps only top 10, saves, and returns the updated leaderboard.
    """
    entries = load_leaderboard(filepath)

    new_entry = {
        "player_name": player_name,
        "score": score,
        "rating": rating,
        "education": education,
        "weeks_elapsed": weeks_elapsed,
    }

    entries.append(new_entry)
    entries.sort(key=lambda e: e.get("score", 0), reverse=True)
    entries = entries[:LEADERBOARD_MAX_ENTRIES]

    save_leaderboard(entries, filepath)

    return entries
