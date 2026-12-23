import sqlite3
import os
from flask import g, has_app_context

# Local SQLite Path - Use config for consistency
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "bnpl.db")

def get_db():
    # Check if inside Flask request context
    if has_app_context():
        if 'db' not in g:
            db_url = os.environ.get("DATABASE_URL")
            if db_url:
                import psycopg2
                from psycopg2.extras import RealDictRow
                conn = psycopg2.connect(db_url)
                conn.cursor_factory = RealDictRow
                g.db = conn
            else:
                conn = sqlite3.connect(DB_PATH, timeout=20)
                conn.row_factory = sqlite3.Row
                g.db = conn
        return g.db
    else:
        # Fallback for standalone scripts / init CLI
        db_url = os.environ.get("DATABASE_URL")
        if db_url:
            import psycopg2
            from psycopg2.extras import RealDictRow
            conn = psycopg2.connect(db_url)
            conn.cursor_factory = RealDictRow
            return conn
        else:
            conn = sqlite3.connect(DB_PATH, timeout=20)
            conn.row_factory = sqlite3.Row
            return conn

def close_db(e=None):
    if has_app_context():
        db = g.pop('db', None)
        if db is not None:
            db.close()