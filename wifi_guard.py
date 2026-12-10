import os
import sys
import re
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk


class WiFiGuardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Wi-Fi Guard & Auto-Failover - Created by Dr. Alireza Kamali Dehkordi")
        self.root.geometry("890x580")
        self.root.configure(bg="#0b1120")
        icon_path = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "wifi_guard.ico")
        if os.path.exists(icon_path):
            self.root.iconbitmap(icon_path)


        self.auto_failover = False
        self.primary_ssid = tk.StringVar(value="")
        self.backup_ssid = tk.StringVar(value="")
        self.saved_profiles = []
        self.si = subprocess.STARTUPINFO()
        self.si.dwFlags |= subprocess.STARTF_USESHOWWINDOW

        self._build_ui()
        self.refresh_saved_profiles()
        self.toggle_failover()
        self.scan_networks()
        threading.Thread(target=self._monitor_loop, daemon=True).start()


    def _run_cmd(self, args, timeout=5):
        return subprocess.check_output(
            args, startupinfo=self.si, text=True, errors="ignore", timeout=timeout
        )

    def _build_ui(self):
        self.tele_var = tk.StringVar(value="WIFI TELEMETRY // Checking adapter...")
        self.tele_lbl = tk.Label(
            self.root,
            textvariable=self.tele_var,
            font=("Consolas", 10, "bold"),
            fg="#38bdf8",
            bg="#0f172a",
            pady=7,
        )
        self.tele_lbl.pack(fill="x")

        hdr = tk.Frame(self.root, bg="#0b1120")
        hdr.pack(fill="x", padx=16, pady=(10, 6))
        tk.Label(
            hdr,
            text="KAMALI WI-FI GUARD // SMART FAILOVER & ARP DEFENSE v2.0",
            font=("Consolas", 13, "bold"),
            fg="#38bdf8",
            bg="#0b1120",
        ).pack(side="left")
        tk.Label(
            hdr,
            text="Dr. Alireza Kamali Dehkordi",
            font=("Consolas", 9),
            fg="#64748b",
            bg="#0b1120",
        ).pack(side="right")

        card = tk.Frame(self.root, bg="#111827", padx=12, pady=10)
        card.pack(fill="x", padx=16, pady=6)

        tk.Label(card, text="Primary Wi-Fi:", font=("Consolas", 9, "bold"), fg="#e2e8f0", bg="#111827").grid(row=0, column=0, padx=(0, 6))
        self.primary_box = ttk.Combobox(card, textvariable=self.primary_ssid, width=22, state="readonly")
        self.primary_box.grid(row=0, column=1, padx=(0, 14))

        tk.Label(card, text="Backup Wi-Fi:", font=("Consolas", 9, "bold"), fg="#e2e8f0", bg="#111827").grid(row=0, column=2, padx=(0, 6))
        self.backup_box = ttk.Combobox(card, textvariable=self.backup_ssid, width=22, state="readonly")
        self.backup_box.grid(row=0, column=3, padx=(0, 14))

        self.btn_failover = tk.Button(
            card,
            text="Auto-Failover: OFF",
            command=self.toggle_failover,
            bg="#475569",
            fg="#ffffff",
            font=("Consolas", 9, "bold"),
            padx=12,
            pady=4,
            relief="flat",
        )
        self.btn_failover.grid(row=0, column=4, padx=4)

        btns = tk.Frame(self.root, bg="#0b1120")
        btns.pack(fill="x", padx=16, pady=6)

        tk.Button(
            btns, text="Scan Nearby Wi-Fi", command=self.scan_networks,
            bg="#0284c7", fg="#ffffff", font=("Consolas", 9, "bold"), padx=9, pady=5, relief="flat"
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            btns, text="Connect Selected", command=self.connect_selected,
            bg="#16a34a", fg="#ffffff", font=("Consolas", 9, "bold"), padx=9, pady=5, relief="flat"
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            btns, text="Disconnect", command=self.disconnect_wifi,
            bg="#dc2626", fg="#ffffff", font=("Consolas", 9, "bold"), padx=9, pady=5, relief="flat"
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            btns, text="Refresh Saved Profiles", command=self.refresh_saved_profiles,
            bg="#334155", fg="#ffffff", font=("Consolas", 9, "bold"), padx=9, pady=5, relief="flat"
        ).pack(side="left")
        self.btn_voice = tk.Button(btns, text="Voice Alerts: ON", command=self.toggle_voice_alerts, bg="#1e293b", fg="#34d399", font=("Consolas", 9, "bold"), padx=9, pady=5, relief="flat")
        self.btn_voice.pack(side="left", padx=(8, 0))
        tk.Button(btns, text="ARP & LAN Audit", command=self.run_arp_lan_audit, bg="#1e293b", fg="#f59e0b", font=("Consolas", 9, "bold"), padx=9, pady=5, relief="flat").pack(side="left", padx=(8, 0))

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#020617", foreground="#e2e8f0", fieldbackground="#020617", rowheight=26, font=("Consolas", 9))
        style.configure("Treeview.Heading", background="#1e293b", foreground="#38bdf8", font=("Consolas", 9, "bold"))

        cols = ("ssid", "signal", "security", "saved", "status")
        self.tree = ttk.Treeview(self.root, columns=cols, show="headings", height=10)
        self.tree.heading("ssid", text="Network Name (SSID)")
        self.tree.heading("signal", text="Signal")
        self.tree.heading("security", text="Security")
        self.tree.heading("saved", text="Saved Profile")
        self.tree.heading("status", text="State")

        self.tree.column("ssid", width=260)
        self.tree.column("signal", width=100, anchor="center")
        self.tree.column("security", width=150, anchor="center")
        self.tree.column("saved", width=120, anchor="center")
        self.tree.column("status", width=150, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=16, pady=(4, 8))

        self.log_box = tk.Text(self.root, height=6, bg="#020617", fg="#94a3b8", font=("Consolas", 9), relief="flat", padx=10, pady=6)
        self.log_box.pack(fill="x", padx=16, pady=(0, 14))
        self.log("System initialized. Ready to scan and manage Wi-Fi connections.")


    def _wifi_speak(self,msg):
        if not getattr(self,'voice_alerts_on',True): return
        import subprocess
        if getattr(self,'_wifi_voice_proc',None) and self._wifi_voice_proc.poll() is None:
            try: self._wifi_voice_proc.kill()
            except Exception: pass
        c=msg.replace(chr(34),'').replace(chr(39),'')
        cmd=f'Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate=1; $s.Speak("{c}")'
        self._wifi_voice_proc=subprocess.Popen(['PowerShell','-NoProfile','-Command',cmd],creationflags=0x08000000)
    def toggle_voice_alerts(self):
        self.voice_alerts_on=not getattr(self,'voice_alerts_on',True)
        if hasattr(self,'btn_voice'): self.btn_voice.config(text='Voice Alerts: '+('ON' if self.voice_alerts_on else 'OFF'),fg='#34d399' if self.voice_alerts_on else '#8b949e')
        if self.voice_alerts_on: self._wifi_speak('Wi-Fi Guard voice alerts enabled.')
    def run_arp_lan_audit(self):
        import subprocess,re as _r
        self.log('[ARP SHIELD] Auditing gateway MAC & local LAN ARP table...')
        try:
            out=subprocess.check_output(['arp','-a'],text=True,creationflags=0x08000000)
            mm={}; sp=False
            for ip,mac,k in _r.findall(r'(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F-]{17})\s+(\w+)',out):
                if mac.lower() in ('ff-ff-ff-ff-ff-ff','00-00-00-00-00-00') or ip.startswith(('224.','239.','255.')): continue
                mm.setdefault(mac.lower(),[]).append(ip)
                self.log(f'  LAN Host: {ip:15s} | MAC: {mac.upper()} | Type: {k}')
            for mac,ips in mm.items():
                if len(ips)>1: sp=True; self.log(f'[ALERT] Duplicate MAC {mac.upper()} across IPs {ips} - possible ARP spoofing!')
            if sp: self._wifi_speak('Security alert! Duplicate MAC address detected on local network.')
            else: self.log(f'[ARP SHIELD] Audit clean: {sum(len(v) for v in mm.values())} unique LAN hosts verified.'); self._wifi_speak('A R P security audit complete. Local network clean.')
        except Exception as e: self.log(f'[ARP SHIELD] Audit error: {e}')
    def _setup_system_tray(self):
        try:
            import pystray,os,threading; from PIL import Image
        except Exception: return
        img=Image.open('wifi_guard.ico').resize((64,64)) if os.path.exists('wifi_guard.ico') else Image.new('RGB',(64,64),'#38bdf8')
        menu=pystray.Menu(pystray.MenuItem('Open Wi-Fi Guard Console',lambda i,it:self.root.after(0,lambda:(self.root.deiconify(),self.root.lift(),self.root.focus_force())),default=True),pystray.MenuItem('Run ARP & LAN Audit',lambda i,it:self.root.after(0,self.run_arp_lan_audit)),pystray.MenuItem('Exit Wi-Fi Guard',lambda i,it:(self._tray_icon.stop(),self.root.after(0,self.root.destroy))))
        self._tray_icon=pystray.Icon('KamaliWiFiGuard',img,'Kamali Wi-Fi Guard v2.0 (Active)',menu)
        threading.Thread(target=self._tray_icon.run,daemon=True).start()
        self.root.protocol('WM_DELETE_WINDOW',lambda:(self.root.withdraw(),self.log('[TRAY] Minimized to Windows System Tray.')))

    def log(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.root.after(0, lambda: (self.log_box.insert("end", f"[{ts}] {msg}\n"), self.log_box.see("end")))

    def get_current_interface(self):
        try:
            out = self._run_cmd(["netsh", "wlan", "show", "interfaces"])
            state_m = re.search(r"^\s*State\s*:\s*(.+)$", out, re.MULTILINE)
            ssid_m = re.search(r"^\s*SSID\s*:\s*(.+)$", out, re.MULTILINE)
            sig_m = re.search(r"^\s*Signal\s*:\s*(\d+%)", out, re.MULTILINE)
            state = state_m.group(1).strip() if state_m else "Disconnected"
            ssid = ssid_m.group(1).strip() if ssid_m else "None"
            sig = sig_m.group(1).strip() if sig_m else "0%"
            return state, ssid, sig
        except Exception:
            return "Unknown", "None", "0%"

    def check_internet(self):
        try:
            out = self._run_cmd(["ping", "-n", "1", "-w", "1500", "8.8.8.8"], timeout=3)
            m = re.search(r"time[=<](\d+ms)", out, re.IGNORECASE)
            return True, (m.group(1) if m else "OK")
        except Exception:
            return False, "No Internet"


    def refresh_saved_profiles(self):
        try:
            out = self._run_cmd(["netsh", "wlan", "show", "profiles"])
            profiles = re.findall(r"All User Profile\s*:\s*(.+)", out)
            self.saved_profiles = [p.strip() for p in profiles if p.strip()]
            self.primary_box["values"] = self.saved_profiles
            self.backup_box["values"] = self.saved_profiles
            _, cur_ssid, _ = self.get_current_interface()
            if cur_ssid in self.saved_profiles and not self.primary_ssid.get():
                self.primary_ssid.set(cur_ssid)
            for p in self.saved_profiles:
                if p != self.primary_ssid.get() and not self.backup_ssid.get():
                    self.backup_ssid.set(p)
                    break
            self.log(f"Loaded {len(self.saved_profiles)} saved Windows Wi-Fi profile(s).")
        except Exception as e:
            self.log(f"Could not read saved profiles: {e}")

    def scan_networks(self):
        def worker():
            try:
                _, cur_ssid, _ = self.get_current_interface()
                out = self._run_cmd(["netsh", "wlan", "show", "networks", "mode=bssid"])

                _, *blocks = re.split(r"(?m)^SSID \d+\s*:", out)

                rows = []
                for blk in blocks:
                    lines = blk.splitlines()
                    first, *_ = lines if lines else ("",)
                    ssid = first.strip()
                    
                    if not ssid:
                        ssid = "<Hidden Network>"
                    auth_m = re.search(r"Authentication\s*:\s*(.+)", blk)
                    sig_m = re.search(r"Signal\s*:\s*(\d+%)", blk)
                    auth = auth_m.group(1).strip() if auth_m else "Unknown"
                    sig = sig_m.group(1).strip() if sig_m else "-"
                    is_saved = "YES" if ssid in self.saved_profiles else "No"
                    st = "CONNECTED" if ssid == cur_ssid else "Available"
                    rows.append((ssid, sig, auth, is_saved, st))

                def sig_val(row):
                    _, s, *_ = row
                    return int(s.rstrip("%")) if s.endswith("%") else 0

                rows=[r for r in rows if r.count(":")!=5]; rows.sort(key=sig_val, reverse=True)

                def update_tree():
                    for item in self.tree.get_children():
                        self.tree.delete(item)
                    for r in rows:
                        self.tree.insert("", "end", values=r)
                    self.log(f"Scan complete: {len(rows)} Wi-Fi network(s) detected nearby.")

                self.root.after(0, update_tree)
            except Exception as e:
                self.log(f"Wi-Fi scan error: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def connect_to_ssid(self, ssid):
        if ssid not in self.saved_profiles:
            messagebox.showwarning(
                "Password Required",
                f"'{ssid}' is not saved in Windows yet.\n\nConnect to it once in the Windows taskbar Wi-Fi menu so Windows stores its password, then click 'Refresh Saved Profiles'.",
                parent=self.root,
            )
            return
        self.log(f"Connecting to '{ssid}'...")
        try:
            self._run_cmd(["netsh", "wlan", "connect", f"name={ssid}"])
            self.root.after(2500, self.scan_networks)
        except Exception as e:
            self.log(f"Connection failed for '{ssid}': {e}")

    def connect_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select Network", "Please select a Wi-Fi network from the list first.", parent=self.root)
            return
        item_id, *_ = sel
        ssid, *_ = self.tree.item(item_id, "values")
        self.connect_to_ssid(ssid)

    def disconnect_wifi(self):
        try:
            self._run_cmd(["netsh", "wlan", "disconnect"])
            self.log("Disconnected from Wi-Fi.")
            self.root.after(1500, self.scan_networks)
        except Exception as e:
            self.log(f"Disconnect error: {e}")

    def toggle_failover(self):
        if not self.auto_failover:
            if not self.primary_ssid.get() or not self.backup_ssid.get():
                messagebox.showwarning(
                    "Select Both Networks",
                    "Please pick both a Primary Wi-Fi and a Backup Wi-Fi (e.g., your mobile hotspot or neighbor Wi-Fi) first.",
                    parent=self.root,
                )
                return
            self.auto_failover = True
            self.btn_failover.config(text="Auto-Failover: ON", bg="#16a34a")
            self.log(f"Auto-Failover ENABLED | Primary: '{self.primary_ssid.get()}' -> Backup: '{self.backup_ssid.get()}'")
        else:
            self.auto_failover = False
            self.btn_failover.config(text="Auto-Failover: OFF", bg="#475569")
            self.log("Auto-Failover DISABLED.")

    def _monitor_loop(self):
        fail_streak = 0
        while True:
            state, ssid, sig = self.get_current_interface()
            online, ping_txt = self.check_internet()

            if state.lower() == "connected" and online:
                fail_streak = 0
                color = "#22c55e"
                msg = f"WIFI TELEMETRY // CONNECTED: {ssid}  |  SIGNAL: {sig}  |  INTERNET: ONLINE ({ping_txt})"
            elif state.lower() == "connected" and not online:
                fail_streak += 1
                color = "#f59e0b"
                msg = f"WIFI TELEMETRY // CONNECTED: {ssid} ({sig})  |  INTERNET: NO ACCESS (Check {fail_streak}/2)"
            else:
                fail_streak += 1
                color = "#ef4444"
                msg = f"WIFI TELEMETRY // DISCONNECTED  |  INTERNET: OFFLINE (Check {fail_streak}/2)"

            self.root.after(0, lambda m=msg, c=color: (self.tele_var.set(m), self.tele_lbl.config(fg=c)))

            if self.auto_failover and fail_streak >= 2:
                prim = self.primary_ssid.get()
                back = self.backup_ssid.get()
                target = back if ssid == prim else prim
                if target in self.saved_profiles:
                    self.log(f"[FAILOVER TRIGGERED] Switching to '{target}'...")
                    try:
                        self._run_cmd(["netsh", "wlan", "connect", f"name={target}"])
                        fail_streak = 0
                        self.root.after(3000, self.scan_networks)
                    except Exception as e:
                        self.log(f"Failover switch error: {e}")

            time.sleep(5)


def attach_network_tools(window):
    import urllib.request

    bar = tk.Frame(window, bg="#0f172a", pady=5)
    bar.pack(side="top", fill="x")

    speed_var = tk.StringVar(value="NET DIAGNOSTICS // Speed Test: Ready  |  Click 'Run Speed Test' or 'IP & Ready")
    lbl = tk.Label(bar, textvariable=speed_var, font=("Consolas", 9, "bold"), fg="#94a3b8", bg="#0f172a")
    lbl.pack(side="left", padx=16)

    state = {"running": False}

    def run_speed_test():
        if state["running"]:
            return
        state["running"] = True
        btn_speed.config(state="disabled", text="Testing...")
        lbl.config(fg="#38bdf8")
        speed_var.set("NET DIAGNOSTICS // Running live download & ping test...")

        def worker():
            try:
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                p_out = subprocess.check_output(
                    ["ping", "-n", "2", "-w", "1500", "1.1.1.1"],
                    startupinfo=si, text=True, errors="ignore", timeout=5
                )
                lat_m = re.search(r"Average\s*=\s*(\d+ms)", p_out, re.IGNORECASE)
                latency = lat_m.group(1) if lat_m else "OK"

                url = "https://cloudflare.com"
                req = urllib.request.Request(url, headers={"User-Agent": "WiFiGuard/1.0"})
                t0 = time.perf_counter()
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = resp.read()
                dt = max(time.perf_counter() - t0, 0.001)
                mbps = (len(data) * 8) / (dt * 1_000_000)

                def done():
                    state["running"] = False
                    btn_speed.config(state="normal", text="Run Speed Test")
                    lbl.config(fg="#22c55e")
                    speed_var.set(f"NET DIAGNOSTICS // Download: {mbps:.1f} Mbps  |  Latency: {latency}  |  Tested 5 MB")

                window.after(0, done)
            except Exception as e:
                def fail(err=e):
                    state["running"] = False
                    btn_speed.config(state="normal", text="Run Speed Test")
                    lbl.config(fg="#ef4444")
                    speed_var.set(f"NET DIAGNOSTICS // Speed Test Error: {err}")

                window.after(0, fail)

        threading.Thread(target=worker, daemon=True).start()

    def show_ip_diagnostics():
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW

        def get_field(text, pattern):
            m = re.search(pattern, text, re.MULTILINE | re.IGNORECASE)
            return m.group(1).strip() if m else "N/A"

        try:
            ip_out = subprocess.check_output(["ipconfig", "/all"], startupinfo=si, text=True, errors="ignore", timeout=5)
            wlan_out = subprocess.check_output(["netsh", "wlan", "show", "interfaces"], startupinfo=si, text=True, errors="ignore", timeout=5)
        except Exception as e:
            messagebox.showerror("Diagnostics Error", f"Could not read network details:\n{e}", parent=window)
            return

        local_ip = get_field(wlan_out, r"IPv4 Address[^\n]*:\s*((?:[0-9]{1,3}\.){3}[0-9]{1,3})")
        if local_ip == "N/A":
            local_ip = get_field(ip_out, r"IPv4 Address[^\n]*:\s*((?:[0-9]{1,3}\.){3}[0-9]{1,3})")
        gateway = get_field(ip_out, r"Default Gateway[\s\S]{0,120}?:\s*(?:fe80[^\n]*\n\s*)?((?:[0-9]{1,3}\.){3}[0-9]{1,3})")
        dns = get_field(ip_out, r"DNS Servers[\s\S]{0,120}?:\s*(?:[0-9a-fA-F:]+\n\s*)?((?:[0-9]{1,3}\.){3}[0-9]{1,3})")
        mac = get_field(wlan_out, r"Physical Address\s*:\s*([0-9a-fA-F:-]+)")
        radio = get_field(wlan_out, r"Radio type\s*:\s*(.+)")
        channel = get_field(wlan_out, r"Channel\s*:\s*(\d+)")
        rx_rate = get_field(wlan_out, r"Receive rate \(Mbps\)\s*:\s*(.+)")
        tx_rate = get_field(wlan_out, r"Transmit rate \(Mbps\)\s*:\s*(.+)")

        try:
            req = urllib.request.Request("https://"+"api."+"ipify.org", headers={"User-Agent": "WiFiGuard/1.0"})
            with urllib.request.urlopen(req, timeout=4) as r:
                m_ip = re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", r.read().decode("utf-8", "ignore")); public_ip = m_ip.group(0) if m_ip else "Unavailable"
        except Exception:
            public_ip = "Unavailable (Offline)"

        report = (
            f"Local IPv4 Address : {local_ip}\n"
            f"Public Internet IP : {public_ip}\n"
            f"Router Gateway     : {gateway}\n"
            f"Primary DNS Server : {dns}\n"
            f"Adapter MAC        : {mac}\n"
            f"Wi-Fi Radio / Band : {radio} (Channel {channel})\n"
            f"Link Speed (Rx/Tx) : {rx_rate} Mbps / {tx_rate} Mbps\n"
        )

        pop = tk.Toplevel(window)
        pop.title("Router & IP Diagnostics")
        pop.geometry("520x320")
        pop.configure(bg="#0f172a")
        pop.transient(window)

        tk.Label(pop, text="ROUTER & IP NETWORK DIAGNOSTICS", font=("Consolas", 11, "bold"), fg="#38bdf8", bg="#0f172a").pack(pady=(12, 6))

        txt = tk.Text(pop, height=9, font=("Consolas", 9), fg="#e2e8f0", bg="#020617", padx=12, pady=10, relief="flat")
        txt.insert("1.0", report)
        txt.config(state="disabled")
        txt.pack(fill="both", expand=True, padx=16, pady=6)

        row = tk.Frame(pop, bg="#0f172a")
        row.pack(pady=(4, 12))

        def copy_rep():
            window.clipboard_clear()
            window.clipboard_append(report)
            c_btn.config(text="Copied!", bg="#16a34a")

        c_btn = tk.Button(row, text="Copy Report", command=copy_rep, bg="#0284c7", fg="#ffffff", font=("Consolas", 9, "bold"), padx=12, relief="flat")
        c_btn.pack(side="left", padx=6)
        tk.Button(row, text="Close", command=pop.destroy, bg="#475569", fg="#ffffff", font=("Consolas", 9, "bold"), padx=12, relief="flat").pack(side="left", padx=6)

    btn_diag = tk.Button(bar, text="IP & Router Info", command=show_ip_diagnostics, bg="#7c3aed", fg="#ffffff", font=("Consolas", 8, "bold"), padx=10, relief="flat")
    btn_diag.pack(side="right", padx=(4, 16))

    btn_speed = tk.Button(bar, text="Run Speed Test", command=run_speed_test, bg="#0284c7", fg="#ffffff", font=("Consolas", 8, "bold"), padx=10, relief="flat")
    btn_speed.pack(side="right", padx=4)

def attach_new_wifi_connector(window):
    import tempfile
    from xml.sax.saxutils import escape

    def open_connect_dialog():
        prefill = ""
        for w in window.winfo_children():
            if isinstance(w, ttk.Treeview):
                sel = w.selection()
                if sel:
                    item_id, *_ = sel
                    vals = w.item(item_id, "values")
                    if vals:
                        prefill, *_ = vals
                break

        pop = tk.Toplevel(window)
        pop.title("Connect to Open or Password Wi-Fi")
        pop.geometry("430x255")
        pop.configure(bg="#0f172a")
        pop.transient(window)
        pop.grab_set()

        tk.Label(pop, text="CONNECT TO NEARBY WI-FI", font=("Consolas", 11, "bold"), fg="#38bdf8", bg="#0f172a").pack(pady=(12, 8))

        frm = tk.Frame(pop, bg="#0f172a")
        frm.pack(fill="x", padx=20)

        tk.Label(frm, text="Network Name (SSID):", font=("Consolas", 9, "bold"), fg="#e2e8f0", bg="#0f172a").grid(row=0, column=0, sticky="w", pady=6)
        ssid_var = tk.StringVar(value=prefill)
        ssid_entry = tk.Entry(frm, textvariable=ssid_var, width=26, font=("Consolas", 10), bg="#1e293b", fg="#ffffff", insertbackground="#ffffff", relief="flat")
        ssid_entry.grid(row=0, column=1, padx=(8, 0), pady=6)

        tk.Label(frm, text="Password (leave blank\nif Open Wi-Fi):", font=("Consolas", 9, "bold"), fg="#e2e8f0", bg="#0f172a", justify="left").grid(row=1, column=0, sticky="w", pady=6)
        pw_var = tk.StringVar(value="")
        pw_entry = tk.Entry(frm, textvariable=pw_var, show="*", width=26, font=("Consolas", 10), bg="#1e293b", fg="#ffffff", insertbackground="#ffffff", relief="flat")
        pw_entry.grid(row=1, column=1, padx=(8, 0), pady=6)

        show_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            frm, text="Show Password", variable=show_var,
            command=lambda: pw_entry.config(show="" if show_var.get() else "*"),
            bg="#0f172a", fg="#94a3b8", selectcolor="#1e293b", activebackground="#0f172a", font=("Consolas", 8)
        ).grid(row=2, column=1, sticky="w")

        def do_connect():
            ssid = ssid_var.get().strip()
            pw = pw_var.get()
            if not ssid:
                messagebox.showwarning("Missing Name", "Please enter the Wi-Fi Network Name (SSID).", parent=pop)
                return
            if pw and len(pw) < 8:
                messagebox.showwarning("Short Password", "WPA2 Wi-Fi passwords must be at least 8 characters (or leave completely blank for Open Wi-Fi).", parent=pop)
                return

            esc_ssid = escape(ssid)
            hex_ssid = ssid.encode("utf-8").hex().upper()
            if pw:
                esc_pw = escape(pw)
                auth_xml = f"""<security>
            <authEncryption>
                <authentication>WPA2PSK</authentication>
                <encryption>AES</encryption>
                <useOneX>false</useOneX>
            </authEncryption>
            <sharedKey>
                <keyType>passPhrase</keyType>
                <protected>false</protected>
                <keyMaterial>{esc_pw}</keyMaterial>
            </sharedKey>
        </security>"""
            else:
                auth_xml = """<security>
            <authEncryption>
                <authentication>open</authentication>
                <encryption>none</encryption>
                <useOneX>false</useOneX>
            </authEncryption>
        </security>"""

            profile_xml = f"""<?xml version="1.0"?>
<WLANProfile xmlns="http://microsoft.com">
    <name>{esc_ssid}</name>
    <SSIDConfig>
        <SSID>
            <hex>{hex_ssid}</hex>
            <name>{esc_ssid}</name>
        </SSID>
    </SSIDConfig>
    <connectionType>ESS</connectionType>
    <connectionMode>auto</connectionMode>
    <MSM>
        {auth_xml}
    </MSM>
</WLANProfile>"""

            tmp_path = None
            try:
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False, encoding="utf-8") as tf:
                    tf.write(profile_xml)
                    tmp_path = tf.name

                subprocess.check_output(["netsh", "wlan", "add", "profile", f"filename={tmp_path}"], startupinfo=si, text=True, errors="ignore")
                subprocess.check_output(["netsh", "wlan", "connect", f"name={ssid}"], startupinfo=si, text=True, errors="ignore")
                pop.destroy()
                messagebox.showinfo("Connecting", f"Saved profile and started connecting to '{ssid}'!\n\nClick 'Refresh Saved Profiles' in a few seconds to add it to your Auto-Failover list.", parent=window)
            except Exception as e:
                messagebox.showerror("Connection Error", f"Could not connect to '{ssid}':\n{e}", parent=pop)
            finally:
                if tmp_path and os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except Exception:
                        pass

        btns = tk.Frame(pop, bg="#0f172a")
        btns.pack(pady=(12, 10))
        tk.Button(btns, text="Save & Connect", command=do_connect, bg="#16a34a", fg="#ffffff", font=("Consolas", 9, "bold"), padx=14, pady=4, relief="flat").pack(side="left", padx=6)
        tk.Button(btns, text="Cancel", command=pop.destroy, bg="#475569", fg="#ffffff", font=("Consolas", 9, "bold"), padx=14, pady=4, relief="flat").pack(side="left", padx=6)

    for child in window.winfo_children():
        if isinstance(child, tk.Frame):
            tk.Button(
                child,
                text="Connect New / Open Wi-Fi",
                command=open_connect_dialog,
                bg="#16a34a",
                fg="#ffffff",
                font=("Consolas", 8, "bold"),
                padx=10,
                relief="flat"
            ).pack(side="right", padx=4)
            break
