"""Property-based tests for the persistence layer.

Tests save/load round-trip and leaderboard invariants using Hypothesis.
"""

import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

from corporate_trail.models.events import Education, Pace, WorkLifeBalance
from corporate_trail.models.game_state import GameState, PlayerResources
from corporate_trail.persistence.save_load import save_game, load_game
from corporate_trail.persistence.leaderboard import (
    add_to_leaderboard,
    load_leaderboard,
    save_leaderboard,
)
from corporate_trail.models.constants import LEADERBOARD_MAX_ENTRIES


# =============================================================================
# Strategies for generating random GameStates
# =============================================================================

@st.composite
def player_resources_strategy(draw):
    """Generate random PlayerResources within valid bounds."""
    return PlayerResources(
        morale=draw(st.integers(min_value=0, max_value=100)),
        energy=draw(st.integers(min_value=0, max_value=100)),
        reputation=draw(st.integers(min_value=0, max_value=100)),
        network=draw(st.integers(min_value=0, max_value=10)),
        budget=draw(st.integers(min_value=0, max_value=100)),
    )


@st.composite
def game_state_strategy(draw):
    """Generate a random but valid GameState with all fields populated."""
    resources = draw(player_resources_strategy())
    education = draw(st.sampled_from(list(Education)))
    pace = draw(st.sampled_from(list(Pace)))
    wlb = draw(st.sampled_from(list(WorkLifeBalance)))

    # Generate string lists (event IDs, advice IDs)
    str_list = st.lists(st.text(min_size=1, max_size=20, alphabet=st.characters(
        whitelist_categories=("L", "N"), whitelist_characters="_-"
    )), min_size=0, max_size=5)

    # Generate side quest counts dict
    side_quest_counts = draw(st.dictionaries(
        keys=st.text(min_size=1, max_size=15, alphabet=st.characters(
            whitelist_categories=("L", "N"), whitelist_characters="_"
        )),
        values=st.integers(min_value=0, max_value=10),
        min_size=0,
        max_size=5,
    ))

    return GameState(
        player_name=draw(st.text(min_size=0, max_size=20, alphabet=st.characters(
            whitelist_categories=("L", "N", "Z"), whitelist_characters=" _-"
        ))),
        education=education,
        department=draw(st.text(min_size=0, max_size=20, alphabet=st.characters(
            whitelist_categories=("L", "N"), whitelist_characters=" _-"
        ))),
        resources=resources,
        career_level=draw(st.integers(min_value=1, max_value=5)),
        landmarks_at_level=draw(st.integers(min_value=0, max_value=4)),
        current_landmark_index=draw(st.integers(min_value=0, max_value=20)),
        segments_remaining=draw(st.integers(min_value=0, max_value=10)),
        total_weeks=draw(st.integers(min_value=0, max_value=200)),
        current_pace=pace,
        current_wlb=wlb,
        consecutive_crunch=draw(st.integers(min_value=0, max_value=20)),
        consecutive_all_in=draw(st.integers(min_value=0, max_value=20)),
        consecutive_generous_pto=draw(st.integers(min_value=0, max_value=20)),
        recent_events=draw(str_list),
        event_history=draw(str_list),
        side_quest_counts=side_quest_counts,
        recent_advice_ids=draw(str_list),
        seed=draw(st.integers(min_value=0, max_value=2**31 - 1)),
        game_over=draw(st.booleans()),
        ending_type=draw(st.sampled_from(["", "win", "burnout", "fired", "laid_off", "plateau", "quit"])),
        landmarks_reached=draw(st.integers(min_value=0, max_value=50)),
        events_survived=draw(st.integers(min_value=0, max_value=200)),
        side_quests_completed=draw(st.integers(min_value=0, max_value=50)),
        landmark_challenges_survived=draw(st.integers(min_value=0, max_value=20)),
    )


# =============================================================================
# Property 1: Game state serialization round-trip
# Validates: Requirements 9.1, 9.2, 9.3
# =============================================================================

