"""Unit tests for segment travel logic."""

import random

import pytest

from corporate_trail.engine.segment import execute_segment, _update_consecutive_counters
from corporate_trail.models.events import (
    CorporateEvent,
    EventCategory,
    FiredEvent,
    Pace,
    WorkLifeBalance,
)
from corporate_trail.models.game_state import GameState, PlayerResources


def _no_events_fire_fn(state, pace, rng, pool):
    """Stub event fire function that fires no events."""
    return []


def _make_state(**kwargs) -> GameState:
    """Create a GameState with defaults suitable for testing."""
    resources = kwargs.pop("resources", None) or PlayerResources(
        morale=100, energy=100, reputation=50, network=3, budget=60
    )
    state = GameState(resources=resources, segments_remaining=5, total_weeks=0)
    for k, v in kwargs.items():
        setattr(state, k, v)
    return state


class TestPaceDrains:
    """Test that each pace applies the correct time and resource drains."""

    def test_sustainable_pace(self):
        state = _make_state()
        result = execute_segment(
            state, Pace.SUSTAINABLE, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert result.weeks == 4
        assert result.energy_drain == 5
        assert result.morale_drain == 0
        assert state.resources.energy == 95
        assert state.resources.morale == 100
        assert state.total_weeks == 4
        assert state.segments_remaining == 4

    def test_hustle_pace(self):
        state = _make_state()
        result = execute_segment(
            state, Pace.HUSTLE, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert result.weeks == 3
        assert result.energy_drain == 15
        assert result.morale_drain == 5
        assert state.resources.energy == 85
        assert state.resources.morale == 95
        assert state.total_weeks == 3

    def test_crunch_pace(self):
        state = _make_state()
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert result.weeks == 2
        assert result.energy_drain == 25
        assert result.morale_drain == 15
        assert state.resources.energy == 75
        assert state.resources.morale == 85
        assert state.total_weeks == 2


class TestWLBModifiers:
    """Test Work-Life Balance modifiers are applied additively."""

    def test_generous_pto_reduces_morale_drain_adds_energy(self):
        state = _make_state()
        result = execute_segment(
            state, Pace.HUSTLE, WorkLifeBalance.GENEROUS_PTO,
            _no_events_fire_fn, random.Random(42), []
        )
        # Hustle morale drain = 5, generous PTO modifier = -10 → net morale_drain = -5
        # Negative morale drain means morale goes UP by 5
        assert result.morale_drain == -5
        assert state.resources.morale == 100  # clamped at max (100 + 5 = 105 → 100)
        # Energy: 100 - 15 (hustle drain) + 5 (generous PTO recovery) = 90
        assert state.resources.energy == 90

    def test_all_in_increases_morale_drain_reduces_energy(self):
        state = _make_state()
        result = execute_segment(
            state, Pace.HUSTLE, WorkLifeBalance.ALL_IN,
            _no_events_fire_fn, random.Random(42), []
        )
        # Hustle morale drain = 5, all-in modifier = +10 → net morale_drain = 15
        assert result.morale_drain == 15
        assert state.resources.morale == 85
        # Energy: 100 - 15 (hustle drain) + (-5) (all-in modifier) = 80
        assert state.resources.energy == 80

    def test_standard_no_modification(self):
        state = _make_state()
        result = execute_segment(
            state, Pace.SUSTAINABLE, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert result.morale_drain == 0
        assert state.resources.energy == 95  # only pace drain
        assert state.resources.morale == 100


class TestConsecutiveCrunchPenalty:
    """Test the additional morale penalty for sustained crunch."""

    def test_no_penalty_below_threshold(self):
        state = _make_state(consecutive_crunch=2)
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        # Crunch morale drain = 15, no penalty since consecutive_crunch was 2
        assert result.morale_drain == 15
        assert state.resources.morale == 85

    def test_penalty_at_threshold(self):
        state = _make_state(consecutive_crunch=3)
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        # Crunch morale drain = 15 + 5 penalty = 20
        assert result.morale_drain == 20
        assert state.resources.morale == 80

    def test_penalty_above_threshold(self):
        state = _make_state(consecutive_crunch=5)
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert result.morale_drain == 20
        assert state.resources.morale == 80


class TestEnergyExhaustion:
    """Test forced rest when energy drops to zero or below."""

    def test_forced_rest_at_zero_energy(self):
        # Start with energy that will drop to exactly 0
        state = _make_state(resources=PlayerResources(
            morale=100, energy=25, reputation=50, network=3, budget=60
        ))
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        # Energy: 25 - 25 = 0 → triggers forced rest
        assert result.forced_rest is True
        # Weeks: 2 (crunch) + 1 (rest) = 3
        assert result.weeks == 3
        # Energy set to 15 after rest
        assert state.resources.energy == 15
        assert state.total_weeks == 3

    def test_forced_rest_energy_below_zero(self):
        state = _make_state(resources=PlayerResources(
            morale=100, energy=10, reputation=50, network=3, budget=60
        ))
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        # Energy: 10 - 25 = -15 → triggers forced rest
        assert result.forced_rest is True
        assert result.weeks == 3
        assert state.resources.energy == 15

    def test_no_forced_rest_above_zero(self):
        state = _make_state(resources=PlayerResources(
            morale=100, energy=30, reputation=50, network=3, budget=60
        ))
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        # Energy: 30 - 25 = 5 → no forced rest
        assert result.forced_rest is False
        assert result.weeks == 2
        assert state.resources.energy == 5

    def test_forced_rest_with_all_in_wlb(self):
        state = _make_state(resources=PlayerResources(
            morale=100, energy=28, reputation=50, network=3, budget=60
        ))
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.ALL_IN,
            _no_events_fire_fn, random.Random(42), []
        )
        # Energy: 28 - 25 + (-5) = -2 → triggers forced rest
        assert result.forced_rest is True
        assert state.resources.energy == 15


class TestConsecutiveCounters:
    """Test that consecutive pace and WLB counters update correctly."""

    def test_crunch_increments_counter(self):
        state = _make_state(consecutive_crunch=2)
        execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert state.consecutive_crunch == 3

    def test_non_crunch_resets_counter(self):
        state = _make_state(consecutive_crunch=5)
        execute_segment(
            state, Pace.SUSTAINABLE, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert state.consecutive_crunch == 0

    def test_all_in_increments_counter(self):
        state = _make_state(consecutive_all_in=2)
        execute_segment(
            state, Pace.SUSTAINABLE, WorkLifeBalance.ALL_IN,
            _no_events_fire_fn, random.Random(42), []
        )
        assert state.consecutive_all_in == 3

    def test_non_all_in_resets_counter(self):
        state = _make_state(consecutive_all_in=5)
        execute_segment(
            state, Pace.SUSTAINABLE, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert state.consecutive_all_in == 0

    def test_generous_pto_increments_counter(self):
        state = _make_state(consecutive_generous_pto=1)
        execute_segment(
            state, Pace.SUSTAINABLE, WorkLifeBalance.GENEROUS_PTO,
            _no_events_fire_fn, random.Random(42), []
        )
        assert state.consecutive_generous_pto == 2

    def test_non_generous_pto_resets_counter(self):
        state = _make_state(consecutive_generous_pto=3)
        execute_segment(
            state, Pace.SUSTAINABLE, WorkLifeBalance.ALL_IN,
            _no_events_fire_fn, random.Random(42), []
        )
        assert state.consecutive_generous_pto == 0


class TestEventFiring:
    """Test that the event fire function is called and results integrated."""

    def test_events_returned_in_result(self):
        dummy_event = CorporateEvent(
            id="test_event", name="Test", category=EventCategory.HR,
            description="A test event"
        )
        fired = [FiredEvent(event=dummy_event, category=EventCategory.HR)]

        def mock_fire_fn(state, pace, rng, pool):
            return fired

        state = _make_state()
        result = execute_segment(
            state, Pace.SUSTAINABLE, WorkLifeBalance.STANDARD,
            mock_fire_fn, random.Random(42), []
        )
        assert result.events == fired
        assert len(result.events) == 1


class TestResourceClamping:
    """Test that resources are clamped after segment execution."""

    def test_morale_clamped_to_zero(self):
        state = _make_state(resources=PlayerResources(
            morale=10, energy=100, reputation=50, network=3, budget=60
        ))
        # Crunch + All-In = morale drain of 25 (15 + 10), starting at 10 → -15
        execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.ALL_IN,
            _no_events_fire_fn, random.Random(42), []
        )
        assert state.resources.morale == 0

    def test_energy_clamped_to_max(self):
        # Generous PTO gives +5 energy recovery on sustainable (-5 drain + 5 recovery = net 0)
        state = _make_state(resources=PlayerResources(
            morale=100, energy=100, reputation=50, network=3, budget=60
        ))
        execute_segment(
            state, Pace.SUSTAINABLE, WorkLifeBalance.GENEROUS_PTO,
            _no_events_fire_fn, random.Random(42), []
        )
        # Energy: 100 - 5 + 5 = 100 (stays at max)
        assert state.resources.energy == 100


class TestNarrative:
    """Test that narrative messages are populated correctly."""

    def test_crunch_penalty_narrative(self):
        state = _make_state(consecutive_crunch=3)
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert any("sustained crunch" in n.lower() for n in result.narrative)

    def test_forced_rest_narrative(self):
        state = _make_state(resources=PlayerResources(
            morale=100, energy=5, reputation=50, network=3, budget=60
        ))
        result = execute_segment(
            state, Pace.CRUNCH, WorkLifeBalance.STANDARD,
            _no_events_fire_fn, random.Random(42), []
        )
        assert any("forced" in n.lower() for n in result.narrative)
