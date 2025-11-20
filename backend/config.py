# backend/config.py
import os
import base64

DB_FILE = os.path.join(os.getcwd(), "backend", "data", "database.db")
DB_FILE_SQL = os.path.join(os.getcwd(), "backend", "data", "dummy.db")
LOG_DIR = os.path.join(os.getcwd(), "logs")

import os

LOG_DIR = os.path.join(os.getcwd(), "logs")

# print(f"Current working directory: {os.getcwd()}")
# print(f"LOG_DIR path: {LOG_DIR}")

# if os.path.exists(LOG_DIR):
#     files = os.listdir(LOG_DIR)
#     print(f"Files in logs folder: {files}")
# else:
#     print("LOG_DIR does not exist.")


# AES key must be 16 bytes (128 bits) for AES-128
# Generate a secure key once (e.g. os.urandom(16)) and base64 encode it to store safely
# For demo, here’s a fixed key (replace with your own secure key)

# Example: a base64-encoded 16-byte key (generated once)
ENC_KEY_BASE64 = "bXlTdXBlclNlY3JldEtleQ=="  # This is "mySuperSecretKey" base64-encoded (16 bytes)

# Decode key to bytes at runtime
ENCRYPTION_KEY = base64.b64decode(ENC_KEY_BASE64)

# Sanity check: must be 16 bytes
assert len(ENCRYPTION_KEY) == 16, "Encryption key must be 16 bytes long"
