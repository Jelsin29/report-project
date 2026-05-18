from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from statistics import mean

from .models import CampusModel
from .simulation import SimulationResult


@dataclass(frozen=True)
class CostModel:
    labour_cost_per_h: float = 18.0
    cart_wear_cost_per_km: float = 0.15
    average_speed_kmh: float = 3.5
    service_minutes_per_stop: float = 2.5
    methane_kg_per_kg_organic: float = 0.05


def summarize(model: CampusModel, result: SimulationResult) -> dict[str, float | int | str]:
    total_collected = sum(route.collected_liters for route in result.routes)
    route_distance = sum(route.distance_m for route in result.routes)
    overflow_count = sum(1 for snapshot in result.snapshots if snapshot.overflow_l > 0)
    uncollected_l = sum(snapshot.uncollected_l for snapshot in result.snapshots)
    missed_sensor_readings = sum(1 for snapshot in result.snapshots if not snapshot.sensor_reported)
    triggered_bins = {bin_id for route in result.routes for stop in route.stops for bin_id in stop.bin_ids}
    ratios = [snapshot.fill_ratio for snapshot in result.snapshots]
    by_building: dict[str, list[float]] = defaultdict(list)
    bin_building = {bin.id: bin.building for bin in model.bins}
    for snapshot in result.snapshots:
        by_building[bin_building[snapshot.bin_id]].append(snapshot.fill_ratio)
    peak_building = max(by_building, key=lambda building: mean(by_building[building]))
    cost = operating_kpis(result)
    return {
        "run_id": result.config.run_id,
        "bins": len(model.bins),
        "hours": result.config.total_hours,
        "weeks": result.config.weeks,
        "routes": len(result.routes),
        "total_collected_l": round(total_collected, 2),
        "route_distance_m": round(route_distance, 2),
        "overflow_count": overflow_count,
        "uncollected_l": round(uncollected_l, 2),
        "missed_sensor_readings": missed_sensor_readings,
        "average_fill_ratio": round(mean(ratios), 3),
        "max_fill_ratio": round(max(ratios), 3),
        "serviced_bins": len(triggered_bins),
        "peak_building": peak_building,
        "labour_hours": cost["labour_hours"],
        "labour_cost": cost["labour_cost"],
        "cart_wear_cost": cost["cart_wear_cost"],
        "total_operating_cost": cost["total_operating_cost"],
        "methane_kg": cost["methane_kg"],
    }


def compare_runs(model: CampusModel, results: list[SimulationResult]) -> list[dict[str, float | int | str]]:
    return [summarize(model, result) for result in results]


