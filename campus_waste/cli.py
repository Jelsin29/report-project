from __future__ import annotations

import argparse
from pathlib import Path

from .analytics import summarize
from .batch import run_batch
from .plotting import write_core_png_figures, write_policy_comparison_png, write_sensitivity_png_figures
from .report import write_latex_report
from .scenarios import run_policy_comparison, write_policy_comparison_csv
from .sensitivity import run_sensitivity, write_sensitivity_csvs
from .simulation import SimulationConfig, run_simulation
from .storage import save_model, save_result
from .topology import build_north_campus_model


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the IMU North Campus waste simulation")
    parser.add_argument("--output", default="outputs", help="Output directory")
    parser.add_argument("--batch", action="store_true", help="Run threshold/seed experiments")
    args = parser.parse_args()

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    model = build_north_campus_model()
    db_path = output / "campus_waste.sqlite3"
    save_model(db_path, model)

    if args.batch:
        results, summaries = run_batch(model)
        for result in results:
            save_result(db_path, result)
        (output / "batch_summary.csv").write_text(_csv(summaries), encoding="utf-8")
        result = results[0]
    else:
        result = run_simulation(model, SimulationConfig())
        save_result(db_path, result)

    sensitivity_rows = run_sensitivity(model)
    baseline_result, risky_result, comparison_rows = run_policy_comparison(model, result)
    save_result(db_path, risky_result)
    write_policy_comparison_csv(output, comparison_rows)
    write_sensitivity_csvs(output, sensitivity_rows)
    write_core_png_figures(output, model, baseline_result)
    write_policy_comparison_png(output, comparison_rows)
    write_sensitivity_png_figures(output, sensitivity_rows)
    write_latex_report(output / "report.tex", model, baseline_result, sensitivity_rows, comparison_rows)
    print(summarize(model, baseline_result))
    print(_csv(comparison_rows))


def _csv(rows: list[dict[str, float | int | str]]) -> str:
    if not rows:
        return ""
    headers = list(rows[0])
    lines = [",".join(headers)]
    for row in rows:
        lines.append(",".join(str(row[header]) for header in headers))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
