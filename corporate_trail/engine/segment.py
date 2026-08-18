"""
Segment travel logic for Corporate Trail.

Handles pace drains, work-life balance modifiers, consecutive crunch penalties,
energy exhaustion recovery, and event firing for each segment of travel between
landmarks. Mirrors oregon_trail.txt lines 3000-3499 (daily travel loop).
"""

import random
from typing import Callable, Optional

from corporate_trail.models.constants import (
    CONSECUTIVE_CRUNCH_MORALE_PENALTY,
    CONSECUTIVE_CRUNCH_THRESHOLD,
    ENERGY_EXHAUSTION_RECOVERY,
    ENERGY_EXHAUSTION_REST_WEEKS,
    PACE_ENERGY_DRAIN,
    PACE_MORALE_DRAIN,
    PACE_WEEKS,
    WLB_ENERGY_MODIFIER,
    WLB_MORALE_MODIFIER,
)
from corporate_trail.models.events import (
    CorporateEvent,
    FiredEvent,
    Pace,
    WorkLifeBalance,
)
from corporate_trail.models.game_state import GameState, SegmentResult


def execute_segment(
    state: GameState,
    pace: Pace,
    wlb: WorkLifeBalance,
    event_system_fire_fn: Callable[
        [GameState, Pace, random.Random, list[CorporateEvent]], list[FiredEvent]
    ],
    rng: random.Random,
    event_pool: list[CorporateEvent],
) -> SegmentResult:
    """Execute one segment of travel, mutating state in-place.

    Algorithm:
      1. Get weeks, energy_drain, morale_drain from pace constants
      2. Add WLB modifiers: morale_drain += WLB_MORALE_MODIFIER[wlb],
         energy_recovery = WLB_ENERGY_MODIFIER[wlb]
      3. If consecutive_crunch >= 3, add CONSECUTIVE_CRUNCH_MORALE_PENALTY
      4. Apply drains: energy -= energy_drain, energy += energy_recovery,
         morale -= morale_drain
      5. Check energy <= 0: forced rest (add 1 week, set energy = 15)
      6. Fire events using the provided fire function
      7. Advance time: total_weeks += weeks, segments_remaining -= 1
      8. Update consecutive counters (increment matching, reset others)
      9. Clamp resources
     10. Return SegmentResult for display purposes

    Args:
        state: The current game state — mutated in-place.
        pace: Player-selected work intensity for this segment.
        wlb: Player-selected work-life balance setting for this segment.
        event_system_fire_fn: Callable that fires events given state, pace, rng,
            and event pool. Typically `event_system.fire_events`.
        rng: Seeded random number generator for reproducibility.
        event_pool: List of available CorporateEvent objects for event firing.

    Returns:
        SegmentResult containing weeks elapsed, drain amounts, events fired,
        whether forced rest occurred, and narrative messages.
    """
    narrative: list[str] = []

    # 1. Get base values from pace constants
    weeks = PACE_WEEKS[pace.value]
    energy_drain = PACE_ENERGY_DRAIN[pace.value]
    morale_drain = PACE_MORALE_DRAIN[pace.value]

    # 2. Apply WLB modifiers additively
    morale_drain += WLB_MORALE_MODIFIER[wlb.value]
    energy_recovery = WLB_ENERGY_MODIFIER[wlb.value]

    # 3. Apply consecutive crunch penalty
    if state.consecutive_crunch >= CONSECUTIVE_CRUNCH_THRESHOLD:
        morale_drain += CONSECUTIVE_CRUNCH_MORALE_PENALTY
        narrative.append(
            "The sustained crunch is taking its toll on your team's morale."
        )

    # 4. Apply drains to resources
    state.resources.energy -= energy_drain
    state.resources.energy += energy_recovery
    state.resources.morale -= morale_drain

    # 5. Check energy exhaustion — forced rest
    forced_rest = False
    if state.resources.energy <= 0:
        forced_rest = True
        weeks += ENERGY_EXHAUSTION_REST_WEEKS
        state.resources.energy = ENERGY_EXHAUSTION_RECOVERY
        narrative.append(
            "You've burned out completely. HR mandates a week of forced leave. "
            "You return with minimal energy."
        )

    # 6. Fire events using the provided function
    fired_events = event_system_fire_fn(state, pace, rng, event_pool)

    # 7. Advance time
    state.total_weeks += weeks
    state.segments_remaining -= 1

    # 8. Update consecutive counters
    _update_consecutive_counters(state, pace, wlb)

    # 9. Clamp resources to valid bounds
    state.resources.clamp()

    # 10. Build and return SegmentResult
    return SegmentResult(
        weeks=weeks,
        energy_drain=energy_drain,
        morale_drain=morale_drain,
        events=fired_events,
        forced_rest=forced_rest,
        narrative=narrative,
    )


def _update_consecutive_counters(
    state: GameState, pace: Pace, wlb: WorkLifeBalance
) -> None:
    """Update consecutive pace and WLB counters based on current choices.

    Increments the matching counter and resets others.

    Args:
        state: The current game state — mutated in-place.
        pace: The pace chosen for this segment.
        wlb: The work-life balance chosen for this segment.
    """
    # Pace counters — only crunch has a consecutive penalty
    if pace == Pace.CRUNCH:
        state.consecutive_crunch += 1
    else:
        state.consecutive_crunch = 0

    # WLB counters
    if wlb == WorkLifeBalance.ALL_IN:
        state.consecutive_all_in += 1
    else:
        state.consecutive_all_in = 0

    if wlb == WorkLifeBalance.GENEROUS_PTO:
        state.consecutive_generous_pto += 1
    else:
        state.consecutive_generous_pto = 0
