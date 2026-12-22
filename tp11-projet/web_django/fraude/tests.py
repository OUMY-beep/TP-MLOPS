from unittest.mock import Mock, patch

import requests
from django.conf import settings
from django.test import TestCase

from .models import Verification


class VerificationViewTests(TestCase):
    def test_valid_transaction_is_sent_to_api_and_saved(self):
        response_data = {
            "fraude": True,
            "probabilite": 0.9311,
            "version_modele": "1.0.0",
            "id_requete": "a1b2c3d4",
        }
        api_response = Mock()
        api_response.json.return_value = response_data

        with patch("fraude.views.requests.post", return_value=api_response) as post:
            response = self.client.post(
                "/",
                data={
                    "montant": "1800",
                    "anciennete": "30",
                    "freq_24h": "4",
                    "nuit": "on",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["resultat"], response_data)
        post.assert_called_once()
        self.assertEqual(post.call_args.kwargs["json"]["nuit"], 1)
        self.assertEqual(
            post.call_args.kwargs["headers"]["X-API-Key"], settings.API_KEY
        )
        self.assertEqual(Verification.objects.count(), 1)

    def test_api_failure_shows_safe_error_without_saving(self):
        with patch(
            "fraude.views.requests.post", side_effect=requests.Timeout
        ):
            response = self.client.post(
                "/",
                data={
                    "montant": "1800",
                    "anciennete": "30",
                    "freq_24h": "4",
                    "nuit": "on",
                },
            )

        self.assertContains(response, "Service de prediction indisponible")
        self.assertEqual(Verification.objects.count(), 0)
