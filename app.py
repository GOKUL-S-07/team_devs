# ============================================
#   FocusFlow - Backend (app.py)
#   Person 2's file - Flask + SQLite
# ============================================

from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
from datetime import date

app = Flask(__name__)
CORS(app)  # This allows frontend to talk to backend

# ── HELPER: Connect to database ──────────────
def get_db():
    conn = sqlite3.connect('users.db')
    conn.row_factory = sqlite3.Row  # returns dict instead of tuple
    return conn


# ── HELPER: Setup database tables ────────────
def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Table 1: users
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT    UNIQUE NOT NULL,
            password TEXT    NOT NULL
        )
    ''')

    # Table 2: sessions
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id       INTEGER NOT NULL,
            duration_mins INTEGER NOT NULL,
            date          TEXT    NOT NULL
        )
    ''')

    conn.commit()
    conn.close()
    print("✅ Database is ready!")


# ============================================
#   ROUTE 1: TEST — Is the server running?
#   URL: GET http://localhost:5000/
# ============================================
@app.route('/')
def home():
    return jsonify({
        "message": "FocusFlow backend is running! 🚀"
    })


# ============================================
#   ROUTE 2: SIGNUP — Create new user
#   URL: POST http://localhost:5000/signup
#   Send: { "username": "ravi", "password": "pass123" }
# ============================================
@app.route('/signup', methods=['POST'])
def signup():
    data     = request.get_json()        # get data sent from frontend
    username = data.get('username')
    password = data.get('password')

    # Check if username or password is missing
    if not username or not password:
        return jsonify({"error": "Username and password required!"}), 400

    conn   = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, password)
        )
        conn.commit()
        return jsonify({"message": f"Welcome {username}! Account created ✅"})

    except sqlite3.IntegrityError:
        # This happens if username already exists
        return jsonify({"error": "Username already taken!"}), 409

    finally:
        conn.close()


# ============================================
#   ROUTE 3: LOGIN — Check user credentials
#   URL: POST http://localhost:5000/login
#   Send: { "username": "ravi", "password": "pass123" }
# ============================================
@app.route('/login', methods=['POST'])
def login():
    data     = request.get_json()
    username = data.get('username')
    password = data.get('password')

    conn   = get_db()
    cursor = conn.cursor()

    # Check if user exists with that password
    cursor.execute(
        "SELECT * FROM users WHERE username = ? AND password = ?",
        (username, password)
    )
    user = cursor.fetchone()
    conn.close()

    if user:
        return jsonify({
            "message": f"Login successful! Welcome back {username} 👋",
            "user_id": user["id"],
            "username": user["username"]
        })
    else:
        return jsonify({"error": "Wrong username or password!"}), 401


# ============================================
#   ROUTE 4: SAVE SESSION — After each Pomodoro
#   URL: POST http://localhost:5000/save-session
#   Send: { "user_id": 1, "duration_mins": 25 }
# ============================================
@app.route('/save-session', methods=['POST'])
def save_session():
    data          = request.get_json()
    user_id       = data.get('user_id')
    duration_mins = data.get('duration_mins', 25)
    today         = str(date.today())   # e.g. "2026-03-12"

    if not user_id:
        return jsonify({"error": "user_id is required!"}), 400

    conn   = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO sessions (user_id, duration_mins, date) VALUES (?, ?, ?)",
        (user_id, duration_mins, today)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "message": "Session saved! +25 XP 🎉",
        "date": today,
        "duration_mins": duration_mins
    })


# ============================================
#   ROUTE 5: MY STATS — Get a user's stats
#   URL: GET http://localhost:5000/my-stats/1
#   (replace 1 with actual user_id)
# ============================================
@app.route('/my-stats/<int:user_id>', methods=['GET'])
def my_stats(user_id):
    today  = str(date.today())
    conn   = get_db()
    cursor = conn.cursor()

    # Total sessions ever
    cursor.execute(
        "SELECT COUNT(*) as total FROM sessions WHERE user_id = ?",
        (user_id,)
    )
    total_sessions = cursor.fetchone()["total"]

    # Total minutes today
    cursor.execute(
        "SELECT SUM(duration_mins) as mins FROM sessions WHERE user_id = ? AND date = ?",
        (user_id, today)
    )
    result    = cursor.fetchone()
    mins_today = result["mins"] if result["mins"] else 0

    conn.close()

    return jsonify({
        "user_id":        user_id,
        "total_sessions": total_sessions,
        "mins_today":     mins_today,
        "xp_total":       total_sessions * 25   # 25 XP per session
    })


# ============================================
#   ROUTE 6: LEADERBOARD — Top 5 studiers
#   URL: GET http://localhost:5000/leaderboard
# ============================================
@app.route('/leaderboard', methods=['GET'])
def leaderboard():
    today  = str(date.today())
    conn   = get_db()
    cursor = conn.cursor()

    # Join users + sessions, group by user, sort by most mins today
    cursor.execute('''
        SELECT
            u.username,
            SUM(s.duration_mins) as total_mins,
            COUNT(s.id)          as sessions
        FROM sessions s
        JOIN users u ON s.user_id = u.id
        WHERE s.date = ?
        GROUP BY s.user_id
        ORDER BY total_mins DESC
        LIMIT 5
    ''', (today,))

    rows = cursor.fetchall()
    conn.close()

    leaderboard = []
    for rank, row in enumerate(rows, start=1):
        leaderboard.append({
            "rank":       rank,
            "username":   row["username"],
            "total_mins": row["total_mins"],
            "sessions":   row["sessions"],
            "xp":         row["sessions"] * 25
        })

    return jsonify(leaderboard)


# ── START SERVER ─────────────────────────────
if __name__ == '__main__':
    init_db()                        # create tables if not exist
    print("🚀 Server starting at http://localhost:5000")
    app.run(debug=True)              # debug=True shows errors clearly