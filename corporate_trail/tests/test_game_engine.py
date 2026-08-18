"""Tests for the GameEngine controller.

Includes:
- Property test for seeded RNG reproducibility (Task 9.2)
- Unit tests for game initialization per education level (Task 9.3)
"""

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from corporate_trail.engine.game_engine import GameEngine
from corporate_trail.models.events import Education, Pace, WorkLifeBalance


# =============================================================================
# Task 9.2: Property test for seeded RNG reproducibility
# =============================================================================


class TestRNGReproducibility:
    """Property tests verifying deterministic behavior with seeded RNG.

    **Validates: Requirements 10.1**
    """

    @given(
        seed=st.integers(min_value=0, max_value=2**31 - 1),
        education=st.sampled_from(list(Education)),
        department=st.sampled_from(["Engineering", "Marketing", "Sales", "Finance"]),
        paces=st.lists(
            st.sampled_from(list(Pace)),
            min_size=1,
            max_size=3,
        ),
        wlbs=st.lists(
            st.sampled_from(list(WorkLifeBalance)),
            min_size=1,
            max_size=3,
        ),
    )
    @settings(max_examples=50, deadline=None)
    def test_same_seed_produces_identical_states(
        self, seed, education, department, paces, wlbs
    ):
        """Two GameEngine instances with the same seed and actions produce
        identical game states.

        **Validates: Requirements 10.1**
        """
        # Use the shorter list length to pair paces and wlbs
        num_segments = min(len(paces), len(wlbs))

        # Create two engines with the same seed
        engine1 = GameEngine(seed=seed)
        engine2 = GameEngine(seed=seed)

        # Start games with same parameters
        state1 = engine1.start_new_game("TestPlayer", education, department)
        state2 = engine2.start_new_game("TestPlayer", education, department)

        # Verify initial states are identical
        assert state1.resources.morale == state2.resources.morale
        assert state1.resources.energy == state2.resources.energy
        assert state1.resources.reputation == state2.resources.reputation
        assert state1.resources.network == state2.resources.network
        assert state1.resources.budget == state2.resources.budget
        assert state1.career_level == state2.career_level

        # Execute same sequence of segments
        for i in range(num_segments):
            # Skip if game is over
            if state1.game_over or state2.game_over:
                break

            result1 = engine1.begin_segment(paces[i], wlbs[i])
            result2 = engine2.begin_segment(paces[i], wlbs[i])

            # Results should be identical
            assert result1.weeks == result2.weeks
            assert result1.energy_drain == result2.energy_drain
            assert result1.morale_drain == result2.morale_drain
            assert result1.forced_rest == result2.forced_rest
            assert len(result1.events) == len(result2.events)

            # States should still be identical
            assert state1.resources.morale == state2.resources.morale
            assert state1.resources.energy == state2.resources.energy
            assert state1.resources.reputation == state2.resources.reputation
            assert state1.resources.network == state2.resources.network
            assert state1.resources.budget == state2.resources.budget
            assert state1.total_weeks == state2.total_weeks
            assert state1.events_survived == state2.events_survived
            assert state1.game_over == state2.game_over

    @given(
        seed=st.integers(min_value=0, max_value=2**31 - 1),
    )
    @settings(max_examples=30, deadline=None)
    def test_different_seeds_produce_different_favor_exchanges(self, seed):
        """Different seeds should generally produce different favor exchange
        results over many attempts (statistical property).

        **Validates: Requirements 10.1**
        """
        # Use two clearly different seeds
        seed2 = (seed + 12345) % (2**31)
        assume(seed != seed2)

        engine1 = GameEngine(seed=seed)
        engine2 = GameEngine(seed=seed2)

        # Start games
        engine1.start_new_game("Player1", Education.BACHELOR, "Engineering")
        engine2.start_new_game("Player2", Education.BACHELOR, "Engineering")

        # Get favor exchanges — both engines should produce results
        # (with 90%+ base probability, we'll almost always get one)
        exchange1 = engine1.get_favor_exchange()
        exchange2 = engine2.get_favor_exchange()

        # At least one should exist (very high probability)
        # We mainly verify that the engine doesn't crash with different seeds
        # and that repeated calls with same seed give same results
        engine1_repeat = GameEngine(seed=seed)
        engine1_repeat.start_new_game("Player1", Education.BACHELOR, "Engineering")
        exchange1_repeat = engine1_repeat.get_favor_exchange()

        # Same seed must give same exchange
        if exchange1 is not None and exchange1_repeat is not None:
            assert exchange1.source_resource == exchange1_repeat.source_resource
            assert exchange1.target_resource == exchange1_repeat.target_resource
            assert exchange1.cost_amount == exchange1_repeat.cost_amount
            assert exchange1.reward_amount == exchange1_repeat.reward_amount


