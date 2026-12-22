# TP 6 — Compte rendu

Créer et déployer un modèle via une plateforme AutoML (H2O-3, MLflow, FLAML).
Réalisé le 13/11/2026. Sorties brutes dans `reports/tp6/`, tableau dans `reports/tp6_comparaison.md`.

## Résultats obtenus

| Étape | Résultat |
|---|---|
| 1. Plateforme H2O | H2O-3 3.46.0.12 démarré sur le port 54321 avec Java Temurin 17 |
| 2. AutoML H2O | 12 modèles (10 de base + 2 ensembles), retenu : `StackedEnsemble_AllModels_1`, AUC 0.987008, F1 test = 0.8623, enregistré sous `fraude-h2o` |
| 3. H2O Flow | validation croisée à 5 plis, graine 42 ; relevé dans `reports/tp6/etape3_h2o_flow_releve.txt` |
| 4. Déploiement | alias `production` posé, modèle servi sur le port 8100 |
| 5. Client H2O | `{'predict': 1, 'p0': 1.2e-05, 'p1': 0.99999}`, médiane 67 à 153 ms |
| 6. FLAML | retenu : `lgbm`, F1 test = 0.8359, `fraude-flaml` servi sur le port 8101, réponse `[1]`, médiane 9 à 31 ms |
| 7. Panne | code 400, `H2OKeyNotFoundArgumentException: Object 'StackedEnsemble_AllModels_1_AutoML_1_20261113_120607' not found in function: predict for argument: model` ; FLAML continue de répondre |
| 8. Comparaison | `reports/tp6_comparaison.md` |

### Lecture de l'étape 3 (meilleur modèle simple : `GBM_1`)

Sous Windows, H2O n'embarque pas XGBoost : le classement ne contient pas de `XGBoost_2`.
Le meilleur modèle simple est `GBM_1` (AUC 0.985618).

- Ordre des variables : `montant` (49,5 %), `freq_24h` (19,8 %), `anciennete` (16,9 %), `nuit` (13,8 %).
  L'énoncé donne `anciennete` avant `freq_24h` pour XGBoost ; ici, avec GBM, les deux sont inversées.
- Matrice TRAINING : 410 fraudes reconnues sur 434, 50 fausses alertes sur 3 316 (erreur 1,97 %).
- Matrice CROSS VALIDATION : 357 fraudes reconnues sur 434, 78 fausses alertes (erreur 4,13 %).
- La matrice d'apprentissage est la plus optimiste : le modèle est évalué sur les lignes qu'il a
  apprises (AUC 0.9965 contre 0.9856 en validation croisée). Seule la validation croisée
  estime le comportement sur des transactions nouvelles.

## Questions

### 1. Qu'est-ce qu'un Stacked Ensemble, et que change-t-il pour expliquer une décision ?

C'est un modèle à deux étages. Les 10 modèles de base (7 GBM, 1 GLM, 1 DRF, 1 XRT) produisent
chacun une probabilité de fraude, et un méta-modèle (un GLM) apprend à combiner ces
probabilités à partir des prédictions de validation croisée. Il gagne ici 0,0014 d'AUC sur le
meilleur modèle simple (0.987008 contre 0.985618).

Pour un client dont la carte est bloquée, la décision n'a plus de cause lisible : elle est
une combinaison pondérée de 10 avis, chacun issu de dizaines d'arbres. Dire « montant élevé,
compte récent, opération de nuit » demande de remonter dans les dix modèles, ou d'utiliser une
méthode d'explication a posteriori (SHAP) qui reste une approximation. Avec un modèle unique
(GBM ou LightGBM), on peut donner la contribution de chaque variable à la décision. Le gain de
0,0014 d'AUC ne justifie pas cette perte quand il faut motiver un refus.

### 2. Pourquoi fixer `max_models`, `seed` et exclure Deep Learning ? Que perd-on avec `max_runtime_secs=60` ?

Pour que la recherche soit reproductible. Un budget en nombre de modèles donne toujours la
même liste de modèles entraînés ; la graine fixe les tirages (plis de validation croisée,
échantillonnage, grilles) ; Deep Learning est exclu parce que son entraînement multi-thread
n'est pas déterministe par défaut. Vérification : quatre exécutions sur quatre serveurs H2O
différents ont donné exactement les mêmes AUC, logloss et F1 (0.8623).

