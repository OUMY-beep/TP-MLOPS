# TP 8 — Compte rendu : appliquer des techniques XAI

Réalisé le 02/12/2026 sur ce poste (Python 3.11.1, scikit-learn 1.9.1, SHAP 0.51.0,
LIME 0.2.0.1, InterpretML 0.7.8, Fairlearn 0.15.0, H2O-3 3.46.0.12, Prefect 3.9.0,
MLflow 3.17.2). Sorties brutes : `reports/tp8/` ; graphiques : `reports/*.png`.

## Avant tout : écart avec les chiffres du cours (version des données)

Le `data/transactions.csv` du projet est la version suivie par le commit « pipeline DVC complet »
(md5 `21e20379...`). Dans cette version, **tous les montants valent 1,3 fois** ceux de la version v1
(md5 `cf9f6f86...`, tags v1/v2) qui a servi au cours (ex. ligne 1 : 641,45 contre 493,42).
Les autres colonnes sont identiques.

Une forêt ne dépend que de l'ordre des valeurs, donc ce changement d'échelle laisse identiques
le F1 (0,8636), les importances MDI et par permutation, les PDP et les SHAP globaux : ils
retrouvent exactement les chiffres du cours. En revanche, 1 800 MAD dans nos données
correspondent à environ 1 385 MAD dans celles du cours : tout ce qui concerne Mme Benali change.

Vérification (`reports/tp8/verification_donnees_v1.txt`), même code sur les données v1 lues dans
le cache DVC : P(fraude) = 0,8899 ; SHAP nuit +0,3677, montant +0,3555, ancienneté +0,0798,
freq_24h −0,0284 ; arbre de profondeur 3 : seuil 1505,7, feuille 13, P = 0,983 ; quartile
LIME 1007,36. Ce sont exactement les valeurs du cours. **Toutes les valeurs ci-dessous sont celles
du projet tel qu'il est (données v2, `models/model.pkl`).**

## Partie A — résultats

### Étape 1 — Importance globale (`reports/tp8/xai_importance.txt`)

P(fraude) Mme Benali : **0,6738** (cours : 0,8899, cf. ci-dessus).

| Variable | MDI (forêt) | Permutation | Écart-type |
|---|---|---|---|
| montant | 0,480 | 0,591 | 0,032 |
| freq_24h | 0,191 | 0,265 | 0,022 |
| anciennete | 0,236 | 0,263 | 0,029 |
| nuit | 0,093 | 0,193 | 0,016 |

### Étape 2 — PDP et ICE (`reports/pdp_ice.png`)

montant : PDP de 0,004 à 0,447 ; ancienneté : PDP de 0,033 à 0,239 (identique au cours).

### Étape 3 — SHAP local (`reports/shap_benali.png`)

