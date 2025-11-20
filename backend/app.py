import os
import subprocess
import threading
from flask import Flask
from backend.routes.simulate import simulate_bp
from backend.routes.auth import auth_bp

app = Flask(__name__)

# Register blueprints
app.register_blueprint(simulate_bp, url_prefix="/simulate")
app.register_blueprint(auth_bp, url_prefix="/auth")

def run_streamlit():
    try:
        # Use relative path to dashboard.py
        base_dir = os.path.dirname(os.path.abspath(__file__))
        dashboard_path = os.path.join(base_dir, "..", "frontend", "dashboard.py")

        subprocess.run([
            "python", "-m", "streamlit", "run", dashboard_path,
            # "--server.headless", "true",        # Disable auto browser open
            "--server.runOnSave", "false",      # Disable auto-reload on file save
            "--server.enableCORS", "false"      # Disable CORS (optional but often useful)
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Streamlit process failed: {e}")


if __name__ == "__main__":
    # Prevent multiple Streamlit launches during Flask debug reloads
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        threading.Thread(target=run_streamlit, daemon=True).start()
    app.run(debug=True, port=5000)
