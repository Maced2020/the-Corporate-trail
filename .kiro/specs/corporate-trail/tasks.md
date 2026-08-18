# Implementation Plan: Corporate Trail

## Overview

Build a Python/pygame strategy game where the player navigates a corporate career from Junior Employee to Executive, managing five resources across landmark-driven progression with randomized events. The implementation follows a bottom-up approach: data models and constants first, then core logic systems (event, progression, scoring, segment), then landmark actions, persistence, rendering, and finally integration/wiring. Each layer builds on the previous one, ensuring no orphaned code.

## Tasks

- [x] 1. Set up project structure, data models, and constants
  - [x] 1.1 Create project skeleton and package structure
    - Create `corporate_trail/` package with `__init__.py` files for `engine/`, `models/`, `rendering/`, `persistence/`, `data/`, `assets/`, and `tests/` directories
    - Create `main.py` entry point stub
    - Create `requirements.txt` with pygame, hypothesis, pytest dependencies
    - _Requirements: 8.1_

  - [x] 1.2 Implement core enums and constants
    - Create `models/constants.py` with all tuning values: base fire probabilities, pace multipliers, WLB modifiers, drain values, promotion thresholds, score multipliers, rating thresholds, max fire probability cap (0.80)
    - Create `models/events.py` with `Education`, `Pace`, `WorkLifeBalance`, `EventCategory` enums and `EventChoice`, `CorporateEvent`, `FiredEvent`, `EventOutcome` dataclasses
    - Create `models/landmarks.py` with `Landmark`, `LandmarkChallenge`, `ChallengeApproach` dataclasses
    - _Requirements: 1.2, 4.1, 11.2, 11.3, 11.4, 13.1, 18.2, 18.3, 18.4, 20.7, 20.8, 20.10_

  - [x] 1.3 Implement GameState and PlayerResources models
    - Create `models/game_state.py` with `PlayerResources` dataclass including `clamp()` and `is_thriving()` methods
    - Create `GameState` dataclass with all fields from design (identity, resources, progression, settings, event tracking, scoring accumulators)
    - Create `FavorExchange`, `ScoreResult`, `PromotionResult`, `SegmentResult`, `LandmarkArrival`, `ActionResult` result dataclasses
    - _Requirements: 4.1, 4.2, 4.3, 9.3_

  - [ ]* 1.4 Write property test for resource bounds invariant
    - **Property 3: Resource bounds invariant**
    - **Validates: Requirements 4.1**

  - [ ]* 1.5 Write property test for landmark structure per level
    - **Property 18: Landmark structure per level**
    - **Validates: Requirements 2.1**

- [x] 2. Implement event system
  - [x] 2.1 Implement event probability calculation
    - Create `engine/event_system.py` with `calculate_fire_probabilities(state, pace)` pure function
    - Implement base probability * pace multiplier + state-dependent modifiers with 0.80 cap
    - Include WLB-related modifiers (All-In consecutive streak, Generous PTO consecutive streak)
    - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5, 13.6, 13.7, 13.8, 13.9_

  - [ ]* 2.2 Write property test for event fire probability calculation
    - **Property 2: Event fire probability calculation**
    - **Validates: Requirements 11.5, 13.1, 13.2, 13.3, 13.4, 13.5, 13.6, 13.7, 13.8, 13.9**

  - [x] 2.3 Implement event firing and selection
    - Implement `fire_events(state, pace)` — independent roll per category using seeded RNG
    - Implement `select_event(category, state, recent_history)` — pool selection with 3-segment cooldown, difficulty scaling by career level
    - Prevent duplicate categories in a single segment
    - _Requirements: 3.4, 3.5, 3.6, 3.10, 3.11_

  - [ ]* 2.4 Write property test for event selection invariants
    - **Property 9: Event selection invariants**
    - **Validates: Requirements 3.5, 3.6, 3.8, 3.11**

  - [x] 2.5 Implement event resolution
    - Implement `resolve_event(event, choice_index, rng)` with 70/30 primary/secondary outcome split
    - Apply thriving bonus (25% boost to positive deltas when all resources above 50%)
    - Gate choices behind budget, education, and reputation requirements
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 4.3_

  - [ ]* 2.6 Write unit tests for event system
    - Test specific event resolution scenarios with known RNG states
    - Test category-specific modifier triggers at boundary values
    - Test event cooldown enforcement
    - _Requirements: 3.4, 3.5, 3.6, 5.1_

