# models.py

from dataclasses import dataclass
from datetime import datetime

@dataclass
class MatchSummary:
    match_idx: int
    result: str
    played_at: datetime
    hero: str
    duration_s: int
    kills: int
    deaths: int
    assists: int
    rank: str
    points: str
    map: str           # renamed from map_name to map
    score: str
    banned: str = ""
    replay_id: str = ""

@dataclass
class PlayerStats:
    match_idx: int
    player: str
    hero: str
    is_self: bool
    rank: str
    kills: int
    deaths: int
    assists: int
    damage: int
    dmg_taken: int
    healing: int
