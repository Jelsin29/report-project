from __future__ import annotations

import csv
from pathlib import Path

from .analytics import operating_kpis, summarize
from .models import CampusModel
from .simulation import SimulationConfig, SimulationResult, run_simulation


def risky_policy_config() -> SimulationConfig:
    return SimulationConfig(
        run_id="risky-policy",
        threshold=0.95,
        vehicle_capacity_l=180.0,
        sensor_failure_rate=0.18,
        demand_stress_multiplier=1.25,
    )


def run_policy_comparison(
    model: CampusModel,
    baseline_result: SimulationResult | None = None,
) -> tuple[SimulationResult, SimulationResult, list[dict[str, float | int | str]]]:
    baseline = baseline_result or run_simulation(model, SimulationConfig())
    risky = run_simulation(model, risky_policy_config())
    return baseline, risky, policy_comparison_rows(model, baseline, risky)


def policy_comparison_rows(
    model: CampusModel,
    baseline: SimulationResult,
    risky: SimulationResult,
) -> list[dict[str, float | int | str]]:
    return [
        _comparison_row(model, "baseline", baseline),
        _comparison_row(model, "risky", risky),
    ]


def write_policy_comparison_csv(output: str | Path, rows: list[dict[str, float | int | str]]) -> Path:
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)
    path = output_path / "policy_comparison.csv"
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path


def _comparison_row(model: CampusModel, scenario: str, result: SimulationResult) -> dict[str, float | int | str]:
    summary = summarize(model, result)
    kpis = operating_kpis(result)
    return {
        "scenario": scenario,
        "run_id": result.config.run_id,
        "threshold": result.config.threshold,
        "vehicle_capacity_l": result.config.vehicle_capacity_l,
        "sensor_failure_rate": result.config.sensor_failure_rate,
        "demand_stress_multiplier": result.config.demand_stress_multiplier,
        "routes": summary["routes"],
        "overflow_count": summary["overflow_count"],
        "uncollected_l": summary["uncollected_l"],
        "missed_sensor_readings": summary["missed_sensor_readings"],
        "total_collected_l": summary["total_collected_l"],
        "route_distance_m": summary["route_distance_m"],
        "route_travel_minutes": kpis["route_travel_minutes"],
        "stop_service_minutes": kpis["stop_service_minutes"],
        "traffic_delay_minutes": kpis["traffic_delay_minutes"],
        "total_operating_cost": summary["total_operating_cost"],
        "methane_kg": summary["methane_kg"],
    }
