from Crypto.Cipher import AES
import base64
import os
from backend.config import ENCRYPTION_KEY
from datetime import datetime

BLOCK_SIZE = 16

def pad(data: str) -> bytes:
    data_bytes = data.encode('utf-8')
    padding_len = BLOCK_SIZE - (len(data_bytes) % BLOCK_SIZE)
    return data_bytes + bytes([padding_len] * padding_len)

def generate_iv() -> bytes:
    return os.urandom(BLOCK_SIZE)

def encrypt_data(raw_data: str) -> str:
    iv = generate_iv()
    cipher = AES.new(ENCRYPTION_KEY, AES.MODE_CBC, iv)
    padded_data = pad(raw_data)
    encrypted_bytes = cipher.encrypt(padded_data)
    encrypted_with_iv = iv + encrypted_bytes
    return base64.b64encode(encrypted_with_iv).decode('utf-8')

def encrypt_log(data: str, filename: str, log_dir: str) -> None:
    os.makedirs(log_dir, exist_ok=True)  # cleaner and safer than if-check

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = os.path.join(log_dir, f"{filename}_{timestamp}.log")

    encrypted_data = encrypt_data(data)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(encrypted_data)
