# Wi-Fi Guard & Auto-Failover

A lightweight Windows desktop utility built with Python and `tkinter` to monitor live Wi-Fi telemetry, inspect nearby signal strengths, and automatically fail over to a backup network if internet connectivity drops.

**Created by Dr. Alireza Kamali Dehkordi**

## Features
- **Live Wi-Fi Telemetry:** Displays active SSID, signal percentage, and real-time ping latency (`8.8.8.8`).
- **Smart Auto-Failover:** Automatically switches from a Primary Wi-Fi network to a Backup Wi-Fi profile if connectivity fails, and restores automatically.
- **Nearby Network Scanner:** Scans all nearby SSIDs with live signal percentages (`mode=bssid`), security types, and saved Windows profile status.
- **Standalone Windows Executable:** Includes `dist/WiFi_Guard.exe` with a custom icon—no Python installation required.

## Run from Source
```bash
python wifi_guard.py
```

## Build Standalone `.exe`
```bash
pip install pyinstaller pillow
pyinstaller --onefile --noconsole --icon=wifi_guard.ico --add-data "wifi_guard.ico;." --name="WiFi_Guard" wifi_guard.py
```
