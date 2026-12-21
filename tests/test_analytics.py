import unittest
from datetime import date, datetime
from types import SimpleNamespace

from analytics import analyze_project, assistant_reply, recommendations


class AnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.today = date(2026, 12, 2)
        self.project = SimpleNamespace(
            name="Payments",
            start_date=date(2026, 11, 2),
            deadline=date(2026, 12, 12),
            budget=1000.0,
        )

    def test_empty_project_reports_insufficient_velocity_and_high_risk(self) -> None:
        metrics = analyze_project(self.project, [], [], today=self.today)
        self.assertIsNone(metrics["predicted_days"])
        self.assertEqual(metrics["risk_level"], "High")
        self.assertEqual(metrics["completion_rate"], 0)

    def test_late_forecast_and_budget_overrun_are_explained(self) -> None:
        tasks = [
            SimpleNamespace(status="Done", actual_cost=700.0, estimated_cost=700.0)
        ] + [
            SimpleNamespace(status="To Do", actual_cost=0.0, estimated_cost=700.0)
            for _ in range(9)
        ]
        bugs = [
            SimpleNamespace(status="Open", severity="High", created_at=datetime(2026, 12, 1))
        ]
        metrics = analyze_project(self.project, tasks, bugs, today=self.today)
        self.assertGreater(metrics["predicted_delay"], 0)
        self.assertGreater(metrics["cost_overrun"], 0)
        self.assertIn("day(s) late", assistant_reply("Will delivery be late?", "Payments", metrics))
        self.assertTrue(recommendations(self.project, metrics))

    def test_on_track_project_has_no_predicted_delay(self) -> None:
        tasks = [
            SimpleNamespace(status="Done", actual_cost=100.0, estimated_cost=100.0)
            for _ in range(8)
        ] + [
            SimpleNamespace(status="To Do", actual_cost=0.0, estimated_cost=100.0)
            for _ in range(2)
        ]
        metrics = analyze_project(self.project, tasks, [], today=self.today)
        self.assertEqual(metrics["predicted_delay"], 0)
        self.assertEqual(metrics["cost_overrun"], 0)
        self.assertIn("risk_breakdown", metrics)
        self.assertIn("risk_factors", metrics)


if __name__ == "__main__":
    unittest.main()
