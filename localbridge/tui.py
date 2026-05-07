"""
Terminal UI (TUI) dashboard for LocalBridge.
Provides a real-time interactive dashboard using curses.
"""

import curses
import threading
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .config import ConfigManager
    from .dns import DNSServer
    from .proxy import HTTPProxy
    from .scanner import PortScanner


class TUIDashboard:
    """Interactive terminal UI dashboard for LocalBridge."""

    def __init__(self, config: "ConfigManager", dns_server: "DNSServer" = None,
                 http_proxy: "HTTPProxy" = None, scanner: "PortScanner" = None):
        self.config = config
        self.dns_server = dns_server
        self.http_proxy = http_proxy
        self.scanner = scanner
        self._running = False
        self._refresh_interval = 2
        self._current_tab = 0
        self._tabs = ["Routes", "Logs", "Stats", "Scan"]
        self._log_offset = 0
        self._selected_route = 0

    def start(self) -> None:
        """Start the TUI dashboard."""
        self._running = True
        try:
            curses.wrapper(self._run)
        except KeyboardInterrupt:
            pass
        finally:
            self._running = False

    def stop(self) -> None:
        """Stop the TUI dashboard."""
        self._running = False

    def _run(self, stdscr: curses.window) -> None:
        """Main TUI loop."""
        curses.curs_set(0)
        curses.noecho()
        stdscr.nodelay(True)
        stdscr.timeout(100)

        # Initialize colors
        curses.start_color()
        curses.init_pair(1, curses.COLOR_BLUE, curses.COLOR_BLACK)
        curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
        curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)
        curses.init_pair(4, curses.COLOR_RED, curses.COLOR_BLACK)
        curses.init_pair(5, curses.COLOR_CYAN, curses.COLOR_BLACK)
        curses.init_pair(6, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
        curses.init_pair(7, curses.COLOR_WHITE, curses.COLOR_BLUE)

        while self._running:
            self._draw(stdscr)
            self._handle_input(stdscr)
            time.sleep(0.1)

    def _draw(self, stdscr: curses.window) -> None:
        """Draw the TUI dashboard."""
        stdscr.clear()
        h, w = stdscr.getmaxyx()

        # Header
        title = "  🌉 LocalBridge - Local Development Domain Router"
        stdscr.addstr(0, 0, title[:w - 1], curses.color_pair(7))
        stdscr.addstr(0, len(title), " " * (w - len(title) - 1), curses.color_pair(7))

        # Tab bar
        tab_x = 2
        for i, tab in enumerate(self._tabs):
            if i == self._current_tab:
                stdscr.addstr(1, tab_x, f" {tab} ", curses.color_pair(7))
            else:
                stdscr.addstr(1, tab_x, f" {tab} ")
            tab_x += len(tab) + 3

        # Separator
        stdscr.addstr(2, 0, "─" * w, curses.color_pair(1))

        # Content area
        if self._current_tab == 0:
            self._draw_routes(stdscr, 3, w, h)
        elif self._current_tab == 1:
            self._draw_logs(stdscr, 3, w, h)
        elif self._current_tab == 2:
            self._draw_stats(stdscr, 3, w, h)
        elif self._current_tab == 3:
            self._draw_scan(stdscr, 3, w, h)

        # Footer
        footer = " [Tab] Switch  [R] Refresh  [Q] Quit  [↑↓] Scroll  [A] Add Route  [D] Delete Route"
        stdscr.addstr(h - 1, 0, footer[:w - 1], curses.A_DIM)

        stdscr.refresh()

    def _draw_routes(self, stdscr: curses.window, y: int, w: int, h: int) -> None:
        """Draw the routes tab."""
        routes = self.config.get_all_routes()

        if not routes:
            stdscr.addstr(y + 1, 2, "No routes configured.", curses.color_pair(3))
            stdscr.addstr(y + 3, 2, "Press [A] to add a route, or enable auto-discovery.", curses.A_DIM)
            return

        header = f"  {'Subdomain':<20} {'Domain':<30} {'Target':<30} {'Reqs':>6} {'Errors':>6}"
        stdscr.addstr(y, 0, header[:w - 1], curses.color_pair(5))

        for i, route in enumerate(routes):
            if y + 2 + i >= h - 2:
                break
            color = curses.color_pair(2) if i == self._selected_route else curses.A_NORMAL
            avg_time = (route.total_time / route.request_count) if route.request_count > 0 else 0
            line = (
                f"  {route.subdomain:<20} "
                f"{route.full_domain:<30} "
                f"{route.target_url:<30} "
                f"{route.request_count:>6} "
                f"{route.error_count:>6}"
            )
            stdscr.addstr(y + 1 + i, 0, line[:w - 1], color)

            # Second line with details
            detail = f"    Protocol: {route.protocol.upper()} | Avg: {avg_time:.0f}ms | Traffic: {self._format_bytes(route.total_bytes)}"
            if route.description:
                detail += f" | {route.description}"
            stdscr.addstr(y + 2 + i, 0, detail[:w - 1], curses.A_DIM)

    def _draw_logs(self, stdscr: curses.window, y: int, w: int, h: int) -> None:
        """Draw the logs tab."""
        if not self.http_proxy:
            stdscr.addstr(y + 1, 2, "HTTP proxy not running.", curses.color_pair(3))
            return

        logs = self.http_proxy.get_request_logs(100)
        if not logs:
            stdscr.addstr(y + 1, 2, "No requests logged yet.", curses.color_pair(3))
            return

        header = f"  {'Time':<10} {'Method':<8} {'Status':>6} {'Time':>8} {'Size':>8}  {'URL'}"
        stdscr.addstr(y, 0, header[:w - 1], curses.color_pair(5))

        visible_logs = h - y - 4
        start = max(0, len(logs) - visible_logs - self._log_offset)
        end = min(len(logs), start + visible_logs)

        for i, log in enumerate(logs[start:end]):
            row = y + 1 + i
            if row >= h - 2:
                break

            time_str = log["timestamp"].split("T")[1][:8]
            method = log["method"]
            status = log["status"]
            resp_time = f"{log['response_time'] * 1000:.0f}ms"
            size = self._format_bytes(log["bytes_sent"])
            url = log["url"][:w - 50]

            color = curses.color_pair(2) if status < 400 else curses.color_pair(4)
            line = f"  {time_str:<10} {method:<8} {status:>6} {resp_time:>8} {size:>8}  {url}"
            stdscr.addstr(row, 0, line[:w - 1], color)

    def _draw_stats(self, stdscr: curses.window, y: int, w: int, h: int) -> None:
        """Draw the statistics tab."""
        stats = self.config.get_stats_summary()
        dns_stats = self.dns_server.get_stats() if self.dns_server else {}
        http_stats = self.http_proxy.get_stats() if self.http_proxy else {}

        row = y + 1
        stdscr.addstr(row, 2, "📊 Global Statistics", curses.color_pair(5))
        row += 2

        global_stats = [
            ("Total Requests", str(stats["total_requests"])),
            ("Total Traffic", self._format_bytes(stats["total_bytes"])),
            ("Total Errors", str(stats["total_errors"])),
            ("Active Routes", str(len(stats["routes"]))),
        ]
        for label, value in global_stats:
            stdscr.addstr(row, 4, f"{label:<25} {value}", curses.A_NORMAL)
            row += 1

        row += 1
        stdscr.addstr(row, 2, "🌐 DNS Server", curses.color_pair(5))
        row += 1
        dns_items = [
            ("Status", "Running" if dns_stats.get("running") else "Stopped"),
            ("Queries Handled", str(dns_stats.get("query_count", 0))),
            ("Upstream DNS", dns_stats.get("upstream_dns", "N/A")),
        ]
        for label, value in dns_items:
            stdscr.addstr(row, 4, f"{label:<25} {value}", curses.A_NORMAL)
            row += 1

        row += 1
        stdscr.addstr(row, 2, "🔗 HTTP Proxy", curses.color_pair(5))
        row += 1
        http_items = [
            ("Status", "Running" if http_stats.get("running") else "Stopped"),
            ("Logged Requests", str(http_stats.get("total_logged_requests", 0))),
            ("Recorded Requests", str(http_stats.get("total_recorded_requests", 0))),
        ]
        for label, value in http_items:
            stdscr.addstr(row, 4, f"{label:<25} {value}", curses.A_NORMAL)
            row += 1

        # Per-route stats
        row += 2
        stdscr.addstr(row, 2, "🛤️ Per-Route Statistics", curses.color_pair(5))
        row += 1
        for route_stat in stats["routes"]:
            if row >= h - 2:
                break
            s = route_stat["stats"]
            line = (
                f"  {route_stat['full_domain']:<30} "
                f"Reqs: {s['request_count']:>5}  "
                f"Errors: {s['error_count']:>3}  "
                f"Avg: {s['total_time'] / s['request_count'] * 1000:.0f}ms"
                if s["request_count"] > 0
                else f"  {route_stat['full_domain']:<30} No requests yet"
            )
            stdscr.addstr(row, 0, line[:w - 1], curses.A_NORMAL)
            row += 1

    def _draw_scan(self, stdscr: curses.window, y: int, w: int, h: int) -> None:
        """Draw the port scan tab."""
        if not self.scanner:
            stdscr.addstr(y + 1, 2, "Scanner not available.", curses.color_pair(3))
            return

        stdscr.addstr(y + 1, 2, "Press [R] to scan for running development servers...", curses.color_pair(3))

        results = self.scanner.get_scan_results()
        if not results:
            stdscr.addstr(y + 3, 2, "No scan results yet.", curses.A_DIM)
            return

        header = f"  {'Port':>6}  {'Status':<8}  {'Service':<30}  {'Title'}"
        stdscr.addstr(y + 3, 0, header[:w - 1], curses.color_pair(5))

        row = y + 4
        for port, info in sorted(results.items()):
            if row >= h - 2:
                break
            status = "OPEN" if info["open"] else "CLOSED"
            color = curses.color_pair(2) if info["open"] else curses.A_DIM
            line = f"  {port:>6}  {status:<8}  {info['service']:<30}  {info.get('title', '')[:w - 55]}"
            stdscr.addstr(row, 0, line[:w - 1], color)
            row += 1

    def _handle_input(self, stdscr: curses.window) -> None:
        """Handle keyboard input."""
        try:
            key = stdscr.getch()
        except curses.error:
            return

        if key == ord("q") or key == ord("Q"):
            self._running = False
        elif key == 9:  # Tab
            self._current_tab = (self._current_tab + 1) % len(self._tabs)
            self._log_offset = 0
        elif key == curses.KEY_UP:
            if self._current_tab == 0:
                self._selected_route = max(0, self._selected_route - 1)
            elif self._current_tab == 1:
                self._log_offset = max(0, self._log_offset - 1)
        elif key == curses.KEY_DOWN:
            routes = self.config.get_all_routes()
            if self._current_tab == 0:
                self._selected_route = min(len(routes) - 1, self._selected_route + 1)
            elif self._current_tab == 1:
                self._log_offset += 1
        elif key == ord("r") or key == ord("R"):
            if self._current_tab == 3 and self.scanner:
                self.scanner.scan_ports()
        elif key == curses.KEY_RESIZE:
            pass

    @staticmethod
    def _format_bytes(size: int) -> str:
        """Format bytes to human-readable string."""
        for unit in ("B", "KB", "MB", "GB"):
            if abs(size) < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
