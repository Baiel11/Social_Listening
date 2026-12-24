# O! Social Listening

The YouTube job resolves an official channel, reads its uploads playlist, batches video statistics and pages through public comments and replies. PostgreSQL keeps one row per (platform, external_id) in accounts, posts and comments. Each observed counter gets a new metrics row per run. No owner analytics or private data. There is no scheduler.

## One-command startup

From the repository root with both collectors configured in .env, run the following command.

    sh scripts/start.sh

This runs offline tests, builds both images, waits for PostgreSQL, runs both collectors once with automatic migrations, then prints status and counts. It keeps existing data. On KPI use the SSH session with the approved proxy variables exported.

For a fresh database only, run `sh scripts/start.sh --reset`. **This permanently deletes the begemberdiev-social PostgreSQL volume on the selected Docker host.** Stop collection first and back up any data you need. The command checks tests, builds, required settings and PostgreSQL image availability before deletion. It uses only docker-compose.yml, ignoring local overrides. It preserves .env, images, build cache and external backups. Live API access is tested during collection, after reset. For repeat collection without rebuilding or testing, use `sh scripts/run-all.sh`.

## 1. Prepare a machine

Use Docker with Compose v2 or newer and a POSIX shell. On Mac start Docker Desktop. Run from the folder containing docker-compose.yml. Use a separate .env on each machine. Keep it out of chat, screenshots and Git.

    docker version
    docker compose version
    umask 077
    test -e .env || cp .env.example .env
    chmod 600 .env
    nano .env

- POSTGRES_PASSWORD — replace the example with a unique random password before the first start. Use a password manager or run `openssl rand -hex 24` privately. Keep it unchanged for the lifetime of the database volume.
- YOUTUBE_API_KEY — enable YouTube Data API v3 in your Google Cloud project and create an API key restricted to that API. Any IP restrictions must allow the machine's outbound address. [Google setup](https://developers.google.com/youtube/v3/getting-started)
- YOUTUBE_CHANNEL — one or more verified official channels separated by commas. Use a UC ID, @handle, /channel/UC... URL or /@handle URL. Example: `YOUTUBE_CHANNEL=UCfirst,https://www.youtube.com/@second`. Channels run sequentially. Aliases resolving to the same ID are collected once per run. An invalid channel stops the job.
- MAX_VIDEOS — start with 5. This limits uploads scanned per channel. Each video's comment pages and replies can still take multiple requests.

Save in nano with Ctrl+O, Enter, Ctrl+X. Use a fresh shell if you exported settings with the same names, since they override .env.

## Apple catalog and independent runs

Set only the variables for the jobs you use, plus POSTGRES_PASSWORD. For Apple, add APPSTORE_COUNTRY=kg and APPSTORE_IDS to .env. Use verified official application IDs or full apps.apple.com links separated by commas, e.g. `APPSTORE_IDS=123,https://apps.apple.com/kg/app/example/id456` (fictional). Country selects the storefront even if a link contains another country.

    sh scripts/validate.sh appstore

This builds and runs Apple twice. Expect a stable application count and growing snapshot count. For normal runs, build after source changes and choose one command below.

    docker compose build youtube appstore
    docker compose run --rm appstore
    docker compose run --rm youtube
    sh scripts/run-all.sh

The last command runs both jobs concurrently in separate containers, waits for both and reports both exit codes. Each receives its own platform settings. The database and migrations are shared dependencies. There is no automatic scheduling or restart of failed jobs.

[Apple Lookup](https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/LookupExamples.html) uses outbound HTTPS to itunes.apple.com without a key. Only catalog metadata is collected. No reviews, RSS or user information. Requests run serially with a 3.2 second gap. Missing or malformed items and timeouts count as failures while later IDs can proceed. HTTP errors stop Apple, including rate limits. Recheck the storefront and ID for missing results. Each successful app commits separately. Applications are keyed by (app_id, storefront). Each observation stores its version, decimal average ratings and rating counts. Absent counters remain NULL. Ratings are distinct from written reviews.

## Database and job health

Before upgrading an existing volume, stop collection and run `sh scripts/backup.sh` while the database is healthy. This creates a private, unencrypted custom dump under ~/begemberdiev-social-backups (override BACKUP_DIR for approved storage), then checks it with pg_restore in a disposable PostgreSQL 16 container without networking. A failed verification leaves the dump for investigation. Only use this helper where a temporary container is approved and the database fits the 512 MB limit. Keep backups within the same retention and access policy as the live data. Scheduled backups and off-host disaster recovery are separate operational tasks.

Every job runs Alembic upgrade head under a PostgreSQL transaction lock, released before collection. Revision 001 creates or adopts the YouTube tables after checking columns and primary keys. Revision 002 adds applications, app_snapshots and job_runs. Revision 003 adds foreign keys for account → post → comment and same-video parent replies, rating/count checks and an app history index. If existing data violates a constraint, PostgreSQL rolls back the migration. Investigate the constraint before retrying. Never stamp a failed upgrade as complete. Never downgrade 002 on a live database without a backup, as it drops those three tables.

    docker compose up -d --wait db
    docker compose run --rm --entrypoint alembic appstore upgrade head
    docker compose run --rm --entrypoint alembic appstore current
    sh scripts/status.sh

