import unittest

import pandas as pd

from dashboard import analyze_appointments, clean_appointments


class DashboardTests(unittest.TestCase):
    def test_cleans_standard_no_show_data_and_maps_neighborhood(self):
        source = pd.DataFrame(
            {
                "Age": [20, 40, -1, 32],
                "AppointmentDay": ["2016-05-02", "2016-05-03", "2016-05-04", "bad date"],
                "No-show": ["No", "Yes", "No", "Yes"],
                "Neighbourhood": ["North", "South", "North", "South"],
                "PatientId": [1, 2, 3, 4],
            }
        )

        cleaned = clean_appointments(source)

        self.assertEqual(len(cleaned), 2)
        self.assertEqual(cleaned["clinic"].tolist(), ["North", "South"])
        self.assertEqual(cleaned["no_show"].tolist(), [0, 1])
        self.assertNotIn("PatientId", cleaned.columns)

    def test_sql_aggregates_correct_no_show_rates(self):
        cleaned = clean_appointments(
            pd.DataFrame(
                {
                    "age": [20, 22, 40],
                    "appointment_date": ["2024-01-01", "2024-01-01", "2024-01-02"],
                    "no_show": ["No", "Yes", "Yes"],
                    "clinic": ["A", "A", "B"],
                }
            )
        )

        results = analyze_appointments(cleaned)

        self.assertEqual(results["summary"].iloc[0]["appointments"], 3)
        self.assertEqual(results["summary"].iloc[0]["no_shows"], 2)
        rates = results["clinic"].set_index("group")["no_show_rate"]
        self.assertEqual(rates["A"], 50.0)
        self.assertEqual(rates["B"], 100.0)

    def test_missing_required_column_is_reported(self):
        with self.assertRaisesRegex(ValueError, "Age, AppointmentDay, and No-show"):
            clean_appointments(pd.DataFrame({"Age": [20]}))


if __name__ == "__main__":
    unittest.main()
