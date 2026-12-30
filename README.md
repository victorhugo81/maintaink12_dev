# Maintaink12

![Maintaink12 logo](application/static/img/logo.png)

A CMMS for K-12 district Maintenance & Operations (M&O) departments, built with Flask,
Bootstrap and PostgreSQL. It started as a copy of
[AssistItK12](https://github.com/victorhugo81/assistitk12) and is now a separate project.

## Features

- **Facilities, rooms and assets** with condition tracking and QR codes
- **Work orders** with a status workflow, internal comments, saved filters, labor and material costs, and
  vendor assignment
- **Preventive maintenance** plans that generate work orders on a schedule
- **Facilities audits**: checklist-based room-by-room walkthroughs, grouped into yearly
  inspection cycles with completion percentages
- **Capital projects**, asset risk scores and capital replacement planning
- **SLA targets** with warning and breach tracking, and automatic notifications
- **Role-based dashboard** and reports that export to CSV
- **Health scores** for each site, building and type of asset, shown as dials
- **Global search**, CSV import and a field-level audit log
- **Calendar and workload** views to plan work by day, week or month, with school breaks
- **My work**: a phone page for technicians with a timer, notes and photos
- **Parts inventory** by stock location, with low-stock alerts
- **QR labels** for rooms, buildings and assets; scanning one opens a page to report a problem
- **Meter readings** that trigger preventive maintenance by run hours or mileage
- **Works on phones** as well as computers

## Screenshots

Shown with made-up demo data.

### Login

![Login screen](docs/screenshots/login.png)

### Dashboard

![Dashboard](docs/screenshots/dashboard.png)

### Site details

![Site health, audit progress and asset scores of one school](docs/instructions/images/site_details.png)

### Work orders

![Work order list](docs/screenshots/work-orders.png)

### New work order

![New work order form](docs/screenshots/new-work-order.png)

### Calendar

![Calendar with work orders and a school break](docs/screenshots/calendar.png)

### On a phone: my work, and a scanned room label

![My work and scan pages on a phone](docs/screenshots/phone.png)

## Quick start with Docker

You need [Docker](https://docs.docker.com/get-docker/) with Docker Compose.

1. Create your settings file:

   ```bash
   cp .env.example .env
   ```

2. In `.env`, fill in `SECRET_KEY` and `POSTGRES_PASSWORD`. Generate a separate value for
   each with `openssl rand -hex 32`.

3. Start the app, PostgreSQL and Redis (used for rate limiting):

   ```bash
   docker compose up -d --build
   ```

4. The first time only, add the starting data and create your admin account:

   ```bash
   docker compose exec web python installation/seed_data.py
   ```

   Use a real-looking email address: logins with reserved domains such as `example.com`
   are rejected.

5. Open <http://localhost:8000> and log in.

## Settings

Docker Compose reads these from `.env`. After changing one, run `docker compose up -d`.

| Setting | Required | Purpose |
|---|---|---|
| `SECRET_KEY` | Yes | Signs sessions and encrypts stored emails and mail/FTP passwords. **Changing it later makes that data unreadable**, so keep a copy somewhere safe. |
| `POSTGRES_PASSWORD` | Yes | Database password, letters and digits only. Only read when the database is first created. |
| `FLASK_CONFIG` | No | `development` for local use over HTTP, `production` behind HTTPS. Defaults to `production` if unset. |
| `TZ` | No | Time zone for displayed times and the nightly jobs. Defaults to `America/Los_Angeles`. |
| `WEB_PORT` | No | Port on your computer. Defaults to `8000`. |
| `DEFAULT_ORGANIZATION_NAME` | No | District name used by the seed script. |
| `MAIL_*` | No | Outgoing email; see `.env.example`. Mail settings saved in the app take priority. |

## Everyday commands

```bash
docker compose up -d --build                  # apply code changes or an update
docker compose logs -f web                    # follow the app's log
docker compose exec db psql -U maintaink12    # open a database prompt
docker compose down                           # stop everything, keeping the data
```

Pending database migrations are applied each time the app starts. The database and
uploaded files are stored in Docker volumes, so they survive restarts and rebuilds.
**`docker compose down -v` deletes them permanently.**

### Back up

Save the database and the uploaded files, and keep your `SECRET_KEY` with them. These
commands write outside the project folder so that backups are never committed to Git or
copied into the Docker image:

```bash
mkdir -p ../maintaink12-backup
docker compose exec -T db pg_dump -U maintaink12 maintaink12 > ../maintaink12-backup/database.sql
docker compose cp web:/app/application/static/uploads ../maintaink12-backup/
```

### Restore

This replaces everything currently in the database. `.env` must have the same `SECRET_KEY`
as when the backup was made.

```bash
docker compose stop web
docker compose exec db dropdb -U maintaink12 maintaink12
docker compose exec db createdb -U maintaink12 maintaink12
docker compose exec -T db psql -U maintaink12 maintaink12 < ../maintaink12-backup/database.sql
docker compose start web
```

Then put the uploaded files back and make them writable by the app:

```bash
docker compose cp ../maintaink12-backup/uploads/. web:/app/application/static/uploads
docker compose exec -u root web chown -R app:app application/static/uploads
```

## Production

- Set `FLASK_CONFIG=production`.
- Put an HTTPS reverse proxy in front of port 8000. Login cookies are only sent over HTTPS
  in production, and the port only accepts connections from the same machine. The proxy
  must set `X-Forwarded-For`, `X-Forwarded-Proto` and `X-Forwarded-Host`.
- Keep a single Gunicorn worker, as the `Dockerfile` does. Each extra worker would run the
  nightly jobs again. Add threads to handle more traffic.

## Running without Docker

You need Python 3.13 or newer and [uv](https://github.com/astral-sh/uv).

1. Install the dependencies:

   ```bash
   uv sync
   ```

2. Create a PostgreSQL database and a matching `.env` file. The script asks for your
   PostgreSQL admin login and does both:

   ```bash
   uv run python installation/create_env.py
   ```

   Or write `.env` yourself, for example to use SQLite:

   ```
   FLASK_CONFIG=development
   SECRET_KEY=some-local-dev-secret
   DATABASE_URL=sqlite:////absolute/path/to/dev.db
   ```

   For an existing PostgreSQL database, use
   `postgresql+psycopg://user:password@host/dbname`. MySQL works too:
   `mysql+pymysql://user:password@host/dbname`.

3. Create the tables, then add the starting data and your admin account:

   ```bash
   uv run python installation/init_db.py
   uv run python installation/seed_data.py
   ```

4. Start the development server at <http://localhost:5000>:

   ```bash
   uv run flask --app main.py run
   ```

After pulling an update, run `uv sync` and `uv run python installation/init_db.py` again to
apply new migrations.

The `.env` files for the two setups are not interchangeable: Docker needs
`POSTGRES_PASSWORD`, while running without Docker needs `DATABASE_URL`.

## Try it with demo data

After creating your admin account, you can add invented schools, people and work orders. There is
no undo, so use this only on a site without real work, and back up first.

```bash
docker compose exec -T web python - < installation/demo_data.py   # with Docker
uv run python installation/demo_data.py                           # without Docker
```

It prints the demo sign-ins and their password.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Set SECRET_KEY in .env` or `Set POSTGRES_PASSWORD in .env` | Fill in that value in `.env`. If `create_env.py` wrote the file, start again from `.env.example`. |
| `ModuleNotFoundError` when running a script | Start it with `uv run python`, not `python3`, so it uses the project's packages. |
| Port 8000 is already in use | Set `WEB_PORT` in `.env` to a free port, such as `8080`. |
| `password authentication failed` | `POSTGRES_PASSWORD` was changed after the database was created. Put the original value back. |
| Login shows `The CSRF session token is missing` | With `FLASK_CONFIG=production` the site must be opened over HTTPS. For local use, set it to `development`. |
| Seed script fails with a `duplicate key` error | That admin account already exists. The script only needs to run once. |

## Tests

```bash
uv run pytest
```

Tests use an in-memory SQLite database. To run them on PostgreSQL, point
`TEST_DATABASE_URL` at an empty throwaway database.

## Project layout

| Path | Contents |
|---|---|
| `main.py`, `config.py` | App setup and configuration |
| `application/` | Models, routes, forms, templates and feature modules |
| `migrations/` | Database migrations |
| `installation/` | Database setup and seed scripts |
| `docker/`, `Dockerfile`, `docker-compose.yml` | Docker setup |
| `tests/` | Test suite |
| `docs/` | User guide, screenshots, plans and phase reports |

## Documentation

- [How to use the app](docs/instructions/README.md): every page, with pictures
- [Project plan](docs/PROJECT_PLAN.md): vision, data model and KPI list
- [Build phases](docs/MAINTAINK12_PLAN_AND_PROMPTS.md): the phased build-out
- [Migration guide](docs/MIGRATION_GUIDE.md): moving from an AssistItK12 installation
- [Working on the code](CLAUDE.md): commands and rules for developers and AI assistants
- [Architecture and conventions](application/CLAUDE.md): every module in detail
- [Changelog](CHANGELOG.md)


## License

[GNU General Public License v3](LICENSE)
