import h2o
import pandas as pd
import mlflow
import mlflow.h2o

from h2o.automl import H2OAutoML
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score


# Connexion au serveur H2O lancé dans le terminal 1
h2o.init(url="http://127.0.0.1:54321")

# Chargement des données
df = pd.read_csv("data/transactions.csv")

# Découpage train/test
tr, te = train_test_split(
    df,
    test_size=0.25,
    random_state=42
)

# Conversion Pandas -> H2OFrame
htr = h2o.H2OFrame(
    tr,
    destination_frame="fraude_train"
)

hte = h2o.H2OFrame(
    te,
    destination_frame="fraude_test"
)

# Transformation de la cible en facteur
for f in (htr, hte):
    f["fraude"] = f["fraude"].asfactor()

# H2O AutoML
aml = H2OAutoML(
    max_models=10,
    seed=42,
    exclude_algos=["DeepLearning" , 'XGBoost'],
    sort_metric="AUC"
)

aml.train(
    y="fraude",
    training_frame=htr
)


# Nom du projet AutoML
print("projet AutoML :", aml.project_name)

# Leaderboard
lb = aml.leaderboard.as_data_frame()

print(
    lb[["model_id", "auc", "logloss"]]
    .head(8)
    .to_string(index=False)
)

# Prédictions sur le jeu de test
pred = (
    aml.leader
    .predict(hte)
    .as_data_frame()["predict"]
    .astype(int)
)

# F1-score
f1 = f1_score(
    te["fraude"],
    pred
)

print(
    "modele retenu :",
    aml.leader.model_id,
    "| F1 test =",
    round(f1, 4)
)

# Connexion à MLflow
mlflow.set_tracking_uri(
    "http://127.0.0.1:5000"
)

mlflow.set_experiment(
    "tp6-automl-deploiement"
)

# Enregistrement du run
with mlflow.start_run(
    run_name="h2o-automl-10-modeles"
):

    mlflow.log_params({
        "outil": "h2o",
        "max_models": 10,
        "modele": aml.leader.model_id
    })

    mlflow.log_metric(
        "f1",
        f1
    )

    mlflow.h2o.log_model(
        aml.leader,
        name="model",
        input_example=te.drop(
            columns="fraude"
        ).head(3),
        registered_model_name="fraude-h2o"
    )
