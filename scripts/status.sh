#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

query() {
    docker compose exec -T db psql -X -U social -d social -v ON_ERROR_STOP=1 "$@"
}

youtube_counts() {
    query "$@" <<'SQL'
SELECT (SELECT count(*) FROM accounts) AS accounts,
       (SELECT count(*) FROM posts) AS posts,
       (SELECT count(*) FROM comments) AS comments,
       (SELECT count(*) FROM comments WHERE parent_id IS NOT NULL) AS replies,
       (SELECT count(*) FROM metrics) AS metrics;
SQL
}

appstore_counts() {
    query "$@" <<'SQL'
SELECT (SELECT count(*) FROM applications) AS applications,
       (SELECT count(*) FROM app_snapshots) AS snapshots;
SQL
}

case "${1:-}" in
    --youtube-counts) youtube_counts -At -F ' '; exit ;;
    --appstore-counts) appstore_counts -At -F ' '; exit ;;
    "") ;;
    *) echo "Unknown status option" >&2; exit 1 ;;
esac
docker compose ps db
query <<'SQL'
SELECT version_num AS schema_revision FROM alembic_version;
SELECT DISTINCT ON (platform) platform, started_at, finished_at, exit_code,
       CASE WHEN finished_at IS NULL THEN 'running or interrupted'
            WHEN exit_code = 0 THEN 'success'
            WHEN exit_code = 2 THEN 'quota exhausted'
            ELSE 'failed or partial' END AS status
FROM job_runs ORDER BY platform, id DESC;
SQL
appstore_counts
youtube_counts
