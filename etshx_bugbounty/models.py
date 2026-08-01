"""Data models for Bug Bounty Programs."""
from datetime import datetime
from enum import Enum, auto
from typing import List, Optional

from pydantic import BaseModel, Field, HttpUrl


class Platform(str, Enum):
    HACKERONE = "hackerone"
    BUGCROWD = "bugcrowd"
    INTIGRITI = "intigriti"
    YESWEHACK = "yeswehack"
    EXTERNAL = "external"


class ProgramType(str, Enum):
    BUG_BOUNTY = "bug_bounty"
    VDP = "vdp"
    BOTH = "both"


class ProgramCategory(str, Enum):
    SAAS = "saas"
    FINTECH = "fintech"
    HEALTHCARE = "healthcare"
    EDUCATION = "education"
    GOVERNMENT = "government"
    ECOMMERCE = "ecommerce"
    SOCIAL_MEDIA = "social_media"
    GAMING = "gaming"
    TRAVEL = "travel"
    CRYPTO = "crypto"
    IOT = "iot"
    AUTOMOTIVE = "automotive"
    TELECOMMUNICATIONS = "telecommunications"
    ENERGY = "energy"
    OTHER = "other"


class RewardRange(BaseModel):
    min_reward: Optional[int] = None
    max_reward: Optional[int] = None
    currency: str = "USD"


class ScopeItem(BaseModel):
    target: str
    scope_type: Optional[str] = None  # e.g., wildcard, single_domain, api, mobile
    instruction: Optional[str] = None
    is_in_scope: bool = True


class Program(BaseModel):
    name: str
    platform: Platform
    program_type: ProgramType
    categories: List[str] = Field(default_factory=list)
    url: HttpUrl
    rewards: Optional[RewardRange] = None
    scope: List[ScopeItem] = Field(default_factory=list)
    description: Optional[str] = None
    disclosure_policy: Optional[str] = None
    safe_harbor: Optional[str] = None  # partial, full, none
    status: str = "open"  # open, paused, closed
    launch_date: Optional[datetime] = None
    response_efficiency: Optional[float] = None  # percentage
    min_bounty: Optional[int] = None
    max_bounty: Optional[int] = None
    tags: List[str] = Field(default_factory=list)
    external_links: List[HttpUrl] = Field(default_factory=list)
    last_updated: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True
