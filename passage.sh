#!/bin/bash
# Un passage : rattrape le marché, puis publie sur la branche « trading ». Un commit par semaine, remplacé à chaque passage.
code=0
if [ "$1" = sonde ]; then python3 sonde.py; exit; fi
if [ "$1" = repetition ]; then python3 lancer.py repetition || code=1; elif [ -f etat.npz ]; then python3 lancer.py || code=1; else echo "pas encore de départ : lancer « repetition »"; fi
python3 memes.py || code=1
# marchés du monde : une fois par jour, après la clôture de New York (la nuit suivante si un passage a été manqué)
hier=$(date -u -d '23 hours ago' +%F)
if [ "$1" = monde ]; then pip install -q yfinance && python3 monde.py repetition || code=1
elif [ -f monde_equipes.json ] && [[ "$(cat monde_jour.txt 2>/dev/null)" < "$hier" || ( "$(date -u +%H)" = 23 && "$(cat monde_jour.txt)" != "$(date -u +%F)" ) ]]; then pip install -q yfinance && python3 monde.py || code=1; fi
git config user.name arene; git config user.email arene@users.noreply.github.com
sem=$(date -u +%G-S%V)
git add -A
if ! git diff --cached --quiet; then
  if [ "$(git log -1 --format=%s)" = "résultats $sem" ]; then
    git commit -q --amend --no-edit && git push -q --force-with-lease origin HEAD:trading || code=1
  else
    git commit -qm "résultats $sem" && git push -q origin HEAD:trading || code=1
  fi
fi
exit $code
