"""Tests for LocalBridge CLI module."""

import unittest
from unittest.mock import patch, MagicMock
import argparse

from localbridge.cli import create_parser, LocalBridge
from localbridge.config import ConfigManager


class TestCLIParser(unittest.TestCase):
    """Tests for CLI argument parser."""

    def test_version(self):
        parser = create_parser()
        with self.assertRaises(SystemExit) as cm:
            parser.parse_args(["--version"])
        self.assertEqual(cm.exception.code, 0)

    def test_start_command(self):
        parser = create_parser()
        args = parser.parse_args(["start"])
        self.assertEqual(args.command, "start")
        self.assertFalse(args.no_dns)
        self.assertFalse(args.no_http)

    def test_start_no_dns(self):
        parser = create_parser()
        args = parser.parse_args(["start", "--no-dns"])
        self.assertTrue(args.no_dns)

    def test_start_with_discover(self):
        parser = create_parser()
        args = parser.parse_args(["start", "--discover"])
        self.assertTrue(args.discover)

    def test_add_command(self):
        parser = create_parser()
        args = parser.parse_args(["add", "myapp", "3000"])
        self.assertEqual(args.command, "add")
        self.assertEqual(args.subdomain, "myapp")
        self.assertEqual(args.port, 3000)
        self.assertEqual(args.protocol, "http")

    def test_add_https(self):
        parser = create_parser()
        args = parser.parse_args(["add", "api", "8080", "--protocol", "https"])
        self.assertEqual(args.protocol, "https")

    def test_remove_command(self):
        parser = create_parser()
        args = parser.parse_args(["remove", "myapp"])
        self.assertEqual(args.command, "remove")
        self.assertEqual(args.subdomain, "myapp")

    def test_list_command(self):
        parser = create_parser()
        args = parser.parse_args(["list"])
        self.assertEqual(args.command, "list")

    def test_discover_command(self):
        parser = create_parser()
        args = parser.parse_args(["discover"])
        self.assertEqual(args.command, "discover")

    def test_stats_command(self):
        parser = create_parser()
        args = parser.parse_args(["stats"])
        self.assertEqual(args.command, "stats")

    def test_dashboard_command(self):
        parser = create_parser()
        args = parser.parse_args(["dashboard"])
        self.assertEqual(args.command, "dashboard")

    def test_export_command(self):
        parser = create_parser()
        args = parser.parse_args(["export", "-o", "output.json"])
        self.assertEqual(args.command, "export")
        self.assertEqual(args.output, "output.json")

    def test_save_command(self):
        parser = create_parser()
        args = parser.parse_args(["save", "-o", "my-config.json"])
        self.assertEqual(args.command, "save")
        self.assertEqual(args.output, "my-config.json")


class TestLocalBridge(unittest.TestCase):
    """Tests for LocalBridge main class."""

    def test_init(self):
        bridge = LocalBridge()
        self.assertIsNotNone(bridge.config)
        self.assertIsNotNone(bridge.dns_server)
        self.assertIsNotNone(bridge.http_proxy)
        self.assertIsNotNone(bridge.scanner)

    def test_add_route(self):
        bridge = LocalBridge()
        bridge.add_route("test", 3000)
        route = bridge.config.get_route("test")
        self.assertIsNotNone(route)
        self.assertEqual(route.port, 3000)

    def test_remove_route(self):
        bridge = LocalBridge()
        bridge.add_route("test", 3000)
        bridge.remove_route("test")
        route = bridge.config.get_route("test")
        self.assertIsNone(route)

    def test_remove_nonexistent(self):
        bridge = LocalBridge()
        bridge.remove_route("nonexistent")  # Should not raise

    def test_list_routes_empty(self):
        bridge = LocalBridge()
        bridge.list_routes()  # Should not raise

    def test_stats(self):
        bridge = LocalBridge()
        bridge.stats()  # Should not raise


if __name__ == "__main__":
    unittest.main()
