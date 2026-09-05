"""
Tuning values, thresholds, and multipliers for Corporate Trail.

All game balance constants are centralized here for easy adjustment.
Values are derived from the design document's probability calculation,
segment travel, scoring, and progression systems.
"""

from enum import Enum


# =============================================================================
# Event System — Base Fire Probabilities (Requirement 13.1)
# Sum at base = 1.0 → expected ~1.0 events per segment (some miss)
# At Sustainable (1.0x): ~1-2 events
# At Hustle (1.5x): ~2-3 events
# At Crunch (2.0x): ~3-4 events
# =============================================================================

BASE_FIRE_PROBABILITIES: dict[str, float] = {
    "leadership": 0.20,
    "social": 0.15,
    "project": 0.25,
    "hr": 0.15,
    "political": 0.10,
    "organizational": 0.15,
}

# Maximum fire probability per category (Requirement 13.9)
MAX_FIRE_PROBABILITY: float = 0.80


# =============================================================================
# Pace Settings (Requirements 11.2, 11.3, 11.4)
# =============================================================================

PACE_WEEKS: dict[str, int] = {
    "sustainable": 4,
    "hustle": 3,
    "crunch": 2,
}

PACE_ENERGY_DRAIN: dict[str, int] = {
    "sustainable": 3,
    "hustle": 10,
    "crunch": 20,
}

PACE_MORALE_DRAIN: dict[str, int] = {
    "sustainable": 0,
    "hustle": 5,
    "crunch": 15,
}

PACE_MULTIPLIERS: dict[str, float] = {
    "sustainable": 1.0,
    "hustle": 1.5,
    "crunch": 2.0,
}


# =============================================================================
# Work-Life Balance Modifiers (Requirements 18.2, 18.3, 18.4)
# Applied additively to pace effects
# =============================================================================

WLB_MORALE_MODIFIER: dict[str, int] = {
    "generous_pto": -10,   # Reduces morale drain by 10
    "standard": 0,
    "all_in": 10,          # Increases morale drain by 10
}

WLB_ENERGY_MODIFIER: dict[str, int] = {
    "generous_pto": 12,    # Recovers 12 energy per segment
    "standard": 5,         # Recovers 5 energy per segment
    "all_in": -5,          # Loses 5 additional energy per segment
}

WLB_REPUTATION_GAIN_MODIFIER: dict[str, float] = {
    "generous_pto": -0.25,  # -25% reputation gain from events
    "standard": 0.0,
    "all_in": 0.25,         # +25% reputation gain from events
}


# =============================================================================
# Consecutive Streak Penalties
# =============================================================================

# Additional morale penalty per segment when crunch >= 3 consecutive (Req 11.8)
CONSECUTIVE_CRUNCH_MORALE_PENALTY: int = 5
CONSECUTIVE_CRUNCH_THRESHOLD: int = 3

# WLB streak thresholds for event probability modifiers (Req 18.6, 18.7)
WLB_STREAK_THRESHOLD: int = 4
WLB_ALL_IN_HR_MODIFIER: float = 0.10
WLB_GENEROUS_PTO_POLITICAL_MODIFIER: float = 0.10


# =============================================================================
# State-Dependent Event Probability Modifiers (Requirements 13.3-13.7)
# =============================================================================

# HR category +0.15 when morale < 30
STATE_HR_MORALE_THRESHOLD: int = 30
STATE_HR_MORALE_MODIFIER: float = 0.15

# Organizational category +0.15 when budget < 20
STATE_ORG_BUDGET_THRESHOLD: int = 20
STATE_ORG_BUDGET_MODIFIER: float = 0.15

# Political category +0.10 when reputation > 70
STATE_POLITICAL_REP_THRESHOLD: int = 70
STATE_POLITICAL_REP_MODIFIER: float = 0.10

# Project category +0.10 when energy < 25
STATE_PROJECT_ENERGY_THRESHOLD: int = 25
STATE_PROJECT_ENERGY_MODIFIER: float = 0.10

# Leadership category +0.10 when network < 3
STATE_LEADERSHIP_NETWORK_THRESHOLD: int = 3
STATE_LEADERSHIP_NETWORK_MODIFIER: float = 0.10


