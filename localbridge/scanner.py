"""
Port scanner and auto-discovery module for LocalBridge.
Automatically detects running local development servers.
"""

import socket
import threading
from typing import Dict, List, Optional, Tuple

from .config import ConfigManager, RouteConfig


# Common development server signatures
SERVICE_SIGNATURES = {
    3000: "Node.js/Express/React",
    3001: "Node.js Dev Server",
    4000: "React Native/GraphQL",
    5000: "Flask/PHP Dev",
    5173: "Vite Dev Server",
    5174: "Vite Dev Server (Alt)",
    8000: "Django/FastAPI/Go",
    8080: "Tomcat/Node.js/Go",
    8443: "HTTPS Dev Server",
    9000: "PHP-FPM/Portainer",
    9090: "Prometheus/Proxy",
    4173: "Vite Preview",
    3002: "Next.js Dev",
    4200: "Angular Dev",
    7070: "Rust/Go Dev",
}


class PortScanner:
    """Scans local ports to discover running development servers."""

    def __init__(self, config: ConfigManager):
        self.config = config
        self._scan_results: Dict[int, Dict] = {}
        self._scan_lock = threading.Lock()

    def scan_port(self, port: int, host: str = "127.0.0.1",
                  timeout: float = 0.5) -> Optional[Dict]:
        """Check if a specific port is open and identify the service."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))

            if result == 0:
                # Try to identify the service
                service_info = self._identify_service(host, port, timeout)
                sock.close()
                return {
                    "port": port,
                    "host": host,
                    "open": True,
                    "service": service_info.get("service", "Unknown"),
                    "title": service_info.get("title", ""),
                    "protocol": "http",
                }
            sock.close()
        except (socket.error, OSError):
            pass
        return None

    def _identify_service(self, host: str, port: int,
                          timeout: float = 1.0) -> Dict:
        """Try to identify the service running on a port."""
        result = {"service": SERVICE_SIGNATURES.get(port, "Unknown"), "title": ""}

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            sock.connect((host, port))

            # Try HTTP request
            request = (
                f"GET / HTTP/1.1\r\n"
                f"Host: {host}:{port}\r\n"
                f"Connection: close\r\n"
                f"User-Agent: LocalBridge/1.0\r\n\r\n"
            )
            sock.sendall(request.encode())

            response = b""
            try:
                while True:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    response += chunk
                    if len(response) > 8192:
                        break
            except socket.timeout:
                pass

            sock.close()

            if response:
                response_str = response.decode("utf-8", errors="replace")

                # Extract server header
                for line in response_str.split("\r\n"):
                    if line.lower().startswith("server:"):
                        server = line.split(":", 1)[1].strip()
                        result["service"] = server
                        break

                # Extract title from HTML
                if "<title>" in response_str.lower():
                    start = response_str.lower().find("<title>") + 7
                    end = response_str.lower().find("</title>", start)
                    if end > start:
                        result["title"] = response_str[start:end].strip()

        except (socket.error, OSError):
            pass

        return result

    def scan_ports(self, ports: Optional[List[int]] = None,
                   host: str = "127.0.0.1") -> Dict[int, Dict]:
        """Scan multiple ports concurrently."""
        if ports is None:
            ports = self.config.config.get("discover_ports", list(SERVICE_SIGNATURES.keys()))

        results = {}
        threads = []

        def scan_single(port: int):
            result = self.scan_port(port, host)
            if result:
                with self._scan_lock:
                    results[port] = result

        for port in ports:
            t = threading.Thread(target=scan_single, args=(port,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join(timeout=2.0)

        with self._scan_lock:
            self._scan_results.update(results)

        return results

    def auto_discover_routes(self) -> List[RouteConfig]:
        """Auto-discover running services and suggest routes."""
        ports = self.config.config.get("discover_ports", list(SERVICE_SIGNATURES.keys()))
        results = self.scan_ports(ports)

        new_routes = []
        for port, info in sorted(results.items()):
            subdomain = self._suggest_subdomain(info)
            if subdomain and not self.config.get_route(subdomain):
                route = self.config.add_route(
                    subdomain=subdomain,
                    port=port,
                    host=info["host"],
                    protocol=info.get("protocol", "http"),
                    description=info.get("service", ""),
                )
                new_routes.append(route)

        return new_routes

    def _suggest_subdomain(self, service_info: Dict) -> str:
        """Suggest a subdomain based on service information."""
        port = service_info.get("port", 0)
        service = service_info.get("service", "").lower()
        title = service_info.get("title", "").lower()

        # Check title for app name hints
        if title:
            # Clean up the title
            clean_title = title.split(" - ")[0].split(" | ")[0].split(":")[0]
            clean_title = clean_title.strip().lower().replace(" ", "-")
            clean_title = "".join(c for c in clean_title if c.isalnum() or c == "-")
            if clean_title and len(clean_title) <= 30:
                return clean_title

        # Check service name
        if "vite" in service:
            return "vite-app"
        if "next" in service:
            return "next-app"
        if "react" in service:
            return "react-app"
        if "vue" in service:
            return "vue-app"
        if "angular" in service:
            return "angular-app"
        if "django" in service:
            return "django"
        if "flask" in service:
            return "flask"
        if "fastapi" in service:
            return "fastapi"
        if "express" in service:
            return "express"
        if "node" in service:
            return "node-app"
        if "go" in service:
            return "go-app"
        if "rust" in service:
            return "rust-app"
        if "webpack" in service:
            return "webpack-dev"

        # Default: use port number
        return f"port-{port}"

    def get_scan_results(self) -> Dict[int, Dict]:
        """Get the latest scan results."""
        with self._scan_lock:
            return dict(self._scan_results)
