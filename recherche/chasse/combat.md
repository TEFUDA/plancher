# Combat (UFC) + tennis : rapport
**Verdict : un filon UFC sérieux à l'OUVERTURE des cotes, à suivre en paper. Il a tenu au coffre, mais rien ne prouve encore qu'on puisse miser à ces cotes. Une 2e règle, plus faible, se joue près du combat. Tennis : rien.**

Environ 1 420 essais (UFC 1 100, tennis 320). Coffre UFC (2025-26, 961 combats) ouvert UNE fois, 3 règles écrites avant (coffre.md) ; les contrôles d'après ont relu ces mêmes données sans changer les règles. Coffre tennis jamais ouvert.

| Règle | Apprentissage | Coffre 2025-26 | Coffre, cote -2 % | Avance sur clôture (coffre) |
|---|---|---|---|---|
| R1 modèle à l'ouverture (2016-24) | 603 paris, +10,3 % ± 6,9 | 211 paris, **+13,3 % ± 13,5** (2025 +18 ; 2026 +10) | +11,0 % | +8,4 % ± 5,3 |
| R1 sans ouvertures suspectes | 588, +10,2 % ± 6,9 | 201, +9,1 % ± 12,4 | +6,9 % | +3,8 % |
| R2 jeune + meilleur frappeur, à l'ouverture | 721, +11,6 % ± 5,9 | 138, **+13,8 % ± 14,8** (2025 +9 ; 2026 +19) | +11,6 % | +6,9 % ± 7,4 |
| R2 sans ouvertures suspectes | 707, +10,9 % ± 5,9 | 135, +7,6 % ± 12,2 | +5,4 % | +2,7 % |
| R3 gros favori contre plus vieux, meilleure cote de clôture | 1 144, +4,7 % ± 2,8 | 212, **+4,6 % ± 6,3** (2025 +5 ; 2026 +4) | +2,5 % | -2,9 % |

Les ± du coffre touchent ou contiennent zéro : le coffre confirme le sens, pas la taille. Attente raisonnable : R1/R2 +3 à +6 %, R3 0 à +3 %. Volume : environ 100 paris par an pour R1, 70 pour R2 (beaucoup en commun), 110 pour R3.

## Pourquoi R1/R2 est crédible, et ce qui peut le casser
- La cote d'ouverture sous-estime l'âge, la frappe nette et l'Elo ; elle bouge ensuite dans ce sens (âge : t = -7,5). R1 prédit la clôture, pas le résultat. Variables mélangées au hasard (150 tours) : 6 paris passent le seuil au lieu de 603.
- Test de fuite (cote publiée avant un combat intercalé) : en ignorant tout combat des 120 derniers jours, +7,2 % puis +16,3 % au coffre. Ça tient.
- **Le retard tue l'avance** (2016-26) : +9,8 % à l'ouverture ; à mi-chemin de la clôture il reste +5,5 % mais plus d'avance ; R1 payé à la meilleure clôture au coffre : +3,9 % ± 11,6.
- **Erreurs d'ouverture** : 132 combats semblent avoir des côtés inversés. Exemple : Jauregui à 6,96, clôture 1,11, soit 2,8 points des 13,3 % du coffre à lui seul. Un bookmaker annulerait sans doute ce pari.
- La source prévient que la première cote n'était pas forcément jouable ; un seul bookmaker inconnu, limites sûrement basses. 2020-21 : R1 autour de zéro.
- R3 : ne bat pas la clôture ; repose sur le biais « favori pas assez cher ». Coffre pas totalement vierge : les favoris < 1,25 avaient déjà été lus sur 2013-2026.

## Autres idées testées (apprentissage 2013-24)
| Idée | n | Rendement |
|---|---|---|
| Favori < 1,25, meilleure clôture / cote -2 % | 796 | +3,7 % ± 2,8 / +1,6 % ± 2,7 (remplacé par R3) |
| Favori > 70 % contre plus JEUNE | 505 | -3,2 % ± 4,7 |
| Modèle complet contre la clôture, EV > 5 % | 1 822 | +1,5 % ± 5,2 ; boosting -3,2 % ± 5,7 |
| Favori < 1,5 contre débutant UFC | 299 | +8,4 % ± 5,6 (sous le meilleur du hasard) |
| Allonge +10 cm, favori < 1,5 | 382 | +6,8 % ± 5,3 (idem) |
| Outsiders ≥ 4, meilleure clôture | 1 082 | -23,6 % ± 11,2 |
| Absence, KO subi, séries, catégorie, 3/5 rounds, carte, pays, femmes, lutteur/frappeur, dispersion | 940 cases | à la clôture, meilleur z 2,9 ; le hasard fait 2,8 en médiane : rien |
| Tennis, 313 cases (repos, enchaînement, 3 sets la veille, séries, face-à-face, Elo) | 3 523 matchs | meilleur z 1,9 ; hasard 2,1 : rien |
| Tennis, modèle à l'ouverture, EV > 0 | 284 | +3,8 % ± 22,3, avance -0,8 % |

Non testables : remplaçant de dernière minute, pesée manquée (UFC) ; surface, tournoi, retour après abandon (tennis). Le combattant 1 gagne 58 % des combats, 2,3 points de plus que sa cote : ordre jamais utilisé.

## Règles exactes à coder (paper)
- **R1** : dès la 1re cote UFC d'un bookmaker. p0 = proba sans marge (proportionnelle). logit(p) = logit(p0) + somme(coefficient × valeur) + 0,0008 × logit(p0), coefficients dans modele_R1.json, valeurs dans variables.py et prep.py ; normaliser les deux p à 1. Parier si p × cote > 1,02.
- **R2** : même moment ; au moins 5 ans de moins ET (coups significatifs donnés - reçus par 15 min, combats UFC précédents) supérieur de plus de 10 à celui de l'adversaire.
- **R3** : juste avant le combat ; proba sans marge (milieu des cotes) > 70 %, adversaire plus vieux, à la meilleure cote. Écarter si max/min des cotes ≥ 1,25 ou si les deux meilleures cotes donnent plus de 3 % d'arbitrage. Cote minimale non testée.
- R1/R2 : pas de cote minimale. Garde-fou conseillé, NON testé : ignorer une cote isolée qui contredit les autres bookmakers sur le favori. Noter l'heure, le bookmaker, la cote 10 et 60 min après, et la clôture.
- En direct : cotes par bookmaker, âge, allonge, taille, garde, classement, statistiques par combat depuis 2013.

## Donnée qui aiderait le plus
L'historique horodaté des cotes UFC PAR bookmaker dès la première publication : il dirait si l'ouverture est jouable et combien de temps. À défaut, le paper : juger d'abord l'avance sur la clôture, plus rapide à lire que le rendement.

Sources : nlbair/ufc-data (CC BY 4.0 ; ufcstats, BestFightOdds, MMA Decisions) ; minmaxxxer/pinnacle-historical-odds (fichier LICENSE joint). Aucun fichier tennis-data.co.uk touché.
