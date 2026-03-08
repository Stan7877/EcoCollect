from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class GeoPoint:
    id: str
    name: str
    lat: float
    lng: float
    number_of_bins: int = 2
    total_weight_kg: float = 0.0
    demand_kg: float = 0.0
    urgency: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Truck:
    id: str
    capacity_kg: float
    zone_ids: list[str]
    speed_mps: float


@dataclass
class Zone:
    id: str
    point_ids: list[str]
    expected_load_kg: float


@dataclass
class TimeSlot:
    id: str
    start_hour: int
    end_hour: int


@dataclass
class SimulationEvent:
    type: str
    severity: str
    point_id: str | None = None
    truck_id: str | None = None
    detail: str = ""


@dataclass
class PipelineState:
    initialized: bool = False
    errors: list[str] = field(default_factory=list)
    niveau1: dict[str, Any] | None = None
    niveau2: dict[str, Any] | None = None
    niveau3: dict[str, Any] | None = None
    niveau4: dict[str, Any] | None = None
    niveau5: dict[str, Any] | None = None


@dataclass
class RuntimeSimulationState:
    running: bool = False
    speed_multiplier: int = 1
    elapsed_seconds: float = 0.0
    truck_positions: dict[str, dict[str, float]] = field(default_factory=dict)
