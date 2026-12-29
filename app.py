import os
from functools import wraps
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db_connection, init_db

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

# Initialize database tables on startup
with app.app_context():
    try:
        init_db()
    except Exception as e:
        print(f"Warning: Could not initialize DB on startup: {e}")

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required"}), 401
        if not session.get("is_admin"):
            return jsonify({"error": "Admin privileges required"}), 403
        return f(*args, **kwargs)
    return decorated

# --- Page Routes ---

@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login_page"))
    return render_template("wordle.html", username=session.get("username"), is_admin=session.get("is_admin"))

@app.route("/login")
def login_page():
    if "user_id" in session:
        return redirect(url_for("index"))
    return render_template("login.html")

@app.route("/admin")
def admin_page():
    if "user_id" not in session or not session.get("is_admin"):
        return redirect(url_for("login_page"))
    return render_template("admin.html", username=session.get("username"))

# --- Auth API ---

@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "Username and password are required."}), 400
    if len(password) < 4:
        return jsonify({"error": "Password must be at least 4 characters."}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO users (username, password_hash, is_admin, is_approved)
            VALUES (%s, %s, FALSE, FALSE);
            """,
            (username, generate_password_hash(password)),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        return jsonify({"error": "Username already exists."}), 409
    finally:
        cur.close()
        conn.close()

    return jsonify({"message": "Account created! Please wait for an admin to approve your account."}), 201

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = %s;", (username,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid username or password."}), 401

    if not user["is_approved"]:
        return jsonify({"error": "Your account is pending admin approval."}), 403

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["is_admin"] = bool(user["is_admin"])

    return jsonify({
        "message": "Login successful",
        "username": user["username"],
        "is_admin": bool(user["is_admin"])
    })

@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})

# --- Game Wordlist API ---

@app.route("/api/words", methods=["GET"])
@login_required
def get_words():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT word, list_type FROM words ORDER BY word ASC;")
    rows = cur.fetchall()
    cur.close()
    conn.close()

    options = [r["word"] for r in rows if r["list_type"] == "options"]
    guesses = [r["word"] for r in rows if r["list_type"] == "guesses"]
    return jsonify({"options": options, "guesses": guesses})

# --- Admin API ---

@app.route("/api/admin/users", methods=["GET"])
@admin_required
def admin_list_users():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, username, is_admin, is_approved, created_at FROM users ORDER BY created_at DESC;")
    users = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(users)

@app.route("/api/admin/users/<int:user_id>/approve", methods=["POST"])
@admin_required
def admin_approve_user(user_id):
    data = request.get_json() or {}
    approve = bool(data.get("is_approved", True))
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET is_approved = %s WHERE id = %s AND is_admin = FALSE;", (approve, user_id))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"message": "User updated"})

@app.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@admin_required
def admin_delete_user(user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE id = %s AND is_admin = FALSE;", (user_id,))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"message": "User deleted"})

@app.route("/api/admin/words", methods=["POST"])
@admin_required
def admin_add_word():
    data = request.get_json() or {}
    word = (data.get("word") or "").strip().lower()
    list_type = data.get("list_type")

    if len(word) != 5 or not word.isalpha():
        return jsonify({"error": "Word must be exactly 5 alphabetic letters."}), 400
    if list_type not in ("options", "guesses"):
        return jsonify({"error": "list_type must be 'options' or 'guesses'."}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO words (word, list_type) VALUES (%s, %s) ON CONFLICT DO NOTHING;",
        (word, list_type),
    )
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"message": f"Added '{word}' to {list_type}."}), 201

@app.route("/api/admin/words", methods=["DELETE"])
@admin_required
def admin_delete_word():
    data = request.get_json() or {}
    word = (data.get("word") or "").strip().lower()
    list_type = data.get("list_type")

    if list_type not in ("options", "guesses"):
        return jsonify({"error": "list_type must be 'options' or 'guesses'."}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM words WHERE word = %s AND list_type = %s;", (word, list_type))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"message": f"Removed '{word}' from {list_type}."})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
