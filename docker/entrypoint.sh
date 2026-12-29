#!/bin/sh
set -e
python installation/init_db.py
exec "$@"
