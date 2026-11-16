"""Synthetic event-table and ranking fixtures, not real flood records."""
import unittest

import pandas as pd

from src.event_context import clean_dfo, discharge_sensitivity_summary


class EventContextTests(unittest.TestCase):
    def test_repeated_header_is_not_an_event(self):
        columns = ["﹟", "Glide ﹟", "Start Date", "End Date", "Country", "Area (km²)",
                   "Source", "Main Cause", "Fatalities", "Displaced", "Severity", "Flood impact index"]
        raw = pd.DataFrame([columns, ["1", "", "2022-01-01", "2022-01-02", "Nigeria", "1,200",
                                      "test", "test", "", "0", "1", "2"]], columns=columns)
        records, excluded = clean_dfo(raw)
        self.assertEqual(excluded, 1)
        self.assertEqual(len(records), 1)
        self.assertEqual(float(records.reported_area_km2.iloc[0]), 1200.)
        self.assertTrue(pd.isna(records.reported_fatalities.iloc[0]))

    def test_incomplete_year_is_excluded_from_peak_rank(self):
        annual = pd.DataFrame({"site": ["test"] * 3, "year": [2022, 2023, 2024],
                               "selected": [True] * 3, "complete_year": [True, True, False],
                               "peak_discharge_m3_s": [10., 20., 999.],
                               "peak_date": ["2022-09-01", "2023-09-01", "2024-09-01"]})
        got = discharge_sensitivity_summary(annual).set_index("year")
        self.assertEqual(float(got.loc[2022, "selected_peak_rank_complete_years"]), 2.)
        self.assertEqual(int(got.loc[2022, "complete_years_in_rank"]), 2)
        self.assertTrue(pd.isna(got.loc[2024, "selected_peak_rank_complete_years"]))


if __name__ == "__main__":
    unittest.main()
