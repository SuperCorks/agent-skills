"""Loopback-only noVNC viewer. Relay one remote display, never expose a Docker port."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import secrets
import socket
import subprocess
import tarfile
import threading
import time

PAGE = b"""<!doctype html><meta charset=utf-8><title>Remote Chrome | heylogin</title>
<style>body{margin:0;background:#192536;color:white;font:14px system-ui;text-align:center}
header{line-height:32px}main{height:calc(100vh - 32px)}</style>
<header>Connecting to remote Chrome</header><main></main>
<script type="module">
const title = document.querySelector('header');
try {
    const {default: RFB} = await import('/core/rfb.js');
    title.textContent = 'Opening the display channel';
    const display = new RFB(document.querySelector('main'), 'ws://' + location.host + '/TOKEN');
    display.scaleViewport = true;
    display.addEventListener('connect', () => title.textContent = 'Remote Chrome | sim | heylogin');
    display.addEventListener('disconnect', () => title.textContent = 'Disconnected');
} catch (error) {
    title.textContent = 'Viewer startup failed (' + error.name + ')';
}
</script>"""


def assets(command, cid):
    blob = subprocess.check_output(command("docker", "exec", cid, "tar", "-C",
                                         "/usr/share/novnc", "-cf", "-", "core", "vendor"))
    with tarfile.open(fileobj=io.BytesIO(blob)) as archive:
        return {"/" + f.name: archive.extractfile(f).read() for f in archive
                if f.isfile() and f.name.endswith(".js")}


class DisplayServer(ThreadingHTTPServer):
    # noVNC loads many ES modules in parallel. macOS drops connections beyond the default five.
    request_queue_size = 64


class Viewer(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host:
            return self.send_error(403)
        if self.path == "/" + self.server.ticket:
            if (self.headers.get("Origin") != "http://" + host or
                    self.headers.get("Upgrade", "").lower() != "websocket"):
                return self.send_error(403)
            return self.relay(host)
        if self.headers.get("Sec-Fetch-Site") not in ("none", "same-origin"):
            return self.send_error(403)
        body = self.server.files.get(self.path)
        if body is None:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "text/html" if self.path == "/" else "text/javascript")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; "
                         "script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                         f"connect-src ws://{host}; img-src 'self' data: blob:")
        self.end_headers()
        self.wfile.write(body)

    def relay(self, host):
        self.close_connection = True
        with subprocess.Popen(self.server.bridge, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, bufsize=0) as proc:
            def receive():
                try:
                    while chunk := proc.stdout.read(65536):
                        self.connection.sendall(chunk)
                except OSError:
                    pass
                finally:
                    try:
                        self.connection.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

            reader = threading.Thread(target=receive, daemon=True)
            reader.start()
            try:
                key = self.headers.get("Sec-WebSocket-Key", "")
                proc.stdin.write((f"GET /websockify?token={self.server.route} HTTP/1.1\r\nHost: {host}\r\n"
                                  "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                                  f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
                                  f"Origin: http://{host}\r\n\r\n").encode())
                while data := self.rfile.read1(4096):
                    proc.stdin.write(data)
            except OSError:
                pass
            finally:
                proc.terminate()
                reader.join(timeout=2)


def serve(command, cid, seconds):
    with DisplayServer(("127.0.0.1", 0), Viewer) as server:
        server.route = subprocess.check_output(command(
            "docker", "exec", cid, "cut", "-d:", "-f1", "/tmp/display-route"
        )).decode("ascii").strip()
        server.ticket = secrets.token_hex(24)
        server.files = assets(command, cid)
        server.files["/"] = PAGE.replace(b"TOKEN", server.ticket.encode())
        server.bridge = command("docker", "exec", "-i", cid, "socat", "STDIO", "TCP4:127.0.0.1:6090")
        server.timeout = 1
        print(f"Viewer http://127.0.0.1:{server.server_port}/", flush=True)
        deadline = time.monotonic() + seconds
        check = time.monotonic() + 10
        while time.monotonic() < deadline:
            server.handle_request()
            if time.monotonic() >= check:
                alive = subprocess.check_output(command("docker", "ps", "-q", "--filter", "id=" + cid))
                if not alive.strip():
                    break
                check = time.monotonic() + 10