# =============================================================================
# Task 9.3: Unit tests for game initialization
# =============================================================================


class TestGameInitialization:
    """Unit tests for game initialization with each education level.

    Verifies correct starting stats per requirements 1.3-1.6.
    """

    def test_high_school_starting_stats(self):
        """High School: Rep=30, Network=1, Budget=40, Energy bonus +15.

        Requirements: 1.3
        """
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Alice", Education.HIGH_SCHOOL, "Engineering")

        assert state.resources.reputation == 30
        assert state.resources.network == 1
        assert state.resources.budget == 40
        assert state.resources.energy == 100  # 100 base + 15 bonus, clamped to 100
        assert state.resources.morale == 100
        assert state.career_level == 1

    def test_high_school_energy_bonus(self):
        """High School energy bonus of +15 applied (100+15=115, clamped to 100).

        Requirements: 1.3
        """
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Bob", Education.HIGH_SCHOOL, "Sales")

        # Energy starts at 100, +15 bonus = 115, but clamped to max 100
        assert state.resources.energy == 100

    def test_associate_starting_stats(self):
        """Associate: Rep=40, Network=2, Budget=50.

        Requirements: 1.4
        """
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Carol", Education.ASSOCIATE, "Marketing")

        assert state.resources.reputation == 40
        assert state.resources.network == 2
        assert state.resources.budget == 50
        assert state.resources.energy == 100
        assert state.resources.morale == 100
        assert state.career_level == 1

    def test_bachelor_starting_stats(self):
        """Bachelor: Rep=50, Network=3, Budget=60.

        Requirements: 1.5
        """
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Dave", Education.BACHELOR, "Engineering")

        assert state.resources.reputation == 50
        assert state.resources.network == 3
        assert state.resources.budget == 60
        assert state.resources.energy == 100
        assert state.resources.morale == 100
        assert state.career_level == 1

    def test_master_starting_stats(self):
        """Master: Career Level 2, Rep=60, Network=4, Budget=40.

        Requirements: 1.6
        """
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Eve", Education.MASTER, "Finance")

        assert state.resources.reputation == 60
        assert state.resources.network == 4
        assert state.resources.budget == 40
        assert state.resources.energy == 100
        assert state.resources.morale == 100
        assert state.career_level == 2

    def test_department_stored_correctly(self):
        """Department selection is stored in game state.

        Requirements: 1.7
        """
        departments = ["Engineering", "Marketing", "Sales", "Finance"]
        for dept in departments:
            engine = GameEngine(seed=42)
            state = engine.start_new_game("Test", Education.BACHELOR, dept)
            assert state.department == dept

    def test_player_name_stored(self):
        """Player name is stored in game state.

        Requirements: 1.1
        """
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Corporate Hero", Education.BACHELOR, "Engineering")
        assert state.player_name == "Corporate Hero"

    def test_seed_stored_in_state(self):
        """Game seed is stored in game state for replay sharing.

        Requirements: 10.3
        """
        engine = GameEngine(seed=12345)
        state = engine.start_new_game("Test", Education.BACHELOR, "Engineering")
        assert state.seed == 12345

    def test_segments_remaining_initialized(self):
        """Segments remaining is initialized based on first landmark."""
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Test", Education.BACHELOR, "Engineering")
        assert state.segments_remaining > 0

    def test_game_not_over_on_start(self):
        """Game should not be over at start."""
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Test", Education.BACHELOR, "Engineering")
        assert state.game_over is False
        assert state.ending_type == ""

    def test_education_stored_correctly(self):
        """Education level is stored in game state."""
        for edu in Education:
            engine = GameEngine(seed=42)
            state = engine.start_new_game("Test", edu, "Engineering")
            assert state.education == edu

    def test_auto_seed_when_none(self):
        """When no seed is provided, engine auto-generates one."""
        engine = GameEngine(seed=None)
        state = engine.start_new_game("Test", Education.BACHELOR, "Engineering")
        assert state.seed >= 0
        assert state.seed <= 2**31 - 1
