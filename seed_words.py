"""
One-time script to upload your existing options and guesses arrays
from your original Script1.js into your Neon PostgreSQL database.

Usage:
  1. Put your original Script1.js next to this script (or pass its path).
  2. Set DATABASE_URL in your .env file.
  3. Run: python seed_words.py path/to/original_Script1.js
"""
import re
import sys
from dotenv import load_dotenv
from psycopg2.extras import execute_values
from db import get_db_connection, init_db

load_dotenv()

def extract_array(content, var_name):
    match = re.search(rf"const\s+{var_name}\s*=\s*\[(.*?)\];", content, re.DOTALL)
    if not match:
        raise ValueError(f"Could not find 'const {var_name} = [...];' in file.")
    return re.findall(r'"([a-zA-Z]{5})"', match.group(1))

def main():
    js_path = sys.argv[1] if len(sys.argv) > 1 else "Script1.js"
    with open(js_path, "r", encoding="utf-8") as f:
        content = f.read()

    options = extract_array(content, "options")
    guesses = extract_array(content, "guesses")
    print(f"Found {len(options)} options and {len(guesses)} guesses.")

    init_db()
    conn = get_db_connection()
    cur = conn.cursor()

    rows = [(w.lower(), "options") for w in options] + [(w.lower(), "guesses") for w in guesses]
    execute_values(
        cur,
        "INSERT INTO words (word, list_type) VALUES %s ON CONFLICT DO NOTHING;",
        rows,
        page_size=1000,
    )
    conn.commit()
    cur.close()
    conn.close()
    print("Successfully seeded wordlists into Neon!")

if __name__ == "__main__":
    main()
