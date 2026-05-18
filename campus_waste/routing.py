from __future__ import annotations

import heapq
from collections import defaultdict

from .models import BinState, CampusModel, RoutePlan, RouteStop


def shortest_path(model: CampusModel, start: str, goal: str) -> tuple[float, tuple[str, ...]]:
    queue: list[tuple[float, str, tuple[str, ...]]] = [(0.0, start, (start,))]
    seen: dict[str, float] = {}
    while queue:
        distance, node_id, path = heapq.heappop(queue)
        if node_id in seen and seen[node_id] <= distance:
            continue
        seen[node_id] = distance
        if node_id == goal:
            return distance, path
        for neighbor, weight in model.graph.neighbors(node_id):
            heapq.heappush(queue, (distance + weight, neighbor, path + (neighbor,)))
    raise ValueError(f"No route from {start} to {goal}")


def plan_collection_route(
    model: CampusModel,
    states: dict[str, BinState],
    threshold: float = 0.72,
    vehicle_capacity_l: float = 1600.0,
    campus_hour: int | None = None,
) -> RoutePlan:
    selected = [state for state in states.values() if state.fill_ratio >= threshold]
    if not selected:
        distance, path = shortest_path(model, model.start_node, model.consolidation_node)
        return _route_with_service_time((), path, distance, 0.0, campus_hour)

    by_node: dict[str, list[BinState]] = defaultdict(list)
    for state in selected:
        by_node[state.bin.node_id].append(state)

    ordered_nodes = _nearest_neighbor_nodes(model, model.start_node, tuple(by_node), model.consolidation_node)
    stops: list[RouteStop] = []
    collected = 0.0
    for node_id in ordered_nodes:
        node_states = sorted(by_node[node_id], key=lambda state: (-state.fill_ratio * state.bin.priority, state.bin.id))
        stop_bins: list[str] = []
        stop_liters = 0.0
        for state in node_states:
            if collected + state.fill_l > vehicle_capacity_l:
                continue
            collected += state.fill_l
            stop_liters += state.fill_l
            stop_bins.append(state.bin.id)
        if stop_bins:
            stops.append(RouteStop(node_id, tuple(stop_bins), stop_liters))

    full_path = [model.start_node]
    distance_total = 0.0
    current = model.start_node
    for node_id in [stop.node_id for stop in stops] + [model.consolidation_node]:
        distance, leg = shortest_path(model, current, node_id)
        distance_total += distance
        full_path.extend(leg[1:])
        current = node_id
    return _route_with_service_time(tuple(stops), tuple(full_path), distance_total, collected, campus_hour)


def _nearest_neighbor_nodes(model: CampusModel, start: str, nodes: tuple[str, ...], end: str) -> list[str]:
    remaining = set(nodes)
    ordered: list[str] = []
    current = start
    while remaining:
        next_node = min(
            remaining,
            key=lambda node_id: shortest_path(model, current, node_id)[0]
            + 0.25 * shortest_path(model, node_id, end)[0],
        )
        ordered.append(next_node)
        remaining.remove(next_node)
        current = next_node
    return ordered


def _route_with_service_time(
    stops: tuple[RouteStop, ...],
    path: tuple[str, ...],
    distance_m: float,
    collected_liters: float,
    campus_hour: int | None,
) -> RoutePlan:
    base_speed_m_per_min = 200.0
    penalty = 1.22 if campus_hour is not None and 8 <= campus_hour <= 10 else 1.0
    base_travel_minutes = distance_m / base_speed_m_per_min
    travel_minutes = base_travel_minutes * penalty
    service_minutes = sum(2.2 + 0.45 * len(stop.bin_ids) for stop in stops)
    traffic_delay_minutes = travel_minutes - base_travel_minutes
    return RoutePlan(
        stops=stops,
        path=path,
        distance_m=distance_m,
        collected_liters=collected_liters,
        travel_minutes=round(travel_minutes, 3),
        service_minutes=round(service_minutes, 3),
        traffic_delay_minutes=round(traffic_delay_minutes, 3),
        total_minutes=round(travel_minutes + service_minutes, 3),
    )
