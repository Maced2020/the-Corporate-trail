# Design Document: Corporate Trail

## Overview

Corporate Trail is a Python/pygame strategy game that re-skins the 1985 Apple II Oregon Trail for the modern corporate world. The player navigates a career from Junior Employee to Executive, managing five resources (Morale, Energy, Reputation, Network, Budget) across landmark-driven progression with randomized corporate events.

The architecture mirrors the original Oregon Trail's structure — a main game loop that iterates through segments between landmarks, fires independent probability checks per hazard category, and presents the player with choices at each stop — but refactored into clean, testable Python modules suitable for later iOS porting.

### Design Goals

- **Faithful mechanics translation**: Probability-based event firing, landmark stops with multiple activities, pace/rations duality, river-crossing-style challenges, trade system, hunting mini-game equivalent, talk system
- **Clean separation of concerns**: Game logic decoupled from rendering, enabling future iOS port
- **Testability**: Pure functions for scoring, event probability, promotion evaluation — all property-testable
- **Retro aesthetic**: Pixel art top panel + text bottom panel in a single pygame window

### Oregon Trail Source Code Mapping

| Oregon Trail Module | Corporate Trail Equivalent |
|---|---|
| `oregon_trail.txt` (main loop, line 3000-3499) | `game_engine.py` — segment iteration, daily tick |
| `RE()` array (hazard probabilities, line 3060) | `event_system.py` — category fire probabilities |
| `river.txt` (crossing choices) | `landmark_challenge.py` — multi-option high-stakes encounters |
| `trade.txt` (random barter) | `favor_exchange.py` — resource swap at landmarks |
| `hunt.txt` (mini-game) | `side_quest.py` — optional time-spending activities |
| `talk.txt` (NPC dialogue) | `coworker_advice.py` — contextual hints at landmarks |
| `pace.txt` (travel speed) | Pace setting in `segment.py` |
| `ration.txt` (food consumption) | Work-Life Balance setting in `segment.py` |
| `management.txt` (high scores) | `scoring.py` + `leaderboard.py` |

## Architecture

### High-Level Architecture Diagram

```mermaid
graph TB
    subgraph Presentation Layer
        GW[GameWindow - pygame]
        SS[SceneSystem]
        TR[TextRenderer]
    end

    subgraph Game Logic Layer
        GE[GameEngine]
        ES[EventSystem]
        PS[ProgressionSystem]
        SC[ScoringSystem]
    end

    subgraph Data Layer
        GM[GameState Model]
        ED[EventData]
        LD[LandmarkData]
        PER[Persistence - JSON]
    end

    GW --> GE
    GW --> SS
    GW --> TR
    GE --> ES
    GE --> PS
    GE --> SC
    GE --> GM
    ES --> ED
    PS --> LD
    PER --> GM
```

### Module Dependency Flow

```mermaid
flowchart LR
    main.py --> GameWindow
    main.py --> GameEngine
    GameEngine --> EventSystem
    GameEngine --> ProgressionSystem
    GameEngine --> ScoringSystem
    GameEngine --> Persistence
    GameWindow --> SceneSystem
    GameWindow --> TextRenderer
    EventSystem --> EventData
    ProgressionSystem --> LandmarkData
```

### Key Architectural Decisions

1. **Logic/Rendering Split**: All game logic operates on pure data structures. The `GameEngine` returns state deltas and text output; `GameWindow` renders them. This enables headless testing and future iOS port.
2. **Event-Driven Communication**: The game engine emits `GameEvent` objects (not pygame events) that the renderer consumes. This decouples timing from display.
3. **Stateless Probability Functions**: Event probability calculations are pure functions of game state — no hidden mutable state. Directly testable.
4. **JSON Persistence**: Single-file save/load using dataclass serialization. Leaderboard in a separate JSON file.

## Components and Interfaces

### Project Structure

```
corporate_trail/
├── main.py                  # Entry point, pygame init, main menu
├── engine/
│   ├── __init__.py
│   ├── game_engine.py       # Core game loop controller
│   ├── event_system.py      # Event probability, selection, resolution
│   ├── progression.py       # Landmark advancement, promotion evaluation
│   ├── scoring.py           # Score calculation, rating assignment
│   ├── segment.py           # Segment travel logic (pace, WLB, time)
│   ├── landmark_actions.py  # Resupply, side quests, favor exchange, advice
│   └── final_path.py        # Endgame branching (Internal vs Jump Ship)
├── models/
│   ├── __init__.py
│   ├── game_state.py        # Player state, career track, settings
│   ├── events.py            # Event definitions, category enums
│   ├── landmarks.py         # Landmark definitions per level
│   └── constants.py         # Tuning values, thresholds, multipliers
├── rendering/
│   ├── __init__.py
│   ├── game_window.py       # Pygame window management, layout
│   ├── scene_system.py      # Pixel art scene loading and display
│   ├── text_renderer.py     # Retro text rendering, bordered boxes
│   └── input_handler.py     # Keyboard input validation
├── data/
│   ├── events_shared.json   # Shared event pool (15+ events)
│   ├── events_corporate.json # Corporate events (10+ additional)
│   ├── landmarks.json       # Landmark sequences per level
│   ├── coworker_advice.json # 30+ dialogue entries
│   └── side_quests.json     # Side quest definitions
├── persistence/
│   ├── __init__.py
│   ├── save_load.py         # Game state serialization/deserialization
│   └── leaderboard.py       # Top-10 leaderboard management
├── assets/
│   ├── scenes/              # Pixel art PNG files
│   │   ├── segment/         # Travel scenes
│   │   ├── landmark/        # Landmark scenes
│   │   ├── event/           # Event context scenes
│   │   └── fallback.png     # Default scene
│   └── fonts/               # Pixel/bitmap fonts
└── tests/
    ├── __init__.py
    ├── test_event_system.py
    ├── test_scoring.py
    ├── test_progression.py
    ├── test_segment.py
    ├── test_persistence.py
    └── test_landmark_actions.py
```

### Core Class Interfaces

#### GameEngine