- [x] 3. Implement segment travel and progression system
  - [x] 3.1 Implement segment travel logic
    - Create `engine/segment.py` with `execute_segment(state, pace, wlb, event_system)` function
    - Apply pace drains (Sustainable: 4wk/-5E/0M, Hustle: 3wk/-15E/-5M, Crunch: 2wk/-25E/-15M)
    - Apply WLB modifiers additively (Generous PTO: -10M drain/+5E, Standard: 0/0, All-In: +10M drain/-5E)
    - Apply consecutive crunch penalty (+5M drain if crunch >= 3 consecutive)
    - Handle energy exhaustion (forced 1-week rest, set energy to 15)
    - Track consecutive pace/WLB counters
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7, 11.8, 18.1, 18.2, 18.3, 18.4, 18.5_

  - [ ]* 3.2 Write property test for segment drain calculation
    - **Property 11: Segment drain calculation (Pace + WLB additive)**
    - **Validates: Requirements 11.2, 11.3, 11.4, 18.2, 18.3, 18.4, 18.5, 11.8**

  - [ ]* 3.3 Write property test for energy exhaustion forces rest
    - **Property 17: Energy exhaustion forces rest**
    - **Validates: Requirements 11.7**

  - [x] 3.4 Implement progression system
    - Create `engine/progression.py` with `evaluate_promotion_criteria(state)` pure function
    - Implement promotion criteria: rep > 60, network >= 3, landmarks_at_level >= 3
    - Implement `get_landmarks_for_level(level)` returning 4 landmarks per level
    - Apply promotion bonuses: +10 Morale, +5 Budget
    - _Requirements: 2.1, 2.2, 2.4, 7.1, 7.2, 7.3, 7.4_

  - [ ]* 3.5 Write property test for promotion evaluation correctness
    - **Property 4: Promotion evaluation correctness**
    - **Validates: Requirements 7.1**

- [x] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement scoring, loss conditions, and final path
  - [x] 5.1 Implement scoring system
    - Create `engine/scoring.py` with `calculate_final_score(state)` and `assign_rating(score)` static methods
    - Implement base points: morale×2 + energy×1 + reputation×3 + network×50 + budget×1 + landmarks×100 + level×500 + side_quests×25 + challenges×75 + speed_bonus
    - Implement education multipliers: Master=1.0, Bachelor=1.5, Associate=2.0, High School=3.0
    - Implement rating thresholds: Unpaid Intern (<1000) through C-Suite Legend (≥20000)
    - _Requirements: 20.1, 20.2, 20.3, 20.4, 20.5, 20.6, 20.7, 20.8, 20.9, 20.10_

  - [ ]* 5.2 Write property test for scoring pipeline composition
    - **Property 5: Scoring pipeline composition**
    - **Validates: Requirements 20.1, 20.2, 20.3, 20.4, 20.5, 20.6, 20.7, 20.8**

  - [ ]* 5.3 Write property test for corporate rating assignment
    - **Property 6: Corporate rating assignment**
    - **Validates: Requirements 20.10**

  - [x] 5.4 Implement loss condition detection
    - Add `check_loss_conditions(state)` to engine — checks burnout (morale=0), fired (rep=0), laid off (layoff event + network+rep<50), career plateau (>=80wk without level 5)
    - Implement stagnation event frequency increase when at same level too long
    - Implement voluntary quit option when morale < 20
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8_

  - [ ]* 5.5 Write property test for loss condition detection
    - **Property 7: Loss condition detection**
    - **Validates: Requirements 6.1, 6.2, 6.3, 6.4, 6.5**

  - [x] 5.6 Implement final promotion path
    - Create `engine/final_path.py` with `calculate_jump_ship_probability(state)` and `evaluate_final_path(state, choice, rng)`
    - Path A (Internal Promotion): guaranteed if rep > 70, network >= 5, budget > 40
    - Path B (Jump Ship): base 40% + 2% per network above 5 + 1% per rep above 60, capped at 80%
    - Handle both success and failure outcomes for each path
    - _Requirements: 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7, 17.8, 17.9_

  - [ ]* 5.7 Write property test for Jump Ship probability calculation
    - **Property 8: Jump Ship probability calculation**
    - **Validates: Requirements 17.4**

