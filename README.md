# LANDSYNC

LANDSYNC is a Django-first National Land Intelligence Platform. The responsive workspace brings together a database-driven portfolio dashboard, role- and geography-aware access, land records, acquisition workflows, assigned tasks, alerts, reporting, and explicitly fictional demo data.

## Technology

- Django templates and ORM
- Tailwind CSS (browser runtime for the visual foundation)
- Alpine.js for small interface state
- HTMX loaded for the upcoming server-driven interactions
- Chart.js and Leaflet/OpenStreetMap for dashboard visualisation
- PostgreSQL-ready settings with a zero-configuration SQLite development fallback

There is no React, Next.js, separate frontend, or Node.js backend.

## Local setup

1. Create and activate a Python 3.9+ virtual environment.
2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and replace the development secret before any deployment. Django reads standard environment variables directly; load the file through your preferred environment tool.
4. Apply the schema:

   ```bash
   python manage.py migrate
   ```

5. Create the standard LANDSYNC role groups and the first administrator:

   ```bash
   python manage.py setup_landsync_roles
   python manage.py createsuperuser
   ```

   Sign in with the superuser account to access **Users & Roles** in the administration navigation.

6. Load the clearly marked fictional dashboard data:

   ```bash
   python manage.py seed_landsync_demo
   ```

7. Run the application:

   ```bash
   python manage.py runserver
   ```

Open `http://127.0.0.1:8000/` for the public LANDSYNC overview. Create an account or sign in there; authenticated users are taken to the operational dashboard at `/dashboard/`.

Self-registered accounts receive the limited `CITIZEN` role and no geographic assignment. An administrator must grant an operational role and assign access scope before protected land records become available.

## Database configuration

Set `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` (and optionally `POSTGRES_HOST` / `POSTGRES_PORT`) to use PostgreSQL. When those credentials are absent, Django intentionally falls back to a local SQLite file for contributor convenience.

## Verification

```bash
python manage.py check
python manage.py test
python manage.py collectstatic --noinput --dry-run
```

## Operational workspace

The dashboard's metrics come from the database, not hard-coded template values. The workspace includes account access and geographic scoping, project and parcel records, landowner and acquisition case management, compensation, assigned workflow tasks, a document vault, alerts, audit history, and decision-support reports. The sidebar groups these areas into Workspace, Operations, Intelligence, and Administration; use **My Work** for assigned tasks and **Alert Center** to review notifications.

The provided seed command creates fictional records only. Their project IDs, names, locations, coordinates, and map markers must never be treated as official land data.
# LandSync
