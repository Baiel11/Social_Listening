#!/bin/sh
# One collection pass. Deleting PostgreSQL data always requires an explicit flag.
set -eu
cd "$(dirname "$0")/.."
case "$#:${1:-}" in
    0:|1:--reset) ;;
    *) echo "Usage: sh scripts/start.sh [--reset]" >&2; exit 2 ;;
esac

export COMPOSE_PROJECT_NAME=begemberdiev-social
if [ "${1:-}" = --reset ]; then
    # Use only the tracked Compose file, never extra volumes from local overrides.
    export COMPOSE_FILE="$PWD/docker-compose.yml"
fi
docker compose --profile job config -q
sh scripts/test.sh
docker compose build youtube appstore

if [ "${1:-}" = --reset ]; then
    # Check settings inside the built images without printing values or starting db.
    docker compose run --rm -T --no-deps --entrypoint sh youtube -ec \
        ': "${YOUTUBE_API_KEY:?missing YOUTUBE_API_KEY}" "${YOUTUBE_CHANNEL:?missing YOUTUBE_CHANNEL}"'
    docker compose run --rm -T --no-deps --entrypoint sh appstore -ec \
        ': "${APPSTORE_IDS:?missing APPSTORE_IDS}"'
    docker image inspect postgres:16-alpine >/dev/null 2>&1 || docker compose pull db
    # Include one-off containers launched by compose run.
    active=$(docker ps --filter "label=com.docker.compose.project=$COMPOSE_PROJECT_NAME" \
        --format '{{.Label "com.docker.compose.service"}}')
    active=$(printf '%s\n' "$active" | grep -Ex 'youtube|appstore' || true)
    if [ -n "$active" ]; then
        echo "Collectors are still running. Wait for them to finish before resetting." >&2
        exit 1
    fi
    echo "Deleting begemberdiev-social containers, network and PostgreSQL volume."
    docker compose --profile job down --volumes
    remaining=$(docker volume ls -q --filter 'name=^begemberdiev-social_pgdata$')
    if [ -n "$remaining" ]; then
        echo "Database volume still exists. Stopping before collection." >&2
        exit 1
    fi
fi

result=0
sh scripts/run-all.sh || result=$?
sh scripts/status.sh
exit "$result"
