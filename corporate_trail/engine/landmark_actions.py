"""Landmark action systems for Corporate Trail.

Implements resupply, side quests, favor exchange, coworker advice, and
landmark challenge systems — the primary player interactions at each
landmark stop. Mirrors Oregon Trail's fort supply, hunting, trading,
and river crossing systems.
"""

import random
from typing import Optional

from corporate_trail.models.constants import (
    CHALLENGE_NETWORK_DISCOUNT,
    CHALLENGE_NETWORK_DISCOUNT_THRESHOLD,
    COWORKER_ADVICE_COOLDOWN_LANDMARKS,
    FAVOR_EXCHANGE_BASE_OFFER_PROBABILITY,
    FAVOR_EXCHANGE_HIGH_NETWORK_MULTIPLIER_HIGH,
    FAVOR_EXCHANGE_HIGH_NETWORK_MULTIPLIER_LOW,
    FAVOR_EXCHANGE_HIGH_NETWORK_THRESHOLD,
    FAVOR_EXCHANGE_MAX_OFFER_PROBABILITY,
    FAVOR_EXCHANGE_MULTIPLIER_HIGH,
    FAVOR_EXCHANGE_MULTIPLIER_LOW,
    FAVOR_EXCHANGE_NETWORK_BASELINE,
    FAVOR_EXCHANGE_NETWORK_BONUS_PER_POINT,
    RESUPPLY_BUDGET_GAIN,
    RESUPPLY_BUDGET_REP_THRESHOLD,
    RESUPPLY_NETWORK_GAIN,
    RESUPPLY_NETWORK_WEEKS,
    RESUPPLY_PTO_ENERGY_GAIN,
    RESUPPLY_PTO_MORALE_GAIN,
    RESUPPLY_PTO_WEEKS,
    SIDE_QUEST_DIMINISHING_FACTOR,
    SIDE_QUEST_DIMINISHING_THRESHOLD,
    SIDE_QUEST_DISABLED_THRESHOLD,
)
from corporate_trail.models.game_state import ActionResult, FavorExchange, GameState


# Coworker names for favor exchange narrative generation
COWORKER_NAMES: list[dict[str, str]] = [
    {"name": "Danielle from Product", "personality": "always hustling"},
    {"name": "Marcus from Engineering", "personality": "quietly brilliant"},
    {"name": "Priya from Marketing", "personality": "endlessly optimistic"},
    {"name": "Chad from Sales", "personality": "aggressively enthusiastic"},
    {"name": "Wendy from Finance", "personality": "meticulously cautious"},
    {"name": "Jerome from Design", "personality": "coolly creative"},
    {"name": "Aisha from Data Science", "personality": "analytically precise"},
    {"name": "Brent from Customer Success", "personality": "relentlessly cheerful"},
    {"name": "Nina from HR", "personality": "diplomatically evasive"},
    {"name": "Travis from DevOps", "personality": "perpetually caffeinated"},
]

# Resource display names for narrative generation
RESOURCE_DISPLAY_NAMES: dict[str, str] = {
    "morale": "Morale",
    "energy": "Energy",
    "reputation": "Reputation",
    "network": "Network",
    "budget": "Budget",
}


# =============================================================================
# Resupply Actions (Requirements 12.1-12.6)
# =============================================================================


def execute_resupply(state: GameState, action: str) -> ActionResult:
    """Execute a resupply action at a landmark.

    Args:
        state: Current game state (mutated in place).
        action: One of "network", "budget", "pto", or "skip".

    Returns:
        ActionResult with details of what changed.
    """
    if action == "network":
        gain = min(RESUPPLY_NETWORK_GAIN, 10 - state.resources.network)
        state.resources.network += RESUPPLY_NETWORK_GAIN
        state.resources.clamp()
        state.total_weeks += RESUPPLY_NETWORK_WEEKS
        return ActionResult(
            action_type="resupply_network",
            success=True,
            resource_changes={"network": gain},
            time_cost=RESUPPLY_NETWORK_WEEKS,
            narrative="You spent a week networking at the company mixer. "
            "New LinkedIn connection acquired.",
        )

    elif action == "budget":
        if state.resources.reputation > RESUPPLY_BUDGET_REP_THRESHOLD:
            gain = min(RESUPPLY_BUDGET_GAIN, 100 - state.resources.budget)
            state.resources.budget += RESUPPLY_BUDGET_GAIN
            state.resources.clamp()
            return ActionResult(
                action_type="resupply_budget",
                success=True,
                resource_changes={"budget": gain},
                time_cost=0,
                narrative="Your reputation precedes you. Budget request approved "
                "without a single follow-up email.",
            )
        else:
            return ActionResult(
                action_type="resupply_budget",
                success=False,
                resource_changes={},
                time_cost=0,
                narrative="Your budget request was denied. Finance cited "
                "'insufficient departmental standing.' Translation: they don't "
                "know who you are.",
            )

    elif action == "pto":
        morale_gain = min(RESUPPLY_PTO_MORALE_GAIN, 100 - state.resources.morale)
        energy_gain = min(RESUPPLY_PTO_ENERGY_GAIN, 100 - state.resources.energy)
        state.resources.morale += RESUPPLY_PTO_MORALE_GAIN
        state.resources.energy += RESUPPLY_PTO_ENERGY_GAIN
        state.resources.clamp()
        state.total_weeks += RESUPPLY_PTO_WEEKS
        return ActionResult(
            action_type="resupply_pto",
            success=True,
            resource_changes={"morale": morale_gain, "energy": energy_gain},
            time_cost=RESUPPLY_PTO_WEEKS,
            narrative="Two weeks of PTO. You actually turned off Slack notifications. "
            "Revolutionary.",
        )

    elif action == "skip":
        return ActionResult(
            action_type="resupply_skip",
            success=True,
            resource_changes={},
            time_cost=0,
            narrative="You skip the resupply and press forward. "
            "No rest for the ambitious.",
        )

    else:
        return ActionResult(
            action_type="resupply_unknown",
            success=False,
            resource_changes={},
            time_cost=0,
            narrative=f"Unknown resupply action: {action}",
        )


