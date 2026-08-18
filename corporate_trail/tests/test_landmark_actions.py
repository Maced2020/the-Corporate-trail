"""Property-based tests for landmark action systems.

Tests Properties 10, 12, 13, and 16 from the design document using Hypothesis.
"""

import copy
import json
import random
from pathlib import Path

from hypothesis import given, settings, assume
from hypothesis import strategies as st

from corporate_trail.engine.landmark_actions import (
    accept_favor_exchange,
    execute_resupply,
    execute_side_quest,
    get_coworker_advice,
)
from corporate_trail.models.constants import (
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
from corporate_trail.models.game_state import FavorExchange, GameState, PlayerResources


# =============================================================================
# Custom Strategies
# =============================================================================

# Load side quests data for use in tests
_DATA_DIR = Path(__file__).parent.parent / "data"
with open(_DATA_DIR / "side_quests.json") as f:
    SIDE_QUESTS_DATA = json.load(f)

with open(_DATA_DIR / "coworker_advice.json") as f:
    COWORKER_ADVICE_DATA = json.load(f)


@st.composite
def player_resources_strategy(draw):
    """Generate valid PlayerResources with values clamped to bounds."""
    return PlayerResources(
        morale=draw(st.integers(min_value=0, max_value=100)),
        energy=draw(st.integers(min_value=0, max_value=100)),
        reputation=draw(st.integers(min_value=0, max_value=100)),
        network=draw(st.integers(min_value=0, max_value=10)),
        budget=draw(st.integers(min_value=0, max_value=100)),
    )


@st.composite
def game_state_strategy(draw):
    """Generate valid GameState with bounded resources."""
    resources = draw(player_resources_strategy())
    return GameState(
        player_name="TestPlayer",
        resources=resources,
        career_level=draw(st.integers(min_value=1, max_value=5)),
        landmarks_at_level=draw(st.integers(min_value=0, max_value=4)),
        current_landmark_index=draw(st.integers(min_value=0, max_value=19)),
        total_weeks=draw(st.integers(min_value=0, max_value=80)),
        side_quest_counts=draw(st.dictionaries(
            keys=st.sampled_from([q["id"] for q in SIDE_QUESTS_DATA]),
            values=st.integers(min_value=0, max_value=6),
            max_size=4,
        )),
        recent_advice_ids=draw(st.lists(
            st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N', 'P'))),
            max_size=5,
        )),
    )


@st.composite
def favor_exchange_strategy(draw):
    """Generate a structurally valid FavorExchange."""
    resources = ["morale", "energy", "reputation", "network", "budget"]
    source = draw(st.sampled_from(resources))
    target = draw(st.sampled_from([r for r in resources if r != source]))

    # Scale cost based on resource type (network is 0-10, others 0-100)
    if source == "network":
        cost = draw(st.integers(min_value=1, max_value=5))
    else:
        cost = draw(st.integers(min_value=1, max_value=50))

    # Scale reward based on resource type
    if target == "network":
        reward = draw(st.integers(min_value=1, max_value=5))
    else:
        reward = draw(st.integers(min_value=1, max_value=50))

    return FavorExchange(
        coworker_name="Test Coworker",
        coworker_personality="test personality",
        source_resource=source,
        target_resource=target,
        cost_amount=cost,
        reward_amount=reward,
        narrative="Test narrative",
    )


# =============================================================================
# Property 10: Resupply action effects
# Validates: Requirements 12.2, 12.3, 12.4, 12.5
# =============================================================================


class TestResupplyActionEffects:
    """Property 10: Resupply action effects.

    **Validates: Requirements 12.2, 12.3, 12.4, 12.5**
    """

    @given(state=game_state_strategy())
    @settings(max_examples=100)
    def test_network_resupply_increases_network_and_adds_week(self, state: GameState):
        """Network resupply: +1 network (capped at 10), +1 week."""
        original_network = state.resources.network
        original_weeks = state.total_weeks

        result = execute_resupply(state, "network")

        assert result.success is True
        # Network increases by 1 but is capped at 10
        expected_network = min(original_network + RESUPPLY_NETWORK_GAIN, 10)
        assert state.resources.network == expected_network
        # Time cost is exactly 1 week
        assert state.total_weeks == original_weeks + RESUPPLY_NETWORK_WEEKS
        assert result.time_cost == RESUPPLY_NETWORK_WEEKS

    @given(state=game_state_strategy())
    @settings(max_examples=100)
    def test_budget_resupply_adds_budget_if_reputation_above_threshold(self, state: GameState):
        """Budget resupply: +15 budget (capped at 100) if reputation > 40, denied otherwise."""
        assume(state.resources.reputation > RESUPPLY_BUDGET_REP_THRESHOLD)
        original_budget = state.resources.budget
        original_weeks = state.total_weeks

        result = execute_resupply(state, "budget")

        assert result.success is True
        expected_budget = min(original_budget + RESUPPLY_BUDGET_GAIN, 100)
        assert state.resources.budget == expected_budget
        # No time cost
        assert state.total_weeks == original_weeks
        assert result.time_cost == 0

    @given(state=game_state_strategy())
    @settings(max_examples=100)
    def test_budget_resupply_denied_if_reputation_at_or_below_threshold(self, state: GameState):
        """Budget resupply denied when reputation <= 40."""
        assume(state.resources.reputation <= RESUPPLY_BUDGET_REP_THRESHOLD)
        original_budget = state.resources.budget
        original_weeks = state.total_weeks

        result = execute_resupply(state, "budget")

        assert result.success is False
        # Budget unchanged
        assert state.resources.budget == original_budget
        # No time cost
        assert state.total_weeks == original_weeks

    @given(state=game_state_strategy())
    @settings(max_examples=100)
    def test_pto_resupply_adds_morale_and_energy_with_time_cost(self, state: GameState):
        """PTO resupply: +20 morale, +15 energy (capped at max), +2 weeks."""
        original_morale = state.resources.morale
        original_energy = state.resources.energy
        original_weeks = state.total_weeks

        result = execute_resupply(state, "pto")

        assert result.success is True
        # Morale increases by up to 20, capped at 100
        expected_morale = min(original_morale + RESUPPLY_PTO_MORALE_GAIN, 100)
        assert state.resources.morale == expected_morale
        # Energy increases by up to 15, capped at 100
        expected_energy = min(original_energy + RESUPPLY_PTO_ENERGY_GAIN, 100)
        assert state.resources.energy == expected_energy
        # Time cost is 2 weeks
        assert state.total_weeks == original_weeks + RESUPPLY_PTO_WEEKS
        assert result.time_cost == RESUPPLY_PTO_WEEKS

    @given(state=game_state_strategy())
    @settings(max_examples=100)
    def test_skip_resupply_zero_changes(self, state: GameState):
        """Skip resupply: zero changes to resources and zero time cost."""
        original_state = copy.deepcopy(state)

        result = execute_resupply(state, "skip")

        assert result.success is True
        assert result.time_cost == 0
        assert result.resource_changes == {}
        # All resources unchanged
        assert state.resources.morale == original_state.resources.morale
        assert state.resources.energy == original_state.resources.energy
        assert state.resources.reputation == original_state.resources.reputation
        assert state.resources.network == original_state.resources.network
        assert state.resources.budget == original_state.resources.budget
        # Total weeks unchanged
        assert state.total_weeks == original_state.total_weeks


# =============================================================================
# Property 13: Side quest diminishing returns
# Validates: Requirements 15.4, 15.5
# =============================================================================


class TestSideQuestDiminishingReturns:
    """Property 13: Side quest diminishing returns.

    **Validates: Requirements 15.4, 15.5**
    """

    @given(
        state=game_state_strategy(),
        quest_index=st.integers(min_value=0, max_value=len(SIDE_QUESTS_DATA) - 1),
    )
    @settings(max_examples=100)
    def test_rewards_reduced_at_diminishing_threshold(self, state: GameState, quest_index: int):
        """If completed 2+ of that type at current level, rewards reduced by 50%."""
        quest = SIDE_QUESTS_DATA[quest_index]
        quest_id = quest["id"]

        # Set count to exactly the diminishing threshold
        state.side_quest_counts[quest_id] = SIDE_QUEST_DIMINISHING_THRESHOLD

        # Ensure energy is sufficient for the quest
        energy_cost = quest.get("resource_cost", {}).get("energy", 0)
        state.resources.energy = max(state.resources.energy, energy_cost + 10)
        # Ensure budget is sufficient
        budget_cost = quest.get("resource_cost", {}).get("budget", 0)
        state.resources.budget = max(state.resources.budget, budget_cost + 10)

        # Snapshot before
        original_state = copy.deepcopy(state)

        result = execute_side_quest(state, quest_id, SIDE_QUESTS_DATA)

        assert result.success is True

        # Verify diminished rewards: each resource reward should be 50% of base
        for resource, base_amount in quest.get("reward", {}).items():
            if not hasattr(state.resources, resource):
                continue
            expected_gain = int(base_amount * SIDE_QUEST_DIMINISHING_FACTOR)
            # The resource_changes for the reward portion should reflect diminishing
            # Account for cost deduction if same resource
            cost_for_resource = quest.get("resource_cost", {}).get(resource, 0)
            net_change = result.resource_changes.get(resource, 0)
            # net_change = -cost + diminished_reward
            assert net_change == -cost_for_resource + expected_gain

    @given(
        state=game_state_strategy(),
        quest_index=st.integers(min_value=0, max_value=len(SIDE_QUESTS_DATA) - 1),
    )
    @settings(max_examples=100)
    def test_quest_disabled_at_disabled_threshold(self, state: GameState, quest_index: int):
        """If completed 4+ of that type, quest is disabled (success=False)."""
        quest = SIDE_QUESTS_DATA[quest_index]
        quest_id = quest["id"]

        # Set count to or above the disabled threshold
        state.side_quest_counts[quest_id] = SIDE_QUEST_DISABLED_THRESHOLD

        # Ensure resources are sufficient (shouldn't matter since it's disabled)
        state.resources.energy = 100
        state.resources.budget = 100

        original_state = copy.deepcopy(state)

        result = execute_side_quest(state, quest_id, SIDE_QUESTS_DATA)

        assert result.success is False
        assert result.resource_changes == {}
        assert result.time_cost == 0
        # No resource changes when disabled
        assert state.resources.morale == original_state.resources.morale
        assert state.resources.energy == original_state.resources.energy
        assert state.resources.reputation == original_state.resources.reputation
        assert state.resources.network == original_state.resources.network
        assert state.resources.budget == original_state.resources.budget
        assert state.total_weeks == original_state.total_weeks


# =============================================================================
# Property 12: Favor exchange structural validity
# Validates: Requirements 19.3, 19.4, 19.5, 19.8, 19.9, 19.10
# =============================================================================


class TestFavorExchangeStructuralValidity:
    """Property 12: Favor exchange structural validity.

    **Validates: Requirements 19.3, 19.4, 19.5, 19.8, 19.9, 19.10**
    """

    @given(
        state=game_state_strategy(),
        exchange=favor_exchange_strategy(),
    )
    @settings(max_examples=100)
    def test_source_and_target_resources_are_different(self, state: GameState, exchange: FavorExchange):
        """Source and target resources must always be different."""
        assert exchange.source_resource != exchange.target_resource

    @given(
        state=game_state_strategy(),
        exchange=favor_exchange_strategy(),
    )
    @settings(max_examples=100)
    def test_acceptance_deducts_cost_and_adds_reward(self, state: GameState, exchange: FavorExchange):
        """Acceptance deducts full cost from source and adds reward to target (capped at max)."""
        # Ensure source resource has enough to cover cost
        source_val = getattr(state.resources, exchange.source_resource)
        assume(source_val >= exchange.cost_amount)

        original_source = getattr(state.resources, exchange.source_resource)
        original_target = getattr(state.resources, exchange.target_resource)

        result = accept_favor_exchange(state, exchange)

        assert result.success is True

        # Source deducted by full cost
        new_source = getattr(state.resources, exchange.source_resource)
        # Need to account for clamping (source can't go below 0)
        expected_source = max(0, original_source - exchange.cost_amount)
        # Also cap source based on resource type
        max_val = 10 if exchange.source_resource == "network" else 100
        expected_source = min(expected_source, max_val)
        assert new_source == expected_source

        # Target increased by reward (capped at max)
        new_target = getattr(state.resources, exchange.target_resource)
        max_target = 10 if exchange.target_resource == "network" else 100
        expected_target = min(original_target + exchange.reward_amount, max_target)
        assert new_target == expected_target

    @given(
        state=game_state_strategy(),
        exchange=favor_exchange_strategy(),
    )
    @settings(max_examples=100)
    def test_acceptance_disabled_if_source_insufficient(self, state: GameState, exchange: FavorExchange):
        """Acceptance is disabled (success=False) if source resource < cost amount."""
        # Force source resource to be less than cost
        source_max = 10 if exchange.source_resource == "network" else 100
        assume(exchange.cost_amount > 0)
        low_value = exchange.cost_amount - 1
        assume(low_value >= 0)
        setattr(state.resources, exchange.source_resource, low_value)

        original_state = copy.deepcopy(state)

        result = accept_favor_exchange(state, exchange)

        assert result.success is False
        assert result.resource_changes == {}
        # No resources changed
        assert state.resources.morale == original_state.resources.morale
        assert state.resources.energy == original_state.resources.energy
        assert state.resources.reputation == original_state.resources.reputation
        assert state.resources.network == original_state.resources.network
        assert state.resources.budget == original_state.resources.budget


# =============================================================================
# Property 16: Coworker advice is free action
# Validates: Requirements 16.1
# =============================================================================


class TestCoworkerAdviceIsFreeAction:
    """Property 16: Coworker advice is free action.

    **Validates: Requirements 16.1**
    """

    @given(
        state=game_state_strategy(),
        seed=st.integers(min_value=0, max_value=2**31 - 1),
    )
    @settings(max_examples=100)
    def test_all_resources_and_time_unchanged_after_advice(self, state: GameState, seed: int):
        """For any GameState before and after 'Talk to Coworker', all resource values and total_weeks are unchanged."""
        # Ensure the advice pool has entries that can be selected
        # (filter by career level matching or "any")
        rng = random.Random(seed)

        # Record pre-action state
        original_morale = state.resources.morale
        original_energy = state.resources.energy
        original_reputation = state.resources.reputation
        original_network = state.resources.network
        original_budget = state.resources.budget
        original_weeks = state.total_weeks

        # Execute coworker advice
        get_coworker_advice(state, COWORKER_ADVICE_DATA, rng)

        # All resources unchanged
        assert state.resources.morale == original_morale
        assert state.resources.energy == original_energy
        assert state.resources.reputation == original_reputation
        assert state.resources.network == original_network
        assert state.resources.budget == original_budget
        # Total weeks unchanged
        assert state.total_weeks == original_weeks