Moyenne du modèle 0,1153 ; nuit **+0,2977**, montant **+0,1666**, ancienneté +0,0863,
freq_24h +0,0078 ; somme 0,6738 = prédiction 0,6738 (propriété d'efficacité vérifiée).

**Phrase pour la cliente :** « Votre paiement de 1 800 MAD a été suspendu pour vérification,
principalement parce qu'il a été effectué de nuit et que son montant est élevé ; le même paiement
fait en journée n'aurait pas été bloqué. »
(À comparer avec la diapositive 26 du cours. Dans nos données, la nuit pèse près de deux fois
plus que le montant ; dans le cours, les deux sont presque à égalité.)

### Étape 4 — SHAP global (`reports/shap_global.png`, `reports/shap_montant.png`)

montant 0,1155 ; ancienneté 0,0578 ; nuit 0,0572 ; freq_24h 0,0555 (identique au cours).
Le graphique de dépendance montre une contribution du montant négative en dessous d'environ
1 000 MAD, puis croissante, plus forte la nuit.

### Étape 5 — LIME et stabilité (`reports/tp8/xai_lime.txt`)

Règles : `montant > 1309.56`, `nuit > 0.00`, `29.00 < anciennete <= 60.00`, `3.00 < freq_24h <= 4.00`.

| Voisins | Graine | montant | nuit | ancienneté | freq_24h |
|---|---|---|---|---|---|
| 500 | 0 | +0,457 | +0,241 | −0,009 | −0,038 |
| 500 | 1 | +0,497 | +0,242 | +0,057 | −0,021 |
| 500 | 2 | +0,402 | +0,204 | −0,000 | −0,025 |
| 500 | 3 | +0,380 | +0,188 | +0,012 | −0,031 |
| 500 | 4 | +0,476 | +0,185 | −0,008 | −0,039 |
| 2000 | 0 | +0,483 | +0,181 | +0,026 | +0,000 |
| 2000 | 1 | +0,429 | +0,235 | +0,032 | −0,038 |
| 2000 | 2 | +0,439 | +0,179 | +0,024 | +0,011 |
| 2000 | 3 | +0,455 | +0,204 | +0,019 | −0,016 |
| 2000 | 4 | +0,455 | +0,227 | +0,034 | −0,003 |

Montant et nuit restent positifs et du même ordre ; l'ancienneté change de signe avec 500 voisins
(−0,009 à +0,057), freq_24h avec 2 000 voisins (−0,038 à +0,011).

### Étape 6 — Contrefactuels (`reports/tp8/contrefactuel.txt`)

| Scénario | P(fraude) |
|---|---|
| situation réelle | 0,674 |
| même paiement de jour | 0,035 |
| montant ≤ 690 MAD | 0,433 |
| ancienneté ≥ 64 mois | 0,225 |

Actionnable : payer de jour (ou un montant plus petit). Non actionnable : l'ancienneté, que la
cliente ne peut pas changer.

### Étape 7 — Fuite de données (`reports/tp8/fuite.txt`)

F1 avec la colonne : **0,9323**. Permutation : statut_enquete 0,754 ; montant 0,285 ; nuit 0,056 ;
ancienneté 0,046 ; freq_24h 0,045. `models/model_fuite.pkl` et `data/transactions_fuite.csv` écrits.

### Étape 8 — Modèles lisibles (`reports/tp8/lisibles.txt`)

- Logistique, montant brut : F1 0,7407 ; log(montant) : **F1 0,8593**.
- Coefficients standardisés : ancienneté −2,58 ; freq_24h 2,75 ; nuit 2,23 ; log_montant 4,93.
  Cote × 0,928 par mois d'ancienneté ; × 4,76 par transaction en 24 h.
- Arbres : profondeur 2 → 4 feuilles, F1 0,2293 ; 3 → 8, 0,5737 ; 4 → 16, 0,6063 ;
  6 → 50, 0,7510 ; sans limite → 206, 0,7556. Forêt : 0,8636.

Arbre de profondeur 3 réécrit en trois règles :
1. SI montant > 1 957,4 ET nuit ALORS fraude.
2. SI montant > 1 957,4 ET jour ET ancienneté ≤ 69,5 mois ALORS fraude.
3. SINON légitime.

Chemin de Mme Benali : montant 1 800 ≤ 1 957,4 → freq_24h 4 ≤ 6,5 → nuit 1 > 0,5 → **feuille 4,
classe 0, P = 0,146**. L'arbre la déclare légitime alors que la forêt la bloque (cours, données v1 :
feuille 13, P = 0,983).

### Étape 9 — EBM, monotonie, substitut (`reports/tp8/ebm_monotonie.txt`, `reports/monotonie.png`)

- EBM : F1 **0,8538** ; Mme Benali : montant 4,13 ; ancienneté 1,74 ; freq_24h 0,04 ; nuit 4,36 ;
  constante −7,71 → P = 0,928.
  Vérification à la main : −7,71 + 4,13 + 1,74 + 0,04 + 4,36 = 2,56 et 1 / (1 + e^−2,56) = 0,928.
