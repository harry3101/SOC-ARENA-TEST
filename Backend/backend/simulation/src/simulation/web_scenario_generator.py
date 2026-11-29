"""
web_scenario_generator.py - Generates chronologically ordered telemetry for SOC-WEB-001
(Web Application Command Injection).
Aligns with `scenarios/SOC-WEB-001/evidence_selectors.json` and Apache/Linux process lineage.
"""

from __future__ import annotations
import random
from typing import Dict, Any, List


class WebScenarioGenerator:
    """Builds realistic Apache web access and Linux process telemetry for SOC-WEB-001."""

    def __init__(
        self,
        host: str = "WEB-SRV-01",
        username: str = "www-data",
        host_ip: str = "10.20.1.15",
        seed: int = 42,
    ):
        self.host = host
        self.username = username
        self.host_ip = host_ip
        self.seed = seed
        self.rng = random.Random(seed)

    def get_events(self) -> List[Dict[str, Any]]:
        """Return chronological event sequence with single-match evidence for Q001 & Q002."""
        client_ip = "172.17.0.1"
        client_port = 51200 + self.rng.randint(100, 900)
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:159.0) Gecko/20100101 Firefox/159.0"

        return [
            # 1. Apache daemon initialized by systemd (PID 1)
            {
                "event_type": "process_creation",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "process_name": "apache2",
                "process_id": 1102,
                "parent_process_name": "systemd",
                "parent_process_id": 1,
                "command_line": "/usr/sbin/apache2 -k start",
                "message": f"Process apache2 (PID 1102) started by systemd (PID 1) on {self.host}",
                "time_offset_seconds": 0,
                "extra_data": {
                    "cwd": "/var/www/html",
                },
            },
            # 2. Initial root redirect
            {
                "event_type": "web_access",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET / HTTP/1.1" 302 479 "-" "{ua}"',
                "time_offset_seconds": 6,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/",
                    "http_status": 302,
                    "bytes_out": 479,
                    "user_agent": ua,
                },
            },
            # 3. Login page request
            {
                "event_type": "web_access",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET /login.php HTTP/1.1" 200 1049 "-" "{ua}"',
                "time_offset_seconds": 7,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/login.php",
                    "http_status": 200,
                    "bytes_out": 1049,
                    "user_agent": ua,
                },
            },
            # 4. CSS asset request
            {
                "event_type": "web_access",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET /dvwa/css/login.css HTTP/1.1" 200 741 "http://localhost/login.php" "{ua}"',
                "time_offset_seconds": 8,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/dvwa/css/login.css",
                    "http_status": 200,
                    "bytes_out": 741,
                    "user_agent": ua,
                },
            },
            # 4a. Login page JavaScript asset request
            {
                "event_type": "web_access",
                "severity": "info",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET /dvwa/js/dvwaPage.js HTTP/1.1" 200 1284 "http://localhost/login.php" "{ua}"',
                "time_offset_seconds": 9,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/dvwa/js/dvwaPage.js",
                    "http_status": 200,
                    "bytes_out": 1284,
                    "user_agent": ua,
                },
            },
            # 4b. Login page logo image asset request
            {
                "event_type": "web_access",
                "severity": "info",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET /dvwa/images/login_logo.png HTTP/1.1" 200 4120 "http://localhost/login.php" "{ua}"',
                "time_offset_seconds": 10,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/dvwa/images/login_logo.png",
                    "http_status": 200,
                    "bytes_out": 4120,
                    "user_agent": ua,
                },
            },
            # 5. User authentication session event (uses web_auth so Q001 POST selector remains unique)
            {
                "event_type": "web_auth",
                "severity": "low",
                "host": self.host,
                "username": "admin",
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f"Web session authenticated for user admin from {client_ip} on /login.php",
                "time_offset_seconds": 18,
                "extra_data": {
                    "src_ip": client_ip,
                    "uri_path": "/login.php",
                    "auth_result": "success",
                    "http_status": 302,
                },
            },
            # 6. Index page navigation
            {
                "event_type": "web_access",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET /index.php HTTP/1.1" 200 3036 "http://localhost/login.php" "{ua}"',
                "time_offset_seconds": 168,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/index.php",
                    "http_status": 200,
                    "bytes_out": 3036,
                    "user_agent": ua,
                },
            },
            # 6a. Benign documentation/about page request
            {
                "event_type": "web_access",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET /about.php HTTP/1.1" 200 2180 "http://localhost/index.php" "{ua}"',
                "time_offset_seconds": 175,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/about.php",
                    "http_status": 200,
                    "bytes_out": 2180,
                    "user_agent": ua,
                },
            },
            # 7. Command execution diagnostic page view
            {
                "event_type": "web_access",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET /vulnerabilities/exec/ HTTP/1.1" 200 1716 "http://localhost/index.php" "{ua}"',
                "time_offset_seconds": 187,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/vulnerabilities/exec/",
                    "http_status": 200,
                    "bytes_out": 1716,
                    "user_agent": ua,
                },
            },
            # 8. Q001 Evidence: HTTP POST form request (ONLY web_access + POST)
            {
                "event_type": "web_access",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "parent_process_name": "systemd",
                "parent_process_id": 1,
                "message": (
                    f'{client_ip} - - "POST /vulnerabilities/exec/ HTTP/1.1" 200 1907 '
                    f'"http://localhost/vulnerabilities/exec/" "{ua}"'
                ),
                "time_offset_seconds": 194,
                "extra_data": {
                    "src_ip": client_ip,
                    "source_port": client_port,
                    "method": "POST",
                    "uri_path": "/vulnerabilities/exec/",
                    "http_status": 200,
                    "bytes_out": 1907,
                    "user_agent": ua,
                    "content_type": "application/x-www-form-urlencoded",
                    "content_length": 34,
                },
            },
            # 9. Q002 Evidence: Child process spawned directly by apache2
            {
                "event_type": "process_creation",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "process_name": "whoami",
                "process_id": 4218,
                "parent_process_name": "apache2",
                "parent_process_id": 1102,
                "command_line": "whoami",
                "message": (
                    f"Process whoami (PID 4218) spawned by apache2 (PID 1102) "
                    f"under user {self.username} on {self.host}"
                ),
                "time_offset_seconds": 195,
                "extra_data": {
                    "cwd": "/var/www/html/vulnerabilities/exec",
                    "uid": 33,
                    "gid": 33,
                },
            },
            # 10. Correlated ping loopback diagnostic activity from same web action (ICMP uses type/code, no port)
            {
                "event_type": "network_connection",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": self.host_ip,
                "destination_ip": "127.0.0.1",
                "protocol": "ICMP",
                "direction": "outbound",
                "process_name": "apache2",
                "process_id": 1102,
                "message": f"ICMP echo request (type 8, code 0) to 127.0.0.1 from {self.host}",
                "time_offset_seconds": 196,
                "extra_data": {
                    "icmp_type": 8,
                    "icmp_code": 0,
                    "bytes_out": 192,
                },
            },
            # 11. Subsequent normal stylesheet request
            {
                "event_type": "web_access",
                "severity": "info",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET /dvwa/css/main.css HTTP/1.1" 200 1445 "http://localhost/index.php" "{ua}"',
                "time_offset_seconds": 210,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/dvwa/css/main.css",
                    "http_status": 200,
                    "bytes_out": 1445,
                    "user_agent": ua,
                },
            },
            # 11a. Routine favicon static request
            {
                "event_type": "web_access",
                "severity": "info",
                "host": self.host,
                "username": self.username,
                "source_ip": client_ip,
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'{client_ip} - - "GET /favicon.ico HTTP/1.1" 200 1150 "http://localhost/index.php" "{ua}"',
                "time_offset_seconds": 220,
                "extra_data": {
                    "src_ip": client_ip,
                    "method": "GET",
                    "uri_path": "/favicon.ico",
                    "http_status": 200,
                    "bytes_out": 1150,
                    "user_agent": ua,
                },
            },
            # 12. Load balancer healthcheck
            {
                "event_type": "web_access",
                "severity": "info",
                "host": self.host,
                "username": self.username,
                "source_ip": "172.17.0.10",
                "destination_ip": self.host_ip,
                "process_name": "apache2",
                "process_id": 1102,
                "message": f'172.17.0.10 - - "GET /index.php HTTP/1.1" 200 3036 "-" "HAProxy-HealthCheck/1.0"',
                "time_offset_seconds": 230,
                "extra_data": {
                    "src_ip": "172.17.0.10",
                    "method": "GET",
                    "uri_path": "/index.php",
                    "http_status": 200,
                    "bytes_out": 3036,
                    "user_agent": "HAProxy-HealthCheck/1.0",
                },
            },
        ]
