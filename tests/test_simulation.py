import sqlite3
import tempfile
import unittest
from pathlib import Path

from campus_waste.analytics import detailed_metrics, summarize
from campus_waste.plotting import write_core_png_figures, write_policy_comparison_png, write_sensitivity_png_figures
from campus_waste.report import write_latex_report
from campus_waste.scenarios import run_policy_comparison, write_policy_comparison_csv
from campus_waste.sensitivity import run_sensitivity, write_sensitivity_csvs
from campus_waste.simulation import SimulationConfig, run_simulation, week_presence_multiplier
from campus_waste.storage import save_model, save_result
from campus_waste.topology import build_north_campus_model


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.model = build_north_campus_model()

    def test_topology_matches_confirmed_bin_counts(self):
        by_building = {}
        for bin in self.model.bins:
            by_building.setdefault(bin.building, 0)
            by_building[bin.building] += 1
        self.assertEqual(by_building["main"], 25)
        self.assertEqual(by_building["library"], 25)
        self.assertEqual(by_building["biltam"], 25)
        self.assertEqual(by_building["yemekhane"], 1)

    def test_simulation_produces_snapshots_routes_and_summary(self):
        result = run_simulation(self.model, SimulationConfig(run_id="test", seed=7, hours=18))
        self.assertEqual(len(result.snapshots), len(self.model.bins) * 18)
        self.assertTrue(result.routes)
        summary = summarize(self.model, result)
        self.assertGreater(summary["total_collected_l"], 0)
        self.assertIn(summary["peak_building"], {"main", "library", "biltam", "yemekhane"})
        self.assertGreaterEqual(summary["overflow_count"], 0)
        self.assertGreaterEqual(summary["uncollected_l"], 0)
        self.assertGreaterEqual(summary["missed_sensor_readings"], 0)
        self.assertGreater(summary["labour_hours"], 0)
        self.assertGreater(summary["labour_cost"], 0)
        self.assertGreater(summary["cart_wear_cost"], 0)
        self.assertGreater(summary["total_operating_cost"], 0)
        self.assertGreater(summary["methane_kg"], 0)

    def test_default_simulation_spans_fourteen_week_semester(self):
        config = SimulationConfig(run_id="semester", seed=11)
        result = run_simulation(self.model, config)
        metrics = detailed_metrics(self.model, result)
        weekly_collection = metrics["weekly_collection"]
        library_collection = metrics["weekly_library_collection"]
        building_collection = metrics["building_total_collection"]

        self.assertEqual(config.total_hours, 14 * 7 * 12)
        self.assertEqual(len(result.snapshots), len(self.model.bins) * config.total_hours)
        self.assertEqual(len(weekly_collection), 14)
        self.assertGreater(weekly_collection[7], weekly_collection[2])
        self.assertGreater(weekly_collection[14], weekly_collection[2])
        self.assertGreater(library_collection[6], library_collection[2])
        self.assertGreater(library_collection[13], library_collection[2])
        self.assertGreater(library_collection[7] + library_collection[14], library_collection[6] + library_collection[13])
        self.assertLess(building_collection["biltam"], building_collection["main"])
        self.assertLess(building_collection["biltam"], building_collection["library"])
        self.assertLess(building_collection["biltam"], building_collection["yemekhane"])

    def test_academic_calendar_multipliers_match_requirements(self):
        ordinary = week_presence_multiplier(2, "main")
        self.assertGreater(week_presence_multiplier(7, "main"), week_presence_multiplier(1, "main"))
        self.assertGreater(week_presence_multiplier(1, "main"), ordinary)
        self.assertGreater(week_presence_multiplier(6, "library"), ordinary)
        self.assertEqual(week_presence_multiplier(6, "main"), ordinary)

    def test_storage_and_png_report_outputs(self):
        result = run_simulation(self.model, SimulationConfig(run_id="persist", seed=9, hours=8))
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "waste.sqlite3"
            report = Path(directory) / "report.tex"
            save_model(db, self.model)
            save_result(db, result)
            figures = write_core_png_figures(directory, self.model, result)
            sensitivity_rows = run_sensitivity(self.model, thresholds=(0.68, 0.72), capacities_l=(120.0, 480.0))
            sensitivity_csvs = write_sensitivity_csvs(directory, sensitivity_rows)
            sensitivity_figures = write_sensitivity_png_figures(directory, sensitivity_rows)
            write_latex_report(report, self.model, result, sensitivity_rows)
            with sqlite3.connect(db) as connection:
                snapshot_count = connection.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0]
            self.assertEqual(snapshot_count, len(result.snapshots))
            self.assertEqual(len(figures), 6)
            self.assertEqual(len(sensitivity_csvs), 3)
            self.assertEqual(len(sensitivity_figures), 2)
            low_capacity_routes = [row["routes"] for row in sensitivity_rows if row["vehicle_capacity_l"] == 120.0]
            high_capacity_routes = [row["routes"] for row in sensitivity_rows if row["vehicle_capacity_l"] == 480.0]
            self.assertGreater(max(low_capacity_routes), max(high_capacity_routes))
            for csv_path in sensitivity_csvs:
                self.assertTrue(csv_path.exists())
                self.assertIn("avg_", csv_path.read_text(encoding="utf-8") if "by_" in csv_path.name else "avg_")
            for figure in figures + sensitivity_figures:
                self.assertTrue(figure.exists())
                self.assertEqual(figure.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            report_text = report.read_text(encoding="utf-8")
            self.assertIn("MDB308 Çok Disiplinli Takım Projesi Sonuç Raporu", report_text)
            self.assertIn("fontspec", report_text)
            self.assertIn("setmainfont{Arial}", report_text)
            self.assertIn("campus_topology.png", report_text)
            self.assertIn("GİRİŞ", report_text)
            self.assertIn("GEREÇ, YÖNTEM VE YÖNETİM DÜZENİ", report_text)
            self.assertIn("SONUÇLAR", report_text)
            self.assertIn("policy_comparison.png", report_text)
            self.assertIn("realism_risk.png", report_text)
            self.assertIn("SONUÇLAR", report_text)
            self.assertIn("KAYNAKLAR", report_text)
            self.assertIn("includegraphics", report_text)
            self.assertNotIn("includesvg", report_text)
            self.assertNotIn("Formun Arial 10 yazı tipinde doldurulması", report_text)
            self.assertNotIn("Projede yer alan takım üyelerinin projeye katkısı", report_text)

    def test_realism_layer_tracks_sensor_misses_overflow_and_route_time(self):
        config = SimulationConfig(
            run_id="realism",
            seed=13,
            hours=36,
            threshold=0.95,
            vehicle_capacity_l=140.0,
            sensor_failure_rate=0.25,
        )
        result = run_simulation(self.model, config)
        summary = summarize(self.model, result)
        metrics = detailed_metrics(self.model, result)
        operating_kpis = metrics["operating_kpis"]

        self.assertGreater(summary["missed_sensor_readings"], 0)
        self.assertGreater(summary["overflow_count"], 0)
        self.assertGreater(summary["uncollected_l"], 0)
        self.assertGreater(operating_kpis["route_travel_minutes"], 0)
        self.assertGreater(operating_kpis["stop_service_minutes"], 0)
        self.assertGreater(operating_kpis["traffic_delay_minutes"], 0)
        self.assertEqual(sum(metrics["weekly_missed_sensors"].values()), summary["missed_sensor_readings"])

    def test_policy_comparison_makes_risky_scenario_visible(self):
        baseline, risky, rows = run_policy_comparison(self.model)
        baseline_row, risky_row = rows

        self.assertEqual(baseline.config.threshold, SimulationConfig().threshold)
        self.assertGreater(risky_row["overflow_count"], baseline_row["overflow_count"])
        self.assertGreater(risky_row["uncollected_l"], baseline_row["uncollected_l"])
        self.assertGreater(risky_row["missed_sensor_readings"], baseline_row["missed_sensor_readings"])
        self.assertGreater(risky_row["route_distance_m"], baseline_row["route_distance_m"])

        with tempfile.TemporaryDirectory() as directory:
            csv_path = write_policy_comparison_csv(directory, rows)
            figure_path = write_policy_comparison_png(directory, rows)
            report_path = Path(directory) / "report.tex"
            write_latex_report(report_path, self.model, baseline, policy_comparison_rows=rows)

            self.assertTrue(csv_path.exists())
            self.assertIn("risky", csv_path.read_text(encoding="utf-8"))
            self.assertEqual(figure_path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            report_text = report_path.read_text(encoding="utf-8")
            self.assertIn("riskli", report_text.lower())
            self.assertIn("policy_comparison.png", report_text)


if __name__ == "__main__":
    unittest.main()
