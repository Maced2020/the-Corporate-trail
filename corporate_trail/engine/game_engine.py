"""Game engine controller for Corporate Trail.

Central controller that wires all subsystems together — event system,
segment travel, progression, scoring, landmark actions, loss conditions,
and final path evaluation. Mirrors oregon_trail.txt main loop (lines 1000-4095).
"""

import json
import random
from pathlib import Path
from typing import Optional

from corporate_trail.engine.event_system import fire_events, resolve_event
from corporate_trail.engine.final_path import evaluate_internal_promotion, evaluate_jump_ship
from corporate_trail.engine.landmark_actions import (
    accept_favor_exchange,
    execute_challenge_approach,
    execute_resupply,
    execute_side_quest,
    generate_favor_exchange,
    get_coworker_advice,
)
from corporate_trail.engine.loss_conditions import check_loss_conditions
from corporate_trail.engine.progression import (
    apply_promotion,
    evaluate_promotion_criteria,
    get_landmarks_for_level,
    load_landmarks,
)
from corporate_trail.engine.segment import execute_segment
from corporate_trail.models.constants import CAREER_LEVEL_MAX
from corporate_trail.models.events import (
    CorporateEvent,
    Education,
    EventCategory,
    EventChoice,
    Pace,
    WorkLifeBalance,
)
from corporate_trail.models.game_state import (
    ActionResult,
    FavorExchange,
    GameState,
    LandmarkArrival,
    PlayerResources,
    PromotionResult,
    SegmentResult,
)
from corporate_trail.models.landmarks import Landmark


# Number of segments between landmarks
SEGMENTS_BETWEEN_LANDMARKS = 3


