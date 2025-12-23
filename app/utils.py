"""
Utility functions for the Network Camera Scanner.
"""

import ipaddress
from typing import List

def parse_targets(target_str: str) -> List[str]:
    """
    Parses a target string into a list of individual IP addresses.

    Supports:
    - Single IP: "192.168.1.1"
    - CIDR notation: "192.168.1.0/24"
    - IP range: "192.168.1.1-192.168.1.10"
    - Short-hand range: "192.168.1.1-10"

    Returns:
        A list of IP addresses as strings.

    Raises:
        ValueError: If the target string format is invalid.
    """
    targets = []
    try:
        # Handle CIDR notation
        if "/" in target_str:
            network = ipaddress.ip_network(target_str, strict=False)
            targets = [str(ip) for ip in network.hosts()]
        # Handle ranges
        elif "-" in target_str:
            parts = target_str.split('-')
            start_ip_str = parts[0]
            end_ip_str = parts[1]

            start_ip = ipaddress.ip_address(start_ip_str)

            # Handle shorthand range like 192.168.1.1-10
            if '.' not in end_ip_str:
                end_ip_int = int(end_ip_str)
                base_ip_parts = start_ip_str.split('.')
                end_ip_str = f"{base_ip_parts[0]}.{base_ip_parts[1]}.{base_ip_parts[2]}.{end_ip_int}"

            end_ip = ipaddress.ip_address(end_ip_str)

            if start_ip.version != end_ip.version:
                raise ValueError("Start and end IPs must be of the same version.")

            current_ip_int = int(start_ip)
            end_ip_int = int(end_ip)

            while current_ip_int <= end_ip_int:
                targets.append(str(ipaddress.ip_address(current_ip_int)))
                current_ip_int += 1
        # Handle single IP
        else:
            ip = ipaddress.ip_address(target_str)
            targets.append(str(ip))

    except ValueError as e:
        raise ValueError(f"Invalid target format: {target_str}. {e}") from e

    return targets
