# TP 9 — Conteneuriser et déployer l'API

L'API FastAPI expose `GET /health` et `POST /predict`. Elle charge `models/model.pkl` au démarrage. L'exemple Benali retourne `0.9311` avec l'artefact présent; la valeur `0.8899` de la fiche ne correspond pas à ce modèle.

## Vérification locale

Depuis `fraude-api`:

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

Dans un autre terminal:

```powershell
Invoke-RestMethod http://localhost:8000/health
$body = '{"montant":1800,"anciennete":30,"freq_24h":4,"nuit":1}'
Invoke-RestMethod http://localhost:8000/predict -Method Post -ContentType 'application/json' -Body $body
```

## Docker

Depuis `fraude-api`:

```powershell
docker build -t fraude-api:1.0 .
docker run --rm -p 8000:8000 fraude-api:1.0
```

## Kubernetes local avec kind

Démarrer un cluster Docker Desktop, puis:

```powershell
kind create cluster
docker build -t fraude-api:1.0 .
kind load docker-image fraude-api:1.0
kubectl apply -f k8s\deployment.yaml
kubectl apply -f k8s\service.yaml
kubectl rollout status deployment/fraude-api
kubectl port-forward service/fraude-api 8000:80
```

L'API est alors accessible sur `http://localhost:8000`. Nettoyage après vérification:

```powershell
kubectl delete -f k8s\service.yaml
kubectl delete -f k8s\deployment.yaml
kind delete cluster
```

Le déploiement utilise deux réplicas, une sonde de disponibilité et des limites de ressources. Les commandes Docker/Kubernetes et le comportement du cluster doivent être exécutés sur une machine où ces services sont démarrés; la validation YAML et les tests API ne remplacent pas cette preuve d'exécution.
