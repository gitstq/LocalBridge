"""
HTTP reverse proxy module for LocalBridge.
Proxies HTTP/HTTPS requests to local development servers based on domain routing.
"""

import http.server
import io
import json
import os
import socket
import socketserver
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from .config import ConfigManager, RouteConfig


class RequestLog:
    """Represents a single request log entry."""

    def __init__(self, method: str, url: str, status: int, response_time: float,
                 bytes_sent: int, subdomain: str = ""):
        self.timestamp = datetime.now().isoformat()
        self.method = method
        self.url = url
        self.status = status
        self.response_time = response_time
        self.bytes_sent = bytes_sent
        self.subdomain = subdomain

    def to_dict(self) -> Dict:
        return {
            "timestamp": self.timestamp,
            "method": self.method,
            "url": self.url,
            "status": self.status,
            "response_time": round(self.response_time, 3),
            "bytes_sent": self.bytes_sent,
            "subdomain": self.subdomain,
        }


class RecordedRequest:
    """Represents a recorded request for replay."""

    def __init__(self, method: str, path: str, headers: Dict[str, str],
                 body: Optional[str], response_status: int, response_body: str,
                 response_headers: Dict[str, str]):
        self.method = method
        self.path = path
        self.headers = headers
        self.body = body
        self.response_status = response_status
        self.response_body = response_body
        self.response_headers = response_headers
        self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict:
        return {
            "timestamp": self.timestamp,
            "method": self.method,
            "path": self.path,
            "headers": self.headers,
            "body": self.body,
            "response": {
                "status": self.response_status,
                "body": self.response_body[:1000],
                "headers": self.response_headers,
            }
        }


class ReverseProxyHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler that proxies to local development servers."""

    config: ConfigManager = None  # type: ignore
    request_logs: List[RequestLog] = []
    recorded_requests: List[RecordedRequest] = []
    max_logs = 1000
    max_recordings = 500
    _lock = threading.Lock()

    def log_message(self, format: str, *args: Any) -> None:  # type: ignore
        """Override default logging to suppress output."""
        pass

    def _get_route(self) -> Optional[RouteConfig]:
        """Determine the target route based on the Host header."""
        host = self.headers.get("Host", "")
        if ":" in host:
            host = host.split(":")[0]

        route = self.config.find_route_by_domain(host)
        if route:
            return route

        # Try without TLD
        tld = self.config.config.get("tld", "localhost")
        if host.endswith(f".{tld}"):
            subdomain = host[: -(len(tld) + 1)]
            return self.config.get_route(subdomain)

        return None

    def _proxy_request(self) -> None:
        """Proxy the request to the target server."""
        route = self._get_route()

        if not route:
            self._send_dashboard()
            return

        # Read request body
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length) if content_length > 0 else None

        # Build target URL
        target_path = self.path
        target_url = f"{route.target_url}{target_path}"

        # Prepare headers
        proxy_headers = {}
        for key, value in self.headers.items():
            if key.lower() not in ("host", "connection", "transfer-encoding"):
                proxy_headers[key] = value
        proxy_headers["Host"] = f"{route.host}:{route.port}"
        proxy_headers["X-Forwarded-For"] = self.client_address[0]
        proxy_headers["X-Forwarded-Proto"] = "http"
        proxy_headers["X-Real-IP"] = self.client_address[0]

        start_time = time.time()
        status_code = 0
        response_bytes = 0
        response_headers_dict = {}
        response_body_str = ""

        try:
            req = urllib.request.Request(target_url, data=body, headers=proxy_headers,
                                         method=self.command)
            try:
                response = urllib.request.urlopen(req, timeout=30)
                status_code = response.status
                response_body = response.read()
                response_bytes = len(response_body)
                response_body_str = response_body.decode("utf-8", errors="replace")

                # Forward response headers
                skip_headers = {"transfer-encoding", "connection", "content-encoding"}
                for key, value in response.getheaders():
                    if key.lower() not in skip_headers:
                        self.send_response(status_code)
                        break
                else:
                    self.send_response(status_code)

                for key, value in response.getheaders():
                    if key.lower() not in skip_headers:
                        self.send_header(key, value)
                        response_headers_dict[key] = value

                self.end_headers()
                self.wfile.write(response_body)

            except urllib.error.HTTPError as e:
                status_code = e.code
                error_body = e.read()
                response_bytes = len(error_body)
                response_body_str = error_body.decode("utf-8", errors="replace")

                self.send_response(status_code)
                for key, value in e.headers.items():
                    if key.lower() not in skip_headers:
                        self.send_header(key, value)
                        response_headers_dict[key] = value
                self.end_headers()
                self.wfile.write(error_body)

            except urllib.error.URLError as e:
                status_code = 502
                error_msg = f"Bad Gateway: Cannot connect to {route.target_url}\n{e.reason}"
                error_bytes = error_msg.encode("utf-8")
                response_bytes = len(error_bytes)
                response_body_str = error_msg

                self.send_response(502)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(error_bytes)
                route.error_count += 1

        except Exception as e:
            status_code = 500
            error_msg = f"Internal Server Error: {e}"
            error_bytes = error_msg.encode("utf-8")
            response_bytes = len(error_bytes)
            response_body_str = error_msg

            self.send_response(500)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(error_bytes)
            route.error_count += 1

        elapsed = time.time() - start_time

        # Update route stats
        route.request_count += 1
        route.total_bytes += response_bytes
        route.total_time += elapsed

        # Log request
        if self.config.config.get("log_requests", True):
            log = RequestLog(
                method=self.command,
                url=target_url,
                status=status_code,
                response_time=elapsed,
                bytes_sent=response_bytes,
                subdomain=route.subdomain,
            )
            with self._lock:
                self.request_logs.append(log)
                if len(self.request_logs) > self.max_logs:
                    self.request_logs = self.request_logs[-self.max_logs:]

        # Record request if enabled
        if self.config.config.get("request_recording", False):
            recorded = RecordedRequest(
                method=self.command,
                path=self.path,
                headers=dict(self.headers),
                body=body.decode("utf-8", errors="replace") if body else None,
                response_status=status_code,
                response_body=response_body_str,
                response_headers=response_headers_dict,
            )
            with self._lock:
                self.recorded_requests.append(recorded)
                if len(self.recorded_requests) > self.max_recordings:
                    self.recorded_requests = self.recorded_requests[-self.max_recordings:]

    def _send_dashboard(self) -> None:
        """Send the LocalBridge dashboard page."""
        routes = self.config.get_all_routes()
        stats = self.config.get_stats_summary()

        with self._lock:
            recent_logs = list(self.request_logs[-20:])

        html = self._build_dashboard_html(routes, stats, recent_logs)

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html.encode("utf-8"))))
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def _build_dashboard_html(self, routes: List[RouteConfig], stats: Dict,
                               recent_logs: List[RequestLog]) -> str:
        """Build the dashboard HTML page."""
        routes_html = ""
        for route in routes:
            avg_time = (route.total_time / route.request_count) if route.request_count > 0 else 0
            routes_html += f"""
            <div class="route-card">
                <div class="route-header">
                    <span class="domain">{route.full_domain}</span>
                    <span class="arrow">→</span>
                    <span class="target">{route.target_url}</span>
                    <span class="badge {route.protocol}">{route.protocol.upper()}</span>
                </div>
                <div class="route-stats">
                    <span>📊 {route.request_count} requests</span>
                    <span>📦 {self._format_bytes(route.total_bytes)}</span>
                    <span>⏱️ {avg_time:.0f}ms avg</span>
                    <span>❌ {route.error_count} errors</span>
                </div>
                {"<div class='route-desc'>" + route.description + "</div>" if route.description else ""}
            </div>"""

        logs_html = ""
        for log in reversed(recent_logs):
            status_color = "#4ade80" if log.status < 400 else "#f87171" if log.status < 500 else "#fbbf24"
            logs_html += f"""
            <tr>
                <td class="time">{log.timestamp.split('T')[1][:8]}</td>
                <td><span class="method">{log.method}</span></td>
                <td class="url">{log.url[:60]}</td>
                <td><span class="status" style="color:{status_color}">{log.status}</span></td>
                <td>{log.response_time * 1000:.0f}ms</td>
                <td>{self._format_bytes(log.bytes_sent)}</td>
            </tr>"""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LocalBridge Dashboard</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, monospace;
               background: #0f172a; color: #e2e8f0; padding: 20px; }}
        .header {{ text-align: center; padding: 30px 0; }}
        .header h1 {{ font-size: 2.5em; background: linear-gradient(135deg, #60a5fa, #a78bfa);
                      -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
        .header p {{ color: #94a3b8; margin-top: 8px; }}
        .stats-bar {{ display: flex; gap: 20px; justify-content: center; margin: 20px 0; flex-wrap: wrap; }}
        .stat-card {{ background: #1e293b; border-radius: 12px; padding: 16px 24px;
                     border: 1px solid #334155; min-width: 150px; text-align: center; }}
        .stat-card .value {{ font-size: 1.8em; font-weight: bold; color: #60a5fa; }}
        .stat-card .label {{ color: #94a3b8; font-size: 0.85em; margin-top: 4px; }}
        .section {{ margin: 30px 0; }}
        .section h2 {{ font-size: 1.3em; margin-bottom: 16px; color: #cbd5e1; }}
        .routes-grid {{ display: grid; gap: 12px; }}
        .route-card {{ background: #1e293b; border-radius: 10px; padding: 16px;
                      border: 1px solid #334155; transition: border-color 0.2s; }}
        .route-card:hover {{ border-color: #60a5fa; }}
        .route-header {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
        .domain {{ font-weight: bold; color: #60a5fa; font-size: 1.1em; }}
        .arrow {{ color: #64748b; }}
        .target {{ color: #94a3b8; }}
        .badge {{ padding: 2px 8px; border-radius: 4px; font-size: 0.75em; font-weight: bold; }}
        .badge.http {{ background: #065f46; color: #6ee7b7; }}
        .badge.https {{ background: #1e3a5f; color: #93c5fd; }}
        .route-stats {{ display: flex; gap: 16px; margin-top: 8px; color: #94a3b8; font-size: 0.85em; }}
        .route-desc {{ color: #64748b; font-size: 0.8em; margin-top: 6px; font-style: italic; }}
        .logs-table {{ width: 100%; border-collapse: collapse; }}
        .logs-table th {{ text-align: left; padding: 10px; color: #94a3b8;
                        border-bottom: 1px solid #334155; font-size: 0.85em; }}
        .logs-table td {{ padding: 8px 10px; border-bottom: 1px solid #1e293b; font-size: 0.85em; }}
        .method {{ background: #334155; padding: 2px 6px; border-radius: 3px; font-size: 0.8em; }}
        .time {{ color: #64748b; }}
        .url {{ color: #cbd5e1; max-width: 300px; overflow: hidden; text-overflow: ellipsis; }}
        .empty {{ text-align: center; color: #64748b; padding: 40px; }}
        .footer {{ text-align: center; color: #475569; margin-top: 40px; padding: 20px;
                  border-top: 1px solid #1e293b; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🌉 LocalBridge</h1>
        <p>Lightweight Local Development Domain Routing Engine</p>
    </div>
    <div class="stats-bar">
        <div class="stat-card">
            <div class="value">{stats['total_requests']}</div>
            <div class="label">Total Requests</div>
        </div>
        <div class="stat-card">
            <div class="value">{len(routes)}</div>
            <div class="label">Active Routes</div>
        </div>
        <div class="stat-card">
            <div class="value">{self._format_bytes(stats['total_bytes'])}</div>
            <div class="label">Total Traffic</div>
        </div>
        <div class="stat-card">
            <div class="value">{stats['total_errors']}</div>
            <div class="label">Errors</div>
        </div>
    </div>
    <div class="section">
        <h2>🛤️ Active Routes</h2>
        <div class="routes-grid">
            {routes_html if routes_html else '<div class="empty">No routes configured. Use <code>localbridge add &lt;subdomain&gt; &lt;port&gt;</code></div>'}
        </div>
    </div>
    <div class="section">
        <h2>📋 Recent Requests</h2>
        {f'<table class="logs-table"><tr><th>Time</th><th>Method</th><th>URL</th><th>Status</th><th>Time</th><th>Size</th></tr>{logs_html}</table>'
         if logs_html else '<div class="empty">No requests yet. Start making requests to your .localhost domains.</div>'}
    </div>
    <div class="footer">
        LocalBridge v1.0.0 · Built with ❤️ by LobsterDev
    </div>
</body>
</html>"""

    @staticmethod
    def _format_bytes(size: int) -> str:
        """Format bytes to human-readable string."""
        for unit in ("B", "KB", "MB", "GB"):
            if abs(size) < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"

    def do_GET(self) -> None:
        self._proxy_request()

    def do_POST(self) -> None:
        self._proxy_request()

    def do_PUT(self) -> None:
        self._proxy_request()

    def do_DELETE(self) -> None:
        self._proxy_request()

    def do_PATCH(self) -> None:
        self._proxy_request()

    def do_HEAD(self) -> None:
        self._proxy_request()

    def do_OPTIONS(self) -> None:
        self._proxy_request()


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    """Threaded HTTP server for handling multiple concurrent requests."""
    daemon_threads = True
    allow_reuse_address = True


