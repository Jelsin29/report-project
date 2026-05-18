from __future__ import annotations

from .analytics import compare_runs
from .models import CampusModel
from .simulation import SimulationConfig, SimulationResult, run_simulation


def run_batch(model: CampusModel, seeds: tuple[int, ...] = (35, 36, 37), thresholds: tuple[float, ...] = (0.68, 0.72, 0.78)) -> tuple[list[SimulationResult], list[dict[str, float | int | str]]]:
    results: list[SimulationResult] = []
    for threshold in thresholds:
        for seed in seeds:
            run_id = f"thr{threshold:.2f}-seed{seed}"
            results.append(run_simulation(model, SimulationConfig(run_id=run_id, seed=seed, threshold=threshold)))
    return results, compare_runs(model, results)
