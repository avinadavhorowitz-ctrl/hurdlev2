import os
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash

def get_db_connection():
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL environment variable is not set.")
    return psycopg2.connect(db_url, cursor_factory=RealDictCursor)

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # Users table (approved=False by default until admin approves)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_admin BOOLEAN DEFAULT FALSE,
            is_approved BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Wordlists table: list_type is either 'options' or 'guesses'
    cur.execute("""
        CREATE TABLE IF NOT EXISTS words (
            id SERIAL PRIMARY KEY,
            word VARCHAR(10) NOT NULL,
            list_type VARCHAR(10) NOT NULL CHECK (list_type IN ('options', 'guesses')),
            UNIQUE(word, list_type)
        );
    """)

    # Ensure default admin exists
    admin_user = os.environ.get("ADMIN_USERNAME", "admin")
    admin_pass = os.environ.get("ADMIN_PASSWORD", "admin123")
    cur.execute("SELECT id FROM users WHERE username = %s;", (admin_user,))
    if not cur.fetchone():
        cur.execute(
            """
            INSERT INTO users (username, password_hash, is_admin, is_approved)
            VALUES (%s, %s, TRUE, TRUE);
            """,
            (admin_user, generate_password_hash(admin_pass)),
        )

    conn.commit()
    cur.close()
    conn.close()
