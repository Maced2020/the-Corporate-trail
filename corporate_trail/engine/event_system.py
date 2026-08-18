"""
Event system for Corporate Trail — probability-based event firing.

Mirrors the RE() hazard array in the original Oregon Trail (line 3060).
Each of six event categories has an independent fire probability per segment,
modified by pace, game state, and WLB streak conditions.
"""

import random
from typing import Optional

from corporate_trail.models.constants import (
    BASE_FIRE_PROBABILITIES,
    EVENT_COOLDOWN_SEGMENTS,
    EVENT_DIFFICULTY_SCALE_BASE,
    EVENT_DIFFICULTY_SCALE_PER_LEVEL,
    MAX_FIRE_PROBABILITY,
    PACE_MULTIPLIERS,
    PRIMARY_OUTCOME_PROBABILITY,
    STATE_HR_MORALE_MODIFIER,
    STATE_HR_MORALE_THRESHOLD,
    STATE_LEADERSHIP_NETWORK_MODIFIER,
    STATE_LEADERSHIP_NETWORK_THRESHOLD,
    STATE_ORG_BUDGET_MODIFIER,
    STATE_ORG_BUDGET_THRESHOLD,
    STATE_POLITICAL_REP_MODIFIER,
    STATE_POLITICAL_REP_THRESHOLD,
    STATE_PROJECT_ENERGY_MODIFIER,
    STATE_PROJECT_ENERGY_THRESHOLD,
    THRIVING_BONUS_MULTIPLIER,
    WLB_ALL_IN_HR_MODIFIER,
    WLB_GENEROUS_PTO_POLITICAL_MODIFIER,
    WLB_STREAK_THRESHOLD,
)
from corporate_trail.models.events import (
    CorporateEvent,
    EventCategory,
    EventChoice,
    EventOutcome,
    FiredEvent,
    Pace,
)
from corporate_trail.models.game_state import GameState


def calculate_fire_probabilities(
    state: GameState, pace: Pace
) -> dict[EventCategory, float]:
    """Pure function: compute modified fire probability per event category.

    Algorithm:
      1. base = BASE_FIRE_PROBABILITIES[category] * PACE_MULTIPLIERS[pace]
      2. Add state-dependent modifiers based on resource thresholds
      3. Add WLB consecutive streak modifiers
      4. Cap each category at MAX_FIRE_PROBABILITY (0.80)

    Mirrors oregon_trail.txt line 3160 state-dependent hazard adjustments:
      RE(C0) = (AS > 30), RE(14) = P5 * (AR < .1), etc.

    Args:
        state: Current game state with player resources and WLB streaks.
        pace: Selected work intensity for the segment.

    Returns:
        Dict mapping each EventCategory to its modified fire probability.
    """
    probs: dict[EventCategory, float] = {}
    pace_mult = PACE_MULTIPLIERS[pace.value]

    for category in EventCategory:
        base = BASE_FIRE_PROBABILITIES[category.value] * pace_mult
        modifier = 0.0

        # State-dependent modifiers (Requirements 13.3–13.7)
        if (
            category == EventCategory.HR
            and state.resources.morale < STATE_HR_MORALE_THRESHOLD
        ):
            modifier += STATE_HR_MORALE_MODIFIER

        if (
            category == EventCategory.ORGANIZATIONAL
            and state.resources.budget < STATE_ORG_BUDGET_THRESHOLD
        ):
            modifier += STATE_ORG_BUDGET_MODIFIER

        if (
            category == EventCategory.POLITICAL
            and state.resources.reputation > STATE_POLITICAL_REP_THRESHOLD
        ):
            modifier += STATE_POLITICAL_REP_MODIFIER

        if (
            category == EventCategory.PROJECT
            and state.resources.energy < STATE_PROJECT_ENERGY_THRESHOLD
        ):
            modifier += STATE_PROJECT_ENERGY_MODIFIER

        if (
            category == EventCategory.LEADERSHIP
            and state.resources.network < STATE_LEADERSHIP_NETWORK_THRESHOLD
        ):
            modifier += STATE_LEADERSHIP_NETWORK_MODIFIER

        # WLB streak modifiers (Requirements 18.6, 18.7)
        if (
            category == EventCategory.HR
            and state.consecutive_all_in >= WLB_STREAK_THRESHOLD
        ):
            modifier += WLB_ALL_IN_HR_MODIFIER

        if (
            category == EventCategory.POLITICAL
            and state.consecutive_generous_pto >= WLB_STREAK_THRESHOLD
        ):
            modifier += WLB_GENEROUS_PTO_POLITICAL_MODIFIER

        # Cap at maximum (Requirement 13.9)
        probs[category] = min(base + modifier, MAX_FIRE_PROBABILITY)

    return probs


