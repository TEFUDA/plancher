# Arène de trading en papier

Argent fictif uniquement : le code lit des prix publics et ne sait passer aucun ordre.

- `moteur.py`, `lancer.py` : 35 000 robots crypto (+ 60 figés), un passage rattrape toutes les heures manquées.
- `memes.py` : 10 502 robots memecoins (Solana), dont les règles du post « Grok ».
- `these.py` : six méthodes publiées, sans réglage, puis leur ensemble à risque égal. Ne pas ajuster les règles après coup.
- `etapes.py` : stratégies par étapes de 100 € à 1 million, et leurs chances réelles.
- `vague.py`, `vent.py` : la méthode « plat, cassure, vague, on coupe », avec ou sans le vent (tendance, taux de la Fed, argent injecté ; données de la Fed via DBnomics, taux à 3 mois via Yahoo).
- `radar.py` : configurations qui précèdent un grand mouvement, et un capital unique qui les enchaîne.
- `sceptique.py` : milliards de combinaisons, un seul examen, puis 100 € fictifs par mois. Ne pas modifier les seuils après coup.
- `fusees.py` : débusqueur, tickets de 1 € sur des memecoins encore petits, comparés à un tirage au sort.
- `monde.py` : des millions de robots (marché × technique) sur les bourses, devises et matières premières du monde, une fois par jour.
  Ne jamais changer l'ordre des signaux : les équipes déjà choisies les désignent par leur numéro.
  Prix : Yahoo Finance via yfinance, pour un usage personnel ; ils ne sont pas publiés ici.
- `arene.html` : la page de suivi.
- `test_moteur.py`, `test_memes.py`, `test_monde.py` : pas de triche avec le futur, pas de gain caché sur du hasard.

## Mise en route
1. Tout ce dossier va dans la branche `trading` du dépôt.
2. `a-mettre-sur-main/trading.yml` va dans `.github/workflows/` de la branche `main`.
3. Actions > trading > Run workflow, commande `repetition` : rejoue les années passées puis donne le départ.

## Limites connues
- Monde : la liste contient surtout des sociétés qui ont survécu, le passé est donc flatté.
- Prix en dollars, comptés comme des euros ; marchés choisis parmi ceux qui ont survécu : le passé est donc flatté.
- Memecoins : ni historique du créateur, ni achats groupés, ni gros portefeuilles (pas de source gratuite vérifiée) ;
  les règles du post sont donc reproduites en partie. Achats simultanés traités l'un après l'autre.