def detailed_metrics(model: CampusModel, result: SimulationResult) -> dict[str, object]:
    bin_building = {bin.id: bin.building for bin in model.bins}
    fill_by_building: dict[str, list[float]] = defaultdict(list)
    collected_by_building: dict[str, float] = defaultdict(float)
    collected_by_hour: dict[int, float] = defaultdict(float)
    collected_by_week: dict[int, float] = defaultdict(float)
    overflow_by_week: dict[int, float] = defaultdict(float)
    uncollected_by_week: dict[int, float] = defaultdict(float)
    missed_sensors_by_week: dict[int, int] = defaultdict(int)
    library_collected_by_week: dict[int, float] = defaultdict(float)
    fill_by_hour: dict[int, list[float]] = defaultdict(list)
    fill_by_week: dict[int, list[float]] = defaultdict(list)
    library_fill_by_week: dict[int, list[float]] = defaultdict(list)
    serviced_by_building: dict[str, float] = defaultdict(float)

    for snapshot in result.snapshots:
        building = bin_building[snapshot.bin_id]
        week = _week_for_hour(snapshot.hour, result.config.hours_per_week)
        fill_by_building[building].append(snapshot.fill_ratio)
        fill_by_hour[snapshot.hour].append(snapshot.fill_ratio)
        fill_by_week[week].append(snapshot.fill_ratio)
        collected_by_hour[snapshot.hour] += snapshot.collected_l
        collected_by_week[week] += snapshot.collected_l
        overflow_by_week[week] += snapshot.overflow_l
        uncollected_by_week[week] += snapshot.uncollected_l
        if not snapshot.sensor_reported:
            missed_sensors_by_week[week] += 1
        collected_by_building[building] += snapshot.collected_l
        if building == "library":
            library_fill_by_week[week].append(snapshot.fill_ratio)
            library_collected_by_week[week] += snapshot.collected_l

    for route in result.routes:
        for stop in route.stops:
            for bin_id in stop.bin_ids:
                serviced_by_building[bin_building[bin_id]] += 1

    building_mean_fill = {
        building: round(mean(values), 3)
        for building, values in fill_by_building.items()
    }
    hourly_fill = {
        hour: round(mean(values), 3)
        for hour, values in sorted(fill_by_hour.items())
    }
    hourly_collection = {
        hour: round(collected_by_hour.get(hour, 0.0), 2)
        for hour in range(result.config.total_hours)
    }
    weekly_fill = {
        week: round(mean(fill_by_week.get(week, [0.0])), 3)
        for week in range(1, result.config.weeks + 1)
    }
    weekly_collection = {
        week: round(collected_by_week.get(week, 0.0), 2)
        for week in range(1, result.config.weeks + 1)
    }
    weekly_overflow = {
        week: round(overflow_by_week.get(week, 0.0), 2)
        for week in range(1, result.config.weeks + 1)
    }
    weekly_uncollected = {
        week: round(uncollected_by_week.get(week, 0.0), 2)
        for week in range(1, result.config.weeks + 1)
    }
    weekly_missed_sensors = {
        week: missed_sensors_by_week.get(week, 0)
        for week in range(1, result.config.weeks + 1)
    }
    weekly_library_fill = {
        week: round(mean(library_fill_by_week.get(week, [0.0])), 3)
        for week in range(1, result.config.weeks + 1)
    }
    weekly_library_collection = {
        week: round(library_collected_by_week.get(week, 0.0), 2)
        for week in range(1, result.config.weeks + 1)
    }
    building_total_collection = {
        building: round(collected_by_building.get(building, 0.0), 2)
        for building in sorted(fill_by_building)
    }
    peak_hour = max(hourly_fill, key=hourly_fill.get)
    busiest_collection_hour = max(hourly_collection, key=hourly_collection.get)
    peak_week = max(weekly_collection, key=weekly_collection.get)
    peak_library_week = max(weekly_library_collection, key=weekly_library_collection.get)

    return {
        "summary": summarize(model, result),
        "operating_kpis": operating_kpis(result),
        "building_mean_fill": building_mean_fill,
        "hourly_fill": hourly_fill,
        "hourly_collection": hourly_collection,
        "weekly_fill": weekly_fill,
        "weekly_collection": weekly_collection,
        "weekly_overflow": weekly_overflow,
        "weekly_uncollected": weekly_uncollected,
        "weekly_missed_sensors": weekly_missed_sensors,
        "weekly_library_fill": weekly_library_fill,
        "weekly_library_collection": weekly_library_collection,
        "building_total_collection": building_total_collection,
        "peak_hour": peak_hour,
        "peak_week": peak_week,
        "peak_library_week": peak_library_week,
        "busiest_collection_hour": busiest_collection_hour,
        "serviced_by_building": dict(sorted(serviced_by_building.items())),
    }


def operating_kpis(result: SimulationResult, cost_model: CostModel = CostModel()) -> dict[str, float]:
    distance_km = sum(route.distance_m for route in result.routes) / 1000
    stops = sum(len(route.stops) for route in result.routes)
    travel_minutes = sum(route.travel_minutes for route in result.routes)
    service_minutes = sum(route.service_minutes for route in result.routes)
    traffic_delay_minutes = sum(route.traffic_delay_minutes for route in result.routes)
    if not travel_minutes and cost_model.average_speed_kmh:
        travel_minutes = distance_km / cost_model.average_speed_kmh * 60
    if not service_minutes:
        service_minutes = stops * cost_model.service_minutes_per_stop
    labour_hours = (travel_minutes + service_minutes) / 60
    labour_cost = labour_hours * cost_model.labour_cost_per_h
    cart_wear_cost = distance_km * cost_model.cart_wear_cost_per_km
    # Methane estimation from organic waste accumulation
    total_organic_collected = sum(
        stop.expected_liters
        for route in result.routes
        for stop in route.stops
        if any("organic" in bid for bid in stop.bin_ids)
    )
    methane_kg = total_organic_collected * 0.001 * cost_model.methane_kg_per_kg_organic
    return {
        "route_distance_km": round(distance_km, 3),
        "labour_hours": round(labour_hours, 1),
        "route_travel_minutes": round(travel_minutes, 2),
        "stop_service_minutes": round(service_minutes, 2),
        "traffic_delay_minutes": round(traffic_delay_minutes, 2),
        "labour_cost": round(labour_cost, 2),
        "cart_wear_cost": round(cart_wear_cost, 2),
        "total_operating_cost": round(labour_cost + cart_wear_cost, 2),
        "methane_kg": round(methane_kg, 2),
    }


def _week_for_hour(hour: int, hours_per_week: int) -> int:
    return hour // hours_per_week + 1