```python
class GameEngine:
    """Central controller — manages game flow and state transitions.
    
    Mirrors oregon_trail.txt lines 1000-4095 (main loop, landmark stops,
    segment travel). Unlike the original's GOTO-based flow, uses a state
    machine pattern.
    """
    
    def __init__(self, state: GameState, rng: random.Random):
        ...
    
    def start_new_game(self, name: str, education: Education, 
                       department: str) -> GameState:
        """Initialize game state from player choices."""
        ...
    
    def begin_segment(self, pace: Pace, wlb: WorkLifeBalance) -> SegmentResult:
        """Execute one segment of travel. Returns events fired and state delta."""
        ...
    
    def arrive_at_landmark(self) -> LandmarkArrival:
        """Process landmark arrival — stats display, available actions."""
        ...
    
    def execute_landmark_action(self, action: LandmarkAction) -> ActionResult:
        """Resupply, side quest, favor exchange, coworker advice, or continue."""
        ...
    
    def evaluate_promotion(self) -> PromotionResult:
        """Check promotion criteria at final landmark of a level."""
        ...
    
    def check_loss_conditions(self) -> Optional[LossCondition]:
        """Check all loss conditions after any state change."""
        ...
    
    def get_save_data(self) -> dict:
        """Serialize current state for persistence."""
        ...
```

#### EventSystem

```python
class EventSystem:
    """Probability-based event firing — mirrors RE() array in oregon_trail.txt.
    
    The original fires hazards at lines 3160-3190 by iterating RE(0..14)
    and checking RND(1) < RE(L8). We replicate this with six categories
    instead of fifteen hazard slots.
    """
    
    def __init__(self, event_pools: EventPools, rng: random.Random):
        ...
    
    def calculate_fire_probabilities(self, state: GameState, 
                                      pace: Pace) -> dict[EventCategory, float]:
        """Pure function: state -> probability per category.
        
        Applies: base * pace_multiplier + state_modifiers, capped at 0.8.
        """
        ...
    
    def fire_events(self, state: GameState, pace: Pace) -> list[FiredEvent]:
        """Roll independent checks per category. Return events that fired."""
        ...
    
    def select_event(self, category: EventCategory, state: GameState,
                     recent_history: list[str]) -> CorporateEvent:
        """Pick event from pool, avoiding repeats within 3 segments."""
        ...
    
    def resolve_event(self, event: CorporateEvent, 
                      choice_index: int, rng: random.Random) -> EventOutcome:
        """Apply choice with 70/30 primary/secondary outcome split."""
        ...
```

#### ProgressionSystem

```python
class ProgressionSystem:
    """Landmark-driven career progression and promotion evaluation."""
    
    def get_landmarks_for_level(self, level: int) -> list[Landmark]:
        """Return ordered landmark sequence for a career level."""
        ...
    
    def evaluate_promotion_criteria(self, state: GameState) -> PromotionResult:
        """Pure function: check if player meets promotion thresholds.
        
        Criteria: Rep > 60, Network >= 3, 3+ landmarks at level
        """
        ...
    
    def get_final_path_options(self, state: GameState) -> FinalPathChoice:
        """Calculate success probabilities for Internal vs Jump Ship."""
        ...
```

#### ScoringSystem

```python
class ScoringSystem:
    """Score calculation — mirrors management.txt high score logic."""
    
    @staticmethod
    def calculate_base_points(state: GameState) -> int:
        """Sum resource points + milestone bonuses + speed bonus."""
        ...
    
    @staticmethod
    def apply_multipliers(base: int, education: Education) -> int:
        """Apply education difficulty multiplier."""
        ...
    
    @staticmethod
    def assign_rating(score: int) -> str:
        """Map score to Corporate_Rating title."""
        ...
    
    @staticmethod
    def calculate_final_score(state: GameState) -> ScoreResult:
        """Full pipeline: base -> multiplier -> rating."""
        ...
```

#### GameWindow (Rendering)

```python
class GameWindow:
    """Pygame window — hybrid pixel art + text layout.
    
    Layout: Top 40% = pixel art scene, Bottom 60% = text gameplay.
    Mirrors the Apple II Oregon Trail split-screen aesthetic.
    """
    
    def __init__(self, width: int = 800, height: int = 600):
        ...
    
    def render_scene(self, scene_key: str) -> None:
        """Display pixel art in top panel."""
        ...
    
    def render_text_area(self, text_blocks: list[TextBlock]) -> None:
        """Render text content in bottom panel with retro font."""
        ...
    
    def render_status_bar(self, state: GameState) -> None:
        """Show name, level, week, landmark, resources."""
        ...
    
    def present_choices(self, options: list[str]) -> None:
        """Display numbered choices, wait for valid keyboard input."""
        ...
    
    def get_valid_input(self, valid_keys: set[str]) -> str:
        """Block until player presses a valid key. Re-prompt on invalid."""
        ...
    
    def render_stat_change(self, changes: dict[str, int]) -> None:
        """Show +/- indicators for resource changes."""
        ...
```

## Data Models

### GameState (Core Player State)

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import random

class Education(Enum):
    HIGH_SCHOOL = "high_school"
    ASSOCIATE = "associate"
    BACHELOR = "bachelor"
    MASTER = "master"

class Pace(Enum):
    SUSTAINABLE = "sustainable"
    HUSTLE = "hustle"
    CRUNCH = "crunch"

class WorkLifeBalance(Enum):
    GENEROUS_PTO = "generous_pto"
    STANDARD = "standard"
    ALL_IN = "all_in"

class EventCategory(Enum):
    LEADERSHIP = "leadership"
    SOCIAL = "social"
    PROJECT = "project"
    HR = "hr"
    POLITICAL = "political"
    ORGANIZATIONAL = "organizational"

@dataclass
class PlayerResources:
    morale: int = 100      # 0-100, 0 = burnout (game over)
    energy: int = 100      # 0-100, 0 = forced leave
    reputation: int = 50   # 0-100, 0 = fired (game over)
    network: int = 3       # 0-10 contacts
    budget: int = 60       # 0-100 resource units
    
    def clamp(self) -> None:
        """Enforce min/max bounds on all resources."""
        self.morale = max(0, min(100, self.morale))
        self.energy = max(0, min(100, self.energy))
        self.reputation = max(0, min(100, self.reputation))
        self.network = max(0, min(10, self.network))
        self.budget = max(0, min(100, self.budget))
    
    def is_thriving(self) -> bool:
        """All resources above 50% of max."""
        return (self.morale > 50 and self.energy > 50 and 
                self.reputation > 50 and self.network > 5 and 
                self.budget > 50)

