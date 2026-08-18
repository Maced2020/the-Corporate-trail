"""Save/load system for Corporate Trail.

Serializes GameState to JSON and back. Uses atomic write pattern
(write to temp file, then os.replace) to prevent save corruption.
"""

import json
import os
import tempfile
from pathlib import Path
from typing import Optional

from corporate_trail.models.events import Education, Pace, WorkLifeBalance
from corporate_trail.models.game_state import GameState, PlayerResources


SAVE_VERSION = 1


def save_game(state: GameState, filepath: Path) -> None:
    """Serialize full GameState to JSON with version field.

    Uses atomic write pattern: writes to a temp file in the same directory,
    then replaces the target file. This prevents partial writes on crash.
    """
    data = {
        "version": SAVE_VERSION,
        "player_name": state.player_name,
        "education": state.education.value,
        "department": state.department,
        "resources": {
            "morale": state.resources.morale,
            "energy": state.resources.energy,
            "reputation": state.resources.reputation,
            "network": state.resources.network,
            "budget": state.resources.budget,
        },
        "career_level": state.career_level,
        "landmarks_at_level": state.landmarks_at_level,
        "current_landmark_index": state.current_landmark_index,
        "segments_remaining": state.segments_remaining,
        "total_weeks": state.total_weeks,
        "current_pace": state.current_pace.value,
        "current_wlb": state.current_wlb.value,
        "consecutive_crunch": state.consecutive_crunch,
        "consecutive_all_in": state.consecutive_all_in,
        "consecutive_generous_pto": state.consecutive_generous_pto,
        "recent_events": state.recent_events,
        "event_history": state.event_history,
        "side_quest_counts": state.side_quest_counts,
        "recent_advice_ids": state.recent_advice_ids,
        "seed": state.seed,
        "game_over": state.game_over,
        "ending_type": state.ending_type,
        "landmarks_reached": state.landmarks_reached,
        "events_survived": state.events_survived,
        "side_quests_completed": state.side_quests_completed,
        "landmark_challenges_survived": state.landmark_challenges_survived,
    }

    # Ensure parent directory exists
    filepath.parent.mkdir(parents=True, exist_ok=True)

    # Atomic write: write to temp file in same directory, then replace
    dir_path = filepath.parent
    fd, tmp_path = tempfile.mkstemp(dir=str(dir_path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_path, str(filepath))
    except Exception:
        # Clean up temp file on failure
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def load_game(filepath: Path) -> Optional[GameState]:
    """Deserialize JSON back to GameState.

    Returns None if:
    - File doesn't exist
    - File is corrupted (invalid JSON)
    - Version mismatch
    - Missing required keys
    """
    if not filepath.exists():
        return None

    try:
        text = filepath.read_text()
        data = json.loads(text)
    except (json.JSONDecodeError, OSError):
        return None

    # Version check
    if data.get("version") != SAVE_VERSION:
        return None

    try:
        resources = PlayerResources(
            morale=data["resources"]["morale"],
            energy=data["resources"]["energy"],
            reputation=data["resources"]["reputation"],
            network=data["resources"]["network"],
            budget=data["resources"]["budget"],
        )

        state = GameState(
            player_name=data["player_name"],
            education=Education(data["education"]),
            department=data["department"],
            resources=resources,
            career_level=data["career_level"],
            landmarks_at_level=data["landmarks_at_level"],
            current_landmark_index=data["current_landmark_index"],
            segments_remaining=data["segments_remaining"],
            total_weeks=data["total_weeks"],
            current_pace=Pace(data["current_pace"]),
            current_wlb=WorkLifeBalance(data["current_wlb"]),
            consecutive_crunch=data["consecutive_crunch"],
            consecutive_all_in=data["consecutive_all_in"],
            consecutive_generous_pto=data["consecutive_generous_pto"],
            recent_events=data["recent_events"],
            event_history=data["event_history"],
            side_quest_counts=data["side_quest_counts"],
            recent_advice_ids=data["recent_advice_ids"],
            seed=data["seed"],
            game_over=data["game_over"],
            ending_type=data["ending_type"],
            landmarks_reached=data["landmarks_reached"],
            events_survived=data["events_survived"],
            side_quests_completed=data["side_quests_completed"],
            landmark_challenges_survived=data["landmark_challenges_survived"],
        )

        return state
    except (KeyError, ValueError, TypeError):
        return None
