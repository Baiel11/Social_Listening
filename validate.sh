#!/bin/sh
# Run from a terminal with Docker Desktop access.
set -eu
cd "$(dirname "$0")"
export MAX_VIDEOS=5

docker version --format 'Docker server {{.Server.Version}}'
docker compose --profile job config -q
docker compose build collector
docker compose up -d --wait db
previous=0
for run in 1 2; do
    echo "Collection $run of 2 (up to five videos)"
    docker compose run --rm collector
    counts=$(docker compose exec -T db psql -XAt -F ' ' -U social -d social -v ON_ERROR_STOP=1 < stats.sql)
    echo "accounts posts comments replies metrics"
    echo "$counts"
    set -- $counts
    if [ "$#" -ne 5 ] || [ "$1" -lt 1 ] || [ "$2" -lt 1 ] || [ "$5" -le "$previous" ]; then
        echo "Check failed. Expected accounts, posts and increasing metrics." >&2
        exit 1
    fi
    previous=$5
done
echo "Both runs completed. Compare the first four counts for changes in live data."
