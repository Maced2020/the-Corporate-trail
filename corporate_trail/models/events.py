"""
Event-related enums and dataclasses for Corporate Trail.

Defines the core game enums (Education, Pace, WorkLifeBalance, EventCategory)
and the data structures for corporate events, choices, and outcomes.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# =============================================================================
# Core Game Enums
# =============================================================================


class Education(Enum):
    """Player's educational background — affects starting stats and scoring."""
    HIGH_SCHOOL = "high_school"
    ASSOCIATE = "associate"
    BACHELOR = "bachelor"
    MASTER = "master"


class Pace(Enum):
    """Work intensity for a segment — affects speed, drain, and event frequency."""
    SUSTAINABLE = "sustainable"
    HUSTLE = "hustle"
    CRUNCH = "crunch"


class WorkLifeBalance(Enum):
    """
    Player-configurable WLB setting — affects Morale drain and Energy recovery
    independently from Pace. Mirrors Oregon Trail's rations system.
    """
    GENEROUS_PTO = "generous_pto"
    STANDARD = "standard"
    ALL_IN = "all_in"


class EventCategory(Enum):
    """
    Six corporate event categories, each with independent fire probability.
    Mirrors the RE() hazard array in the original Oregon Trail.
    """
    LEADERSHIP = "leadership"
    SOCIAL = "social"
    PROJECT = "project"
    HR = "hr"
    POLITICAL = "political"
    ORGANIZATIONAL = "organizational"


# =============================================================================
# Event Data Structures
# =============================================================================


@dataclass
class EventChoice:
    """
    A single response option for a corporate event.

    Each choice has a primary outcome (70% chance) and secondary outcome (30%).
    Some choices are gated behind resource or education requirements.
    """
    description: str
    primary_outcome: dict[str, int] = field(default_factory=dict)
    secondary_outcome: dict[str, int] = field(default_factory=dict)
    requires_budget: Optional[int] = None
    requires_education: Optional[Education] = None
    requires_reputation: Optional[int] = None
    primary_narrative: str = ""
    secondary_narrative: str = ""


@dataclass
class CorporateEvent:
    """
    A corporate event that can fire during a segment.

    Events belong to a category, have a narrative description with humor,
    and offer 2-4 response choices with distinct trade-offs.
    """
    id: str
    name: str
    category: EventCategory
    description: str
    choices: list[EventChoice] = field(default_factory=list)
    difficulty_level: int = 1  # 1-5, scales with career level
    scene_key: str = ""


@dataclass
class FiredEvent:
    """
    An event that has been selected to fire during a segment.

    Produced by the event system's independent probability checks.
    """
    event: CorporateEvent
    category: EventCategory


@dataclass
class EventOutcome:
    """
    The resolved outcome of a player's choice on an event.

    Contains the resource deltas applied and whether the primary
    or secondary outcome was triggered.
    """
    deltas: dict[str, int] = field(default_factory=dict)
    was_primary: bool = True
    narrative: str = ""