@dataclass
class GameState:
    # Identity
    player_name: str = ""
    education: Education = Education.BACHELOR
    department: str = ""
    
    # Resources
    resources: PlayerResources = field(default_factory=PlayerResources)
    
    # Progression
    career_level: int = 1          # 1-5, 5 = win
    landmarks_at_level: int = 0    # Count of landmarks completed at current level
    current_landmark_index: int = 0
    segments_remaining: int = 0    # Segments to next landmark
    total_weeks: int = 0
    
    # Settings
    current_pace: Pace = Pace.SUSTAINABLE
    current_wlb: WorkLifeBalance = WorkLifeBalance.STANDARD
    consecutive_crunch: int = 0
    consecutive_all_in: int = 0
    consecutive_generous_pto: int = 0
    
    # Event tracking
    recent_events: list[str] = field(default_factory=list)  # Last 3 segments
    event_history: list[str] = field(default_factory=list)  # Full history
    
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
```

### Event Definitions

```python
@dataclass
class EventChoice:
    description: str
    primary_outcome: dict[str, int]     # Resource deltas (70% chance)
    secondary_outcome: dict[str, int]   # Resource deltas (30% chance)
    requires_budget: Optional[int] = None  # Min budget to select
    requires_education: Optional[Education] = None  # Education gate
    requires_reputation: Optional[int] = None  # Min reputation to unlock

@dataclass
class CorporateEvent:
    id: str
    name: str
    category: EventCategory
    description: str               # Narrative text with humor
    choices: list[EventChoice]     # 2-4 response options
    difficulty_level: int          # 1-5, scales with career level
    scene_key: str                 # Which scene image to display
```

### Landmark Definitions

```python
@dataclass
class Landmark:
    id: str
    name: str
    landmark_type: str             # "quarterly_planning", "product_launch", etc.
    description: str
    career_level: int
    has_challenge: bool = False
    scene_key: str = ""

@dataclass
class LandmarkChallenge:
    id: str
    name: str
    description: str
    approaches: list[ChallengeApproach]  # 3-5 options

@dataclass
class ChallengeApproach:
    description: str
    risk_level: str                # "low", "medium", "high"
    resource_cost: dict[str, int]  # Resources consumed
    time_cost: int                 # Weeks spent
    base_failure_probability: float
    success_reward: dict[str, int]
    failure_penalty: dict[str, int]
    requires_budget: Optional[int] = None   # Premium option gate
    network_discount: bool = False          # Network reduces failure prob
```

### Favor Exchange Model

```python
@dataclass
class FavorExchange:
    """Mirrors trade.txt random barter system.
    
    In the original, lines 50010-50011 pick two random supply indices (X, Y),
    compute a rate from relative values with random multiplier, then offer
    V units of item X for F units of item Y. We do the same with our five
    resources.
    """
    coworker_name: str
    coworker_personality: str       # Flavor text
    source_resource: str            # What player gives
    target_resource: str            # What player receives
    cost_amount: int                # Units deducted from source
    reward_amount: int              # Units added to target
    narrative: str                  # Full dialogue text
```

## Game Loop Design

### Main Game Loop (State Machine)

```mermaid
stateDiagram-v2
    [*] --> MainMenu
    MainMenu --> NewGame: Start New Game
    MainMenu --> LoadGame: Resume Saved Game
    MainMenu --> Leaderboard: View Leaderboard
    
    NewGame --> CharacterCreation
    CharacterCreation --> SegmentStart
    LoadGame --> SegmentStart
    
    SegmentStart --> PaceSelection: Choose Pace + WLB
    PaceSelection --> SegmentTravel: Begin Segment
    
    SegmentTravel --> EventFiring: Independent probability checks
    EventFiring --> EventPresentation: Event(s) fired
    EventFiring --> SegmentComplete: No events / all resolved
    
    EventPresentation --> ChoiceResolution: Player picks response
    ChoiceResolution --> LossCheck: Apply outcome
    LossCheck --> EventFiring: Continue segment checks
    LossCheck --> GameOver: Loss condition met
    
    SegmentComplete --> LandmarkArrival: Reached landmark
    SegmentComplete --> SegmentStart: More segments remaining
    
    LandmarkArrival --> LandmarkMenu: Show options
    LandmarkMenu --> Resupply: Network/Budget/PTO/Skip
    LandmarkMenu --> SideQuest: Optional activity
    LandmarkMenu --> FavorExchange: Trade offer
    LandmarkMenu --> CoworkerAdvice: Talk (free)
    LandmarkMenu --> LandmarkChallenge: Mandatory challenge
    LandmarkMenu --> PromotionCheck: Final landmark of level
    
    Resupply --> LandmarkMenu
    SideQuest --> LandmarkMenu
    FavorExchange --> LandmarkMenu
    CoworkerAdvice --> LandmarkMenu
    LandmarkChallenge --> LossCheck
    
    PromotionCheck --> FinalPathChoice: Level 4 -> 5
    PromotionCheck --> SegmentStart: Promoted / Not yet
    FinalPathChoice --> GameOver: Win or Fail
    
    GameOver --> ScoreScreen: Calculate + rate
    ScoreScreen --> MainMenu
