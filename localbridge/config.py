"""
Configuration management module for LocalBridge.
Handles loading, validation, and management of routing rules.
"""

import json
import os
import re
from typing import Dict, List, Optional, Any


DEFAULT_CONFIG = {
    "port": 53,
    "http_port": 80,
    "https_port": 443,
    "tld": "localhost",
    "routes": [],
    "auto_discover": True,
    "discover_ports": [3000, 3001, 4000, 5000, 5173, 5174, 8000, 8080, 8443, 9000, 9090],
    "log_requests": True,
    "log_file": None,
    "request_recording": False,
    "recording_dir": None,
    "stats_enabled": True,
    "max_stats_entries": 10000,
}


class RouteConfig:
    """Represents a single routing rule."""

    def __init__(self, subdomain: str, port: int, host: str = "127.0.0.1",
                 protocol: str = "http", description: str = ""):
        self.subdomain = subdomain.lower().strip(".")
        self.port = port
        self.host = host
        self.protocol = protocol.lower()
        self.description = description
        self.request_count = 0
        self.total_bytes = 0
        self.total_time = 0.0
        self.error_count = 0

    @property
    def full_domain(self) -> str:
        return f"{self.subdomain}.localhost"

    @property
    def target_url(self) -> str:
        return f"{self.protocol}://{self.host}:{self.port}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "subdomain": self.subdomain,
            "port": self.port,
            "host": self.host,
            "protocol": self.protocol,
            "description": self.description,
            "full_domain": self.full_domain,
            "target_url": self.target_url,
            "stats": {
                "request_count": self.request_count,
                "total_bytes": self.total_bytes,
                "total_time": round(self.total_time, 3),
                "error_count": self.error_count,
            }
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RouteConfig":
        return cls(
            subdomain=data.get("subdomain", ""),
            port=data.get("port", 3000),
            host=data.get("host", "127.0.0.1"),
            protocol=data.get("protocol", "http"),
            description=data.get("description", ""),
        )

    def __repr__(self) -> str:
        return f"RouteConfig({self.full_domain} -> {self.target_url})"


