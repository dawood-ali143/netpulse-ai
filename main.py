import csv
import io
import platform
import re
import subprocess
from datetime import datetime

import pandas as pd
import streamlit as st

st.set_page_config(page_title="NetPulse AI", page_icon="📡", layout="wide")

# ---------- Session state ----------
defaults = {
    "monitoring": False,
    "target": "8.8.8.8",
    "samples": [],
    "events": [],
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def ping_host(host: str):
    """Return ping latency in ms, or None if the host does not reply."""
    system = platform.system().lower()

    if system == "windows":
        command = ["ping", "-n", "1", "-w", "2000", host]
    else:
        # Streamlit Community Cloud runs on Linux.
        command = ["ping", "-c", "1", "-W", "2", host]

    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=4
        )
        output = (result.stdout or "") + (result.stderr or "")
        match = re.search(r"time[=<]\s*([\d.]+)\s*ms", output, re.IGNORECASE)
        if result.returncode == 0 and match:
            return float(match.group(1))
        if result.returncode == 0:
            return 1.0
    except FileNotFoundError:
        st.session_state.events.append(
            f"{datetime.now():%H:%M:%S} — The ping utility is unavailable on the server."
        )
    except subprocess.TimeoutExpired:
        pass
    except Exception as exc:
        st.session_state.events.append(
            f"{datetime.now():%H:%M:%S} — Ping error: {exc}"
        )

    return None


def record_ping():
    latency = ping_host(st.session_state.target)
    now = datetime.now()

    st.session_state.samples.append(
        {"time": now, "latency": latency}
    )
    # Retain the latest 100 samples in this browser session.
    st.session_state.samples = st.session_state.samples[-100:]

    if latency is None:
        st.session_state.events.append(
            f"{now:%H:%M:%S} — No ping reply from {st.session_state.target}."
        )
    elif latency > 150:
        st.session_state.events.append(
            f"{now:%H:%M:%S} — High ping alert: {latency:.1f} ms."
        )
    elif latency > 80:
        st.session_state.events.append(
            f"{now:%H:%M:%S} — Ping spike: {latency:.1f} ms."
        )

    st.session_state.events = st.session_state.events[-50:]


def get_metrics():
    samples = st.session_state.samples
    successful = [x["latency"] for x in samples if x["latency"] is not None]
    total = len(samples)
    lost = total - len(successful)

    average = sum(successful) / len(successful) if successful else 0.0
    minimum = min(successful) if successful else 0.0
    maximum = max(successful) if successful else 0.0
    loss = (lost / total * 100) if total else 0.0

    jitter = 0.0
    if len(successful) > 1:
        differences = [
            abs(successful[i] - successful[i - 1])
            for i in range(1, len(successful))
        ]
        jitter = sum(differences) / len(differences)

    score = max(0, min(100, int(100 - (loss * 2) - (average / 5) - (jitter / 2))))
    return average, minimum, maximum, loss, jitter, score


def csv_download():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Timestamp", "Target", "Ping Result (ms)"])
    for sample in st.session_state.samples:
        writer.writerow([
            sample["time"].isoformat(timespec="seconds"),
            st.session_state.target,
            sample["latency"] if sample["latency"] is not None else "Packet Lost",
        ])
    return output.getvalue().encode("utf-8")


# ---------- App UI ----------
st.title("📡 NETPULSE AI")
st.caption("Simple Network Health Monitor")

with st.sidebar:
    st.header("Monitor settings")
    st.session_state.target = st.text_input(
        "Target IP / Website",
        value=st.session_state.target,
        help="Example: 8.8.8.8 or example.com",
    ).strip() or "8.8.8.8"

    col_start, col_stop = st.columns(2)
    with col_start:
        if st.button("▶ Start", use_container_width=True, type="primary"):
            st.session_state.monitoring = True
            st.session_state.samples = []
            st.session_state.events = []
            st.rerun()
    with col_stop:
        if st.button("■ Stop", use_container_width=True):
            st.session_state.monitoring = False
            st.rerun()

    st.write("Status:", "🟢 Monitoring" if st.session_state.monitoring else "⚪ Stopped")
    if st.button("Reset results", use_container_width=True):
        st.session_state.monitoring = False
        st.session_state.samples = []
        st.session_state.events = []
        st.rerun()

st.info(
    "Note: when hosted on Streamlit Community Cloud, ping tests run from the "
    "cloud server—not from your personal laptop or phone. Some cloud networks "
    "may block ICMP ping requests."
)

# A fragment refreshes independently every two seconds while monitoring.
@st.fragment(run_every="2s")
def live_dashboard():
    if st.session_state.monitoring:
        record_ping()

    average, minimum, maximum, loss, jitter, score = get_metrics()
    samples = st.session_state.samples
    latest = samples[-1]["latency"] if samples else None

    status_text = (
        "🟢 Online" if latest is not None
        else ("🔴 No reply" if samples else "⚪ Waiting for first test")
    )
    st.subheader(f"Connection: {status_text}")

    c1, c2, c3 = st.columns(3)
    c1.metric("Current ping", f"{latest:.1f} ms" if latest is not None else "—")
    c2.metric("Average ping", f"{average:.1f} ms")
    c3.metric("Network health", f"{score}/100")

    c4, c5, c6 = st.columns(3)
    c4.metric("Minimum ping", f"{minimum:.1f} ms")
    c5.metric("Maximum ping", f"{maximum:.1f} ms")
    c6.metric("Packet loss", f"{loss:.1f}%")

    st.metric("Jitter", f"{jitter:.1f} ms")

    st.subheader("Recent Ping Results")
    if samples:
        chart_data = pd.DataFrame([
            {
                "Time": sample["time"],
                "Ping (ms)": sample["latency"],
            }
            for sample in samples
        ]).set_index("Time")
        st.line_chart(chart_data, y="Ping (ms)", height=280)
    else:
        st.caption("Start monitoring to see ping readings here.")

    st.subheader("Alerts / Events")
    if st.session_state.events:
        for event in reversed(st.session_state.events[-10:]):
            st.write("• " + event)
    else:
        st.caption("No alerts yet.")

    st.download_button(
        "⬇ Export CSV report",
        data=csv_download(),
        file_name="netpulse_report.csv",
        mime="text/csv",
        disabled=not bool(samples),
    )

live_dashboard()