```

### Segment Execution Flow

```python
def begin_segment(self, pace: Pace, wlb: WorkLifeBalance) -> SegmentResult:
    """
    Mirrors oregon_trail.txt lines 3000-3499 (daily travel loop).
    
    Original: FOR L0 = C1 TO C1 ... iterates one day, checks RE() array.
    Ours: One segment = multiple weeks, fires all category checks at once.
    """
    # 1. Apply pace time/drain
    weeks = {Pace.SUSTAINABLE: 4, Pace.HUSTLE: 3, Pace.CRUNCH: 2}[pace]
    energy_drain = {Pace.SUSTAINABLE: 5, Pace.HUSTLE: 15, Pace.CRUNCH: 25}[pace]
    morale_drain = {Pace.SUSTAINABLE: 0, Pace.HUSTLE: 5, Pace.CRUNCH: 15}[pace]
    
    # 2. Apply WLB modifiers
    morale_drain += {WorkLifeBalance.GENEROUS_PTO: -10, 
                     WorkLifeBalance.STANDARD: 0,
                     WorkLifeBalance.ALL_IN: 10}[wlb]
    energy_recovery = {WorkLifeBalance.GENEROUS_PTO: 5,
                       WorkLifeBalance.STANDARD: 0,
                       WorkLifeBalance.ALL_IN: -5}[wlb]
    
    # 3. Apply consecutive penalties
    if self.state.consecutive_crunch >= 3:
        morale_drain += 5
    
    # 4. Drain resources
    self.state.resources.energy -= energy_drain
    self.state.resources.energy += energy_recovery
    self.state.resources.morale -= morale_drain
    
    # 5. Check energy zero -> forced rest
    if self.state.resources.energy <= 0:
        weeks += 1
        self.state.resources.energy = 15
    
    # 6. Fire events (independent probability checks)
    fired_events = self.event_system.fire_events(self.state, pace)
    
    # 7. Advance time
    self.state.total_weeks += weeks
    self.state.segments_remaining -= 1
    
    # 8. Clamp resources
    self.state.resources.clamp()
    
    return SegmentResult(weeks=weeks, events=fired_events, ...)
```

## Event System Architecture

### Probability Calculation (Core Algorithm)

```python
# Base fire probabilities — tuned for 1-2 events at Sustainable pace
BASE_FIRE_PROBABILITIES: dict[EventCategory, float] = {
    EventCategory.LEADERSHIP: 0.20,
    EventCategory.SOCIAL: 0.15,
    EventCategory.PROJECT: 0.25,
    EventCategory.HR: 0.15,
    EventCategory.POLITICAL: 0.10,
    EventCategory.ORGANIZATIONAL: 0.15,
}
# Sum at base = 1.0 → expected ~1.0 events per segment (some miss)
# At Sustainable (1.0x): ~1-2 events  
# At Hustle (1.5x): ~2-3 events
# At Crunch (2.0x): ~3-4 events

PACE_MULTIPLIERS: dict[Pace, float] = {
    Pace.SUSTAINABLE: 1.0,
    Pace.HUSTLE: 1.5,
    Pace.CRUNCH: 2.0,
}

MAX_FIRE_PROBABILITY = 0.80  # Cap per category

def calculate_fire_probabilities(
    state: GameState, pace: Pace
) -> dict[EventCategory, float]:
    """
    Pure function: compute modified probability per category.
    
    Mirrors oregon_trail.txt line 3160:
      RE(C0) = (AS > 30)
      RE(14) = P5 * (AR < .1)
      RE(C3) = .01 + H/1500
    We use similar state-dependent modifiers.
    """
    probs = {}
    pace_mult = PACE_MULTIPLIERS[pace]
    
    for category in EventCategory:
        base = BASE_FIRE_PROBABILITIES[category] * pace_mult
        modifier = 0.0
        
        # State-dependent modifiers
        if category == EventCategory.HR and state.resources.morale < 30:
            modifier += 0.15
        if category == EventCategory.ORGANIZATIONAL and state.resources.budget < 20:
            modifier += 0.15
        if category == EventCategory.POLITICAL and state.resources.reputation > 70:
            modifier += 0.10
        if category == EventCategory.PROJECT and state.resources.energy < 25:
            modifier += 0.10
        if category == EventCategory.LEADERSHIP and state.resources.network < 3:
            modifier += 0.10
        
        # WLB modifiers (consecutive streaks)
        if (category == EventCategory.HR and 
            state.consecutive_all_in >= 4):
            modifier += 0.10
        if (category == EventCategory.POLITICAL and 
            state.consecutive_generous_pto >= 4):
            modifier += 0.10
        
        probs[category] = min(base + modifier, MAX_FIRE_PROBABILITY)
    
    return probs
```

### Event Selection and Resolution

```python
def fire_events(self, state: GameState, pace: Pace) -> list[FiredEvent]:
    """
    Independent roll per category — mirrors RE() iteration at line 3180:
      FOR L8 = C0 TO RE: IF RND(C1) < RE(L8) THEN ...
    """
    probs = self.calculate_fire_probabilities(state, pace)
    fired = []
    
    for category, probability in probs.items():
        roll = self.rng.random()
        if roll < probability:
            event = self.select_event(category, state, state.recent_events)
            fired.append(FiredEvent(event=event, category=category))
    
    return fired

def resolve_event(self, event: CorporateEvent, choice_index: int) -> EventOutcome:
    """70/30 primary/secondary outcome split."""
    choice = event.choices[choice_index]
    roll = self.rng.random()
    
    if roll < 0.70:
        deltas = choice.primary_outcome
    else:
        deltas = choice.secondary_outcome
    
    # Apply thriving bonus (25% boost to gains)
    if self.state.resources.is_thriving():
        deltas = {k: int(v * 1.25) if v > 0 else v 
                  for k, v in deltas.items()}
    
    return EventOutcome(deltas=deltas, was_primary=(roll < 0.70))
