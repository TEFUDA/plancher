# Plancher

Moteur de paris sportifs **fictifs**, tous sports. Aucun pari réel n'est placé.

## Mise en route
1. Crée une clé gratuite sur https://the-odds-api.com (500 crédits par mois).
2. Mets ces fichiers dans un dépôt GitHub public (minutes de calcul gratuites).
3. Settings > Secrets and variables > Actions > New repository secret : nom `ODDS_API_KEY`, valeur ta clé.
4. Settings > Pages : branche `main`, dossier `/docs`. Le tableau de bord est à cette adresse.
5. Onglet Actions > moteur > Run workflow, case « Diagnostic seul » cochée : vérifie la vraie source sans parier. Ensuite, un passage est prévu tous les quarts d'heure (GitHub peut en décaler ou en sauter).

La clé ne va que dans le secret, jamais dans un fichier.

## Réglages (`config.json`)
`depart` et `plancher` se règlent avant le premier passage. `credits_mois` suit ton forfait.
Le moteur étale ses crédits sur le mois : un crédit lit une compétition chez tous les bookmakers suivis.

## Vérifier
`python3 test_moteur.py` lance l'essai complet avec de fausses cotes.

## Ce que le moteur apprend
- `releves.json` : matchs en cours de suivi. `archive/AAAA-MM.jsonl` : matchs terminés, avec tous les prix, le juste prix au départ et à la clôture, et le résultat quand la source le donne.
- Trois bookmakers étrangers (`temoins`) servent à apprendre. Le moteur ne parie jamais chez eux.
- Une nouvelle règle ne remplace l'ancienne que si elle tient sur des matchs récents mis de côté.

## Tournoi
`docs/modeles/` : 10 000 modèles par sport, avec leur parcours sur l'historique. `docs/direct/` : leur banque en direct, jour par jour, et les éliminations.
Chaque semaine, les 20 % les moins bons sortent dans chaque sport qui a eu au moins 20 matchs. Page : `docs/tournoi.html`.

## Collecte gratuite multi-sports (API-Sports)
Offre gratuite : 100 requêtes par jour et par sport, un seul compte. Elle refuse les adresses IP partagées : la collecte tourne donc sur l'ordinateur de Loïc (`collecteur.py`, installé par `pc/installer-plancher.cmd`), jamais sur GitHub.
Sans cette clé, le reste du moteur fonctionne normalement. Les données lues restent dans le cache privé du dépôt, pas dans les fichiers publics.
