#!/bin/sh
# Independent containers. Wait for both, even if one exits early.
set -eu
cd "$(dirname "$0")/.."
docker compose up -d --wait db
docker compose run --rm -T --no-deps youtube &
youtube=$!
docker compose run --rm -T --no-deps appstore &
apple=$!
yt=0
ios=0
wait "$youtube" || yt=$?
wait "$apple" || ios=$?
echo "Exit codes: youtube=$yt appstore=$ios"
[ "$yt" -eq 0 ] && [ "$ios" -eq 0 ]
