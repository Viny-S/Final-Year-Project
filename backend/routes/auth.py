from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime, timedelta
import os
from backend.config import DB_FILE
from backend.utils.logger import log_auth_event  

auth_bp = Blueprint("auth", __name__)

MAX_ATTEMPTS = 5
TIME_WINDOW_SECONDS = 60
LOCKOUT_THRESHOLD = 5
LOCKOUT_TIME_MINUTES = 15

def create_tables():
    os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS login_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                ip TEXT,
                status TEXT,
                timestamp TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS account_lockouts (
                username TEXT PRIMARY KEY,
                lockout_until TEXT
            )
        """)
        print("✅ Tables ensured.")

@auth_bp.route("/register", methods=["POST"])
def register():
    create_tables()
    data = request.json
    username = data.get("username")
    password = data.get("password")
    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr)

    if not username or not password:
        return jsonify({"status": "error", "message": "Username and password required"}), 400

    hashed_password = generate_password_hash(password)

    try:
        with sqlite3.connect(DB_FILE) as conn:
            conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed_password))
            conn.commit()
        log_auth_event(username, client_ip, "REGISTER_SUCCESS")
        return jsonify({"status": "registered"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"status": "error", "message": "User already exists"}), 409
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@auth_bp.route("/login", methods=["POST"])
def login():
    create_tables()
    data = request.json
    username = data.get("username")
    password = data.get("password")
    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    now = datetime.now()

    if not username or not password:
        return jsonify({"status": "error", "message": "Username and password required"}), 400

    try:
        with sqlite3.connect(DB_FILE) as conn:
            # Check account lockout
            row = conn.execute(
                "SELECT lockout_until FROM account_lockouts WHERE username=?",
                (username,)
            ).fetchone()
            if row:
                lockout_until = datetime.fromisoformat(row[0])
                if lockout_until > now:
                    log_auth_event(username, client_ip, "LOGIN_BLOCKED", f"locked_until={lockout_until.isoformat()}")
                    return jsonify({
                        "status": "error",
                        "message": f"Account locked until {lockout_until.strftime('%Y-%m-%d %H:%M:%S')}"
                    }), 423

            # Check rate limit by IP
            time_threshold = now - timedelta(seconds=TIME_WINDOW_SECONDS)
            ip_attempts = conn.execute("""
                SELECT COUNT(*) FROM login_attempts WHERE ip=? AND timestamp > ?
            """, (client_ip, time_threshold.isoformat())).fetchone()[0]

            if ip_attempts >= MAX_ATTEMPTS:
                log_auth_event(username, client_ip, "IP_RATE_LIMIT_HIT")
                return jsonify({
                    "status": "error",
                    "message": "Too many login attempts from this IP. Try again later."
                }), 429

            # Check credentials
            row = conn.execute("SELECT password FROM users WHERE username=?", (username,)).fetchone()
            if row and check_password_hash(row[0], password):
                status = "SUCCESS"
                conn.execute("DELETE FROM account_lockouts WHERE username=?", (username,))
                log_auth_event(username, client_ip, "LOGIN_SUCCESS")
            else:
                status = "FAILED"
                failed_since = now - timedelta(minutes=LOCKOUT_TIME_MINUTES)
                failed_count = conn.execute("""
                    SELECT COUNT(*) FROM login_attempts
                    WHERE username=? AND status='FAILED' AND timestamp > ?
                """, (username, failed_since.isoformat())).fetchone()[0] + 1

                if failed_count >= LOCKOUT_THRESHOLD:
                    lockout_until = now + timedelta(minutes=LOCKOUT_TIME_MINUTES)
                    conn.execute("""
                        INSERT OR REPLACE INTO account_lockouts (username, lockout_until)
                        VALUES (?, ?)
                    """, (username, lockout_until.isoformat()))
                    log_auth_event(username, client_ip, "ACCOUNT_LOCKED", f"locked_until={lockout_until.isoformat()}")
                else:
                    log_auth_event(username, client_ip, "LOGIN_FAILED", f"failed_attempts={failed_count}")

            # Log attempt to DB
            conn.execute("""
                INSERT INTO login_attempts (username, ip, status, timestamp)
                VALUES (?, ?, ?, ?)
            """, (username, client_ip, status, now.isoformat()))
            conn.commit()

        return jsonify({
            "status": status,
            "username": username,
            "ip": client_ip,
            "timestamp": now.isoformat()
        }), 200

    except Exception:
        return jsonify({"status": "error", "message": "Internal Server Error"}), 500