def fire_events(
    state: GameState, pace: Pace, rng: random.Random, event_pool: list[CorporateEvent]
) -> list[FiredEvent]:
    """Roll independent probability checks per category and fire matching events.

    For each category, rolls rng.random() against the modified fire probability.
    If the roll is below the probability, selects an event from the pool for that
    category. Only one event per category can fire per segment (Requirement 3.5).

    Additionally, at most one "no-choice" event (events with only 1 response option)
    can fire per segment to avoid spamming the player with forced outcomes.

    Args:
        state: Current game state.
        pace: Selected work intensity for the segment.
        rng: Seeded random number generator for reproducibility.
        event_pool: Full list of available CorporateEvent objects.

    Returns:
        List of FiredEvent objects that triggered this segment.
    """
    probs = calculate_fire_probabilities(state, pace)
    fired: list[FiredEvent] = []
    has_no_choice_event = False

    for category, probability in probs.items():
        roll = rng.random()
        if roll < probability:
            event = select_event(
                category, state, state.recent_events, event_pool, rng
            )
            if event is not None:
                # If this event only has 1 choice, limit to one per segment
                if len(event.choices) <= 1:
                    if has_no_choice_event:
                        continue  # Skip — already have a no-choice event
                    has_no_choice_event = True
                fired.append(FiredEvent(event=event, category=category))

    return fired


def select_event(
    category: EventCategory,
    state: GameState,
    recent_history: list[str],
    event_pool: list[CorporateEvent],
    rng: random.Random,
) -> Optional[CorporateEvent]:
    """Pick an event from the pool for a given category, respecting cooldown and difficulty.

    Algorithm:
      1. Filter pool to events matching the requested category.
      2. Filter out events whose id appears in recent_history (last 3 segments
         worth of event IDs) — the cooldown window (Requirement 3.10).
      3. If all candidates filtered out, relax cooldown by picking the least
         recently used event (earliest in recent_history).
      4. Filter to events at or below the current career_level difficulty.
         If none remain at that difficulty, include all difficulty levels.
      5. Pick one randomly using rng.choice().
      6. Apply difficulty scaling — scale negative outcomes by career level factor.

    Args:
        category: The event category to select from.
        state: Current game state (used for career level and difficulty scaling).
        recent_history: List of event IDs from the last 3 segments.
        event_pool: Full list of available CorporateEvent objects.
        rng: Seeded random number generator.

    Returns:
        A CorporateEvent selected from the pool, or None if pool is empty.
    """
    # Step 1: Filter to matching category
    category_events = [
        e for e in event_pool if e.category == category
    ]
    if not category_events:
        return None

    # Step 2: Apply cooldown — filter out recently used events
    cooldown_ids = set(recent_history[-EVENT_COOLDOWN_SEGMENTS * 6:])
    candidates = [e for e in category_events if e.id not in cooldown_ids]

    # Step 3: If all filtered out, relax cooldown — pick least recently used
    if not candidates:
        # Find the event that appeared earliest in recent_history (least recent)
        category_ids = {e.id for e in category_events}
        history_order = [eid for eid in recent_history if eid in category_ids]
        if history_order:
            # Pick events not most recently used — fallback to least recent
            least_recent_id = history_order[0]
            candidates = [e for e in category_events if e.id == least_recent_id]
        else:
            candidates = category_events

    # Step 4: Filter by difficulty level (at or below career level)
    difficulty_filtered = [
        e for e in candidates if e.difficulty_level <= state.career_level
    ]
    if not difficulty_filtered:
        # If no events at/below career level, use all candidates
        difficulty_filtered = candidates

    # Step 5: Pick one randomly
    selected = rng.choice(difficulty_filtered)

    # Step 6: Apply difficulty scaling to negative outcomes
    scale_factor = (
        EVENT_DIFFICULTY_SCALE_BASE
        + EVENT_DIFFICULTY_SCALE_PER_LEVEL * (state.career_level - 1)
    )
    if scale_factor != 1.0:
        selected = _apply_difficulty_scaling(selected, scale_factor)

    return selected


