# O! Social Listening

The YouTube job resolves an official channel, reads its uploads playlist, batches video statistics and pages through public comments and replies. PostgreSQL keeps one row per (platform, external_id) in accounts, posts and comments. Each observed counter gets a new metrics row per run. No owner analytics or private data. There is no scheduler.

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
- YOUTUBE_CHANNEL — verified official O! @handle, UC channel ID, or full YouTube /channel/UC... or /@handle URL.
- MAX_VIDEOS — start with 5. This limits uploads scanned. Each video's comment pages and replies can still take multiple requests.

Save in nano with Ctrl+O, Enter, Ctrl+X. Use a fresh shell if you exported settings with the same names, since they override .env.

## 2. Run twice on each machine

    docker compose --profile job config -q
    docker compose build collector
    docker compose up -d --wait db
    docker compose run --rm collector
    docker compose exec -T db psql -U social -d social -v ON_ERROR_STOP=1 < stats.sql
    docker compose run --rm collector
    docker compose exec -T db psql -U social -d social -v ON_ERROR_STOP=1 < stats.sql

Check each command succeeds before continuing. On a fresh volume expect one account, at least one post for an active channel, and positive metrics. Replies are included in comments. Zero comments can mean disabled or empty threads. Try 20 videos to exercise comment ingestion. With unchanged input only metrics should increase. Live uploads and comments can add rows. Missing upstream items are not automatically removed. The job prints processed counts, SQL shows cumulative totals.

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

## Offline tests

With Python 3.12 and the requirements installed, run `python -m unittest -v`. Uses synthetic responses and SQLite. The Docker run separately tests PostgreSQL and live API access.

## Retention

Keep only necessary public API data. Refresh or delete within 30 calendar days, including stale rows and historical metric snapshots. A new snapshot does not refresh the old one. This demo has no automatic expiry. Delete the dedicated demo volume on each machine after the demo, before the retention deadline, once authorized and no longer needed. [YouTube policies, III.E.4](https://developers.google.com/youtube/terms/developer-policies)
