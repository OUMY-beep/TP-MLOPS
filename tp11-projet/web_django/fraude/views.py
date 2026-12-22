import requests
from django.conf import settings
from django.shortcuts import render

from .forms import TransactionForm
from .models import Verification


def verifier(request):
    form = TransactionForm(request.POST or None)
    resultat = None
    erreur = None
    if request.method == "POST" and form.is_valid():
        donnees = {
            **form.cleaned_data,
            "nuit": int(form.cleaned_data["nuit"]),
        }
        try:
            response = requests.post(
                settings.API_URL,
                json=donnees,
                timeout=5,
                headers={"X-API-Key": settings.API_KEY},
            )
            response.raise_for_status()
            resultat = response.json()
            Verification.objects.create(
                **donnees,
                probabilite=resultat["probabilite"],
                fraude=resultat["fraude"],
                id_requete=resultat["id_requete"],
            )
        except (requests.RequestException, ValueError, KeyError):
            erreur = "Service de prediction indisponible, reessayez plus tard."
    return render(
        request,
        "fraude/verifier.html",
        {"form": form, "resultat": resultat, "erreur": erreur},
    )
