#!/usr/bin/env python3
"""Zero-dependency Python HTTP server for the 3D Particle Christmas Tree Web App.

Repository: https://github.com/heyElian
"""

from __future__ import annotations

import argparse
import functools
import json
import os
import webbrowser
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class TreeWebHandler(SimpleHTTPRequestHandler):
    """Serve static assets and a lightweight health check endpoint."""

    def do_GET(self) -> None:
        if self.path == "/health":
            payload = json.dumps({"status": "ok"}).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path in ("", "/"):
            self.path = "/index.html"
        super().do_GET()

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer with SO_REUSEADDR enabled for fast restarts."""

    allow_reuse_address = True


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for host, port, and browser auto-open."""
    default_port = int(os.environ.get("PORT", "8080"))
    parser = argparse.ArgumentParser(description="3D Particle Christmas Tree Web Server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=default_port, help="Listen port (default: 8080)")
    parser.add_argument("--open", action="store_true", help="Open the page in local default browser")
    return parser.parse_args()


def main() -> None:
    """Start the HTTP server."""
    args = parse_args()
    base_dir = os.path.dirname(os.path.abspath(__file__))
    static_dir = os.path.join(base_dir, "static")

    if not os.path.isfile(os.path.join(static_dir, "index.html")):
        raise FileNotFoundError(f"Missing static/index.html under {base_dir}")

    handler: Any = functools.partial(TreeWebHandler, directory=static_dir)
    server = ReusableThreadingHTTPServer((args.host, args.port), handler)

    local_url = f"http://127.0.0.1:{args.port}"
    print(f"3D 粒子圣诞树 Web 服务已启动: http://{args.host}:{args.port}")
    print(f"本地访问地址: {local_url}  (按 Ctrl+C 停止)")

    if args.open:
        webbrowser.open(local_url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n正在关闭服务...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