class HTTPProxy:
    """HTTP reverse proxy server for LocalBridge."""

    def __init__(self, config: ConfigManager):
        self.config = config
        self._server: Optional[ThreadedHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False

    def start(self) -> None:
        """Start the HTTP proxy server."""
        if self._running:
            return

        ReverseProxyHandler.config = self.config

        port = self.config.config.get("http_port", 80)
        try:
            self._server = ThreadedHTTPServer(("127.0.0.1", port), ReverseProxyHandler)
        except OSError as e:
            # Try alternative port
            alt_port = 8080
            print(f"[HTTP] Port {port} unavailable, trying {alt_port}")
            self._server = ThreadedHTTPServer(("127.0.0.1", alt_port), ReverseProxyHandler)
            port = alt_port

        self._running = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        print(f"[HTTP] HTTP proxy server started on port {port}")
        print(f"[HTTP] Dashboard: http://localhost:{port}")

    def stop(self) -> None:
        """Stop the HTTP proxy server."""
        self._running = False
        if self._server:
            self._server.shutdown()
        if self._thread:
            self._thread.join(timeout=3)
        print("[HTTP] HTTP proxy server stopped")

    def get_request_logs(self, limit: int = 50) -> List[Dict]:
        """Get recent request logs."""
        with ReverseProxyHandler._lock:
            logs = list(ReverseProxyHandler.request_logs[-limit:])
        return [log.to_dict() for log in logs]

    def get_recorded_requests(self, limit: int = 50) -> List[Dict]:
        """Get recorded requests."""
        with ReverseProxyHandler._lock:
            recordings = list(ReverseProxyHandler.recorded_requests[-limit:])
        return [r.to_dict() for r in recordings]

    def clear_logs(self) -> None:
        """Clear all request logs."""
        with ReverseProxyHandler._lock:
            ReverseProxyHandler.request_logs.clear()
            ReverseProxyHandler.recorded_requests.clear()
        print("[HTTP] Request logs cleared")

    def get_stats(self) -> Dict:
        """Get HTTP proxy statistics."""
        with ReverseProxyHandler._lock:
            total_logs = len(ReverseProxyHandler.request_logs)
            total_recordings = len(ReverseProxyHandler.recorded_requests)
        return {
            "running": self._running,
            "total_logged_requests": total_logs,
            "total_recorded_requests": total_recordings,
        }
