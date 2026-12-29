"""
Bring the database schema up to date. Run by docker/entrypoint.sh on start.

The migration chain cannot build a database from nothing (its first revision
expects the original AssistItK12 tables), so an empty database gets
db.create_all() and is stamped at the newest revision. An existing one gets
the normal `flask db upgrade`.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask_migrate import stamp, upgrade
from sqlalchemy import inspect

from main import create_app, db

app = create_app()

with app.app_context():
    tables = set(inspect(db.engine).get_table_names())
    if 'alembic_version' in tables:
        print('Applying any pending migrations...')
        upgrade()
    elif not tables:
        print('Empty database: creating all tables...')
        db.create_all()
        stamp()
    else:
        sys.exit(
            'The database has tables but no migration version, so it is not '
            'safe to guess which migrations it needs. If its schema matches '
            'the current models, run: flask --app main.py db stamp head'
        )
