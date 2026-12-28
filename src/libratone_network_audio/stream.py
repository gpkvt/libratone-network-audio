from __future__ import annotations

import json
import logging
import shutil
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def make_handler(monitor_source: str, sample_rate: int, channels: int):
    class Handler(BaseHTTPRequestHandler):
        server_version = "LibratoneNetworkAudio/0.2"

        def do_GET(self) -> None:
            if self.path == "/health":
                available = bool(shutil.which("ffmpeg"))
                body = json.dumps({
                    "status": "ready" if available else "missing-dependency",
                    "streaming": "on-demand",
                    "stream_endpoint": "/stream.mp3",
                    "audio_source": monitor_source,
                    "ffmpeg_available": available,
                }).encode()
                self.send_response(200 if available else 503)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path != "/stream.mp3":
                self.send_error(404, "Not found")
                return
            if not shutil.which("ffmpeg"):
                self.send_error(503, "ffmpeg is required (install it with APT)")
                return

            command = [
                "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
                "-f", "pulse", "-i", monitor_source,
                "-ac", str(channels), "-ar", str(sample_rate),
                "-codec:a", "libmp3lame", "-b:a", "192k",
                "-f", "mp3", "pipe:1",
            ]
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            try:
                assert process.stdout is not None
                first_chunk = process.stdout.read(8192)
                if not first_chunk:
                    self.send_error(503, "FFmpeg could not read the configured audio monitor")
                    return
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                logging.info("DLNA client %s connected to live audio", self.client_address[0])
                self.wfile.write(first_chunk)
                self.wfile.flush()
                while True:
                    chunk = process.stdout.read(8192)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                logging.info("DLNA client %s disconnected", self.client_address[0])
            finally:
                if process.poll() is None:
                    process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                if process.stdout:
                    process.stdout.close()

        def log_message(self, fmt: str, *args: object) -> None:
            logging.info("%s - %s", self.address_string(), fmt % args)

    return Handler


def run_server(host: str, port: int, monitor_source: str, sample_rate: int, channels: int) -> None:
    server = ThreadingHTTPServer((host, port), make_handler(monitor_source, sample_rate, channels))
    logging.info("Live audio stream listening on %s:%d/stream.mp3", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Stopping")
    finally:
        server.server_close()
