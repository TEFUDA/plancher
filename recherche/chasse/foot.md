# FOOTBALL : rapport du chercheur (29/12/2026)
**Verdict : le filon n° 1 est réel mais un peu surévalué, et j'en ai une version plus riche (+7,4 % ± 4,0 au coffre-fort).** Elle reste tirée surtout de données 2015-16 ; les saisons récentes vont dans le même sens sans le prouver.

**Erreur trouvée dans le filon n° 1.** 1 359 matchs avec prolongation ou tirs au but étaient réglés au score final, alors qu'un pari 1X2 se règle à 90 min. Corrigé (sept. 2015 à sept. 2016, mêmes 12 766 paris) : +7,6 % devient +6,1 % ± 1,6. closing_odds.csv.gz a sans doute le même défaut (non vérifié).

**Essais :** environ 540 à la main + une grille de 1 440 règles + 48 plans de mise. Coffre ouvert 1 fois, 3 règles écrites avant. Hasard (même grille, 100 mondes) : meilleur score 4,4 ; vrai : 9,5.

| Idée (recherche, avant oct. 2016 sauf mention) | n | rendement ± 95 % |
|---|---|---|
| Juste prix = bookmakers meneurs, cote 1,2-4, écart 4-15 % (R1) | 25 357 | +7,4 ± 1,5 |
| Même règle, cote 1 h / 3 h après si encore là | 18 759 / 12 627 | +6,0 ± 1,8 / +5,1 ± 2,2 |
| Même règle, 2 % plus bas / 2e meilleure cote | 25 357 | +5,2 / +4,4 ± 1,5 |
| Écart sur la moyenne > 4 % mais pointus en dessous | 1 632 | -3,4 ± 4,8 (piège) |
| Mouvement des pointus +2 % en 3 h, livre immobile | 7 136 | +5,7 ± 2,2 (pas mieux) |
| Suivre ce mouvement avec un écart de 1-2 % | 7 840 | +1,6 ± 2,0 (non prouvé) |
| Nuls en retard > 2 % | 2 938 | +8,6 ± 7,0 |
| Cotes 4-6 en retard (R1) ; 1 h après | 10 499 ; 7 806 | +4,2 ± 3,8 ; +1,7 ± 4,4 |
| Jeunes, féminin, amicaux (R1) | 2 574 | +10,7 ± 4,5 |
| Modèle LightGBM qui prévoit la clôture (> 4 %, favoris) | 8 466 | +7,1 ± 2,1 (pas mieux que la règle) |
| bwin / Unibet / Betclic (meneurs > 4 %) | 7 084 / 4 651 / 555 | +7,2 ± 2,8 / +2,9 ± 3,7 / +0,5 ± 10 |
| Totaux 2,5, max contre Pinnacle et moyenne > 1 % (2019-21) | 1 177 | +7,5 ± 5,3 (à suivre en paper) |
| Handicaps, max contre Pinnacle > 2 % (2019-21) | 1 611 | +5,6 ± 4,3 (à suivre en paper) |
| Autre source 2005-21, suiveurs contre meneurs > 2 %, cote 1,2-2,5 | 6 252 | +4,4 ± 2,4 |
| Paris sûrs > 2 % entre livres | 7 798 matchs sur 80 327 | encore là 1 h après : 48 % |

**Qui mène :** Pinnacle, bet-at-home, BetVictor, bet365, Betclic, SBOBET, 188BET, Ladbrokes. **Qui suit :** William Hill, bwin, myBet, 888sport, Sportingbet, Interwetten, Betway ; Unibet un peu. Betclic mène : ne pas y chercher de retard. Sans Pinnacle, le résultat est le même (+7,3 %). Après 1 h, 65 % des cotes sont encore là ; 2 h : 56 % ; 3 h : 52 %.

**Coffre-fort**
- R1, 1er oct.-19 nov. 2016 : 3 574 paris, **+7,4 % ± 4,0**, avance sur la clôture +6,2 % (oct. +9, nov. +2). Prise 1 h après : +5,7 % ± 4,8. Cote 2 % plus basse : +5,3 % ± 3,9.
- R2, Unibet + bwin : 1 521 paris, +7,0 % ± 6,1 ; prise 1 h après : -0,5 % ± 8,2. Donc en France, seulement si on parie dans les minutes qui suivent.
- R3, autre source, 2022-26 : 562 paris, +5,4 % ± 10,6 (-8, +8, +7, +15 par saison) : bon sens, pas une preuve.
- Limite : ces périodes avaient déjà servi à juger la règle de base ; elles ne sont pas vierges.

**Règle à coder (R1)**
1. Pour chaque livre, retirer la marge (méthode puissance). Médiane des justes prix sans le livre joué, 7 autres livres au moins.
2. Juste prix = cette médiane corrigée, en logit, de l'écart moyen des meneurs cotés (2 au moins, jamais le livre joué).
3. Parier domicile, nul ou extérieur si : cote 1,20-4,00 ; cote x juste prix entre 1,04 et 1,15 ; cote x médiane entre 1,01 et 1,30 ; livre autre que Pinnacle, SBOBET, 188BET, 12BET ; écarter un livre qui semble avoir inversé les équipes.
4. De 61 h avant jusqu'au coup d'envoi, dès le premier signal, 1 pari par match. Règlement à 90 min. Noter aussi la cote 5, 15 et 60 min après, et la clôture.
5. Mise conseillée : quart de Kelly sur 70 % de l'écart, plafond 2 % du capital, 50 % engagés au plus.

**100 €/mois pendant 12 mois (1 200 € versés ; simulation sur les données de recherche, donc optimiste ; cote prise 1 h après, mise max 50 €)**
- Tous livres, 3 paris/jour : médiane 2 055 €, 10 % pires 1 442 €, chute médiane -20 % (10 % pires -29 %).
- Unibet + bwin, 3 paris/jour : médiane 1 508 €, 10 % pires 1 189 €, chute médiane -23 %, 12 % de chances de finir perdant.
- Kelly entier : chute médiane de -53 à -90 % selon le cas. À proscrire.

**Ce qui peut le casser :** cotes affichées par le comparateur mais déjà retirées chez le bookmaker (invérifiable ici) ; comptes gagnants limités (les auteurs des données le racontent) ; cotes erronées annulées ; meneurs et suiveurs différents en 2026 ; versions françaises d'Unibet et bwin moins généreuses que celles de 2016.

**Donnée qui aiderait le plus :** nos propres relevés 2026 des 133 livres, toutes les 5 à 10 min, avec heure exacte, pour recalculer qui mène et la durée réelle des écarts. À environ 65 signaux par jour, comme en 2015-16, 3 à 4 semaines de paper suffisent pour juger l'avance sur la clôture ; il faut environ 3 mois pour le rendement.

Scripts : base.py (résultats à 90 min), ev.py (table des écarts), a1 à a12.py ; règles : coffre.md. Sources : jeu Kaunitz « Beat The Bookie » (dépôt sous GPL v3) et football-data.co.uk (licence à vérifier avant tout usage commercial).
