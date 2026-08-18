"""Loss condition detection for Corporate Trail.

Checks game state against various loss thresholds in priority order:
burnout, fired, laid off, career plateau. Also determines whether
to offer the player a voluntary quit option.
"""

from typing import Optional

from corporate_trail.models.constants import (
    CAREER_LEVEL_MAX,
    CAREER_PLATEAU_WEEKS,
    LAYOFF_COMBINED_THRESHOLD,
    QUIT_MORALE_THRESHOLD,
)
from corporate_trail.models.game_state import GameState


def check_loss_conditions(
    state: GameState, layoff_event_active: bool = False
) -> Optional[str]:
    """Check all loss conditions in priority order.

    Returns the loss condition type as a string if one is met,
    or None if the player is still alive.

    Priority order:
      1. burnout (morale == 0)
      2. fired (reputation == 0)
      3. laid_off (layoff event active AND network + reputation < threshold)
      4. career_plateau (total_weeks >= 80 AND career_level < 5)

    Args:
        state: Current game state to evaluate.
        layoff_event_active: Whether a layoff-triggering organizational
            event is currently in progress.

    Returns:
        One of "burnout", "fired", "laid_off", "career_plateau", or None.
    """
    # 1. Burnout: morale hits zero
    if state.resources.morale == 0:
        return "burnout"

    # 2. Fired: reputation hits zero
    if state.resources.reputation == 0:
        return "fired"

    # 3. Laid off: during a layoff event with weak combined stats
    if layoff_event_active:
        combined = state.resources.network + state.resources.reputation
        if combined < LAYOFF_COMBINED_THRESHOLD:
            return "laid_off"

    # 4. Career plateau: too many weeks without reaching max level
    if (
        state.total_weeks >= CAREER_PLATEAU_WEEKS
        and state.career_level < CAREER_LEVEL_MAX
    ):
        return "career_plateau"

    return None


def should_offer_quit(state: GameState) -> bool:
    """Determine whether to present the voluntary quit option.

    The quit option appears when morale is dangerously low but not
    yet at zero (which would trigger burnout instead).

    Args:
        state: Current game state to evaluate.

    Returns:
        True if morale is below the quit threshold and above zero.
    """
    return state.resources.morale < QUIT_MORALE_THRESHOLD and state.resources.morale > 0
