"""Final promotion path evaluation for Corporate Trail.

Implements the endgame branching decision between Internal Promotion
(safe, criteria-based) and Jump Ship (risky, probability-based) —
mirroring Oregon Trail's Columbia River vs Barlow Toll Road split.
"""

import random

from corporate_trail.models.constants import (
    INTERNAL_PROMOTION_BUDGET_THRESHOLD,
    INTERNAL_PROMOTION_NETWORK_THRESHOLD,
    INTERNAL_PROMOTION_REP_THRESHOLD,
    JUMP_SHIP_BASE_PROBABILITY,
    JUMP_SHIP_MAX_PROBABILITY,
    JUMP_SHIP_NETWORK_BASELINE,
    JUMP_SHIP_NETWORK_BONUS_PER_POINT,
    JUMP_SHIP_REP_BASELINE,
    JUMP_SHIP_REP_BONUS_PER_POINT,
)
from corporate_trail.models.game_state import GameState


def calculate_jump_ship_probability(state: GameState) -> float:
    """Calculate the success probability for Path B (Jump Ship).

    Formula: min(0.80, 0.40 + max(0, network - 5) * 0.02 + max(0, reputation - 60) * 0.01)

    - Base probability: 40%
    - +2% per point of Network above 5
    - +1% per point of Reputation above 60
    - Capped at 80%

    Requirements: 17.4
    """
    network = state.resources.network
    reputation = state.resources.reputation

    network_bonus = max(0, network - JUMP_SHIP_NETWORK_BASELINE) * JUMP_SHIP_NETWORK_BONUS_PER_POINT
    rep_bonus = max(0, reputation - JUMP_SHIP_REP_BASELINE) * JUMP_SHIP_REP_BONUS_PER_POINT

    probability = JUMP_SHIP_BASE_PROBABILITY + network_bonus + rep_bonus

    return min(JUMP_SHIP_MAX_PROBABILITY, probability)


def evaluate_internal_promotion(state: GameState) -> bool:
    """Evaluate whether the player qualifies for Path A (Internal Promotion).

    Returns True if ALL criteria are met:
    - Reputation > 70
    - Network >= 5
    - Budget > 40

    These are the INTERNAL_PROMOTION thresholds, which are higher than
    the standard promotion thresholds used at earlier career levels.

    Requirements: 17.3, 17.7, 17.8
    """
    reputation_met = state.resources.reputation > INTERNAL_PROMOTION_REP_THRESHOLD
    network_met = state.resources.network >= INTERNAL_PROMOTION_NETWORK_THRESHOLD
    budget_met = state.resources.budget > INTERNAL_PROMOTION_BUDGET_THRESHOLD

    return reputation_met and network_met and budget_met


def evaluate_jump_ship(state: GameState, rng: random.Random) -> bool:
    """Evaluate whether Path B (Jump Ship) succeeds.

    Calculates the success probability based on player stats and rolls
    against it using the provided RNG.

    Returns True if the roll is below the calculated probability (success).
    Returns False otherwise (failure — "Left Without a Safety Net").

    Requirements: 17.4, 17.5, 17.6
    """
    probability = calculate_jump_ship_probability(state)
    roll = rng.random()
    return roll < probability
