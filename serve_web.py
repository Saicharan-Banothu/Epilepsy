"""Serve the web build so it can be played in a browser on this PC or on an Android phone
connected to the same Wi-Fi network.

    .venv\\Scripts\\python.exe -m pygbag --build cognitive_adventure   (build first)
    .venv\\Scripts\\python.exe serve_web.py                              (then serve)

Open the printed "Phone" address in Chrome on the phone, tap the screen to start, and turn
the phone sideways (landscape).
"""
import functools
import http.server
import os
import socket
import socketserver
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cognitive_adventure", "build", "web")


class Handler(http.server.SimpleHTTPRequestHandler):
    # HTTP/1.1 keep-alive: on Windows, closing the socket right after a large HTTP/1.0 reply can
    # reset the connection and truncate the download (the game archive is ~1.7 MB)
    protocol_version = "HTTP/1.1"

    def copyfile(self, source, outputfile):
        while True:
            buf = source.read(64 * 1024)
            if not buf:
                break
            outputfile.write(buf)
        outputfile.flush()

    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".wasm": "application/wasm", ".apk": "application/octet-stream", ".gz": "application/gzip",
        ".js": "application/javascript", ".html": "text/html", ".png": "image/png", ".json": "application/json",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("  %s\n" % (fmt % args))


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    if not os.path.exists(os.path.join(ROOT, "index.html")):
        sys.exit("No web build found. Run first:  .venv\\Scripts\\python.exe -m pygbag --build cognitive_adventure")
    handler = functools.partial(Handler, directory=ROOT)
    with Server(("0.0.0.0", PORT), handler) as httpd:
        print("Cognitive Adventure - web build")
        print(f"  This PC : http://localhost:{PORT}/")
        print(f"  Phone   : http://{lan_ip()}:{PORT}/   (same Wi-Fi; allow Python through Windows Firewall if asked)")
        print("Press Ctrl+C to stop.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
