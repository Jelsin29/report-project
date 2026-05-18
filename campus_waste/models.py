from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


@dataclass(frozen=True)
class Node:
    id: str
    label: str
    x: float
    y: float


@dataclass(frozen=True)
class Edge:
    a: str
    b: str
    distance_m: float


@dataclass(frozen=True)
class Bin:
    id: str
    node_id: str
    building: str
    floor: int
    stream: str
    capacity_l: float
    base_rate_lph: float
    priority: float = 1.0


@dataclass
class BinState:
    bin: Bin
    fill_l: float = 0.0

    @property
    def fill_ratio(self) -> float:
        return min(1.0, self.fill_l / self.bin.capacity_l)

    def add(self, liters: float) -> float:
        next_fill = self.fill_l + max(0.0, liters)
        overflow_l = max(0.0, next_fill - self.bin.capacity_l)
        self.fill_l = min(self.bin.capacity_l, next_fill)
        return overflow_l

    def empty(self) -> float:
        collected = self.fill_l
        self.fill_l = 0.0
        return collected


@dataclass(frozen=True)
class Graph:
    nodes: dict[str, Node]
    edges: list[Edge]

    def neighbors(self, node_id: str) -> Iterable[tuple[str, float]]:
        for edge in self.edges:
            if edge.a == node_id:
                yield edge.b, edge.distance_m
            elif edge.b == node_id:
                yield edge.a, edge.distance_m


@dataclass(frozen=True)
class CampusModel:
    graph: Graph
    bins: list[Bin]
    start_node: str
    consolidation_node: str
    assumptions: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class RouteStop:
    node_id: str
    bin_ids: tuple[str, ...]
    expected_liters: float


@dataclass(frozen=True)
class RoutePlan:
    stops: tuple[RouteStop, ...]
    path: tuple[str, ...]
    distance_m: float
    collected_liters: float
    travel_minutes: float = 0.0
    service_minutes: float = 0.0
    traffic_delay_minutes: float = 0.0
    total_minutes: float = 0.0


@dataclass(frozen=True)
class SimulationSnapshot:
    run_id: str
    hour: int
    bin_id: str
    fill_ratio: float
    fill_l: float
    collected_l: float
    sensor_reported: bool = True
    overflow_l: float = 0.0
    uncollected_l: float = 0.0
