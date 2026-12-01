# NetPulse AI - Simple Network Monitor
# A beginner-friendly Python project to check network speed/connection stability.
# This version uses simple functions, lists, Tkinter, and the system ping command.

import tkinter as tk
from tkinter import messagebox, filedialog
import subprocess
import platform
import time
import threading
import csv
from datetime import datetime

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Lists store the ping results while the program is running.
ping_values = []
time_labels = []
lost_packets = 0
total_packets = 0
running = False
target = "8.8.8.8"


def ping_host(host):
    """Send one ping and return milliseconds, or None if no reply."""
    if platform.system() == "Windows":
        command = ["ping", "-n", "1", "-w", "1500", host]
    else:
        command = ["ping", "-c", "1", "-W", "2", host]

    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=4)
        output = result.stdout.lower()

        # Ping output is different on Windows and Linux/macOS.
        if result.returncode == 0:
            # Find time=...ms in common ping output.
            import re
            match = re.search(r"time[=<]\s*([\d.]+)\s*ms", output)
            if match:
                return float(match.group(1))
            # If the ping worked but its time text wasn't found, use elapsed time.
            return 1.0
    except Exception:
        pass

    return None


def calculate_average(values):
    if len(values) == 0:
        return 0
    return sum(values) / len(values)


def update_display(latency):
    global total_packets, lost_packets

    total_packets += 1
    if latency is None:
        lost_packets += 1
        ping_values.append(None)
        status_label.config(text="Connection: No reply", fg="red")
        current_label.config(text="Current Ping: --")
        incident_box.insert("end", "Packet did not receive a reply.\n")
    else:
        ping_values.append(latency)
        status_label.config(text="Connection: Online", fg="green")
        current_label.config(text=f"Current Ping: {latency:.1f} ms")

        if latency > 150:
            incident_box.insert("end", f"High ping alert: {latency:.1f} ms\n")
        elif latency > 80:
            incident_box.insert("end", f"Ping spike: {latency:.1f} ms\n")

    # Keep only the latest 30 readings for the graph.
    if len(ping_values) > 30:
        ping_values.pop(0)

    successful_pings = [x for x in ping_values if x is not None]
    average = calculate_average(successful_pings)
    minimum = min(successful_pings) if successful_pings else 0
    maximum = max(successful_pings) if successful_pings else 0
    loss = (lost_packets / total_packets) * 100 if total_packets else 0

    avg_label.config(text=f"Average: {average:.1f} ms")
    min_label.config(text=f"Minimum: {minimum:.1f} ms")
    max_label.config(text=f"Maximum: {maximum:.1f} ms")
    loss_label.config(text=f"Packet Loss: {loss:.1f}%")

    # Simple jitter: average difference between two nearby ping results.
    jitter = 0
    if len(successful_pings) > 1:
        differences = []
        for i in range(1, len(successful_pings)):
            differences.append(abs(successful_pings[i] - successful_pings[i - 1]))
        jitter = calculate_average(differences)
    jitter_label.config(text=f"Jitter: {jitter:.1f} ms")

    # Simple score: start at 100 and subtract points for loss and high ping.
    score = 100 - (loss * 2) - (average / 5) - (jitter / 2)
    score = max(0, int(score))
    health_label.config(text=f"Network Health: {score}/100")

    # Update the graph.
    graph_ax.clear()
    graph_ax.set_title("Recent Ping Results")
    graph_ax.set_ylabel("Ping (ms)")
    graph_ax.set_xlabel("Recent samples")
    graph_ax.grid(True)
    graph_data = [x if x is not None else 0 for x in ping_values]
    graph_ax.plot(range(1, len(graph_data) + 1), graph_data, marker="o")
    graph_canvas.draw()


def monitor_network():
    global running
    host = target_entry.get().strip() or "8.8.8.8"

    while running:
        start_time = time.time()
        result = ping_host(host)

        # Tkinter UI should be updated on the main thread.
        root.after(0, update_display, result)

        # Wait around 2 seconds before the next ping.
        elapsed = time.time() - start_time
        time.sleep(max(0, 2 - elapsed))