class TestSaveLoadRoundTrip:
    """**Validates: Requirements 9.1, 9.2, 9.3**"""

    @settings(max_examples=100)
    @given(state=game_state_strategy())
    def test_round_trip_preserves_state(self, state: GameState):
        """For any valid GameState, save_game followed by load_game
        produces an equivalent state."""
        import tempfile as _tf
        tmp_dir = Path(_tf.mkdtemp())
        filepath = tmp_dir / "save.json"
        save_game(state, filepath)
        loaded = load_game(filepath)

        assert loaded is not None

        # Identity
        assert loaded.player_name == state.player_name
        assert loaded.education == state.education
        assert loaded.department == state.department

        # Resources
        assert loaded.resources.morale == state.resources.morale
        assert loaded.resources.energy == state.resources.energy
        assert loaded.resources.reputation == state.resources.reputation
        assert loaded.resources.network == state.resources.network
        assert loaded.resources.budget == state.resources.budget

        # Progression
        assert loaded.career_level == state.career_level
        assert loaded.landmarks_at_level == state.landmarks_at_level
        assert loaded.current_landmark_index == state.current_landmark_index
        assert loaded.segments_remaining == state.segments_remaining
        assert loaded.total_weeks == state.total_weeks

        # Settings
        assert loaded.current_pace == state.current_pace
        assert loaded.current_wlb == state.current_wlb
        assert loaded.consecutive_crunch == state.consecutive_crunch
        assert loaded.consecutive_all_in == state.consecutive_all_in
        assert loaded.consecutive_generous_pto == state.consecutive_generous_pto

        # Event tracking
        assert loaded.recent_events == state.recent_events
        assert loaded.event_history == state.event_history

        # Side quest tracking
        assert loaded.side_quest_counts == state.side_quest_counts

        # Coworker advice tracking
        assert loaded.recent_advice_ids == state.recent_advice_ids

        # Meta
        assert loaded.seed == state.seed
        assert loaded.game_over == state.game_over
        assert loaded.ending_type == state.ending_type

        # Scoring accumulators
        assert loaded.landmarks_reached == state.landmarks_reached
        assert loaded.events_survived == state.events_survived
        assert loaded.side_quests_completed == state.side_quests_completed
        assert loaded.landmark_challenges_survived == state.landmark_challenges_survived

    def test_load_missing_file_returns_none(self, tmp_path: Path):
        """load_game returns None for a file that doesn't exist."""
        filepath = tmp_path / "nonexistent.json"
        assert load_game(filepath) is None

    def test_load_corrupted_file_returns_none(self, tmp_path: Path):
        """load_game returns None for corrupted JSON."""
        filepath = tmp_path / "corrupted.json"
        filepath.write_text("this is not json {{{{")
        assert load_game(filepath) is None

    def test_load_wrong_version_returns_none(self, tmp_path: Path):
        """load_game returns None when version doesn't match."""
        filepath = tmp_path / "wrong_version.json"
        filepath.write_text('{"version": 999, "player_name": "test"}')
        assert load_game(filepath) is None

    def test_load_missing_keys_returns_none(self, tmp_path: Path):
        """load_game returns None when required keys are missing."""
        filepath = tmp_path / "missing_keys.json"
        filepath.write_text('{"version": 1, "player_name": "test"}')
        assert load_game(filepath) is None


# =============================================================================
# Property 15: Leaderboard invariant
# Validates: Requirements 20.12, 20.13
# =============================================================================

class TestLeaderboardInvariant:
    """**Validates: Requirements 20.12, 20.13**"""

    @settings(max_examples=100)
    @given(
        entries=st.lists(
            st.tuples(
                st.text(min_size=1, max_size=15, alphabet=st.characters(
                    whitelist_categories=("L", "N"), whitelist_characters=" "
                )),
                st.integers(min_value=0, max_value=50000),
                st.sampled_from([
                    "C-Suite Legend", "Vice President", "Middle Manager",
                    "Cubicle Dweller", "Coffee Runner", "Unpaid Intern"
                ]),
                st.sampled_from(["high_school", "associate", "bachelor", "master"]),
                st.integers(min_value=10, max_value=80),
            ),
            min_size=1,
            max_size=20,
        )
    )
    def test_leaderboard_max_entries_and_sorted(
        self, entries: list[tuple]
    ):
        """For any sequence of add_to_leaderboard calls, the leaderboard
        contains at most 10 entries, sorted by score descending."""
        import tempfile as _tf
        tmp_dir = Path(_tf.mkdtemp())
        filepath = tmp_dir / "leaderboard.json"

        for player_name, score, rating, education, weeks in entries:
            result = add_to_leaderboard(
                filepath, player_name, score, rating, education, weeks
            )

        # Load final state
        final = load_leaderboard(filepath)

        # Invariant 1: at most LEADERBOARD_MAX_ENTRIES entries
        assert len(final) <= LEADERBOARD_MAX_ENTRIES

        # Invariant 2: sorted by score descending
        scores = [e["score"] for e in final]
        assert scores == sorted(scores, reverse=True)

    def test_empty_leaderboard_for_missing_file(self, tmp_path: Path):
        """load_leaderboard returns empty list for missing file."""
        filepath = tmp_path / "nonexistent.json"
        assert load_leaderboard(filepath) == []

    def test_corrupted_leaderboard_returns_empty(self, tmp_path: Path):
        """load_leaderboard returns empty list for corrupted file."""
        filepath = tmp_path / "corrupted.json"
        filepath.write_text("not json {{{{")
        assert load_leaderboard(filepath) == []

    def test_add_single_entry(self, tmp_path: Path):
        """Adding a single entry creates a leaderboard with one entry."""
        filepath = tmp_path / "leaderboard.json"
        result = add_to_leaderboard(filepath, "Alice", 5000, "VP", "bachelor", 35)
        assert len(result) == 1
        assert result[0]["player_name"] == "Alice"
        assert result[0]["score"] == 5000
