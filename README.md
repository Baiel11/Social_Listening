# O! Social Listening

Two Python collectors run in parallel in Docker and save public YouTube videos, comments and metrics plus Apple App Store metadata and ratings to PostgreSQL. Alembic manages schema changes. Upserts prevent duplicate entities while each run adds historical snapshots.

## First run

Requires Git, Docker Compose v2+ and outbound HTTPS. On KPI, use an SSH session with the corporate proxy variables exported.

```sh
git clone https://github.com/Baiel11/Social_Listening.git begemberdiev-social
cd begemberdiev-social
umask 077
cp .env.example .env
nano .env
```

Set a strong `POSTGRES_PASSWORD`, a YouTube Data API v3 key in `YOUTUBE_API_KEY`, and the official channel IDs or handles in `YOUTUBE_CHANNEL`. Check `APPSTORE_IDS`. Separate multiple channels or apps with commas. Keep `.env` private.

```sh
sh scripts/start.sh
```

This runs tests, builds both images, waits for PostgreSQL, applies migrations, runs both collectors once and prints row counts. Look for `Exit codes: youtube=0 appstore=0`.

## Existing checkout

| Task | Command |
|---|---|
| Pull updates and run | `git pull --ff-only && sh scripts/start.sh` |
| Collect again without rebuilding | `sh scripts/run-all.sh` |
| Check database health, job results and counts | `sh scripts/status.sh` |

On KPI, reuse the existing checkout and `.env`. All checkouts on the same Docker host share the `begemberdiev-social` database volume.


Link to Research: https://app.notion.com/p/Social-Media-Listening-43d2b757f633806692b6dd94a6e96e62?source=copy_link
Link to Presentation: InternProject/social_listening/docs/O! Social Listening предложение.pdf
