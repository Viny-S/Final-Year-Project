import os
import json
from datetime import datetime
from backend.utils.encryptor import encrypt_data
from backend.config import LOG_DIR
import logging

os.makedirs(LOG_DIR, exist_ok=True)

LOG_FILE = os.path.join(LOG_DIR, "auth_events.log")

logger = logging.getLogger("auth_logger")
if not logger.hasHandlers():
    handler = logging.FileHandler(LOG_FILE)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False  # Prevent duplicate logs if root logger exists

def log_auth_event(username, ip, event_type, details=None):
    """
    Logs encrypted authentication events with timestamp, username, IP, event type, and optional details.
    """
    timestamp = datetime.now().isoformat()
    log_entry = {
        "timestamp": timestamp,
        "username": username,
        "ip": ip,
        "event": event_type,
        "details": details or "None"
    }

    raw = json.dumps(log_entry)
    encrypted = encrypt_data(raw)

    with open(LOG_FILE, "a") as f:
        f.write(encrypted + "\n")

    return LOG_FILE


def get_log_file_path(log_type):
    filename = f"{log_type}.log"
    return os.path.join(LOG_DIR, filename)

def log_attack(data, log_type="general"):
    """
    Logs encrypted attack data JSON strings into separate files.
    """
    timestamp = datetime.now().isoformat()
    data["log_type"] = log_type
    data["timestamp"] = timestamp

    raw = json.dumps(data)
    encrypted = encrypt_data(raw)

    log_file = get_log_file_path(log_type)
    with open(log_file, "a") as f:
        f.write(encrypted + "\n")

    return log_file
