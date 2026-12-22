from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, render_template, request

app = Flask(__name__)
MODEL_PATH = Path(__file__).resolve().parents[1] / "api" / "models" / "model.pkl"
model = joblib.load(MODEL_PATH)
FIELDS = ("montant", "anciennete", "freq_24h", "nuit")
BOUNDS = {
    "montant": (0.01, 1_000_000),
    "anciennete": (0, 600),
    "freq_24h": (0, 500),
    "nuit": (0, 1),
}


@app.route("/", methods=["GET", "POST"])
def verifier():
    result = None
    error = None
    values = request.form
    if request.method == "POST":
        try:
            transaction = {field: float(request.form[field]) for field in FIELDS}
        except (KeyError, ValueError):
            error = "Tous les champs doivent etre des nombres."
        else:
            invalid = [
                field
                for field, (minimum, maximum) in BOUNDS.items()
                if not minimum <= transaction[field] <= maximum
            ]
            invalid.extend(
                field
                for field in ("anciennete", "freq_24h", "nuit")
                if not transaction[field].is_integer()
            )
            if invalid:
                error = "Valeur hors bornes : " + ", ".join(sorted(set(invalid)))
            else:
                features = pd.DataFrame([transaction], columns=FIELDS)
                probability = float(model.predict_proba(features)[0, 1])
                result = {"fraude": probability > 0.5, "probabilite": round(probability, 4)}
    return render_template(
        "verifier.html",
        resultat=result,
        erreur=error,
        valeurs=values,
    )