```

## Scene/Rendering System Design

### Window Layout

```
┌─────────────────────────────────────────────────┐
│                                                   │
│           PIXEL ART SCENE (40%)                   │
│         800 x 240 pixels                          │
│    (nearest-neighbor scaled PNG)                  │
│                                                   │
├─────────────────────────────────────────────────┤
│ STATUS BAR: Name | Lv3 | Wk 24 | Next: Q4 Review │
│ Morale: ████░░ 67  Energy: █████░ 82  Rep: 71     │
│ Network: 5/10  Budget: 43/100                      │
├─────────────────────────────────────────────────┤
│                                                   │
│          TEXT GAMEPLAY AREA (60%)                  │
│                                                   │
│  ┌─────────────────────────────────────────┐      │
│  │ Your manager calls an emergency meeting. │      │
│  │ The project deadline has been moved up   │      │
│  │ by three weeks. What do you do?          │      │
│  │                                          │      │
│  │ 1. Rally the team for a sprint           │      │
│  │ 2. Push back with data                   │      │
│  │ 3. Escalate to your skip-level           │      │
│  │ 4. Quietly update your LinkedIn          │      │
│  └─────────────────────────────────────────┘      │
│                                                   │
│  Your choice (1-4): _                             │
│                                                   │
└─────────────────────────────────────────────────┘
```

### Scene System

```python
class SceneSystem:
    """Load and display pixel art scenes based on game context.
    
    Scene selection mirrors how the original loads PCK image files:
      V$ = "L" + STR$(LM) + ".PCK": GOSUB 33000: & DUN,V$ AT PA,16
    We use a context-based lookup instead of hardcoded filenames.
    """
    
    SCENE_CATEGORIES = {
        "segment": ["commute", "office_exterior", "cubicle_farm", "hallway"],
        "landmark": ["conference_room", "boardroom", "auditorium", "venue"],
        "event": ["managers_office", "hr_room", "break_room", "server_room"],
    }
    
    def get_scene_key(self, context: SceneContext) -> str:
        """Determine which scene to display from game context."""
        if context.at_landmark:
            return f"landmark/{context.landmark_type}"
        elif context.in_event:
            return f"event/{context.event_category}"
        else:
            return f"segment/{context.segment_variant}"
    
    def load_scene(self, scene_key: str) -> pygame.Surface:
        """Load PNG, scale with NEAREST to preserve pixel art."""
        path = self.assets_dir / f"{scene_key}.png"
        if not path.exists():
            path = self.assets_dir / "fallback.png"
        
        image = pygame.image.load(str(path))
        return pygame.transform.scale(
            image, self.scene_size, 
            dest_surface=None
        )
        # Note: pygame.transform.scale uses nearest-neighbor by default
        # for upscaling when no smoothing is applied
```

### Input Handler

```python
class InputHandler:
    """Strict keyboard input validation — matches Req 8 criteria.
    
    Mirrors common.txt line 30120:
      & INP,3,"YESNOyesno",1,Z$
    Only accepts exact valid inputs, re-prompts otherwise.
    """
    
    def get_numbered_choice(self, max_choice: int) -> int:
        """Wait for valid numeric input (1 to max_choice)."""
        valid = {str(i) for i in range(1, max_choice + 1)}
        while True:
            key = self._wait_for_keypress()
            if key in valid:
                return int(key)
            self.renderer.show_valid_options(valid)
    
    def get_yes_no(self) -> bool:
        """Wait for 'y' or 'n' (case-insensitive)."""
        while True:
            key = self._wait_for_keypress().lower()
            if key in ('y', 'n'):
                return key == 'y'
            self.renderer.show_valid_options({'y', 'n'})
    
    def get_text_input(self, max_length: int = 20) -> str:
        """Character name entry — accept printable chars + enter."""
        ...
```

## Persistence Layer Design

### Save File Format (JSON)

```python
def save_game(state: GameState, filepath: Path) -> None:
    """Serialize full game state to JSON.
    
    Mirrors the original's disk-based save (OPEN/CLOSE/TWRITE sequences).
    All fields from GameState are persisted including RNG state for 
    deterministic replay continuation.
    """
    data = {
        "version": 1,
        "player_name": state.player_name,
        "education": state.education.value,
        "department": state.department,
        "resources": {
            "morale": state.resources.morale,
            "energy": state.resources.energy,
            "reputation": state.resources.reputation,
            "network": state.resources.network,
            "budget": state.resources.budget,
        },
        "career_level": state.career_level,
        "landmarks_at_level": state.landmarks_at_level,
        "current_landmark_index": state.current_landmark_index,
        "segments_remaining": state.segments_remaining,
        "total_weeks": state.total_weeks,
        "current_pace": state.current_pace.value,
        "current_wlb": state.current_wlb.value,
        "consecutive_crunch": state.consecutive_crunch,
        "consecutive_all_in": state.consecutive_all_in,
        "consecutive_generous_pto": state.consecutive_generous_pto,
        "recent_events": state.recent_events,
        "event_history": state.event_history,
        "side_quest_counts": state.side_quest_counts,
        "recent_advice_ids": state.recent_advice_ids,
        "seed": state.seed,
        "landmarks_reached": state.landmarks_reached,
        "events_survived": state.events_survived,
        "side_quests_completed": state.side_quests_completed,
        "landmark_challenges_survived": state.landmark_challenges_survived,
    }
    
    filepath.write_text(json.dumps(data, indent=2))

def load_game(filepath: Path) -> Optional[GameState]:
    """Deserialize game state from JSON. Returns None if corrupted."""
    try:
        data = json.loads(filepath.read_text())
        # Validate version and required fields
        if data.get("version") != 1:
            return None
        return _dict_to_game_state(data)
    except (json.JSONDecodeError, KeyError, ValueError):
        return None
```

### Leaderboard File Format

```python
# leaderboard.json structure
{
    "version": 1,
    "entries": [
        {
            "player_name": "Tim",
            "score": 15420,
            "rating": "Vice President",
            "education": "associate",
            "weeks_elapsed": 38
        },
        ...  # Up to 10 entries, sorted by score descending
    ]
}
```

## Key Algorithms

### Promotion Evaluation

```python
def evaluate_promotion_criteria(state: GameState) -> PromotionResult:
    """
    Pure function — determines if player qualifies for promotion.
    
    Criteria: Rep > 60, Network >= 3, landmarks_at_level >= 3
    """
    rep_met = state.resources.reputation > 60
    net_met = state.resources.network >= 3
    landmarks_met = state.landmarks_at_level >= 3
    
    all_met = rep_met and net_met and landmarks_met
    
    return PromotionResult(
        promoted=all_met,
        reputation_met=rep_met,
        network_met=net_met,
        landmarks_met=landmarks_met,
    )
