"""Integration tests for full game flow — exercises GameEngine headlessly.

Tests complete gameplay scenarios including segment travel, landmark arrivals,
promotions, save/load, win/loss conditions, favor exchange, side quests,
and final path evaluation.
"""

import tempfile
from pathlib import Path

import pytest

from corporate_trail.engine.game_engine import GameEngine, SEGMENTS_BETWEEN_LANDMARKS
from corporate_trail.models.constants import (
    CAREER_LEVEL_MAX,
    CAREER_PLATEAU_WEEKS,
    INTERNAL_PROMOTION_BUDGET_THRESHOLD,
    INTERNAL_PROMOTION_NETWORK_THRESHOLD,
    INTERNAL_PROMOTION_REP_THRESHOLD,
)
from corporate_trail.models.events import Education, Pace, WorkLifeBalance
from corporate_trail.persistence.save_load import load_game, save_game


class TestCompleteSegmentLandmarkPromotionCycle:
    """Test a full cycle: segments -> landmark arrival -> resupply."""

    def test_complete_segment_landmark_promotion_cycle(self):
        """Execute 3 segments, arrive at landmark, resupply, verify state transitions."""
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Alex", Education.BACHELOR, "Engineering")

        initial_weeks = state.total_weeks
        initial_segments = state.segments_remaining

        assert initial_segments == SEGMENTS_BETWEEN_LANDMARKS
        assert state.career_level == 1
        assert state.landmarks_reached == 0

        # Execute 3 segments (segments_remaining should decrement each time)
        for i in range(3):
            result = engine.begin_segment(Pace.SUSTAINABLE, WorkLifeBalance.STANDARD)
            assert result.weeks > 0

        # After 3 segments, weeks should have advanced
        assert state.total_weeks > initial_weeks
        # Segments remaining should have decremented by 3
        assert state.segments_remaining == initial_segments - 3

        # Arrive at landmark
        arrival = engine.arrive_at_landmark()
        assert arrival.landmark_name != ""
        assert state.landmarks_reached == 1
        assert state.landmarks_at_level == 1
        # Segments remaining should reset for next leg
        assert state.segments_remaining == SEGMENTS_BETWEEN_LANDMARKS

        # Execute resupply action
        action_result = engine.execute_landmark_action("resupply", action="pto")
        assert action_result.success is True
        assert action_result.action_type == "resupply_pto"


class TestSaveAndResume:
    """Test save/load produces identical state."""

    def test_save_and_resume_produces_identical_state(self):
        """Play a few segments, save, load, verify all fields match."""
        engine = GameEngine(seed=99)
        state = engine.start_new_game("Jordan", Education.ASSOCIATE, "Marketing")

        # Play a few segments to mutate state
        engine.begin_segment(Pace.HUSTLE, WorkLifeBalance.ALL_IN)
        engine.begin_segment(Pace.SUSTAINABLE, WorkLifeBalance.STANDARD)

        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
            tmp_path = Path(tmp.name)

        try:
            save_game(state, tmp_path)
            loaded_state = load_game(tmp_path)

            assert loaded_state is not None

            # Verify all critical fields match
            assert loaded_state.player_name == state.player_name
            assert loaded_state.education == state.education
            assert loaded_state.department == state.department
            assert loaded_state.career_level == state.career_level
            assert loaded_state.total_weeks == state.total_weeks
            assert loaded_state.segments_remaining == state.segments_remaining
            assert loaded_state.landmarks_at_level == state.landmarks_at_level
            assert loaded_state.landmarks_reached == state.landmarks_reached
            assert loaded_state.events_survived == state.events_survived
            assert loaded_state.seed == state.seed
            assert loaded_state.game_over == state.game_over
            assert loaded_state.ending_type == state.ending_type

            # Verify resources
            assert loaded_state.resources.morale == state.resources.morale
            assert loaded_state.resources.energy == state.resources.energy
            assert loaded_state.resources.reputation == state.resources.reputation
            assert loaded_state.resources.network == state.resources.network
            assert loaded_state.resources.budget == state.resources.budget

            # Verify event tracking
            assert loaded_state.recent_events == state.recent_events
            assert loaded_state.event_history == state.event_history

            # Verify consecutive counters
            assert loaded_state.consecutive_crunch == state.consecutive_crunch
            assert loaded_state.consecutive_all_in == state.consecutive_all_in
        finally:
            tmp_path.unlink(missing_ok=True)


class TestWinPath:
    """Test that win condition triggers at level 5."""

    def test_win_path_through_all_levels(self):
        """Manipulate state to reach level 5 and verify win condition."""
        engine = GameEngine(seed=123)
        state = engine.start_new_game("Casey", Education.BACHELOR, "Engineering")

        # Manipulate state to simulate high stats needed for promotion
        state.resources.reputation = 80
        state.resources.network = 8
        state.resources.budget = 70

        # Fast-forward through levels 1-4 by directly setting career_level
        # and verifying win condition triggers at level 5
        for level in range(1, 5):
            state.career_level = level
            assert not engine.check_win_condition()

        # Set to level 5 (executive)
        state.career_level = CAREER_LEVEL_MAX
        assert engine.check_win_condition()


