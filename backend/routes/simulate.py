import sqlite3
import random
import time
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad
import base64
from backend.utils.logger import log_attack
from collections import defaultdict
from backend.config import DB_FILE, DB_FILE_SQL, ENCRYPTION_KEY

simulate_bp = Blueprint("simulate", __name__)

# Constants and data
common_passwords = ["123456", "password", "pass", "admin", "letmein", "qwerty", "Vinay@123"]
fake_ips = ["192.168.1.100", "10.0.0.99", "203.0.113.55", "172.16.5.66", "185.199.110.22"]
RATE_LIMIT = 5
TIME_WINDOW = timedelta(minutes=1)
rate_limit_store = {}
conversation_templates = [
    ("Alice", "Bob", "Hey Bob, are you online?"),
    ("Bob", "Alice", "Yes, Alice. What’s up?"),
    ("Alice", "Bob", "Need help with the project report."),
    ("Bob", "Alice", "Sure, I’ll send you the latest version."),
    ("Alice", "Bob", "Meet at 3PM?"),
    ("Bob", "Alice", "Done. Room 101."),
    ("Alice", "Bob", "Thanks. Bring the encrypted drive."),
    ("Bob", "Alice", "Will do.")
]

# Uniform log structure
def create_log_entry(attack_type, status, details):
    return {
        "timestamp": datetime.now().isoformat(),
        "attack_type": attack_type,
        "status": status,
        "details": details
    }

# === Brute Force Simulation ===
def get_real_usernames():
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.execute("SELECT username FROM users")
            return [row[0] for row in cursor.fetchall()]
    except Exception:
        return []

@simulate_bp.route("/brute/failure", methods=["POST"])
def brute_force_failure():
    usernames = get_real_usernames()
    if not usernames:
        return jsonify({"status": "error", "message": "No registered users found."})

    logs = []
    ip_fail_counts = defaultdict(int)
    user_fail_counts = defaultdict(int)
    blocked_ips = set()
    locked_accounts = set()
    bad_passwords = ["wrongpass", "admin123", "letmehack", "badlogin"]

    for _ in range(15):
        username = random.choice(usernames)
        ip = random.choice(fake_ips)
        details = {
            "username": username,
            "password": random.choice(bad_passwords),
            "ip": ip
        }

        # Update counters
        ip_fail_counts[ip] += 1
        user_fail_counts[username] += 1

        if ip in blocked_ips or ip_fail_counts[ip] > 5:
            blocked_ips.add(ip)
            log = create_log_entry("brute_force", "IP_BLOCKED", details)
            log["details"]["note"] = "Too many failed attempts from this IP"
        elif username in locked_accounts or user_fail_counts[username] > 3:
            locked_accounts.add(username)
            log = create_log_entry("brute_force", "ACCOUNT_LOCKED", details)
            log["details"]["note"] = "Too many failed attempts on this account"
        else:
            log = create_log_entry("brute_force", "FAILED", details)
            log["details"]["note"] = "Incorrect credentials"

        logs.append(log)
        time.sleep(0.2)

    for log in logs:
        log_attack(log, "brute_force_failure")

    return jsonify({
        "status": "simulation_complete",
        "result": "failure",
        "defense": {
            "blocked_ips": list(blocked_ips),
            "locked_accounts": list(locked_accounts)
        },
        "logs": logs
    })

@simulate_bp.route("/brute/success", methods=["POST"])
def brute_force_success():
    usernames = get_real_usernames()
    if not usernames:
        return jsonify({"status": "error", "message": "No registered users found."}), 400

    logs = []
    success_user = random.choice(usernames)
    success_pass = random.choice(common_passwords)

    # Generate failed attempts
    for _ in range(9):
        details = {
            "username": random.choice(usernames),
            "password": "wrongpass",
            "ip": random.choice(fake_ips)
        }
        log = create_log_entry("brute_force", "FAILED", details)
        logs.append(log)
        time.sleep(0.2)

    # Successful attempt
    details = {
        "username": success_user,
        "password": success_pass,
        "ip": random.choice(fake_ips),
        "note": "Password cracked - security breach"
    }
    log = create_log_entry("brute_force", "SUCCESS", details)
    logs.append(log)

    for log in logs:
        log_attack(log, "brute_force_success")

    return jsonify({
        "status": "simulation_complete",
        "result": "success",
        "breach_details": {"user": success_user, "password": success_pass},
        "logs": logs
    })

# === SQL Injection Simulation ===
@simulate_bp.route("/sql/success", methods=["POST"])
def sql_injection_success():
    injected_username = "' OR '1'='1'--"
    result = []
    
    try:
        with sqlite3.connect(DB_FILE_SQL) as conn:
            cursor = conn.execute(f"SELECT * FROM users WHERE username = '{injected_username}'")
            result = cursor.fetchall()
            columns = [col[0] for col in cursor.description]
    except Exception as e:
        print(f"Database error: {e}")

    details = {
        "payload": injected_username,
        "result_count": len(result),
        "vulnerable": True
    }
    log = create_log_entry("sql_injection", "SUCCESS", details)

    log_attack(log, "sql_injection_success")
    
    return jsonify({
        "status": "simulation_complete",
        "result": "success",
        "data": [dict(zip(columns, row)) for row in result],
        "logs": [log]
    })

