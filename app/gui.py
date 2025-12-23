"""
This module contains the CameraScannerGUI class for the Tkinter UI.
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import threading
import webbrowser
from .scanner import NetworkScanner
from .config import SecurityStatus
from .utils import parse_targets

class CameraScannerGUI:
    """The main GUI for the Network Camera Scanner."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🔍 Network Camera Scanner")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)

        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.scanner = NetworkScanner(callback=self.log_message)
        self.cameras = []
        self.scan_thread = None
        self.is_scanning = False

        self.setup_ui()
        self.center_window()

    def center_window(self):
        """Centers the main window on the screen."""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"+{x}+{y}")

    def setup_ui(self):
        """Initializes the user interface components."""
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Scan configuration section
        config_frame = ttk.LabelFrame(main_frame, text="Scan Configuration", padding=10)
        config_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(config_frame, text="Target(s):").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.target_var = tk.StringVar(value=self.scanner.get_local_network() + ".1-254")
        self.target_entry = ttk.Entry(config_frame, textvariable=self.target_var, width=40)
        self.target_entry.grid(row=0, column=1, padx=5, sticky=tk.EW)
        config_frame.grid_columnconfigure(1, weight=1)

        btn_frame = ttk.Frame(config_frame)
        btn_frame.grid(row=0, column=2, padx=10)

        self.scan_btn = ttk.Button(btn_frame, text="▶ Start Scan", command=self.start_scan)
        self.scan_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = ttk.Button(btn_frame, text="⏹ Stop", command=self.stop_scan, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        # Results section
        paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        left_frame = ttk.LabelFrame(paned, text="Detected Cameras", padding=5)
        paned.add(left_frame, weight=1)

        columns = ("IP", "Brand", "Ports", "Status")
        self.tree = ttk.Treeview(left_frame, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.column("IP", width=120)
        self.tree.column("Brand", width=80)
        self.tree.column("Ports", width=100)
        self.tree.column("Status", width=100)

        scrollbar = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<<TreeviewSelect>>", self.on_camera_select)
        self.tree.bind("<Double-1>", self.on_camera_double_click)

        right_frame = ttk.LabelFrame(paned, text="Details", padding=10)
        paned.add(right_frame, weight=1)

        self.details_text = scrolledtext.ScrolledText(right_frame, wrap=tk.WORD, height=10)
        self.details_text.pack(fill=tk.BOTH, expand=True)

        action_frame = ttk.Frame(right_frame)
        action_frame.pack(fill=tk.X, pady=10)

        self.open_web_btn = ttk.Button(action_frame, text="🌐 Web Interface", command=self.open_web_interface, state=tk.DISABLED)
        self.open_web_btn.pack(side=tk.LEFT, padx=5)

        self.open_stream_btn = ttk.Button(action_frame, text="📹 View Stream", command=self.open_stream, state=tk.DISABLED)
        self.open_stream_btn.pack(side=tk.LEFT, padx=5)

        # Log section
        log_frame = ttk.LabelFrame(main_frame, text="Log", padding=5)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=8, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)

        export_btn = ttk.Button(log_frame, text="💾 Export Results", command=self.export_results)
        export_btn.pack(pady=5)

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W).pack(fill=tk.X, pady=(5, 0))

        self.progress = ttk.Progressbar(main_frame, mode="indeterminate")
        self.progress.pack(fill=tk.X, pady=(5, 0))

    def log_message(self, message: str):
        """Logs a message to the GUI in a thread-safe way."""
        def update():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        self.root.after(0, update)

    def start_scan(self):
        """Starts the network scan."""
        if self.is_scanning:
            return

        target_str = self.target_var.get()
        if not target_str:
            messagebox.showerror("Error", "Please enter a target IP, range, or CIDR.")
            return

        try:
            targets = parse_targets(target_str)
            if not targets:
                raise ValueError("No valid targets found.")
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid target format: {e}")
            return

        self.is_scanning = True
        self.cameras = []
        self.tree.delete(*self.tree.get_children())

        self.scan_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.progress.start()
        self.status_var.set("Scanning...")

        def scan():
            self.cameras = self.scanner.scan_network(targets)
            self.root.after(0, self.on_scan_complete)

        self.scan_thread = threading.Thread(target=scan, daemon=True)
        self.scan_thread.start()

    def stop_scan(self):
        """Stops the current scan."""
        if not self.is_scanning:
            return
        self.scanner.stop()
        self.on_scan_complete(stopped=True)

    def on_scan_complete(self, stopped=False):
        """Handles the completion of a scan."""
        self.is_scanning = False
        self.progress.stop()
        self.scan_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)

        for cam in self.cameras:
            status = "🔓 Vulnerable" if cam.status == SecurityStatus.VULNERABLE else "✅ Secure"
            self.tree.insert("", tk.END, values=(
                cam.ip,
                cam.brand.capitalize(),
                ", ".join(map(str, cam.open_ports)),
                status
            ))

        vulnerable = sum(1 for c in self.cameras if c.status == SecurityStatus.VULNERABLE)
        status_msg = "Scan stopped." if stopped else f"Scan complete: {len(self.cameras)} camera(s) found, {vulnerable} vulnerable."
        self.status_var.set(status_msg)
        self.log_message(f"\n{'='*50}")
        self.log_message(status_msg.upper())
        self.log_message(f"{'='*50}")


    def on_camera_select(self, event):
        """Displays details for the selected camera."""
        selection = self.tree.selection()
        if not selection:
            return

        item = self.tree.item(selection[0])
        ip = item["values"][0]
        camera = next((c for c in self.cameras if c.ip == ip), None)

        if camera:
            self.open_web_btn.config(state=tk.NORMAL)
            self.open_stream_btn.config(state=tk.NORMAL if camera.stream_url else tk.DISABLED)

            details = f"""
╔══════════════════════════════════════╗
║  CAMERA INFORMATION
╚══════════════════════════════════════╝

📍 IP Address:    {camera.ip}
🏭 Brand:        {camera.brand.capitalize()}
🔌 Open Ports: {', '.join(map(str, camera.open_ports))}

🌐 Web Interface: {camera.web_interface}
📹 Stream URL:   {camera.stream_url or 'Not available'}

🔐 SECURITY STATUS:
{camera.details}
"""
            if camera.credentials_found:
                details += f"""
⚠️ CREDENTIALS FOUND:
   User: {camera.credentials_found[0]}
   Password: {camera.credentials_found[1]}
"""
            self.details_text.delete("1.0", tk.END)
            self.details_text.insert("1.0", details)

    def on_camera_double_click(self, event):
        """Opens the web interface on double-click."""
        self.open_web_interface()

    def get_selected_camera(self):
        """Returns the camera object for the current selection."""
        selection = self.tree.selection()
        if not selection:
            return None
        item = self.tree.item(selection[0])
        ip = item["values"][0]
        return next((c for c in self.cameras if c.ip == ip), None)

    def open_web_interface(self):
        """Opens the camera's web interface in a browser."""
        camera = self.get_selected_camera()
        if camera and camera.web_interface:
            webbrowser.open(camera.web_interface)

    def open_stream(self):
        """Opens the camera's video stream in a browser."""
        camera = self.get_selected_camera()
        if camera and camera.stream_url:
            webbrowser.open(camera.stream_url)

    def export_results(self):
        """Exports the scan results to a text file."""
        if not self.cameras:
            messagebox.showinfo("Info", "No results to export.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write("SCAN REPORT - NETWORK CAMERAS\n")
                f.write("=" * 50 + "\n\n")

                for cam in self.cameras:
                    f.write(f"IP: {cam.ip}\n")
                    f.write(f"Brand: {cam.brand}\n")
                    f.write(f"Ports: {cam.open_ports}\n")
                    f.write(f"Status: {cam.status.value}\n")
                    f.write(f"Details: {cam.details}\n")
                    if cam.credentials_found:
                        f.write(f"Credentials: {cam.credentials_found}\n")
                    f.write("-" * 30 + "\n")
            messagebox.showinfo("Success", f"Results exported to:\n{file_path}")

    def run(self):
        """Starts the GUI main loop."""
        self.root.mainloop()
