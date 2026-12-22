import unittest

from app import app


class FraudFormTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_benali_example_uses_repository_model(self):
        response = self.client.post(
            "/",
            data={
                "montant": "1800",
                "anciennete": "30",
                "freq_24h": "4",
                "nuit": "1",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"0.9311", response.data)

    def test_non_finite_amount_is_rejected(self):
        response = self.client.post(
            "/",
            data={
                "montant": "nan",
                "anciennete": "30",
                "freq_24h": "4",
                "nuit": "1",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Valeur hors bornes", response.data)
