"""
This module contains the NetworkScanner class for detecting cameras.
"""

import socket
import subprocess
import platform
import urllib.request
import urllib.error
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional, List, Tuple
from .camera import CameraDevice
from .config import CAMERA_PORTS, DEFAULT_CREDENTIALS, BRAND_SIGNATURES, SecurityStatus

class NetworkScanner:
    """Manages network scanning and camera detection."""

    def __init__(self, callback=None):
        self.callback = callback
        self.stop_flag = False

    def log(self, message: str):
        """Sends a log message to the callback if it exists."""
        if self.callback:
            self.callback(message)

    @staticmethod
    def get_local_network() -> str:
        """Automatically detects the local network base IP."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.settimeout(1)
                s.connect(("8.8.8.8", 80))
                local_ip = s.getsockname()[0]
            return ".".join(local_ip.split(".")[:-1])
        except (socket.error, socket.timeout):
            return "192.168.1"

    @staticmethod
    def ping(ip: str) -> bool:
        """Checks if an IP address is responsive."""
        system = platform.system().lower()
        if system == "windows":
            command = ["ping", "-n", "1", "-w", "1000", ip]
        else:
            command = ["ping", "-c", "1", "-W", "1", ip]
        try:
            return subprocess.run(
                command, capture_output=True, timeout=2, check=False
            ).returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def scan_port(self, ip: str, port: int, timeout: float = 0.5) -> bool:
        """Checks if a port is open on a given IP."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(timeout)
                return sock.connect_ex((ip, port)) == 0
        except socket.error:
            return False

    def detect_brand(self, ip: str, port: int) -> str:
        """Identifies camera brand via HTTP fingerprinting."""
        for protocol in ["http", "https"]:
            try:
                url = f"{protocol}://{ip}:{port}/"
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=3) as response:
                    content = response.read().decode("utf-8", errors="ignore").lower()
                    headers = str(response.headers).lower()
                    combined = content + headers

                    for brand, signatures in BRAND_SIGNATURES.items():
                        if any(sig in combined for sig in signatures):
                            return brand
            except (urllib.error.URLError, socket.timeout):
                continue
        return "generic"

    def test_stream(self, ip: str, port: int, creds: Optional[Tuple[str, str]] = None) -> Tuple[bool, str, bool]:
        """Tests for an accessible video stream."""
        paths = ["/video", "/stream", "/live", "/mjpg/video.mjpg",
                 "/cgi-bin/mjpg/video.cgi", "/axis-cgi/mjpg/video.cgi"]

        for path in paths:
            for protocol in ["http", "https"]:
                url = f"{protocol}://{ip}:{port}{path}"
                try:
                    req = urllib.request.Request(url)
                    if creds:
                        auth = base64.b64encode(f"{creds[0]}:{creds[1]}".encode()).decode()
                        req.add_header("Authorization", f"Basic {auth}")

                    with urllib.request.urlopen(req, timeout=3) as response:
                        if response.status == 200:
                            return (True, url, False)
                except urllib.error.HTTPError as e:
                    if e.code == 401:
                        return (False, url, True)
                except (urllib.error.URLError, socket.timeout):
                    continue
        return (False, "", False)

    def test_credentials(self, ip: str, port: int, brand: str) -> Optional[Tuple[str, str, str]]:
        """Tests default credentials for a camera."""
        creds_to_test = DEFAULT_CREDENTIALS.get(brand, []) + DEFAULT_CREDENTIALS["generic"]

        for username, password in creds_to_test:
            accessible, url, _ = self.test_stream(ip, port, (username, password))
            if accessible:
                return (username, password, url)
        return None

    def _check_host_activity(self, ip: str) -> bool:
        """Pings an IP and logs if it's active."""
        if not self.ping(ip):
            return False
        self.log(f"[+] Active host: {ip}")
        return True

    def _scan_host_ports(self, ip: str) -> List[int]:
        """Scans for open camera ports on a host."""
        open_ports = []
        for port in CAMERA_PORTS:
            if self.stop_flag:
                break
            if self.scan_port(ip, port):
                self.log(f"    Port {port} is open")
                open_ports.append(port)
        return open_ports

    def _detect_camera_brand(self, ip: str, open_ports: List[int]) -> str:
        """Detects the camera brand based on open ports."""
        brand = "generic"
        for port in [80, 8080, 443, 8443]:
            if port in open_ports:
                detected_brand = self.detect_brand(ip, port)
                if detected_brand != "generic":
                    brand = detected_brand
                    break
        self.log(f"    Detected brand: {brand}")
        return brand

    def _check_anonymous_stream(self, camera: CameraDevice) -> bool:
        """Checks for streams accessible without authentication."""
        for port in camera.open_ports:
            if self.stop_flag:
                return False
            accessible, url, requires_auth = self.test_stream(camera.ip, port)
            if accessible:
                camera.stream_url = url
                camera.requires_auth = False
                camera.status = SecurityStatus.VULNERABLE
                camera.details = "⚠️ Stream accessible without authentication!"
                self.log(f"    🔓 VULNERABLE: Stream is accessible without a password!")
                return True
            elif requires_auth and camera.requires_auth is not False:
                camera.requires_auth = True
        return False

    def _check_default_credentials(self, camera: CameraDevice) -> bool:
        """Checks for default credentials if auth is required."""
        if not camera.requires_auth:
            return False

        for port in camera.open_ports:
            if self.stop_flag:
                return False
            result = self.test_credentials(camera.ip, port, camera.brand)
            if result:
                camera.credentials_found = (result[0], result[1])
                camera.stream_url = result[2]
                camera.status = SecurityStatus.VULNERABLE
                camera.details = f"⚠️ Default credentials: {result[0]}:{result[1]}"
                self.log(f"    🔓 VULNERABLE: Default credentials found!")
                return True
        return False

    def scan_ip(self, ip: str) -> Optional[CameraDevice]:
        """Performs a full scan of a single IP address."""
        if self.stop_flag or not self._check_host_activity(ip):
            return None

        open_ports = self._scan_host_ports(ip)
        if not open_ports:
            return None

        camera = CameraDevice(ip=ip, open_ports=open_ports)
        camera.brand = self._detect_camera_brand(ip, open_ports)

        protocol = "https" if 443 in open_ports or 8443 in open_ports else "http"
        camera.web_interface = f"{protocol}://{ip}:{open_ports[0]}/"

        if self._check_anonymous_stream(camera):
            return camera

        if self._check_default_credentials(camera):
            return camera

        camera.status = SecurityStatus.SECURE
        camera.details = "✅ Authentication required, no default credentials found."
        self.log(f"    ✅ Secure")
        return camera

    def scan_network(self, targets: List[str]) -> List[CameraDevice]:
        """Scans a list of target IPs."""
        self.stop_flag = False
        cameras = []

        self.log(f"\n{'='*50}")
        self.log(f"Scanning {len(targets)} target(s)")
        self.log(f"{'='*50}\n")

        with ThreadPoolExecutor(max_workers=50) as executor:
            future_to_ip = {executor.submit(self.scan_ip, ip): ip for ip in targets}

            for future in as_completed(future_to_ip):
                if self.stop_flag:
                    break
                result = future.result()
                if result:
                    cameras.append(result)
        return cameras

    def stop(self):
        """Stops the current scan."""
        self.stop_flag = True
