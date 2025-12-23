"""
Configuration variables for the Network Camera Scanner.
"""

from enum import Enum

class SecurityStatus(Enum):
    """Represents the security status of a camera."""
    SECURE = "secure"
    VULNERABLE = "vulnerable"
    UNKNOWN = "unknown"

CAMERA_PORTS = [80, 443, 554, 8080, 8443, 8554, 37777, 34567, 9000]

DEFAULT_CREDENTIALS = {
    "hikvision": [("admin", "12345"), ("admin", "admin"), ("admin", "")],
    "dahua": [("admin", "admin"), ("admin", ""), ("888888", "888888")],
    "axis": [("root", "pass"), ("root", "root"), ("admin", "admin")],
    "foscam": [("admin", ""), ("admin", "admin")],
    "tp-link": [("admin", "admin"), ("admin", "")],
    "generic": [("admin", "admin"), ("admin", ""), ("admin", "12345"),
                ("admin", "password"), ("root", "root"), ("user", "user")]
}

BRAND_SIGNATURES = {
    "hikvision": ["hikvision", "dvr", "hikbtain"],
    "dahua": ["dahua", "dh-", "dhcp"],
    "axis": ["axis", "vapix"],
    "foscam": ["foscam", "ipcam"],
    "tp-link": ["tp-link", "tplink"],
    "reolink": ["reolink"],
    "amcrest": ["amcrest"],
    "uniview": ["uniview"],
}
