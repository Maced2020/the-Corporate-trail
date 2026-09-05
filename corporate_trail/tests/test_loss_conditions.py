"""Tests for loss condition detection."""

import pytest

from corporate_trail.engine.loss_conditions import (
    check_loss_conditions,
    should_offer_quit,
)
from corporate_trail.models.constants import CAREER_PLATEAU_WEEKS
from corporate_trail.models.game_state import GameState, PlayerResources


class TestCheckLossConditions:
    """Tests for check_loss_conditions function."""

    def test_no_loss_condition_healthy_state(self):
        """No loss when all resources are healthy."""
        state = GameState(
            resources=PlayerResources(morale=80, energy=70, reputation=60, network=5, budget=50),
            career_level=2,
            total_weeks=20,
        )
        assert check_loss_conditions(state) is None

    def test_burnout_when_morale_zero(self):
        """Requirement 6.2: morale == 0 triggers burnout."""
        state = GameState(
            resources=PlayerResources(morale=0, reputation=50, network=5),
        )
        assert check_loss_conditions(state) == "burnout"

    def test_fired_when_reputation_zero(self):
        """Requirement 6.3: reputation == 0 triggers fired."""
        state = GameState(
            resources=PlayerResources(morale=50, reputation=0, network=5),
        )
        assert check_loss_conditions(state) == "fired"

    def test_burnout_priority_over_fired(self):
        """Burnout checked before fired when both at zero."""
        state = GameState(
            resources=PlayerResources(morale=0, reputation=0, network=5),
        )
        assert check_loss_conditions(state) == "burnout"

    def test_laid_off_when_layoff_active_and_low_combined(self):
        """Requirement 6.4: layoff event + combined < 50 triggers laid off."""
        state = GameState(
            resources=PlayerResources(morale=50, reputation=20, network=5, budget=50),
        )
        # network(5) + reputation(20) = 25 < 50
        assert check_loss_conditions(state, layoff_event_active=True) == "laid_off"

    def test_no_laid_off_when_combined_at_threshold(self):
        """Not laid off when combined equals threshold (not strictly less)."""
        state = GameState(
            resources=PlayerResources(morale=50, reputation=45, network=5, budget=50),
        )
        # network(5) + reputation(45) = 50, not < 50
        assert check_loss_conditions(state, layoff_event_active=True) is None

    def test_no_laid_off_without_layoff_event(self):
        """No layoff loss without active layoff event even with low stats."""
        state = GameState(
            resources=PlayerResources(morale=50, reputation=10, network=2, budget=50),
        )
        # network(2) + reputation(10) = 12 < 50, but no layoff event
        assert check_loss_conditions(state, layoff_event_active=False) is None

    def test_career_plateau_when_over_weeks_and_below_max_level(self):
        """Requirement 6.5: reaching the plateau week limit without level 5 triggers plateau."""
        state = GameState(
            resources=PlayerResources(morale=50, reputation=50, network=5, budget=50),
            career_level=4,
            total_weeks=CAREER_PLATEAU_WEEKS,
        )
        assert check_loss_conditions(state) == "career_plateau"

    def test_no_career_plateau_at_max_level(self):
        """No plateau if already at level 5 regardless of weeks."""
        state = GameState(
            resources=PlayerResources(morale=50, reputation=50, network=5, budget=50),
            career_level=5,
            total_weeks=CAREER_PLATEAU_WEEKS + 20,
        )
        assert check_loss_conditions(state) is None

    def test_no_career_plateau_under_limit(self):
        """No plateau if under the plateau week limit even at low level."""
        state = GameState(
            resources=PlayerResources(morale=50, reputation=50, network=5, budget=50),
            career_level=1,
            total_weeks=CAREER_PLATEAU_WEEKS - 1,
        )
        assert check_loss_conditions(state) is None

    def test_priority_burnout_over_laid_off(self):
        """Burnout takes priority over laid off."""
        state = GameState(
            resources=PlayerResources(morale=0, reputation=10, network=2),
        )
        assert check_loss_conditions(state, layoff_event_active=True) == "burnout"

    def test_priority_fired_over_laid_off(self):
        """Fired takes priority over laid off."""
        state = GameState(
            resources=PlayerResources(morale=50, reputation=0, network=2),
        )
        assert check_loss_conditions(state, layoff_event_active=True) == "fired"


class TestShouldOfferQuit:
    """Tests for should_offer_quit function."""

    def test_offer_quit_when_morale_below_threshold(self):
        """Requirement 6.7: morale below 20 and above 0 shows quit option."""
        state = GameState(
            resources=PlayerResources(morale=15),
        )
        assert should_offer_quit(state) is True

    def test_no_quit_at_morale_zero(self):
        """Don't offer quit at zero — burnout handles that."""
        state = GameState(
            resources=PlayerResources(morale=0),
        )
        assert should_offer_quit(state) is False

    def test_no_quit_at_threshold(self):
        """Morale at exactly 20 does not trigger quit (must be < 20)."""
        state = GameState(
            resources=PlayerResources(morale=20),
        )
        assert should_offer_quit(state) is False

    def test_no_quit_above_threshold(self):
        """Morale above threshold does not trigger quit."""
        state = GameState(
            resources=PlayerResources(morale=50),
        )
        assert should_offer_quit(state) is False

    def test_offer_quit_at_morale_one(self):
        """Morale at 1 should still offer quit (above 0, below 20)."""
        state = GameState(
            resources=PlayerResources(morale=1),
        )
        assert should_offer_quit(state) is True

    def test_offer_quit_at_morale_nineteen(self):
        """Morale at 19 should offer quit (just below threshold)."""
        state = GameState(
            resources=PlayerResources(morale=19),
        )
        assert should_offer_quit(state) is True
