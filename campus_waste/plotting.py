from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from .analytics import detailed_metrics
from .models import CampusModel, RoutePlan
from .sensitivity import aggregate_sensitivity
from .simulation import SimulationResult


def write_core_png_figures(output: str | Path, model: CampusModel, result: SimulationResult) -> list[Path]:
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)
    metrics = detailed_metrics(model, result)
    route = result.routes[-1] if result.routes else None
    figures = [
        _write_topology(output_path / "campus_topology.png", model, route),
        _write_bar_chart(
            output_path / "weekly_collection.png",
            "Campus-wide Weekly Collection",
            {f"W{week}": liters for week, liters in metrics["weekly_collection"].items()},
            "Collected liters",
            "#b45309",
        ),
        _write_bar_chart(
            output_path / "library_weekly_collection.png",
            "Library Weekly Collection",
            {f"W{week}": liters for week, liters in metrics["weekly_library_collection"].items()},
            "Collected liters",
            "#4f46e5",
        ),
        _write_bar_chart(
            output_path / "building_collection.png",
            "Building Pressure by Collected Liters",
            metrics["building_total_collection"],
            "Collected liters",
            "#0f766e",
        ),
        _write_bar_chart(
            output_path / "service_pressure.png",
            "Service Pressure by Building",
            metrics["serviced_by_building"],
            "Serviced bin pickups",
            "#7c3aed",
        ),
        _write_bar_chart(
            output_path / "realism_risk.png",
            "Realism Risk Signals",
            {
                "overflow L": sum(metrics["weekly_overflow"].values()),
                "uncollected L": sum(metrics["weekly_uncollected"].values()),
                "missed readings": sum(metrics["weekly_missed_sensors"].values()),
            },
            "Count or liters",
            "#be123c",
        ),
    ]
    return figures


def write_sensitivity_png_figures(output: str | Path, rows: list[dict[str, float | int | str]]) -> list[Path]:
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)
    by_threshold = aggregate_sensitivity(rows, "threshold")
    by_capacity = aggregate_sensitivity(rows, "vehicle_capacity_l")
    return [
        _write_line_chart(
            output_path / "sensitivity_threshold_distance_cost.png",
            "Service Threshold Sensitivity",
            [float(row["threshold"]) for row in by_threshold],
            {
                "Distance (km)": [float(row["avg_route_distance_m"]) / 1000 for row in by_threshold],
                "Cost": [float(row["avg_total_operating_cost"]) for row in by_threshold],
            },
            "Threshold",
            "Average value",
        ),
        _write_line_chart(
            output_path / "sensitivity_capacity_routes_co2.png",
            "Vehicle Capacity Sensitivity",
            [float(row["vehicle_capacity_l"]) for row in by_capacity],
            {
                "Routes": [float(row["avg_routes"]) for row in by_capacity],
                "Metan kg": [float(row["avg_methane_kg"]) for row in by_capacity],
            },
            "Vehicle capacity (L)",
            "Average value",
        ),
    ]


def write_policy_comparison_png(output: str | Path, rows: list[dict[str, float | int | str]]) -> Path:
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)
    baseline, risky = rows
    return _write_grouped_bar_chart(
        output_path / "policy_comparison.png",
        "Baseline vs Risky Policy",
        [str(baseline["scenario"]), str(risky["scenario"])],
        {
            "overflow events": [float(baseline["overflow_count"]), float(risky["overflow_count"])],
            "uncollected L": [float(baseline["uncollected_l"]), float(risky["uncollected_l"])],
            "missed readings": [float(baseline["missed_sensor_readings"]), float(risky["missed_sensor_readings"])],
        },
        "Count or liters",
    )


def _write_topology(path: Path, model: CampusModel, route: RoutePlan | None) -> Path:
    route_edges = set()
    if route:
        route_edges = {tuple(sorted(pair)) for pair in zip(route.path, route.path[1:])}

    fig, ax = plt.subplots(figsize=(12, 8), dpi=160)
    ax.set_facecolor("#f7f3ea")
    fig.patch.set_facecolor("#f7f3ea")
    for edge in model.graph.edges:
        a = model.graph.nodes[edge.a]
        b = model.graph.nodes[edge.b]
        is_route = tuple(sorted((edge.a, edge.b))) in route_edges
        ax.plot(
            [a.x, b.x],
            [a.y, b.y],
            color="#c2410c" if is_route else "#9aa5b1",
            linewidth=3.0 if is_route else 1.4,
            zorder=1,
        )
    for node in model.graph.nodes.values():
        is_consolidation = node.id == model.consolidation_node
        ax.scatter(node.x, node.y, s=90, color="#166534" if is_consolidation else "#1d4ed8", zorder=2)
        ax.text(node.x + 8, node.y - 8, node.label, fontsize=8, color="#111827", zorder=3)
    ax.set_title("IMU North Campus Internal Waste Topology", fontsize=15, weight="bold")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.invert_yaxis()
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def _write_bar_chart(path: Path, title: str, values: dict[str, float], ylabel: str, color: str) -> Path:
    labels = list(values)
    numbers = [float(values[label]) for label in labels]
    width = max(8.0, len(labels) * 0.72)
    fig, ax = plt.subplots(figsize=(width, 5.2), dpi=160)
    fig.patch.set_facecolor("#f8fafc")
    ax.set_facecolor("#f8fafc")
    bars = ax.bar(labels, numbers, color=color, edgecolor="#1f2937", linewidth=0.5)
    ax.set_title(title, fontsize=14, weight="bold")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color="#cbd5e1", linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)
    ax.bar_label(bars, labels=[_format_number(value) for value in numbers], padding=3, fontsize=8)
    ax.tick_params(axis="x", labelrotation=35)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def _write_line_chart(path: Path, title: str, x_values: list[float], series: dict[str, list[float]], xlabel: str, ylabel: str) -> Path:
    fig, ax = plt.subplots(figsize=(9.5, 5.6), dpi=160)
    fig.patch.set_facecolor("#f8fafc")
    ax.set_facecolor("#f8fafc")
    colors = ("#0f766e", "#b45309", "#4f46e5")
    for index, (label, values) in enumerate(series.items()):
        ax.plot(x_values, values, marker="o", linewidth=2.4, color=colors[index % len(colors)], label=label)
    ax.set_title(title, fontsize=14, weight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(color="#cbd5e1", linewidth=0.8, alpha=0.8)
    ax.legend(frameon=False)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def _write_grouped_bar_chart(path: Path, title: str, labels: list[str], series: dict[str, list[float]], ylabel: str) -> Path:
    x = list(range(len(labels)))
    width = 0.22
    fig, ax = plt.subplots(figsize=(9.5, 5.6), dpi=160)
    fig.patch.set_facecolor("#f8fafc")
    ax.set_facecolor("#f8fafc")
    colors = ("#0f766e", "#be123c", "#4f46e5")
    offsets = [index - (len(series) - 1) / 2 for index in range(len(series))]
    for index, ((name, values), offset) in enumerate(zip(series.items(), offsets)):
        bars = ax.bar([value + offset * width for value in x], values, width, label=name, color=colors[index % len(colors)])
        ax.bar_label(bars, labels=[_format_number(value) for value in values], padding=3, fontsize=8)
    ax.set_title(title, fontsize=14, weight="bold")
    ax.set_ylabel(ylabel)
    ax.set_xticks(x, labels)
    ax.grid(axis="y", color="#cbd5e1", linewidth=0.8, alpha=0.8)
    ax.legend(frameon=False)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def _format_number(value: float) -> str:
    if value >= 100:
        return f"{value:.0f}"
    return f"{value:.1f}"