class GameEngine:
    """Central controller — manages game flow and state transitions.

    Mirrors oregon_trail.txt lines 1000-4095 (main loop, landmark stops,
    segment travel). Wires all subsystems: event system, segment travel,
    progression, landmark actions, loss conditions, final path.
    """

    def __init__(self, seed: int = None):
        """Initialize the game engine with a seeded RNG and loaded data.

        Args:
            seed: Optional seed for reproducible runs. If None, uses
                  a random seed.
        """
        if seed is None:
            seed = random.randint(0, 2**31 - 1)
        self.seed = seed
        self.rng = random.Random(seed)

        # Load all data files
        self.landmarks = load_landmarks()
        self.event_pool = self._load_event_pool()
        self.advice_pool = self._load_advice_pool()
        self.side_quests_data = self._load_side_quests()

        # Game state (initialized on start_new_game)
        self.state: Optional[GameState] = None

    def _load_event_pool(self) -> list[CorporateEvent]:
        """Load event definitions from JSON data files."""
        data_dir = Path(__file__).resolve().parent.parent / "data"
        events: list[CorporateEvent] = []

        for filename in ["events_shared.json", "events_corporate.json"]:
            filepath = data_dir / filename
            if filepath.exists():
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # Handle both formats: flat list or {"events": [...]}
                if isinstance(data, dict):
                    entries = data.get("events", [])
                else:
                    entries = data
                for entry in entries:
                    choices = []
                    for choice_data in entry.get("choices", []):
                        choices.append(
                            EventChoice(
                                description=choice_data["description"],
                                primary_outcome=choice_data.get("primary_outcome", {}),
                                secondary_outcome=choice_data.get("secondary_outcome", {}),
                                requires_budget=choice_data.get("requires_budget"),
                                requires_education=choice_data.get("requires_education"),
                                requires_reputation=choice_data.get("requires_reputation"),
                                primary_narrative=choice_data.get("primary_narrative", ""),
                                secondary_narrative=choice_data.get("secondary_narrative", ""),
                            )
                        )
                    events.append(
                        CorporateEvent(
                            id=entry["id"],
                            name=entry["name"],
                            category=EventCategory(entry["category"]),
                            description=entry["description"],
                            choices=choices,
                            difficulty_level=entry.get("difficulty_level", 1),
                            scene_key=entry.get("scene_key", ""),
                        )
                    )

        return events

    def _load_advice_pool(self) -> list[dict]:
        """Load coworker advice entries from JSON data file."""
        data_dir = Path(__file__).resolve().parent.parent / "data"
        filepath = data_dir / "coworker_advice.json"
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def _load_side_quests(self) -> list[dict]:
        """Load side quest definitions from JSON data file."""
        data_dir = Path(__file__).resolve().parent.parent / "data"
        filepath = data_dir / "side_quests.json"
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def start_new_game(self, name: str, education: Education, department: str) -> GameState:
        """Initialize game state from player choices.

        Sets education-specific starting stats:
          - High School: Rep=30, Network=1, Budget=40, Energy bonus +15
          - Associate: Rep=40, Network=2, Budget=50
          - Bachelor: Rep=50, Network=3, Budget=60
          - Master: Career Level 2, Rep=60, Network=4, Budget=40
          All start with Morale=100, Energy=100 (before education modifiers)

        Args:
            name: Player character name.
            education: Selected education level.
            department: Selected starting department.

        Returns:
            The initialized GameState.
        """
        # Base resources: Morale=100, Energy=100
        morale = 100
        energy = 100
        career_level = 1

        if education == Education.HIGH_SCHOOL:
            reputation = 30
            network = 1
            budget = 40
            energy += 15  # Energy bonus for hustle and grit
        elif education == Education.ASSOCIATE:
            reputation = 40
            network = 2
            budget = 50
        elif education == Education.BACHELOR:
            reputation = 50
            network = 3
            budget = 60
        elif education == Education.MASTER:
            career_level = 2
            reputation = 60
            network = 4
            budget = 40
        else:
            # Default to Bachelor stats
            reputation = 50
            network = 3
            budget = 60

        resources = PlayerResources(
            morale=morale,
            energy=energy,
            reputation=reputation,
            network=network,
            budget=budget,
        )
        resources.clamp()

        # Set segments_remaining based on first landmark at the starting level
        segments_remaining = SEGMENTS_BETWEEN_LANDMARKS

        self.state = GameState(
            player_name=name,
            education=education,
            department=department,
            resources=resources,
            career_level=career_level,
            segments_remaining=segments_remaining,
            seed=self.seed,
        )

        return self.state

    def begin_segment(self, pace: Pace, wlb: WorkLifeBalance) -> SegmentResult:
        """Execute one segment of travel.

        Calls execute_segment with the event_system fire function,
        updates recent_events with fired event IDs, increments
        events_survived counter, and checks loss conditions after segment.

        Args:
            pace: Player-selected work intensity.
            wlb: Player-selected work-life balance.

        Returns:
            SegmentResult with segment details.
        """
        result = execute_segment(
            state=self.state,
            pace=pace,
            wlb=wlb,
            event_system_fire_fn=fire_events,
            rng=self.rng,
            event_pool=self.event_pool,
        )

        # Update recent_events with fired event IDs
        for fired_event in result.events:
            self.state.recent_events.append(fired_event.event.id)
            self.state.event_history.append(fired_event.event.id)

        # Increment events_survived counter
        self.state.events_survived += len(result.events)

        # Check loss conditions after segment
        loss = check_loss_conditions(self.state)
        if loss is not None:
            self.state.game_over = True
            self.state.ending_type = loss

        return result

    def arrive_at_landmark(self) -> LandmarkArrival:
        """Process landmark arrival.

        Gets current landmark from progression data, increments
        landmarks_at_level and landmarks_reached, determines available
        actions, checks for challenges, and checks if it's the final
        landmark of the level.

        Returns:
            LandmarkArrival with landmark details and available actions.
        """
        # Get landmarks for current career level
        level_landmarks = get_landmarks_for_level(
            self.state.career_level, self.landmarks
        )

        # Get the current landmark based on landmarks_at_level
        landmark_index = self.state.landmarks_at_level
        if landmark_index >= len(level_landmarks):
            landmark_index = len(level_landmarks) - 1

        landmark = level_landmarks[landmark_index]

        # Increment counters
        self.state.landmarks_at_level += 1
        self.state.landmarks_reached += 1
        self.state.current_landmark_index += 1

        # Reset segments_remaining for next leg
        self.state.segments_remaining = SEGMENTS_BETWEEN_LANDMARKS

        # Determine available actions
        available_actions = ["resupply", "side_quest", "favor_exchange", "coworker_advice", "continue"]
        if landmark.has_challenge:
            available_actions.append("landmark_challenge")

        # Check if it's the final landmark of the level (4 landmarks per level)
        is_final = self.state.landmarks_at_level >= len(level_landmarks)

        return LandmarkArrival(
            landmark_name=landmark.name,
            landmark_type=landmark.landmark_type,
            description=landmark.description,
            available_actions=available_actions,
            has_challenge=landmark.has_challenge,
            is_final_landmark=is_final,
        )

    def execute_landmark_action(self, action_type: str, **kwargs) -> ActionResult:
        """Route a landmark action to the appropriate subsystem.

        Supported action_types:
          - "resupply": calls execute_resupply(state, action=kwargs["action"])
          - "side_quest": calls execute_side_quest(state, quest_id, side_quests_data)
          - "favor_exchange": calls accept_favor_exchange(state, exchange)
          - "coworker_advice": calls get_coworker_advice and returns result
          - "landmark_challenge": calls execute_challenge_approach(state, approach, rng)

        Args:
            action_type: The type of action to execute.
            **kwargs: Additional parameters for the action.

        Returns:
            ActionResult with action details.
        """
        if action_type == "resupply":
            action = kwargs.get("action", "skip")
            return execute_resupply(self.state, action)

        elif action_type == "side_quest":
            quest_id = kwargs.get("quest_id", "")
            return execute_side_quest(self.state, quest_id, self.side_quests_data)

        elif action_type == "favor_exchange":
            exchange = kwargs.get("exchange")
            if exchange is None:
                return ActionResult(
                    action_type="favor_exchange",
                    success=False,
                    narrative="No exchange offer available.",
                )
            return accept_favor_exchange(self.state, exchange)

        elif action_type == "coworker_advice":
            advice = get_coworker_advice(self.state, self.advice_pool, self.rng)
            if advice is None:
                return ActionResult(
                    action_type="coworker_advice",
                    success=False,
                    narrative="No coworker advice available at this time.",
                )
            return ActionResult(
                action_type="coworker_advice",
                success=True,
                narrative=f"{advice.get('coworker_name', 'A coworker')} says: "
                          f"'{advice.get('dialogue', '')}'",
            )

        elif action_type == "landmark_challenge":
            approach = kwargs.get("approach", {})
            return execute_challenge_approach(self.state, approach, self.rng)

        else:
            return ActionResult(
                action_type=action_type,
                success=False,
                narrative=f"Unknown action type: {action_type}",
            )

    def evaluate_promotion(self) -> PromotionResult:
        """Evaluate promotion criteria at the end of a level.

        If promoted and career_level == 4, this is the final path
        decision point. If promoted normally, calls apply_promotion.

        Returns:
            PromotionResult indicating whether promotion is granted.
        """
        result = evaluate_promotion_criteria(self.state)

        if result.promoted:
            # If at level 4 promoting to 5, this is the final path decision
            if self.state.career_level == 4:
                # Don't apply promotion yet — wait for final path choice
                pass
            else:
                apply_promotion(self.state)

        return result

    def check_win_condition(self) -> bool:
        """Check if the player has won the game.

        Returns:
            True if career_level >= 5 (Executive).
        """
        return self.state.career_level >= CAREER_LEVEL_MAX

    def get_favor_exchange(self) -> Optional[FavorExchange]:
        """Generate a favor exchange offer at a landmark.

        Returns:
            FavorExchange if an offer is generated, None otherwise.
        """
        return generate_favor_exchange(self.state, self.rng)

    def get_coworker_advice(self) -> Optional[dict]:
        """Get a random coworker advice entry.

        Returns:
            Advice dict with coworker_name and dialogue, or None.
        """
        return get_coworker_advice(self.state, self.advice_pool, self.rng)

    def evaluate_final_path(self, choice: str) -> tuple[bool, str]:
        """Evaluate the final path choice.

        Args:
            choice: Either "internal" or "jump_ship".

        Returns:
            Tuple of (success, ending_type):
              - "internal" success -> (True, "promoted_internally")
              - "internal" failure -> (False, "passed_over")
              - "jump_ship" success -> (True, "jumped_ship")
              - "jump_ship" failure -> (False, "left_without_safety_net")
        """
        if choice == "internal":
            success = evaluate_internal_promotion(self.state)
            if success:
                apply_promotion(self.state)
                self.state.ending_type = "promoted_internally"
                return (True, "promoted_internally")
            else:
                self.state.ending_type = "passed_over"
                return (False, "passed_over")

        elif choice == "jump_ship":
            success = evaluate_jump_ship(self.state, self.rng)
            if success:
                apply_promotion(self.state)
                self.state.ending_type = "jumped_ship"
                return (True, "jumped_ship")
            else:
                self.state.game_over = True
                self.state.ending_type = "left_without_safety_net"
                return (False, "left_without_safety_net")

        else:
            return (False, "invalid_choice")
