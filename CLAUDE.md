# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Kararsizim: users post "I can't decide" polls (2–5 options); anyone, including visitors, can view and vote. The full spec, product rules and the phase plan live in `docs/PROJECT_PLAN.md` — read it before working. Work proceeds **one phase (FAZ) at a time**; don't start the next phase unless asked, and check the phase's acceptance criteria when done.

Hard rules from the plan:
- Prototype: no extra libraries/frameworks (no DRF, npm/bundler, CSS/JS frameworks, external fonts/CDNs, analytics or any third-party scripts).
- Code/identifiers in English; all user-facing text in Turkish.
- Email addresses are never shown publicly (pages, JSON, error messages, admin list). `User.__str__` returns the username for this reason. Who voted for what is never exposed.
- No tracking: don't store user-agent or raw IPs; don't create sessions for anonymous visitors. The only exception (approved by the user, deviating from the plan) is `ratelimit/`: short-lived counters keyed by an HMAC of the IP, deleted when their window ends.
- The project name is not hard-coded: templates read `SITE_NAME` (env var → `config/context_processors.py`).

## Commands (Windows, from repo root)

```powershell
.venv\Scripts\python.exe manage.py runserver
.venv\Scripts\python.exe manage.py test                      # all tests (~2 min, runs against Supabase)
.venv\Scripts\python.exe manage.py test polls.tests.CreatePollViewTests.test_member_creates_poll
.venv\Scripts\python.exe manage.py makemigrations
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py enable_rls                # run after EVERY migrate
```

## Database (Supabase Postgres) — non-obvious parts

- There is no SQLite and no local Postgres: local dev, tests and production all use the Supabase project. Local `runserver` writes to the **live** database — avoid creating junk data while checking things manually.
- Django connects as its own role `django_app` (owner of all tables), not `postgres`. `DATABASE_URL` = transaction pooler (6543, runtime); `DIRECT_DATABASE_URL` = session pooler (5432). `config/settings.py` switches to `DIRECT_DATABASE_URL` when the command is `migrate` or `test`. Transaction-pooler mode needs `DISABLE_SERVER_SIDE_CURSORS=True` and `conn_max_age=0` (already set).
- RLS: Supabase exposes `public` tables via its Data API, so every table must have RLS enabled (no policies). Because tables are owned by `django_app`, this must be done through Django: `python manage.py enable_rls` (`accounts/management/commands/enable_rls.py`). Supabase's "RLS enabled, no policy" advisor notice is expected.
- Tests: `config/test_runner.py` forces `keepdb` — Supavisor keeps connections to `test_postgres` open, so the test DB can never be dropped; it is reused across runs. When running tests, settings also swap to non-manifest static storage (tests run with `DEBUG=False`).

## Architecture

- `config/` — settings (all config from env vars, `.env` loaded via python-dotenv), urls, `wsgi.py` (Vercel entrypoint), `SITE_NAME` context processor, test runner.
- `accounts/` — custom `User(AbstractUser)`: login is **email + password** (`USERNAME_FIELD="email"`), username is the public display name (3–20 chars, `[A-Za-z0-9_]`, case preserved, unique case-insensitively via `Lower()` constraints; email lowercased on save). Register/login/logout views; logout is POST-only; `next` redirects are checked with `url_has_allowed_host_and_scheme`.
- `polls/` — `Poll`, `Option` (position 0–4, unique per poll), `Vote` (`user=NULL` for anonymous; one vote per member enforced by a conditional `UniqueConstraint`). **`polls/services.py` is the single validation authority** (`create_poll`, `cast_vote`, `get_results`); `PollForm` delegates to it, and the JS files only mirror the rules for faster feedback. The poll form posts a variable list of `options` inputs read with `request.POST.getlist("options")`.
- Voting: `POST /polls/<id>/vote/` takes JSON `{"option_id": n}` (CSRF via `X-CSRFToken`, no login needed) and returns the results JSON described in the plan; errors are only `{"error": "..."}` with 400/404/409. `static/js/poll_vote.js` renders results in place. Anonymous visitors are remembered only in the browser's `localStorage["voted_polls"]` — never sent to the server. Members who voted get the results view rendered server-side.
- Rate limits (`ratelimit/limiter.py`, limits in `settings.RATE_LIMITS`): votes per IP per poll (429 JSON), failed logins per IP and per account (enforced in `accounts.backends.RateLimitedModelBackend`, so the admin login is covered; failures counted via the `user_login_failed` signal), new accounts per IP. Counters live in the DB because serverless memory isn't shared. `AUTHENTICATION_BACKENDS` is the custom backend — pass it (not `ModelBackend`) to `login()`.
- Deleting: `POST /polls/<id>/delete/` is author-only (others get `PermissionDenied` → `403.html`); moderators delete any poll in `/admin/`.
- Templates live in top-level `templates/` (`_form_field.html` renders a field with errors below it; `403/404/500/403_csrf.html` are the Turkish error pages — `500.html` gets no request context, so it doesn't extend `base.html`); static files in `static/`, served by WhiteNoise. `staticfiles/` is build output and gitignored.

## Deployment (Vercel)

- Vercel Django preset (`vercel.json`), Python version from `.python-version`; Vercel runs `collectstatic` during build. Migrations are never run on Vercel — run `migrate` + `enable_rls` locally before deploying code that needs them.
- Production env vars are set in the Vercel project (`DJANGO_DEBUG=False`, etc.); `DIRECT_DATABASE_URL` isn't needed there.
- The GitHub repo is linked in the Vercel project: every push to `main` deploys to production automatically.
