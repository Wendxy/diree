# Personal Agent Local (v1)

Local-first FastAPI web app with five widgets: Daily, Urgent, Health, Workout, Knowledge.

## Stack
- FastAPI + Jinja2/HTMX (single process)
- APScheduler (in-process jobs)
- Firestore repository layer (Firebase emulator in local dev)
- Markdown journals on local filesystem

## Quick Start
1. Copy env file:
   - `cp .env.example .env`
2. Set at least:
   - `APP_SECRET_KEY`
   - `ALLOWED_USER_EMAIL` (or `DEV_AUTH_EMAIL` for local bypass)
3. Start Firestore emulator (requires Firebase CLI):
   - `firebase emulators:start --only firestore`
4. Install dependencies:
   - `python -m pip install -e '.[dev]'`
5. Run app:
   - `python -m uvicorn app.main:app --reload`
6. Open:
   - `http://localhost:8000/dashboard`

## Authentication
- Preferred: Google OAuth (`/auth/google/start`).
- Local dev shortcut: set `DEV_AUTH_EMAIL` to bypass OAuth and auto-authenticate that user.

## Main Endpoints
- Auth: `/auth/google/start`, `/auth/google/callback`, `/auth/logout`
- Dashboard: `/dashboard`
- Widgets: `/widgets/daily`, `/widgets/urgent`, `/widgets/health`, `/widgets/workout`, `/widgets/knowledge`
- Jobs: `/jobs/run/daily-briefing`, `/jobs/run/urgent-scan`
- Urgent: `/urgent/feedback`, `/urgent/noise-senders`, `/urgent/items`
- Health/Workout: `/health/entries`, `/workout/entries`, `/journal/health/{date}`, `/journal/workout/{date}`
- Knowledge: `/ingest/url`, `/ingest/pdf`, `/ingest/youtube`, `/ingest/x-thread`, `/knowledge/query`, `/knowledge/explore-topic`

## Notes
- HubSpot enrichment is intentionally deferred. `CRMEnricher` is stubbed for phase 1.1.
- X and YouTube ingestion are implemented with local-first placeholders and extension points.
- Retention cleanup job removes expired source/email records after 180 days.
