"""
Scoring system for Corporate Trail.

Mirrors management.txt high score logic from the original Oregon Trail.
Calculates base points from resources and milestones, applies education
difficulty multiplier, and assigns a corporate rating title.
"""

from corporate_trail.models.constants import (
    EDUCATION_SCORE_MULTIPLIERS,
    RATING_THRESHOLDS,
    SCORE_BUDGET_MULTIPLIER,
    SCORE_CHALLENGE_BONUS,
    SCORE_ENERGY_MULTIPLIER,
    SCORE_LANDMARK_BONUS,
    SCORE_LEVEL_BONUS,
    SCORE_MORALE_MULTIPLIER,
    SCORE_NETWORK_MULTIPLIER,
    SCORE_REPUTATION_MULTIPLIER,
    SCORE_SIDE_QUEST_BONUS,
    SPEED_BONUS_FAST,
    SPEED_BONUS_MEDIUM,
    SPEED_BONUS_SLOW,
    SPEED_BONUS_THRESHOLD_FAST,
    SPEED_BONUS_THRESHOLD_MEDIUM,
    SPEED_BONUS_THRESHOLD_SLOW,
)
from corporate_trail.models.events import Education
from corporate_trail.models.game_state import GameState, ScoreResult


def get_speed_bonus(total_weeks: int) -> int:
    """Calculate speed bonus based on total weeks elapsed.

    Faster completions earn more points:
      - Under 30 weeks: 500 points
      - Under 40 weeks: 300 points
      - Under 50 weeks: 100 points
      - 50+ weeks: 0 points
    """
    if total_weeks < SPEED_BONUS_THRESHOLD_FAST:
        return SPEED_BONUS_FAST
    elif total_weeks < SPEED_BONUS_THRESHOLD_MEDIUM:
        return SPEED_BONUS_MEDIUM
    elif total_weeks < SPEED_BONUS_THRESHOLD_SLOW:
        return SPEED_BONUS_SLOW
    else:
        return 0


def calculate_base_points(state: GameState) -> int:
    """Calculate base score from resources, milestones, and speed.

    Formula:
      morale×2 + energy×1 + reputation×3 + network×50 + budget×1
      + landmarks_reached×100 + career_level×500
      + side_quests_completed×25 + landmark_challenges_survived×75
      + speed_bonus
    """
    resource_points = (
        state.resources.morale * SCORE_MORALE_MULTIPLIER
        + state.resources.energy * SCORE_ENERGY_MULTIPLIER
        + state.resources.reputation * SCORE_REPUTATION_MULTIPLIER
        + state.resources.network * SCORE_NETWORK_MULTIPLIER
        + state.resources.budget * SCORE_BUDGET_MULTIPLIER
    )

    milestone_points = (
        state.landmarks_reached * SCORE_LANDMARK_BONUS
        + state.career_level * SCORE_LEVEL_BONUS
        + state.side_quests_completed * SCORE_SIDE_QUEST_BONUS
        + state.landmark_challenges_survived * SCORE_CHALLENGE_BONUS
    )

    speed_bonus = get_speed_bonus(state.total_weeks)

    return resource_points + milestone_points + speed_bonus


def apply_education_multiplier(base: int, education: Education) -> int:
    """Apply education difficulty multiplier to base score.

    Harder starting conditions earn a higher multiplier:
      - Master: 1.0x (easiest start)
      - Bachelor: 1.5x
      - Associate: 2.0x
      - High School: 3.0x (hardest start)
    """
    multiplier = EDUCATION_SCORE_MULTIPLIERS[education.value]
    return int(base * multiplier)


def assign_rating(score: int) -> str:
    """Map final score to a corporate rating title.

    Thresholds (checked from highest to lowest):
      - >= 20000: "C-Suite Legend"
      - 10000-19999: "Vice President"
      - 5000-9999: "Middle Manager"
      - 2500-4999: "Cubicle Dweller"
      - 1000-2499: "Coffee Runner"
      - < 1000: "Unpaid Intern"
    """
    for threshold, title in RATING_THRESHOLDS:
        if score >= threshold:
            return title
    # Fallback (should not reach here given RATING_THRESHOLDS includes 0)
    return "Unpaid Intern"


def calculate_final_score(state: GameState) -> ScoreResult:
    """Full scoring pipeline: base points → education multiplier → rating.

    Returns a ScoreResult with all intermediate and final values.
    """
    base_points = calculate_base_points(state)
    multiplier = EDUCATION_SCORE_MULTIPLIERS[state.education.value]
    final_score = apply_education_multiplier(base_points, state.education)
    rating = assign_rating(final_score)

    return ScoreResult(
        base_points=base_points,
        education_multiplier=multiplier,
        final_score=final_score,
        rating=rating,
    )
