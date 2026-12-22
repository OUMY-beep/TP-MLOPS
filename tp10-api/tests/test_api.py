import os
import unittest
from unittest import mock

os.environ.setdefault("API_KEY", "local-test-key-do-not-deploy")
os.environ.setdefault("LIMIT_PER_MINUTE", "60")
os.environ.setdefault("AUTH_FAILURES_PER_MINUTE", "10")

from fastapi.testclient import TestClient

from api import main as api
from api.main import app


class SecureApiTests(unittest.TestCase):
    def setUp(self):
        api.limiter.reset()
        self.client = TestClient(app, raise_server_exceptions=False)
        self.headers = {"X-API-Key": os.environ["API_KEY"]}
        self.transaction = {
            "montant": 1800,
            "anciennete": 30,
            "freq_24h": 4,
            "nuit": 1,
        }

    def tearDown(self):
        api.limiter.reset()

    def test_health_is_public(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["modele_charge"])

    def test_prediction_requires_key_and_matches_reference(self):
        denied = self.client.post("/v1/predict", json=self.transaction)
        self.assertEqual(denied.status_code, 401)

        response = self.client.post(
            "/v1/predict", json=self.transaction, headers=self.headers
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["probabilite"], 0.9311)
        self.assertEqual(response.json()["version_modele"], "1.0.0")
        self.assertEqual(response.json()["id_requete"], response.headers["X-Request-ID"])

    def test_invalid_input_is_rejected_without_echoing_input(self):
        response = self.client.post(
            "/v1/predict",
            json={**self.transaction, "montant": "private-value"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("private-value", response.text)
        self.assertEqual(response.json()["fields"], ["montant"])

    def test_unknown_fields_are_rejected(self):
        response = self.client.post(
            "/v1/predict",
            json={**self.transaction, "role": "admin"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 422)

    def test_strict_types_reject_coercion(self):
        for field, value in (("nuit", True), ("anciennete", "30"), ("anciennete", 30.5)):
            with self.subTest(field=field, value=value):
                response = self.client.post(
                    "/v1/predict",
                    json={**self.transaction, field: value},
                    headers=self.headers,
                )
                self.assertEqual(response.status_code, 422)

    def test_oversized_body_is_rejected(self):
        response = self.client.post(
            "/v1/predict",
            content=b"{" + b" " * (api.MAX_BODY_BYTES + 1) + b"}",
            headers={**self.headers, "Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 413)

    def test_request_id_on_every_response(self):
        supplied = "client-trace-12345"
        response = self.client.get("/health", headers={"X-Request-ID": supplied})
        self.assertEqual(response.headers["X-Request-ID"], supplied)

        forged = self.client.get("/health", headers={"X-Request-ID": "bad id\nINJECT"})
        self.assertNotIn("INJECT", forged.headers["X-Request-ID"])

        denied = self.client.get("/v1/model-info")
        self.assertEqual(denied.json()["id_requete"], denied.headers["X-Request-ID"])

    def test_unexpected_error_is_discreet(self):
        with mock.patch.object(api.model, "predict_proba", side_effect=RuntimeError("secret path /srv/x")):
            response = self.client.post(
                "/v1/predict", json=self.transaction, headers=self.headers
            )
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["detail"], "Internal error")
        self.assertNotIn("secret", response.text)
        self.assertTrue(response.json()["id_requete"])

    def test_docs_disabled_by_default(self):
        self.assertEqual(self.client.get("/docs").status_code, 404)
        self.assertEqual(self.client.get("/openapi.json").status_code, 404)

    def test_rate_limit_returns_retry_after(self):
        with mock.patch.object(api, "LIMIT_PER_MINUTE", 1):
            first = self.client.get("/v1/model-info", headers=self.headers)
            second = self.client.get("/v1/model-info", headers=self.headers)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 429)
        self.assertEqual(second.headers["Retry-After"], "60")

    def test_repeated_bad_keys_are_throttled(self):
        bad = {"X-API-Key": "wrong-key"}
        statuses = [
            self.client.get("/v1/model-info", headers=bad).status_code
            for _ in range(api.AUTH_FAILURES_PER_MINUTE + 1)
        ]
        self.assertEqual(statuses[:-1], [401] * api.AUTH_FAILURES_PER_MINUTE)
        self.assertEqual(statuses[-1], 429)
        # Meme la bonne cle est refusee pendant le blocage de l'adresse.
        self.assertEqual(
            self.client.get("/v1/model-info", headers=self.headers).status_code, 429
        )


if __name__ == "__main__":
    unittest.main()
