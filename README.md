# IMU North Campus Smart Waste Simulation

Python implementation for an IoT-based waste-bin monitoring and internal campus collection simulation focused only on Istanbul Medeniyet University North Campus.

## What It Does

- Simulates smart and virtual waste-bin fill levels over time.
- Models a 14-week semester with elevated week 1 demand, exam peaks in weeks 7 and 14, and library surges in weeks 6 and 13.
- Uses a weighted internal campus graph instead of straight-line routing.
- Plans collection routes that end at the main consolidation container south/below the library.
- Estimates fuel consumption, labour cost, wear cost, total operating cost, and CO2 emissions.
- Runs sensitivity analysis across service thresholds and vehicle capacities.
- Persists bins, snapshots, and routes in SQLite.
- Runs batch threshold/seed experiments.
- Generates analytics, Matplotlib PNG figures, and a LaTeX report with an embedded bibliography section.

## Run

```bash
python3 -m campus_waste.cli --output outputs
python3 -m campus_waste.cli --output outputs --batch
```

## Test

```bash
python3 -m unittest discover -s tests -v
```

## Generated Outputs

Running the CLI writes:

- `outputs/campus_waste.sqlite3` — snapshots and route history
- `outputs/campus_topology.png` — internal graph and latest route
- `outputs/weekly_collection.png` — liters collected by semester week
- `outputs/library_weekly_collection.png` — library liters collected by semester week
- `outputs/building_collection.png` — building pressure by collected liters
- `outputs/service_pressure.png` — serviced bin pickups by building
- `outputs/sensitivity_threshold_distance_cost.png` — threshold sweep plot for distance and cost
- `outputs/sensitivity_capacity_routes_co2.png` — capacity sweep plot for route count and CO2
- `outputs/sensitivity_summary.csv` — full threshold/capacity sweep matrix
- `outputs/sensitivity_by_threshold.csv` — averaged threshold sensitivity summary
- `outputs/sensitivity_by_capacity.csv` — averaged capacity sensitivity summary
- `outputs/report.tex` — Turkish LaTeX report formatted for the MDB308 final template
- `outputs/batch_summary.csv` — batch experiment summary when `--batch` is used

The generated report uses the MDB308-style Turkish template, Helvetica as the Arial-compatible LaTeX fallback, and the standard `thebibliography` environment. When compiling locally from VS Code, opening `outputs/report.tex` is enough — no external `.bib` toolchain is required.

## Scope Decisions

- No off-campus landfill routing is modeled.
- Main building, library, and BİLTAM each have five floors and 25 bins.
- BİLTAM is intentionally modeled as the lowest-pressure academic zone because user occupancy is very small.
- Yemekhane uses one centralized staff-managed accumulation point with strong 11:00-16:00 peaks.
- The assumed North Campus population is 15,000-16,000 students.
- A default run covers 14 weeks, 5 active campus days per week, and 12 operating hours per day. Ordinary weeks use reduced attendance to represent students spending some of their four allowed absence weeks.
