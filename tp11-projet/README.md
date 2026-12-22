# TP 11 — Projet fraude

## Préparation de l'API

Depuis `tp11-projet/api`, créer `.env` localement (ne pas le committer):

```text
API_KEY=cle-app-mobile-tp11
ORIGINES_WEB=http://localhost:8081,http://localhost:8082
```

Le projet a besoin de `models/model.pkl`, copié depuis `models/model.pkl` à la racine du dépôt. Installer `requirements.txt`, puis lancer:

```powershell
uvicorn api.main:app --host 0.0.0.0 --port 8000 --env-file .env
```

Vérifier la configuration CORS avec `python verifier_cors.py`. La clé embarquée dans la configuration Flutter est une clé de démonstration publique, pas une identité ou un secret pour une application grand public.

## Applications Web

Depuis `tp11-projet`, avec les dépendances installées:

```powershell
flask --app web_flask.app run --port 5000
cd web_django
python manage.py migrate
python manage.py runserver 8080
```

Django lit `api/.env`, appelle l'API côté serveur et conserve l'historique dans SQLite. Créer un compte d'administration avec `python manage.py createsuperuser`.

## Application mobile Flutter

Depuis `app_fraude`:

```powershell
flutter pub get
flutter test
flutter run -d chrome --web-port 8082
```

Dans Chrome, l'adresse API est `http://localhost:8000`; dans l'émulateur Android, elle est `http://10.0.2.2:8000`. Pour un téléphone réel, adapter `lib/config.dart` à l'adresse IP du poste et garder le téléphone et le poste sur le même réseau.

## Contrat API

`POST /v1/predict`, en-tête `X-API-Key`, champs `montant`, `anciennete`, `freq_24h`, `nuit`. La réponse contient `fraude`, `probabilite`, `version_modele` et `id_requete`. La probabilité attendue pour l'exemple Benali est 0.8899.

Le conteneur API n'embarque pas `.env`. Avec le modèle présent dans ce dépôt, l'exemple ci-dessus retourne `0.9311`; la valeur de référence `0.8899` de la fiche ne correspond pas à cet artefact. Les exécutions réelles, captures, adresse IP et résultats de tests multi-appareils doivent être renseignés dans `bilan-tp11.md`.
