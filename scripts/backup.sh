#!/bin/sh
# Save outside the checkout. Verify only in a disposable, network-isolated DB.
set -eu
cd "$(dirname "$0")/.."
umask 077
dir=${BACKUP_DIR:-"$HOME/begemberdiev-social-backups"}
mkdir -p "$dir"
dest=$(mktemp -d "$dir/backup-$(date +%Y%m%d-%H%M%S)-XXXXXX")
docker compose exec -T db pg_dump -U social -d social -Fc > "$dest/social.partial"
mv "$dest/social.partial" "$dest/social.dump"
echo "Saved $dest/social.dump"

# This instance accepts only local socket connections. No ports or persistent volume.
id=$(docker run -d --rm --network none --memory 512m --cpus 1 \
    --name "begemberdiev-social-restore-$$" --tmpfs /var/lib/postgresql/data \
    -e POSTGRES_USER=social -e POSTGRES_HOST_AUTH_METHOD=trust \
    postgres:16-alpine -c listen_addresses=)
trap 'docker stop "$id" >/dev/null' EXIT
trap 'exit 1' HUP INT TERM
# PID 1 becomes postgres after the entrypoint stops the temporary init server.
docker exec "$id" sh -ec '
    for i in $(seq 1 60); do
        if [ "$(cat /proc/1/comm)" = postgres ] && pg_isready -q -U social; then exit 0; fi
        sleep 1
    done
    exit 1'
docker exec -i "$id" pg_restore --exit-on-error -U social -d social < "$dest/social.dump"
echo "Restore verified. Keep the dump private and remove it within the data retention period."