# =============================================================================
# Resource Bounds (Requirement 4.1)
# =============================================================================

MORALE_MIN: int = 0
MORALE_MAX: int = 100

ENERGY_MIN: int = 0
ENERGY_MAX: int = 100

REPUTATION_MIN: int = 0
REPUTATION_MAX: int = 100

NETWORK_MIN: int = 0
NETWORK_MAX: int = 10

BUDGET_MIN: int = 0
BUDGET_MAX: int = 100


# =============================================================================
# Promotion Thresholds (Requirement 7.1)
# =============================================================================

PROMOTION_REPUTATION_THRESHOLD: int = 60   # Must be > 60
PROMOTION_NETWORK_THRESHOLD: int = 3       # Must be >= 3
PROMOTION_LANDMARKS_THRESHOLD: int = 3     # Must have >= 3 landmarks at level

# Promotion bonuses (Requirement 7.4)
PROMOTION_MORALE_BONUS: int = 10
PROMOTION_BUDGET_BONUS: int = 5


# =============================================================================
# Scoring System (Requirements 20.1-20.8)
# =============================================================================

# Resource point multipliers
SCORE_MORALE_MULTIPLIER: int = 2
SCORE_ENERGY_MULTIPLIER: int = 1
SCORE_REPUTATION_MULTIPLIER: int = 3
SCORE_NETWORK_MULTIPLIER: int = 50
SCORE_BUDGET_MULTIPLIER: int = 1

# Milestone bonuses
SCORE_LANDMARK_BONUS: int = 100
SCORE_LEVEL_BONUS: int = 500
SCORE_SIDE_QUEST_BONUS: int = 25
SCORE_CHALLENGE_BONUS: int = 75

# Speed bonuses (Requirement 20.6)
SPEED_BONUS_THRESHOLD_FAST: int = 190     # Under 190 weeks
SPEED_BONUS_FAST: int = 500
SPEED_BONUS_THRESHOLD_MEDIUM: int = 215   # Under 215 weeks
SPEED_BONUS_MEDIUM: int = 300
SPEED_BONUS_THRESHOLD_SLOW: int = 235     # Under 235 weeks
SPEED_BONUS_SLOW: int = 100

# Education multipliers (Requirement 20.7)
# Harder starting conditions = higher multiplier for scoring
EDUCATION_SCORE_MULTIPLIERS: dict[str, float] = {
    "master": 1.0,
    "bachelor": 1.5,
    "associate": 2.0,
    "high_school": 3.0,
}


# =============================================================================
# Corporate Rating Thresholds (Requirement 20.10)
# =============================================================================

RATING_THRESHOLDS: list[tuple[int, str]] = [
    (20000, "C-Suite Legend"),
    (10000, "Vice President"),
    (5000, "Middle Manager"),
    (2500, "Cubicle Dweller"),
    (1000, "Coffee Runner"),
    (0, "Unpaid Intern"),
]


# =============================================================================
# Loss Conditions (Requirements 6.4, 6.5)
# =============================================================================

# Layoff: combined network + reputation below this = laid off
LAYOFF_COMBINED_THRESHOLD: int = 50

# Career plateau: exceed this many weeks without reaching level 5
CAREER_PLATEAU_WEEKS: int = 240

# Voluntary quit: morale below this threshold shows quit option
QUIT_MORALE_THRESHOLD: int = 20


# =============================================================================
# Final Path (Requirement 17.3, 17.4)
# =============================================================================

# Internal Promotion (Path A) criteria
INTERNAL_PROMOTION_REP_THRESHOLD: int = 70
INTERNAL_PROMOTION_NETWORK_THRESHOLD: int = 5
INTERNAL_PROMOTION_BUDGET_THRESHOLD: int = 40

# Jump Ship (Path B) probability calculation
JUMP_SHIP_BASE_PROBABILITY: float = 0.40
JUMP_SHIP_NETWORK_BONUS_PER_POINT: float = 0.02  # Per network above 5
JUMP_SHIP_NETWORK_BASELINE: int = 5
JUMP_SHIP_REP_BONUS_PER_POINT: float = 0.01      # Per rep above 60
JUMP_SHIP_REP_BASELINE: int = 60
JUMP_SHIP_MAX_PROBABILITY: float = 0.80


