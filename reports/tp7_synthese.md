# TP 7 — Synthèse : automatiser les workflows MLOps

Réalisé le 13/11/2026 (Prefect 3.9.0, Node-RED, MLflow 3.17.2). Sorties brutes dans `reports/tp7/`,
captures Node-RED dans `reports/tp7/captures/`, journal de panne dans `reports/alertes.log`,
flux exporté dans `nodered/flows.json`.

## Résultats obtenus

| Étape | Résultat |
|---|---|
| 2. Workflow | `reentrainement-fraude` : 4 tâches ; exécution `complex-boobook` : `F1 0.8636 >= 0.82 : modele accepte`, `Completed()` |
| 3. Règle de qualité | `max_depth: 2` : exécution `coral-wasp`, `ValueError('F1 0.2013 < seuil 0.82 : modele refuse')`, `Failed` ; retour à 12 : `agile-rooster`, F1 0.8636, `Completed()` (DVC a repris le modèle en cache) |
| 4. Planification | work pool `pool-tp` (type process), déploiement `reentrainement-fraude/hebdomadaire`, id `07d2bf88-e861-4a53-a9b8-5377b916fd81`, cron `0 6 * * 1`, statut `READY` |
| 5. Déclenchement | exécution `alchemical-swallow` prise par le worker, `Completed()` |
| 7. Flux 1 Node-RED | bouton → `POST http://127.0.0.1:4200/api/deployments/07d2bf88-.../create_flow_run` → résumé dans Debug (capture `nodered_flux1_apres_clic.jpg`) |
| 8. Flux 2 Node-RED | toutes les 10 s sur `http://127.0.0.1:8101/invocations` ; switch `== 1` / `== 0` (type number) ; après arrêt du service, 8 incidents écrits dans `reports/alertes.log` entre 11:49:54 et 11:51:05 (`RequestError: connect ECONNREFUSED 127.0.0.1:8101`) |
| 9. Versionnement | `nodered/flows.json` : 2 onglets, 14 nœuds |

Ajout du TP 8 : la tâche de contrôle d'explicabilité (`src/flow_xai.py`) a été insérée dans
`reentrainement`, entre `valider` et `notifier` (exécution du 02/12/2026 : `reports/tp8/flow_mlops_avec_garde_fou.txt`).

## Tableau comparatif

| Critère | Prefect (orchestrateur) | Node-RED (low-code) | Chaîne CI (GitHub Actions, GitLab CI) — vue en cours, non pratiquée |
|---|---|---|---|
| Ce qui déclenche l'exécution | une planification (cron `0 6 * * 1`), un clic « Quick run », un appel API ou `python flow_mlops.py` | un événement : un bouton (inject), une minuterie (toutes les 10 s), une erreur (catch), une requête HTTP | un événement sur le dépôt : push, pull request, tag, ou une planification |
| Qui peut la modifier | un développeur Python (le flux est du code, `flow_mlops.py`) | toute personne ayant accès à l'éditeur web `127.0.0.1:1880`, à la souris | un développeur, par un commit du fichier de pipeline (YAML), soumis à revue |
| En cas d'échec | la tâche passe en `Failed` (en rouge dans l'interface), réessais automatiques si prévus (`retries=2` sur le pipeline), journaux par tâche ; les tâches suivantes ne s'exécutent pas | l'erreur est captée par un nœud `catch` s'il existe, sinon elle n'apparaît que dans la barre Debug ; ici : alerte horodatée écrite dans `reports/alertes.log` | le job échoue, le commit ou la pull request est marqué en échec, la fusion peut être bloquée |
| Comment on la versionne | directement dans Git (`flow_mlops.py`) ; le déploiement se recrée par `prefect deploy` | export manuel JSON (`nodered/flows.json`) puis commit ; l'état de l'éditeur peut diverger du fichier | le fichier de pipeline vit dans le dépôt, versionné avec le code qu'il teste |
| Type de tâche adapté | traitements récurrents écrits en Python : réentraînement, validation, notification | brancher des traitements sur des événements sans code : bouton métier, surveillance, alertes | valider le CODE à chaque modification : tests, qualité, construction et publication |

**Conclusion.** Prefect exécute et surveille des traitements récurrents écrits en Python ;
Node-RED branche ces traitements sur des événements (un bouton, une minuterie, une erreur) sans
code ; une chaîne CI valide le code à chaque modification. Les trois sont complémentaires :
dans ce TP, Node-RED déclenche le déploiement Prefect, et Prefect rejoue le pipeline DVC.

## Questions du compte rendu

### 1. Différence de rôle entre orchestrateur, outil low-code et chaîne CI

- L'orchestrateur (Prefect) exécute un traitement de données découpé en tâches, dans l'ordre,
  avec réessais, planification, état de chaque tâche et historique des exécutions. Son objet
  est le **traitement** (rejouer le pipeline, valider, notifier).
- L'outil low-code (Node-RED) relie des **événements** à des actions par des nœuds graphiques :
  un clic, une minuterie, une erreur HTTP. Il ne remplace pas l'orchestrateur : son flux 1
  appelle l'API de Prefect, et son flux 2 surveille le service.
- La chaîne CI s'exécute sur une modification du **code** : elle teste et valide ce qui va être
  fusionné, avant que l'orchestrateur ne l'exécute en production.

