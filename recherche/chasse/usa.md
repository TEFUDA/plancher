# Rapport : NHL, MLB, NFL, NCAAF
**Un filon passe le coffre-fort : le total de points en foot US universitaire (NCAAF), quand un bookmaker est en retard sur les autres.** C'est le même principe que le filon n° 1 du foot. Limite : les prix datent de 2006-2019, il faut le prouver en direct avec les bookmakers d'aujourd'hui.
Environ 1 200 variantes essayées, 12 familles. Coffre ouvert 1 fois, pour 3 règles écrites avant (coffre.md). Après, seulement un diagnostic (diag.py), aucune règle changée.

| Idée (apprentissage) | n | rendement ± 95 % | verdict |
|---|---|---|---|
| NCAAF total, bookmaker en retard (gain espéré 2 à 12 %) | 2 629 | +6,1 ± 3,8 | retenu |
| NCAAF handicap, même règle | 1 102 | +4,3 ± 5,8 | piste |
| NCAAF victoire, bookmaker en retard (≥ 2 %) | 2 303 | -11,5 ± 8,6 | mort |
| NCAAF 2020-24, total écarté d'au moins 1,5 pt (sans prix, 1,909 supposé) | 756 | +1,9 ± 6,7 | non prouvé |
| MLB ouverture, bookmaker en retard : handicap ≥ 2 % | 1 927 | +4,6 ± 5,0 | piste |
| Idem MLB : victoire / total | 2 080 / 2 892 | -0,8 ± 4,9 / +0,3 ± 3,4 | mort |
| NFL moins de points, vent ≥ 12 mph | 1 262 | +9,0 ± 5,3 | piste |
| NHL visiteur, domicile en prolongation la veille | 422 | +14,0 ± 10,4 | piste |
| NHL 2 matchs en 2 jours, adversaire reposé (victoire) | 3 747 | +1,8 ± 2,9 | non prouvé |
| NHL gardiens, voyages, 97 règles | - | rien d'autre au-dessus du hasard | mort |
| MLB lanceurs, enclos, voyages, séries, 150 règles | - | meilleur t 1,99 = seuil du hasard | mort |
| MLB vent, chaleur, arbitre (Retrosheet), 59 règles | - | meilleur t 1,62, hasard 2,08 | mort |
| NFL clés 3 et 7, repos, quarterback, division | - | rien au-dessus du hasard | mort |
| NCAAF favori ≥ 38 : plus de points | 236 | +16,7 ± 11,7 en 2017-24, mais +0,8 ± 13,2 en 2006-16 | mort |
| Incohérence victoire / handicap / total (NHL, NFL, NCAAF ; pas testée en MLB) | 195 à 3 889 | -21 à +0,4 | mort |
| Suivre ou contrer le mouvement de cote | 229 à 11 975 | -11 à +3,7, jamais significatif | mort |
| Arbres de décision, 4 sports | - | aucun gain net | mort |

## Coffre-fort
| Règle | n | rendement ± 95 % |
|---|---|---|
| **R1 NCAAF total 2018-19** | 881 | **+10,1 ± 6,5** (2018 +10 ; 2019 +10) ; cotes 3 % plus basses : +6,8 ± 6,3 |
| R1 sans Matchbook ni JAZZ | 676 | +8,3 ± 7,3 |
| R2 NFL vent 2025-26 | 42 | -4,5 ± 28,9 : ne tranche pas |
| R3 NHL prolongation 2025-27 | 49 | -1,6 ± 26,6 : ne confirme pas |

R1, tout réuni (2007-2019) : +7,1 % ± 3,3 sur 3 510 paris. Hasard avec les mêmes paris : au mieux -1,2 %. Attendre plutôt 4 à 6 %.

## Ce qui peut casser R1
- 72 % des paris du coffre viennent de Matchbook, Nitrogen et Cloudbet. Livres classiques seuls : +5,1 ± 4,7 (2007-19), mais +4,0 ± 9,9 sur 2018-19 : non prouvé séparément.
- Je ne peux pas vérifier que la cote en retard était encore jouable (pas d'heure de relevé), ni les limites de mise. La commission de Matchbook n'est pas déduite.
- Bon signe : le gain vient des lignes restées du côté de l'ouverture (+10,0 ± 5,7), pas des autres (+2,5 ± 7,2).
- Pas d'avance sur la clôture mesurable : ce sont déjà des cotes de clôture.

## Règle R1 à coder (paper)
1. Match NCAAF pas commencé, total du match entier. Il faut Pinnacle et au moins 5 autres bookmakers relevés au même moment.
2. Pour chaque livre : probabilité sans marge (parts égales), puis centre mu avec loi_ncaaf_total.json (P(m) = w[m] x cloche de centre mu et d'écart sigma).
3. Pour le livre visé : gain espéré avec mu de Pinnacle, puis avec la médiane des mu des autres (hors Pinnacle et hors lui-même). Garder le plus petit des deux.
4. Parier si ce gain est entre 2 % et 12 %. Au-delà : erreur probable, ne pas jouer. Un pari par match, le meilleur. Ignorer un livre dont la marge est hors 0 à 9 %. Pas de cote minimale testée.
5. Moment : près du coup d'envoi (seul moment testé). Relever la cote 5 minutes après pour voir si elle était jouable.
Volume : environ 440 paris par saison avec 20 livres. La saison finit en janvier : peu de matchs d'ici fin août 2027.

## À suivre en paper sans y croire encore
- R2 : NFL, moins de points, stade ouvert, vent prévu ≥ 12 mph. Le vent des données est celui MESURÉ au match. Avec une prévision imparfaite (corrélation 0,8), le gain simulé tombe de 9,0 à 6,3 %.
- R3 : NHL prolongation. Garder la piste existante : +18, +11, +31 % sur 2022-25, puis -2 % au coffre.

## Erreurs de données trouvées
- BobbyPalms NHL : cotes « victoire » d'une bonne partie de 2019-20 et de presque tout 2020-22 = temps réglementaire (nul manquant). À ne pas utiliser comme cotes à 2 issues.
- MLB handicaps : signe faux sur environ 38 % des matchs 2023, 13 % en 2022, 5 % en 2021. Corrigé avec la cote de victoire.
- Fichier MLB multi-bookmakers (SBR) : la « dernière cote » contient des cotes EN DIRECT (écarts > 10 points dans environ 11 % des matchs 2021 ; faux gain de +26 % sur les totaux). Seule l'ouverture est utilisable.

## Donnée manquante la plus utile
Cotes NCAAF 2020-2026 AVEC prix et heure de relevé, de 10 bookmakers ou plus dont Pinnacle. À défaut, enregistrer nos 133 bookmakers toutes les 5 minutes sur NCAAF, NFL et MLB.

## Sources ajoutées
cfbfastR-data (CC BY 4.0, 1,03 M lignes, 2006-2025) ; ArnavSaraogi/mlb-odds-scraper (licence non indiquée dans le dépôt, 2021-août 2025) ; Retrosheet via chadwickbureau (gratuit, mention obligatoire).