# =============================================================================
# Thriving Bonus (Requirement 4.3)
# =============================================================================

THRIVING_BONUS_MULTIPLIER: float = 0.25  # 25% boost to positive gains


# =============================================================================
# Event Resolution (Requirement 5.1)
# =============================================================================

PRIMARY_OUTCOME_PROBABILITY: float = 0.70
SECONDARY_OUTCOME_PROBABILITY: float = 0.30


# =============================================================================
# Energy Exhaustion (Requirement 11.7)
# =============================================================================

ENERGY_EXHAUSTION_REST_WEEKS: int = 1
ENERGY_EXHAUSTION_RECOVERY: int = 30


# =============================================================================
# Resupply Actions (Requirements 12.2-12.5)
# =============================================================================

RESUPPLY_NETWORK_GAIN: int = 1
RESUPPLY_NETWORK_WEEKS: int = 1

RESUPPLY_BUDGET_GAIN: int = 15
RESUPPLY_BUDGET_REP_THRESHOLD: int = 40  # Must be > 40

RESUPPLY_PTO_MORALE_GAIN: int = 20
RESUPPLY_PTO_ENERGY_GAIN: int = 25
RESUPPLY_PTO_WEEKS: int = 2


# =============================================================================
# Side Quests (Requirements 15.2, 15.4, 15.5)
# =============================================================================

SIDE_QUEST_DIMINISHING_THRESHOLD: int = 2   # 50% reward at 2+ completions
SIDE_QUEST_DISABLED_THRESHOLD: int = 4      # Disabled at 4+ completions
SIDE_QUEST_DIMINISHING_FACTOR: float = 0.50


# =============================================================================
# Favor Exchange (Requirements 19.1, 19.4, 19.5)
# =============================================================================

FAVOR_EXCHANGE_BASE_OFFER_PROBABILITY: float = 0.90
FAVOR_EXCHANGE_NETWORK_BONUS_PER_POINT: float = 0.02  # Per network > 3
FAVOR_EXCHANGE_NETWORK_BASELINE: int = 3
FAVOR_EXCHANGE_MAX_OFFER_PROBABILITY: float = 0.98

# Multiplier ranges for exchange rates
FAVOR_EXCHANGE_MULTIPLIER_LOW: float = 0.5
FAVOR_EXCHANGE_MULTIPLIER_HIGH: float = 2.0
FAVOR_EXCHANGE_HIGH_NETWORK_MULTIPLIER_LOW: float = 0.7
FAVOR_EXCHANGE_HIGH_NETWORK_MULTIPLIER_HIGH: float = 2.2
FAVOR_EXCHANGE_HIGH_NETWORK_THRESHOLD: int = 5


# =============================================================================
# Landmark Challenge (Requirements 14.4, 14.5)
# =============================================================================

# Network > 6 reduces failure probability by 30% (Req 14.4)
CHALLENGE_NETWORK_DISCOUNT_THRESHOLD: int = 6
CHALLENGE_NETWORK_DISCOUNT: float = 0.30

# Budget > 60 unlocks premium safe approach (Req 14.5)
CHALLENGE_PREMIUM_BUDGET_THRESHOLD: int = 60


# =============================================================================
# Progression Structure (Requirement 2.1)
# =============================================================================

LANDMARKS_PER_LEVEL: int = 4
CAREER_LEVEL_MIN: int = 1
CAREER_LEVEL_MAX: int = 5  # Executive = win

# Event cooldown (Requirement 3.10)
EVENT_COOLDOWN_SEGMENTS: int = 3


# =============================================================================
# Coworker Advice (Requirement 16.8)
# =============================================================================

COWORKER_ADVICE_COOLDOWN_LANDMARKS: int = 3


# =============================================================================
# Leaderboard (Requirements 20.12)
# =============================================================================

LEADERBOARD_MAX_ENTRIES: int = 10


# =============================================================================
# Event Difficulty Scaling
# =============================================================================

# Scale factor: 1.0 at level 1, increases 0.25 per level
EVENT_DIFFICULTY_SCALE_BASE: float = 1.0
EVENT_DIFFICULTY_SCALE_PER_LEVEL: float = 0.25