def _apply_difficulty_scaling(
    event: CorporateEvent, scale_factor: float
) -> CorporateEvent:
    """Create a copy of the event with negative outcomes scaled by the factor.

    Only negative deltas (values < 0) are scaled. Positive deltas are unchanged.
    This makes events progressively harder at higher career levels.

    Args:
        event: The original event to scale.
        scale_factor: Multiplier for negative outcome values.

    Returns:
        A new CorporateEvent with scaled outcomes.
    """
    scaled_choices: list[EventChoice] = []
    for choice in event.choices:
        scaled_primary = {
            k: int(v * scale_factor) if v < 0 else v
            for k, v in choice.primary_outcome.items()
        }
        scaled_secondary = {
            k: int(v * scale_factor) if v < 0 else v
            for k, v in choice.secondary_outcome.items()
        }
        scaled_choices.append(
            EventChoice(
                description=choice.description,
                primary_outcome=scaled_primary,
                secondary_outcome=scaled_secondary,
                requires_budget=choice.requires_budget,
                requires_education=choice.requires_education,
                requires_reputation=choice.requires_reputation,
            )
        )

    return CorporateEvent(
        id=event.id,
        name=event.name,
        category=event.category,
        description=event.description,
        choices=scaled_choices,
        difficulty_level=event.difficulty_level,
        scene_key=event.scene_key,
    )


def resolve_event(
    event: CorporateEvent,
    choice_index: int,
    state: GameState,
    rng: random.Random,
) -> EventOutcome:
    """Resolve a player's chosen response to an event with 70/30 outcome split.

    Algorithm:
      1. Roll rng.random() — if < 0.70, use primary_outcome; else secondary_outcome.
      2. If state.resources.is_thriving(), multiply positive deltas by 1.25 (int).
      3. Return EventOutcome with the deltas and whether primary was triggered.

    Args:
        event: The corporate event being resolved.
        choice_index: Index of the player's chosen response (0-based).
        state: Current game state (used for thriving bonus check).
        rng: Seeded random number generator.

    Returns:
        EventOutcome with resource deltas and outcome type.
    """
    choice = event.choices[choice_index]
    roll = rng.random()
    was_primary = roll < PRIMARY_OUTCOME_PROBABILITY

    if was_primary:
        deltas = dict(choice.primary_outcome)
    else:
        deltas = dict(choice.secondary_outcome)

    # Apply thriving bonus: 25% boost to positive deltas (Requirement 4.3)
    if state.resources.is_thriving():
        deltas = {
            k: int(v * (1.0 + THRIVING_BONUS_MULTIPLIER)) if v > 0 else v
            for k, v in deltas.items()
        }

    return EventOutcome(deltas=deltas, was_primary=was_primary)


def get_available_choices(
    event: CorporateEvent, state: GameState
) -> list[EventChoice]:
    """Filter event choices based on player state and resource gates.

    Gating rules:
      - requires_budget: player budget must be >= the threshold
      - requires_education: player education must match
      - requires_reputation: player reputation must be >= the threshold,
        OR player reputation > 75 unlocks reputation-gated choices (Req 5.4)
      - If player Network is 0, limit to max 2 choices (Requirement 4.2)

    Args:
        event: The corporate event whose choices to filter.
        state: Current game state with player resources.

    Returns:
        List of EventChoice objects available to the player.
    """
    available: list[EventChoice] = []

    for choice in event.choices:
        # Check budget gate
        if (
            choice.requires_budget is not None
            and state.resources.budget < choice.requires_budget
        ):
            continue

        # Check education gate
        if (
            choice.requires_education is not None
            and state.education != choice.requires_education
        ):
            continue

        # Check reputation gate (Requirement 5.4: rep > 75 unlocks rep-gated choices)
        if choice.requires_reputation is not None:
            if (
                state.resources.reputation < choice.requires_reputation
                and state.resources.reputation <= 75
            ):
                continue

        available.append(choice)

    # If Network is 0, limit to max 2 choices (Requirement 4.2)
    if state.resources.network == 0 and len(available) > 2:
        available = available[:2]

    return available