```

### Final Path Probability (Jump Ship)

```python
def calculate_jump_ship_probability(state: GameState) -> float:
    """
    Path B success probability.
    Base: 40%, +2% per Network above 5, +1% per Rep above 60.
    Capped at 80%.
    
    Mirrors river.txt risk calculation — ferry cost/chance vs fording risk.
    """
    base = 0.40
    network_bonus = max(0, state.resources.network - 5) * 0.02
    rep_bonus = max(0, state.resources.reputation - 60) * 0.01
    
    return min(0.80, base + network_bonus + rep_bonus)
```

### Score Calculation

```python
def calculate_final_score(state: GameState) -> ScoreResult:
    """
    Full scoring pipeline.
    
    Mirrors management.txt scoring — base points from remaining resources,
    then multiplier based on difficulty (education = party size equivalent).
    """
    # Base points from resources
    base = (
        state.resources.morale * 2 +
        state.resources.energy * 1 +
        state.resources.reputation * 3 +
        state.resources.network * 50 +
        state.resources.budget * 1
    )
    
    # Milestone bonuses
    base += state.landmarks_reached * 100
    base += state.career_level * 500  # Levels 1-5
    base += state.side_quests_completed * 25
    base += state.landmark_challenges_survived * 75
    
    # Speed bonus
    weeks = state.total_weeks
    if weeks < 30:
        base += 500
    elif weeks < 40:
        base += 300
    elif weeks < 50:
        base += 100
    
    # Education multiplier (harder start = higher multiplier)
    edu_mult = {
        Education.MASTER: 1.0,
        Education.BACHELOR: 1.5,
        Education.ASSOCIATE: 2.0,
        Education.HIGH_SCHOOL: 3.0,
    }[state.education]
    
    final_score = int(base * edu_mult)
    
    # Rating assignment
    rating = assign_rating(final_score)
    
    return ScoreResult(
        base_points=base,
        education_multiplier=edu_mult,
        final_score=final_score,
        rating=rating,
    )

def assign_rating(score: int) -> str:
    """Map score to Corporate_Rating."""
    if score >= 20000:
        return "C-Suite Legend"
    elif score >= 10000:
        return "Vice President"
    elif score >= 5000:
        return "Middle Manager"
    elif score >= 2500:
        return "Cubicle Dweller"
    elif score >= 1000:
        return "Coffee Runner"
    else:
        return "Unpaid Intern"
