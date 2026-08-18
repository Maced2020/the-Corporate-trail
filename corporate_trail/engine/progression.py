"""
Progression system for Corporate Trail — landmark advancement and promotion evaluation.

Manages the player's career progression through landmarks and career levels.
Evaluates promotion criteria at the end of each level and applies promotion
bonuses when the player advances.
"""

import json
from pathlib import Path
from typing import Optional

from corporate_trail.models.constants import (
    CAREER_LEVEL_MAX,
    LANDMARKS_PER_LEVEL,
    PROMOTION_BUDGET_BONUS,
    PROMOTION_LANDMARKS_THRESHOLD,
    PROMOTION_MORALE_BONUS,
    PROMOTION_NETWORK_THRESHOLD,
    PROMOTION_REPUTATION_THRESHOLD,
)
from corporate_trail.models.game_state import GameState, PromotionResult
from corporate_trail.models.landmarks import Landmark


def evaluate_promotion_criteria(state: GameState) -> PromotionResult:
    """Pure function: check if the player meets all promotion thresholds.

    Promotion requires ALL three criteria to be met simultaneously:
      - Reputation > PROMOTION_REPUTATION_THRESHOLD (60)
      - Network >= PROMOTION_NETWORK_THRESHOLD (3)
      - landmarks_at_level >= PROMOTION_LANDMARKS_THRESHOLD (3)

    Args:
        state: Current game state with player resources and progression data.

    Returns:
        PromotionResult indicating whether promotion is granted and which
        individual criteria were met.
    """
    reputation_met = state.resources.reputation > PROMOTION_REPUTATION_THRESHOLD
    network_met = state.resources.network >= PROMOTION_NETWORK_THRESHOLD
    landmarks_met = state.landmarks_at_level >= PROMOTION_LANDMARKS_THRESHOLD

    promoted = reputation_met and network_met and landmarks_met

    return PromotionResult(
        promoted=promoted,
        reputation_met=reputation_met,
        network_met=network_met,
        landmarks_met=landmarks_met,
    )


def apply_promotion(state: GameState) -> GameState:
    """Advance the player one career level and apply promotion bonuses.

    Effects:
      - Advances career_level by 1 (capped at CAREER_LEVEL_MAX)
      - Resets landmarks_at_level to 0
      - Adds PROMOTION_MORALE_BONUS (10) to morale
      - Adds PROMOTION_BUDGET_BONUS (5) to budget
      - Clamps all resources to valid bounds

    Args:
        state: Current game state to promote.

    Returns:
        The modified game state after promotion is applied.
    """
    state.career_level = min(state.career_level + 1, CAREER_LEVEL_MAX)
    state.landmarks_at_level = 0
    state.resources.morale += PROMOTION_MORALE_BONUS
    state.resources.budget += PROMOTION_BUDGET_BONUS
    state.resources.clamp()

    return state


def load_landmarks() -> list[Landmark]:
    """Load landmark data from the landmarks.json data file.

    Uses pathlib to locate the JSON file relative to this module's position
    in the project structure (corporate_trail/engine/ -> corporate_trail/data/).

    Returns:
        List of Landmark objects parsed from the JSON data.
    """
    data_dir = Path(__file__).resolve().parent.parent / "data"
    landmarks_path = data_dir / "landmarks.json"

    with open(landmarks_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    landmarks: list[Landmark] = []
    for entry in data["landmarks"]:
        landmarks.append(
            Landmark(
                id=entry["id"],
                name=entry["name"],
                landmark_type=entry["landmark_type"],
                description=entry["description"],
                career_level=entry["career_level"],
                has_challenge=entry.get("has_challenge", False),
                scene_key=entry.get("scene_key", ""),
            )
        )

    return landmarks


def get_landmarks_for_level(
    level: int, landmarks_data: list[Landmark]
) -> list[Landmark]:
    """Filter landmarks to those belonging to a specific career level.

    Each career level should have LANDMARKS_PER_LEVEL (4) landmarks.

    Args:
        level: The career level to filter by (1-5).
        landmarks_data: Full list of Landmark objects (from load_landmarks).

    Returns:
        List of Landmark objects for the specified career level.
    """
    return [lm for lm in landmarks_data if lm.career_level == level]
