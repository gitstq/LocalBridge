"""
CLI interface for LocalBridge.
Provides command-line argument parsing and subcommand handling.
"""

import argparse
import json
import os
import sys
import signal
import threading
import time
from typing import List, Optional

from . import __version__
from .config import ConfigManager
from .dns import DNSServer
from .proxy import HTTPProxy
from .scanner import PortScanner
from .tui import TUIDashboard


class LocalBridge:
    """Main LocalBridge application class."""

    def __init__(self, config_path: Optional[str] = None):
        self.config = ConfigManager(config_path)
        self.dns_server = DNSServer(self.config)
        self.http_proxy = HTTPProxy(self.config)
        self.scanner = PortScanner(self.config)
        self._tui: Optional[TUIDashboard] = None
        self._shutdown_event = threading.Event()

    def start(self, dns: bool = True, http: bool = True, dashboard: bool = True,
              discover: bool = False) -> None:
        """Start LocalBridge services."""
        print(f"""
╔══════════════════════════════════════════════╗
║        🌉 LocalBridge v{__version__}              ║
║  Local Development Domain Routing Engine    ║
╚══════════════════════════════════════════════╝
""")

        # Auto-discover if enabled
        if discover or self.config.config.get("auto_discover", False):
            print("[DISCOVER] Scanning for running development servers...")
            new_routes = self.scanner.auto_discover_routes()
            if new_routes:
                print(f"[DISCOVER] Found {len(new_routes)} new service(s):")
                for route in new_routes:
                    print(f"  → {route.full_domain} -> {route.target_url}")
            else:
                print("[DISCOVER] No new services found")

        # Start DNS server
        if dns:
            self.dns_server.start()

        # Start HTTP proxy
        if http:
            self.http_proxy.start()

        # Show routes
        routes = self.config.get_all_routes()
        if routes:
            print(f"\n🛤️  Active Routes ({len(routes)}):")
            for route in routes:
                print(f"  {route.full_domain} → {route.target_url}")
        else:
            print("\n⚠️  No routes configured. Use 'localbridge add <subdomain> <port>' to add routes.")

        if dashboard:
            print("\n🌐 Dashboard: http://localhost:{}".format(
                self.config.config.get("http_port", 80)))
            print("   Press Ctrl+C to stop.\n")

        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # Wait for shutdown
        try:
            self._shutdown_event.wait()
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def stop(self) -> None:
        """Stop all LocalBridge services."""
        print("\n🛑 Shutting down LocalBridge...")
        self.dns_server.stop()
        self.http_proxy.stop()
        if self._tui:
            self._tui.stop()
        print("✅ LocalBridge stopped.")

    def _signal_handler(self, signum: int, frame) -> None:
        """Handle shutdown signals."""
        self._shutdown_event.set()

    def add_route(self, subdomain: str, port: int, host: str = "127.0.0.1",
                  protocol: str = "http", description: str = "") -> None:
        """Add a new route."""
        route = self.config.add_route(subdomain, port, host, protocol, description)
        print(f"✅ Route added: {route.full_domain} -> {route.target_url}")

    def remove_route(self, subdomain: str) -> None:
        """Remove a route."""
        if self.config.remove_route(subdomain):
            print(f"✅ Route removed: {subdomain}.localhost")
        else:
            print(f"❌ Route not found: {subdomain}.localhost")

    def list_routes(self) -> None:
        """List all configured routes."""
        routes = self.config.get_all_routes()
        if not routes:
            print("No routes configured.")
            return

        print(f"\n🛤️  Routes ({len(routes)}):\n")
        print(f"  {'Subdomain':<20} {'Domain':<30} {'Target':<30} {'Protocol':<10}")
        print(f"  {'─' * 20} {'─' * 30} {'─' * 30} {'─' * 10}")
        for route in routes:
            print(f"  {route.subdomain:<20} {route.full_domain:<30} "
                  f"{route.target_url:<30} {route.protocol.upper():<10}")
            if route.description:
                print(f"  {'':>20} 💡 {route.description}")

    def discover(self) -> None:
        """Discover running development servers."""
        print("🔍 Scanning for running development servers...\n")
        results = self.scanner.scan_ports()

        if not results:
            print("No running services found on common development ports.")
            return

        print(f"  {'Port':>6}  {'Status':<8}  {'Service':<30}  {'Title'}")
        print(f"  {'─' * 6}  {'─' * 8}  {'─' * 30}  {'─' * 20}")
        for port, info in sorted(results.items()):
            print(f"  {port:>6}  {'OPEN':<8}  {info['service']:<30}  {info.get('title', '')}")

        # Auto-add routes
        print("\nAuto-adding discovered services as routes...")
        new_routes = self.scanner.auto_discover_routes()
        if new_routes:
            print(f"\n✅ Added {len(new_routes)} new route(s):")
            for route in new_routes:
                print(f"  → {route.full_domain} -> {route.target_url}")
        else:
            print("All discovered services already have routes configured.")

    def stats(self) -> None:
        """Show statistics."""
        stats = self.config.get_stats_summary()
        print(f"\n📊 LocalBridge Statistics\n")
        print(f"  Total Requests:  {stats['total_requests']}")
        print(f"  Total Traffic:   {_format_bytes(stats['total_bytes'])}")
        print(f"  Total Errors:    {stats['total_errors']}")
        print(f"  Active Routes:   {len(stats['routes'])}")

        if stats['routes']:
            print(f"\n  Per-Route Breakdown:")
            for route_stat in stats['routes']:
                s = route_stat['stats']
                avg = s['total_time'] / s['request_count'] * 1000 if s['request_count'] > 0 else 0
                print(f"    {route_stat['full_domain']:<30} "
                      f"Reqs: {s['request_count']:>5}  "
                      f"Errors: {s['error_count']:>3}  "
                      f"Avg: {avg:.0f}ms")

    def dashboard(self) -> None:
        """Launch the TUI dashboard."""
        self._tui = TUIDashboard(self.config, self.dns_server, self.http_proxy, self.scanner)
        self._tui.start()

    def export_logs(self, output: str = "localbridge-logs.json") -> None:
        """Export request logs to a JSON file."""
        logs = self.http_proxy.get_request_logs(limit=10000)
        with open(output, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)
        print(f"✅ Exported {len(logs)} log entries to {output}")

    def save_config(self, path: Optional[str] = None) -> None:
        """Save current configuration."""
        self.config.save_config(path)


