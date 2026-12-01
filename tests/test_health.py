import unittest

from app.health import evaluate_health


class EvaluateHealthTests(unittest.TestCase):
    def test_overdue_maintenance_marks_otherwise_normal_vehicle_for_inspection(self):
        status, reasons = evaluate_health(80, 3, 1)

        self.assertEqual(status, "inspection")
        self.assertIn("1 maintenance item(s) are overdue.", reasons)

    def test_critical_temperature_takes_precedence_over_overdue_maintenance(self):
        status, reasons = evaluate_health(112, 3, 1)

        self.assertEqual(status, "critical")
        self.assertTrue(any("critically high" in reason for reason in reasons))
        self.assertTrue(any("overdue" in reason for reason in reasons))

    def test_elevated_vibration_is_reported_as_inspection(self):
        status, reasons = evaluate_health(80, 7.2, 0)

        self.assertEqual(status, "inspection")
        self.assertTrue(any("Vibration exceeded" in reason for reason in reasons))


if __name__ == "__main__":
    unittest.main()