```

### Favor Exchange Generation

```python
def generate_favor_exchange(state: GameState, rng: random.Random) -> Optional[FavorExchange]:
    """
    Generate a random trade offer — mirrors trade.txt lines 50010-50011.
    
    Original picks X,Y as random supply indices, computes rate from relative
    values with random multiplier (1 + 1.2 * RND(1)), offers V for F.
    We replicate with our five resources.
    """
    # Availability check (90% base + 2% per Network > 3, cap 98%)
    offer_prob = min(0.98, 0.90 + max(0, state.resources.network - 3) * 0.02)
    if rng.random() > offer_prob:
        return None  # "No one wants to trade with you today"
    
    # Pick two different resources
    resource_names = ["morale", "energy", "reputation", "network", "budget"]
    source = rng.choice(resource_names)
    target = rng.choice([r for r in resource_names if r != source])
    
    # Calculate exchange rate with random multiplier
    # Network > 5 shifts range from [0.5, 2.0] to [0.7, 2.2]
    if state.resources.network > 5:
        multiplier = 0.7 + rng.random() * 1.5  # [0.7, 2.2]
    else:
        multiplier = 0.5 + rng.random() * 1.5  # [0.5, 2.0]
    
    # Base amounts scaled by resource type
    base_cost = rng.randint(10, 25)
    reward = int(base_cost * multiplier)
    
    # Scale for Network (which is 0-10 not 0-100)
    if source == "network":
        base_cost = max(1, base_cost // 10)
    if target == "network":
        reward = max(1, reward // 10)
    
    return FavorExchange(
        coworker_name=rng.choice(COWORKER_NAMES),
        coworker_personality=rng.choice(PERSONALITIES),
        source_resource=source,
        target_resource=target,
        cost_amount=base_cost,
        reward_amount=reward,
        narrative=_generate_trade_narrative(source, target, base_cost, reward),
    )
```

### Event Difficulty Scaling

```python
def scale_event_difficulty(event: CorporateEvent, career_level: int) -> CorporateEvent:
    """
    Scale event stat impacts based on career level.
    Higher levels face steeper penalties and rewards.
    
    Mirrors how the original increases hazard severity with distance
    traveled (the ZO variable tracking trail segments).
    """
    scale_factor = 1.0 + (career_level - 1) * 0.25  # 1.0 at L1, 2.0 at L5
    
    scaled_choices = []
    for choice in event.choices:
        scaled_primary = {
            k: int(v * scale_factor) if v < 0 else v
            for k, v in choice.primary_outcome.items()
        }
        scaled_secondary = {
            k: int(v * scale_factor) if v < 0 else v
            for k, v in choice.secondary_outcome.items()
        }
        scaled_choices.append(EventChoice(
            description=choice.description,
            primary_outcome=scaled_primary,
            secondary_outcome=scaled_secondary,
            requires_budget=choice.requires_budget,
            requires_education=choice.requires_education,
            requires_reputation=choice.requires_reputation,
        ))
    
    return CorporateEvent(
        id=event.id,
        name=event.name,
        category=event.category,
        description=event.description,
        choices=scaled_choices,
        difficulty_level=career_level,
        scene_key=event.scene_key,
    )
```



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Game state serialization round-trip

*For any* valid `GameState` (with resources in range, valid enums, non-negative counters), serializing to JSON via `save_game` and then deserializing via `load_game` shall produce a `GameState` equivalent to the original.

**Validates: Requirements 9.1, 9.2, 9.3**

### Property 2: Event fire probability calculation

*For any* valid `GameState` and any `Pace`, the function `calculate_fire_probabilities` shall return a probability for each `EventCategory` equal to `min(0.80, base_probability * pace_multiplier + state_modifiers)`, where state modifiers are: HR +0.15 if morale < 30, Organizational +0.15 if budget < 20, Political +0.10 if reputation > 70, Project +0.10 if energy < 25, Leadership +0.10 if network < 3, HR +0.10 if consecutive_all_in >= 4, Political +0.10 if consecutive_generous_pto >= 4.

**Validates: Requirements 11.5, 13.1, 13.2, 13.3, 13.4, 13.5, 13.6, 13.7, 13.8, 13.9**

### Property 3: Resource bounds invariant

*For any* operation applied to a `GameState` (event resolution, segment travel, resupply, side quest, favor exchange), all resources shall remain within their specified bounds after calling `clamp()`: Morale [0-100], Energy [0-100], Reputation [0-100], Network [0-10], Budget [0-100].

**Validates: Requirements 4.1**

### Property 4: Promotion evaluation correctness

*For any* `GameState`, `evaluate_promotion_criteria` shall return promoted=True if and only if: reputation > 60 AND network >= 3 AND landmarks_at_level >= 3.

**Validates: Requirements 7.1**

### Property 5: Scoring pipeline composition

*For any* valid end-of-game `GameState` (with resources, counters, education), `calculate_final_score` shall return a score equal to `int(base_points * education_multiplier)` where base_points = (morale×2 + energy×1 + reputation×3 + network×50 + budget×1) + (landmarks_reached×100) + (career_level×500) + (side_quests_completed×25) + (landmark_challenges_survived×75) + speed_bonus, and speed_bonus is 500 if weeks < 30, 300 if weeks < 40, 100 if weeks < 50, else 0.

**Validates: Requirements 20.1, 20.2, 20.3, 20.4, 20.5, 20.6, 20.7, 20.8**

### Property 6: Corporate rating assignment

*For any* integer score, `assign_rating` shall return: "Unpaid Intern" if score < 1000, "Coffee Runner" if 1000 ≤ score < 2500, "Cubicle Dweller" if 2500 ≤ score < 5000, "Middle Manager" if 5000 ≤ score < 10000, "Vice President" if 10000 ≤ score < 20000, "C-Suite Legend" if score ≥ 20000.

**Validates: Requirements 20.10**

### Property 7: Loss condition detection

*For any* `GameState`, `check_loss_conditions` shall return the correct loss type: "Burnout" if morale = 0, "Fired" if reputation = 0, "Laid Off" if a layoff event is active AND (network + reputation) < 50, "Career Plateau" if total_weeks >= 80 AND level < 5, and None otherwise.

**Validates: Requirements 6.1, 6.2, 6.3, 6.4, 6.5**

### Property 8: Jump Ship probability calculation

*For any* `GameState`, the Jump Ship success probability shall equal `min(0.80, 0.40 + max(0, network - 5) * 0.02 + max(0, reputation - 60) * 0.01)`.

**Validates: Requirements 17.4**

### Property 9: Event selection invariants

*For any* segment execution, the fired events list shall satisfy: (a) no `EventCategory` appears more than once, (b) every event has between 2 and 4 choices inclusive, and (c) no event ID appears that was in the recent_events history of the last 3 segments.

**Validates: Requirements 3.5, 3.6, 3.8, 3.11**

### Property 10: Resupply action effects

*For any* valid `GameState` and any resupply action: "Network at Event" increases network by 1 (capped at 10) and adds 1 week; "Request Budget Increase" adds 15 budget (capped at 100) if reputation > 40, otherwise is denied; "Take PTO" adds 20 morale and 15 energy (capped at max) and adds 2 weeks; "Skip" produces zero changes to resources and zero time cost.

**Validates: Requirements 12.2, 12.3, 12.4, 12.5**

### Property 11: Segment drain calculation (Pace + WLB additive)

*For any* `Pace` and `WorkLifeBalance` combination, the total segment effects shall be the sum of pace effects plus WLB effects (additive, not multiplicative). Specifically: total_morale_drain = pace_morale_drain + wlb_morale_modifier, total_energy_change = -pace_energy_drain + wlb_energy_modifier, with an additional morale penalty of 5 if consecutive_crunch >= 3.

**Validates: Requirements 11.2, 11.3, 11.4, 18.2, 18.3, 18.4, 18.5, 11.8**

### Property 12: Favor exchange structural validity

*For any* generated `FavorExchange`, the source and target resources shall be different, the multiplier shall fall within [0.5, 2.0] (or [0.7, 2.2] if network > 5), acceptance shall deduct full cost from source and add reward to target (capped at max), and acceptance shall be disabled if source resource < cost amount.

**Validates: Requirements 19.3, 19.4, 19.5, 19.8, 19.9, 19.10**

### Property 13: Side quest diminishing returns

*For any* `GameState` and side quest type, if the player has completed 2 or more of that type at the current career level, rewards shall be reduced by 50%. If the player has completed 4 or more, that quest type shall be disabled.

**Validates: Requirements 15.4, 15.5**

### Property 14: Seeded RNG reproducibility

*For any* seed value and any sequence of player choices, two game executions with the same seed and same choices shall produce identical `GameState` at every step.

**Validates: Requirements 10.1**

### Property 15: Leaderboard invariant

*For any* sequence of game completions, the leaderboard shall contain at most 10 entries, sorted by score in descending order, and shall only contain entries from winning runs (career_level = 5).

**Validates: Requirements 20.12, 20.13**

### Property 16: Coworker advice is free action

*For any* `GameState` before and after a "Talk to Coworker" action, all resource values and total_weeks shall be unchanged.

**Validates: Requirements 16.1**

### Property 17: Energy exhaustion forces rest

*For any* `GameState` where energy drain during a segment causes energy to reach zero or below, the system shall add 1 week to transit time and set energy to 15.

**Validates: Requirements 11.7**

### Property 18: Landmark structure per level

*For any* valid career level (1-5), the landmark sequence shall contain exactly 4 landmarks.

**Validates: Requirements 2.1**

## Error Handling

### Resource Boundary Errors
- All resource modifications pass through `PlayerResources.clamp()` to prevent out-of-range values
- Network (integer 0-10) cannot go fractional — all operations use integer arithmetic
- Budget overflow from "thriving bonus" checked before applying multiplier

### Save/Load Errors
- `load_game` returns `None` on any JSON parse error, missing fields, or version mismatch
- Corrupted save file triggers user-facing error message and new game offer (Req 9.4)
- Leaderboard corruption creates fresh empty leaderboard (Req 20.16)
- Save file write uses atomic write pattern (write to temp file, then rename) to prevent corruption on crash

### Scene Loading Errors
- Missing scene file falls back to `assets/scenes/fallback.png` (Req 21.7)
- If fallback is also missing, render a solid color panel with text "NO SCENE"
- Scene loading errors logged but never halt gameplay

### Event Pool Errors
- If a category pool is exhausted (all events in recent history), relaxes the 3-segment cooldown to select least-recently-used event
- Empty event pool for a category (data file missing) skips that category silently with a logged warning

### Input Handling Errors
- Invalid keyboard input never advances game state (Req 8.8, 8.9)
- Text input for character name capped at 20 characters, strips control characters
- All numeric input validated as integer within displayed range before processing

### Pygame/Rendering Errors
- Font loading failure falls back to pygame default font
- Window resize (if allowed) recalculates layout proportions
- pygame.error exceptions caught at render layer — game logic continues regardless of display issues

## Testing Strategy

### Property-Based Testing (Hypothesis)

This project will use the **Hypothesis** library for Python property-based testing. Each correctness property maps to one property-based test with a minimum of 100 iterations.

**Test Configuration:**
```python
from hypothesis import given, settings, strategies as st

@settings(max_examples=100)
```

**Tag Format:** Each property test includes a docstring referencing its design property:
```python
# Feature: corporate-trail, Property 5: Scoring pipeline composition
```

**Properties to implement:**
1. `test_save_load_roundtrip` — Property 1
2. `test_fire_probability_calculation` — Property 2
3. `test_resource_bounds_invariant` — Property 3
4. `test_promotion_evaluation` — Property 4
5. `test_scoring_pipeline` — Property 5
6. `test_rating_assignment` — Property 6
7. `test_loss_condition_detection` — Property 7
8. `test_jump_ship_probability` — Property 8
9. `test_event_selection_invariants` — Property 9
10. `test_resupply_action_effects` — Property 10
11. `test_segment_drain_additive` — Property 11
12. `test_favor_exchange_validity` — Property 12
13. `test_side_quest_diminishing_returns` — Property 13
14. `test_seeded_rng_reproducibility` — Property 14
15. `test_leaderboard_invariant` — Property 15
16. `test_coworker_advice_free` — Property 16
17. `test_energy_exhaustion_rest` — Property 17
18. `test_landmark_structure` — Property 18

### Unit Tests (pytest)

Unit tests cover specific examples, edge cases, and integration points:

- **Initialization tests**: Verify each education/department combination produces correct starting state
- **Event resolution tests**: Specific event scenarios with known outcomes
- **Promotion edge cases**: Exact threshold boundaries (rep = 60, rep = 61)
- **Scoring edge cases**: Zero resources, maximum resources, boundary week counts
- **Persistence edge cases**: Corrupted files, missing fields, version mismatches
- **Input validation**: Invalid keys, empty strings, control characters
- **Final path outcomes**: Both paths with known RNG states

### Integration Tests

- **Full game loop**: Play through 3-4 segments with mocked RNG, verify state transitions
- **Landmark visit**: Arrive at landmark, take multiple actions, continue
- **Event chain**: Fire multiple events in one segment, verify independent resolution
- **Promotion flow**: Progress through full level, meet criteria, get promoted
- **Save mid-game and resume**: Save at landmark, reload, verify state identical

### Test Infrastructure

```
tests/
├── conftest.py              # Shared fixtures, GameState generators
├── strategies.py            # Hypothesis custom strategies for game objects
├── test_event_system.py     # Properties 2, 9 + unit tests
├── test_scoring.py          # Properties 5, 6 + unit tests
├── test_progression.py      # Properties 4, 7, 18 + unit tests
├── test_segment.py          # Properties 11, 17 + unit tests
├── test_persistence.py      # Properties 1, 15 + unit tests
├── test_landmark_actions.py # Properties 10, 12, 13, 16 + unit tests
├── test_final_path.py       # Property 8 + unit tests
├── test_reproducibility.py  # Property 14
├── test_resource_bounds.py  # Property 3
└── test_integration.py      # Full flow integration tests
```

### Custom Hypothesis Strategies

```python
# strategies.py — generators for property tests
from hypothesis import strategies as st
from models.game_state import *

@st.composite
def game_states(draw):
    """Generate arbitrary valid GameState instances."""
    return GameState(
        player_name=draw(st.text(min_size=1, max_size=20)),
        education=draw(st.sampled_from(Education)),
        department=draw(st.text(min_size=1, max_size=20)),
        resources=PlayerResources(
            morale=draw(st.integers(0, 100)),
            energy=draw(st.integers(0, 100)),
            reputation=draw(st.integers(0, 100)),
            network=draw(st.integers(0, 10)),
            budget=draw(st.integers(0, 100)),
        ),
        career_level=draw(st.integers(1, 5)),
        landmarks_at_level=draw(st.integers(0, 4)),
        total_weeks=draw(st.integers(0, 150)),
        current_pace=draw(st.sampled_from(Pace)),
        current_wlb=draw(st.sampled_from(WorkLifeBalance)),
        consecutive_crunch=draw(st.integers(0, 10)),
        consecutive_all_in=draw(st.integers(0, 10)),
        consecutive_generous_pto=draw(st.integers(0, 10)),
        seed=draw(st.integers(0, 2**32 - 1)),
        ...
    )

@st.composite  
def score_states(draw):
    """Generate states specifically for scoring tests."""
    return GameState(
        resources=PlayerResources(
            morale=draw(st.integers(0, 100)),
            energy=draw(st.integers(0, 100)),
            reputation=draw(st.integers(0, 100)),
            network=draw(st.integers(0, 10)),
            budget=draw(st.integers(0, 100)),
        ),
        education=draw(st.sampled_from(Education)),
        career_level=5,  # Winning state
        landmarks_reached=draw(st.integers(4, 20)),
        side_quests_completed=draw(st.integers(0, 20)),
        landmark_challenges_survived=draw(st.integers(0, 10)),
        total_weeks=draw(st.integers(15, 120)),
    )
```