def _format_bytes(size: int) -> str:
    """Format bytes to human-readable string."""
    for unit in ("B", "KB", "MB", "GB"):
        if abs(size) < 1024:
            return f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}TB"


def create_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="localbridge",
        description="🌉 LocalBridge - Lightweight Local Development Domain Intelligent Routing Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  localbridge start                    Start LocalBridge with DNS + HTTP proxy
  localbridge start --no-dns           Start HTTP proxy only (no DNS)
  localbridge start --discover         Start with auto-discovery
  localbridge add myapp 3000           Add route: myapp.localhost -> 127.0.0.1:3000
  localbridge add api 8080 --https     Add HTTPS route: api.localhost -> 127.0.0.1:8080
  localbridge remove myapp             Remove route for myapp.localhost
  localbridge list                     List all configured routes
  localbridge discover                 Scan and auto-add running services
  localbridge stats                    Show traffic statistics
  localbridge dashboard                Launch interactive TUI dashboard
  localbridge export                   Export logs to JSON
  localbridge save                     Save current config to .localbridge.json
        """,
    )

    parser.add_argument("-v", "--version", action="version", version=f"LocalBridge v{__version__}")
    parser.add_argument("-c", "--config", type=str, default=None,
                        help="Path to configuration file")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Start command
    start_parser = subparsers.add_parser("start", help="Start LocalBridge services")
    start_parser.add_argument("--no-dns", action="store_true", help="Disable DNS proxy")
    start_parser.add_argument("--no-http", action="store_true", help="Disable HTTP proxy")
    start_parser.add_argument("--no-dashboard", action="store_true", help="Disable web dashboard")
    start_parser.add_argument("--discover", action="store_true", help="Auto-discover services on start")
    start_parser.add_argument("--http-port", type=int, default=None, help="HTTP proxy port (default: 80)")
    start_parser.add_argument("--dns-port", type=int, default=None, help="DNS proxy port (default: 53)")

    # Add command
    add_parser = subparsers.add_parser("add", help="Add a new route")
    add_parser.add_argument("subdomain", type=str, help="Subdomain name (e.g., 'myapp')")
    add_parser.add_argument("port", type=int, help="Target port number")
    add_parser.add_argument("--host", type=str, default="127.0.0.1", help="Target host (default: 127.0.0.1)")
    add_parser.add_argument("--protocol", "-p", type=str, default="http",
                            choices=["http", "https"], help="Protocol (default: http)")
    add_parser.add_argument("--description", "-d", type=str, default="", help="Route description")

    # Remove command
    remove_parser = subparsers.add_parser("remove", help="Remove a route")
    remove_parser.add_argument("subdomain", type=str, help="Subdomain to remove")

    # List command
    subparsers.add_parser("list", help="List all configured routes")

    # Discover command
    subparsers.add_parser("discover", help="Discover running development servers")

    # Stats command
    subparsers.add_parser("stats", help="Show traffic statistics")

    # Dashboard command
    subparsers.add_parser("dashboard", help="Launch interactive TUI dashboard")

    # Export command
    export_parser = subparsers.add_parser("export", help="Export request logs")
    export_parser.add_argument("-o", "--output", type=str, default="localbridge-logs.json",
                               help="Output file path")

    # Save command
    save_parser = subparsers.add_parser("save", help="Save current configuration")
    save_parser.add_argument("-o", "--output", type=str, default=None, help="Output file path")

    return parser


def main() -> None:
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    bridge = LocalBridge(config_path=args.config)

    if args.command == "start":
        if args.http_port:
            bridge.config.config["http_port"] = args.http_port
        if args.dns_port:
            bridge.config.config["port"] = args.dns_port
        bridge.start(
            dns=not args.no_dns,
            http=not args.no_http,
            dashboard=not args.no_dashboard,
            discover=args.discover,
        )
    elif args.command == "add":
        bridge.add_route(
            subdomain=args.subdomain,
            port=args.port,
            host=args.host,
            protocol=args.protocol,
            description=args.description,
        )
    elif args.command == "remove":
        bridge.remove_route(args.subdomain)
    elif args.command == "list":
        bridge.list_routes()
    elif args.command == "discover":
        bridge.discover()
    elif args.command == "stats":
        bridge.stats()
    elif args.command == "dashboard":
        bridge.dashboard()
    elif args.command == "export":
        bridge.export_logs(args.output)
    elif args.command == "save":
        bridge.save_config(args.output)


if __name__ == "__main__":
    main()
