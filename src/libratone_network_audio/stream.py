from __future__ import annotations

import json
import logging
import shutil
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def make_handler(monitor_source: str, sample_rate: int, channels: int):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "LibratoneNetworkAudio/0.3"

        def _stream_headers(self) -> None:
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Cache-Control", "no-store, no-cache")
            self.send_header("Pragma", "no-cache")
            self.send_header("Accept-Ranges", "none")
            self.send_header("transferMode.dlna.org", "Streaming")
            self.send_header(
                "contentFeatures.dlna.org",
                "DLNA.ORG_PN=MP3;DLNA.ORG_OP=00;DLNA.ORG_CI=0;"
                "DLNA.ORG_FLAGS=01700000000000000000000000000000",
            )
            # Live audio has no known content length. Closing the connection
            # cleanly is the end-of-stream signal for the renderer.
            self.send_header("Connection", "close")

        def do_HEAD(self) -> None:
            if self.path != "/stream.mp3":
                self.send_error(404, "Not found")
                return
            if not shutil.which("ffmpeg"):
                self.send_error(503, "ffmpeg is required (install it with APT)")
                return
            self.send_response(200)
            self._stream_headers()
            self.end_headers()
            self.close_connection = True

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
            try:
                process = subprocess.Popen(
                    command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    bufsize=0,
                )
            except OSError as exc:
                self.send_error(503, f"Could not start FFmpeg: {exc}")
                return

            try:
                assert process.stdout is not None
                # Wait for the first encoded bytes before committing HTTP 200.
                first_chunk = process.stdout.read(8192)
                if not first_chunk:
                    self.send_error(503, "FFmpeg could not read the configured audio monitor")
                    return
                self.send_response(200)
                self._stream_headers()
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
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                logging.info("DLNA client %s disconnected", self.client_address[0])
            except OSError as exc:
                logging.info("Stream to %s ended: %s", self.client_address[0], exc)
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
                self.close_connection = True

        def log_message(self, fmt: str, *args: object) -> None:
            logging.info("%s - %s", self.address_string(), fmt % args)

    return Handler


def run_server(host: str, port: int, monitor_source: str, sample_rate: int, channels: int) -> None:
    server = ThreadingHTTPServer(
        (host, port), make_handler(monitor_source, sample_rate, channels)
    )
    server.daemon_threads = True
    logging.info("Live audio stream listening on %s:%d/stream.mp3", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Stopping")
    finally:
        server.server_close()
