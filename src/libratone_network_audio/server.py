from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging


class Handler(BaseHTTPRequestHandler):
    server_version = "LibratoneNetworkAudio/0.1"

    def do_GET(self) -> None:
        if self.path == "/health":
            body = json.dumps({
                "status": "prototype",
                "streaming": False,
                "message": "HTTP endpoint is alive; audio capture and DLNA playback are not implemented yet.",
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/stream.mp3":
            self.send_error(501, "Live audio stream is not implemented in this scaffold")
            return

        self.send_error(404, "Not found")

    def log_message(self, fmt: str, *args: object) -> None:
        logging.info("%s - %s", self.address_string(), fmt % args)


def run_server(host: str, port: int) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    logging.info("Prototype HTTP service listening on %s:%d", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Stopping")
    finally:
        server.server_close()