### 2. Échec à 6 h un lundi : comment l'équipe l'apprend-elle, que doit-elle trouver ?

Dans l'état du TP, la tâche `notifier` ne s'exécute qu'en cas de succès : un échec est visible
dans l'interface Prefect (exécution en rouge) et dans le terminal du worker, mais personne n'est
prévenu activement. Il faut une notification sur échec (automation Prefect sur l'état `Failed`,
ou `on_failure` sur le flow).

L'équipe doit trouver dans l'exécution : la tâche fautive (`rejouer_pipeline`, `valider`…),
le message d'erreur et la trace, les journaux de la tâche (sortie de `dvc repro`), le nombre de
réessais consommés, et la version du code, des données et des paramètres utilisés. Exemple réel
de l'étape 3 : `valider` en échec avec `F1 0.2013 < seuil 0.82 : modele refuse`.

Node-RED peut interroger régulièrement l'API Prefect (`/api/flow_runs/filter` sur l'état
`Failed`), et sur un échec écrire un incident horodaté et alerter, exactement comme le flux 2
le fait pour la panne du modèle (`reports/alertes.log`). Il peut aussi proposer un bouton de
relance après correction.

### 3. Pourquoi deux réessais sur le pipeline et aucun sur la validation ?

Le pipeline peut échouer pour une cause **passagère** : fichier verrouillé, disque ou réseau
indisponible, ressource occupée ; le relancer 10 s plus tard peut réussir. La validation est
**déterministe** : avec le même modèle et les mêmes métriques, `F1 0.2013 < 0.82` donnera
toujours le même refus. La réessayer gaspille du temps et retarde l'alerte, et réessayer jusqu'à
passer reviendrait à contourner la règle de qualité.

### 4. Risques du bouton du flux 1, et protections

Risques : n'importe quel utilisateur ayant accès à `127.0.0.1:1880` (sans authentification par
défaut) peut lancer des réentraînements en série et surcharger le poste ; un entraînement peut
être lancé pendant une modification de données ou de paramètres (comme `max_depth: 2` à
l'étape 3) ; l'éditeur permet aussi de modifier le flux lui-même (URL, identifiant du
déploiement) ; aucune trace de qui a cliqué.

Protections : activer l'authentification de l'éditeur Node-RED (`adminAuth`) et séparer le
bouton (tableau de bord) de l'éditeur ; limiter la fréquence (nœud `delay` en mode rate limit,
ou une seule exécution à la fois côté Prefect avec une limite de concurrence) ; journaliser
l'auteur et l'heure de chaque déclenchement ; garder la règle de qualité (et le garde-fou
d'explicabilité du TP 8) avant toute promotion ; exiger une validation humaine avant de passer
le modèle en production.

### 5. L'incident de la règle « otherwise »

Avec une règle « otherwise », quand le service est tombé, le nœud http request a transmis un
message contenant le texte de l'erreur au lieu d'une prédiction ; ce message ne valait pas 1,
il est donc parti dans « otherwise » et s'est affiché comme « Transaction normale ». La panne
était classée comme un cas normal.

Leçon : une surveillance doit tester explicitement chaque cas attendu (`== 1`, `== 0`) et
traiter tout le reste comme une anomalie, jamais comme le cas par défaut favorable. Il faut
tester le cas de panne lui-même (on l'a fait à l'étape 8 : arrêt du service → 8 alertes dans
`reports/alertes.log`). Une surveillance qui ne sait pas dire « je ne sais pas » est pire que
pas de surveillance.

### 6. Interface graphique contre fichier versionné ; l'export JSON suffit-il ?

Avantages : construction rapide sans code, flux lisible par un profil métier, test immédiat
(bouton, barre Debug), modification possible sans redéployer d'application.

Risques : le flux n'existe que dans Node-RED tant qu'il n'est pas exporté ; une modification à
la souris n'est ni revue ni tracée ; plusieurs personnes peuvent modifier le même flux ; les
réglages sont cachés dans des fenêtres.

L'export JSON ne règle pas tout : il faut penser à exporter après chaque modification (sinon le
fichier et le flux en service divergent) ; le JSON est long et ses différences sont difficiles
à relire (identifiants de nœuds, coordonnées x/y) ; il contient des valeurs propres au poste
(l'identifiant du déploiement Prefect `07d2bf88-...`, le chemin complet de `alertes.log`) ;
et il ne garantit ni test ni revue avant mise en service.

### 7. Un autre déclencheur que la date ou le clic

- L'arrivée d'une nouvelle version des données : un changement du fichier `.dvc`
  (hash md5) détecté par un commit ou par une surveillance du dossier.
- Une dérive des données en production : la distribution des montants, de l'ancienneté ou de
  `nuit` reçue par le service s'éloigne de celle de l'entraînement (test statistique,
  indice PSI) ; Node-RED peut calculer ou recevoir cet indicateur et appeler l'API Prefect.
- Une baisse de performance mesurée : quand les fraudes confirmées après enquête arrivent, on
  recalcule le F1 sur les dernières semaines ; s'il passe sous le seuil de `params.yaml`
  (0.82), on déclenche le réentraînement.

## Ce qui reste à fournir à la main

Les captures du tableau de bord Prefect (une exécution réussie et une échouée) et de l'onglet
Deployments avec la planification ne sont pas dans le dossier : seules les captures Node-RED
existent (`reports/tp7/captures/`).