# =============================================================================
# Side Quest System (Requirements 15.1-15.7)
# =============================================================================


def execute_side_quest(
    state: GameState, quest_id: str, side_quests_data: list[dict]
) -> ActionResult:
    """Execute a side quest at a landmark.

    Args:
        state: Current game state (mutated in place).
        quest_id: ID of the side quest to execute.
        side_quests_data: List of side quest definitions from JSON data.

    Returns:
        ActionResult with details of what changed.
    """
    # Look up quest by id
    quest = None
    for q in side_quests_data:
        if q["id"] == quest_id:
            quest = q
            break

    if quest is None:
        return ActionResult(
            action_type="side_quest",
            success=False,
            resource_changes={},
            time_cost=0,
            narrative=f"Unknown side quest: {quest_id}",
        )

    # Check diminishing returns: disabled at threshold
    current_count = state.side_quest_counts.get(quest_id, 0)
    if current_count >= SIDE_QUEST_DISABLED_THRESHOLD:
        return ActionResult(
            action_type="side_quest",
            success=False,
            resource_changes={},
            time_cost=0,
            narrative=f"You've exhausted the '{quest['name']}' opportunity. "
            "Time to try something different.",
        )

    # Check energy gate
    energy_cost = quest.get("resource_cost", {}).get("energy", 0)
    if energy_cost > 0 and state.resources.energy < energy_cost:
        return ActionResult(
            action_type="side_quest",
            success=False,
            resource_changes={},
            time_cost=0,
            narrative=f"Insufficient energy for '{quest['name']}'. "
            "You can barely keep your eyes open in meetings, "
            "let alone take on extra work.",
        )

    # Determine if diminishing returns apply
    diminished = current_count >= SIDE_QUEST_DIMINISHING_THRESHOLD

    # Deduct time cost
    time_cost = quest.get("time_cost", 0)
    state.total_weeks += time_cost

    # Deduct resource costs
    resource_changes: dict[str, int] = {}
    for resource, cost in quest.get("resource_cost", {}).items():
        current_val = getattr(state.resources, resource)
        setattr(state.resources, resource, current_val - cost)
        resource_changes[resource] = -cost

    # Grant rewards (with diminishing reduction if applicable)
    reward = quest.get("reward", {})
    for resource, amount in reward.items():
        # Skip non-resource rewards like "unlock_response_options"
        if not hasattr(state.resources, resource):
            continue

        effective_amount = amount
        if diminished:
            effective_amount = int(amount * SIDE_QUEST_DIMINISHING_FACTOR)

        current_val = getattr(state.resources, resource)
        setattr(state.resources, resource, current_val + effective_amount)
        resource_changes[resource] = resource_changes.get(resource, 0) + effective_amount

    # Clamp resources
    state.resources.clamp()

    # Update tracking
    state.side_quest_counts[quest_id] = current_count + 1
    state.side_quests_completed += 1

    # Build narrative
    if diminished:
        narrative = (
            f"You completed '{quest['name']}' again, but the returns are "
            "diminishing. People are starting to notice the repetition."
        )
    else:
        narrative = (
            f"You completed '{quest['name']}'. {quest.get('description', '')}"
        )

    return ActionResult(
        action_type="side_quest",
        success=True,
        resource_changes=resource_changes,
        time_cost=time_cost,
        narrative=narrative,
    )


