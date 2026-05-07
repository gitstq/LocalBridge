"""Tests for LocalBridge scanner module."""

import unittest
from unittest.mock import patch, MagicMock

from localbridge.scanner import PortScanner
from localbridge.config import ConfigManager


class TestPortScanner(unittest.TestCase):
    """Tests for PortScanner class."""

    def test_init(self):
        config = ConfigManager()
        scanner = PortScanner(config)
        self.assertEqual(len(scanner._scan_results), 0)

    def test_suggest_subdomain_from_title(self):
        config = ConfigManager()
        scanner = PortScanner(config)

        info = {"port": 3000, "title": "My React App", "service": "Unknown"}
        subdomain = scanner._suggest_subdomain(info)
        self.assertEqual(subdomain, "my-react-app")

    def test_suggest_subdomain_vite(self):
        config = ConfigManager()
        scanner = PortScanner(config)

        info = {"port": 5173, "title": "", "service": "Vite Dev Server"}
        subdomain = scanner._suggest_subdomain(info)
        self.assertEqual(subdomain, "vite-app")

    def test_suggest_subdomain_next(self):
        config = ConfigManager()
        scanner = PortScanner(config)

        info = {"port": 3000, "title": "", "service": "Next.js Dev"}
        subdomain = scanner._suggest_subdomain(info)
        self.assertEqual(subdomain, "next-app")

    def test_suggest_subdomain_default(self):
        config = ConfigManager()
        scanner = PortScanner(config)

        info = {"port": 9999, "title": "", "service": "Unknown"}
        subdomain = scanner._suggest_subdomain(info)
        self.assertEqual(subdomain, "port-9999")

    def test_suggest_subdomain_django(self):
        config = ConfigManager()
        scanner = PortScanner(config)

        info = {"port": 8000, "title": "", "service": "Django"}
        subdomain = scanner._suggest_subdomain(info)
        self.assertEqual(subdomain, "django")

    def test_suggest_subdomain_fastapi(self):
        config = ConfigManager()
        scanner = PortScanner(config)

        info = {"port": 8000, "title": "", "service": "FastAPI"}
        subdomain = scanner._suggest_subdomain(info)
        self.assertEqual(subdomain, "fastapi")

    def test_get_scan_results_empty(self):
        config = ConfigManager()
        scanner = PortScanner(config)
        results = scanner.get_scan_results()
        self.assertEqual(len(results), 0)


if __name__ == "__main__":
    unittest.main()