Avec `max_runtime_secs=60`, le nombre de modèles entraînés dépend de la vitesse et de la
charge du poste : deux exécutions donnent deux classements et deux scores (« deux exécutions,
deux scores »). On perd la possibilité de reconstruire le modèle, de comparer deux essais et
d'auditer celui qui est en production.

### 3. D'où vient l'écart de latence ? Quel modèle pour autoriser un paiement en temps réel ?

Sur ce poste l'écart mesuré est de 5 à 7 fois (H2O 67 à 153 ms, FLAML 9 à 31 ms), et non
50 fois comme dans l'énoncé ; l'ordre est le même.

Le modèle FLAML est chargé dans le processus du point de terminaison : un appel = un
`predict` LightGBM en mémoire. Le modèle H2O n'est pas dans ce processus. À chaque appel, le
point de terminaison MLflow convertit la transaction en H2OFrame, l'envoie par HTTP au
serveur Java, lance un job de prédiction qui exécute les 10 modèles de base puis le
méta-modèle, puis rapatrie le résultat par HTTP. On paie plusieurs allers-retours réseau et
la création d'objets côté serveur pour une seule ligne.

Pour une autorisation en temps réel je choisis FLAML (LightGBM) : la réponse la plus rapide
et la plus régulière (p95 de 32 à 42 ms contre 84 à 365 ms pour H2O), et aucun composant
externe qui peut tomber.

### 4. Que révèle « Object ... not found » ? Comment détecter cette panne automatiquement ?

Le point de terminaison H2O ne contient pas le modèle : il ne garde qu'une référence (une
clé) vers un objet stocké dans la mémoire du serveur H2O. Le service a donc un état externe
non persistant. Au redémarrage de H2O la mémoire est vide, la clé ne pointe plus sur rien, et
le point de terminaison continue de tourner en renvoyant des erreurs 400. C'est une panne
silencieuse : `/ping` répond toujours 200.

Détection automatique (TP 7) : un flow Prefect planifié qui envoie une transaction témoin
sur `/invocations` (et pas seulement `/ping`), vérifie le code 200 et la présence de
`predictions`, et en cas d'échec notifie l'équipe puis relance `mlflow models serve`, avec
des réessais. On peut y ajouter une sonde sur le serveur H2O (`/3/Cloud`).

### 5. Quel modèle déployer en production, et sur quels critères autres que le F1 ?

Le F1 sépare peu les candidats : 0.8669 (manuel), 0.8623 (H2O), 0.8359 (FLAML).

Je déploierais la forêt manuelle du TP 3 si la latence de 47 ms est acceptable : meilleur F1,
dépendance à Python seul, modèle autonome, service insensible à l'arrêt de H2O. Si la
contrainte de temps réel ou de taille est stricte, je prendrais FLAML : 46 Ko contre
22,2 Mo, 9 à 31 ms, et un seul modèle de boosting plus simple à expliquer, au prix de
3 points de F1.

J'écarte H2O : 0,5 point de F1 de moins que la forêt, latence la plus élevée, un serveur
Java à exploiter, une panne constatée au redémarrage, et l'explication la plus difficile.

Critères retenus : latence médiane et p95, taille, dépendances et nombre de composants à
maintenir, résistance aux redémarrages, explicabilité, reproductibilité, et coût des erreurs
(une fraude manquée ne coûte pas la même chose qu'une carte bloquée à tort : le rappel et la
précision comptent séparément).

### 6. Que conserver pour reconstruire le modèle H2O à l'identique dans deux ans ?

Le fichier `model.h2o` ne suffit pas : c'est un format binaire lisible seulement par la même
version d'H2O, et l'export autonome MOJO est réservé à l'édition commerciale. Il faut donc
pouvoir ré-entraîner :

- le script `src/h2o_automl.py` (versionné avec Git) ;
- les données `data/transactions.csv` dans leur version exacte (DVC) ;
- les paramètres de la recherche : `max_models=10`, `seed=42`, `exclude_algos=['DeepLearning']`,
  `sort_metric='AUC'`, et le découpage `test_size=0.25`, `random_state=42` ;
- les versions exactes : H2O-3 3.46.0.12 (paquet Python et `h2o.jar`), Java Temurin 17,
  Python 3.11.1, MLflow 3.17.2, pandas et scikit-learn (un `requirements.txt` figé) ;
- le système : sous Windows, XGBoost est absent de H2O, donc le classement n'est pas le même
  que sous Linux ;
- la trace MLflow du run (paramètres, F1, identifiant du modèle) pour vérifier que le modèle
  reconstruit redonne F1 = 0.8623.