class TestLossConditionBurnout:
    """Test burnout loss condition."""

    def test_loss_condition_burnout(self):
        """Drain morale to 0, verify game_over and ending_type='burnout'."""
        engine = GameEngine(seed=55)
        state = engine.start_new_game("Pat", Education.BACHELOR, "Sales")

        # Drain morale to 0
        state.resources.morale = 0

        # Call begin_segment — loss check should fire
        engine.begin_segment(Pace.SUSTAINABLE, WorkLifeBalance.STANDARD)

        assert state.game_over is True
        assert state.ending_type == "burnout"


class TestLossConditionCareerPlateau:
    """Test career plateau loss condition."""

    def test_loss_condition_career_plateau(self):
        """Set total_weeks to 80 with career_level < 5, verify game_over."""
        engine = GameEngine(seed=77)
        state = engine.start_new_game("Sam", Education.BACHELOR, "Engineering")

        # Set state to trigger career plateau: 80+ weeks at level < 5
        state.total_weeks = CAREER_PLATEAU_WEEKS
        state.career_level = 2

        # Call begin_segment — loss check should detect plateau
        engine.begin_segment(Pace.SUSTAINABLE, WorkLifeBalance.STANDARD)

        assert state.game_over is True
        assert state.ending_type == "career_plateau"


class TestFavorExchangeGeneration:
    """Test favor exchange generation with known seed."""

    def test_favor_exchange_generation(self):
        """Generate favor exchange, verify source != target and amounts > 0."""
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Taylor", Education.BACHELOR, "Engineering")

        # Ensure high network for high offer probability
        state.resources.network = 8

        exchange = engine.get_favor_exchange()

        # With high network and seed 42, should generate an exchange
        assert exchange is not None
        assert exchange.source_resource != exchange.target_resource
        assert exchange.cost_amount > 0
        assert exchange.reward_amount > 0
        assert exchange.coworker_name != ""
        assert exchange.narrative != ""


class TestSideQuestExecution:
    """Test side quest execution via game engine."""

    def test_side_quest_execution(self):
        """Execute a side quest, verify resources change and counter increments."""
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Morgan", Education.BACHELOR, "Engineering")

        initial_reputation = state.resources.reputation
        initial_side_quests = state.side_quests_completed

        # Execute the "blog_post" quest: costs nothing, rewards +10 rep
        result = engine.execute_landmark_action("side_quest", quest_id="blog_post")

        assert result.success is True
        assert result.action_type == "side_quest"
        assert state.resources.reputation == initial_reputation + 10
        assert state.side_quests_completed == initial_side_quests + 1
        assert state.side_quest_counts.get("blog_post") == 1


class TestFinalPathInternalSuccess:
    """Test internal promotion final path success."""

    def test_final_path_internal_success(self):
        """Set state to meet internal criteria, verify success."""
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Drew", Education.BACHELOR, "Engineering")

        # Set state to meet internal promotion criteria:
        # rep > 70, network >= 5, budget > 40
        state.resources.reputation = INTERNAL_PROMOTION_REP_THRESHOLD + 10  # 80
        state.resources.network = INTERNAL_PROMOTION_NETWORK_THRESHOLD + 2  # 7
        state.resources.budget = INTERNAL_PROMOTION_BUDGET_THRESHOLD + 10   # 50
        state.career_level = 4  # Must be at level 4 for final path

        success, ending_type = engine.evaluate_final_path("internal")

        assert success is True
        assert ending_type == "promoted_internally"
        assert state.ending_type == "promoted_internally"
        # Career level should advance to 5
        assert state.career_level == 5


class TestFinalPathJumpShip:
    """Test jump_ship final path with known seed for determinism."""

    def test_final_path_jump_ship(self):
        """Set state with high network/rep, use known seed, verify deterministic result."""
        engine = GameEngine(seed=42)
        state = engine.start_new_game("Riley", Education.BACHELOR, "Engineering")

        # Set high stats to maximize jump ship probability
        state.resources.network = 10
        state.resources.reputation = 100
        state.career_level = 4

        # With seed 42 and max stats, the probability is capped at 0.80
        # The RNG roll is deterministic — test that result is consistent
        success, ending_type = engine.evaluate_final_path("jump_ship")

        # The result is deterministic with the seed — just verify it's one
        # of the valid outcomes
        assert ending_type in ("jumped_ship", "left_without_safety_net")
        if success:
            assert ending_type == "jumped_ship"
            assert state.career_level == 5
        else:
            assert ending_type == "left_without_safety_net"
            assert state.game_over is True

        # Run again with same seed to verify determinism
        engine2 = GameEngine(seed=42)
        state2 = engine2.start_new_game("Riley", Education.BACHELOR, "Engineering")
        state2.resources.network = 10
        state2.resources.reputation = 100
        state2.career_level = 4

        success2, ending_type2 = engine2.evaluate_final_path("jump_ship")

        assert success2 == success
        assert ending_type2 == ending_type
