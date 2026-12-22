# TP 10 — API de détection de fraude

Le service sécurisé expose `GET /health`, `GET /v1/model-info` et `POST /v1/predict`. Le modèle est chargé une fois au démarrage.

Mesures dans le code (`api/main.py`) :

- **Validation de schéma** : Pydantic `strict=True`, `extra="forbid"`, bornes sur les quatre champs, NaN/infini refusés.
- **Authentification** : en-tête `X-API-Key` comparé en temps constant; démarrage refusé sans `API_KEY`.
- **Limitation de débit** : `LIMIT_PER_MINUTE` par clé et `AUTH_FAILURES_PER_MINUTE` échecs d'authentification par adresse IP (429 + `Retry-After`). Stockage en mémoire par défaut, **Redis partagé** si `REDIS_URL` est défini; le démarrage est refusé si `WEB_CONCURRENCY > 1` sans Redis.
- **Erreurs discrètes** : 401/413/422/429/500 renvoient un message générique et l'identifiant de requête, jamais les valeurs reçues ni la trace; `/docs` et `/openapi.json` désactivés sauf `EXPOSE_DOCS=1`.
- **Identifiant et journal** : `X-Request-ID` (repris du client s'il est sûr, sinon généré) sur toutes les réponses; une ligne de journal par requête (méthode, chemin, statut, durée), sans clé ni données d'entrée.
- **Contrôles des entrées** : corps limité à `MAX_BODY_BYTES` (4096 par défaut, 413 au-delà).

## Préparation

Copier `models/model.pkl` depuis le dépôt dans ce dossier. Dans PowerShell, définir une clé locale hors du dépôt avant le lancement:

```powershell
$env:API_KEY = "local-key-change-before-use"
uvicorn api.main:app --port 8000
python -m unittest discover -s tests -v
```

Cette clé d'exemple n'est pas un secret de production. Pour un déploiement, injecter une clé forte depuis un gestionnaire de secrets et placer TLS devant Uvicorn. Avec plusieurs workers, définir `REDIS_URL` pour partager la limite de débit. Derrière un reverse proxy, lancer Uvicorn avec `--proxy-headers --forwarded-allow-ips=<ip du proxy>` pour que la limite par IP voie l'adresse réelle du client.

## Docker

```powershell
docker build -t fraude-api:tp10 .
docker run --rm -p 8000:8000 -e API_KEY=$env:API_KEY fraude-api:tp10
```

Le serveur Docker écoute en HTTP dans le réseau local; configurer HTTPS sur un reverse proxy avant toute exposition réseau.

`api/flask_demo.py` est une comparaison Flask avec validation explicite. Le dépôt ne contient pas de serveur volontairement vulnérable ni de scripts d'attaque automatisée; les vérifications livrées sont des tests défensifs bornés.

Avec le modèle présent dans ce dépôt, l'exemple Benali retourne `0.9311`; la valeur de référence `0.8899` de la fiche ne correspond pas à cet artefact.