- [x] 6. Implement landmark actions
  - [x] 6.1 Implement resupply actions
    - Create `engine/landmark_actions.py` with resupply handlers
    - "Network at Event": +1 network (cap 10), +1 week
    - "Request Budget Increase": +15 budget (cap 100) if rep > 40, denied otherwise
    - "Take PTO": +20 morale, +15 energy (capped), +2 weeks
    - "Skip": no changes
    - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6_

  - [x] 6.2 Write property test for resupply action effects
    - **Property 10: Resupply action effects**
    - **Validates: Requirements 12.2, 12.3, 12.4, 12.5**

  - [x] 6.3 Implement side quest system
    - Add side quest execution: conference talk (2wk, -10E, +15 Rep, +2 Network), blog post (1wk, +10 Rep), take course (2wk, -15 Budget, unlock option), mentor (1wk, -5E, +1 Network, +10 Morale)
    - Implement diminishing returns: 50% reward reduction at 2+ completions, disabled at 4+ completions per level
    - Gate quests behind energy requirements
    - _Requirements: 15.1, 15.2, 15.3, 15.4, 15.5, 15.6, 15.7_

  - [x] 6.4 Write property test for side quest diminishing returns
    - **Property 13: Side quest diminishing returns**
    - **Validates: Requirements 15.4, 15.5**

  - [x] 6.5 Implement favor exchange system
    - Add `generate_favor_exchange(state, rng)` — 90% base offer probability (+2% per network > 3, cap 98%)
    - Random source/target resource selection (must differ)
    - Random multiplier [0.5, 2.0] or [0.7, 2.2] if network > 5
    - Scale Network amounts (0-10 range vs 0-100)
    - Disable accept if source resource < cost, cap target at max
    - _Requirements: 19.1, 19.2, 19.3, 19.4, 19.5, 19.6, 19.7, 19.8, 19.9, 19.10, 19.11, 19.12_

  - [x] 6.6 Write property test for favor exchange structural validity
    - **Property 12: Favor exchange structural validity**
    - **Validates: Requirements 19.3, 19.4, 19.5, 19.8, 19.9, 19.10**

  - [x] 6.7 Implement coworker advice system
    - Add coworker advice selection from pool (30+ entries), filtered by level/landmark type
    - No resource or time cost (free action)
    - 3-landmark cooldown on repeated entries
    - Allow multiple talks per landmark
    - _Requirements: 16.1, 16.2, 16.3, 16.4, 16.5, 16.6, 16.7, 16.8_

  - [x] 6.8 Write property test for coworker advice is free action
    - **Property 16: Coworker advice is free action**
    - **Validates: Requirements 16.1**

  - [x] 6.9 Implement landmark challenge system
    - Add landmark challenge presentation with 3-5 approaches (risk, cost, time trade-offs)
    - Network > 6 reduces failure probability by 30% for network-dependent approaches
    - Budget > 60 unlocks premium safe approach
    - Success rewards proportional to risk; failure applies stat loss or game-ending scenario
    - Scale challenge difficulty by career level
    - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5, 14.6, 14.7, 14.8, 14.9_