# =============================================================================
# Favor Exchange System (Requirements 19.1-19.12)
# =============================================================================


def generate_favor_exchange(
    state: GameState, rng: random.Random
) -> Optional[FavorExchange]:
    """Generate a favor exchange offer at a landmark.

    Uses a probability check modified by network to determine if an offer
    is available, then generates random source/target resources with a
    random exchange rate.

    Args:
        state: Current game state (read only).
        rng: Seeded random instance for deterministic generation.

    Returns:
        FavorExchange if an offer is generated, None otherwise.
    """
    # Calculate offer probability: 90% base + 2% per network above 3 (cap 98%)
    network_bonus = max(0, state.resources.network - FAVOR_EXCHANGE_NETWORK_BASELINE)
    offer_probability = min(
        FAVOR_EXCHANGE_BASE_OFFER_PROBABILITY
        + network_bonus * FAVOR_EXCHANGE_NETWORK_BONUS_PER_POINT,
        FAVOR_EXCHANGE_MAX_OFFER_PROBABILITY,
    )

    # Roll for offer availability
    if rng.random() >= offer_probability:
        return None

    # Pick random source and target resources (must differ)
    resources = ["morale", "energy", "reputation", "network", "budget"]
    source_resource = rng.choice(resources)
    target_resource = rng.choice([r for r in resources if r != source_resource])

    # Determine multiplier range based on network
    if state.resources.network > FAVOR_EXCHANGE_HIGH_NETWORK_THRESHOLD:
        multiplier = rng.uniform(
            FAVOR_EXCHANGE_HIGH_NETWORK_MULTIPLIER_LOW,
            FAVOR_EXCHANGE_HIGH_NETWORK_MULTIPLIER_HIGH,
        )
    else:
        multiplier = rng.uniform(
            FAVOR_EXCHANGE_MULTIPLIER_LOW,
            FAVOR_EXCHANGE_MULTIPLIER_HIGH,
        )

    # Generate base cost amount (random within reasonable range)
    # Scale based on resource type: network is 0-10, others are 0-100
    if source_resource == "network":
        base_cost = rng.randint(1, 3)
    else:
        base_cost = rng.randint(10, 30)

    # Calculate reward amount using multiplier
    raw_reward = int(base_cost * multiplier)

    # Scale for Network (0-10 vs 0-100)
    cost_amount = base_cost
    reward_amount = raw_reward

    # If source is network, cost is already small (1-3)
    # If target is network, scale reward down from 0-100 range to 0-10 range
    if source_resource == "network":
        cost_amount = max(1, base_cost)
    if target_resource == "network":
        reward_amount = max(1, raw_reward // 10)

    # Pick a random coworker for narrative
    coworker = rng.choice(COWORKER_NAMES)
    source_name = RESOURCE_DISPLAY_NAMES[source_resource]
    target_name = RESOURCE_DISPLAY_NAMES[target_resource]

    narrative = (
        f"{coworker['name']} says: 'Hey, I'll boost your {target_name} by "
        f"{reward_amount} if you spend {cost_amount} {source_name} helping "
        f"my team out. Take it or leave it.'"
    )

    return FavorExchange(
        coworker_name=coworker["name"],
        coworker_personality=coworker["personality"],
        source_resource=source_resource,
        target_resource=target_resource,
        cost_amount=cost_amount,
        reward_amount=reward_amount,
        narrative=narrative,
    )


def accept_favor_exchange(
    state: GameState, exchange: FavorExchange
) -> ActionResult:
    """Accept a favor exchange, deducting cost and granting reward.

    Args:
        state: Current game state (mutated in place).
        exchange: The favor exchange to accept.

    Returns:
        ActionResult with details of what changed.
    """
    # Check source resource >= cost
    source_value = getattr(state.resources, exchange.source_resource)
    if source_value < exchange.cost_amount:
        return ActionResult(
            action_type="favor_exchange",
            success=False,
            resource_changes={},
            time_cost=0,
            narrative=(
                f"You don't have enough {RESOURCE_DISPLAY_NAMES[exchange.source_resource]} "
                f"to accept {exchange.coworker_name}'s offer. Awkward."
            ),
        )

    # Deduct cost from source
    setattr(
        state.resources,
        exchange.source_resource,
        source_value - exchange.cost_amount,
    )

    # Add reward to target (cap at max)
    target_value = getattr(state.resources, exchange.target_resource)
    setattr(
        state.resources,
        exchange.target_resource,
        target_value + exchange.reward_amount,
    )

    # Clamp resources to enforce bounds
    state.resources.clamp()

    resource_changes = {
        exchange.source_resource: -exchange.cost_amount,
        exchange.target_resource: exchange.reward_amount,
    }

    return ActionResult(
        action_type="favor_exchange",
        success=True,
        resource_changes=resource_changes,
        time_cost=0,
        narrative=(
            f"Deal done. {exchange.coworker_name} is satisfied. "
            f"You lost {exchange.cost_amount} {RESOURCE_DISPLAY_NAMES[exchange.source_resource]} "
            f"but gained {exchange.reward_amount} {RESOURCE_DISPLAY_NAMES[exchange.target_resource]}."
        ),
    )


# =============================================================================
# Coworker Advice System (Requirements 16.1-16.8)
# =============================================================================


def get_coworker_advice(
    state: GameState, advice_pool: list[dict], rng: random.Random
) -> Optional[dict]:
    """Get a random coworker advice entry, filtered by career level and cooldown.

    No resource or time cost. Maintains a cooldown list to avoid repeats
    within 3 landmark visits.

    Args:
        state: Current game state (mutated in place for tracking).
        advice_pool: Full list of advice entries from coworker_advice.json.
        rng: Seeded random instance.

    Returns:
        Advice dict with coworker_name and dialogue, or None if pool empty.
    """
    # Filter by career_level (matching current level or "any")
    level_filtered = [
        entry
        for entry in advice_pool
        if entry.get("career_level") == state.career_level
        or entry.get("career_level") == "any"
    ]

    # Filter out entries whose id is in recent_advice_ids (cooldown)
    available = [
        entry
        for entry in level_filtered
        if entry.get("id") not in state.recent_advice_ids
    ]

    if not available:
        return None

    # Pick one randomly
    chosen = rng.choice(available)

    # Add its id to recent_advice_ids
    state.recent_advice_ids.append(chosen["id"])

    # Maintain max window size (3 * COWORKER_ADVICE_COOLDOWN_LANDMARKS entries)
    max_window = COWORKER_ADVICE_COOLDOWN_LANDMARKS * len(advice_pool)
    if len(state.recent_advice_ids) > max_window:
        state.recent_advice_ids = state.recent_advice_ids[-max_window:]

    return chosen


# =============================================================================
# Landmark Challenge System (Requirements 14.1-14.9)
# =============================================================================


def execute_challenge_approach(
    state: GameState, approach: dict, rng: random.Random
) -> ActionResult:
    """Execute a challenge approach at a landmark.

    Deducts costs, rolls for success/failure based on the approach's
    base failure probability (possibly reduced by network discount),
    and applies the appropriate reward or penalty.

    Args:
        state: Current game state (mutated in place).
        approach: Challenge approach dict with resource_cost, time_cost,
                  base_failure_probability, success_reward, failure_penalty,
                  and optional network_discount flag.
        rng: Seeded random instance.

    Returns:
        ActionResult with success/failure details.
    """
    # Deduct resource costs
    resource_cost = approach.get("resource_cost", {})
    for resource, cost in resource_cost.items():
        current_val = getattr(state.resources, resource)
        setattr(state.resources, resource, current_val - cost)

    # Deduct time cost
    time_cost = approach.get("time_cost", 0)
    state.total_weeks += time_cost

    # Calculate failure probability
    failure_prob = approach.get("base_failure_probability", 0.0)

    # Network discount: if approach has network_discount=True and network > 6
    if approach.get("network_discount", False):
        if state.resources.network > CHALLENGE_NETWORK_DISCOUNT_THRESHOLD:
            failure_prob *= (1.0 - CHALLENGE_NETWORK_DISCOUNT)

    # Roll for success/failure
    roll = rng.random()
    success = roll >= failure_prob

    resource_changes: dict[str, int] = {}

    if success:
        # Apply success reward
        reward = approach.get("success_reward", {})
        for resource, amount in reward.items():
            current_val = getattr(state.resources, resource)
            setattr(state.resources, resource, current_val + amount)
            resource_changes[resource] = amount

        # Track challenge survival
        state.landmark_challenges_survived += 1

        narrative = (
            f"Success! Your approach paid off. "
            f"Risk level: {approach.get('risk_level', 'unknown')}."
        )
    else:
        # Apply failure penalty
        penalty = approach.get("failure_penalty", {})
        for resource, amount in penalty.items():
            current_val = getattr(state.resources, resource)
            setattr(state.resources, resource, current_val + amount)
            resource_changes[resource] = amount

        narrative = (
            f"Your approach didn't work out. "
            f"Risk level: {approach.get('risk_level', 'unknown')}. "
            "Sometimes the corporate world bites back."
        )

    # Clamp resources
    state.resources.clamp()

    return ActionResult(
        action_type="landmark_challenge",
        success=success,
        resource_changes=resource_changes,
        time_cost=time_cost,
        narrative=narrative,
    )
