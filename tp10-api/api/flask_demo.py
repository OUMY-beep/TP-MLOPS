import joblib
import pandas as pd
from flask import Flask, jsonify, request
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "model.pkl"
model = joblib.load(MODEL_PATH)
app = Flask(__name__)
FIELDS = ("montant", "anciennete", "freq_24h", "nuit")


@app.post("/predict")
def predict():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != set(FIELDS):
        return jsonify(error="Invalid request"), 422
    try:
        values = {name: float(body[name]) for name in FIELDS}
    except (TypeError, ValueError):
        return jsonify(error="Invalid request"), 422
    limits = {
        "montant": (0, 1_000_000),
        "anciennete": (0, 600),
        "freq_24h": (0, 500),
        "nuit": (0, 1),
    }
    if any(
        values[name] < low or values[name] > high
        for name, (low, high) in limits.items()
    ) or values["montant"] <= 0:
        return jsonify(error="Invalid request"), 422
    if any(not values[name].is_integer() for name in ("anciennete", "freq_24h", "nuit")):
        return jsonify(error="Invalid request"), 422
    features = pd.DataFrame([{name: values[name] for name in FIELDS}])
    probability = float(model.predict_proba(features)[0, 1])
    return jsonify(fraude=probability > 0.5, probabilite=round(probability, 4))


@app.get("/health")
def health():
    return jsonify(statut="ok")