- [x] 7. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 8. Implement persistence layer
  - [x] 8.1 Implement save/load system
    - Create `persistence/save_load.py` with `save_game(state, filepath)` and `load_game(filepath)` functions
    - Serialize full GameState to JSON with version field
    - Atomic write pattern (write temp file, rename)
    - Handle corrupted/missing files gracefully (return None)
    - Include RNG state for deterministic replay continuation
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

  - [x] 8.2 Write property test for game state serialization round-trip
    - **Property 1: Game state serialization round-trip**
    - **Validates: Requirements 9.1, 9.2, 9.3**

  - [x] 8.3 Implement leaderboard system
    - Create `persistence/leaderboard.py` with top-10 management
    - Sorted by score descending, only winning runs (career_level = 5)
    - Handle corrupted file (create fresh empty leaderboard)
    - _Requirements: 20.11, 20.12, 20.13, 20.14, 20.15, 20.16_

  - [x] 8.4 Write property test for leaderboard invariant
    - **Property 15: Leaderboard invariant**
    - **Validates: Requirements 20.12, 20.13**

- [x] 9. Implement game engine and RNG reproducibility
  - [x] 9.1 Implement game engine controller
    - Create `engine/game_engine.py` with state machine pattern
    - Implement `start_new_game(name, education, department)` with education-specific starting stats
    - Implement `begin_segment(pace, wlb)` orchestrating segment travel, event firing, loss checks
    - Implement `arrive_at_landmark()` presenting landmark menu
    - Implement `execute_landmark_action(action)` routing to resupply/side quest/favor/advice/challenge
    - Wire all engine subsystems together (EventSystem, ProgressionSystem, ScoringSystem, segment logic)
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 1.10, 1.11, 2.3, 2.5, 2.6_

  - [x] 9.2 Write property test for seeded RNG reproducibility
    - **Property 14: Seeded RNG reproducibility**
    - **Validates: Requirements 10.1**

  - [x] 9.3 Write unit tests for game initialization
    - Test each education level produces correct starting stats
    - Test department selection configures correct options
    - _Requirements: 1.3, 1.4, 1.5, 1.6, 1.7_

- [x] 10. Implement JSON data files
  - [x] 10.1 Create shared event pool data
    - Create `data/events_shared.json` with 15+ shared Corporate Events across Leadership, Social, Project, HR categories
    - Each event: id, name, category, description (humorous), 2-4 choices with primary/secondary outcomes, difficulty level, scene key
    - _Requirements: 3.1, 3.7, 3.8_

  - [x] 10.2 Create corporate event pool data
    - Create `data/events_corporate.json` with 10+ corporate events (reorgs, layoffs, acquisitions, political events)
    - _Requirements: 3.2_

  - [x] 10.3 Create landmark and challenge data
    - Create `data/landmarks.json` with landmark sequences per level (4 landmarks × 5 levels)
    - Include challenge designations (approximately 1 per 2-3 landmarks)
    - Create landmark challenge definitions with 3-5 approaches each
    - _Requirements: 2.1, 2.2, 14.1, 14.7_

  - [x] 10.4 Create coworker advice and side quest data
    - Create `data/coworker_advice.json` with 30+ dialogue entries organized by career level
    - Include contextual hints, misleading entries (20%+), and landmark foreshadowing
    - Create `data/side_quests.json` with the four quest type definitions
    - _Requirements: 16.3, 16.4, 16.5, 16.6_