class ConfigManager:
    """Manages LocalBridge configuration."""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path
        self.config: Dict[str, Any] = dict(DEFAULT_CONFIG)
        self.routes: Dict[str, RouteConfig] = {}
        self._load_config()

    def _load_config(self) -> None:
        """Load configuration from file if it exists."""
        if self.config_path and os.path.exists(self.config_path):
            self._load_from_file(self.config_path)
        else:
            self._load_project_config()

    def _load_from_file(self, path: str) -> None:
        """Load configuration from a specific file path."""
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read().strip()

            if content.endswith(".json") or path.endswith(".json"):
                data = json.loads(content)
            else:
                data = self._parse_yaml_like(content)

            self._merge_config(data)
        except (json.JSONDecodeError, IOError, OSError) as e:
            print(f"[WARN] Failed to load config from {path}: {e}")

    def _load_project_config(self) -> None:
        """Search for project-level config files."""
        config_names = [".localbridge.json", ".localbridge.yml", ".localbridge.yaml"]
        for name in config_names:
            path = os.path.join(os.getcwd(), name)
            if os.path.exists(path):
                self._load_from_file(path)
                break

    def _parse_yaml_like(self, content: str) -> Dict[str, Any]:
        """Parse a YAML-like configuration format (simplified)."""
        result: Dict[str, Any] = {}
        current_routes: List[Dict[str, Any]] = []
        in_routes = False
        current_route: Dict[str, Any] = {}

        for line in content.split("\n"):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue

            if stripped == "routes:":
                in_routes = True
                continue

            if in_routes:
                if stripped.startswith("- "):
                    if current_route:
                        current_routes.append(current_route)
                    route_str = stripped[2:]
                    parts = [p.strip() for p in route_str.split(",")]
                    route: Dict[str, Any] = {}
                    for part in parts:
                        if ":" in part:
                            k, v = part.split(":", 1)
                            route[k.strip()] = v.strip().strip("\"'")
                    if "subdomain" in route and "port" in route:
                        current_route = route
                    else:
                        current_route = {}
                elif stripped.startswith("  ") and ":" in stripped:
                    if current_route is None:
                        current_route = {}
                    k, v = stripped.split(":", 1)
                    key = k.strip()
                    val = v.strip().strip("\"'")
                    if key == "port":
                        current_route[key] = int(val)
                    elif key == "subdomain":
                        current_route[key] = val
                    elif key == "host":
                        current_route[key] = val
                    elif key == "protocol":
                        current_route[key] = val
                    elif key == "description":
                        current_route[key] = val
            else:
                if ":" in stripped:
                    k, v = stripped.split(":", 1)
                    key = k.strip()
                    val = v.strip().strip("\"'")
                    if val.lower() in ("true", "yes"):
                        result[key] = True
                    elif val.lower() in ("false", "no"):
                        result[key] = False
                    elif val.isdigit():
                        result[key] = int(val)
                    elif key in ("discover_ports", "routes"):
                        pass
                    else:
                        result[key] = val

        if current_route:
            current_routes.append(current_route)

        if current_routes:
            result["routes"] = current_routes

        return result

    def _merge_config(self, data: Dict[str, Any]) -> None:
        """Merge loaded config data with defaults."""
        for key, value in data.items():
            if key == "routes" and isinstance(value, list):
                for route_data in value:
                    if isinstance(route_data, dict):
                        route = RouteConfig.from_dict(route_data)
                        self.routes[route.subdomain] = route
            elif key in self.config:
                self.config[key] = value

    def add_route(self, subdomain: str, port: int, host: str = "127.0.0.1",
                  protocol: str = "http", description: str = "") -> RouteConfig:
        """Add a new routing rule."""
        route = RouteConfig(subdomain, port, host, protocol, description)
        self.routes[subdomain] = route
        return route

    def remove_route(self, subdomain: str) -> bool:
        """Remove a routing rule by subdomain."""
        if subdomain in self.routes:
            del self.routes[subdomain]
            return True
        return False

    def get_route(self, subdomain: str) -> Optional[RouteConfig]:
        """Get a routing rule by subdomain."""
        return self.routes.get(subdomain)

    def find_route_by_domain(self, domain: str) -> Optional[RouteConfig]:
        """Find a route matching the given domain."""
        tld = self.config.get("tld", "localhost")
        if domain.endswith(f".{tld}"):
            subdomain = domain[: -(len(tld) + 1)]
            return self.routes.get(subdomain)
        return None

    def get_all_routes(self) -> List[RouteConfig]:
        """Get all routing rules."""
        return list(self.routes.values())

    def save_config(self, path: Optional[str] = None) -> None:
        """Save current configuration to a JSON file."""
        save_path = path or self.config_path or ".localbridge.json"
        data = {
            "port": self.config["port"],
            "http_port": self.config["http_port"],
            "tld": self.config["tld"],
            "auto_discover": self.config["auto_discover"],
            "discover_ports": self.config["discover_ports"],
            "log_requests": self.config["log_requests"],
            "stats_enabled": self.config["stats_enabled"],
            "routes": [
                {
                    "subdomain": r.subdomain,
                    "port": r.port,
                    "host": r.host,
                    "protocol": r.protocol,
                    "description": r.description,
                }
                for r in self.routes.values()
            ],
        }
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"[INFO] Config saved to {save_path}")

    def get_stats_summary(self) -> Dict[str, Any]:
        """Get summary statistics for all routes."""
        total_requests = 0
        total_bytes = 0
        total_errors = 0
        route_stats = []

        for route in self.routes.values():
            total_requests += route.request_count
            total_bytes += route.total_bytes
            total_errors += route.error_count
            route_stats.append(route.to_dict())

        return {
            "total_requests": total_requests,
            "total_bytes": total_bytes,
            "total_errors": total_errors,
            "routes": route_stats,
        }
