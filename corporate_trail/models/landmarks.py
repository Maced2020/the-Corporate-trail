"""
Landmark-related dataclasses for Corporate Trail.

Defines the data structures for landmarks, landmark challenges,
and challenge approaches. Landmarks are the major corporate milestones
that the player travels toward — equivalent to forts and landmarks
on the Oregon Trail.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Landmark:
    """
    A major corporate milestone that the player travels toward.

    Each career level has 4 landmarks. Types include quarterly reviews,
    product launches, all-hands, reorgs, etc.
    """
    id: str
    name: str
    landmark_type: str  # "quarterly_planning", "product_launch", etc.
    description: str
    career_level: int
    has_challenge: bool = False
    scene_key: str = ""


@dataclass
class ChallengeApproach:
    """
    A single approach option for a landmark challenge.

    Each approach has a risk level, resource cost, time trade-off,
    and probability-based success/failure outcomes. Mirrors Oregon Trail's
    river crossing choices (ford, caulk, ferry, Indian guide).
    """
    description: str
    risk_level: str = "medium"  # "low", "medium", "high"
    resource_cost: dict[str, int] = field(default_factory=dict)
    time_cost: int = 0  # Weeks spent
    base_failure_probability: float = 0.0
    success_reward: dict[str, int] = field(default_factory=dict)
    failure_penalty: dict[str, int] = field(default_factory=dict)
    requires_budget: Optional[int] = None  # Premium option gate
    network_discount: bool = False  # Network > 6 reduces failure prob by 30%


@dataclass
class LandmarkChallenge:
    """
    A mandatory high-stakes encounter at certain landmarks.

    Offers 3-5 approach options with varying risk, cost, and time trade-offs.
    Mirrors Oregon Trail's river crossings. Approximately one challenge
    appears for every 2-3 landmarks along the career track.
    """
    id: str
    name: str
    description: str
    approaches: list[ChallengeApproach] = field(default_factory=list)
