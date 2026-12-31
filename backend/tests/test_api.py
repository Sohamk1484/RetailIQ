
import json
import unittest
from urllib.request import urlopen


BASE_URL = "http://127.0.0.1:8000"


def get_json(path):
    with urlopen(BASE_URL + path, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


class RetailIQAPITests(unittest.TestCase):

    def test_health(self):
        data = get_json("/health")
        self.assertEqual(data["status"], "healthy")
        self.assertTrue(data["forecast_data_loaded"])
        self.assertTrue(data["analytics_database_exists"])

    def test_metadata(self):
        data = get_json("/api/v1/metadata")
        self.assertEqual(data["dataset"]["records"], 28512)
        self.assertEqual(data["dataset"]["stores"], 54)
        self.assertEqual(data["dataset"]["product_families"], 33)

    def test_forecast(self):
        data = get_json("/api/v1/forecast?store_nbr=1&horizon=2")
        self.assertEqual(data["count"], 66)

    def test_historical_overview(self):
        data = get_json("/api/v1/analytics/historical/overview")
        self.assertEqual(data["store_count"], 54)
        self.assertGreater(data["total_historical_sales"], 0)

    def test_monthly_trends(self):
        data = get_json(
            "/api/v1/analytics/historical/trends?granularity=monthly"
        )
        self.assertEqual(data["count"], 56)

    def test_store_rankings(self):
        data = get_json("/api/v1/analytics/historical/stores?limit=5")
        self.assertEqual(len(data["stores"]), 5)
        self.assertEqual(data["stores"][0]["store_nbr"], 44)

    def test_family_rankings(self):
        data = get_json("/api/v1/analytics/historical/families?limit=5")
        self.assertEqual(len(data["families"]), 5)
        self.assertEqual(data["families"][0]["family"], "GROCERY I")


if __name__ == "__main__":
    unittest.main(verbosity=2)
