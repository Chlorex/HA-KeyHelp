"""Constants for KeyHelp."""

import socket

DOMAIN = "keyhelp"
CONF_INTERVAL = "scan_interval"
DEFAULT_INTERVAL = 5
CONF_IP_VERSION = "ip_version"
DEFAULT_IP_VERSION = "auto"
IP_FAMILIES = {"auto": socket.AF_UNSPEC, "ipv4": socket.AF_INET, "ipv6": socket.AF_INET6}
PLATFORMS = ["sensor", "binary_sensor"]
