| Critere              | Manuel (TP 3)       | H2O AutoML            | FLAML               |
|----------------------|---------------------|-----------------------|---------------------|
| F1 sur le jeu test   | 0.8669              | 0.8623                | 0.8359              |
| Modele retenu        | foret 500 arbres    | Stacked Ensemble      | LightGBM            |
|                      | (profondeur 16)     | (AllModels, 10 bases) |                     |
| Latence mediane      | 46 a 47 ms          | 67 a 153 ms           | 9 a 31 ms           |
| Latence p95          | 51 ms               | 84 a 365 ms           | 32 a 42 ms          |
| Taille du modele     | 22.2 Mo             | 5.35 Mo               | 46 Ko (pkl : 44 Ko) |
| Dependances en prod  | Python              | Python + Java         | Python              |
|                      |                     | + serveur H2O         |                     |
| Explicabilite        | moyenne : 500       | faible : meta-modele  | bonne : un seul     |
|                      | arbres, importances | au-dessus de 10       | modele de boosting, |
|                      | globales            | modeles               | importances, SHAP   |

Mesures faites le 13/11/2026 sur ce poste (H2O-3 3.46.0.12, MLflow 3.17.2, FLAML 2.7.0,
LightGBM 4.7.0, Python 3.11.1, Java Temurin 17). Sorties brutes : dossier reports/tp6/.

## D'ou viennent les chiffres

- F1 : meme decoupage partout (test_size=0.25, random_state=42, 1 250 lignes de test).
  Manuel = modele 'fraude' du registre MLflow (500 arbres, profondeur 16, F1 = 0.8669).
  H2O et FLAML = sorties de src/h2o_automl.py et src/flaml_automl.py.
- Latence : src/client.py, 50 appels HTTP d'une seule transaction, plusieurs series par port
  (8100 = H2O, 8101 = FLAML, 8102 = foret manuelle servie de la meme facon pour comparer).
- Taille : dossier du modele dans mlartifacts/ (model.skops, model.h2o, model.pkl).

## Ecarts avec l'enonce

- H2O : F1 = 0.8623 au lieu de 0.8464, et aucun XGBoost dans le classement. Sous Windows,
  H2O n'embarque pas XGBoost ("AutoML: XGBoost is not available; skipping it"), les 10 modeles
  de base sont donc 7 GBM, 1 GLM, 1 DRF et 1 XRT. Le meilleur modele simple est GBM_1 et non
  XGBoost_2.
- Latence : le rapport H2O / FLAML mesure ici est d'environ 5 a 7, pas 50. FLAML repond en
  9 a 31 ms selon la charge du poste, H2O en 67 a 153 ms (341 ms juste apres un redemarrage).
  L'ordre reste le meme : FLAML < foret manuelle < H2O.
- Manuel : la foret du registre a 500 arbres et pese 22.2 Mo (l'enonce prevoyait 300 arbres
  et 7.8 Mo).

## Commentaire

Le F1 ne departage presque pas les modeles : 0.8669, 0.8623 et 0.8359, soit 3 points d'ecart
au maximum. Les autres axes, eux, les separent nettement.

- H2O AutoML donne le meilleur score automatique mais c'est le plus couteux a exploiter :
  il faut un serveur Java en plus de Python, la reponse est la plus lente, et le modele
  vit dans la memoire du serveur. A l'etape 7, un simple redemarrage de H2O a suffi a casser
  le service (code 400, "Object ... not found") alors que le point de terminaison repondait
  toujours.
- FLAML est le plus leger : 46 Ko, la reponse la plus rapide, aucune dependance hors Python,
  et le service n'a pas ete touche par l'arret de H2O. Il perd 2.6 points de F1 sur H2O.
- La foret manuelle a le meilleur F1 et ne depend que de Python, mais c'est le plus gros
  modele (22.2 Mo) et il est 2 a 5 fois plus lent que LightGBM.

Reproductibilite verifiee : la recherche H2O (max_models=10, seed=42, sans Deep Learning) a ete
lancee quatre fois, sur quatre serveurs H2O differents. Les AUC, logloss et le F1 (0.8623) sont
identiques a chaque fois (reports/tp6/etape2_reproductibilite.txt).
