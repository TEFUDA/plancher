# Basket : rapport de chasse (29/12/2026)
**Verdict : un vrai signal, les arbitres et le total de points en NCAAB, confirmé au coffre. Mais il n'est pas jouable aujourd'hui : le trio n'est en général pas annoncé avant le match (hors tournoi NCAA). Aucune règle jouable avant le match n'a passé le coffre.**

Données trouvées : archive NCAAB multi-livres (JDSB123/ncaam-historical-data, AUCUNE licence affichée) : 27 600 matchs, environ 14 livres, cotes prises 5 min avant le match, prix complets de 2020-21 à 2024-25. Arbitres et statistiques : SportsDataverse (CC BY 4.0, cotes exclues de la licence).
Essais : environ 770 lignes regardées à la main + 111 624 combinaisons de situations balayées par la machine. Coffre ouvert 1 fois, 3 règles. Coffre NCAAB multi-livres = 2024-25, car cette archive n'a pas les prix de 2025-26.

| Idée (période de recherche) | n | rendement ± 95 % |
|---|---|---|
| Arbitres NCAAB, total, écart prévu >= 1,5 pt, meilleure cote | 3 799 | +9,5 ± 3,0 |
| idem chez un seul livre | 4 697 | +6,3 ± 2,7 |
| Groupe d'arbitres de la conférence -> PLUS (devinable avant), meilleure cote | 3 623 | +5,7 ± 3,1 ; fragile, change selon l'indice |
| Favori NCAAB (cote < 2,5) en retard sur les autres livres | 2 861 | +3,8 ± 2,6 |
| même favori sans retard | 7 975 | +0,1 ± 1,5 |
| Handicap NCAAB en retard (avantage > 1 %) | 3 582 | +3,2 ± 3,1 |
| Total NCAAB en retard | 2 962 | +0,6 ± 3,5 |
| 1re mi-temps NCAAB en retard : handicap / total (1 saison) | 987 / 1 510 | +2,4 ± 5,9 / -1,8 ± 4,8 |
| Total 1re mi-temps incohérent avec le match (10 % extrêmes) | 979 | +2,3 ± 5,9 |
| Handicap qui suit la cote de victoire (10 % extrêmes) | 3 656 | -2,5 ± 3,1 |
| Suivre les livres pointus, total (écart >= 1) | 719 | +2,9 ± 6,9 |
| Situations (repos, voyage, altitude, neutre, séries...) handicap et total, 3 ligues | 111 624 combinaisons | pas mieux que le hasard, disparaît ensuite |
| NBA ouverture, 20 % des mouvements prédits les plus forts | 2 564 | +1,7 ± 3,7 |
| NBA contre l'équipe à étoile absente la veille (domicile / extérieur) | 2 280 / 2 178 | -2,3 ± 3,9 / -0,5 ± 4,0 |
| NBA rythme en hausse -> PLUS à l'ouverture | 1 587 | +0,1 ± 4,7 |
| NBA 2e mi-temps, MOINS après une 1re à -12 pts | 1 898 | +2,4 ± 4,2 |
| Arbitres NBA (publiés le matin), clôture, un livre | 2 802 | +1,0 ± 3,5 |
| Arbitres WNBA, total, 20 % extrêmes | 317 | +5,3 ± 10,4 (corrélation nulle) |

## Coffre
- **R2 arbitres NCAAB : confirmé.** 2024-25, meilleure cote : n 1 608, **+6,9 ± 4,7**. Un seul livre : 2024-25 +2,7 ± 4,6 (1 636) ; 2025-26 +2,8 ± 4,2 (1 985) ; 2026-27 +5,8 ± 7,3 (650) ; ensemble +3,2 ± 2,9, quand « tout PLUS » perd 3,7 à 6,0 %. Cote 1/2/3 % plus basse : environ +5,8 / +4,8 / +3,7 (calcul). Témoin de recherche, arbitres permutés le même jour, 25 tirages : meilleur +6,1 % contre +10,5 % pour le vrai ; corrélation 0,015 au plus contre 0,068.
- **R1 favori en retard : non confirmé**, n 947, -0,8 ± 4,5. **R3 arbitres NBA : non confirmé**, n 550, -3,1 ± 8,0 (corrélation 0,044 ± 0,047, même taille qu'en recherche, mais trop petite pour payer la marge).

## Règle R2, prête à coder
Pour chaque arbitre, sur ses matchs finis depuis plus de 20 h : moyennes (points - ligne), lancers francs, fautes et possessions par rapport à l'attendu des deux équipes, ramenées vers 0 (60 matchs pour les points, 40 pour le reste). Somme du trio, puis Ridge (50) appris sur les saisons passées. Écart prévu >= +1,5 : PLUS ; <= -1,5 : MOINS. Meilleure cote ; cote minimale conseillée 1,90 (non testée séparément). Moment : dès que le trio est connu, avant le match. Données en direct : les trois noms, le total et ses cotes. Code : ouvre.py, arb6.py, arb.py.
Ce qui peut la casser : trio inconnu avant le match ; noms saisis après coup ; 2020-21 presque nul (+3 % à la meilleure cote, -1 % chez un livre) ; surtout des PLUS.

## Suite
1. Vérifier dès ce soir à quelle heure les arbitres apparaissent (fiche ESPN ou autre source autorisée) avant et juste après le coup d'envoi. C'est ce point qui décide si le filon vaut de l'argent.
2. Si oui : paper R2 tout de suite. Sinon : mesurer les totaux en direct dans les premières minutes (jamais testé).
3. Paper en simple observation : groupe d'arbitres de la conférence et handicap en retard (hors coffre).
Donnée manquante la plus utile : trios NCAAB horodatés avant le match ; ensuite cotes NBA multi-livres après 15 h (Paris) et marchés de fautes / lancers francs.