- Boosting sans contrainte F1 0,8390 ; avec contrainte de monotonie F1 **0,8527** : la contrainte
  ne coûte rien ici, elle améliore même le score. Sans contrainte, la courbe remonte entre
  39 et 50 mois d'ancienneté (de 0,108 à 0,135) ; avec contrainte, elle ne fait que descendre.
- Substitut prof. 3 : accord 92,1 %, accord sur les fraudes de la forêt 56,9 % ;
  prof. 5 : 95,4 % et 74,6 %.
  Pourquoi 92 % cachent 57 % : environ 89 % des transactions sont légitimes. Un arbre qui
  reproduit bien les « légitime » de la forêt obtient un accord global élevé même s'il rate
  près d'une fraude sur deux. L'accord global est dominé par la classe majoritaire ; il faut
  mesurer l'accord sur la classe qui compte.

### Étape 10 — Équité (`reports/tp8/equite.txt`)

| Groupe | Taux d'alerte | Fausses alertes | Rappel | Taux réel de fraude |
|---|---|---|---|---|
| A | 0,0783 | 0,0108 | 0,8462 | 0,0807 |
| B | 0,1506 | 0,0213 | 0,8551 | 0,1551 |
| Écart | 0,0723 | 0,0105 | 0,0089 | |

Les clients honnêtes du groupe B subissent deux fois plus de fausses alertes (2,13 % contre 1,08 %).

### Étape 11 — Journalisation et fiche modèle

`MODEL_CARD.md` complétée (rubrique « Limites connues »). Run MLflow `xai-foret-v1`
(expérience `tp8-explicabilite`, id `ba9cc23103e047b98b561471a363bc63`) : 5 images dans
`explications/`, `MODEL_CARD.md`, métriques f1 = 0,8636 et ecart_fausses_alertes = 0,0105,
tag `revue = a valider par le metier` (`reports/tp8/journaliser.txt`).

## Partie B — résultats

### Étape 12 — Orange (`workflows/explication-tp8.ows`, `reports/captures/tp8_orange_*.png`)

Orange 3.40.0 + add-on Explain 0.6.11. Workflow conforme à l'énoncé : File (`transactions.csv`,
`fraude` catégorielle et cible) → Data Sampler (75 %, replicable, stratified : 3 750 lignes) →
Random Forest (100 arbres, replicable training) ; Feature Importance, Explain Model et ICE
reçoivent le Model et les Remaining Data ; Explain Prediction reçoit le Model, le Data Sample en
Background Data et un second File qui lit `data/benali.csv`. Target class = 1 dans Explain Model,
ICE et Explain Prediction ; variable montant dans ICE.

Méthode : le workflow a été assemblé et exécuté par un script (`src/orange_etape12.py`) qui
utilise les vrais widgets d'Orange et son moteur de signaux, faute de pouvoir piloter l'interface
à la souris dans cette session. Le fichier `.ows` s'ouvre normalement dans Orange (8 widgets,
11 liens) et les captures sont celles des widgets eux-mêmes.

- **Explain Prediction (Mme Benali)** : prédiction **0,78** ; valeur de base **0,11** ;
  montant = 1800 : **+0,25** ; nuit=1 : +0,16 et nuit=0 : +0,13 (total **+0,29**) ;
  ancienneté = 30 : +0,11 ; freq_24h : +0,02.
