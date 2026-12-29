#!/bin/bash
# Un passage : rattrape le marché, puis publie sur la branche « trading ». Un commit par semaine, remplacé à chaque passage.
code=0
if [ "$1" = sonde ]; then pip install -q yfinance; python3 sonde.py; exit; fi
if [ "$1" = repetition ]; then python3 lancer.py repetition || code=1; elif [ -f etat.npz ]; then python3 lancer.py || code=1; else echo "pas encore de départ : lancer « repetition »"; fi
python3 memes.py || code=1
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
