import streamlit as st
from flask import jsonify
import requests
import os
from Crypto.Cipher import AES
import pandas as pd
import time
from datetime import datetime
from Crypto.Util.Padding import pad, unpad
from backend.utils.encryptor import encrypt_log
from backend.utils.decryptor import decrypt_log_from_file
import plotly.express as px


LOG_DIR = r"D:\Computer Works\Projects\Final Project\logs"

# Page config
st.set_page_config(
    page_title="Security Operations Center",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Custom CSS styles (keep your original CSS here, truncated for brevity)
st.markdown("""
<style>
/* ... your full CSS from original code ... */
</style>
""", unsafe_allow_html=True)

# Sidebar - system status & login/logout
with st.sidebar:
    st.markdown("## 🔧 System Status")
    st.markdown("---")
    if st.session_state.get("is_logged_in", False):
        st.markdown(f"### 👤 {st.session_state.logged_user}")
        st.markdown('<span class="status-badge status-success">Active</span>', unsafe_allow_html=True)
        if st.button("🚪 Logout"):
            st.session_state.is_logged_in = False
            st.session_state.logged_user = None
            # st.experimental_rerun()
    st.markdown("---")
    st.markdown("### 🕒 Last Updated")
    st.markdown(f"{datetime.now().strftime('%H:%M:%S')}")

# Create logs folder if missing
if not os.path.exists("logs"):
    os.makedirs("logs")

BASE_URL = "http://localhost:5000"

# Initialize session state
if "is_logged_in" not in st.session_state:
    st.session_state.is_logged_in = False
    st.session_state.logged_user = None

# Main header
st.markdown('<h1 class="main-header">🛡️ Security Operations Center</h1>', unsafe_allow_html=True)

# Tabs
tabs = st.tabs([
    "🔐 Authentication",
    "🧪 Attack Simulation",
    "📊 Analytics",
    "🔍 Forensics & Logging"
])

# Authentication Tab
with tabs[0]:
    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown('<h2 class="sub-header">🔐 User Authentication</h2>', unsafe_allow_html=True)
        auth_choice = st.radio("Choose Action", ["Login", "Register"], horizontal=True)
        with st.form("auth_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit_button = st.form_submit_button("🔓 Login" if auth_choice == "Login" else "📝 Register")
            if submit_button:
                if auth_choice == "Register":
                    try:
                        with st.spinner("Creating account..."):
                            res = requests.post(f"{BASE_URL}/auth/register", json={"username": username, "password": password})
                        st.success(res.json().get("status", "Registration succeeded"))
                    except Exception as e:
                        st.error(f"Registration failed: {e}")
                else:
                    try:
                        with st.spinner("Authenticating..."):
                            res = requests.post(f"{BASE_URL}/auth/login", json={"username": username, "password": password})
                        data = res.json()
                        print("📥 Raw request data:", data)
                        if data.get("status") == "SUCCESS":
                            st.success("Login successful!")
                            st.session_state.is_logged_in = True
                            st.session_state.logged_user = username
                            time.sleep(1)
                            # st.experimental_rerun()
                        else:
                            st.error("Invalid credentials.")
                    except Exception as e:
                        st.error(f"Login failed: {e}")
    with col2:
        st.markdown('<h2 class="sub-header">🔒 Security Tips</h2>', unsafe_allow_html=True)
        st.markdown("""
        **Best Practices for Strong Passwords:**
        - Use at least 12 characters
        - Mix uppercase, lowercase, numbers, and symbols
        - Avoid dictionary words and personal info
        - Use unique passwords per service
        
        **Two-Factor Authentication:**
        Enable 2FA whenever available for an extra layer of security.
        """)
        if st.session_state.is_logged_in:
            st.markdown("### Current Session")
            st.markdown(f'<span class="status-badge status-success">✅ Logged in as {st.session_state.logged_user}</span>', unsafe_allow_html=True)

# Block other tabs if not logged in
if not st.session_state.is_logged_in:
    for i in range(1, 4):
        with tabs[i]:
            st.warning("⚠️ Please login first to access this section.")
    st.stop()

# Attack Simulation Tab
with tabs[1]:
    st.markdown('<h2 class="sub-header">🧪 Attack Simulation Center</h2>', unsafe_allow_html=True)
    active_tab, passive_tab = st.tabs(["⚡ Active Attacks", "🕵️ Passive Attacks"])

    # Active Attacks
    with active_tab:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
            <div class="card">
                <h3>🔄 Brute Force Attack Simulation</h3>
                <p>Trigger success/failure scenarios to test detection and defense mechanisms.</p>
            </div>
            """, unsafe_allow_html=True)
            if st.button("▶️ Simulate Brute Force Success"):
                with st.spinner("Simulating successful brute force attack..."):
                    resp = requests.post(f"{BASE_URL}/simulate/brute/success")
                    encrypt_log(resp.text, "brute_force_success", LOG_DIR)
                    st.success("Brute Force Success Simulation complete!")
                    # st.json(resp.json())
                    if resp.status_code == 200:
                        try:
                            st.json(resp.json())
                        except ValueError:
                            st.error("Response was not valid JSON.")
                            st.text(resp.text)
                    else:
                        st.error(f"Backend error {resp.status_code}: {resp.text}")

            if st.button("▶️ Simulate Brute Force Failure"):
                with st.spinner("Simulating failed brute force attack with defenses..."):
                    resp = requests.post(f"{BASE_URL}/simulate/brute/failure")
                    encrypt_log(resp.text, "brute_force_failure", LOG_DIR)
                    st.success("Brute Force Failure Simulation complete!")
                    # st.json(resp.json())
                    if resp.status_code == 200:
                        try:
                            st.json(resp.json())
                        except ValueError:
                            st.error("Response was not valid JSON.")
                            st.text(resp.text)
                    else:
                        st.error(f"Backend error {resp.status_code}: {resp.text}")

        with col2:
            st.markdown("""
            <div class="card">
                <h3>💉 SQL Injection Attack</h3>
                <p>Simulates malicious SQL queries to test detection.</p>
            </div>
            """, unsafe_allow_html=True)
            if st.button("▶️ Simulate SQL Injection Success"):
                with st.spinner("Simulating SQL Injection success attack..."):
                    resp = requests.post(f"{BASE_URL}/simulate/sql/success")
                    data = resp.json()
                    encrypt_log(resp.text, "sql_injection_success", LOG_DIR)
                    st.success("SQL Injection Success Simulation complete!")
                    if data.get("data"):
                        st.markdown("#### Retrieved Data from Database:")
                        st.dataframe(pd.DataFrame(data["data"]))
                    with st.expander("View Logs", expanded=True):
                        st.json(data.get("logs", []))

            if st.button("▶️ Simulate SQL Injection Failure"):
                with st.spinner("Simulating SQL Injection failure scenario..."):
                    resp = requests.post(f"{BASE_URL}/simulate/sql/failure")
                    data = resp.json()
                    encrypt_log(resp.text, "sql_injection_failure", LOG_DIR)
                    st.success("SQL Injection Failure Simulation complete!")
                    with st.expander("View Logs", expanded=True):
                        st.json(data.get("logs", []))

    # Passive Attacks
    with passive_tab:
        st.markdown("""
        <div class="card">
            <h3>🕵️ Passive Attack Simulations</h3>
            <p>Select the type of attack and options, then run simulation.</p>
        </div>
        """, unsafe_allow_html=True)

        attack_type = st.selectbox("Choose Passive Attack Type", ["Eavesdropping", "Traffic Analysis"])

        if attack_type == "Eavesdropping":
            encrypted_mode = st.checkbox("Use Encrypted Messages", value=True)
            mode = "failure" if encrypted_mode else "success"  # Matches your backend routes
            payload = {}  # No payload needed as backend routes don't expect extra data

        elif attack_type == "Traffic Analysis":
            pattern_detected = st.checkbox("Simulate Successful Pattern Detection", value=True)
            mode = "success" if pattern_detected else "failure"
            payload = {}

        if st.button("▶️ Run Simulation"):
            with st.spinner(f"Simulating {attack_type} attack..."):
                endpoint = f"{BASE_URL}/simulate/{ 'eavesdrop' if attack_type == 'Eavesdropping' else 'traffic' }/{mode}"
                resp = requests.post(endpoint, json=payload)

                # Log encrypted response text (as string)
                encrypt_log(resp.text, f"{attack_type.lower().replace(' ', '_')}_{mode}", LOG_DIR)

                if resp.status_code != 200:
                    st.error(f"Simulation failed: {resp.text}")
                else:
                    data = resp.json()

                st.success(f"{attack_type} Simulation complete!")

                try:
                    st.json(resp.json())
                except ValueError:
                    st.error("Response was not valid JSON.")
                    st.text(resp.text)



# Analytics Tab
with tabs[2]:
    st.markdown('<h2 class="sub-header">📊 Security Analytics Dashboard</h2>', unsafe_allow_html=True)

    try:
        with st.spinner("Loading analytics data..."):
            resp = requests.get(f"{BASE_URL}/simulate/analytics/simulation_summary")
            resp.raise_for_status()
            stats = resp.json()
    except Exception as e:
        st.error(f"Failed to load analytics: {e}")
        st.stop()

    datewise_attack_summary = stats.get("datewise_attack_summary", {})
    status_breakdown = stats.get("status_breakdown", {})
    recent_simulations = stats.get("recent_simulations", [])

    if not datewise_attack_summary:
        st.info("No simulation logs found for analytics.")
    else:
        records = []
        for date_str, attacks in datewise_attack_summary.items():
            for attack_type, count in attacks.items():
                success_count = status_breakdown.get(attack_type, {}).get("SUCCESS", 0)
                failed_count = status_breakdown.get(attack_type, {}).get("FAILED", 0)
                records.append({
                    "date": date_str,
                    "attack_type": attack_type,
                    "count": count,
                    "success_count": success_count,
                    "failed_count": failed_count
                })

        df = pd.DataFrame(records)
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        df = df.dropna(subset=['date'])

        summary = df.groupby(["date", "attack_type"], as_index=False)["count"].sum()

        color_discrete_map = {
            'brute_force': '#FF4136',
            'sql_injection': '#0074D9',
            'eavesdropping': '#2ECC40',
            'traffic_analysis': '#FF851B'
        }

        fig = px.bar(
            summary,
            x="date",
            y="count",
            color="attack_type",
            barmode="group",
            title="Simulation Attacks by Date and Type",
            labels={"count": "Occurrences", "date": "Date"},
            color_discrete_map=color_discrete_map
        )
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    if recent_simulations:
        st.markdown("### Recent Simulation Logs")
        recent_df = pd.DataFrame(recent_simulations)
        if 'timestamp' in recent_df.columns:
            recent_df['timestamp'] = pd.to_datetime(recent_df['timestamp'], errors='coerce')
        recent_df = recent_df.sort_values(by='timestamp', ascending=False).head(20)
        st.dataframe(recent_df, use_container_width=True)



# Forensics & Logging Tab
with tabs[3]:
    st.markdown('<h2 class="sub-header">🔍 Forensics & Encrypted Logs</h2>', unsafe_allow_html=True)
    log_files = [f for f in os.listdir(LOG_DIR) if f.endswith(".log")]
    selected_log = st.selectbox("Select a log file to decrypt and view", options=log_files)

    if selected_log:
        decrypted_content = decrypt_log_from_file(os.path.join(LOG_DIR, selected_log))
        st.text_area("Decrypted Log Content", decrypted_content, height=400)

    st.markdown("### Download Logs")
    for f in log_files:
        with open(os.path.join(LOG_DIR, f), "r") as file:
            encrypted_data = file.read()
        st.download_button(label=f"Download {f}", data=encrypted_data, file_name=f, mime="text/plain")

# Footer
st.markdown("""
<footer style="text-align:center; margin-top: 2rem; font-size: 0.8rem; color: #777;">
    © 2025 Vinay's Full Stack Cybersecurity Dashboard. All rights reserved.
</footer>
""", unsafe_allow_html=True)


# End of the Streamlit app
# Note: The above code is a complete Streamlit app that integrates with a Flask backend.