- **Feature Importance** (baisse d'AUC, 5 permutations) : montant 0,275 > nuit 0,094 >
  freq_24h 0,083 > ancienneté 0,058 — exactement le classement et les valeurs du cours.
- **Explain Model** (1 000 lignes échantillonnées) : ordre montant, ancienneté, freq_24h,
  nuit=1, nuit=0. Même lecture que le beeswarm de l'étape 4 : un montant élevé et une fréquence
  élevée poussent vers la fraude, une ancienneté élevée en éloigne, nuit=1 pousse vers la fraude.
- **ICE sur le montant** (centré) : la courbe moyenne monte de 0 à environ 0,65 vers 5 000 MAD,
  creuse légèrement vers 6 500 MAD, puis plafonne autour de 0,8 au-delà de 10 000 MAD.

Écarts avec le cours (0,91 ; base 0,11 ; montant +0,38 ; nuit +0,18 et +0,17) : ce sont les
données v2 (montants × 1,3), comme pour toute la partie A ; la Feature Importance, qui ne
dépend que de l'ordre des valeurs, est identique au cours. Les deux différences signalées par
l'énoncé se retrouvent : `nuit` devient deux colonnes (nuit=0, nuit=1) dont la contribution est
partagée, et ce n'est pas le même modèle qu'en partie A (100 arbres, autre découpage) : 0,78
contre 0,674 pour la forêt de 300 arbres.

### Étape 13 — H2O (`reports/tp8/h2o_xai.txt`, `reports/h2o_shap.png`)

Deux adaptations, signalées dans `src/h2o_xai.py` :
- port **54421** au lieu de 54321 : sur ce poste, Windows réserve la plage 54233-54332
  (`netsh int ipv4 show excludedportrange`), H2O refusait de démarrer ;
- comme au TP 6, H2O n'embarque pas XGBoost sous Windows (« AutoML: XGBoost is not available;
  skipping it ») : le script explique le meilleur GBM, `GBM_1_AutoML_1_20261202_191128`.

Importances : montant 1,000 ; freq_24h 0,399 ; ancienneté 0,340 ; nuit 0,279.
Mme Benali (log-cote) : montant +2,683 ; ancienneté +1,226 ; freq_24h −0,302 ; nuit +3,699 ;
BiasTerm −5,846 → P(fraude) = 0,811.
Vérification : −5,846 + 2,683 + 1,226 − 0,302 + 3,699 = 1,460 et 1 / (1 + e^−1,460) = 0,811.

### Étape 14 — Garde-fou Prefect (`reports/tp8/flow_xai_ok.txt`, `flow_xai_refuse.txt`)

- Modèle du TP 3 : importances montant 0,586, freq_24h 0,283, ancienneté 0,264, nuit 0,194 →
  « explications plausibles : montant en tete (44%) », exécution `busy-pigeon` Completed.
- Modèle avec fuite : statut_enquete 0,754, montant 0,285… → `ValueError: variables non
  autorisees : ['statut_enquete']`, exécution `provocative-penguin` Failed.
- Tâche ajoutée au flux `reentrainement` du TP 7 entre `valider` et `notifier` ; exécution
  `ninja-aardvark` : 5 tâches, Completed (`reports/tp8/flow_mlops_avec_garde_fou.txt`).

### Étape 15 — Synthèse : le même dossier, cinq outils

| Outil | Prédiction Mme Benali | Deux causes principales | Forme | Exact / approché | Code nécessaire |
|---|---|---|---|---|---|
| Forêt + SHAP (Python) | P 0,674 | nuit +0,30, montant +0,17 | probabilité | exacte (TreeExplainer) | Python |
| Forêt + LIME (Python) | P 0,674 | montant +0,46, nuit +0,24 (500 voisins, graine 0) | règle | approchée, varie selon la graine | Python |
| EBM (InterpretML) | P 0,928 | nuit +4,36, montant +4,13 | log-cote | exacte (modèle additif) | Python |
| Orange, Explain | P 0,78 | nuit +0,29 (0,16 + 0,13), montant +0,25 | probabilité | approchée (SHAP échantillonné) | sans code |
| H2O GBM (pas de XGBoost sous Windows) | P 0,811 | nuit +3,70, montant +2,68 | log-cote | exacte (contributions TreeSHAP) | Python + serveur Java |

Les cinq outils désignent les mêmes deux causes, nuit et montant. Leur ordre change selon
l'outil, et les unités ne se comparent pas directement.

## Questions du compte rendu

### 1. Phrase pour Mme Benali, contrefactuel, et pourquoi pas « ayez 92 mois d'ancienneté »

Phrase : « Votre paiement de 1 800 MAD a été suspendu pour vérification, principalement parce
qu'il a été effectué de nuit et que son montant est élevé ; le même paiement fait en journée
n'aurait pas été bloqué. »

