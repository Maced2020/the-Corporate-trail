"""Core game state models for Corporate Trail.

Contains PlayerResources, GameState, and result dataclasses used by the
game engine, event system, progression system, and scoring system.
"""

from dataclasses import dataclass, field
from typing import Optional

from corporate_trail.models.events import (
    Education,
    EventCategory,
    FiredEvent,
    Pace,
    WorkLifeBalance,
)


@dataclass
class PlayerResources:
    """Five core player resources with bounded ranges.

    Morale (0-100): 0 = burnout (game over)
    Energy (0-100): 0 = forced leave
    Reputation (0-100): 0 = fired (game over)
    Network (0-10): contacts
    Budget (0-100): resource units
    """

    morale: int = 100
    energy: int = 100
    reputation: int = 50
    network: int = 3
    budget: int = 60

    def clamp(self) -> None:
        """Enforce min/max bounds on all resources."""
        self.morale = max(0, min(100, self.morale))
        self.energy = max(0, min(100, self.energy))
        self.reputation = max(0, min(100, self.reputation))
        self.network = max(0, min(10, self.network))
        self.budget = max(0, min(100, self.budget))

    def is_thriving(self) -> bool:
        """All resources above 50% of max."""
        return (
            self.morale > 50
            and self.energy > 50
            and self.reputation > 50
            and self.network > 5
            and self.budget > 50
        )


@dataclass
class GameState:
    """Complete player state — persisted to JSON for save/load.

    Organized into sections: identity, resources, progression, settings,
    event tracking, side quest tracking, coworker advice tracking, meta,
    and scoring accumulators.
    """

    # Identity
    player_name: str = ""
    education: Education = Education.BACHELOR
    department: str = ""

    # Resources
    resources: PlayerResources = field(default_factory=PlayerResources)

    # Progression
    career_level: int = 1
    landmarks_at_level: int = 0
    current_landmark_index: int = 0
    segments_remaining: int = 0
    total_weeks: int = 0

    # Settings
    current_pace: Pace = Pace.SUSTAINABLE
    current_wlb: WorkLifeBalance = WorkLifeBalance.STANDARD
    consecutive_crunch: int = 0
    consecutive_all_in: int = 0
    consecutive_generous_pto: int = 0

    # Event tracking
    recent_events: list[str] = field(default_factory=list)
    event_history: list[str] = field(default_factory=list)

    # Side quest tracking
    side_quest_counts: dict[str, int] = field(default_factory=dict)

    # Coworker advice tracking
    recent_advice_ids: list[str] = field(default_factory=list)

    # Meta
    seed: int = 0
    game_over: bool = False
    ending_type: str = ""

    # Scoring accumulators
    landmarks_reached: int = 0
    events_survived: int = 0
    side_quests_completed: int = 0
    landmark_challenges_survived: int = 0


# --- Result Dataclasses ---


@dataclass
class FavorExchange:
    """A take-it-or-leave-it resource trade offered by a coworker.

    Mirrors trade.txt random barter system from the original Oregon Trail.
    """

    coworker_name: str
    coworker_personality: str
    source_resource: str  # What player gives
    target_resource: str  # What player receives
    cost_amount: int      # Units deducted from source
    reward_amount: int    # Units added to target
    narrative: str        # Full dialogue text


@dataclass
class ScoreResult:
    """Output of the scoring pipeline."""

    base_points: int
    education_multiplier: float
    final_score: int
    rating: str


@dataclass
class PromotionResult:
    """Output of promotion evaluation."""

    promoted: bool
    reputation_met: bool
    network_met: bool
    landmarks_met: bool


@dataclass
class SegmentResult:
    """Output of executing one segment of travel."""

    weeks: int
    energy_drain: int
    morale_drain: int
    events: list[FiredEvent] = field(default_factory=list)
    forced_rest: bool = False
    narrative: list[str] = field(default_factory=list)


@dataclass
class LandmarkArrival:
    """Information presented when arriving at a landmark."""

    landmark_name: str
    landmark_type: str
    description: str
    available_actions: list[str] = field(default_factory=list)
    has_challenge: bool = False
    is_final_landmark: bool = False


@dataclass
class ActionResult:
    """Output of executing a landmark action (resupply, side quest, etc.)."""

    action_type: str
    success: bool
    resource_changes: dict[str, int] = field(default_factory=dict)
    time_cost: int = 0
    narrative: str = ""
