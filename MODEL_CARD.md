# Fiche modele - detection-fraude (foret du TP 3)
## Usage prevu
Trier des transactions synthetiques pour une verification humaine. Les explications et contrefactuels sont produits par des scripts distincts; la prediction seule ne fournit pas de raison.
## Usages exclus
Blocage definitif sans revue humaine (loi 09-08, art. 11). Octroi de credit.
## Donnees
transactions.csv, 5 000 lignes, 11,4 % de fraudes, version DVC du TP 4.
## Performances (mesures locales actuelles)
F1 0.8455 - precision 0.8611 - rappel 0.8304 (reports/metrics.json).
## Explicabilite
Partition DVC, graine 42: 4 000 lignes d'entrainement, 1 000 de test. Pour la transaction exemple, SHAP (probabilite) donne une base de 0.1141, puis nuit +0.3749, montant +0.3657, anciennete +0.1006 et freq_24h -0.0242; somme 0.9311.
Importance SHAP globale moyenne absolue: montant 0.1138, anciennete 0.0636, nuit 0.0616, freq_24h 0.0572.
## Equite (groupe A/B fictif du TP)
Sur la partition de test, A: taux d'alerte 0.0844, fausses alertes 0.0137, rappel 0.8214; B: 0.1500, 0.0230, 0.8393. Les groupes et prévalences sont simulés; ces chiffres illustrent l'audit et ne démontrent pas l'équité en production.
## Alternatives interpretables mesurees
Sur la meme partition de test: logistique brute F1 0.7245, logistique + log(montant) F1 0.8402, EBM F1 0.8493; foret F1 0.8455.
## Limites connues
Jeu de données synthétique et groupes A/B fictifs: les mesures ne prouvent pas l'équité en production. Une corrélation apprise n'établit pas une cause. Les explications locales dépendent de la méthode et certaines (LIME) varient avec l'échantillonnage. La sortie est un score de tri, pas une preuve de fraude; toute décision défavorable exige une revue humaine. Les résultats, le seuil et les limites doivent être réévalués sur des données représentatives avant tout usage réel.
## Revue
Auteurs : ... - revue prevue dans 6 mois.