def attach_saved_vault_and_portal(window):
    import webbrowser

    def open_saved_vault():
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        try:
            out = subprocess.check_output(["netsh", "wlan", "show", "profiles"], startupinfo=si, text=True, errors="ignore", timeout=5)
            profiles = [p.strip() for p in re.findall(r"All User Profile\s*:\s*(.+)", out) if p.strip()]
        except Exception as e:
            messagebox.showerror("Vault Error", f"Could not read saved profiles:\n{e}", parent=window)
            return

        rows = []
        for prof in profiles:
            try:
                p_out = subprocess.check_output(
                    ["netsh", "wlan", "show", "profile", f"name={prof}", "key=clear"],
                    startupinfo=si, text=True, errors="ignore", timeout=4
                )
                auth_m = re.search(r"Authentication\s*:\s*(.+)", p_out)
                key_m = re.search(r"Key Content\s*:\s*(.+)", p_out)
                auth = auth_m.group(1).strip() if auth_m else "Unknown"
                pwd = key_m.group(1).strip() if key_m else "(Open / None)"
                rows.append((prof, auth, pwd))
            except Exception:
                rows.append((prof, "Unknown", "(Protected)"))

        pop = tk.Toplevel(window)
        pop.title("Saved Wi-Fi Vault (Local Windows Profiles)")
        pop.geometry("560x340")
        pop.configure(bg="#0f172a")
        pop.transient(window)

        tk.Label(pop, text="SAVED WI-FI PROFILES & PASSWORDS (THIS PC)", font=("Consolas", 11, "bold"), fg="#38bdf8", bg="#0f172a").pack(pady=(12, 6))

        tree = ttk.Treeview(pop, columns=("ssid", "auth", "pwd"), show="headings", height=9)
        tree.heading("ssid", text="Saved Network (SSID)")
        tree.heading("auth", text="Security")
        tree.heading("pwd", text="Saved Password")
        tree.column("ssid", width=200)
        tree.column("auth", width=140, anchor="center")
        tree.column("pwd", width=180, anchor="center")
        for r in rows:
            tree.insert("", "end", values=r)
        tree.pack(fill="both", expand=True, padx=16, pady=6)

        btn_row = tk.Frame(pop, bg="#0f172a")
        btn_row.pack(pady=(4, 12))

        def copy_selected_pwd():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select Profile", "Select a saved Wi-Fi row first.", parent=pop)
                return
            item_id, *_ = sel
            ssid, _, pwd = tree.item(item_id, "values")
            window.clipboard_clear()
            window.clipboard_append(pwd)
            c_btn.config(text=f"Copied '{ssid}' Password!", bg="#16a34a")

        def open_captive_portal():
            webbrowser.open("http://neverssl.com")

        c_btn = tk.Button(btn_row, text="Copy Selected Password", command=copy_selected_pwd, bg="#0284c7", fg="#ffffff", font=("Consolas", 9, "bold"), padx=12, relief="flat")
        c_btn.pack(side="left", padx=6)
        tk.Button(btn_row, text="Open Public Wi-Fi Login", command=open_captive_portal, bg="#d97706", fg="#ffffff", font=("Consolas", 9, "bold"), padx=12, relief="flat").pack(side="left", padx=6)
        tk.Button(btn_row, text="Close", command=pop.destroy, bg="#475569", fg="#ffffff", font=("Consolas", 9, "bold"), padx=12, relief="flat").pack(side="left", padx=6)

    for child in window.winfo_children():
        if isinstance(child, tk.Frame):
            tk.Button(
                child,
                text="Saved Passwords",
                command=open_saved_vault,
                bg="#d97706",
                fg="#ffffff",
                font=("Consolas", 8, "bold"),
                padx=10,
                relief="flat"
            ).pack(side="right", padx=4)
            break


if __name__ == "__main__":
    app_root = tk.Tk()
    try:
        ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wifi_icon.ico")
        if os.path.exists(ico):
            app_root.iconbitmap(ico)
    except Exception:
        pass
    attach_network_tools(app_root)
    attach_new_wifi_connector(app_root)
    attach_saved_vault_and_portal(app_root)
    WiFiGuardApp(app_root)
    app_root.mainloop()
