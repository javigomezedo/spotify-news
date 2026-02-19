Spotify News – Daily Spotify releases to Postgres + Gmail digest

Overview
- Tracks new releases for a curated list of artists (albums, singles, collaborations/appears_on).
- Stores Albums/Tracks/Artist links in PostgreSQL.
- Sends a simple, nicely formatted HTML email via Gmail when new items are found.
- Runs either on-demand or daily at a configured time (default 09:00 Europe/Madrid) via an in-process scheduler.

Tech
- Python 3.12, managed with uv
- SQLAlchemy 2 ORM, PostgreSQL (Docker Compose)
- Pydantic v2 for settings and DTOs
- APScheduler for daily scheduling
- Gmail SMTP with App Password

Quick start (local)
1) Prerequisites
   - Install Docker and Docker Compose
   - Install uv: https://docs.astral.sh/uv/

2) Clone and install deps
   - uv sync

3) Start PostgreSQL
   - docker compose up -d postgres

4) Configure environment
   - cp .env.example .env
   - Edit .env:
     - SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET: create an app at https://developer.spotify.com/dashboard
     - GMAIL_ADDRESS: your Gmail address
     - GMAIL_APP_PASSWORD: create an App Password (Google Account -> Security -> App passwords)
     - DRY_RUN=true for first tests (won’t send email; prints preview)

5) Add artists
   - Edit data/artists.yaml. You can list by name:
     - name: Taylor Swift
     - name: Ed Sheeran
     - name: Bad Bunny
   - Optionally include spotify_id to skip lookup.

6) Run once (manual test)
   - uv run spotify-news run-once
   - With DRY_RUN=true it will not send email; switch to DRY_RUN=false to email yourself.

7) Run daily scheduler (blocks)
   - uv run spotify-news schedule
   - Timezone and time come from .env: TIMEZONE=Europe/Madrid, SCHEDULE_TIME=09:00

8) Run in debug mode
   - uv run python -m debugpy --listen 5678 --wait-for-client -m spotify_news.cli run-once

Project structure
- src/spotify_news/
  - config.py: Pydantic settings (env/.env)
  - db.py: SQLAlchemy engine/base
  - models.py: ORM models (Artist, Album, Track, link tables)
  - schemas.py: Pydantic DTOs
  - spotify/client.py: Spotify Web API wrapper (Client Credentials)
  - sources/artists_yaml.py: loads data/artists.yaml and caches resolved IDs
  - services/ingest.py: end-to-end fetch + upsert + digest preparation
  - services/emailer.py: Gmail SMTP sender with simple HTML
  - scheduler.py: APScheduler wiring
  - cli.py: Typer CLI (spotify-news ...)
- docker-compose.yml: Postgres service
- data/artists.yaml: your artist list (committed)
- data/artists_cache.yaml: auto-generated cache (gitignored)

Environment variables (.env)
- SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET
- DATABASE_URL (defaults to local Docker Compose instance)
- GMAIL_ADDRESS, GMAIL_APP_PASSWORD (App Password; 2FA required)
- TIMEZONE (default Europe/Madrid), SCHEDULE_TIME (default 09:00)
- DRY_RUN=true/false

Notes
- Collaborations are included: we link a track to an artist if the track’s artist list contains them.
- Idempotency: unique constraints on spotify_id and link tables prevent duplicates on re-run.
- Market: defaults to ES. Adjust via MARKET in config if desired.
 - Database schema is auto-created at runtime using SQLAlchemy Base.metadata.create_all(). No Alembic required.

Common commands
- Start DB: docker compose up -d postgres
- Install deps: uv sync
- Run once: uv run spotify-news run-once
- Run scheduler: uv run spotify-news schedule

