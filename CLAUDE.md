# Maintaink12

A maintenance and work order system for K-12 school districts: Flask, SQLAlchemy, Jinja templates,
Bootstrap, PostgreSQL. Details on every module, model and past decision are in
[application/CLAUDE.md](application/CLAUDE.md). Read the part about the module you are changing.

## Commands

```bash
uv sync                                      # install packages
uv run flask --app main.py run               # development server on port 5000
uv run pytest                                # all tests, in-memory SQLite
uv run pytest tests/test_crud.py -k site     # some tests
docker compose up -d --build                 # rebuild and start the Docker site on port 8000
docker compose logs -f web
```

For the development server, `.env` needs `FLASK_CONFIG=development`, `SECRET_KEY` and `DATABASE_URL`.
Without `FLASK_CONFIG` the app runs in production mode and login fails over plain HTTP.

Code is copied into the Docker image, so changes only show after a rebuild. The container applies
pending migrations each time it starts.

## Where things are

| Path | Contents |
|---|---|
| `main.py`, `config.py` | App factory, extensions, security headers, nightly jobs |
| `application/routes.py` | Most routes, all in one blueprint |
| `application/tool_routes.py` | Calendar, my work, parts, QR labels, meters |
| `application/models.py` | All models |
| `application/*.py` | Logic per feature, such as `analytics.py`, `pm.py`, `inspections.py`, `stock.py`, `workflow.py` |
| `application/templates/includes/ui.html` | Shared macros: icons, status, dates, stat tiles, dials |
| `application/static/css/app.css`, `static/js/app.js` | The site's own style and script |
| `installation/` | Database setup, starting data, demo data |
| `docs/instructions/` | User guide, one file per area, with pictures |

## Rules

**Data**
- Never run tests, demo data or experiments against the Docker database or any database with real
  work. Use the test suite's own database or a throwaway one.
- `.env` holds real secrets. Do not print or commit it. `SECRET_KEY` also encrypts stored emails and
  passwords, so changing it makes them unreadable.
- A model change needs the model and a migration in `migrations/versions/`. It must work on
  PostgreSQL and keep existing data. Read the migration notes in `application/CLAUDE.md` first.
- Facilities, rooms and assets are turned off (`is_active`), not deleted.

**Access**
- Every route needs `@login_required` and a server-side check: `is_admin()`, `can_access_site()`,
  `can_access_work_order()` or `can_manage_work_order()`. Hiding a button is not enough.
- Roles: 1 Admin and 2 Specialist see every site, 3 Technician sees their own site, 4 Staff sees
  their own requests.
- For lists, `_visible_site_ids()` returns `None` for "every site". An empty list of ids must not end
  up meaning "no filter".

**Consistency**
- Change a work order's status only through `workflow.apply_transition()`, and stock only through
  `stock.py`. Both keep a history.
- A measure without data is left out or shown as "No data", never as zero.

**Interface**
- No build step. Third-party scripts are served from `application/static`; ask before adding one.
- The content security policy blocks inline event handlers, and inline scripts without
  `nonce="{{ g.csp_nonce }}"`.
- Light theme only. Use the color variables at the top of `app.css`. Navy `#083D5D` is the main color.
- Every control has a label, status is never shown by color alone, and pages must not scroll
  sideways at 375px wide.

## Before finishing

- Add or update tests, and run the whole suite. If queries changed, also run it on PostgreSQL by
  setting `TEST_DATABASE_URL` to an empty throwaway database.
- Look at changed pages in a browser at computer and phone width.
- Update `CHANGELOG.md`, and the page in `docs/instructions/` if users will see the change.