Contrefactuel proposé : **effectuer le paiement en journée** (P passe de 0,674 à 0,035), ou à
défaut un montant de 690 MAD au plus (P = 0,433). Ce sont des choses qu'elle peut faire.

L'ancienneté (92 mois dans le cours, 64 mois sur notre modèle) n'est pas actionnable : elle ne
peut pas « vieillir » son compte. Ce message est inutile, il peut sembler discriminer les
nouveaux clients, et l'ancienneté est justement la variable proxy du groupe B (étape 10).

### 2. MDI, permutation et SHAP donnent-ils le même classement ? La différence sur nuit

Seul le montant est premier partout. Ensuite : MDI ancienneté > freq_24h > nuit ; permutation
freq_24h ≈ ancienneté > nuit ; SHAP ancienneté ≈ nuit ≈ freq_24h (0,058 / 0,057 / 0,056).

`nuit` vaut 0,093 en MDI mais 0,193 en permutation. Le MDI additionne la baisse d'impureté
des nœuds où la variable sert de coupure, sur les données d'entraînement. Une variable binaire
n'offre qu'un seul seuil possible et apparaît dans moins de nœuds qu'une variable continue comme
le montant, qui peut être recoupée sans fin : le MDI favorise les variables à beaucoup de valeurs.
La permutation mesure ce que le F1 perd sur le jeu test quand on mélange la variable. Or
`nuit` change fortement la décision (de jour, P(fraude) de Mme Benali tombe à 0,035) : son
effet réel est sous-estimé par le MDI.

### 3. LIME : contributions stables, changements de signe, règle de communication

Stables : montant (+0,38 à +0,50) et nuit (+0,18 à +0,24), positifs pour les 10 tirages.
Instables : l'ancienneté change de signe avec 500 voisins, freq_24h avec 2 000 voisins ; leurs
valeurs sont proches de zéro.

Règle : ne communiquer au client que les contributions qui gardent le même signe et un ordre de
grandeur comparable sur plusieurs graines et plusieurs tailles de voisinage, et qui sont
confirmées par une méthode exacte (SHAP TreeExplainer). Fixer et journaliser la graine.

### 4. Ce que l'étape 7 a révélé, et pourquoi un F1 de 0,93 aurait dû alerter

L'importance par permutation donne 0,754 à `statut_enquete`, plus de deux fois celle du montant.
Cette variable est le résultat de l'enquête, connue **après** la décision : elle ne sera jamais
disponible au moment de bloquer un paiement. Le modèle apprend la réponse au lieu de la prévoir.

Le F1 passe de 0,8636 à 0,9323 en ajoutant une seule colonne, sans nouvelle information sur la
transaction : un saut aussi net sur un problème difficile est trop beau pour être vrai. En
production, cette colonne serait absente (ou vide) et le score s'effondrerait.

### 5. Logistique (0,8593) ou forêt (0,8636) pour bloquer des paiements ?

