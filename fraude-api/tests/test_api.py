import unittest

from fastapi.testclient import TestClient

from api.main import app


class PredictionApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_is_ready(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["statut"], "ok")

    def test_benali_prediction_matches_expected_value(self):
        response = self.client.post(
            "/predict",
            json={"montant": 1800, "anciennete": 30, "freq_24h": 4, "nuit": 1},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["probabilite"], 0.9311)
        self.assertEqual(response.json()["version"], "1.0")

    def test_missing_field_is_rejected(self):
        response = self.client.post(
            "/predict",
            json={"montant": 1800, "anciennete": 30, "freq_24h": 4},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
