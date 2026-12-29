"""Database helpers that depend on the backend in use."""
from sqlalchemy import text


def sync_postgres_sequences(db):
    """Move every id sequence past the highest id in its table.

    PostgreSQL does not advance a sequence when a row is inserted with an
    explicit id (as seed_data.py does for the first roles, site and
    organization), so the next ordinary insert would fail with a duplicate
    key. MySQL and SQLite handle this themselves; this is a no-op there.
    """
    if db.engine.dialect.name != 'postgresql':
        return
    quote = db.engine.dialect.identifier_preparer.quote
    for table in db.metadata.sorted_tables:
        if 'id' not in table.c:
            continue
        name = quote(table.name)
        db.session.execute(text(
            f"SELECT setval(pg_get_serial_sequence(:table, 'id'), "
            f"COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM {name}"
        ), {'table': name})
    db.session.commit()