def start_monitoring():
    global running, total_packets, lost_packets, ping_values
    if running:
        return

    ping_values = []
    total_packets = 0
    lost_packets = 0
    incident_box.delete("1.0", "end")
    running = True
    status_label.config(text="Connection: Starting...", fg="orange")

    # Use a thread so the window does not freeze while pinging.
    thread = threading.Thread(target=monitor_network, daemon=True)
    thread.start()


def stop_monitoring():
    global running
    running = False
    status_label.config(text="Monitoring stopped", fg="gray")


def save_csv():
    file_name = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV file", "*.csv")],
        initialfile="netpulse_report.csv"
    )
    if not file_name:
        return

    try:
        with open(file_name, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["Ping Result (ms)"])
            for value in ping_values:
                writer.writerow([value if value is not None else "Packet Lost"])
        messagebox.showinfo("Saved", "CSV file saved successfully!")
    except Exception as error:
        messagebox.showerror("Error", str(error))


# ------------------- GUI WINDOW -------------------

root = tk.Tk()
root.title("NetPulse AI - Simple Network Monitor")
root.geometry("900x650")
root.configure(bg="#202938")

title_label = tk.Label(root, text="NETPULSE AI", font=("Arial", 22, "bold"),
                       bg="#202938", fg="white")
title_label.pack(pady=10)

subtitle = tk.Label(root, text="Simple Network Health Monitor",
                    font=("Arial", 11), bg="#202938", fg="lightgray")
subtitle.pack()

target_frame = tk.Frame(root, bg="#202938")
target_frame.pack(pady=10)

tk.Label(target_frame, text="Target IP / Website:", bg="#202938", fg="white").pack(side="left")
target_entry = tk.Entry(target_frame, width=22)
target_entry.insert(0, target)
target_entry.pack(side="left", padx=5)

button_frame = tk.Frame(root, bg="#202938")
button_frame.pack(pady=5)

start_button = tk.Button(button_frame, text="Start Monitoring", command=start_monitoring,
                         bg="#2e8b57", fg="white", width=15)
start_button.pack(side="left", padx=5)

stop_button = tk.Button(button_frame, text="Stop", command=stop_monitoring,
                       bg="#b83b3b", fg="white", width=10)
stop_button.pack(side="left", padx=5)

csv_button = tk.Button(button_frame, text="Export CSV", command=save_csv,
                       bg="#3478c5", fg="white", width=10)
csv_button.pack(side="left", padx=5)

status_label = tk.Label(root, text="Connection: Not started", bg="#202938", fg="gray",
                       font=("Arial", 12, "bold"))
status_label.pack(pady=8)

current_label = tk.Label(root, text="Current Ping: --", bg="#202938", fg="white", font=("Arial", 13))
current_label.pack()
avg_label = tk.Label(root, text="Average: --", bg="#202938", fg="white")
avg_label.pack()
min_label = tk.Label(root, text="Minimum: --", bg="#202938", fg="white")
min_label.pack()
max_label = tk.Label(root, text="Maximum: --", bg="#202938", fg="white")
max_label.pack()
loss_label = tk.Label(root, text="Packet Loss: --", bg="#202938", fg="white")
loss_label.pack()
jitter_label = tk.Label(root, text="Jitter: --", bg="#202938", fg="white")
jitter_label.pack()
health_label = tk.Label(root, text="Network Health: --", bg="#202938", fg="white",
                        font=("Arial", 12, "bold"))
health_label.pack(pady=5)

# Graph area
graph_figure = Figure(figsize=(7, 2.4), dpi=100)
graph_ax = graph_figure.add_subplot(111)
graph_ax.set_title("Recent Ping Results")
graph_ax.set_ylabel("Ping (ms)")
graph_ax.grid(True)
graph_canvas = FigureCanvasTkAgg(graph_figure, root)
graph_canvas.get_tk_widget().pack(pady=5)

tk.Label(root, text="Alerts / Events", bg="#202938", fg="white",
         font=("Arial", 11, "bold")).pack()
incident_box = tk.Text(root, height=5, width=90)
incident_box.pack(pady=5)

root.mainloop()
