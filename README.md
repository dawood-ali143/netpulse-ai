# NetPulse AI (Beginner Version)

A beginner-friendly Python desktop project that checks network connection using ping.

## Features
- User can enter IP address or website
- Start / stop monitoring
- Current ping, average, minimum and maximum
- Packet loss percentage
- Simple jitter calculation
- Basic network health score
- Live ping graph
- Simple alert text for high ping or lost packets
- Export recent ping samples to CSV

## Run
Install Python 3.9+ and dependencies:

```bash
python -m pip install -r requirements.txt
python main.py
```

## Concepts used
Variables, lists, functions, if/else, loops, threading, Tkinter GUI, subprocess, CSV, basic calculations.

This is a learning project. Ping can be blocked by some networks or destinations. Health score is a simple estimate, not an official network quality rating.
