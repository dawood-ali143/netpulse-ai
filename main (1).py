import streamlit as st
import requests
import time
import csv
import io
from datetime import datetime

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="NetPulse AI",
    page_icon="📡",
    layout="wide"
)

# ---------------- DIGITAL STYLE ----------------

st.markdown("""
<style>
.stApp {
    background: radial-gradient(circle at top right, #102b42 0%, #07111f 42%, #050a12 100%);
    color: #e8f4ff;
}
.block-container {
    padding-top: 2rem;
    max-width: 1250px;
}
h1, h2, h3 {
    color: #eaf7ff !important;
}
p, label, .stMarkdown {
    color: #c4d8e8;
}
div[data-testid="stMetric"] {
    background: rgba(12, 31, 49, 0.88);
    border: 1px solid #164d68;
    border-radius: 14px;
    padding: 18px;
    box-shadow: 0 0 18px rgba(0, 210, 255, 0.08);
}
div[data-testid="stMetric"] label {
    color: #75c9e8 !important;
}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #4de1ff !important;
}
.stButton > button {
    background: linear-gradient(90deg, #087eaa, #00b9c7);
    color: white;
    border: 0;
    border-radius: 9px;
    font-weight: bold;
    min-height: 45px;
}
.stButton > button:hover {
    border: 1px solid #72f2ff;
    color: white;
    box-shadow: 0 0 14px #00b9c7;
}
input {
    border-radius: 8px !important;
}
.digital-banner {
    background: linear-gradient(110deg, rgba(0, 185, 199, .16), rgba(9, 33, 57, .75));
    border: 1px solid #17617b;
    border-radius: 18px;
    padding: 22px 25px;
    margin-bottom: 20px;
}
.small-label {
    color: #69dff5;
    letter-spacing: 3px;
    font-size: 12px;
    font-weight: bold;
}
.big-title {
    font-size: 34px;
    font-weight: 800;
    color: #effbff;
    margin: 5px 0;
}
.sub-title {
    color: #9ab7ca;
    font-size: 14px;
}
.status-card {
    background: rgba(9, 27, 43, .9);
    border: 1px solid #164d68;
    border-radius: 12px;
    padding: 14px 18px;
    margin: 8px 0 18px 0;
}
</style>
""", unsafe_allow_html=True)

# ---------------- SAVE DATA ----------------

if "history" not in st.session_state:
    st.session_state.history = []

# ---------------- TOP HEADER ----------------

st.markdown("""
<div class="digital-banner">
    <div class="small-label">NETWORK INTELLIGENCE SYSTEM / VERSION 1.0</div>
    <div class="big-title">📡 NETPULSE AI</div>
    <div class="sub-title">WEBSITE MONITORING • RESPONSE TIME • AVAILABILITY</div>
</div>
""", unsafe_allow_html=True)

# ---------------- WEBSITE INPUT ----------------

st.subheader("🌐 Target website")

website = st.text_input(
    "Enter a website address",
    value="https://www.google.com",
    placeholder="https://example.com"
)

# Add https:// if the user did not type it
if website and not website.startswith("http://") and not website.startswith("https://"):
    website = "https://" + website

left, right = st.columns([1, 1])

with left:
    check_button = st.button("⚡ CHECK WEBSITE", use_container_width=True)

with right:
    clear_button = st.button("↻ CLEAR HISTORY", use_container_width=True)

if clear_button:
    st.session_state.history = []
    st.rerun()

# ---------------- CHECK WEBSITE ----------------

if check_button:
    if website == "https://":
        st.error("Please enter a website address.")
    else:
        with st.spinner("Connecting to website..."):
            start_time = time.time()

            try:
                response = requests.get(
                    website,
                    timeout=10,
                    headers={"User-Agent": "NetPulseAI/1.0"}
                )

                end_time = time.time()
                response_time = round((end_time - start_time) * 1000, 2)

                if response.status_code < 400:
                    status = "ONLINE"
                else:
                    status = "HTTP ERROR"

                result = {
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "website": website,
                    "response_time": response_time,
                    "status_code": response.status_code,
                    "status": status
                }

                st.session_state.history.append(result)

            except requests.exceptions.Timeout:
                st.error("The website took too long to respond.")
            except requests.exceptions.ConnectionError:
                st.error("Could not connect. Check the website address.")
            except requests.exceptions.RequestException:
                st.error("Something went wrong while checking this website.")

# ---------------- SHOW LATEST RESULT ----------------

if len(st.session_state.history) > 0:

    latest = st.session_state.history[-1]

    st.markdown(
        '<div class="status-card">🟢 &nbsp; LATEST SCAN RESULT &nbsp; | &nbsp; '
        + latest["status"]
        + '</div>',
        unsafe_allow_html=True
    )

    st.subheader("📊 Live monitoring dashboard")

    box1, box2, box3 = st.columns(3)

    box1.metric("RESPONSE TIME", str(latest["response_time"]) + " ms")
    box2.metric("HTTP STATUS CODE", latest["status_code"])
    box3.metric("TOTAL CHECKS", len(st.session_state.history))

    successful_checks = 0

    for item in st.session_state.history:
        if item["status"] == "ONLINE":
            successful_checks = successful_checks + 1

    total_checks = len(st.session_state.history)
    availability = (successful_checks / total_checks) * 100

    box4, box5 = st.columns(2)
    box4.metric("AVAILABILITY", str(round(availability, 1)) + "%")
    box5.metric("LAST CHECK", latest["time"])

    # ---------------- RESPONSE TIME GRAPH ----------------

    st.subheader("📈 Response time history")

    graph_values = []

    for item in st.session_state.history:
        graph_values.append(item["response_time"])

    st.line_chart(graph_values)

    # ---------------- HISTORY TABLE ----------------

    st.subheader("🧾 Scan history")

    st.dataframe(
        st.session_state.history,
        use_container_width=True,
        hide_index=True
    )

    # ---------------- DOWNLOAD REPORT ----------------

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["time", "website", "response_time", "status_code", "status"]
    )

    writer.writeheader()
    writer.writerows(st.session_state.history)

    st.download_button(
        label="⬇ DOWNLOAD SCAN REPORT",
        data=output.getvalue(),
        file_name="netpulse_report.csv",
        mime="text/csv"
    )

else:
    st.markdown("""
    <div class="status-card">
        <div class="small-label">SYSTEM READY</div>
        <h3>Waiting for first website scan...</h3>
        <p>Enter a website above and press CHECK WEBSITE to begin.</p>
    </div>
    """, unsafe_allow_html=True)

# ---------------- FOOTER ----------------

st.markdown("---")
st.caption(
    "NETPULSE AI • Beginner-friendly website monitor • "
    "Checks are performed from the Streamlit Cloud server."
)
