"""
LocalBridge - Lightweight Local Development Domain Intelligent Routing Engine
轻量级本地开发域名智能路由引擎

A zero-dependency tool that maps localhost ports to semantic domain names.
Map localhost:3000 to myapp.localhost — never remember port numbers again.

Usage:
    localbridge start                    # Start with DNS + HTTP proxy
    localbridge add myapp 3000           # Add route: myapp.localhost -> :3000
    localbridge discover                 # Auto-discover running services
    localbridge dashboard                # Launch TUI dashboard
"""

from .cli import main

if __name__ == "__main__":
    main()
