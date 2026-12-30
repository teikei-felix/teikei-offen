#!/usr/bin/env bash
# ablegen.sh <messung.json> [<zweite.json>] – trägt die Messung ein und legt Stand und Historie auf den Zweig «puls», immer nur ein Stand.
# Gibt es den Zweig, muss sein Stand auch ankommen; sonst bricht der Lauf ab und die Historie bleibt, wie sie ist.
set -euo pipefail
mkdir alt
zweig=$(git ls-remote --heads origin puls)
neu=
if [ -n "$zweig" ]; then
  git fetch -q --depth 1 origin puls
  git show FETCH_HEAD:webseiten.json > alt/webseiten.json
  git show FETCH_HEAD:historie.json > alt/historie.json
else
  neu=--neu
fi
python3 webseiten-puls/puls.py eintragen alt aus "$@" $neu
cd aus
git init -q -b puls
git add webseiten.json historie.json
git -c user.name=webseiten-puls -c user.email=webseiten-puls@users.noreply.github.com commit -qm "Webseiten-Puls"
git push -qf "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" puls
