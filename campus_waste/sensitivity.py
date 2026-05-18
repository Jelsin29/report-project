from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

from .analytics import summarize
from .models import CampusModel
from .simulation import SimulationConfig, run_simulation

DEFAULT_THRESHOLDS = (0.64, 0.68, 0.72, 0.76, 0.80)
DEFAULT_CAPACITIES_L = (120.0, 240.0, 480.0, 960.0, 1600.0)


def run_sensitivity(
    model: CampusModel,
    thresholds: tuple[float, ...] = DEFAULT_THRESHOLDS,
    capacities_l: tuple[float, ...] = DEFAULT_CAPACITIES_L,
    seed: int = 35,
) -> list[dict[str, float | int | str]]:
    rows: list[dict[str, float | int | str]] = []
    for threshold in thresholds:
        for capacity_l in capacities_l:
            config = SimulationConfig(
                run_id=f"thr{threshold:.2f}-cap{int(capacity_l)}",
                seed=seed,
                threshold=threshold,
                vehicle_capacity_l=capacity_l,
            )
            row = summarize(model, run_simulation(model, config))
            row["threshold"] = threshold
            row["vehicle_capacity_l"] = capacity_l
            rows.append(row)
    return rows


def aggregate_sensitivity(rows: list[dict[str, float | int | str]], field: str) -> list[dict[str, float | int | str]]:
    grouped: dict[float, list[dict[str, float | int | str]]] = defaultdict(list)
    for row in rows:
        grouped[float(row[field])].append(row)

    return [
        {
            field: key,
            "runs": len(values),
            "avg_routes": round(mean(float(row["routes"]) for row in values), 2),
            "avg_route_distance_m": round(mean(float(row["route_distance_m"]) for row in values), 2),
            "avg_total_operating_cost": round(mean(float(row["total_operating_cost"]) for row in values), 2),
            "avg_methane_kg": round(mean(float(row["methane_kg"]) for row in values), 3),
        }
        for key, values in sorted(grouped.items())
    ]


def write_sensitivity_csvs(output: str | Path, rows: list[dict[str, float | int | str]]) -> list[Path]:
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)
    threshold_rows = aggregate_sensitivity(rows, "threshold")
    capacity_rows = aggregate_sensitivity(rows, "vehicle_capacity_l")
    paths = [
        output_path / "sensitivity_summary.csv",
        output_path / "sensitivity_by_threshold.csv",
        output_path / "sensitivity_by_capacity.csv",
    ]
    _write_csv(paths[0], rows)
    _write_csv(paths[1], threshold_rows)
    _write_csv(paths[2], capacity_rows)
    return paths


def _write_csv(path: Path, rows: list[dict[str, float | int | str]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
