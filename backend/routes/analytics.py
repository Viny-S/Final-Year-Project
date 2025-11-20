import os
import json
from collections import defaultdict
from datetime import datetime
from backend.config import LOG_DIR
from backend.utils.decryptor import decrypt_log_from_file
from backend.utils.decryptor import decrypt_data

def extract_date(timestamp_str: str) -> str:
    try:
        dt = datetime.fromisoformat(timestamp_str)
        return dt.date().isoformat()
    except Exception:
        return "Unknown"

def extract_simulation_stats():
    datewise_attack_summary = defaultdict(lambda: defaultdict(int))
    status_breakdown = defaultdict(lambda: defaultdict(int))
    recent_logs = []

    if not os.path.exists(LOG_DIR):
        return {
            "error": "Log directory not found.",
            "datewise_attack_summary": {},
            "status_breakdown": {},
            "recent_simulations": []
        }

    def process_attack_log(log):
        attack_type = log.get("attack_type", "Unknown")
        status = log.get("status", "UNKNOWN")
        timestamp = log.get("timestamp", "N/A")
        log_date = extract_date(timestamp)

        datewise_attack_summary[log_date][attack_type] += 1
        status_breakdown[attack_type][status] += 1

        recent_logs.append({
            "timestamp": timestamp,
            "attack_type": attack_type,
            "status": status,
            "details": log.get("details", {})
        })

    for filename in os.listdir(LOG_DIR):
        filepath = os.path.join(LOG_DIR, filename)
        if not filename.endswith(".log") or not os.path.isfile(filepath):
            continue

        # Read plaintext log files directly
        try:
            # with open(filepath, "r", encoding="utf-8") as f:
                # decrypted_content = f.read()
            
            

            with open(filepath, "r", encoding="utf-8") as f:
                decrypted_content = f.read()

            for line in decrypted_content:
                try:
                    decrypted_line = decrypt_data(line.strip())
                    log = json.loads(decrypted_line)
                    process_attack_log(log)
                except Exception as e:
                    # Log or ignore malformed lines
                    continue

            
        except Exception:
            continue

        if not decrypted_content.strip():
            continue

        for line in decrypted_content.strip().splitlines():
            try:
                decrypted_line = decrypt_data(line.strip())
                log = json.loads(decrypted_line)
                process_attack_log(log)
            except Exception as e:
                # optionally print or log e for debugging
                continue
        
        

    # Sort recent logs by timestamp descending
    def sort_key(x):
        try:
            return datetime.fromisoformat(x["timestamp"])
        except Exception:
            return datetime.min

    recent_logs = sorted(recent_logs, key=sort_key, reverse=True)[:50]

    return {
        "datewise_attack_summary": {d: dict(v) for d, v in datewise_attack_summary.items()},
        "status_breakdown": {t: dict(v) for t, v in status_breakdown.items()},
        "recent_simulations": recent_logs
    }
