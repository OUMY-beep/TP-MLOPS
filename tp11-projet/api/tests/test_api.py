import os
import unittest

os.environ.setdefault("API_KEY", "local-test-key-do-not-deploy")
os.environ.setdefault(
    "ORIGINES_WEB", "http://localhost:8081,http://localhost:8082"
)

from fastapi.testclient import TestClient

from api.main import app


class ProjectApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.headers = {"X-API-Key": os.environ["API_KEY"]}

    def test_reference_prediction(self):
        response = self.client.post(
            "/v1/predict",
            headers=self.headers,
            json={
                "montant": 1800,
                "anciennete": 30,
                "freq_24h": 4,
                "nuit": 1,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["probabilite"], 0.9311)

    def test_browser_preflight_only_allows_configured_origin(self):
        allowed = self.client.options(
            "/v1/predict",
            headers={
                "Origin": "http://localhost:8082",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,x-api-key",
            },
        )
        denied = self.client.options(
            "/v1/predict",
            headers={
                "Origin": "http://localhost:9999",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,x-api-key",
            },
        )
        self.assertEqual(
            allowed.headers.get("access-control-allow-origin"),
            "http://localhost:8082",
        )
        self.assertNotIn("access-control-allow-origin", denied.headers)


if __name__ == "__main__":
    unittest.main()