Manual upgrade is optional. Add future revisions under migrations/versions and review schema changes before deploying. The DB health check only tests readiness. After migrations, each short-lived job records start, finish and exit code. Status shows latest runs and counts without collected content. Missing finish time means running or interrupted. A DB outage or migration failure can prevent status recording. Use the shell exit codes too.

## 2. Run YouTube twice on each machine

    docker compose --profile job config -q
    docker compose build youtube
    docker compose up -d --wait db
    docker compose run --rm youtube
    sh scripts/status.sh
    docker compose run --rm youtube
    sh scripts/status.sh

Check each command succeeds before continuing. On a fresh volume expect one account per distinct channel, at least one post for an active channel, and positive metrics. Replies are included in comments. Zero comments can mean disabled or empty threads. Try 20 videos to exercise comment ingestion. With unchanged input only metrics should increase. Live uploads and comments can add rows. Missing upstream items are not automatically removed. The job prints processed counts, SQL shows cumulative totals.

Exit 1 can mean partial comment collection or another error. Exit 2 with a quota message means wait for reset. Completed commits survive failures. For HTTP 403 check API enablement, key restrictions and quota. For database authentication check the original password. For network errors check outbound HTTPS to www.googleapis.com from the job. Building also requires registry and Python package access. Never paste expanded Compose config, logs containing data or secrets into AI tools.

To stop only this project's DB and retain the volume use `docker compose stop db`. Keep the database available for the demo as agreed with the server operator.

## 3. Move to KPI

The commercial laptop is the SSH client. Connect through the approved network with VS Code Remote - SSH to begemberdiev@KPI_HOST (replace KPI_HOST with the actual host). Open a remote terminal. Check `hostname`, `whoami`, `docker version` and `docker compose version`. Use the approved server Docker daemon. If access fails contact the operator. Avoid global cleanup commands and other projects.

If KPI has approved GitHub access, run on KPI, replacing REPO_URL with the private repository's clone URL.

    umask 077
    git clone REPO_URL ~/begemberdiev-social
    cd ~/begemberdiev-social
    git rev-parse --short HEAD

For an existing clone use `git pull --ff-only` inside it. If KPI cannot clone, run these in Git Bash or a POSIX terminal on the commercial laptop using the same SSH host. Use a fresh destination for the first transfer.

    git clone REPO_URL social_listening
    cd social_listening
    git archive --format=tar HEAD -o ../begemberdiev-social.tar
    ssh begemberdiev@KPI_HOST 'umask 077 && mkdir ~/begemberdiev-social'
    scp ../begemberdiev-social.tar begemberdiev@KPI_HOST:~/begemberdiev-social/
    ssh begemberdiev@KPI_HOST 'cd ~/begemberdiev-social && tar -xf begemberdiev-social.tar'

Open ~/begemberdiev-social on KPI and repeat sections 1 and 2 there. The project name is begemberdiev-social. It has a dedicated network and volume, CPU and memory limits and no published ports. Docker administrators can access container settings. Use only approved credentials on this shared host.

## Storage guarantees and limits

- Current entities use composite primary keys. Updates only touch changed values. A new collection appends metrics, app observations and execution history even if measured values match. This is intentional history. Retrying a partially completed job can add observations.
- One transaction covers each application and its snapshot. YouTube commits the account, each post and each post’s comment batch separately, including their metrics. A failed discussion can be retried without losing earlier commits.
- Metrics use a logical (platform, entity_type, external_id) reference across three tables. Ensure all three columns match when joining. PostgreSQL validates entity types but cannot enforce that polymorphic reference with a single foreign key.
- MAX_VIDEOS bounds a refresh window per channel. Re-reading the window captures changing metrics and new replies on older videos. There is no watermark. The job does not delete disappeared items.
- New YouTube inserts omit author names. Existing names are retained until cleanup. Comment text can still contain personal data. The demo shares the database owner role across migrations and ingestion. For production separate schema ownership and grant job roles only the required DML privileges.

## KPI proxy

Run builds and jobs from the SSH session where the approved lowercase http_proxy, https_proxy and no_proxy variables are exported. Compose passes them to the image builds and both collector containers. The test image build inherits them too. Test execution stays offline. Machines without a proxy need no configuration. Keep proxy URLs out of Git, screenshots and shared logs. Use `docker compose --profile job config -q` to avoid printing settings.

## Offline tests

Run `sh scripts/test.sh` from the repository root. Docker builds the Python image then runs all tests in tests/ without network access or .env. The build needs package access on a cache miss. With Python 3.12 and requirements installed, use `sh scripts/test.sh --local` instead. Tests use fake APIs and SQLite. Run `sh scripts/validate.sh` and `sh scripts/validate.sh appstore` separately for live integration checks. They write snapshots and consume API requests.

## Retention

Keep only necessary YouTube API data. Refresh or delete within 30 calendar days, including stale rows and historical metric snapshots. A new snapshot does not refresh the old one. This demo has no automatic expiry. Delete the dedicated demo volume on each machine after the demo, before the retention deadline, once authorized and no longer needed. [YouTube policies, III.E.4](https://developers.google.com/youtube/terms/developer-policies)