@simulate_bp.route("/sql/failure", methods=["POST"])
def sql_injection_failure():
    ip = request.remote_addr or "unknown"
    if is_rate_limited(ip):
        details = {"ip": ip, "note": f"Rate limit exceeded ({RATE_LIMIT} attempts)"}
        log = create_log_entry("sql_injection", "BLOCKED", details)
        log_attack(log, "sql_injection_failure")
        return jsonify({"status": "blocked", "logs": [log]}), 429

    rate_limit_store.setdefault(ip, []).append(datetime.now())
    
    try:
        with sqlite3.connect(DB_FILE_SQL) as conn:
            cursor = conn.execute("SELECT * FROM users WHERE username = ?", ("' OR '1'='1",))
            result = cursor.fetchall()
    except Exception as e:
        print(f"Database error: {e}")

    details = {
        "payload": "' OR '1'='1",
        "result_count": len(result),
        "note": "Blocked by parameterized query"
    }
    log = create_log_entry("sql_injection", "FAILED", details)
    log_attack(log, "sql_injection_failure")

    return jsonify({
        "status": "simulation_complete",
        "result": "failure",
        "logs": [log]
    })

def is_rate_limited(ip):
    cleanup_old_attempts(ip)
    return len(rate_limit_store.get(ip, [])) >= RATE_LIMIT

def cleanup_old_attempts(ip):
    now = datetime.now()
    rate_limit_store[ip] = [t for t in rate_limit_store.get(ip, []) if now - t < TIME_WINDOW]

# === Eavesdropping Simulation ===
def encrypt_message(message):
    iv = get_random_bytes(16)
    cipher = AES.new(ENCRYPTION_KEY, AES.MODE_CBC, iv)
    return base64.b64encode(iv + cipher.encrypt(pad(message.encode(), AES.block_size))).decode()

@simulate_bp.route("/eavesdrop/success", methods=["POST"])
def eavesdrop_success():
    logs = []
    for sender, receiver, message in conversation_templates:
        details = {
            "sender": sender,
            "receiver": receiver,
            "message": message,
            "encrypted": False
        }
        log = create_log_entry("eavesdropping", "SUCCESS", details)
        logs.append(log)
        time.sleep(0.1)
    
    for log in logs:
        log_attack(log, "eavesdropping_success")
    
    return jsonify({"status": "simulation_complete", "logs": logs})

@simulate_bp.route("/eavesdrop/failure", methods=["POST"])
def eavesdrop_failure():
    logs = []
    for sender, receiver, message in conversation_templates:
        encrypted = encrypt_message(message)
        details = {
            "sender": sender,
            "receiver": receiver,
            "message": encrypted,
            "encrypted": True
        }
        log = create_log_entry("eavesdropping", "FAILED", details)
        logs.append(log)
        time.sleep(0.1)
    
    for log in logs:
        log_attack(log, "eavesdropping_failure")
    
    return jsonify({"status": "simulation_complete", "logs": logs})

# === Traffic Analysis Simulation ===
@simulate_bp.route("/traffic/success", methods=["POST"])
def traffic_analysis_success():
    logs = []
    base_ip = "192.168.1.5"
    for i in range(3):
        details = {
            "source_ip": base_ip,
            "dest_ip": "10.0.0.5",
            "packet_count": 150 if i == 1 else random.randint(10, 50),
            "packet_size": random.randint(1000, 1500)
        }
        log = create_log_entry("traffic_analysis", "SUCCESS", details)
        logs.append(log)
    
    for log in logs:
        log_attack(log, "traffic_analysis_success")
    
    return jsonify({"status": "simulation_complete", "logs": logs})

@simulate_bp.route("/traffic/failure", methods=["POST"])
def traffic_analysis_failure():
    logs = []
    for _ in range(3):
        details = {
            "source_ip": f"192.168.1.{random.randint(1, 254)}",
            "dest_ip": f"10.0.0.{random.randint(1, 254)}",
            "packet_count": random.randint(10, 50),
            "packet_size": random.randint(500, 1200)
        }
        log = create_log_entry("traffic_analysis", "FAILED", details)
        logs.append(log)
    
    for log in logs:
        log_attack(log, "traffic_analysis_failure")
    
    return jsonify({"status": "simulation_complete", "logs": logs})

@simulate_bp.route("/analytics/simulation_summary", methods=["GET"])
def get_simulation_summary():
    from backend.routes.analytics import extract_simulation_stats
    stats = extract_simulation_stats()

    # Debug: log to console or a file
    print("Simulation stats keys:", stats.keys())
    print("Sample datewise attack summary:", list(stats.get("datewise_attack_summary", {}).items())[:2])

    return jsonify(stats)

