"""Tests for LocalBridge configuration module."""

import json
import os
import tempfile
import unittest

from localbridge.config import ConfigManager, RouteConfig


class TestRouteConfig(unittest.TestCase):
    """Tests for RouteConfig class."""

    def test_basic_route(self):
        route = RouteConfig("myapp", 3000)
        self.assertEqual(route.subdomain, "myapp")
        self.assertEqual(route.port, 3000)
        self.assertEqual(route.host, "127.0.0.1")
        self.assertEqual(route.protocol, "http")
        self.assertEqual(route.full_domain, "myapp.localhost")
        self.assertEqual(route.target_url, "http://127.0.0.1:3000")

    def test_https_route(self):
        route = RouteConfig("api", 8080, protocol="https")
        self.assertEqual(route.protocol, "https")
        self.assertEqual(route.target_url, "https://127.0.0.1:8080")

    def test_custom_host(self):
        route = RouteConfig("db", 5432, host="192.168.1.100")
        self.assertEqual(route.host, "192.168.1.100")
        self.assertEqual(route.target_url, "http://192.168.1.100:5432")

    def test_to_dict(self):
        route = RouteConfig("test", 4000, description="Test service")
        d = route.to_dict()
        self.assertEqual(d["subdomain"], "test")
        self.assertEqual(d["port"], 4000)
        self.assertEqual(d["full_domain"], "test.localhost")
        self.assertIn("stats", d)

    def test_from_dict(self):
        data = {"subdomain": "web", "port": 5000, "protocol": "https", "description": "Web app"}
        route = RouteConfig.from_dict(data)
        self.assertEqual(route.subdomain, "web")
        self.assertEqual(route.port, 5000)
        self.assertEqual(route.protocol, "https")

    def test_subdomain_normalization(self):
        route = RouteConfig(".MyApp.", 3000)
        self.assertEqual(route.subdomain, "myapp")

    def test_stats_tracking(self):
        route = RouteConfig("test", 3000)
        route.request_count = 10
        route.total_bytes = 1024
        route.total_time = 0.5
        route.error_count = 1
        d = route.to_dict()
        self.assertEqual(d["stats"]["request_count"], 10)
        self.assertEqual(d["stats"]["total_bytes"], 1024)
        self.assertEqual(d["stats"]["error_count"], 1)


class TestConfigManager(unittest.TestCase):
    """Tests for ConfigManager class."""

    def test_default_config(self):
        config = ConfigManager()
        self.assertEqual(config.config["port"], 53)
        self.assertEqual(config.config["http_port"], 80)
        self.assertEqual(config.config["tld"], "localhost")
        self.assertTrue(config.config["auto_discover"])

    def test_add_route(self):
        config = ConfigManager()
        route = config.add_route("myapp", 3000)
        self.assertIsNotNone(route)
        self.assertEqual(len(config.routes), 1)
        self.assertIn("myapp", config.routes)

    def test_remove_route(self):
        config = ConfigManager()
        config.add_route("myapp", 3000)
        result = config.remove_route("myapp")
        self.assertTrue(result)
        self.assertEqual(len(config.routes), 0)

    def test_remove_nonexistent_route(self):
        config = ConfigManager()
        result = config.remove_route("nonexistent")
        self.assertFalse(result)

    def test_find_route_by_domain(self):
        config = ConfigManager()
        config.add_route("myapp", 3000)
        route = config.find_route_by_domain("myapp.localhost")
        self.assertIsNotNone(route)
        self.assertEqual(route.port, 3000)

    def test_find_route_not_found(self):
        config = ConfigManager()
        route = config.find_route_by_domain("nonexistent.localhost")
        self.assertIsNone(route)

    def test_load_json_config(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({
                "port": 5353,
                "http_port": 8080,
                "routes": [
                    {"subdomain": "api", "port": 8080, "protocol": "https"},
                    {"subdomain": "web", "port": 3000},
                ]
            }, f)
            f.flush()
            config = ConfigManager(config_path=f.name)
            self.assertEqual(config.config["port"], 5353)
            self.assertEqual(config.config["http_port"], 8080)
            self.assertEqual(len(config.routes), 2)
            os.unlink(f.name)

    def test_save_config(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name
        config = ConfigManager()
        config.add_route("test", 3000, description="Test")
        config.save_config(path)
        with open(path) as f:
            data = json.load(f)
        self.assertEqual(len(data["routes"]), 1)
        self.assertEqual(data["routes"][0]["subdomain"], "test")
        os.unlink(path)

    def test_get_all_routes(self):
        config = ConfigManager()
        config.add_route("a", 3000)
        config.add_route("b", 4000)
        routes = config.get_all_routes()
        self.assertEqual(len(routes), 2)

    def test_stats_summary(self):
        config = ConfigManager()
        config.add_route("test", 3000)
        config.routes["test"].request_count = 5
        config.routes["test"].total_bytes = 1024
        stats = config.get_stats_summary()
        self.assertEqual(stats["total_requests"], 5)
        self.assertEqual(stats["total_bytes"], 1024)


if __name__ == "__main__":
    unittest.main()
