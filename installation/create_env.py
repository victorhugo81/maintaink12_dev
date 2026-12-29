"""
Create a PostgreSQL database and user, and write a matching .env file.

For running WITHOUT Docker. With Docker, copy .env.example to .env instead.
"""
import os
import secrets
import sys
from getpass import getpass

import psycopg
from psycopg import sql
from sqlalchemy import URL

env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.env'))

# Checked first, so we never create a database whose password is then lost
if os.path.exists(env_path):
    sys.exit(f"⚠️ {env_path} already exists. Move it away first; nothing was changed.")

# Step 1: Prompt user input
host = input("Enter PostgreSQL host (default: localhost): ") or "localhost"
port = int(input("Enter PostgreSQL port (default: 5432): ") or 5432)
admin_user = input("Enter PostgreSQL admin username (default: postgres): ") or "postgres"
admin_pass = getpass("Enter PostgreSQL admin password: ")

# Step 2: Generate secret key, database name, user/pass
secret_key = secrets.token_urlsafe(32)
suffix = secrets.token_hex(3)
database_name = f"maintaink12_{suffix}"
new_db_user = f"user_{suffix}"
new_db_pass = secrets.token_hex(24)

# Step 3: Connect to PostgreSQL and create the user + a database it owns
try:
    # CREATE DATABASE cannot run inside a transaction, hence autocommit
    with psycopg.connect(host=host, port=port, user=admin_user, password=admin_pass,
                         dbname='postgres', autocommit=True) as connection:
        user_id = sql.Identifier(new_db_user)
        connection.execute(sql.SQL("CREATE USER {} PASSWORD {}").format(user_id, sql.Literal(new_db_pass)))
        # Needed to assign ownership when the admin is not a superuser (managed hosting)
        connection.execute(sql.SQL("GRANT {} TO CURRENT_USER").format(user_id))
        connection.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(sql.Identifier(database_name), user_id))
except psycopg.Error as e:
    sys.exit(f"❌ PostgreSQL Error: {e}")

print(f"✅ PostgreSQL user '{new_db_user}' created.")
print(f"✅ Database '{database_name}' created.")

# Step 4: Write .env
# FLASK_CONFIG=development suits local/first-time setup. For a real deployment
# use 'production' and set RATELIMIT_STORAGE_URI to a Redis URL; the app
# refuses to start in production without one.
database_url = URL.create('postgresql+psycopg', new_db_user, new_db_pass, host, port, database_name)
env_content = f"""# .env file
FLASK_CONFIG=development
SECRET_KEY={secret_key}
DATABASE_URL={database_url.render_as_string(hide_password=False)}
"""
# Readable by the owner only: it holds the database password
with open(os.open(env_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as f:
    f.write(env_content)
print("✅ .env file created in project root.")
print("Next: run installation/init_db.py, then installation/seed_data.py")
