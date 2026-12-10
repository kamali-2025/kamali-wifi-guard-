# 📡 Kamali Wi-Fi Guard — Smart Failover & ARP Defense v2.0

**Created by Dr. Alireza Kamali Dehkordi** | *Cybersecurity Analyst (CompTIA Security+ SY0-701), Computational Biologist & Python Developer*

[![Python 3.10+](https://shields.io)](https://python.org)
[![Platform](https://shields.io)](#)
[![Release](https://shields.io)](https://github.com/kamali-2025/kamali-wifi-guard/releases)
[![Security+](https://shields.io)](#)

**Kamali Wi-Fi Guard** is an automated wireless resilience, network diagnostics, and local ARP spoofing defense desktop console built in Python for Windows. It continuously monitors primary Wi-Fi link health and internet latency, fails over automatically to a designated backup hotspot when connectivity drops, audits local LAN ARP tables for MITM attacks, and runs silently in the Windows System Tray with real-time voice alerts.

---

## ✨ What's New in v2.0
- **🛡️ ARP Spoofing & LAN Security Audit (`ARP & LAN Audit`):** Inspects the local ARP cache and gateway MAC bindings to detect duplicate MAC addresses (ARP cache poisoning / MITM attacks) and lists active LAN hosts.
- **🔊 Real-Time Voice Alerts (`Voice Alerts: ON/OFF`):** Single-channel Windows Speech Synthesis (`System.Speech`) announces failover transitions, network status changes, and ARP security audit alerts.
- **📥 Windows System Tray Background Protection:** Clicking `X` minimizes the console quietly into the Windows clock tray while keeping Auto-Failover and network telemetry running continuously.
- **📦 Standalone Windows Executable (`KamaliWiFiGuard.exe`):** Self-contained single-file binary bundled with custom Wi-Fi shield iconography (`wifi_guard.ico`)—no Python environment required.

---

## 🏗️ Architecture & Key Modules

| Component | Role | Capabilities |
| :--- | :--- | :--- |
| **`wifi_guard.py`** | Smart Failover & ARP Console | Real-time SSID signal telemetry, ping latency monitor, speed test, IP/router diagnostics, automatic Primary -> Backup Wi-Fi failover, ARP spoofing audit, and System Tray service. |
| **`vault_plugin.py`** | Encrypted Credential Vault | Securely manages saved wireless profile metadata and failover preferences. |

---

## 🚀 Quick Start

### Option 1: Standalone Windows Executable (Recommended)
1. Download **`KamaliWiFiGuard.exe`** from the [Releases](https://github.com/kamali-2025/kamali-wifi-guard/releases) page.
2. Double-click **`KamaliWiFiGuard.exe`** to launch **Kamali Wi-Fi Guard v2.0**.

### Option 2: Run from Python Source
```bash
git clone https://github.com/kamali-2025/kamali-wifi-guard.git
cd kamali-wifi-guard
pip install pystray pillow
pythonw wifi_guard.py
```

---

## 🔗 Author & Portfolio
- **Portfolio:** [kamali-2025.github.io](https://github.io)
- **GitHub:** [@kamali-2025](https://github.com)
- **YouTube:** [Science & Molecular Biology Channel](https://youtube.com)