- [x] 11. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 12. Implement rendering layer
  - [x] 12.1 Implement game window and layout
    - Create `rendering/game_window.py` with pygame window (800×600)
    - Top 40% (800×240) for pixel art scene, bottom 60% (800×360) for text
    - Status bar rendering with resource values and visual indicators
    - Clear visual separation between sections using bordered boxes
    - Retro Apple II aesthetic with limited color palette
    - _Requirements: 8.1, 8.2, 8.3, 8.10_

  - [x] 12.2 Implement text renderer
    - Create `rendering/text_renderer.py` with pixel/bitmap font loading
    - Bordered text boxes for event notifications and choices
    - Stat change indicators (+/- arrows)
    - Scrollable text area for game output
    - _Requirements: 8.4, 8.10, 8.11_

  - [x] 12.3 Implement input handler
    - Create `rendering/input_handler.py` with strict validation
    - `get_numbered_choice(max)` — accepts only valid numbers, re-prompts on invalid
    - `get_yes_no()` — accepts only y/n (case-insensitive)
    - `get_text_input(max_length)` — character name entry
    - Never advance game state on invalid input
    - _Requirements: 8.5, 8.6, 8.7, 8.8, 8.9, 8.13_

  - [x] 12.4 Implement scene system
    - Create `rendering/scene_system.py` with context-based scene selection
    - Load PNG scenes from assets directory, scale with nearest-neighbor
    - Context routing: segment → travel scenes, landmark → landmark scenes, event → event scenes
    - Fallback to default scene on missing files
    - _Requirements: 21.1, 21.2, 21.3, 21.4, 21.5, 21.6, 21.7, 21.8, 21.9, 21.10_

- [x] 13. Wire everything together in main.py
  - [x] 13.1 Implement main menu and game loop
    - Wire `main.py` with pygame initialization, main menu (New Game, Resume, Leaderboard)
    - Implement state machine transitions: MainMenu → CharacterCreation → SegmentStart → EventFiring → LandmarkArrival → etc.
    - Connect GameEngine outputs to GameWindow rendering
    - Implement save/quit option at landmarks and during segments
    - Handle end game screen with score, rating, and ending narrative
    - _Requirements: 1.1, 1.11, 2.3, 2.5, 6.10, 8.1, 9.1, 9.2, 10.3_

  - [x] 13.3 Write integration tests for full game flow
    - Test complete segment → landmark → promotion cycle with mocked RNG
    - Test save mid-game and resume produces identical state
    - Test win path through all 5 levels
    - Test loss conditions trigger correctly during gameplay
    - _Requirements: 2.5, 6.10, 9.3_

- [x] 14. Create placeholder assets
  - [x] 14.1 Create placeholder pixel art scenes and fonts
    - Create `assets/scenes/fallback.png` (generic office interior)
    - Create placeholder PNGs for segment/, landmark/, event/ scene categories (minimum 12 scenes)
    - Include or source a pixel/bitmap font for the text renderer
    - _Requirements: 21.1, 21.7, 21.10_

- [x] 15. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties from the design document (18 total)
- Unit tests validate specific examples and edge cases
- The rendering layer (task 12) depends on all logic being complete but can be stubbed for headless testing
- Data files (task 10) can use minimal placeholder content initially and be expanded later
- Placeholder assets (task 14) enable visual testing; final pixel art provided separately by user

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2", "1.3"] },
    { "id": 2, "tasks": ["1.4", "1.5", "2.1", "10.1", "10.2", "10.3", "10.4"] },
    { "id": 3, "tasks": ["2.2", "2.3", "3.1", "3.4"] },
    { "id": 4, "tasks": ["2.4", "2.5", "3.2", "3.3", "3.5", "5.1", "5.4", "5.6"] },
    { "id": 5, "tasks": ["2.6", "5.2", "5.3", "5.5", "5.7", "6.1", "6.3", "6.5", "6.7", "6.9"] },
    { "id": 6, "tasks": ["6.2", "6.4", "6.6", "6.8", "8.1", "8.3"] },
    { "id": 7, "tasks": ["8.2", "8.4", "9.1"] },
    { "id": 8, "tasks": ["9.2", "9.3", "12.1", "12.2", "12.3", "12.4", "14.1"] },
    { "id": 9, "tasks": ["13.1"] },
    { "id": 10, "tasks": ["13.3"] }
  ]
}
```
