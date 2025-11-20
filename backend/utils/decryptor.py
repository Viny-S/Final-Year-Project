from Crypto.Cipher import AES
import base64
import os
from backend.config import ENCRYPTION_KEY

BLOCK_SIZE = 16

def unpad(data: bytes) -> bytes:
    padding_len = data[-1]
    if padding_len < 1 or padding_len > BLOCK_SIZE:
        raise ValueError("Invalid padding length.")
    if data[-padding_len:] != bytes([padding_len]) * padding_len:
        raise ValueError("Invalid padding bytes.")
    return data[:-padding_len]

def decrypt_data(enc_data: str) -> str:
    encrypted_with_iv = base64.b64decode(enc_data)
    iv = encrypted_with_iv[:BLOCK_SIZE]
    encrypted_bytes = encrypted_with_iv[BLOCK_SIZE:]
    cipher = AES.new(ENCRYPTION_KEY, AES.MODE_CBC, iv)
    decrypted_padded = cipher.decrypt(encrypted_bytes)
    decrypted = unpad(decrypted_padded)
    return decrypted.decode('utf-8')

def decrypt_log_from_file(file_path: str) -> str:
    if not os.path.exists(file_path):
        return "Log file not found."
    
    decrypted_lines = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    decrypted_line = decrypt_data(line)
                    decrypted_lines.append(decrypted_line)
                except Exception as e:
                    decrypted_lines.append(f"[ERROR decrypting line] {e}")
        return "\n".join(decrypted_lines)
    except Exception as e:
        return f"Error reading or decrypting file: {e}"
