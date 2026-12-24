#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
platform=${1:-youtube}
case "$platform" in
    youtube) export MAX_VIDEOS=5 ;;
    appstore) ;;
    *) echo "Usage: sh scripts/validate.sh [youtube|appstore]" >&2; exit 1 ;;
esac

docker compose --profile job config -q
docker compose build "$platform"
docker compose up -d --wait db
previous=0
for run in 1 2; do
    docker compose run --rm "$platform"
    counts=$(sh scripts/status.sh "--$platform-counts")
    set -- $counts
    if [ "$platform" = appstore ]; then
        echo "Run $run (applications, snapshots): $counts"
        [ "$#" = 2 ] && [ "$1" -gt 0 ] || exit 1
        if [ "$run" = 2 ] && [ "$1" != "$apps" ]; then
            echo "Expected stable application count." >&2
            exit 1
        fi
        apps=$1
        observations=$2
    else
        echo "Run $run (accounts, posts, comments, replies, metrics): $counts"
        [ "$#" = 5 ] && [ "$1" -gt 0 ] && [ "$2" -gt 0 ] || exit 1
        observations=$5
    fi
    if [ "$observations" -le "$previous" ]; then
        echo "Expected increasing observation counts." >&2
        exit 1
    fi
    previous=$observations
done