Je mettrais la **logistique avec log(montant)** en production. L'écart est de 0,0043 de F1, sur
1 250 transactions de test. La logistique donne en échange une explication exacte et stable
(« × 4,76 par transaction en 24 h, × 0,928 par mois d'ancienneté »), un effet monotone de chaque
variable, une explication identique à chaque appel (contrairement à LIME), et un modèle léger.
La forêt montre en plus un effet non monotone du montant sur notre modèle (P de Mme Benali
0,717 à 1 500 MAD, 0,634 à 1 700 MAD), difficile à justifier à un client. Bloquer un paiement
engage la banque envers le client (loi 09-08, art. 11 dans la fiche modèle) : l'explicabilité
prime sur 0,4 point de F1. L'EBM (0,8538) ou le boosting monotone (0,8527) sont d'autres choix
défendables.

### 6. Pourquoi deux fois plus de fausses alertes pour le groupe B, et quelle métrique

Le modèle ne voit pas le groupe, mais le groupe B est surreprésenté chez les clients récents :
un client de moins de 24 mois est classé B avec une probabilité de 0,75 (0,25 au-delà). Sur le jeu
test, 43,4 % des clients B ont moins de 24 mois d'ancienneté, contre 7,2 % des clients A. Or l'ancienneté fait monter le risque
(PDP de 0,239 à 0,033). Les clients honnêtes de B ont donc en moyenne une ancienneté plus
faible et sont plus souvent signalés : l'ancienneté sert de **variable proxy** du groupe.

Métrique : l'écart des **taux de fausses alertes** entre groupes (une composante de l'égalité des
chances, equalized odds). Le préjudice, c'est un client honnête bloqué. L'écart des taux d'alerte
(parité démographique) ne convient pas : le taux réel de fraude diffère entre groupes (15,5 %
contre 8,1 %), donc des taux d'alerte différents sont en partie justifiés. Le rappel est
presque égal (0,846 / 0,855) : seules les fausses alertes posent problème.

### 7. Comparer honnêtement des explications venant d'outils différents

- Ramener les unités au même niveau : les probabilités (SHAP sur forêt, Orange) et les log-cotes
  (EBM, H2O) ne s'additionnent pas pareil. On compare l'ordre et le signe des causes, ou on
  convertit en probabilité finale.
- Regrouper les colonnes d'une même variable : additionner `nuit=0` et `nuit=1` d'Orange avant
  de comparer à la contribution de `nuit` des autres outils.
- Vérifier que l'on explique le même modèle et les mêmes données : Orange (100 arbres, autre
  découpage), H2O (GBM), EBM et la forêt sont quatre modèles différents. L'écart de prédiction
  (0,674 / 0,78 / 0,811 / 0,928) vient d'abord des modèles, pas des méthodes d'explication.
  Ici, une fois nuit=0 et nuit=1 additionnées (+0,29), Orange donne le même ordre que SHAP sur
  la forêt : nuit devant montant.
- Ne retenir que ce qui est commun et stable : ici, les deux causes principales, nuit et montant.

### 8. Le garde-fou 1 et une colonne nommée `montant_verifie`

Le garde-fou 1 compare les noms de colonnes à une liste blanche (`AUTORISEES`). Tel qu'il est
écrit, il refuse tout nom absent de la liste, donc `montant_verifie` serait encore refusée.
Mais son nom ressemble à une variable légitime : quelqu'un pourrait l'ajouter à la liste
blanche sans voir qu'elle vient de l'enquête. Il reste alors le garde-fou 2 :
part de la variable en tête = 0,754 / (0,754 + 0,285 + 0,056 + 0,046 + 0,045) = 0,754 / 1,186
= **0,636, soit 64 % > 60 %** → modèle refusé. Le garde-fou 2 ne dépend pas du nom. Il resterait
toutefois contourné par une fuite plus faible, sous 60 % : la vraie protection est de savoir
à quel moment chaque colonne est connue.

### 9. Reconstituer la décision de Mme Benali dans six mois

- Les entrées exactes de la transaction (1 800 MAD, 30 mois, 4 transactions en 24 h, nuit).
- Le modèle exact : `models/model.pkl` suivi par DVC (`dvc.lock`), avec `params.yaml`
  (300 arbres, profondeur 12, graine 42) et le commit Git correspondant.
- La version exacte des données (md5 dans `data/transactions.csv.dvc`). Ce TP montre que c'est
  indispensable : avec les données v1 au lieu de v2, la même cliente passe de P = 0,674 à 0,890.
- Le code d'explication (`src/xai_local.py`, `src/xai_commun.py`) et les versions des
  bibliothèques (scikit-learn 1.9.1, SHAP 0.51.0).
- Le run MLflow `xai-foret-v1` : `shap_benali.png`, graphiques globaux, `MODEL_CARD.md`,
  métriques et tag de revue.
- Pour les sorties contrefactuelles et LIME : les graines fixées (`random_state`).
