from __future__ import annotations

import random
from dataclasses import dataclass

from .models import BinState, CampusModel, RoutePlan, SimulationSnapshot
from .routing import plan_collection_route


@dataclass(frozen=True)
class SimulationConfig:
    run_id: str = "default"
    seed: int = 35
    hours: int | None = None
    weeks: int = 14
    days_per_week: int = 7
    operating_hours_per_day: int = 12
    threshold: float = 0.72
    vehicle_capacity_l: float = 1600.0
    sensor_noise: float = 0.025
    sensor_failure_rate: float = 0.018
    overflow_margin: float = 0.05
    demand_stress_multiplier: float = 1.0

    @property
    def hours_per_week(self) -> int:
        return self.days_per_week * self.operating_hours_per_day

    @property
    def total_hours(self) -> int:
        if self.hours is not None:
            return self.hours
        return self.weeks * self.hours_per_week


@dataclass(frozen=True)
class SimulationResult:
    config: SimulationConfig
    snapshots: tuple[SimulationSnapshot, ...]
    routes: tuple[RoutePlan, ...]


def run_simulation(model: CampusModel, config: SimulationConfig) -> SimulationResult:
    rng = random.Random(config.seed)
    states = {bin.id: BinState(bin=bin, fill_l=rng.uniform(0.05, 0.22) * bin.capacity_l) for bin in model.bins}
    demand_drift = {bin.id: rng.gauss(0.0, 0.04) for bin in model.bins}
    snapshots: list[SimulationSnapshot] = []
    routes: list[RoutePlan] = []
    for hour in range(config.total_hours):
        week = _week_for_hour(hour, config)
        campus_hour = 8 + (hour % config.operating_hours_per_day)
        overflow_by_bin: dict[str, float] = {}
        uncollected_by_bin: dict[str, float] = {}
        for state in states.values():
            drift = _next_demand_drift(demand_drift[state.bin.id], rng)
            demand_drift[state.bin.id] = drift
            growth = _hourly_growth(state, week, campus_hour, rng, drift) * config.demand_stress_multiplier
            overflow_l = state.add(growth)
            if overflow_l:
                uncollected_by_bin[state.bin.id] = overflow_l
                if overflow_l >= state.bin.capacity_l * config.overflow_margin:
                    overflow_by_bin[state.bin.id] = overflow_l

        sensor_reported_by_bin = {
            bin_id: rng.random() >= config.sensor_failure_rate
            for bin_id in states
        }
        reported_states = {
            bin_id: state
            for bin_id, state in states.items()
            if sensor_reported_by_bin[bin_id]
        }
        route = plan_collection_route(model, reported_states, config.threshold, config.vehicle_capacity_l, campus_hour)
        collected_by_bin: dict[str, float] = {}
        if route.stops:
            routes.append(route)
            for stop in route.stops:
                for bin_id in stop.bin_ids:
                    collected_by_bin[bin_id] = states[bin_id].empty()

        for bin_id, state in states.items():
            sensor_reported = sensor_reported_by_bin[bin_id]
            measured_ratio = state.fill_ratio
            if sensor_reported:
                measured_ratio = max(0.0, min(1.0, state.fill_ratio + rng.gauss(0.0, config.sensor_noise)))
            snapshots.append(
                SimulationSnapshot(
                    run_id=config.run_id,
                    hour=hour,
                    bin_id=bin_id,
                    fill_ratio=measured_ratio,
                    fill_l=state.fill_l,
                    collected_l=collected_by_bin.get(bin_id, 0.0),
                    sensor_reported=sensor_reported,
                    overflow_l=overflow_by_bin.get(bin_id, 0.0),
                    uncollected_l=uncollected_by_bin.get(bin_id, 0.0),
                )
            )

    final_capacity_l = sum(state.fill_l for state in states.values()) + 1.0
    final_route = plan_collection_route(model, states, threshold=0.01, vehicle_capacity_l=final_capacity_l)
    if final_route.stops:
        routes.append(final_route)
        for stop in final_route.stops:
            for bin_id in stop.bin_ids:
                states[bin_id].empty()
    return SimulationResult(config, tuple(snapshots), tuple(routes))


def week_presence_multiplier(week: int, building: str) -> float:
    if week in {7, 14}:
        return 1.58 if building == "library" else 1.38
    if week == 1:
        return 1.14
    if week in {6, 13} and building == "library":
        return 1.42
    return 0.88


def _week_for_hour(hour: int, config: SimulationConfig) -> int:
    return min(config.weeks, hour // config.hours_per_week + 1)


def _hourly_growth(state: BinState, week: int, hour: int, rng: random.Random, demand_drift: float) -> float:
    building = state.bin.building
    if building == "yemekhane":
        multiplier = 3.6 if 11 <= hour <= 16 else 0.35
    elif building == "library":
        multiplier = 1.35 if 10 <= hour <= 19 else 0.55
    elif building == "main":
        multiplier = 1.45 if 9 <= hour <= 17 else 0.45
    else:
        multiplier = 0.78 if 9 <= hour <= 17 else 0.28
    hourly_shock = rng.uniform(0.9, 1.12)
    stochastic_multiplier = max(0.35, 1.0 + demand_drift) * hourly_shock
    return state.bin.base_rate_lph * multiplier * week_presence_multiplier(week, building) * stochastic_multiplier


def _next_demand_drift(previous: float, rng: random.Random) -> float:
    return max(-0.32, min(0.38, 0.82 * previous + rng.gauss(0.0, 0.065)))
